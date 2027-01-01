"""The pinned DPWH status source: its contract and its download. No network."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import httpx
import pytest

from infrapulse.contracts import load_pinned_status_source
from infrapulse.fetch import SourceFetchError
from tests.test_fetch import Sources, _files

NAME = "dpwh_transparency_details.parquet"
NEWER = "f" * 40


def _downloads(sources: Sources) -> int:
    return sum("/resolve/" in url for url in sources.urls)


def _publish(raw_dir: Path, site: Path) -> Path:
    site.mkdir(exist_ok=True)
    manifest = json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8"))
    (site / "summary.json").write_text(json.dumps({"provenance": manifest}), encoding="utf-8")
    (site / "refresh.json").write_bytes((raw_dir / "refresh.json").read_bytes())
    return site


def test_the_contract_pins_one_file_and_its_reference_date() -> None:
    pin = load_pinned_status_source()
    assert pin.revision == "648ea96af4f7625d606fda0b78803917913a26b7"
    assert pin.sha256.startswith("953f0bf9") and pin.bytes == 114_819_143
    assert pin.reference_date == dt.date(2025, 10, 27)
    assert set(pin.statuses) == {"Completed", "On-Going", "For Procurement", "Terminated", "Not Yet Started"}


def test_the_pinned_file_is_downloaded_and_described(tmp_path: Path) -> None:
    sources = Sources(tmp_path)
    entry = sources.fetch(tmp_path / "raw")["sources"][NAME]
    content = (tmp_path / "raw" / NAME).read_bytes()
    assert hashlib.sha256(content).hexdigest() == entry["sha256"] == sources.pin.sha256
    assert entry["version"] == sources.pin.revision and f"/resolve/{sources.pin.revision}/" in entry["url"]


def test_a_file_with_the_pinned_hash_is_not_downloaded_again(tmp_path: Path) -> None:
    sources = Sources(tmp_path)
    sources.fetch(tmp_path / "raw")
    sources.fetch(tmp_path / "raw")
    assert _downloads(sources) == 1


def test_wrong_content_changes_no_file(tmp_path: Path) -> None:
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.fetch(raw_dir)
    (raw_dir / NAME).write_bytes(b"damaged")
    before = _files(raw_dir)
    sources.bodies[f"resolve/{sources.pin.revision}"] = b"something else"
    with pytest.raises(SourceFetchError, match=rf"{NAME}.*SHA-256"):
        sources.fetch(raw_dir)
    assert _files(raw_dir) == before


def test_an_unchanged_refresh_on_an_empty_runner_does_not_download_it(tmp_path: Path) -> None:
    sources = Sources(tmp_path)
    sources.refresh(tmp_path / "raw", tmp_path / "site")
    site = _publish(tmp_path / "raw", tmp_path / "site")
    result = sources.refresh(tmp_path / "runner", site)
    assert result["outcome"] == "unchanged" and _downloads(sources) == 1


def test_a_new_pin_needs_a_build_and_no_acceptance(tmp_path: Path) -> None:
    """A new pin was already reviewed in a pull request, even if it has fewer rows."""
    raw_dir, sources = tmp_path / "raw", Sources(tmp_path)
    sources.refresh(raw_dir, tmp_path / "site")
    site = _publish(raw_dir, tmp_path / "site")
    content = b"another file"
    sources.pin = sources.pin.model_copy(
        update={"revision": NEWER, "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content), "records": 1}
    )
    sources.bodies = {f"resolve/{NEWER}": content, **sources.bodies}
    assert sources.refresh(raw_dir, site)["sources_changed"]
    assert (raw_dir / NAME).read_bytes() == content


def test_a_newer_revision_is_recorded_and_not_loaded(tmp_path: Path) -> None:
    sources = Sources(tmp_path)
    assert sources.refresh(tmp_path / "raw", tmp_path / "site")["run"]["newer_status_revision"] is None
    sources.bodies["huggingface.co/api"] = json.dumps({"sha": NEWER}).encode()
    result = sources.refresh(tmp_path / "raw", tmp_path / "site")
    assert result["run"]["newer_status_revision"] == NEWER
    assert result["manifest"]["sources"][NAME]["version"] == sources.pin.revision


@pytest.mark.parametrize("answer", [httpx.Response(503), httpx.Response(200, text="<html>"), httpx.Response(200, json={"sha": "../x"})])
def test_the_refresh_continues_without_a_revision_answer(tmp_path: Path, answer: httpx.Response) -> None:
    run = Sources(tmp_path, **{"huggingface.co/api": [answer]}).refresh(tmp_path / "raw", tmp_path / "site")["run"]
    assert run["newer_status_revision"] is None
    assert f"{NAME}: newest revision" in run["checks_not_run"]
