"""Offline tests for Marimo html-wasm notebook staging, triage parity, and export cleanup."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from infrapulse.export import export_bi_artifacts
from infrapulse.notebook_export import (
    DEFAULT_EXPORT_MODE,
    DEFAULT_NOTEBOOK_SOURCE,
    DEFAULT_SHOW_CODE,
    build_marimo_export_command,
    build_wasm_staging_notebook,
    clean_wasm_export_dir,
    enable_wasm_edit_autorun,
    validate_gold_json_inputs,
)
from infrapulse.triage import TriageInput, triage_project
from infrapulse.warehouse import build_warehouse
from tests.test_milestone1 import _write_real_sample_fixture


def _extract_notebook_triage_fn() -> Any:
    """Import and execute the pure-Python triage helper cell from notebooks/01_flood_control_story.py."""
    nb_text = DEFAULT_NOTEBOOK_SOURCE.read_text(encoding="utf-8")
    match = re.search(
        r"@app\.cell\(hide_code=True\)\ndef _\(Path, json, re\):\n(.*?)\n    return load_gold_json, triage_offline_local",
        nb_text,
        re.DOTALL,
    )
    assert match is not None, "Could not locate triage_offline_local cell in notebook"
    body_lines = [
        line[4:] if line.startswith("    ") else line for line in match.group(1).splitlines()
    ]
    namespace: dict[str, Any] = {"Path": Path, "json": json, "re": re}
    exec("\n".join(body_lines), namespace)
    return namespace["triage_offline_local"]


def test_wasm_staging_notebook_builds_from_offline_fixtures_and_runs_cleanly(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    export_dir = tmp_path / "exports"
    _write_real_sample_fixture(raw_dir)

    build_warehouse(raw_dir, db_path, batch_id="wasm-stage-batch")
    export_bi_artifacts(db_path, export_dir, raw_dir=raw_dir)

    eval_path = tmp_path / "eval.json"
    eval_path.write_text(
        json.dumps({"total_samples": 150, "macro_f1": 0.9802}),
        encoding="utf-8",
    )

    eda_json, summary_json, eval_json = validate_gold_json_inputs(
        eda_path=export_dir / "web" / "eda.json",
        summary_path=export_dir / "web" / "summary.json",
        eval_path=eval_path,
    )
    summary_obj = json.loads(summary_json)
    assert summary_obj["top_contracts_by_region"], "Expected top_contracts_by_region in summary.json"

    staging_nb = tmp_path / "staging" / "01_flood_control_story_wasm.py"
    build_wasm_staging_notebook(
        DEFAULT_NOTEBOOK_SOURCE,
        staging_nb,
        eda_json=eda_json,
        summary_json=summary_json,
        eval_json=eval_json,
    )
    assert staging_nb.is_file()

    # Check with marimo linter (0 errors/warnings)
    check_proc = subprocess.run(
        [sys.executable, "-m", "marimo", "check", str(staging_nb)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert check_proc.returncode == 0, f"marimo check failed:\n{check_proc.stdout}\n{check_proc.stderr}"

    # Execute from an empty working directory to prove zero filesystem or DuckDB dependency
    empty_cwd = tmp_path / "isolated_cwd"
    empty_cwd.mkdir()
    run_proc = subprocess.run(
        [sys.executable, str(staging_nb)],
        cwd=empty_cwd,
        check=False,
        capture_output=True,
        text=True,
    )
    assert run_proc.returncode == 0, f"staging notebook run failed:\n{run_proc.stdout}\n{run_proc.stderr}"


def test_notebook_offline_triage_matches_core_triage_engine() -> None:
    triage_offline_local = _extract_notebook_triage_fn()

    cases = [
        ("Construction of Concrete Revetment along Pampanga River", "", 50_000_000.0, 49_500_000.0, False),
        ("Construction of Pumping Station and Drainage System", "", 80_000_000.0, 79_000_000.0, False),
        ("Construction of Slope Protection with Gabions", "", 40_000_000.0, 39_500_000.0, False),
        ("Dredging and Desilting of Bulacao River", "", 95_000_000.0, 102_000_000.0, False),
        ("Construction of Earthfill Dike and Levee", "", 120_000_000.0, 118_000_000.0, True),
        ("Construction of Drainage Canal along Main Street", "", 30_000_000.0, 29_000_000.0, False),
        ("Construction of Flood Mitigation Structure, Phase III", "Construction of Flood Mitigation Structure", 60_000_000.0, 59_000_000.0, False),
        ("Construction of Revetment Wall and Drainage Culvert", "", 75_000_000.0, 76_000_000.0, True),
    ]

    for desc, work_type, abc, cost, psgc_flag in cases:
        core = triage_project(
            TriageInput(
                project_description=desc,
                type_of_work=work_type,
                abc_php=abc,
                contract_cost_php=cost,
                has_psgc_region_mismatch=psgc_flag,
            ),
            provider="offline",
        )
        nb = triage_offline_local(
            project_description=desc,
            type_of_work=work_type,
            abc_php=abc,
            contract_cost_php=cost,
            has_psgc_region_mismatch=psgc_flag,
        )
        assert nb["predicted_class"] == core.predicted_class
        assert nb["confidence"] == core.confidence
        assert nb["needs_human_review"] == core.needs_human_review
        assert nb["escalation_reasons"] == core.escalation_reasons
        assert nb["rationale"] == core.rationale


def test_clean_wasm_export_dir_removes_claude_md_and_guards_leaks(tmp_path: Path) -> None:
    out_dir = tmp_path / "notebook"
    out_dir.mkdir()
    (out_dir / "index.html").write_text("<html></html>", encoding="utf-8")
    (out_dir / "CLAUDE.md").write_text("stray file", encoding="utf-8")
    (out_dir / "assets").mkdir()
    (out_dir / "assets" / "CLAUDE.md").write_text("nested stray", encoding="utf-8")

    removed = clean_wasm_export_dir(out_dir)
    assert "CLAUDE.md" in removed
    assert "assets/CLAUDE.md" in removed
    assert not (out_dir / "CLAUDE.md").exists()
    assert (out_dir / ".nojekyll").is_file()

    # Guard against leaked DuckDB or env files
    (out_dir / "infrapulse.duckdb").write_text("bad", encoding="utf-8")
    with pytest.raises(ValueError, match="leaked"):
        clean_wasm_export_dir(out_dir)

    # Guard against missing index.html
    missing_dir = tmp_path / "missing_index"
    missing_dir.mkdir()
    with pytest.raises(FileNotFoundError, match="index.html"):
        clean_wasm_export_dir(missing_dir)


def test_build_marimo_export_command_uses_run_show_code_by_default(tmp_path: Path) -> None:
    staging = tmp_path / "story_wasm.py"
    out_dir = tmp_path / "notebook"

    assert DEFAULT_EXPORT_MODE == "run"
    assert DEFAULT_SHOW_CODE is True

    default_cmd = build_marimo_export_command(staging, out_dir)
    assert "--mode" in default_cmd
    assert default_cmd[default_cmd.index("--mode") + 1] == "run"
    assert "--show-code" in default_cmd
    assert "--no-show-code" not in default_cmd
    assert "--no-sandbox" in default_cmd
    assert str(out_dir) in default_cmd
    assert str(staging) in default_cmd

    hidden_run_cmd = build_marimo_export_command(staging, out_dir, mode="run", show_code=False)
    assert hidden_run_cmd[hidden_run_cmd.index("--mode") + 1] == "run"
    assert "--no-show-code" in hidden_run_cmd
    assert "--show-code" not in hidden_run_cmd

    edit_cmd = build_marimo_export_command(staging, out_dir, mode="edit")
    assert edit_cmd[edit_cmd.index("--mode") + 1] == "edit"
    assert "--show-code" not in edit_cmd
    assert "--no-show-code" not in edit_cmd

    with pytest.raises(ValueError, match="Unsupported Marimo WASM export mode"):
        build_marimo_export_command(staging, out_dir, mode="invalid")


def test_enable_wasm_edit_autorun_flips_auto_instantiate_in_index_html(tmp_path: Path) -> None:
    index_html = tmp_path / "index.html"
    index_html.write_text(
        '<script>{"runtime":{"auto_instantiate": false}}</script>'
        '<marimo-config data-config="{&quot;auto_instantiate&quot;: false}"></marimo-config>',
        encoding="utf-8",
    )

    assert enable_wasm_edit_autorun(index_html) is True
    updated = index_html.read_text(encoding="utf-8")
    assert '"auto_instantiate": true' in updated
    assert "auto_instantiate&quot;: true" in updated
    assert "false" not in updated
    assert enable_wasm_edit_autorun(index_html) is False
