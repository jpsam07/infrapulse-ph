"""Flood-control contracts in every status, from the pinned DPWH file, kept apart from the ledger (ADR-0020)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import duckdb

from infrapulse.contracts import (
    STATUS_CONTRACT_PATH,
    STATUS_FILE_NAME,
    DQSlaViolationError,
    load_odcs_contract,
    load_pinned_status_source,
    read_manifest,
)

UNFINISHED_FILE_NAME = "unfinished.json"
SUMMARY_COLUMNS = (
    "status",
    "region_key",
    "contract_count",
    "contract_cost_php",
    "unknown_cost_count",
    "past_original_due_date_count",
    "past_due_and_unfinished_count",
    "past_due_and_unfinished_cost_php",
    "reported_complete_count",
)
LIST_COLUMNS = (
    "contract_id",
    "status",
    "region_key",
    "implementing_office",
    "contractor",
    "description",
    "contract_cost_php",
    "progress_pct",
    "expiry_date",
    "is_past_original_due_date",
    "is_completed_in_ledger",
)

CREATE_TABLES_SQL = """
    CREATE TABLE IF NOT EXISTS bronze_contract_status (
        batch_id VARCHAR,
        contract_id VARCHAR,
        description VARCHAR,
        category VARCHAR,
        status VARCHAR,
        budget DOUBLE,
        progress DOUBLE,
        region VARCHAR,
        province VARCHAR,
        contractor VARCHAR,
        infra_year VARCHAR,
        start_date DATE,
        completion_date DATE,
        expiry_date DATE
    );

    CREATE TABLE IF NOT EXISTS quarantine_contract_status (
        batch_id VARCHAR,
        contract_id VARCHAR,
        rule_name VARCHAR,
        status VARCHAR,
        start_date DATE,
        completion_date DATE,
        expiry_date DATE
    );

    CREATE TABLE IF NOT EXISTS silver_contract_status (
        contract_id VARCHAR PRIMARY KEY,
        batch_id VARCHAR,
        status VARCHAR,
        description VARCHAR,
        region_key VARCHAR,
        implementing_office VARCHAR,
        contractor VARCHAR,
        infra_year INTEGER,
        contract_cost_php DECIMAL(18, 2),
        progress_pct DOUBLE,
        start_date DATE,
        completion_date DATE,
        expiry_date DATE,
        reference_date DATE,
        is_past_original_due_date BOOLEAN,
        is_reported_complete BOOLEAN,
        is_completed_in_ledger BOOLEAN
    );
"""


def load_contract_status(
    con: duckdb.DuckDBPyConnection,
    raw_dir: Path,
    batch_id: str,
    *,
    normalize_region: Callable[[str | None], str],
    enforce_sla: bool,
) -> dict[str, int] | None:
    """Replace the status tables from the file in raw_dir. Run inside the build's transaction, after the ledger's Silver."""
    for table in ("bronze_contract_status", "quarantine_contract_status", "silver_contract_status"):
        con.execute(f"DELETE FROM {table}")
    path = raw_dir / STATUS_FILE_NAME
    if not path.is_file():
        manifest = read_manifest(raw_dir)
        if manifest and STATUS_FILE_NAME in manifest.sources:
            raise FileNotFoundError(f"{path} is listed in the manifest but missing. Run `infrapulse fetch --always-build`.")
        return None

    pin = load_pinned_status_source()
    con.execute(
        """
        INSERT INTO bronze_contract_status
        SELECT ?, trim(contractId), description, category, status, budget, progress, region, province, contractor,
               infraYear, startDate, completionDate, expiryDate
        FROM read_parquet(?)
        WHERE infraType = 'Flood Control and Drainage'
        """,
        [batch_id, str(path)],
    )
    con.execute(
        """
        CREATE OR REPLACE TEMP TABLE checked_contract_status AS
        SELECT *, CASE
            WHEN coalesce(contract_id, '') = '' THEN 'missing_contract_id'
            WHEN row_number() OVER (PARTITION BY contract_id ORDER BY rowid) > 1 THEN 'duplicate_contract_id'
            WHEN status IS NULL OR NOT list_contains(?, status) THEN 'unknown_status'
            WHEN progress IS NULL OR progress NOT BETWEEN 0 AND 100 THEN 'invalid_progress'
            WHEN expiry_date < start_date OR completion_date < start_date THEN 'contradicting_dates'
            WHEN status = 'On-Going' AND (coalesce(budget, 0) <= 0 OR expiry_date IS NULL) THEN 'ongoing_without_cost_or_expiry'
        END AS rule_name
        FROM bronze_contract_status
        """,
        [list(pin.statuses)],
    )
    con.execute(
        """
        INSERT INTO quarantine_contract_status
        SELECT batch_id, contract_id, rule_name, status, start_date, completion_date, expiry_date
        FROM checked_contract_status WHERE rule_name IS NOT NULL
        """
    )
    regions = [r[0] for r in con.execute("SELECT DISTINCT region FROM bronze_contract_status").fetchall()]
    con.execute("CREATE OR REPLACE TEMP TABLE status_regions (region VARCHAR, region_key VARCHAR)")
    if regions:
        con.executemany("INSERT INTO status_regions VALUES (?, ?)", [(r, normalize_region(r)) for r in regions])
    con.execute(
        """
        INSERT INTO silver_contract_status
        SELECT c.contract_id, c.batch_id, c.status, c.description, r.region_key, c.province, c.contractor,
               try_cast(c.infra_year AS INTEGER),
               CASE WHEN c.budget > 0 THEN CAST(c.budget AS DECIMAL(18, 2)) END,  -- The source writes 0 for unknown
               c.progress, c.start_date, c.completion_date, c.expiry_date, $reference,
               c.status = 'On-Going' AND c.expiry_date < $reference,
               c.status = 'On-Going' AND c.progress >= 100,
               c.status = 'On-Going' AND c.contract_id IN (SELECT contract_id FROM silver_flood_projects)
        FROM checked_contract_status c
        LEFT JOIN status_regions r ON c.region IS NOT DISTINCT FROM r.region
        WHERE c.rule_name IS NULL
        """,
        {"reference": pin.reference_date},
    )
    receipt = {
        "bronze_rows": _count(con, "SELECT count(*) FROM bronze_contract_status"),
        "silver_rows": _count(con, "SELECT count(*) FROM silver_contract_status"),
        "quarantined_rows": _count(con, "SELECT count(*) FROM quarantine_contract_status"),
        **_check_due_dates(con),
    }
    if enforce_sla:
        _check_quarantine(con, receipt)
    return receipt


def _count(con: duckdb.DuckDBPyConnection, sql: str) -> int:
    (value,) = con.execute(sql).fetchall()[0]
    return int(value or 0)


def _check_due_dates(con: duckdb.DuckDBPyConnection) -> dict[str, int]:
    """Stop if the expiry date no longer means the original due date, which the ledger records one day earlier."""
    checked, agreeing = con.execute(
        """
        SELECT count(*), count(*) FILTER (agrees) FROM (
            SELECT bool_or(p.completion_date_original + 1 = s.expiry_date) AS agrees
            FROM silver_contract_status s JOIN silver_flood_projects p USING (contract_id)
            WHERE s.expiry_date IS NOT NULL AND p.completion_date_original IS NOT NULL
            GROUP BY s.contract_id
        )
        """
    ).fetchall()[0]
    limit = load_odcs_contract(STATUS_CONTRACT_PATH).slaProperties.min_due_date_agreement_pct
    if checked == 0 or 100 * agreeing < limit * checked:
        raise DQSlaViolationError(
            f"{STATUS_FILE_NAME}: the expiry date of {agreeing} of {checked} contracts shared with the ledger is its "
            f"original due date plus one day, and at least {limit}% must be. Past-due counts would be wrong."
        )
    return {"due_dates_checked": checked, "due_dates_agreeing": agreeing}


def _check_quarantine(con: duckdb.DuckDBPyConnection, receipt: dict[str, int]) -> None:
    limits = load_odcs_contract(STATUS_CONTRACT_PATH).slaProperties
    too_many = 100 * receipt["quarantined_rows"] > limits.max_quarantine_rate_pct * receipt["bronze_rows"]
    if too_many or receipt["silver_rows"] < limits.min_silver_rows:
        rules = con.execute("SELECT rule_name, count(*) FROM quarantine_contract_status GROUP BY 1 ORDER BY 1").fetchall()
        raise DQSlaViolationError(
            f"{STATUS_FILE_NAME}: {receipt['quarantined_rows']} of {receipt['bronze_rows']} contracts quarantined, "
            f"limit {limits.max_quarantine_rate_pct}% ({', '.join(f'{rule}: {n}' for rule, n in rules)})"
        )


def export_unfinished_contracts(con: duckdb.DuckDBPyConnection, web_dir: Path, json_default: Callable[[Any], Any]) -> None:
    """Write the file behind the Unfinished view from the dbt marts, or remove it when the source was not loaded."""
    path = web_dir / UNFINISHED_FILE_NAME
    summary = con.execute(f"SELECT {', '.join(SUMMARY_COLUMNS)} FROM main_dbt_marts.mart_contract_status_summary").fetchall()
    if not summary:
        path.unlink(missing_ok=True)
        return
    rows = con.execute(
        f"SELECT {', '.join(LIST_COLUMNS)} FROM main_dbt_marts.fct_contract_status WHERE status <> 'Completed' ORDER BY contract_id"
    ).fetchall()
    pin = load_pinned_status_source()
    payload = {
        "source": {"repository": pin.repository, "revision": pin.revision, "license": pin.license},
        "reference_date": pin.reference_date,
        "summary": [dict(zip(SUMMARY_COLUMNS, row, strict=True)) for row in summary],
        "columns": LIST_COLUMNS,
        "rows": rows,
    }
    path.write_text(json.dumps(payload, separators=(",", ":"), default=json_default), encoding="utf-8")
