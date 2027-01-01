"""Building the same files again changes nothing, and a build that fails its gate publishes nothing. No network."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import duckdb
import pytest

from infrapulse.contracts import DQSlaViolationError
from infrapulse.export import export_bi_artifacts
from infrapulse.warehouse import build_warehouse
from orchestration.dagster.assets import run_duckdb_awap_warehouse
from tests.raw_fixtures import FIXTURE_TWO_SNAPSHOT, write_psgc_and_weather, write_snapshot_csv
from tests.test_fetch import Sources

FIXTURE = json.loads(FIXTURE_TWO_SNAPSHOT.read_text(encoding="utf-8"))
CSV = "bettergov_flood_control.csv"
CORRECTED = "10ebced6-f95c-4190-bd69-e010457825a3"  # ISABELA in the first snapshot, PALAWAN in the second


def _download(raw_dir: Path, rows: list[dict[str, str]], fetched_at: str) -> None:
    """Leave the files and manifest that a download at this time leaves."""
    write_psgc_and_weather(raw_dir)
    write_snapshot_csv(raw_dir, FIXTURE["headers"], rows)
    content = (raw_dir / CSV).read_bytes()
    entry = {"url": "https://example.org", "license": "MIT", "sha256": hashlib.sha256(content).hexdigest()}
    manifest = {"fetched_at_utc": fetched_at, "sources": {CSV: {**entry, "bytes": len(content), "records": len(rows)}}}
    (raw_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def _query(db_path: Path, sql: str) -> list[tuple[Any, ...]]:
    with duckdb.connect(str(db_path), read_only=True) as con:
        return con.execute(sql).fetchall()


def _row_counts(db_path: Path) -> dict[str, int]:
    """Count every table except the run log, which gets a row for each run by design."""
    tables = _query(db_path, "SELECT table_name FROM duckdb_tables() WHERE schema_name = 'main'")
    return {t: _query(db_path, f"SELECT COUNT(*) FROM {t}")[0][0] for (t,) in tables if t != "meta_pipeline_runs"}


def test_same_files_built_twice_give_the_same_tables(tmp_path: Path) -> None:
    raw_dir, db_path = tmp_path / "raw", tmp_path / "w.duckdb"
    _download(raw_dir, FIXTURE["snapshot_1"], "2026-01-05T02:17:00+00:00")
    assert build_warehouse(raw_dir, db_path)["batch_id"] == "batch-20260105T021700Z"
    first = _row_counts(db_path)
    build_warehouse(raw_dir, db_path)
    assert first["bronze_flood_projects"] == 5
    assert _row_counts(db_path) == first


def test_a_source_that_changes_back_keeps_three_periods(tmp_path: Path) -> None:
    raw_dir, db_path = tmp_path / "raw", tmp_path / "w.duckdb"
    for month, snapshot in (("01", "snapshot_1"), ("02", "snapshot_2"), ("03", "snapshot_1")):
        _download(raw_dir, FIXTURE[snapshot], f"2026-{month}-05T02:17:00+00:00")
        build_warehouse(raw_dir, db_path)
    history = _query(
        db_path,
        f"""SELECT strftime(ingestion_batch_ts, '%Y-%m'), province_reported FROM silver_project_snapshots
            WHERE global_id = '{CORRECTED}' ORDER BY ingestion_batch_ts""",
    )
    assert history == [("2026-01", "ISABELA"), ("2026-02", "PALAWAN"), ("2026-03", "ISABELA")]


def test_a_manifest_for_other_files_is_ignored(tmp_path: Path) -> None:
    raw_dir, db_path = tmp_path / "raw", tmp_path / "w.duckdb"
    _download(raw_dir, FIXTURE["snapshot_1"], "2026-01-05T02:17:00+00:00")
    write_snapshot_csv(raw_dir, FIXTURE["headers"], FIXTURE["snapshot_2"])
    assert not build_warehouse(raw_dir, db_path)["batch_id"].startswith("batch-20260105")


def test_a_source_that_changes_back_gets_a_new_download_time(tmp_path: Path) -> None:
    """The site can still show version A after version B was downloaded and built here."""
    raw_dir, site, sources = tmp_path / "raw", tmp_path / "site", Sources(tmp_path)
    first = sources.refresh(raw_dir, site)["manifest"]
    site.mkdir()
    (site / "summary.json").write_text(json.dumps({"provenance": first}), encoding="utf-8")
    version_a, body = sources.csv, "raw.githubusercontent.com"
    sources.bodies[body] = version_a.replace(b"ISABELA", b"PALAWAN")
    second = sources.refresh(raw_dir, site)["manifest"]
    sources.bodies[body] = version_a
    third = sources.refresh(raw_dir, site)["manifest"]
    assert first["fetched_at_utc"] < second["fetched_at_utc"] < third["fetched_at_utc"]


def _published(db_path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Read Silver and Gold without the columns that hold the build time."""
    build_times = "EXCLUDE (process_time, processing_time)"
    return {
        "silver": _query(db_path, f"SELECT * {build_times} FROM silver_flood_projects ORDER BY global_id"),
        "fact": _query(db_path, f"SELECT * {build_times} FROM fact_flood_projects ORDER BY global_id"),
        "contractors": _query(db_path, "SELECT * FROM dim_contractor ORDER BY ALL"),
        "locations": _query(db_path, "SELECT * FROM dim_location_psgc ORDER BY ALL"),
        "dates": _query(db_path, "SELECT * FROM dim_date ORDER BY ALL"),
    }


def _without_the_project(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [r for r in rows if r["GlobalID"] != CORRECTED]


def _with_an_invalid_cost(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [{**r, "ContractCost": ""} if r["GlobalID"] == CORRECTED else r for r in rows]


@pytest.mark.parametrize("change", [_without_the_project, _with_an_invalid_cost])
def test_a_project_that_leaves_the_source_leaves_silver_and_gold(
    tmp_path: Path, change: Callable[[list[dict[str, str]]], list[dict[str, str]]]
) -> None:
    raw_dir, kept, empty = tmp_path / "raw", tmp_path / "kept.duckdb", tmp_path / "empty.duckdb"
    _download(raw_dir, FIXTURE["snapshot_1"], "2026-01-05T02:17:00+00:00")
    build_warehouse(raw_dir, kept)
    _download(raw_dir, change(FIXTURE["snapshot_1"]), "2026-01-12T02:17:00+00:00")
    build_warehouse(raw_dir, kept)
    build_warehouse(raw_dir, empty)

    assert len(_published(empty)["silver"]) == 4
    assert _published(kept) == _published(empty)
    history = _query(kept, f"SELECT batch_id FROM silver_project_snapshots WHERE global_id = '{CORRECTED}'")
    assert history == [("batch-20260105T021700Z",)]


def _good_build_then_bad_download(tmp_path: Path) -> tuple[Path, Path]:
    raw_dir, db_path = tmp_path / "raw", tmp_path / "w.duckdb"
    _download(raw_dir, FIXTURE["snapshot_1"], "2026-01-05T02:17:00+00:00")
    build_warehouse(raw_dir, db_path, enforce_sla=True)
    # One invalid row of five is 20%, and the limit is 5%
    _download(raw_dir, _with_an_invalid_cost(FIXTURE["snapshot_2"]), "2026-01-12T02:17:00+00:00")
    return raw_dir, db_path


def test_a_failed_gate_publishes_nothing_and_keeps_the_evidence(tmp_path: Path) -> None:
    raw_dir, db_path = _good_build_then_bad_download(tmp_path)
    history = "SELECT * FROM silver_project_snapshots ORDER BY ALL"
    published, periods = _published(db_path), _query(db_path, history)

    with pytest.raises(DQSlaViolationError, match="quarantine_rate_pct"):
        build_warehouse(raw_dir, db_path, enforce_sla=True)

    assert _published(db_path) == published
    assert _query(db_path, history) == periods
    failed = "batch-20260112T021700Z"
    assert _query(db_path, f"SELECT status FROM meta_pipeline_runs WHERE batch_id = '{failed}'") == [("FAILED",)]
    assert _query(db_path, f"SELECT rule_name FROM quarantine_projects WHERE batch_id = '{failed}'") == [("invalid_cost",)]


def test_exports_after_a_failed_gate_describe_the_published_batch(tmp_path: Path) -> None:
    raw_dir, db_path = _good_build_then_bad_download(tmp_path)
    with pytest.raises(DQSlaViolationError):
        build_warehouse(raw_dir, db_path, enforce_sla=True)
    with pytest.raises(RuntimeError, match="last build"):  # These raw files are not the ones in Gold
        export_bi_artifacts(db_path, tmp_path / "exports", raw_dir=raw_dir)
    export_bi_artifacts(db_path, tmp_path / "exports")
    web = tmp_path / "exports" / "web"
    dq = json.loads((web / "dq.json").read_text(encoding="utf-8"))
    inventory = json.loads((web / "eda.json").read_text(encoding="utf-8"))["inventory"]
    assert dq["quarantine_sample"] == []
    assert "invalid_cost" not in {rule["rule_name"] for rule in dq["rule_counts"]}
    assert inventory["latest_batch_id"] == "batch-20260105T021700Z"
    assert inventory["quarantine_rows"] == 0


def test_dagster_enforces_the_gate(tmp_path: Path) -> None:
    raw_dir, db_path = _good_build_then_bad_download(tmp_path)
    published = _published(db_path)
    with pytest.raises(DQSlaViolationError):
        run_duckdb_awap_warehouse(raw_dir, db_path, tmp_path / "lineage.jsonl")
    assert _published(db_path) == published
