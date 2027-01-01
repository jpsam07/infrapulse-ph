"""A refresh compares the download with the published data before it replaces anything. No network."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import httpx
import pytest

from infrapulse import cli
from infrapulse.export import export_bi_artifacts
from infrapulse.fetch import SourceFetchError
from infrapulse.refresh import ImplausibleChangeError
from infrapulse.warehouse import build_warehouse
from tests.test_fetch import Sources, _files

CSV = "bettergov_flood_control.csv"
SITE = "https://site.example/data"


def _publish(raw_dir: Path, site: Path, **csv_entry: Any) -> Path:
    """Stand in for a build and export: the site holds the manifest and the run record."""
    site.mkdir(exist_ok=True)
    manifest = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))
    manifest["sources"][CSV] |= csv_entry
    (site / "summary.json").write_text(json.dumps({"provenance": manifest}), encoding="utf-8")
    shutil.copy(raw_dir / "refresh.json", site)
    return site


def _one_project_fewer(sources: Sources) -> str:
    sources.bodies["raw.githubusercontent.com"] = sources.csv.rsplit(b"\r\n", 2)[0] + b"\r\n"
    return hashlib.sha256(sources.bodies["raw.githubusercontent.com"]).hexdigest()


def test_unchanged_sources_are_a_no_op(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    first = sources.refresh(raw_dir, tmp_path / "site", commit="a")
    assert first["build_needed"] and first["outcome"] == "published"
    site = _publish(raw_dir, tmp_path / "site")
    before = _files(raw_dir)

    second = sources.refresh(raw_dir, site, commit="a")
    assert not second["build_needed"] and second["outcome"] == "unchanged"
    after = _files(raw_dir)
    assert {k: v for k, v in after.items() if k != "refresh.json"} == {k: v for k, v in before.items() if k != "refresh.json"}

    old, new = json.loads(before["refresh.json"]), json.loads(after["refresh.json"])
    assert new["last_checked_at_utc"] > old["last_checked_at_utc"]
    assert new["last_published_at_utc"] == old["last_published_at_utc"]
    assert [run["outcome"] for run in new["runs"]] == ["unchanged", "published"]


def test_new_code_needs_a_build_without_new_sources(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    fetched_at = sources.refresh(raw_dir, tmp_path / "site", commit="a")["manifest"]["fetched_at_utc"]
    result = sources.refresh(raw_dir, _publish(raw_dir, tmp_path / "site"), commit="b")
    assert result["build_needed"] and not result["sources_changed"]
    assert result["manifest"]["fetched_at_utc"] == fetched_at


def test_a_push_builds_even_if_nothing_changed(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site", commit="a")
    site = _publish(raw_dir, tmp_path / "site")
    result = sources.refresh(raw_dir, site, commit="a", always_build=True)
    assert result["build_needed"] and result["outcome"] == "published"


def test_missing_run_record_needs_a_build(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site")
    (site / "refresh.json").unlink()
    assert sources.refresh(raw_dir, site)["build_needed"]


def test_retry_after_a_failed_build_keeps_the_download_time(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    first = sources.refresh(raw_dir, tmp_path / "site")
    again = sources.refresh(raw_dir, tmp_path / "site")  # Nothing was published in between
    assert again["build_needed"]
    assert again["manifest"]["fetched_at_utc"] == first["manifest"]["fetched_at_utc"]


def test_truncated_source_is_stopped_and_reported(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site")
    before = _files(raw_dir)
    sha256 = _one_project_fewer(sources)
    with pytest.raises(ImplausibleChangeError) as error:
        sources.refresh(raw_dir, site)
    assert "projects: 5 to 4" in str(error.value) and sha256 in str(error.value)
    assert _files(raw_dir) == before


@pytest.mark.parametrize(
    ("published", "message"),
    [
        ({"records": 6}, "projects"),
        ({"records": 4}, "projects"),
        ({"total_contract_cost_php": "285000000.00"}, "total contract cost"),
        ({"total_contract_cost_php": "230000000.00"}, "total contract cost"),
        ({"newest_edit_date": "2025-08-04"}, "newest edit date"),
    ],
)
def test_each_csv_limit(tmp_path: Path, published: dict[str, Any], message: str) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site", sha256="0" * 64, **published)
    with pytest.raises(ImplausibleChangeError, match=message):
        sources.refresh(raw_dir, site)


def test_small_changes_pass(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site", sha256="0" * 64, total_contract_cost_php="240000000.00")
    result = sources.refresh(raw_dir, site)
    assert result["sources_changed"] and result["outcome"] == "published"


def test_fewer_regions_are_stopped(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site")
    sources.bodies["regions"] = json.dumps(json.loads(sources.bodies["regions"])[1:]).encode()
    with pytest.raises(ImplausibleChangeError, match=r"psgc_regions\.json.*records: 6 to 5"):
        sources.refresh(raw_dir, site)


def test_a_person_accepts_exactly_one_file(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site")
    sha256 = _one_project_fewer(sources)
    with pytest.raises(ImplausibleChangeError):
        sources.refresh(raw_dir, site, accept_sha256="f" * 64)
    sources.refresh(raw_dir, site, accept_sha256=sha256)
    record = json.loads((raw_dir / "refresh.json").read_text(encoding="utf-8"))
    assert record["runs"][0]["accepted_sha256"] == sha256

    # Accepting one file does not excuse another
    sources.bodies["regions"] = json.dumps(json.loads(sources.bodies["regions"])[1:]).encode()
    with pytest.raises(ImplausibleChangeError, match="psgc_regions"):
        sources.refresh(raw_dir, site, accept_sha256=sha256)


def test_accepted_hash_must_be_a_hash(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="SHA-256"):
        Sources(tmp_path).refresh(tmp_path / "raw", tmp_path / "site", accept_sha256="$(whoami)")


def test_checks_without_a_baseline_are_recorded(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site", total_contract_cost_php=None)  # As published before this change
    run = json.loads(json.dumps(sources.refresh(raw_dir, site)))["run"]
    assert run["checks_not_run"] == [f"{CSV}: total contract cost", f"{CSV}: newest edit date"]


def test_run_history_is_limited(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site")
    record = json.loads((site / "refresh.json").read_text(encoding="utf-8"))
    record["runs"] *= 52
    (site / "refresh.json").write_text(json.dumps(record), encoding="utf-8")
    sources.refresh(raw_dir, site)
    runs = json.loads((raw_dir / "refresh.json").read_text(encoding="utf-8"))["runs"]
    assert len(runs) == 52 and runs[0]["outcome"] == "unchanged"


def _serve(sources: Sources, site: Path) -> None:
    for name in ("summary.json", "refresh.json"):
        sources.bodies[f"{SITE}/{name}"] = (site / name).read_bytes()


def test_published_state_can_come_from_the_live_site(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    _serve(sources, _publish(raw_dir, tmp_path / "site"))
    runner = tmp_path / "empty-runner"
    assert sources.refresh(runner, SITE)["outcome"] == "unchanged"
    assert (runner / CSV).read_bytes() == sources.csv


def test_first_refresh_of_a_site_without_a_run_record(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path, **{"refresh.json": [httpx.Response(404)]})
    sources.refresh(raw_dir, tmp_path / "site")
    _serve(sources, _publish(raw_dir, tmp_path / "site"))
    result = sources.refresh(raw_dir, SITE)
    assert result["build_needed"] and not result["sources_changed"]


@pytest.mark.parametrize("answer", [httpx.Response(404), httpx.Response(200, text="<html>"), httpx.Response(200, json={"provenance": None})])
def test_unreadable_site_stops_unless_allowed(tmp_path: Path, answer: httpx.Response) -> None:
    sources = Sources(tmp_path, **{"summary.json": [answer, answer]})
    with pytest.raises(SourceFetchError, match="published"):
        sources.refresh(tmp_path / "raw", SITE)
    assert not (tmp_path / "raw").exists()
    result = sources.refresh(tmp_path / "raw", SITE, allow_unreadable=True)
    assert result["build_needed"]


def test_command_line_fails_with_the_reason(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: Any, **options: Any) -> None:
        raise ImplausibleChangeError("projects: 5 to 1")

    monkeypatch.setattr(cli, "refresh_sources", refuse)
    monkeypatch.setattr("sys.argv", ["infrapulse", "fetch", "--raw-dir", str(tmp_path)])
    with pytest.raises(SystemExit, match="projects: 5 to 1"):
        cli.main()


def test_export_publishes_the_run_record(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    build_warehouse(raw_dir, tmp_path / "w.duckdb")
    export_bi_artifacts(tmp_path / "w.duckdb", tmp_path / "exports", raw_dir=raw_dir)
    assert sources.refresh(raw_dir, tmp_path / "exports" / "web")["outcome"] == "unchanged"
