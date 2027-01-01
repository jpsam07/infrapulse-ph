"""The optional weekly Dagster refresh, run with the real Dagster package. Needs `--group orchestration`. No network."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from orchestration.dagster import assets
from orchestration.dagster.definitions import load_definitions
from tests.test_fetch import Sources

pytest.importorskip("dagster")

STEPS = ("raw_bettergov_dlt", "duckdb_awap_warehouse", "dbt_medallion_models", "lakehouse_delta_iceberg", "bi_exports", "feature_snapshot")


class Stack:
    """The self-hosted folders, with stand-ins for the sources and for each pipeline step."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.raw, self.exports = tmp_path / "raw", tmp_path / "exports"
        self.sources = Sources(tmp_path)
        self.ran: list[str] = []
        self.failing = ""
        monkeypatch.setenv("INFRAPULSE_RAW_DIR", str(self.raw))
        monkeypatch.setenv("INFRAPULSE_EXPORT_DIR", str(self.exports))
        monkeypatch.setattr(assets, "refresh_sources", self.sources.refresh)
        for name in STEPS:
            monkeypatch.setattr(assets, f"run_{name}", lambda name=name: self._step(name))

    def _step(self, name: str) -> dict[str, str]:
        if name == self.failing:
            raise RuntimeError("simulated failure")
        self.ran.append(name)
        if name == "bi_exports":  # What a real export publishes
            web = self.exports / "web"
            web.mkdir(parents=True, exist_ok=True)
            manifest = json.loads((self.raw / "manifest.json").read_text(encoding="utf-8"))
            (web / "summary.json").write_text(json.dumps({"provenance": manifest}), encoding="utf-8")
            shutil.copy(self.raw / "refresh.json", web)
        return {"step": name}

    def run(self, job: str = "weekly_refresh_job") -> bool:
        self.ran = []
        return load_definitions().resolve_job_def(job).execute_in_process(raise_on_error=False).success

    def outcomes(self) -> list[str]:
        record = json.loads((self.exports / "web" / "refresh.json").read_text(encoding="utf-8"))
        return [run["outcome"] for run in record["runs"]]


@pytest.fixture
def stack(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Stack:
    return Stack(tmp_path, monkeypatch)


def test_changed_sources_run_every_step(stack: Stack) -> None:
    assert stack.run()
    assert set(stack.ran) == set(STEPS)


def test_unchanged_sources_record_a_no_op_and_skip_the_pipeline(stack: Stack) -> None:
    stack.run()
    assert stack.run()
    assert stack.ran == []
    assert stack.outcomes() == ["unchanged", "published"]


def test_a_failed_build_is_tried_again_with_unchanged_sources(stack: Stack, monkeypatch: pytest.MonkeyPatch) -> None:
    stack.failing = "dbt_medallion_models"
    assert not stack.run()
    stack.failing = ""
    assert stack.run()
    assert set(stack.ran) == set(STEPS)


def test_the_existing_pipeline_job_downloads_nothing(stack: Stack) -> None:
    stack.run()
    stack.sources.urls.clear()
    assert stack.run("medallion_pipeline_job")
    assert set(stack.ran) == set(STEPS) and stack.sources.urls == []


@pytest.mark.parametrize(("setting", "status"), [(None, "STOPPED"), ("off", "STOPPED"), ("on", "RUNNING")])
def test_the_schedule_is_off_unless_the_setting_is_on(monkeypatch: pytest.MonkeyPatch, setting: str | None, status: str) -> None:
    if setting is None:
        monkeypatch.delenv("INFRAPULSE_REFRESH_SCHEDULE", raising=False)
    else:
        monkeypatch.setenv("INFRAPULSE_REFRESH_SCHEDULE", setting)
    (schedule,) = load_definitions().schedules
    assert schedule.default_status.name == status
    assert schedule.cron_schedule == "17 2 * * 1" and schedule.job_name == "weekly_refresh_job"


def test_an_unclear_setting_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INFRAPULSE_REFRESH_SCHEDULE", "true")
    with pytest.raises(ValueError, match="on or off"):
        load_definitions()
