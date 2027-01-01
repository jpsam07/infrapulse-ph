"""The weekly refresh reuses an unchanged site and keeps one issue for each outage. `gh` is a stand-in. No network."""

from __future__ import annotations

import io
import os
import subprocess
import tarfile
import zipfile
from pathlib import Path
from typing import Any

import pytest
import yaml

from infrapulse.contracts import STATUS_CONTRACT_PATH, STATUS_FILE_NAME

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = yaml.safe_load((ROOT / ".github/workflows/deploy-pages.yml").read_text(encoding="utf-8"))

# Logs each call, answers the two kinds of question the scripts ask, and prints the artifact for a download
FAKE_GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$GH_LOG"
case "$*" in
  *"/zip") cat "$GH_ZIP" ;;
  "api "*) echo "$GH_ARTIFACT_ID" ;;
  "issue list"*) echo "$GH_OPEN_ISSUE" ;;
  *"--body-file"*) cat "${@: -1}" >> "$GH_LOG" ;;
esac
"""


def _run(tmp_path: Path, script: str, *args: str, **env: str) -> tuple[subprocess.CompletedProcess[str], str]:
    fake = tmp_path / "bin" / "gh"
    fake.parent.mkdir(exist_ok=True)
    fake.write_text(FAKE_GH, encoding="utf-8")
    fake.chmod(0o755)
    log = tmp_path / "gh.log"
    log.write_text("", encoding="utf-8")
    defaults = {"GH_LOG": str(log), "GITHUB_REPOSITORY": "owner/site", "GH_ARTIFACT_ID": "", "GH_OPEN_ISSUE": "", "GH_ZIP": ""}
    done = subprocess.run(
        ["bash", str(ROOT / "tool" / script), *args],
        env={**os.environ, "PATH": f"{fake.parent}:{os.environ['PATH']}", **defaults, **env},
        capture_output=True,
        text=True,
        check=False,
    )
    return done, log.read_text(encoding="utf-8")


def _artifact(tmp_path: Path, refresh: str) -> Path:
    """Pack a site the way actions/upload-pages-artifact does: a tar inside a zip."""
    tar_bytes = io.BytesIO()
    with tarfile.open(fileobj=tar_bytes, mode="w") as tar:
        for name, text in {"./index.html": "old page", "./data/refresh.json": refresh}.items():
            info = tarfile.TarInfo(name)
            info.size = len(text)
            tar.addfile(info, io.BytesIO(text.encode()))
    path = tmp_path / "artifact.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("artifact.tar", tar_bytes.getvalue())
    return path


def _reuse(tmp_path: Path, *, artifact_refresh: str, artifact_id: str = "7") -> tuple[int, Path]:
    live, new, dist = tmp_path / "live", tmp_path / "new.json", tmp_path / "web" / "dist"
    live.mkdir()
    (live / "refresh.json").write_text("live record", encoding="utf-8")
    new.write_text("new record", encoding="utf-8")
    done, _ = _run(
        tmp_path, "reuse_site.sh", live.as_uri(), str(new), str(dist),
        GH_ARTIFACT_ID=artifact_id, GH_ZIP=str(_artifact(tmp_path, artifact_refresh)),
    )  # fmt: skip
    return done.returncode, dist


def test_an_unchanged_site_is_reused_with_the_new_check_date(tmp_path: Path) -> None:
    code, dist = _reuse(tmp_path, artifact_refresh="live record")
    assert code == 0
    assert (dist / "index.html").read_text(encoding="utf-8") == "old page"
    assert (dist / "data" / "refresh.json").read_text(encoding="utf-8") == "new record"


@pytest.mark.parametrize(("refresh", "artifact_id"), [("another record", "7"), ("live record", "")])
def test_a_missing_or_different_artifact_needs_a_full_build(tmp_path: Path, refresh: str, artifact_id: str) -> None:
    code, dist = _reuse(tmp_path, artifact_refresh=refresh, artifact_id=artifact_id)
    assert code != 0
    assert not dist.exists()


def _fetch_step(tmp_path: Path, *, event: str, fetch: str, reused: bool = False) -> tuple[int, str, str]:
    """Run the workflow's own script, with stand-ins for `uv run infrapulse fetch` and the reuse script."""
    script = next(s["run"] for s in WORKFLOW["jobs"]["build-and-export"]["steps"] if s.get("id") == "fetch")
    for path, text in {"bin/uv": fetch, "tool/reuse_site.sh": f"exit {0 if reused else 1}"}.items():
        (tmp_path / path).parent.mkdir(exist_ok=True)
        (tmp_path / path).write_text(f'#!/usr/bin/env bash\necho "$*" >> calls.log\n{text}\n', encoding="utf-8")
        (tmp_path / path).chmod(0o755)
    env = {
        "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "GITHUB_OUTPUT": str(tmp_path / "output"), "ACCEPT_SHA256": "",
        "GITHUB_EVENT_NAME": event, "GITHUB_SHA": "abc", "GITHUB_REPOSITORY": "owner/site", "GITHUB_REPOSITORY_OWNER": "owner",
    }  # fmt: skip
    done = subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, env={**os.environ, **env}, capture_output=True, check=False)
    return done.returncode, (tmp_path / "output").read_text(encoding="utf-8"), (tmp_path / "calls.log").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("build_needed", "reused", "build"), [("true", False, "true"), ("false", True, "false"), ("false", False, "true")]
)
def test_a_scheduled_run_builds_only_when_it_must(tmp_path: Path, build_needed: str, reused: bool, build: str) -> None:
    code, output, calls = _fetch_step(
        tmp_path, event="schedule", fetch=f"echo '{{\"build_needed\": {build_needed}}}'", reused=reused
    )
    assert code == 0 and output == f"build={build}\n"
    assert "--published https://owner.github.io/site/data --commit abc" in calls
    assert "--allow-unreadable" not in calls and "--always-build" not in calls


def test_a_push_always_builds_and_can_repair_an_unreadable_site(tmp_path: Path) -> None:
    _, _, calls = _fetch_step(tmp_path, event="push", fetch="echo '{\"build_needed\": true}'")
    assert "--allow-unreadable --always-build" in calls


def test_a_stopped_fetch_passes_its_reason_to_the_report(tmp_path: Path) -> None:
    code, output, _ = _fetch_step(tmp_path, event="schedule", fetch="echo 'projects: 9855 to 1' >&2; exit 1")
    assert code == 1
    assert output.startswith("problem<<end-") and "\nprojects: 9855 to 1\n" in output and "build=" not in output


REPORT = {"RUN_URL": "https://github.com/owner/site/actions/runs/1", "FAILED_STEP": "build: Fetch", "PROBLEM": "projects: 9855 to 1\n```\n@someone"}


def test_first_failure_opens_one_labeled_issue(tmp_path: Path) -> None:
    done, log = _run(tmp_path, "report_refresh.sh", RESULT="failure", **REPORT)
    assert done.returncode == 0, done.stderr
    assert log.count("issue create") == 1 and "--label data-refresh" in log
    assert "issue comment" not in log
    for expected in (REPORT["RUN_URL"], "build: Fetch", "projects: 9855 to 1"):
        assert expected in log
    assert log.count("```") == 2, "text from the source must not close the code block"


def test_repeated_failure_comments_on_the_open_issue(tmp_path: Path) -> None:
    done, log = _run(tmp_path, "report_refresh.sh", RESULT="cancelled", GH_OPEN_ISSUE="12", **REPORT)
    assert done.returncode == 0, done.stderr
    assert "issue comment 12" in log and "issue create" not in log


def test_recovery_closes_the_issue_with_a_link(tmp_path: Path) -> None:
    done, log = _run(tmp_path, "report_refresh.sh", RESULT="success", GH_OPEN_ISSUE="12", **REPORT)
    assert done.returncode == 0, done.stderr
    assert "issue close 12" in log and REPORT["RUN_URL"] in log


def test_success_without_an_issue_does_nothing(tmp_path: Path) -> None:
    done, log = _run(tmp_path, "report_refresh.sh", RESULT="success", **REPORT)
    assert done.returncode == 0, done.stderr
    assert log.startswith("issue list") and log.count("\n") == 1


def test_only_the_reporting_job_may_write_issues_and_none_may_write_code() -> None:
    def permissions(job: dict[str, Any]) -> dict[str, str]:
        return job.get("permissions", WORKFLOW["permissions"])

    writes = {name: {k for k, v in permissions(job).items() if v == "write"} for name, job in WORKFLOW["jobs"].items()}
    assert writes == {"build-and-export": set(), "deploy": {"pages", "id-token"}, "report": {"issues"}}


def test_user_input_never_reaches_a_script_as_code() -> None:
    scripts = [step["run"] for job in WORKFLOW["jobs"].values() for step in job["steps"] if "run" in step]
    assert not [s for s in scripts if "${{ inputs." in s or "${{ needs." in s]


def test_the_cached_file_is_the_pinned_one() -> None:
    (cache,) = [s["with"] for s in WORKFLOW["jobs"]["build-and-export"]["steps"] if s.get("uses", "").startswith("actions/cache@")]
    assert cache["path"] == f"data/raw/{STATUS_FILE_NAME}"
    assert STATUS_CONTRACT_PATH.relative_to(ROOT).as_posix() in cache["key"]


def test_every_job_has_a_time_limit() -> None:
    assert all("timeout-minutes" in job for job in WORKFLOW["jobs"].values())
