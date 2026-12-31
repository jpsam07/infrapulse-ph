"""Static infra_year partition definitions and backfill execution helpers (CAP-13)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

INFRA_YEAR_PARTITIONS: tuple[str, ...] = (
    "2018",
    "2019",
    "2020",
    "2021",
    "2022",
    "2023",
    "2024",
    "2025",
)


def materialize_infra_year_partition(db_path: Path, infra_year: str) -> dict[str, Any]:
    """Compute a deterministic partition backfill receipt for one infra_year slice."""
    if infra_year not in INFRA_YEAR_PARTITIONS:
        raise ValueError(
            f"Unsupported infra_year partition '{infra_year}'. Expected one of {INFRA_YEAR_PARTITIONS}."
        )
    year_int = int(infra_year)
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        row = con.execute(
            """
            SELECT
                COUNT(*) AS row_count,
                COALESCE(SUM(abc_php), CAST(0 AS DECIMAL(18, 2))) AS total_abc_php,
                COALESCE(SUM(contract_cost_php), CAST(0 AS DECIMAL(18, 2))) AS total_cost_php
            FROM fact_flood_projects
            WHERE infra_year = ?
            """,
            [year_int],
        ).fetchone()
    finally:
        con.close()

    assert row is not None
    row_count = int(row[0])
    total_abc = Decimal(str(row[1])).quantize(Decimal("0.01"))
    total_cost = Decimal(str(row[2])).quantize(Decimal("0.01"))
    return {
        "partition_key": infra_year,
        "infra_year": year_int,
        "row_count": row_count,
        "total_abc_php": f"{total_abc:.2f}",
        "total_cost_php": f"{total_cost:.2f}",
    }
