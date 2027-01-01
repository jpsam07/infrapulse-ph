"""Write the committed real rows of the DPWH status source as the Parquet file that the publisher offers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb

ROWS: list[dict[str, Any]] = json.loads(
    (Path(__file__).resolve().parent / "fixtures" / "dpwh_status_real_rows.json").read_text(encoding="utf-8")
)["rows"]
TYPES = {"budget": "DOUBLE", "progress": "DOUBLE", "startDate": "DATE", "completionDate": "DATE", "expiryDate": "DATE"}


def status_parquet(path: Path, rows: list[dict[str, Any]] | None = None) -> Path:
    columns = ", ".join(f'"{name}" {TYPES.get(name, "VARCHAR")}' for name in ROWS[0])
    with duckdb.connect() as con:
        con.execute(f"CREATE TABLE contracts ({columns})")
        con.executemany(f"INSERT INTO contracts VALUES ({', '.join('?' * len(ROWS[0]))})", [list(r.values()) for r in rows or ROWS])
        con.execute(f"COPY contracts TO '{path}' (FORMAT PARQUET)")
    return path


def row(contract_id: str, **changes: Any) -> dict[str, Any]:
    """Return one real row, with changes that stand in for a defect the published file does not have."""
    return {**next(r for r in ROWS if r["contractId"] == contract_id), **changes}


# These two real contracts have dates that contradict each other. Of so few rows they exceed the 5% quarantine limit.
CONTRADICTING = ("18PI0058", "16DC0070")
CLEAN_ROWS = [r for r in ROWS if r["contractId"] not in CONTRADICTING]
