"""Command-line interface for InfraPulse PH."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb

from infrapulse.fetch import fetch_all
from infrapulse.warehouse import build_warehouse

DEFAULT_RAW_DIR = Path("data/raw")
DEFAULT_DB_PATH = Path("data/warehouse/infrapulse.duckdb")


def cmd_report(db_path: Path) -> None:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        print("=== DATA QUALITY SUMMARY ===")
        for rule, sev, cnt in con.execute(
            "SELECT rule_name, severity, COUNT(*) FROM dq_findings GROUP BY 1, 2 ORDER BY 3 DESC"
        ).fetchall():
            print(f"  [{sev}] {rule}: {cnt}")

        print("\n=== SAMPLE REAL PSGC REGION/PROVINCE MISMATCHES ===")
        for row in con.execute(
            """
            SELECT contract_id, region_key, province_reported, psgc_expected_region_key,
                   LEFT(project_description, 75)
            FROM silver_flood_projects
            WHERE has_psgc_region_mismatch
            LIMIT 5
            """
        ).fetchall():
            print(f"  {row[0]} | Reported {row[1]} / {row[2]} (PSGC: {row[3]}) | {row[4]}")

        print("\n=== TOP 5 REGIONS BY FLOOD CONTROL SPEND ===")
        for row in con.execute(
            """
            SELECT spend_rank, region_key, project_count, total_contract_cost_php,
                   national_spend_share_pct, psgc_mismatch_count
            FROM v_kpi_regional_summary
            LIMIT 5
            """
        ).fetchall():
            print(
                f"  #{row[0]} {row[1]}: {row[2]} projects | PHP {row[3]:,.2f} "
                f"({row[4]}% share) | {row[5]} PSGC mismatches"
            )
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="InfraPulse PH CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch", help="Download real public PH datasets into data/raw")
    p_fetch.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)

    p_build = sub.add_parser("build", help="Build DuckDB Bronze/Silver/Gold warehouse with DQ gate")
    p_build.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    p_build.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    p_build.add_argument("--batch-id", default=None)

    p_rep = sub.add_parser("report", help="Print Data Quality and Regional KPI summary")
    p_rep.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)

    args = parser.parse_args()
    if args.cmd == "fetch":
        manifest = fetch_all(args.raw_dir)
        print(json.dumps(manifest, indent=2))
    elif args.cmd == "build":
        summary = build_warehouse(args.raw_dir, args.db_path, batch_id=args.batch_id)
        print(json.dumps(summary, indent=2))
    elif args.cmd == "report":
        cmd_report(args.db_path)


if __name__ == "__main__":
    main()
