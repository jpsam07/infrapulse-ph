"""Partitioned Parquet lakehouse exports, BI CSVs, and compact static Gold JSON bundles."""

from __future__ import annotations

import csv
import datetime as dt
import json
import shutil
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

from infrapulse.contract_status import export_unfinished_contracts
from infrapulse.eda import compute_eda_report
from infrapulse.fetch import newest_edit_date
from infrapulse.lineage import write_lineage_manifest
from infrapulse.ml_risk import DEFAULT_ML_BASELINE_PATH, train_and_evaluate_delay_risk
from infrapulse.semantic import resolve_serving_relations
from infrapulse.stats import compute_inferential_stats_report
from infrapulse.warehouse import PUBLISHED_BATCH_SQL


def _sql_quote(path: Path) -> str:
    return "'" + str(path.resolve()).replace("'", "''") + "'"


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj)
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _source_last_edited(raw_dir: Path | None) -> str | None:
    """Return the newest edit date in the downloaded DPWH CSV."""
    csv_path = raw_dir / "bettergov_flood_control.csv" if raw_dir else None
    if csv_path is None or not csv_path.is_file():
        return None
    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        return newest_edit_date(list(csv.DictReader(fh)))


def export_bi_artifacts(
    db_path: Path,
    export_dir: Path,
    raw_dir: Path | None = None,
    *,
    require_dbt: bool = False,
) -> dict[str, Any]:
    """Export partitioned Parquet, BI CSVs, column lineage, and compact Gold web JSON."""
    export_dir.mkdir(parents=True, exist_ok=True)
    bronze_dir = export_dir / "bronze"
    silver_dir = export_dir / "silver"
    gold_dir = export_dir / "gold"
    csv_dir = export_dir / "csv"
    web_dir = export_dir / "web"

    for d in (bronze_dir, silver_dir, gold_dir, csv_dir, web_dir):
        d.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        last_run = con.execute("SELECT status FROM meta_pipeline_runs ORDER BY rowid DESC LIMIT 1").fetchone()
        if raw_dir and last_run and last_run[0] != "SUCCEEDED":
            # Publishing the details of files that are not in Gold would make the next refresh skip them
            raise RuntimeError(f"The last build did not succeed, so Gold does not hold the files in {raw_dir}. Build again first.")
        relations = resolve_serving_relations(con, require_dbt=require_dbt)
        semantic_source = relations["semantic_source"]
        reg_rel = relations["regional_summary"]
        con_rel = relations["contractor_concentration"]
        rain_rel = relations["rainfall_vs_spend"]
        proj_rel = relations["projects_serving"]
        using_dbt_obt = semantic_source == "dbt_gold_marts"
        # 1. Bronze Parquet
        bronze_proj_pq = bronze_dir / "bronze_flood_projects.parquet"
        con.execute(
            f"COPY bronze_flood_projects TO {_sql_quote(bronze_proj_pq)} (FORMAT PARQUET)"
        )

        # 2. Silver Partitioned Parquet (by infra_year)
        silver_part_dir = silver_dir / "silver_flood_projects"
        if silver_part_dir.exists():
            shutil.rmtree(silver_part_dir)
        con.execute(
            f"""
            COPY (
                SELECT *, COALESCE(CAST(infra_year AS VARCHAR), 'unknown') AS partition_year
                FROM silver_flood_projects
            ) TO {_sql_quote(silver_part_dir)}
            (FORMAT PARQUET, PARTITION_BY (partition_year), OVERWRITE_OR_IGNORE 1)
            """
        )

        # 3. Gold Star Schema Parquet (fact partitioned by infra_year + dimensions)
        fact_part_dir = gold_dir / "fact_flood_projects"
        if fact_part_dir.exists():
            shutil.rmtree(fact_part_dir)
        con.execute(
            f"""
            COPY (
                SELECT *, COALESCE(CAST(infra_year AS VARCHAR), 'unknown') AS partition_year
                FROM fact_flood_projects
            ) TO {_sql_quote(fact_part_dir)}
            (FORMAT PARQUET, PARTITION_BY (partition_year), OVERWRITE_OR_IGNORE 1)
            """
        )
        for tbl in ("dim_location_psgc", "dim_contractor", "dim_date", "fact_weather_daily"):
            out_pq = gold_dir / f"{tbl}.parquet"
            con.execute(f"COPY {tbl} TO {_sql_quote(out_pq)} (FORMAT PARQUET)")

        obt_pq_path: str | None = None
        if using_dbt_obt:
            obt_pq = gold_dir / "obt_flood_control_serving.parquet"
            con.execute(f"COPY {proj_rel} TO {_sql_quote(obt_pq)} (FORMAT PARQUET)")
            obt_pq_path = str(obt_pq)

        # 4. BI CSV exports (backed by governed dbt Gold marts when materialized)
        csv_targets = (
            ("v_kpi_regional_summary", reg_rel),
            ("v_kpi_contractor_concentration", con_rel),
            ("v_kpi_rainfall_vs_spend", rain_rel),
            ("meta_dq_runs", "meta_dq_runs"),
            ("quarantine_projects", "quarantine_projects"),
        )
        for csv_stem, relation_name in csv_targets:
            out_csv = csv_dir / f"{csv_stem}.csv"
            con.execute(
                f"COPY {relation_name} TO {_sql_quote(out_csv)} (HEADER, DELIMITER ',')"
            )

        # 5. Compact Gold JSON snapshot for static web app
        regional_cols = [
            "region_key",
            "project_count",
            "total_contract_cost_php",
            "avg_contract_cost_php",
            "avg_budget_variance_pct",
            "avg_schedule_variance_days",
            "psgc_mismatch_count",
            "psgc_mismatch_pct",
            "missing_municipality_count",
            "national_spend_share_pct",
            "spend_rank",
        ]
        regional_rows = [
            dict(zip(regional_cols, row, strict=True))
            for row in con.execute(
                f"SELECT {', '.join(regional_cols)} FROM {reg_rel}"
            ).fetchall()
        ]

        contractor_cols = [
            "contractor_clean",
            "is_joint_venture",
            "project_count",
            "total_contract_cost_php",
            "spend_share_pct",
            "cumulative_spend_pct",
            "national_hhi",
        ]
        contractor_rows = [
            dict(zip(contractor_cols, row, strict=True))
            for row in con.execute(
                f"SELECT {', '.join(contractor_cols)} FROM {con_rel} LIMIT 50"
            ).fetchall()
        ]

        rainfall_cols = [
            "region_key",
            "infra_year",
            "project_count",
            "total_contract_cost_php",
            "annual_precipitation_mm",
            "heavy_rain_days",
        ]
        rainfall_rows = [
            dict(zip(rainfall_cols, row, strict=True))
            for row in con.execute(
                f"SELECT {', '.join(rainfall_cols)} FROM {rain_rel}"
            ).fetchall()
        ]

        top_region_contract_rows = con.execute(
            f"""
            SELECT
                region_key,
                contract_id,
                province_reported,
                infra_year,
                ROUND(contract_cost_php / 1e6, 2) AS contract_cost_php_m,
                ROUND(budget_variance_pct, 2) AS budget_variance_pct,
                has_psgc_region_mismatch,
                LEFT(project_description, 70) AS description
            FROM (
                SELECT
                    region_key,
                    contract_id,
                    province_reported,
                    infra_year,
                    contract_cost_php,
                    budget_variance_pct,
                    has_psgc_region_mismatch,
                    project_description,
                    ROW_NUMBER() OVER (
                        PARTITION BY region_key
                        ORDER BY contract_cost_php DESC, contract_id ASC
                    ) AS rn
                FROM {proj_rel}
            )
            WHERE rn <= 5
            ORDER BY region_key, rn
            """
        ).fetchall()
        top_contracts_by_region: dict[str, list[dict[str, Any]]] = {}
        for row in top_region_contract_rows:
            reg_key = str(row[0])
            top_contracts_by_region.setdefault(reg_key, []).append(
                {
                    "contract_id": str(row[1]),
                    "province_reported": str(row[2]),
                    "infra_year": int(row[3]) if row[3] is not None else None,
                    "contract_cost_php_m": float(row[4]),
                    "budget_variance_pct": float(row[5]),
                    "has_psgc_region_mismatch": bool(row[6]),
                    "description": str(row[7]),
                }
            )

        totals_row = con.execute(
            f"""
            SELECT
                COUNT(*) AS project_count,
                ROUND(COALESCE(SUM(contract_cost_php), 0), 2) AS total_contract_cost_php,
                SUM(CASE WHEN has_psgc_region_mismatch THEN 1 ELSE 0 END) AS psgc_mismatch_count,
                SUM(CASE WHEN has_missing_municipality THEN 1 ELSE 0 END) AS missing_municipality_count,
                SUM(CASE WHEN contract_cost_php > abc_php THEN 1 ELSE 0 END) AS cost_exceeds_abc_count,
                MIN(infra_year) AS min_year,
                MAX(infra_year) AS max_year,
                SUM(CASE WHEN contract_cost_php > abc_php * 1.01 THEN 1 ELSE 0 END) AS material_over_abc_count,
                COUNT(DISTINCT contract_id) AS contract_count,
                MIN(completion_date_actual) AS completion_window_start,
                MAX(completion_date_actual) AS completion_window_end
            FROM {proj_rel}
            """
        ).fetchone()
        assert totals_row is not None

        national_hhi = contractor_rows[0]["national_hhi"] if contractor_rows else 0.0
        manifest_data: dict[str, Any] | None = None
        if raw_dir and (raw_dir / "manifest.json").is_file():
            manifest_data = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))

        summary_payload = {
            "exported_at_utc": dt.datetime.now(dt.UTC).isoformat(),
            "source_last_edited": _source_last_edited(raw_dir),
            "semantic_source": semantic_source,
            "totals": {
                "project_count": int(totals_row[0]),
                "contract_count": int(totals_row[8]),
                "completion_window_start": totals_row[9],
                "completion_window_end": totals_row[10],
                "total_contract_cost_php": float(totals_row[1]),
                "psgc_mismatch_count": int(totals_row[2]),
                "missing_municipality_count": int(totals_row[3]),
                "cost_exceeds_abc_count": int(totals_row[4]),
                "material_over_abc_count": int(totals_row[7]),
                "min_year": totals_row[5],
                "max_year": totals_row[6],
                "national_hhi": float(national_hhi),
            },
            "regional_summary": regional_rows,
            "top_contractors": contractor_rows,
            "rainfall_vs_spend": rainfall_rows,
            "top_contracts_by_region": top_contracts_by_region,
            "provenance": manifest_data,
        }
        (web_dir / "summary.json").write_text(
            json.dumps(summary_payload, separators=(",", ":"), default=_json_default), encoding="utf-8"
        )

        if raw_dir and (raw_dir / "refresh.json").is_file():
            shutil.copyfile(raw_dir / "refresh.json", web_dir / "refresh.json")

        if semantic_source == "dbt_gold_marts":
            export_unfinished_contracts(con, web_dir, _json_default)

        # Compact project records for client-side explorer
        proj_cols = [
            "global_id",
            "contract_id",
            "infra_year",
            "region_key",
            "province_reported",
            "psgc_expected_region_key",
            "municipality_clean",
            "project_description",
            "type_of_work",
            "contractor_clean",
            "abc_php",
            "contract_cost_php",
            "budget_variance_pct",
            "has_psgc_region_mismatch",
            "has_missing_municipality",
        ]
        proj_rows = con.execute(
            f"SELECT {', '.join(proj_cols)} FROM {proj_rel} ORDER BY contract_cost_php DESC"
        ).fetchall()
        projects_payload = {
            "semantic_source": semantic_source,
            "columns": proj_cols,
            "rows": [list(r) for r in proj_rows],
        }
        (web_dir / "projects.json").write_text(
            json.dumps(projects_payload, separators=(",", ":"), default=_json_default), encoding="utf-8"
        )

        # DQ runs + findings summary for Data Quality Monitor
        dq_run_cols = [
            "batch_id",
            "evaluated_at",
            "bronze_rows",
            "silver_rows",
            "quarantined_rows",
            "quarantine_rate_pct",
            "psgc_mismatch_count",
            "psgc_mismatch_pct",
            "missing_municipality_count",
            "cost_exceeds_abc_count",
            "cost_exceeds_abc_pct",
            "sla_status",
            "sla_messages_json",
        ]
        dq_runs = [
            {
                col: (val.isoformat() if hasattr(val, "isoformat") else val)
                for col, val in zip(dq_run_cols, row, strict=True)
            }
            for row in con.execute(
                f"SELECT {', '.join(dq_run_cols)} FROM meta_dq_runs ORDER BY evaluated_at DESC LIMIT 20"
            ).fetchall()
        ]
        dq_rule_counts = [
            {"rule_name": r[0], "severity": r[1], "count": int(r[2])}
            for r in con.execute(
                f"""
                SELECT rule_name, severity, COUNT(*)
                FROM dq_findings
                WHERE batch_id = ({PUBLISHED_BATCH_SQL})
                GROUP BY 1, 2
                ORDER BY 3 DESC, 1
                """
            ).fetchall()
        ]
        quarantine_sample = [
            {
                "batch_id": r[0],
                "global_id": r[1],
                "contract_id": r[2],
                "rule_name": r[3],
                "reason": r[4],
            }
            for r in con.execute(
                f"""
                SELECT batch_id, global_id, contract_id, rule_name, reason
                FROM quarantine_projects
                WHERE batch_id = ({PUBLISHED_BATCH_SQL})
                LIMIT 100
                """
            ).fetchall()
        ]
        (web_dir / "dq.json").write_text(
            json.dumps(
                {
                    "runs": dq_runs,
                    "rule_counts": dq_rule_counts,
                    "quarantine_sample": quarantine_sample,
                },
                indent=2,
                default=_json_default,
            ),
            encoding="utf-8",
        )

        # 6. Typed Phase 8 statistical EDA receipt bundle for Marimo and web Story tab
        eda_report = compute_eda_report(db_path, raw_dir=raw_dir)
        eda_json_path = web_dir / "eda.json"
        eda_json_path.write_text(
            eda_report.model_dump_json(indent=2),
            encoding="utf-8",
        )

        # 6b. Deterministic inferential statistics bundle (stats.json)
        stats_report = compute_inferential_stats_report(
            db_path,
            n_bootstrap=400,
            n_permutations=200,
        )
        stats_json_path = web_dir / "stats.json"
        stats_json_path.write_text(
            stats_report.model_dump_json(indent=2),
            encoding="utf-8",
        )

        # 6c. Classical Tabular ML Severe Delay Risk bundle (ml_risk.json)
        ml_json_path = web_dir / "ml_risk.json"
        if len(proj_rows) >= 50:
            try:
                ml_report = train_and_evaluate_delay_risk(db_path=db_path)
                ml_json_path.write_text(ml_report.model_dump_json(indent=2), encoding="utf-8")
            except Exception:
                if DEFAULT_ML_BASELINE_PATH.is_file():
                    shutil.copy2(DEFAULT_ML_BASELINE_PATH, ml_json_path)
        elif DEFAULT_ML_BASELINE_PATH.is_file():
            shutil.copy2(DEFAULT_ML_BASELINE_PATH, ml_json_path)

        # 7. Column-level lineage manifest
        lineage_path = write_lineage_manifest(export_dir / "lineage_manifest.json")

        # 8. Hybrid Search IR eval + governance receipts for static $0 web app
        search_baseline_path = Path("eval/search_baseline.json")
        ir_eval_data: dict[str, Any] = {}
        if search_baseline_path.is_file():
            ir_eval_data = json.loads(search_baseline_path.read_text(encoding="utf-8"))
        search_eval_payload = {
            "exported_at_utc": dt.datetime.now(dt.UTC).isoformat(),
            "ir_eval": {
                "provider": ir_eval_data.get("provider", "offline_tfidf_svd_64"),
                "corpus_source": ir_eval_data.get("corpus_source", "duckdb_full_corpus"),
                "corpus_size": ir_eval_data.get("corpus_size", 0),
                "query_count": ir_eval_data.get("query_count", 0),
                "rrf_k": ir_eval_data.get("rrf_k", 60),
                "recall_at_5": ir_eval_data.get("recall_at_5", 0.0),
                "mrr": ir_eval_data.get("mrr", 0.0),
                "ndcg_at_5": ir_eval_data.get("ndcg_at_5", 0.0),
                "comparison": ir_eval_data.get("comparison", {}),
                "sample_queries": ir_eval_data.get("per_query", [])[:6],
            },
            "governance": {
                "odcs_contract": "contracts/bettergov_flood_control.odcs.yaml",
                "monetary_precision": "DECIMAL(18, 2) with 0.00 PHP centavo reconciliation",
                "lakehouse_formats": ["Delta Lake (delta-rs)", "Apache Iceberg v2 metadata (zero-copy)"],
                "openlineage_spec": "OpenLineage v2 START/COMPLETE/FAIL with schema + columnLineage facets",
                "api_access": "X-API-Key required for reviews, quarantine, LLM triage, and retraining (ADR-0018)",
                "oltp_vector_store": "SQLAlchemy 2.0 + Alembic (SQLite Tier 1 / PostgreSQL 17 + pgvector HNSW Tier 2)",
                "ml_tracking": "Delta-pinned Parquet feature snapshots + MLflow OSS",
            },
        }
        search_eval_path = web_dir / "search_eval.json"
        search_eval_path.write_text(
            json.dumps(search_eval_payload, indent=2, default=_json_default),
            encoding="utf-8",
        )

        return {
            "export_dir": str(export_dir),
            "semantic_source": semantic_source,
            "parquet_bronze": str(bronze_proj_pq),
            "parquet_silver_dir": str(silver_part_dir),
            "parquet_gold_fact_dir": str(fact_part_dir),
            "parquet_gold_obt": obt_pq_path,
            "csv_count": len(csv_targets),
            "web_projects_exported": len(proj_rows),
            "web_eda_json": str(eda_json_path),
            "web_stats_json": str(stats_json_path),
            "web_ml_risk_json": str(ml_json_path) if ml_json_path.is_file() else None,
            "web_search_eval_json": str(search_eval_path),
            "lineage_manifest": str(lineage_path),
        }
    finally:
        con.close()
