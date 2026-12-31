"""Partitioned Parquet lakehouse exports, BI CSVs, and compact static Gold JSON bundles."""

from __future__ import annotations

import datetime as dt
import json
import shutil
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

from infrapulse.eda import compute_eda_report
from infrapulse.lineage import write_lineage_manifest


def _sql_quote(path: Path) -> str:
    return "'" + str(path.resolve()).replace("'", "''") + "'"


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj)
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def export_bi_artifacts(
    db_path: Path,
    export_dir: Path,
    raw_dir: Path | None = None,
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

        # 4. BI CSV exports
        csv_targets = (
            "v_kpi_regional_summary",
            "v_kpi_contractor_concentration",
            "v_kpi_rainfall_vs_spend",
            "meta_dq_runs",
            "quarantine_projects",
        )
        for view_name in csv_targets:
            out_csv = csv_dir / f"{view_name}.csv"
            con.execute(
                f"COPY {view_name} TO {_sql_quote(out_csv)} (HEADER, DELIMITER ',')"
            )

        # 5. Compact Gold JSON snapshot for Phase 5 static web app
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
                f"SELECT {', '.join(regional_cols)} FROM v_kpi_regional_summary"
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
                f"SELECT {', '.join(contractor_cols)} FROM v_kpi_contractor_concentration LIMIT 50"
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
                f"SELECT {', '.join(rainfall_cols)} FROM v_kpi_rainfall_vs_spend"
            ).fetchall()
        ]

        top_region_contract_rows = con.execute(
            """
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
                FROM silver_flood_projects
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
            """
            SELECT
                COUNT(*) AS project_count,
                ROUND(COALESCE(SUM(contract_cost_php), 0), 2) AS total_contract_cost_php,
                SUM(CASE WHEN has_psgc_region_mismatch THEN 1 ELSE 0 END) AS psgc_mismatch_count,
                SUM(CASE WHEN has_missing_municipality THEN 1 ELSE 0 END) AS missing_municipality_count,
                SUM(CASE WHEN contract_cost_php > abc_php THEN 1 ELSE 0 END) AS cost_exceeds_abc_count,
                MIN(infra_year) AS min_year,
                MAX(infra_year) AS max_year
            FROM silver_flood_projects
            """
        ).fetchone()
        assert totals_row is not None

        national_hhi = contractor_rows[0]["national_hhi"] if contractor_rows else 0.0
        manifest_data: dict[str, Any] | None = None
        if raw_dir and (raw_dir / "manifest.json").is_file():
            manifest_data = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))

        summary_payload = {
            "exported_at_utc": dt.datetime.now(dt.UTC).isoformat(),
            "totals": {
                "project_count": int(totals_row[0]),
                "total_contract_cost_php": float(totals_row[1]),
                "psgc_mismatch_count": int(totals_row[2]),
                "missing_municipality_count": int(totals_row[3]),
                "cost_exceeds_abc_count": int(totals_row[4]),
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
            f"SELECT {', '.join(proj_cols)} FROM silver_flood_projects ORDER BY contract_cost_php DESC"
        ).fetchall()
        projects_payload = {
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
                "SELECT rule_name, severity, COUNT(*) FROM dq_findings GROUP BY 1, 2 ORDER BY 3 DESC"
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
                "SELECT batch_id, global_id, contract_id, rule_name, reason FROM quarantine_projects LIMIT 100"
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

        # 7. Column-level lineage manifest
        lineage_path = write_lineage_manifest(export_dir / "lineage_manifest.json")

        # 8. Phase 12 Hybrid Search IR eval + governance receipts for static $0 web app
        search_baseline_path = Path("eval/search_baseline.json")
        ir_eval_data: dict[str, Any] = {}
        if search_baseline_path.is_file():
            ir_eval_data = json.loads(search_baseline_path.read_text(encoding="utf-8"))
        search_eval_payload = {
            "exported_at_utc": dt.datetime.now(dt.UTC).isoformat(),
            "ir_eval": {
                "provider": ir_eval_data.get("provider", "offline_hash_128"),
                "corpus_size": ir_eval_data.get("corpus_size", 0),
                "query_count": ir_eval_data.get("query_count", 0),
                "rrf_k": ir_eval_data.get("rrf_k", 60),
                "recall_at_5": ir_eval_data.get("recall_at_5", 0.0),
                "mrr": ir_eval_data.get("mrr", 0.0),
                "ndcg_at_5": ir_eval_data.get("ndcg_at_5", 0.0),
                "sample_queries": ir_eval_data.get("per_query", [])[:6],
            },
            "governance": {
                "odcs_contract": "contracts/bettergov_flood_control.odcs.yaml",
                "monetary_precision": "DECIMAL(18, 2) with 0.00 PHP centavo reconciliation",
                "lakehouse_formats": ["Delta Lake (delta-rs)", "Apache Iceberg v2 metadata (zero-copy)"],
                "openlineage_spec": "OpenLineage v2 START/COMPLETE/FAIL with schema + columnLineage facets",
                "opa_policy": "policies/opa/lakehouse_access.rego (public_viewer, auditor, platform_admin)",
                "iac_provider": "infra/opentofu/ (MPL-2.0 OpenTofu for SeaweedFS S3 buckets)",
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
            "parquet_bronze": str(bronze_proj_pq),
            "parquet_silver_dir": str(silver_part_dir),
            "parquet_gold_fact_dir": str(fact_part_dir),
            "csv_count": len(csv_targets),
            "web_projects_exported": len(proj_rows),
            "web_eda_json": str(eda_json_path),
            "web_search_eval_json": str(search_eval_path),
            "lineage_manifest": str(lineage_path),
        }
    finally:
        con.close()
