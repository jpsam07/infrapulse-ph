"""Governed dbt Gold semantic serving resolver and Reverse ETL human-review feedback sync (ADR-0013)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import duckdb

from infrapulse.stores import ReviewStore, build_review_store

DBT_MARTS_SCHEMA = "main_dbt_marts"
DEFAULT_FEEDBACK_JSONL_PATH = Path("eval/feedback_labels.jsonl")

REQUIRED_DBT_MARTS = (
    "mart_regional_summary",
    "mart_contractor_concentration",
    "mart_rainfall_vs_spend",
    "obt_flood_control_serving",
    "gold_verified_work_type_overrides",
    "fct_contract_status",
    "mart_contract_status_summary",
)


def _list_schema_tables(con: duckdb.DuckDBPyConnection, schema_name: str) -> set[str]:
    rows = con.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = ?
        """,
        [schema_name],
    ).fetchall()
    return {str(r[0]) for r in rows}


def resolve_serving_relations(
    con: duckdb.DuckDBPyConnection,
    *,
    require_dbt: bool = False,
) -> dict[str, str]:
    """Resolve serving relations, preferring governed dbt Gold marts over legacy warehouse views."""
    dbt_tables = _list_schema_tables(con, DBT_MARTS_SCHEMA)
    missing = [tbl for tbl in REQUIRED_DBT_MARTS if tbl not in dbt_tables]

    if not missing:
        return {
            "semantic_source": "dbt_gold_marts",
            "regional_summary": f"{DBT_MARTS_SCHEMA}.mart_regional_summary",
            "contractor_concentration": f"{DBT_MARTS_SCHEMA}.mart_contractor_concentration",
            "rainfall_vs_spend": f"{DBT_MARTS_SCHEMA}.mart_rainfall_vs_spend",
            "projects_serving": f"{DBT_MARTS_SCHEMA}.obt_flood_control_serving",
            "work_type_overrides": f"{DBT_MARTS_SCHEMA}.gold_verified_work_type_overrides",
        }

    if require_dbt:
        raise RuntimeError(
            "Governed dbt Gold marts are missing "
            f"({', '.join(missing)}). Run `uv run dbt build --project-dir dbt --profiles-dir dbt` first."
        )

    return {
        "semantic_source": "warehouse_fallback",
        "regional_summary": "v_kpi_regional_summary",
        "contractor_concentration": "v_kpi_contractor_concentration",
        "rainfall_vs_spend": "v_kpi_rainfall_vs_spend",
        "projects_serving": "silver_flood_projects",
        "work_type_overrides": "human_review_overrides",
    }


def sync_human_review_feedback(
    db_path: Path,
    *,
    review_store: ReviewStore | None = None,
    feedback_jsonl_path: Path = DEFAULT_FEEDBACK_JSONL_PATH,
) -> dict[str, Any]:
    """Reverse ETL resolved HITL reviews into DuckDB Gold overrides and eval/feedback_labels.jsonl.

    Never mutates bronze_flood_projects or silver_flood_projects.
    """
    store = review_store or build_review_store(db_path)
    approved_items = store.list_items(status="approved", limit=10_000, offset=0)
    overridden_items = store.list_items(status="overridden", limit=10_000, offset=0)
    resolved_items = [*approved_items, *overridden_items]
    synced_ts = dt.datetime.now(dt.UTC).replace(tzinfo=None)
    synced_iso = dt.datetime.now(dt.UTC).isoformat()

    con = duckdb.connect(str(db_path))
    try:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS human_review_overrides (
                review_id VARCHAR PRIMARY KEY,
                global_id VARCHAR,
                contract_id VARCHAR,
                predicted_class VARCHAR,
                resolved_class VARCHAR,
                reviewer_note VARCHAR,
                resolved_at TIMESTAMP,
                synced_at TIMESTAMP
            )
            """
        )

        rows_to_upsert: list[tuple[Any, ...]] = []
        jsonl_records: list[dict[str, Any]] = []
        for item in sorted(resolved_items, key=lambda r: (r.resolved_at or "", r.review_id)):
            effective_label = item.resolved_class or (
                item.predicted_class if item.status == "approved" else None
            )
            if not effective_label:
                continue
            resolved_dt: dt.datetime | None = None
            if item.resolved_at:
                try:
                    parsed = dt.datetime.fromisoformat(item.resolved_at.replace("Z", "+00:00"))
                    resolved_dt = (
                        parsed.astimezone(dt.UTC).replace(tzinfo=None)
                        if parsed.tzinfo is not None
                        else parsed
                    )
                except ValueError:
                    resolved_dt = synced_ts
            rows_to_upsert.append(
                (
                    item.review_id,
                    item.global_id,
                    item.contract_id,
                    item.predicted_class,
                    effective_label,
                    item.reviewer_note,
                    resolved_dt or synced_ts,
                    synced_ts,
                )
            )
            jsonl_records.append(
                {
                    "review_id": item.review_id,
                    "global_id": item.global_id,
                    "contract_id": item.contract_id,
                    "region_key": item.region_key,
                    "project_description": item.project_description,
                    "status": item.status,
                    "predicted_class": item.predicted_class,
                    "resolved_class": effective_label,
                    "reviewer_note": item.reviewer_note,
                    "resolved_at": item.resolved_at,
                    "synced_at_utc": synced_iso,
                }
            )

        con.execute("BEGIN TRANSACTION")
        try:
            for row in rows_to_upsert:
                con.execute("DELETE FROM human_review_overrides WHERE review_id = ?", [row[0]])
                con.execute(
                    "INSERT INTO human_review_overrides VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    row,
                )
            con.execute("COMMIT")
        except Exception:
            try:
                con.execute("ROLLBACK")
            except duckdb.TransactionException:
                pass
            raise

        total_row = con.execute("SELECT COUNT(*) FROM human_review_overrides").fetchone()
        total_overrides = int(total_row[0]) if total_row else 0
    finally:
        con.close()

    feedback_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with feedback_jsonl_path.open("w", encoding="utf-8") as fh:
        for rec in jsonl_records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    return {
        "synced_reviews": len(rows_to_upsert),
        "total_overrides_in_duckdb": total_overrides,
        "duckdb_table": "main.human_review_overrides",
        "feedback_jsonl_path": str(feedback_jsonl_path),
        "synced_at_utc": synced_iso,
    }
