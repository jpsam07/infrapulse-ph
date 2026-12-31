"""Phase 8 tests: deterministic statistical EDA profiling, contract validation, and web eda.json export."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from infrapulse.eda import EdaReport, compute_eda_report
from infrapulse.export import export_bi_artifacts
from infrapulse.warehouse import build_warehouse
from tests.test_milestone1 import _write_real_sample_fixture


def test_eda_report_offline_fixture_and_export_bi_integration(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    export_dir = tmp_path / "exports"
    _write_real_sample_fixture(raw_dir)

    build_warehouse(raw_dir, db_path, batch_id="eda-fixture-batch")
    exp = export_bi_artifacts(db_path, export_dir, raw_dir=raw_dir)

    eda_path = Path(exp["web_eda_json"])
    assert eda_path.is_file()

    report = EdaReport.model_validate(json.loads(eda_path.read_text(encoding="utf-8")))
    assert report.inventory.silver_rows == 2
    assert report.inventory.bronze_batch_count == 1
    assert report.inventory.latest_batch_rows == 5
    assert report.inventory.quarantine_rows == 3

    # Verify cost distribution & outlier sensitivity fields are populated cleanly
    assert report.cost_distribution.count == 2
    assert report.cost_distribution.median_php_m > 0
    assert report.cost_distribution.mean_php_m > 0
    assert report.cost_distribution.mad_php_m >= 0
    assert report.cost_distribution.trimmed_mean_5pct_php_m > 0
    assert sum(b.count for b in report.cost_distribution.buckets) == 2

    # Verify budget & schedule buckets sum strictly to silver_rows
    assert sum(b.count for b in report.budget_variance.buckets) == 2
    assert report.budget_variance.multi_component_contract_ids == 0
    assert sum(b.count for b in report.schedule_variance.buckets) == 2

    # Verify coordinates checked against Philippines bounding box
    assert report.coordinates.total_rows == 2
    assert report.coordinates.in_ph_bounding_box_count == 2
    assert report.coordinates.outside_ph_bounding_box_count == 0

    # Verify full-ledger triage classes sum strictly to silver_rows
    assert report.full_ledger_triage.total_projects == 2
    assert sum(c.project_count for c in report.full_ledger_triage.classes) == 2
    assert (
        report.full_ledger_triage.escalated_count
        + report.full_ledger_triage.auto_approved_count
        == 2
    )
    assert len(report.caveats) >= 4


def test_eda_budget_variance_separates_rounding_over_abc_rows(tmp_path: Path) -> None:
    """A contract exceeding ABC by a tiny amount (0.00% rounded) must still land in an Over ABC bucket."""
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    # Tweak first valid fixture row so ContractCost exceeds ABC by PHP 1.00 (rounds to 0.00%)
    csv_path = raw_dir / "bettergov_flood_control.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
        fieldnames = list(rows[0].keys())

    rows[0]["ABC"] = "50000000.00"
    rows[0]["ContractCost"] = "50000001.00"

    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    build_warehouse(raw_dir, db_path, batch_id="rounding-edge-batch")
    report = compute_eda_report(db_path, raw_dir=raw_dir)

    assert report.budget_variance.over_abc_total_count == 1
    assert report.budget_variance.over_abc_rounding_only_count == 1
    over_bucket_sum = sum(
        b.count for b in report.budget_variance.buckets if b.label.startswith("Over ABC")
    )
    assert over_bucket_sum == 1


def test_completion_window_and_contract_counts(tmp_path: Path) -> None:
    """A project due before the window opened is counted apart, and rows are not contracts (ADR-0017)."""
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    csv_path = raw_dir / "bettergov_flood_control.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    template = rows[0]
    # (due date in Unix ms, actual completion): 2022-05-01 is before the first completion
    cases = [("1651363200000", "2022-07-01"), ("1688169600000", "2023-07-01"), ("1688169600000", "2023-10-01")]
    fresh = [
        {
            **template,
            "GlobalID": f"window-{i}",
            "ContractID": "22AA0001" if i < 2 else "23AA0002",
            "StartDate": "01/10/2022",
            "CompletionDateOriginal": due,
            "CompletionDateActual": done,
            "EditDate": "1754303523936",
        }
        for i, (due, done) in enumerate(cases)
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(fresh[0].keys()))
        writer.writeheader()
        writer.writerows(fresh)

    build_warehouse(raw_dir, db_path, batch_id="window-batch")
    report = compute_eda_report(db_path, raw_dir=raw_dir)
    assert report.inventory.silver_rows == 3
    assert report.inventory.unique_contract_ids == 2
    assert report.coverage.completion_window_start == "2022-07-01"
    assert report.coverage.completion_window_end == "2023-10-01"
    sv = report.schedule_variance
    assert (sv.over_30d_count, sv.due_before_window_count, sv.due_before_window_over_30d_count) == (2, 1, 1)
    assert sv.due_in_window_over_30d_pct == 50.0

    exp = export_bi_artifacts(db_path, tmp_path / "exports", raw_dir=raw_dir)
    summary = json.loads((Path(exp["web_eda_json"]).parent / "summary.json").read_text(encoding="utf-8"))
    assert summary["source_last_edited"] == "2025-08-04"
    assert summary["totals"]["contract_count"] == 2
