"""Flood-control contracts in every status: selection, quarantine, flags, and the due-date check. No network."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from infrapulse.contracts import STATUS_FILE_NAME, DQSlaViolationError
from infrapulse.export import export_bi_artifacts
from infrapulse.warehouse import build_warehouse
from tests.raw_fixtures import write_snapshot_csv
from tests.status_fixture import CLEAN_ROWS, ROWS, row, status_parquet
from tests.test_repeatable_builds import FIXTURE, _download, _published, _query, _row_counts

ROOT = Path(__file__).resolve().parents[1]
MONDAY = "2026-01-05T02:17:00+00:00"


def _build(tmp_path: Path, rows: list[dict[str, Any]], **options: Any) -> Path:
    raw_dir, db_path = tmp_path / "raw", tmp_path / "w.duckdb"
    _download(raw_dir, FIXTURE["snapshot_1"], MONDAY)
    status_parquet(raw_dir / STATUS_FILE_NAME, rows)
    build_warehouse(raw_dir, db_path, **options)
    return db_path


def _contract(db_path: Path, contract_id: str, columns: str) -> tuple[Any, ...]:
    (found,) = _query(db_path, f"SELECT {columns} FROM silver_contract_status WHERE contract_id = '{contract_id}'")
    return found


def test_contracts_are_selected_by_type_and_not_by_category(tmp_path: Path) -> None:
    db_path = _build(tmp_path, ROWS)
    found = {r[0] for r in _query(db_path, "SELECT contract_id FROM silver_contract_status")}
    assert "25AA0473" in found  # Category GAA 2025 SSP, type flood control
    assert "22F00146" not in found  # Category names flood control, type roads


def test_contradicting_dates_are_quarantined(tmp_path: Path) -> None:
    db_path = _build(tmp_path, ROWS)
    quarantined = _query(db_path, "SELECT contract_id, rule_name FROM quarantine_contract_status ORDER BY 1")
    assert quarantined == [("16DC0070", "contradicting_dates"), ("18PI0058", "contradicting_dates")]
    assert _query(db_path, "SELECT count(*) FROM silver_contract_status") == [(15,)]


@pytest.mark.parametrize(
    ("bad", "rule"),
    [
        (row("16C00084", contractId=" "), "missing_contract_id"),
        (row("25AA0473"), "duplicate_contract_id"),
        (row("16C00084", contractId="X1", status="Paused"), "unknown_status"),
        (row("16C00084", contractId="X1", progress=101.0), "invalid_progress"),
        (row("16C00084", contractId="X1", budget=0.0), "ongoing_without_cost_or_expiry"),
        (row("16C00084", contractId="X1", expiryDate=None), "ongoing_without_cost_or_expiry"),
    ],
)
def test_each_quarantine_rule(tmp_path: Path, bad: dict[str, Any], rule: str) -> None:
    db_path = _build(tmp_path, [*CLEAN_ROWS, bad])
    assert _query(db_path, "SELECT rule_name FROM quarantine_contract_status") == [(rule,)]
    assert _query(db_path, "SELECT count(*) FROM silver_contract_status") == [(len(CLEAN_ROWS) - 1,)]


@pytest.mark.parametrize(
    ("contract_id", "past_due", "reported_complete"),
    [
        ("16C00084", True, False),  # 72% done, expired 2019-01-09
        ("18A00116", True, True),  # 100% done, still ongoing
        ("23G00057", False, False),  # Expires after the reference date
        ("21O00118", False, False),  # Expired, but never started
        ("24EE0036", False, False),  # Completed
    ],
)
def test_past_the_original_due_date(tmp_path: Path, contract_id: str, past_due: bool, reported_complete: bool) -> None:
    db_path = _build(tmp_path, CLEAN_ROWS)
    assert _contract(db_path, contract_id, "is_past_original_due_date, is_reported_complete") == (past_due, reported_complete)


def test_a_missing_cost_is_unknown_and_not_zero(tmp_path: Path) -> None:
    db_path = _build(tmp_path, CLEAN_ROWS)
    assert _contract(db_path, "15HN0174", "status, contract_cost_php") == ("Terminated", None)


def test_sources_that_disagree_are_flagged_and_kept(tmp_path: Path) -> None:
    rows = [r for r in CLEAN_ROWS if r["contractId"] != "24EE0036"]
    db_path = _build(tmp_path, [*rows, row("24EE0036", status="On-Going", completionDate=None)])
    assert _contract(db_path, "24EE0036", "is_completed_in_ledger") == (True,)
    assert _contract(db_path, "16C00084", "is_completed_in_ledger") == (False,)
    assert _query(db_path, "SELECT count(*) FROM silver_flood_projects WHERE contract_id = '24EE0036'") == [(1,)]


def test_the_same_file_built_later_gives_the_same_tables(tmp_path: Path) -> None:
    db_path = _build(tmp_path, CLEAN_ROWS)
    counts, contracts = _row_counts(db_path), _query(db_path, "SELECT * EXCLUDE (batch_id) FROM silver_contract_status ORDER BY 1")
    _download(tmp_path / "raw", FIXTURE["snapshot_2"], "2028-06-05T02:17:00+00:00")
    build_warehouse(tmp_path / "raw", db_path)
    assert _query(db_path, "SELECT * EXCLUDE (batch_id) FROM silver_contract_status ORDER BY 1") == contracts
    assert _row_counts(db_path)["bronze_contract_status"] == counts["bronze_contract_status"] == 15


def _moved_due_dates() -> list[dict[str, Any]]:
    ledger = {r["ContractID"] for r in FIXTURE["snapshot_1"]}
    return [{**r, "expiryDate": "2026-01-01"} if r["contractId"] in ledger else r for r in CLEAN_ROWS]


def test_a_due_date_that_changes_its_meaning_publishes_nothing(tmp_path: Path) -> None:
    db_path = _build(tmp_path, CLEAN_ROWS)
    ledger, contracts = _published(db_path), _query(db_path, "SELECT * FROM silver_contract_status ORDER BY 1")
    status_parquet(tmp_path / "raw" / STATUS_FILE_NAME, _moved_due_dates())
    write_snapshot_csv(tmp_path / "raw", FIXTURE["headers"], FIXTURE["snapshot_2"])
    with pytest.raises(DQSlaViolationError, match=r"0 of 5 .*original due date"):
        build_warehouse(tmp_path / "raw", db_path)  # Stops even without --enforce-sla
    assert _published(db_path) == ledger
    assert _query(db_path, "SELECT * FROM silver_contract_status ORDER BY 1") == contracts


def test_too_many_quarantined_contracts_stop_an_enforced_build(tmp_path: Path) -> None:
    with pytest.raises(DQSlaViolationError, match="contradicting_dates: 2"):
        _build(tmp_path, ROWS, enforce_sla=True)
    _build(tmp_path, CLEAN_ROWS, enforce_sla=True)


def test_the_build_reports_the_due_date_check(tmp_path: Path) -> None:
    _build(tmp_path, CLEAN_ROWS)
    summary = build_warehouse(tmp_path / "raw", tmp_path / "w.duckdb")
    assert summary["contract_status"] == {
        "bronze_rows": 15, "silver_rows": 15, "quarantined_rows": 0, "due_dates_checked": 5, "due_dates_agreeing": 5,
    }  # fmt: skip


def test_a_listed_file_that_is_missing_stops_the_build(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    _download(raw_dir, FIXTURE["snapshot_1"], MONDAY)
    manifest = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))
    manifest["sources"][STATUS_FILE_NAME] = next(iter(manifest["sources"].values()))
    (raw_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="--always-build"):
        build_warehouse(raw_dir, tmp_path / "w.duckdb")


def _dbt_build(db_path: Path, target: Path) -> None:
    env = {**os.environ, "INFRAPULSE_DB_PATH": str(db_path), "DBT_TARGET_PATH": str(target), "DBT_LOG_PATH": str(target)}
    done = subprocess.run(
        ["dbt", "build", "--project-dir", "dbt", "--profiles-dir", "dbt"], cwd=ROOT, env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stdout[-3000:]


def _without_times(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _without_times(v) for k, v in value.items() if not k.endswith(("_at_utc", "_run_id")) and k != "exported_at"}
    return [_without_times(v) for v in value] if isinstance(value, list) else value


def test_ledger_tables_and_files_are_the_same_with_and_without_the_status_source(tmp_path: Path) -> None:
    exported: dict[str, dict[str, Any]] = {}
    ledger: dict[str, Any] = {}
    for name, rows in {"with": CLEAN_ROWS, "without": None}.items():
        folder = tmp_path / name
        raw_dir, db_path = folder / "raw", folder / "w.duckdb"
        _download(raw_dir, FIXTURE["snapshot_1"], MONDAY)
        if rows:
            status_parquet(raw_dir / STATUS_FILE_NAME, rows)
        build_warehouse(raw_dir, db_path)
        _dbt_build(db_path, folder / "dbt")
        export_bi_artifacts(db_path, folder / "exports", raw_dir=raw_dir, require_dbt=True)
        ledger[name] = _published(db_path)
        exported[name] = {
            p.name: _without_times(json.loads(p.read_text(encoding="utf-8")))
            for p in (folder / "exports" / "web").glob("*.json")
        }
        if rows:
            summary = _query(
                db_path,
                "SELECT status, sum(contract_count), sum(past_original_due_date_count), sum(reported_complete_count) "
                "FROM main_dbt_marts.mart_contract_status_summary GROUP BY 1 ORDER BY 1",
            )
            unfinished = exported[name].pop("unfinished.json")
            assert sum(r["contract_count"] for r in unfinished["summary"]) == 15
            listed = [dict(zip(unfinished["columns"], r, strict=True)) for r in unfinished["rows"]]
            assert [r["contract_id"] for r in listed] == [
                "15AI0441", "15HN0174", "16C00084", "18A00116", "21O00118", "22Z00014", "23G00057", "24A00428", "24GH0077", "25AA0473",
            ]  # fmt: skip
            assert sum(r["is_past_original_due_date"] for r in listed) == 4
            assert unfinished["reference_date"] == "2025-10-27"
            assert summary == [
                ("Completed", 5, 0, 0), ("For Procurement", 1, 0, 0), ("Not Yet Started", 2, 0, 0), ("On-Going", 5, 4, 2), ("Terminated", 2, 0, 0),
            ]  # fmt: skip
            (raw_dir / STATUS_FILE_NAME).unlink()
            build_warehouse(raw_dir, db_path)
            _dbt_build(db_path, folder / "dbt")
            export_bi_artifacts(db_path, folder / "exports", raw_dir=raw_dir, require_dbt=True)
            assert not (folder / "exports" / "web" / "unfinished.json").exists(), "an old list must not stay published"
    assert ledger["with"] == ledger["without"]
    assert exported["with"] == exported["without"]
