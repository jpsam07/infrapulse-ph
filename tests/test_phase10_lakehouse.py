"""Phase 10 tests: ODCS YAML, DECIMAL(18,2) reconciliation, AWAP, dlt, delta-rs + XTable, SCD2, and Cumulative mart."""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import subprocess
from decimal import Decimal
from pathlib import Path

import duckdb
import httpx
import pytest
from deltalake import DeltaTable

from infrapulse.contracts import (
    FinancialReconciliationError,
    SchemaDriftError,
    load_odcs_contract,
    validate_csv_schema,
)
from infrapulse.ingest_dlt import (
    fetch_with_backoff,
    ingest_raw_batch_dlt,
    parse_json_payloads_with_dlq,
)
from infrapulse.lakehouse import (
    export_iceberg_metadata,
    export_lakehouse_delta_and_iceberg,
    read_delta_version,
)
from infrapulse.warehouse import build_warehouse, parse_decimal
from tests.test_milestone1 import _write_real_sample_fixture

FIXTURE_TWO_SNAPSHOT = Path(__file__).resolve().parent / "fixtures" / "phase10_two_snapshot_real_rows.json"


def _write_psgc_and_weather(raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    regions = [
        {"code": "170000000", "name": "MIMAROPA Region", "regionName": "Region IV-B", "islandGroupCode": "luzon", "psgc10DigitCode": "1700000000"},
        {"code": "020000000", "name": "Cagayan Valley", "regionName": "Region II", "islandGroupCode": "luzon", "psgc10DigitCode": "0200000000"},
        {"code": "030000000", "name": "Central Luzon", "regionName": "Region III", "islandGroupCode": "luzon", "psgc10DigitCode": "0300000000"},
        {"code": "040000000", "name": "CALABARZON", "regionName": "Region IV-A", "islandGroupCode": "luzon", "psgc10DigitCode": "0400000000"},
        {"code": "050000000", "name": "Bicol Region", "regionName": "Region V", "islandGroupCode": "luzon", "psgc10DigitCode": "0500000000"},
        {"code": "010000000", "name": "Ilocos Region", "regionName": "Region I", "islandGroupCode": "luzon", "psgc10DigitCode": "0100000000"},
    ]
    provinces = [
        {"code": "175300000", "name": "Palawan", "regionCode": "170000000", "psgc10DigitCode": "1705300000"},
        {"code": "023100000", "name": "Isabela", "regionCode": "020000000", "psgc10DigitCode": "0203100000"},
        {"code": "035400000", "name": "Pampanga", "regionCode": "030000000", "psgc10DigitCode": "0305400000"},
        {"code": "031400000", "name": "Bulacan", "regionCode": "030000000", "psgc10DigitCode": "0301400000"},
        {"code": "051700000", "name": "Camarines Sur", "regionCode": "050000000", "psgc10DigitCode": "0501700000"},
        {"code": "015500000", "name": "Pangasinan", "regionCode": "010000000", "psgc10DigitCode": "0105500000"},
    ]
    weather = [
        {"region_key": "Region IV-B", "hub_city": "Puerto Princesa", "weather_date": "2024-07-01", "precipitation_mm": 62.5, "rain_mm": 62.5, "temp_max_c": 31.2},
    ]
    (raw_dir / "psgc_regions.json").write_text(json.dumps(regions), encoding="utf-8")
    (raw_dir / "psgc_provinces.json").write_text(json.dumps(provinces), encoding="utf-8")
    (raw_dir / "open_meteo_daily.json").write_text(json.dumps(weather), encoding="utf-8")


def _write_snapshot_csv(raw_dir: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    with (raw_dir / "bettergov_flood_control.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def test_odcs_yaml_contract_loading_and_drift() -> None:
    contract = load_odcs_contract()
    assert contract.kind == "DataContract"
    assert contract.id == "infrapulse-bettergov-flood-control"
    required = contract.required_columns("bettergov_flood_control")
    assert "ContractCost" in required
    assert "ABC" in required
    assert contract.slaProperties.financial_reconciliation_tolerance_php == Decimal("0.00")

    with pytest.raises(SchemaDriftError, match="infrapulse-bettergov-flood-control"):
        validate_csv_schema(["GlobalID", "ContractID"])


def test_decimal_parsing_and_centavo_reconciliation(tmp_path: Path) -> None:
    assert parse_decimal("48,249,914.4") == Decimal("48249914.40")
    assert parse_decimal("₱17,961,569.07") == Decimal("17961569.07")
    assert parse_decimal("N/A") is None
    assert parse_decimal("not-a-number") is None

    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    summary = build_warehouse(raw_dir, db_path, batch_id="dec-batch-1")
    recon = summary["financial_reconciliation"]
    assert recon["reconciled"] is True
    assert recon["abc_diff_php"] == "0.00"
    assert recon["cost_diff_php"] == "0.00"
    assert summary["sql_assertions"]["all_passed"] is True

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        dtypes = dict(
            con.execute(
                "SELECT column_name, data_type FROM duckdb_columns() "
                "WHERE table_name = 'silver_flood_projects' AND column_name IN ('abc_php', 'contract_cost_php')"
            ).fetchall()
        )
        assert dtypes == {"abc_php": "DECIMAL(18,2)", "contract_cost_php": "DECIMAL(18,2)"}
    finally:
        con.close()


def test_awap_rollback_preserves_prior_valid_gold(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    # First valid publish
    first = build_warehouse(raw_dir, db_path, batch_id="awap-good-1")
    assert first["awap"]["awap_status"] == "PUBLISHED"
    expected_cost = first["awap"]["gold_total_cost_php"]

    # Second run fails post-write Gold audit -> must roll back and leave production Gold intact
    with pytest.raises(FinancialReconciliationError, match="AWAP post-write Gold audit failed"):
        build_warehouse(raw_dir, db_path, batch_id="awap-bad-2", fail_gold_audit=True)

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        gold_cost = con.execute("SELECT SUM(contract_cost_php) FROM fact_flood_projects").fetchone()[0]
        assert f"{gold_cost:.2f}" == expected_cost
        status = con.execute(
            "SELECT status FROM meta_pipeline_runs WHERE batch_id = 'awap-bad-2'"
        ).fetchone()[0]
        assert status == "FAILED"
    finally:
        con.close()


def test_dlt_ingestion_idempotency_backoff_and_dlq(tmp_path: Path) -> None:
    # 1. Bounded HTTP 429 exponential backoff
    attempts = {"count": 0}
    sleeps: list[float] = []

    def flaky_get(url: str) -> httpx.Response:
        attempts["count"] += 1
        req = httpx.Request("GET", url)
        if attempts["count"] < 3:
            return httpx.Response(429, request=req, text="rate limited")
        return httpx.Response(200, request=req, json={"ok": True})

    resp = fetch_with_backoff(
        "https://example.org/api",
        requester=flaky_get,
        max_retries=3,
        base_delay_seconds=0.01,
        sleep_fn=sleeps.append,
    )
    assert resp.status_code == 200
    assert attempts["count"] == 3
    assert len(sleeps) == 2

    # 2. Poison-pill JSONL dead-letter queue
    dlq_file = tmp_path / "dlq.jsonl"
    valid, bad_cnt = parse_json_payloads_with_dlq(
        ['{"id": 1}', "{malformed json", "42"],
        dlq_file,
        batch_id="dlq-test",
    )
    assert valid == [{"id": 1}]
    assert bad_cnt == 2
    assert len(dlq_file.read_text(encoding="utf-8").splitlines()) == 2

    # 3. Hermetic dlt merge ingestion + idempotent rerun
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "dlt.duckdb"
    _write_real_sample_fixture(raw_dir)

    r1 = ingest_raw_batch_dlt(raw_dir, db_path, work_dir=tmp_path, batch_id="dlt-1")
    r2 = ingest_raw_batch_dlt(raw_dir, db_path, work_dir=tmp_path, batch_id="dlt-2")
    # Fixture has 5 rows with 1 duplicate GlobalID -> 4 unique rows merged, 1 routed to DLQ per run
    assert r1["dlt_loaded_rows"] == 4
    assert r1["dlq_rows"] == 1
    assert r2["dlt_loaded_rows"] == 4


def test_delta_rs_time_travel_and_xtable_iceberg_export(tmp_path: Path) -> None:
    fixture = json.loads(FIXTURE_TWO_SNAPSHOT.read_text(encoding="utf-8"))
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "lakehouse.duckdb"
    lakehouse_dir = tmp_path / "lakehouse"
    _write_psgc_and_weather(raw_dir)

    # Version 0: Snapshot 1 (24EE0036 in ISABELA)
    _write_snapshot_csv(raw_dir, fixture["headers"], fixture["snapshot_1"])
    build_warehouse(
        raw_dir,
        db_path,
        batch_id="snap-1",
        ingestion_ts=dt.datetime(2026, 1, 1, 0, 0, 0, tzinfo=dt.UTC),
    )
    exp0 = export_lakehouse_delta_and_iceberg(db_path, lakehouse_dir)
    silver_path = lakehouse_dir / "silver" / "silver_flood_projects"
    assert exp0["tables"]["silver.silver_flood_projects"]["version"] == 0
    assert (silver_path / "_delta_log").is_dir()

    # Version 1: Snapshot 2 (24EE0036 corrected to PALAWAN)
    _write_snapshot_csv(raw_dir, fixture["headers"], fixture["snapshot_2"])
    build_warehouse(
        raw_dir,
        db_path,
        batch_id="snap-2",
        ingestion_ts=dt.datetime(2026, 2, 1, 0, 0, 0, tzinfo=dt.UTC),
    )
    exp1 = export_lakehouse_delta_and_iceberg(db_path, lakehouse_dir)
    assert exp1["tables"]["silver.silver_flood_projects"]["version"] == 1

    # Time travel: version 0 has ISABELA, version 1 has PALAWAN, both preserve exact Decimal
    cols0, rows0 = read_delta_version(silver_path, version=0)
    cols1, rows1 = read_delta_version(silver_path, version=1)
    by_cid0 = {dict(zip(cols0, r, strict=True))["contract_id"]: dict(zip(cols0, r, strict=True)) for r in rows0}
    by_cid1 = {dict(zip(cols1, r, strict=True))["contract_id"]: dict(zip(cols1, r, strict=True)) for r in rows1}
    assert by_cid0["24EE0036"]["province_reported"] == "ISABELA"
    assert by_cid1["24EE0036"]["province_reported"] == "PALAWAN"
    assert by_cid1["24EE0036"]["contract_cost_php"] == Decimal("48249914.40")

    # Iceberg metadata export shares Parquet files with zero duplicated Parquet bytes
    iceberg_receipt = export_iceberg_metadata(silver_path, prefer_xtable_cli=False)
    assert iceberg_receipt["duplicated_parquet_bytes"] == 0
    assert Path(iceberg_receipt["iceberg_metadata_file"]).is_file()
    delta_files = set(DeltaTable(str(silver_path)).file_uris())
    assert set(iceberg_receipt["shared_parquet_files"]) == delta_files


def test_real_data_scd2_and_cumulative_marts_via_dbt(tmp_path: Path) -> None:
    fixture = json.loads(FIXTURE_TWO_SNAPSHOT.read_text(encoding="utf-8"))
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "scd2_cum.duckdb"
    _write_psgc_and_weather(raw_dir)

    # Batch 1: original real rows (24EE0036 = ISABELA)
    _write_snapshot_csv(raw_dir, fixture["headers"], fixture["snapshot_1"])
    build_warehouse(
        raw_dir,
        db_path,
        batch_id="batch-2026-01",
        ingestion_ts=dt.datetime(2026, 1, 1, 0, 0, 0, tzinfo=dt.UTC),
    )

    # Batch 2: real-row revision (24EE0036 = PALAWAN)
    _write_snapshot_csv(raw_dir, fixture["headers"], fixture["snapshot_2"])
    build_warehouse(
        raw_dir,
        db_path,
        batch_id="batch-2026-02",
        ingestion_ts=dt.datetime(2026, 2, 1, 0, 0, 0, tzinfo=dt.UTC),
    )

    # Batch 3: unchanged rerun of Snapshot 2 -> must NOT create duplicate SCD2 rows
    build_warehouse(
        raw_dir,
        db_path,
        batch_id="batch-2026-03",
        ingestion_ts=dt.datetime(2026, 3, 1, 0, 0, 0, tzinfo=dt.UTC),
    )

    repo_root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["INFRAPULSE_DB_PATH"] = str(db_path)
    proc = subprocess.run(
        [
            "uv",
            "run",
            "dbt",
            "build",
            "--project-dir",
            str(repo_root / "dbt"),
            "--profiles-dir",
            str(repo_root / "dbt"),
        ],
        cwd=str(repo_root),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"dbt build failed:\n{proc.stdout}\n{proc.stderr}"

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        # 1. SCD2 check on 24EE0036: exactly 2 versions (v1 ISABELA closed, v2 PALAWAN current)
        scd_rows = con.execute(
            """
            SELECT version_number, province_reported, has_psgc_region_mismatch, valid_from, valid_to, is_current
            FROM main_dbt_marts.dim_project_status_scd2
            WHERE contract_id = '24EE0036'
            ORDER BY version_number
            """
        ).fetchall()
        assert len(scd_rows) == 2
        assert scd_rows[0][0] == 1
        assert scd_rows[0][1] == "ISABELA"
        assert scd_rows[0][2] is True
        assert scd_rows[0][5] is False
        assert scd_rows[1][0] == 2
        assert scd_rows[1][1] == "PALAWAN"
        assert scd_rows[1][2] is False
        assert scd_rows[1][4] is None
        assert scd_rows[1][5] is True
        assert scd_rows[0][4] == scd_rows[1][3]  # Non-overlapping contiguous boundary

        # Unchanged CDC contracts across all 3 batches have exactly 1 SCD2 version each
        cdc_versions = con.execute(
            """
            SELECT COUNT(*) FROM main_dbt_marts.dim_project_status_scd2
            WHERE contractor_clean = 'CDC CONSTRUCTION & SUPPLIES'
            """
        ).fetchone()[0]
        assert cdc_versions == 4

        # 2. Cumulative mart check on CDC CONSTRUCTION & SUPPLIES (active 2021..2024, inactive 2025)
        cum_rows = con.execute(
            """
            SELECT infra_year, annual_project_count, cumulative_project_count,
                   cumulative_contract_cost_php, active_years_bitmask, active_years_count,
                   LENGTH(annual_awards_history)
            FROM main_dbt_marts.cum_contractor_annual_awards
            WHERE contractor_clean = 'CDC CONSTRUCTION & SUPPLIES'
            ORDER BY infra_year
            """
        ).fetchall()
        # Present for 2021, 2022, 2023, 2024, and carried into inactive 2025
        assert [r[0] for r in cum_rows] == [2021, 2022, 2023, 2024, 2025]
        # At 2024: active 4 consecutive years -> bitmask 0b1111 = 15
        assert cum_rows[3][2] == 4
        assert cum_rows[3][4] == 0b1111
        assert cum_rows[3][5] == 4
        assert cum_rows[3][6] == 4
        # At 2025 (inactive year): 0 annual projects, cumulative cost preserved, bitmask shifted to 0b11110 = 30
        assert cum_rows[4][1] == 0
        assert cum_rows[4][2] == 4
        assert cum_rows[4][3] == cum_rows[3][3]
        assert cum_rows[4][4] == 0b11110
        assert cum_rows[4][5] == 4
    finally:
        con.close()
