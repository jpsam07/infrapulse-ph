"""Keep secrets and personal paths out of the files that run the project."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_compose_secrets_have_no_default() -> None:
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    uses = re.findall(r"\$\{(\w*(?:PASSWORD|SECRET)\w*)([^}]*)\}", compose)
    assert uses
    assert [name for name, rest in uses if not rest.startswith(":?")] == []


def test_no_home_directory_paths() -> None:
    # Raw receipts, archived specs, and the log are records that stay as written.
    found = subprocess.run(
        ["git", "grep", "-nE", "/(Users|home)/[a-z]+/", "--", ":!.knowledge/raw", ":!openspec/changes/archive", ":!.knowledge/wiki/log.md"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if found.returncode > 1:
        pytest.skip("not a Git checkout")
    assert found.stdout == ""
