"""DuckDB Medallion Warehouse (Bronze -> Silver -> Gold) with DECIMAL(18,2), AWAP, DQ Gate & Quarantine."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import duckdb

from infrapulse.contract_status import CREATE_TABLES_SQL, load_contract_status
from infrapulse.contracts import (
    DQSlaThresholds,
    DQSlaViolationError,
    FinancialReconciliationError,
    FinancialReconciliationResult,
    evaluate_dq_sla,
    load_odcs_contract,
    read_manifest,
    run_warehouse_sql_assertions,
    summarize_sql_assertions,
    validate_csv_schema,
)
from infrapulse.openlineage_emitter import (
    OpenLineageEmitter,
    build_default_warehouse_datasets,
)

CENTAVO = Decimal("0.01")

# The batch that Silver and Gold hold. A newer batch may have failed its gate.
PUBLISHED_BATCH_SQL = (
    "SELECT batch_id FROM meta_pipeline_runs WHERE status = 'SUCCEEDED' ORDER BY completed_at DESC LIMIT 1"
)

REGION_ALIASES: dict[str, str] = {
    "NATIONAL CAPITAL REGION": "NCR",
    "NCR": "NCR",
    "CORDILLERA ADMINISTRATIVE REGION": "CAR",
    "CAR": "CAR",
    "REGION I": "Region I",
    "REGION II": "Region II",
    "REGION III": "Region III",
    "REGION IV-A": "Region IV-A",
    "REGION IVA": "Region IV-A",
    "REGION IV-B": "Region IV-B",
    "REGION IVB": "Region IV-B",
    "MIMAROPA REGION": "Region IV-B",
    "MIMAROPA": "Region IV-B",
    "REGION V": "Region V",
    "REGION VI": "Region VI",
    "REGION VII": "Region VII",
    "REGION VIII": "Region VIII",
    "REGION IX": "Region IX",
    "REGION X": "Region X",
    "REGION XI": "Region XI",
    "REGION XII": "Region XII",
    "REGION XIII": "Region XIII",
    "CARAGA": "Region XIII",
    "BARMM": "BARMM",
    "NEGROS ISLAND REGION": "NIR",
}


def normalize_region_key(raw: str | None) -> str:
    if not raw:
        return "UNKNOWN"
    cleaned = re.sub(r"\s+", " ", raw.strip()).upper()
    if cleaned in REGION_ALIASES:
        return REGION_ALIASES[cleaned]
    for prefix in (
        "REGION XIII", "REGION XII", "REGION XI", "REGION IX", "REGION VIII",
        "REGION VII", "REGION VI", "REGION IV-B", "REGION IV-A", "REGION III",
        "REGION II", "REGION I", "REGION X", "REGION V",
    ):
        if cleaned.startswith(prefix):
            return REGION_ALIASES[prefix]
    return raw.strip()


def normalize_province_key(raw: str | None) -> str:
    if not raw:
        return ""
    text = raw.strip().upper()
    text = re.sub(r"\s*\(.*?\)\s*", " ", text)
    text = re.sub(r"[^A-Z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_mixed_date(raw: str | None) -> dt.date | None:
    """Parse YYYY-MM-DD, MM/DD/YYYY, or Unix epoch milliseconds into a date."""
    if not raw:
        return None
    val = str(raw).strip()
    if not val or val.upper() == "N/A":
        return None
    if re.fullmatch(r"-?\d{10,13}", val):
        ms = int(val)
        ts = ms / 1000.0 if abs(ms) >= 10**11 else float(ms)
        try:
            return dt.datetime.fromtimestamp(ts, tz=dt.UTC).date()
        except (OSError, OverflowError, ValueError):
            return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


def parse_float(raw: str | None) -> float | None:
    """Parse non-monetary floating-point fields such as latitude and longitude."""
    if raw is None:
        return None
    val = str(raw).strip().replace(",", "").replace("₱", "")
    if not val or val.upper() == "N/A":
        return None
    try:
        return float(val)
    except ValueError:
        return None


def parse_decimal(raw: str | None) -> Decimal | None:
    """Parse monetary fields into exact DECIMAL(18,2) centavos without binary float coercion."""
    if raw is None:
        return None
    val = str(raw).strip().replace(",", "").replace("₱", "")
    if not val or val.upper() == "N/A":
        return None
    try:
        dec = Decimal(val)
    except InvalidOperation:
        return None
    if not dec.is_finite():
        return None
    return dec.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def compute_record_hash(fields: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hash over tracked SCD2 attributes."""
    canonical = json.dumps(fields, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _init_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE TABLE IF NOT EXISTS bronze_flood_projects (
            batch_id VARCHAR,
            ingested_at TIMESTAMP,
            global_id VARCHAR,
            infra_year VARCHAR,
            region VARCHAR,
            province VARCHAR,
            municipality VARCHAR,
            implementing_office VARCHAR,
            project_id VARCHAR,
            project_description VARCHAR,
            type_of_work VARCHAR,
            longitude VARCHAR,
            latitude VARCHAR,
            contract_id VARCHAR,
            abc_raw VARCHAR,
            contract_cost_raw VARCHAR,
            completion_date_original_raw VARCHAR,
            completion_date_actual_raw VARCHAR,
            start_date_raw VARCHAR,
            contractor VARCHAR,
            funding_year VARCHAR,
            legislative_district VARCHAR,
            district_engineering_office VARCHAR
        );

        CREATE TABLE IF NOT EXISTS bronze_psgc_regions (
            code VARCHAR PRIMARY KEY,
            name VARCHAR,
            region_name VARCHAR,
            region_key VARCHAR,
            island_group VARCHAR,
            psgc_10_digit VARCHAR
        );

        CREATE TABLE IF NOT EXISTS bronze_psgc_provinces (
            code VARCHAR PRIMARY KEY,
            name VARCHAR,
            province_key VARCHAR,
            region_code VARCHAR,
            psgc_10_digit VARCHAR
        );

        CREATE TABLE IF NOT EXISTS bronze_weather_daily (
            region_key VARCHAR,
            hub_city VARCHAR,
            weather_date DATE,
            precipitation_mm DOUBLE,
            rain_mm DOUBLE,
            temp_max_c DOUBLE,
            PRIMARY KEY (region_key, weather_date)
        );

        CREATE TABLE IF NOT EXISTS quarantine_records (
            batch_id VARCHAR,
            quarantined_at TIMESTAMP,
            global_id VARCHAR,
            contract_id VARCHAR,
            rule_name VARCHAR,
            reason VARCHAR,
            raw_payload VARCHAR
        );

        CREATE TABLE IF NOT EXISTS dq_findings (
            batch_id VARCHAR,
            checked_at TIMESTAMP,
            global_id VARCHAR,
            severity VARCHAR,
            rule_name VARCHAR,
            detail VARCHAR
        );

        CREATE TABLE IF NOT EXISTS meta_pipeline_runs (
            run_id VARCHAR PRIMARY KEY,
            batch_id VARCHAR,
            started_at TIMESTAMP,
            completed_at TIMESTAMP,
            status VARCHAR,
            bronze_rows INTEGER,
            silver_rows INTEGER,
            quarantined_rows INTEGER,
            sla_status VARCHAR,
            error_message VARCHAR
        );

        CREATE TABLE IF NOT EXISTS meta_dq_runs (
            batch_id VARCHAR PRIMARY KEY,
            evaluated_at TIMESTAMP,
            bronze_rows INTEGER,
            silver_rows INTEGER,
            quarantined_rows INTEGER,
            quarantine_rate_pct DOUBLE,
            psgc_mismatch_count INTEGER,
            psgc_mismatch_pct DOUBLE,
            missing_municipality_count INTEGER,
            cost_exceeds_abc_count INTEGER,
            cost_exceeds_abc_pct DOUBLE,
            sla_status VARCHAR,
            sla_messages_json VARCHAR
        );

        CREATE OR REPLACE VIEW quarantine_projects AS
        SELECT
            batch_id,
            quarantined_at,
            global_id,
            contract_id,
            rule_name,
            reason,
            raw_payload
        FROM quarantine_records;

        CREATE TABLE IF NOT EXISTS silver_flood_projects (
            global_id VARCHAR PRIMARY KEY,
            batch_id VARCHAR,
            infra_year INTEGER,
            funding_year INTEGER,
            region_reported VARCHAR,
            region_key VARCHAR,
            province_reported VARCHAR,
            province_key VARCHAR,
            psgc_province_code VARCHAR,
            psgc_expected_region_key VARCHAR,
            has_psgc_region_mismatch BOOLEAN,
            municipality_clean VARCHAR,
            has_missing_municipality BOOLEAN,
            project_id VARCHAR,
            contract_id VARCHAR,
            project_description VARCHAR,
            type_of_work VARCHAR,
            contractor_clean VARCHAR,
            is_joint_venture BOOLEAN,
            abc_php DECIMAL(18, 2),
            contract_cost_php DECIMAL(18, 2),
            budget_variance_pct DOUBLE,
            start_date DATE,
            completion_date_original DATE,
            completion_date_actual DATE,
            schedule_variance_days INTEGER,
            latitude DOUBLE,
            longitude DOUBLE,
            event_time TIMESTAMP,
            ingestion_time TIMESTAMP,
            process_time TIMESTAMP,
            processing_time TIMESTAMP
        );

        ALTER TABLE silver_flood_projects ADD COLUMN IF NOT EXISTS event_time TIMESTAMP;
        ALTER TABLE silver_flood_projects ADD COLUMN IF NOT EXISTS ingestion_time TIMESTAMP;
        ALTER TABLE silver_flood_projects ADD COLUMN IF NOT EXISTS process_time TIMESTAMP;
        ALTER TABLE silver_flood_projects ADD COLUMN IF NOT EXISTS processing_time TIMESTAMP;

        CREATE TABLE IF NOT EXISTS human_review_overrides (
            review_id VARCHAR PRIMARY KEY,
            global_id VARCHAR,
            contract_id VARCHAR,
            predicted_class VARCHAR,
            resolved_class VARCHAR,
            reviewer_note VARCHAR,
            resolved_at TIMESTAMP,
            synced_at TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS silver_project_snapshots (
            batch_id VARCHAR,
            ingestion_batch_ts TIMESTAMP,
            global_id VARCHAR,
            contract_id VARCHAR,
            infra_year INTEGER,
            region_key VARCHAR,
            province_reported VARCHAR,
            psgc_province_code VARCHAR,
            has_psgc_region_mismatch BOOLEAN,
            contractor_clean VARCHAR,
            is_joint_venture BOOLEAN,
            type_of_work VARCHAR,
            abc_php DECIMAL(18, 2),
            contract_cost_php DECIMAL(18, 2),
            completion_date_actual DATE,
            project_record_hash VARCHAR,
            contractor_record_hash VARCHAR,
            PRIMARY KEY (batch_id, global_id)
        );

        CREATE SCHEMA IF NOT EXISTS gold_staging;
    """)
    con.execute(CREATE_TABLES_SQL)


def _build_gold_layer_awap(
    con: duckdb.DuckDBPyConnection,
    *,
    fail_gold_audit: bool = False,
) -> dict[str, Any]:
    """Build Gold tables in gold_staging, audit exact DECIMAL(18,2) conservation, then swap atomically."""
    # 1. WRITE candidate Gold tables into isolated staging schema
    con.execute("""
        CREATE OR REPLACE TABLE gold_staging.dim_location_psgc AS
        SELECT DISTINCT
            COALESCE(p.code, 'UNMAPPED-' || s.province_key) AS location_key,
            s.region_key,
            COALESCE(r.name, s.region_reported) AS region_official_name,
            COALESCE(p.name, s.province_reported) AS province_official_name,
            s.province_key,
            r.island_group
        FROM silver_flood_projects s
        LEFT JOIN bronze_psgc_provinces p ON s.psgc_province_code = p.code
        LEFT JOIN bronze_psgc_regions r ON p.region_code = r.code;

        CREATE OR REPLACE TABLE gold_staging.dim_contractor AS
        SELECT
            ROW_NUMBER() OVER (ORDER BY contractor_clean) AS contractor_key,
            contractor_clean,
            is_joint_venture
        FROM (
            SELECT DISTINCT contractor_clean, is_joint_venture
            FROM silver_flood_projects
        );

        CREATE OR REPLACE TABLE gold_staging.dim_date AS
        SELECT DISTINCT
            d AS date_key,
            EXTRACT(YEAR FROM d)::INTEGER AS year,
            EXTRACT(QUARTER FROM d)::INTEGER AS quarter,
            EXTRACT(MONTH FROM d)::INTEGER AS month
        FROM (
            SELECT start_date AS d FROM silver_flood_projects WHERE start_date IS NOT NULL
            UNION
            SELECT completion_date_actual AS d FROM silver_flood_projects WHERE completion_date_actual IS NOT NULL
            UNION
            SELECT weather_date AS d FROM bronze_weather_daily
        );

        CREATE OR REPLACE TABLE gold_staging.fact_flood_projects AS
        SELECT
            s.global_id,
            s.contract_id,
            s.project_id,
            s.infra_year,
            s.region_key,
            COALESCE(s.psgc_province_code, 'UNMAPPED-' || s.province_key) AS location_key,
            c.contractor_key,
            s.type_of_work,
            CAST(s.abc_php AS DECIMAL(18, 2)) AS abc_php,
            CAST(s.contract_cost_php AS DECIMAL(18, 2)) AS contract_cost_php,
            s.budget_variance_pct,
            s.start_date,
            s.completion_date_original,
            s.completion_date_actual,
            s.schedule_variance_days,
            s.has_psgc_region_mismatch,
            s.has_missing_municipality,
            s.event_time,
            s.ingestion_time,
            s.process_time,
            CURRENT_TIMESTAMP AS processing_time
        FROM silver_flood_projects s
        LEFT JOIN gold_staging.dim_contractor c ON s.contractor_clean = c.contractor_clean;

        CREATE OR REPLACE TABLE gold_staging.fact_weather_daily AS
        SELECT
            region_key,
            hub_city,
            weather_date,
            EXTRACT(YEAR FROM weather_date)::INTEGER AS weather_year,
            precipitation_mm,
            rain_mm,
            temp_max_c
        FROM bronze_weather_daily;
    """)

    # 2. AUDIT staged Gold tables before touching production Gold
    audit_row = con.execute("""
        SELECT
            (SELECT COUNT(*) FROM silver_flood_projects) AS silver_cnt,
            (SELECT COUNT(*) FROM gold_staging.fact_flood_projects) AS gold_cnt,
            COALESCE((SELECT SUM(abc_php) FROM silver_flood_projects), CAST(0.00 AS DECIMAL(18, 2))) AS silver_abc,
            COALESCE((SELECT SUM(abc_php) FROM gold_staging.fact_flood_projects), CAST(0.00 AS DECIMAL(18, 2))) AS gold_abc,
            COALESCE((SELECT SUM(contract_cost_php) FROM silver_flood_projects), CAST(0.00 AS DECIMAL(18, 2))) AS silver_cost,
            COALESCE((SELECT SUM(contract_cost_php) FROM gold_staging.fact_flood_projects), CAST(0.00 AS DECIMAL(18, 2))) AS gold_cost
    """).fetchone()
    assert audit_row is not None
    silver_cnt, gold_cnt, silver_abc, gold_abc, silver_cost, gold_cost = audit_row

    if fail_gold_audit:
        raise FinancialReconciliationError(
            "AWAP post-write Gold audit failed (injected failure); production Gold left untouched."
        )
    if silver_cnt != gold_cnt or silver_abc != gold_abc or silver_cost != gold_cost:
        raise FinancialReconciliationError(
            f"AWAP Gold staging audit mismatch: rows ({silver_cnt} vs {gold_cnt}), "
            f"ABC ({silver_abc} vs {gold_abc}), Cost ({silver_cost} vs {gold_cost})"
        )

    # 3. PUBLISH atomically from audited gold_staging to production Gold
    con.execute("""
        CREATE OR REPLACE TABLE dim_location_psgc AS SELECT * FROM gold_staging.dim_location_psgc;
        CREATE OR REPLACE TABLE dim_contractor AS SELECT * FROM gold_staging.dim_contractor;
        CREATE OR REPLACE TABLE dim_date AS SELECT * FROM gold_staging.dim_date;
        CREATE OR REPLACE TABLE fact_flood_projects AS SELECT * FROM gold_staging.fact_flood_projects;
        CREATE OR REPLACE TABLE fact_weather_daily AS SELECT * FROM gold_staging.fact_weather_daily;

        CREATE OR REPLACE VIEW v_kpi_regional_summary AS
        WITH regional AS (
            SELECT
                region_key,
                COUNT(*) AS project_count,
                CAST(ROUND(SUM(contract_cost_php), 2) AS DECIMAL(18, 2)) AS total_contract_cost_php,
                ROUND(AVG(CAST(contract_cost_php AS DOUBLE)), 2) AS avg_contract_cost_php,
                ROUND(AVG(budget_variance_pct), 4) AS avg_budget_variance_pct,
                ROUND(AVG(schedule_variance_days), 1) AS avg_schedule_variance_days,
                SUM(CASE WHEN has_psgc_region_mismatch THEN 1 ELSE 0 END) AS psgc_mismatch_count,
                SUM(CASE WHEN has_missing_municipality THEN 1 ELSE 0 END) AS missing_municipality_count
            FROM fact_flood_projects
            GROUP BY region_key
        )
        SELECT
            region_key,
            project_count,
            total_contract_cost_php,
            avg_contract_cost_php,
            avg_budget_variance_pct,
            avg_schedule_variance_days,
            psgc_mismatch_count,
            ROUND(100.0 * psgc_mismatch_count / NULLIF(project_count, 0), 2) AS psgc_mismatch_pct,
            missing_municipality_count,
            ROUND(
                100.0 * CAST(total_contract_cost_php AS DOUBLE)
                / NULLIF(SUM(CAST(total_contract_cost_php AS DOUBLE)) OVER (), 0),
                2
            ) AS national_spend_share_pct,
            DENSE_RANK() OVER (ORDER BY total_contract_cost_php DESC) AS spend_rank
        FROM regional
        ORDER BY spend_rank;

        CREATE OR REPLACE VIEW v_kpi_contractor_concentration AS
        WITH ranked AS (
            SELECT
                c.contractor_clean,
                c.is_joint_venture,
                COUNT(*) AS project_count,
                CAST(ROUND(SUM(f.contract_cost_php), 2) AS DECIMAL(18, 2)) AS total_contract_cost_php
            FROM fact_flood_projects f
            JOIN dim_contractor c ON f.contractor_key = c.contractor_key
            GROUP BY c.contractor_clean, c.is_joint_venture
        ),
        shares AS (
            SELECT
                contractor_clean,
                is_joint_venture,
                project_count,
                total_contract_cost_php,
                ROUND(
                    100.0 * CAST(total_contract_cost_php AS DOUBLE)
                    / NULLIF(SUM(CAST(total_contract_cost_php AS DOUBLE)) OVER (), 0),
                    4
                ) AS spend_share_pct,
                ROUND(
                    100.0 * SUM(CAST(total_contract_cost_php AS DOUBLE)) OVER (ORDER BY total_contract_cost_php DESC)
                    / NULLIF(SUM(CAST(total_contract_cost_php AS DOUBLE)) OVER (), 0),
                    2
                ) AS cumulative_spend_pct
            FROM ranked
        )
        SELECT
            contractor_clean,
            is_joint_venture,
            project_count,
            total_contract_cost_php,
            spend_share_pct,
            cumulative_spend_pct,
            ROUND(SUM(POWER(spend_share_pct, 2)) OVER (), 2) AS national_hhi
        FROM shares
        ORDER BY total_contract_cost_php DESC;

        CREATE OR REPLACE VIEW v_kpi_rainfall_vs_spend AS
        WITH spend AS (
            SELECT
                region_key,
                infra_year,
                COUNT(*) AS project_count,
                CAST(ROUND(SUM(contract_cost_php), 2) AS DECIMAL(18, 2)) AS total_contract_cost_php
            FROM fact_flood_projects
            WHERE infra_year IS NOT NULL
            GROUP BY region_key, infra_year
        ),
        rain AS (
            SELECT
                region_key,
                weather_year,
                ROUND(SUM(precipitation_mm), 1) AS annual_precipitation_mm,
                SUM(CASE WHEN precipitation_mm >= 50.0 THEN 1 ELSE 0 END) AS heavy_rain_days
            FROM fact_weather_daily
            GROUP BY region_key, weather_year
        )
        SELECT
            s.region_key,
            s.infra_year,
            s.project_count,
            s.total_contract_cost_php,
            r.annual_precipitation_mm,
            r.heavy_rain_days
        FROM spend s
        JOIN rain r
          ON s.region_key = r.region_key
         AND s.infra_year = r.weather_year
        ORDER BY s.infra_year DESC, s.total_contract_cost_php DESC;
    """)

    return {
        "awap_status": "PUBLISHED",
        "gold_fact_rows": int(gold_cnt),
        "gold_total_abc_php": f"{gold_abc:.2f}",
        "gold_total_cost_php": f"{gold_cost:.2f}",
    }


def _downloaded_at(raw_dir: Path) -> dt.datetime | None:
    """Return when these files were downloaded, or None if the manifest describes another CSV."""
    manifest = read_manifest(raw_dir)
    entry = manifest.sources.get("bettergov_flood_control.csv") if manifest else None
    csv_path = raw_dir / "bettergov_flood_control.csv"
    if manifest is None or entry is None or not csv_path.is_file():
        return None
    if hashlib.sha256(csv_path.read_bytes()).hexdigest() != entry.sha256:
        return None
    return dt.datetime.fromisoformat(manifest.fetched_at_utc).astimezone(dt.UTC)


def build_warehouse(
    raw_dir: Path,
    db_path: Path,
    batch_id: str | None = None,
    fail_after_bronze: bool = False,
    fail_gold_audit: bool = False,
    enforce_sla: bool = False,
    sla_thresholds: DQSlaThresholds | None = None,
    ingestion_ts: dt.datetime | None = None,
    openlineage_path: Path | None = None,
    use_dlt: bool = False,
) -> dict[str, Any]:
    """Ingest real raw files into DuckDB Bronze, apply DQ Gate + DECIMAL(18,2) reconciliation + AWAP Gold."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    odcs_contract = load_odcs_contract()
    # The same download is the same batch, so building it again replaces its rows
    downloaded_at = None if batch_id else _downloaded_at(raw_dir)
    now_ts = (ingestion_ts or downloaded_at or dt.datetime.now(dt.UTC)).replace(tzinfo=None)
    run_batch = batch_id or (downloaded_at or dt.datetime.now(dt.UTC)).strftime("batch-%Y%m%dT%H%M%SZ")
    run_id = f"{run_batch}-{dt.datetime.now(dt.UTC).strftime('%H%M%S%f')}"

    dlt_receipt: dict[str, Any] | None = None
    if use_dlt:
        from infrapulse.ingest_dlt import ingest_raw_batch_dlt

        dlt_receipt = ingest_raw_batch_dlt(raw_dir, db_path, batch_id=run_batch)

    ol_emitter = OpenLineageEmitter(output_path=openlineage_path) if openlineage_path is not None else None
    ol_inputs, ol_outputs = build_default_warehouse_datasets() if ol_emitter is not None else ([], [])
    ol_run_id = ol_emitter.new_run_id() if ol_emitter is not None else ""
    if ol_emitter is not None:
        ol_emitter.emit(
            event_type="START",
            job_name="infrapulse_medallion_build",
            run_id=ol_run_id,
            inputs=ol_inputs,
            outputs=ol_outputs,
        )

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        con.execute(
            "INSERT INTO meta_pipeline_runs VALUES (?, ?, ?, NULL, 'RUNNING', 0, 0, 0, 'PENDING', NULL)",
            [run_id, run_batch, now_ts],
        )

        # Load PSA PSGC reference tables (idempotent replace)
        regions = json.loads((raw_dir / "psgc_regions.json").read_text(encoding="utf-8"))
        provinces = json.loads((raw_dir / "psgc_provinces.json").read_text(encoding="utf-8"))
        weather = json.loads((raw_dir / "open_meteo_daily.json").read_text(encoding="utf-8"))

        region_code_to_key: dict[str, str] = {}
        con.execute("DELETE FROM bronze_psgc_regions")
        for r in regions:
            rkey = normalize_region_key(r.get("regionName") or r.get("name"))
            region_code_to_key[r["code"]] = rkey
            con.execute(
                "INSERT INTO bronze_psgc_regions VALUES (?, ?, ?, ?, ?, ?)",
                [
                    r["code"],
                    r.get("name", ""),
                    r.get("regionName", ""),
                    rkey,
                    r.get("islandGroupCode", ""),
                    r.get("psgc10DigitCode", ""),
                ],
            )

        prov_lookup: dict[str, tuple[str, str]] = {}
        con.execute("DELETE FROM bronze_psgc_provinces")
        for p in provinces:
            pkey = normalize_province_key(p.get("name"))
            r_key = region_code_to_key.get(p.get("regionCode", ""), "UNKNOWN")
            prov_lookup[pkey] = (p["code"], r_key)
            con.execute(
                "INSERT INTO bronze_psgc_provinces VALUES (?, ?, ?, ?, ?)",
                [
                    p["code"],
                    p.get("name", ""),
                    pkey,
                    p.get("regionCode", ""),
                    p.get("psgc10DigitCode", ""),
                ],
            )

        # Weather idempotent load
        con.execute("DELETE FROM bronze_weather_daily")
        con.executemany(
            "INSERT INTO bronze_weather_daily VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    w["region_key"],
                    w["hub_city"],
                    w["weather_date"],
                    w.get("precipitation_mm"),
                    w.get("rain_mm"),
                    w.get("temp_max_c"),
                )
                for w in weather
            ],
        )

        # Read BetterGov Flood Control CSV into Bronze (validate ODCS YAML schema first)
        csv_path = raw_dir / "bettergov_flood_control.csv"
        with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            reader = csv.DictReader(fh)
            validate_csv_schema(reader.fieldnames or [], contract=odcs_contract)
            raw_rows = list(reader)

        con.execute("DELETE FROM bronze_flood_projects WHERE batch_id = ?", [run_batch])
        bronze_tuples = [
            (
                run_batch,
                now_ts,
                (r.get("GlobalID") or "").strip(),
                (r.get("InfraYear") or "").strip(),
                (r.get("Region") or "").strip(),
                (r.get("Province") or "").strip(),
                (r.get("Municipality") or "").strip(),
                (r.get("ImplementingOffice") or "").strip(),
                (r.get("ProjectID") or "").strip(),
                (r.get("ProjectDescription") or "").strip(),
                (r.get("TypeofWork") or "").strip(),
                (r.get("Longitude") or "").strip(),
                (r.get("Latitude") or "").strip(),
                (r.get("ContractID") or "").strip(),
                (r.get("ABC") or "").strip(),
                (r.get("ContractCost") or "").strip(),
                (r.get("CompletionDateOriginal") or "").strip(),
                (r.get("CompletionDateActual") or "").strip(),
                (r.get("StartDate") or "").strip(),
                (r.get("Contractor") or "").strip(),
                (r.get("FundingYear") or "").strip(),
                (r.get("LegislativeDistrict") or "").strip(),
                (r.get("DistrictEngineeringOffice") or "").strip(),
            )
            for r in raw_rows
        ]
        con.executemany(
            "INSERT INTO bronze_flood_projects VALUES (" + ",".join(["?"] * 23) + ")",
            bronze_tuples,
        )

        if fail_after_bronze:
            con.execute(
                """
                UPDATE meta_pipeline_runs
                SET completed_at = ?, status = 'FAILED', bronze_rows = ?, error_message = ?
                WHERE run_id = ?
                """,
                [
                    dt.datetime.now(dt.UTC).replace(tzinfo=None),
                    len(raw_rows),
                    "Simulated mid-pipeline crash after Bronze landing.",
                    run_id,
                ],
            )
            raise RuntimeError("Simulated mid-pipeline crash after Bronze landing.")

        # Data Quality Gate + Quarantine + exact DECIMAL(18,2) reconciliation
        seen_global_ids: set[str] = set()
        quarantine_rows: list[tuple[Any, ...]] = []
        finding_rows: list[tuple[Any, ...]] = []
        silver_rows: list[tuple[Any, ...]] = []
        snapshot_rows: list[tuple[Any, ...]] = []

        bronze_parseable_abc = Decimal("0.00")
        bronze_parseable_cost = Decimal("0.00")
        quarantine_parseable_abc = Decimal("0.00")
        quarantine_parseable_cost = Decimal("0.00")
        silver_total_abc = Decimal("0.00")
        silver_total_cost = Decimal("0.00")

        for r in raw_rows:
            gid = (r.get("GlobalID") or "").strip()
            cid = (r.get("ContractID") or "").strip()
            abc = parse_decimal(r.get("ABC"))
            cost = parse_decimal(r.get("ContractCost"))
            start_d = parse_mixed_date(r.get("StartDate"))
            orig_d = parse_mixed_date(r.get("CompletionDateOriginal"))
            act_d = parse_mixed_date(r.get("CompletionDateActual"))

            if abc is not None:
                bronze_parseable_abc += abc
            if cost is not None:
                bronze_parseable_cost += cost

            # Blocking rules -> Quarantine
            blocking_reason: tuple[str, str] | None = None
            if not gid or not cid:
                blocking_reason = ("missing_primary_key", "Missing GlobalID or ContractID")
            elif gid in seen_global_ids:
                blocking_reason = ("duplicate_global_id", f"Duplicate GlobalID in batch: {gid}")
            elif cost is None or cost <= Decimal("0.00") or abc is None or abc <= Decimal("0.00"):
                blocking_reason = ("invalid_cost", f"Non-positive or missing ABC ({abc}) / ContractCost ({cost})")
            elif start_d and act_d and act_d < start_d:
                blocking_reason = ("invalid_date_order", f"CompletionDateActual ({act_d}) < StartDate ({start_d})")

            if blocking_reason:
                rule_name, detail = blocking_reason
                if abc is not None:
                    quarantine_parseable_abc += abc
                if cost is not None:
                    quarantine_parseable_cost += cost
                quarantine_rows.append(
                    (run_batch, now_ts, gid, cid, rule_name, detail, json.dumps(r, ensure_ascii=False))
                )
                finding_rows.append((run_batch, now_ts, gid, "ERROR", rule_name, detail))
                continue

            seen_global_ids.add(gid)
            assert abc is not None and cost is not None
            silver_total_abc += abc
            silver_total_cost += cost

            # Non-blocking real-world data hygiene checks -> Flag in Silver + log in dq_findings
            reg_reported = (r.get("Region") or "").strip()
            reg_key = normalize_region_key(reg_reported)
            prov_reported = (r.get("Province") or "").strip()
            prov_key = normalize_province_key(prov_reported)
            psgc_code, expected_reg = prov_lookup.get(prov_key, (None, None))
            has_mismatch = bool(expected_reg and reg_key != "UNKNOWN" and expected_reg != reg_key)
            if has_mismatch:
                finding_rows.append(
                    (
                        run_batch,
                        now_ts,
                        gid,
                        "WARN",
                        "psgc_region_province_mismatch",
                        f"Reported {reg_key} / {prov_reported}, but PSGC maps {prov_reported} to {expected_reg}",
                    )
                )

            muni_raw = (r.get("Municipality") or "").strip()
            has_missing_muni = not muni_raw or muni_raw.upper() == "N/A"
            if has_missing_muni:
                finding_rows.append(
                    (run_batch, now_ts, gid, "INFO", "missing_municipality", "Municipality is blank or N/A")
                )

            budget_var_pct = float((((cost - abc) / abc) * Decimal("100")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
            if cost > abc:
                finding_rows.append(
                    (
                        run_batch,
                        now_ts,
                        gid,
                        "WARN",
                        "cost_exceeds_abc",
                        f"ContractCost ({cost:.2f}) exceeds ABC ({abc:.2f})",
                    )
                )

            sched_var = (act_d - orig_d).days if (act_d and orig_d) else None
            contractor_clean = re.sub(r"\s+", " ", (r.get("Contractor") or "UNKNOWN").strip())
            is_jv = "/" in contractor_clean

            infra_yr = int(r["InfraYear"]) if (r.get("InfraYear") or "").strip().isdigit() else None
            fund_yr = int(r["FundingYear"]) if (r.get("FundingYear") or "").strip().isdigit() else None
            type_of_work = (r.get("TypeofWork") or "").strip()
            event_ts = dt.datetime.combine(start_d, dt.time.min) if start_d is not None else None
            process_ts = dt.datetime.now(dt.UTC).replace(tzinfo=None)

            silver_rows.append(
                (
                    gid,
                    run_batch,
                    infra_yr,
                    fund_yr,
                    reg_reported,
                    reg_key,
                    prov_reported,
                    prov_key,
                    psgc_code,
                    expected_reg,
                    has_mismatch,
                    "" if has_missing_muni else muni_raw,
                    has_missing_muni,
                    (r.get("ProjectID") or "").strip(),
                    cid,
                    (r.get("ProjectDescription") or "").strip(),
                    type_of_work,
                    contractor_clean,
                    is_jv,
                    abc,
                    cost,
                    budget_var_pct,
                    start_d,
                    orig_d,
                    act_d,
                    sched_var,
                    parse_float(r.get("Latitude")),
                    parse_float(r.get("Longitude")),
                    event_ts,
                    now_ts,
                    process_ts,
                    process_ts,
                )
            )

            proj_hash = compute_record_hash(
                {
                    "region_key": reg_key,
                    "province_reported": prov_reported,
                    "psgc_province_code": psgc_code,
                    "has_psgc_region_mismatch": has_mismatch,
                    "contractor_clean": contractor_clean,
                    "type_of_work": type_of_work,
                    "abc_php": f"{abc:.2f}",
                    "contract_cost_php": f"{cost:.2f}",
                    "completion_date_actual": act_d.isoformat() if act_d else None,
                }
            )
            contractor_hash = compute_record_hash(
                {
                    "contractor_clean": contractor_clean,
                    "is_joint_venture": is_jv,
                    "region_key": reg_key,
                }
            )
            snapshot_rows.append(
                (
                    run_batch,
                    now_ts,
                    gid,
                    cid,
                    infra_yr,
                    reg_key,
                    prov_reported,
                    psgc_code,
                    has_mismatch,
                    contractor_clean,
                    is_jv,
                    type_of_work,
                    abc,
                    cost,
                    act_d,
                    proj_hash,
                    contractor_hash,
                )
            )

        tolerance = odcs_contract.slaProperties.financial_reconciliation_tolerance_php
        abc_diff = bronze_parseable_abc - (silver_total_abc + quarantine_parseable_abc)
        cost_diff = bronze_parseable_cost - (silver_total_cost + quarantine_parseable_cost)
        reconciliation = FinancialReconciliationResult(
            bronze_parseable_abc_php=bronze_parseable_abc,
            silver_abc_php=silver_total_abc,
            quarantine_parseable_abc_php=quarantine_parseable_abc,
            abc_diff_php=abc_diff,
            bronze_parseable_cost_php=bronze_parseable_cost,
            silver_cost_php=silver_total_cost,
            quarantine_parseable_cost_php=quarantine_parseable_cost,
            cost_diff_php=cost_diff,
            tolerance_php=tolerance,
            reconciled=(abs(abc_diff) <= tolerance and abs(cost_diff) <= tolerance),
        )
        if not reconciliation.reconciled:
            raise FinancialReconciliationError(
                f"Centavo financial reconciliation failed: abc_diff={abc_diff:.2f}, cost_diff={cost_diff:.2f}"
            )

        psgc_mismatch_batch = sum(1 for row in silver_rows if row[10])
        missing_muni_batch = sum(1 for row in silver_rows if row[12])
        cost_exceeds_batch = sum(1 for row in silver_rows if row[20] > row[19])

        sla_eval = evaluate_dq_sla(
            bronze_rows=len(raw_rows),
            silver_rows=len(silver_rows),
            quarantined_rows=len(quarantine_rows),
            psgc_mismatch_count=psgc_mismatch_batch,
            missing_municipality_count=missing_muni_batch,
            cost_exceeds_abc_count=cost_exceeds_batch,
            thresholds=sla_thresholds or odcs_contract.to_sla_thresholds(),
        )

        # A batch that fails an enforced gate records why, but does not reach project history, Silver, or Gold
        gate_failed = enforce_sla and sla_eval.status == "FAIL"
        awap_receipt: dict[str, Any] = {}
        status_receipt: dict[str, int] | None = None

        con.execute("BEGIN TRANSACTION")
        try:
            con.execute("DELETE FROM quarantine_records WHERE batch_id = ?", [run_batch])
            con.execute("DELETE FROM dq_findings WHERE batch_id = ?", [run_batch])
            if quarantine_rows:
                con.executemany(
                    "INSERT INTO quarantine_records VALUES (?, ?, ?, ?, ?, ?, ?)",
                    quarantine_rows,
                )
            if finding_rows:
                con.executemany(
                    "INSERT INTO dq_findings VALUES (?, ?, ?, ?, ?, ?)",
                    finding_rows,
                )

            con.execute("DELETE FROM meta_dq_runs WHERE batch_id = ?", [run_batch])
            con.execute(
                "INSERT INTO meta_dq_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    run_batch,
                    now_ts,
                    sla_eval.bronze_rows,
                    sla_eval.silver_rows,
                    sla_eval.quarantined_rows,
                    sla_eval.quarantine_rate_pct,
                    sla_eval.psgc_mismatch_count,
                    sla_eval.psgc_mismatch_pct,
                    sla_eval.missing_municipality_count,
                    sla_eval.cost_exceeds_abc_count,
                    sla_eval.cost_exceeds_abc_pct,
                    sla_eval.status,
                    json.dumps(
                        {
                            "violations": sla_eval.violations,
                            "warnings": sla_eval.warnings,
                            "financial_reconciliation": reconciliation.to_json_dict(),
                        }
                    ),
                ],
            )

            if not gate_failed:
                con.execute("DELETE FROM silver_project_snapshots WHERE batch_id = ?", [run_batch])
                # The source is a full list each time, so Silver holds exactly the valid rows of this file
                con.execute("DELETE FROM silver_flood_projects")
                if silver_rows:
                    con.executemany(
                        "INSERT INTO silver_project_snapshots VALUES (" + ",".join(["?"] * 17) + ")",
                        snapshot_rows,
                    )
                    con.executemany(
                        "INSERT INTO silver_flood_projects VALUES (" + ",".join(["?"] * 32) + ")",
                        silver_rows,
                    )
                awap_receipt = _build_gold_layer_awap(con, fail_gold_audit=fail_gold_audit)
                status_receipt = load_contract_status(
                    con, raw_dir, run_batch, normalize_region=normalize_region_key, enforce_sla=enforce_sla
                )
            con.execute("COMMIT")
        except Exception as exc:
            try:
                con.execute("ROLLBACK")
            except duckdb.TransactionException:
                pass
            con.execute(
                """
                UPDATE meta_pipeline_runs
                SET completed_at = ?, status = 'FAILED', error_message = ?
                WHERE run_id = ?
                """,
                [dt.datetime.now(dt.UTC).replace(tzinfo=None), str(exc), run_id],
            )
            if ol_emitter is not None:
                ol_emitter.emit(
                    event_type="FAIL",
                    job_name="infrapulse_medallion_build",
                    run_id=ol_run_id,
                    inputs=ol_inputs,
                    outputs=ol_outputs,
                    error_message=str(exc),
                )
            raise

        completed_ts = dt.datetime.now(dt.UTC).replace(tzinfo=None)
        final_status = "FAILED" if gate_failed else "SUCCEEDED"
        con.execute(
            """
            UPDATE meta_pipeline_runs
            SET completed_at = ?, status = ?, bronze_rows = ?, silver_rows = ?,
                quarantined_rows = ?, sla_status = ?, error_message = ?
            WHERE run_id = ?
            """,
            [
                completed_ts,
                final_status,
                len(raw_rows),
                len(silver_rows),
                len(quarantine_rows),
                sla_eval.status,
                "; ".join(sla_eval.violations) if sla_eval.violations else None,
                run_id,
            ],
        )

        if gate_failed:
            err_msg = f"Batch {run_batch} failed DQ SLA gate: {'; '.join(sla_eval.violations)}"
            if ol_emitter is not None:
                ol_emitter.emit(
                    event_type="FAIL",
                    job_name="infrapulse_medallion_build",
                    run_id=ol_run_id,
                    inputs=ol_inputs,
                    outputs=ol_outputs,
                    error_message=err_msg,
                )
            raise DQSlaViolationError(err_msg)

        sql_assertions = summarize_sql_assertions(run_warehouse_sql_assertions(con))
        if ol_emitter is not None:
            ol_emitter.emit(
                event_type="COMPLETE",
                job_name="infrapulse_medallion_build",
                run_id=ol_run_id,
                inputs=ol_inputs,
                outputs=ol_outputs,
            )

        silver_total_row = con.execute("SELECT COUNT(*) FROM silver_flood_projects").fetchone()
        psgc_total_row = con.execute(
            "SELECT COUNT(*) FROM silver_flood_projects WHERE has_psgc_region_mismatch"
        ).fetchone()
        muni_total_row = con.execute(
            "SELECT COUNT(*) FROM silver_flood_projects WHERE has_missing_municipality"
        ).fetchone()
        weather_total_row = con.execute("SELECT COUNT(*) FROM fact_weather_daily").fetchone()

        summary = {
            "run_id": run_id,
            "batch_id": run_batch,
            "odcs_contract": f"{odcs_contract.id}@{odcs_contract.version}",
            "bronze_rows": len(raw_rows),
            "silver_rows_total": int(silver_total_row[0]) if silver_total_row else 0,
            "quarantined_rows": len(quarantine_rows),
            "psgc_mismatch_rows": int(psgc_total_row[0]) if psgc_total_row else 0,
            "missing_municipality_rows": int(muni_total_row[0]) if muni_total_row else 0,
            "weather_rows": int(weather_total_row[0]) if weather_total_row else 0,
            "sla_status": sla_eval.status,
            "sla_violations": sla_eval.violations,
            "sla_warnings": sla_eval.warnings,
            "financial_reconciliation": reconciliation.to_json_dict(),
            "awap": awap_receipt,
            "sql_assertions": sql_assertions,
            "contract_status": status_receipt,
            "dlt_ingestion": dlt_receipt,
        }
        return summary
    finally:
        con.close()
