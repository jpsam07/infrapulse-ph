"""Build and clean the browser-executed Marimo html-wasm notebook from Gold JSON receipts."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from infrapulse.eda import EdaReport

DEFAULT_NOTEBOOK_SOURCE = Path("notebooks/01_flood_control_story.py")
DEFAULT_GOLD_WEB_DIR = Path("data/exports/web")
DEFAULT_EVAL_BASELINE = Path("eval/baseline.json")
DEFAULT_STAGING_DIR = Path("data/exports/notebook_staging")
DEFAULT_WASM_OUTPUT_DIR = Path("web/public/notebook")
DEFAULT_EXPORT_MODE = "run"
DEFAULT_SHOW_CODE = True

REQUIRED_SUMMARY_KEYS = (
    "totals",
    "regional_summary",
    "rainfall_vs_spend",
    "top_contracts_by_region",
)
REQUIRED_EVAL_KEYS = ("total_samples", "macro_f1")

_EDA_SENTINEL = "    embedded_eda_json: str | None = None"
_SUMMARY_SENTINEL = "    embedded_summary_json: str | None = None"
_EVAL_SENTINEL = "    embedded_eval_json: str | None = None"

_DISALLOWED_LEAK_EXTENSIONS = (".duckdb", ".csv", ".parquet")
_DISALLOWED_LEAK_NAMES = (".env",)


def _load_json_object(path: Path, label: str) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing required {label} at '{path}'. Run `uv run infrapulse export-bi` first."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object in {label} ('{path}').")
    return data


def validate_gold_json_inputs(
    eda_path: Path,
    summary_path: Path,
    eval_path: Path,
) -> tuple[str, str, str]:
    """Validate eda.json, summary.json, and eval.json and return compact JSON strings."""
    eda_obj = _load_json_object(eda_path, "eda.json")
    EdaReport.model_validate(eda_obj)

    summary_obj = _load_json_object(summary_path, "summary.json")
    missing_summary = [key for key in REQUIRED_SUMMARY_KEYS if key not in summary_obj]
    if missing_summary:
        raise ValueError(f"summary.json is missing required keys: {', '.join(missing_summary)}")

    eval_obj = _load_json_object(eval_path, "eval.json")
    missing_eval = [key for key in REQUIRED_EVAL_KEYS if key not in eval_obj]
    if missing_eval:
        raise ValueError(f"eval.json is missing required keys: {', '.join(missing_eval)}")

    return (
        json.dumps(eda_obj, separators=(",", ":")),
        json.dumps(summary_obj, separators=(",", ":")),
        json.dumps(eval_obj, separators=(",", ":")),
    )


def build_wasm_staging_notebook(
    source_notebook: Path,
    staging_notebook: Path,
    *,
    eda_json: str,
    summary_json: str,
    eval_json: str,
) -> Path:
    """Create a self-contained staging notebook with embedded Gold JSON payloads."""
    if not source_notebook.is_file():
        raise FileNotFoundError(f"Source notebook not found: '{source_notebook}'")

    source_text = source_notebook.read_text(encoding="utf-8")
    replacements = (
        (_EDA_SENTINEL, f"    embedded_eda_json: str | None = {eda_json!r}"),
        (_SUMMARY_SENTINEL, f"    embedded_summary_json: str | None = {summary_json!r}"),
        (_EVAL_SENTINEL, f"    embedded_eval_json: str | None = {eval_json!r}"),
    )

    staged_text = source_text
    for sentinel, replacement in replacements:
        if sentinel not in staged_text:
            raise ValueError(
                f"Expected sentinel line {sentinel!r} in '{source_notebook}' before staging."
            )
        staged_text = staged_text.replace(sentinel, replacement, 1)

    staging_notebook.parent.mkdir(parents=True, exist_ok=True)
    staging_notebook.write_text(staged_text, encoding="utf-8")
    return staging_notebook


def clean_wasm_export_dir(output_dir: Path) -> list[str]:
    """Remove stray CLAUDE.md files, guarantee .nojekyll and index.html, and guard against leaks."""
    if not output_dir.is_dir():
        raise FileNotFoundError(f"WASM output directory does not exist: '{output_dir}'")

    removed: list[str] = []
    for claude_file in sorted(output_dir.rglob("CLAUDE.md")):
        if claude_file.is_file():
            claude_file.unlink()
            removed.append(str(claude_file.relative_to(output_dir)))

    index_html = output_dir / "index.html"
    if not index_html.is_file():
        raise FileNotFoundError(f"Expected Marimo WASM entrypoint missing: '{index_html}'")

    nojekyll = output_dir / ".nojekyll"
    if not nojekyll.exists():
        nojekyll.write_text("", encoding="utf-8")

    for item in output_dir.rglob("*"):
        if not item.is_file():
            continue
        name_lower = item.name.lower()
        if (
            name_lower in _DISALLOWED_LEAK_NAMES
            or name_lower.startswith(".env.")
            or any(name_lower.endswith(ext) for ext in _DISALLOWED_LEAK_EXTENSIONS)
        ):
            raise ValueError(f"Unexpected private or raw file leaked into WASM output: '{item}'")

    return removed


def build_marimo_export_command(
    staging_notebook: Path,
    output_dir: Path,
    *,
    mode: str = DEFAULT_EXPORT_MODE,
    show_code: bool = DEFAULT_SHOW_CODE,
) -> list[str]:
    """Build the `marimo export html-wasm` CLI command for the requested mode."""
    if mode not in {"edit", "run"}:
        raise ValueError(f"Unsupported Marimo WASM export mode: {mode!r}. Use 'edit' or 'run'.")

    cmd = [
        sys.executable,
        "-m",
        "marimo",
        "-y",
        "export",
        "html-wasm",
        "--mode",
        mode,
    ]
    if mode == "run":
        cmd.append("--show-code" if show_code else "--no-show-code")
    cmd.extend(
        [
            "--no-sandbox",
            "-o",
            str(output_dir),
            "-f",
            str(staging_notebook),
        ]
    )
    return cmd


def enable_wasm_edit_autorun(index_html: Path) -> bool:
    """Enable auto_instantiate in a Marimo html-wasm edit-mode export so cells render on load."""
    if not index_html.is_file():
        raise FileNotFoundError(f"Expected Marimo WASM entrypoint missing: '{index_html}'")

    original = index_html.read_text(encoding="utf-8")
    updated = original.replace('"auto_instantiate": false', '"auto_instantiate": true').replace(
        "auto_instantiate&quot;: false", "auto_instantiate&quot;: true"
    )
    if updated != original:
        index_html.write_text(updated, encoding="utf-8")
        return True
    return False


def export_wasm_notebook(
    *,
    source_notebook: Path = DEFAULT_NOTEBOOK_SOURCE,
    gold_web_dir: Path = DEFAULT_GOLD_WEB_DIR,
    eval_path: Path = DEFAULT_EVAL_BASELINE,
    staging_dir: Path = DEFAULT_STAGING_DIR,
    output_dir: Path = DEFAULT_WASM_OUTPUT_DIR,
    mode: str = DEFAULT_EXPORT_MODE,
    show_code: bool = DEFAULT_SHOW_CODE,
) -> dict[str, Any]:
    """Validate Gold JSON receipts, stage a self-contained notebook, and export html-wasm."""
    eda_path = gold_web_dir / "eda.json"
    summary_path = gold_web_dir / "summary.json"
    eda_json, summary_json, eval_json = validate_gold_json_inputs(
        eda_path=eda_path,
        summary_path=summary_path,
        eval_path=eval_path,
    )

    staging_notebook = staging_dir / f"{source_notebook.stem}_wasm.py"
    build_wasm_staging_notebook(
        source_notebook,
        staging_notebook,
        eda_json=eda_json,
        summary_json=summary_json,
        eval_json=eval_json,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    cmd = build_marimo_export_command(staging_notebook, output_dir, mode=mode, show_code=show_code)
    subprocess.run(
        cmd,
        check=True,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=120,
    )

    removed_files = clean_wasm_export_dir(output_dir)
    auto_instantiate_enabled = False
    if mode == "edit":
        auto_instantiate_enabled = enable_wasm_edit_autorun(output_dir / "index.html")
    asset_count = sum(1 for item in output_dir.rglob("*") if item.is_file())

    return {
        "mode": mode,
        "show_code": show_code if mode == "run" else None,
        "auto_instantiate_enabled": auto_instantiate_enabled,
        "output_dir": str(output_dir),
        "index_html": str(output_dir / "index.html"),
        "nojekyll": str(output_dir / ".nojekyll"),
        "staging_notebook": str(staging_notebook),
        "removed_files": removed_files,
        "asset_count": asset_count,
        "embedded_bytes": len(eda_json.encode("utf-8"))
        + len(summary_json.encode("utf-8"))
        + len(eval_json.encode("utf-8")),
    }
