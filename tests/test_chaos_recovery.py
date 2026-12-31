"""Automated chaos and failure-injection recovery tests (CAP-14)."""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from infrapulse.warehouse import build_warehouse
from tests.test_phase10_lakehouse import _write_psgc_and_weather

FIXTURE_PATH = Path("tests/fixtures/phase10_two_snapshot_real_rows.json")


def _write_raw_dir(tmp_path: Path, rows: list[dict[str, object]]) -> Path:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    raw_dir = tmp_path / "raw"
    _write_psgc_and_weather(raw_dir)
    with (raw_dir / "bettergov_flood_control.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fixture["headers"])
        writer.writeheader()
        writer.writerows(rows)
    return raw_dir


def test_chaos_awap_publish_failure_preserves_prior_gold_and_emits_fail_lineage(
    tmp_path: Path,
) -> None:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    raw_dir = _write_raw_dir(tmp_path, fixture["snapshot_1"])
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    lineage_path = tmp_path / "lineage" / "chaos.jsonl"

    good = build_warehouse(raw_dir, db_path, batch_id="chaos-good-1", openlineage_path=lineage_path)
    assert good["awap"]["awap_status"] == "PUBLISHED"

    with pytest.raises(RuntimeError, match="AWAP post-write Gold audit failed"):
        build_warehouse(
            raw_dir,
            db_path,
            batch_id="chaos-bad-2",
            fail_gold_audit=True,
            openlineage_path=lineage_path,
        )

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        fact_cnt = con.execute("SELECT COUNT(*) FROM fact_flood_projects").fetchone()
        assert fact_cnt is not None and int(fact_cnt[0]) == good["awap"]["gold_fact_rows"]
        failed_runs = con.execute(
            "SELECT status, error_message FROM meta_pipeline_runs WHERE batch_id = 'chaos-bad-2'"
        ).fetchall()
        assert len(failed_runs) == 1
        assert failed_runs[0][0] == "FAILED"
    finally:
        con.close()

    events = [json.loads(line) for line in lineage_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert [e["eventType"] for e in events] == ["START", "COMPLETE", "START", "FAIL"]
    assert "errorMessage" in events[-1]["run"]["facets"]


def test_chaos_poison_pill_rows_quarantined_without_float_drift(tmp_path: Path) -> None:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    rows = [dict(r) for r in fixture["snapshot_1"]]
    # Corrupt one real row's monetary fields into a poison-pill payload
    poison = dict(rows[0])
    poison["GlobalID"] = "poison-row-001"
    poison["ContractID"] = "POISON-001"
    poison["ABC"] = "NOT_A_NUMBER"
    poison["ContractCost"] = "-500.00"
    rows.append(poison)

    raw_dir = _write_raw_dir(tmp_path, rows)
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    summary = build_warehouse(raw_dir, db_path, batch_id="chaos-poison-1")

    assert summary["quarantined_rows"] == 1
    assert summary["silver_rows_total"] == len(fixture["snapshot_1"])
    assert summary["financial_reconciliation"]["reconciled"] is True
    assert Decimal(summary["financial_reconciliation"]["abc_diff_php"]) == Decimal("0.00")
    assert Decimal(summary["financial_reconciliation"]["cost_diff_php"]) == Decimal("0.00")


def test_chaos_transient_bronze_failure_recovers_idempotently_on_retry(tmp_path: Path) -> None:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    raw_dir = _write_raw_dir(tmp_path, fixture["snapshot_1"])
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"

    with pytest.raises(RuntimeError, match="Simulated mid-pipeline crash after Bronze"):
        build_warehouse(raw_dir, db_path, batch_id="chaos-retry-1", fail_after_bronze=True)

    recovered = build_warehouse(raw_dir, db_path, batch_id="chaos-retry-1")
    rerun = build_warehouse(raw_dir, db_path, batch_id="chaos-retry-2")

    assert recovered["silver_rows_total"] == len(fixture["snapshot_1"])
    assert rerun["silver_rows_total"] == recovered["silver_rows_total"]
    assert rerun["financial_reconciliation"]["reconciled"] is True
