"""Offline Tier 1 tests for config-driven reusable medallion ETL templates (CAP-13)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from infrapulse.templates import load_medallion_spec, run_medallion_template
from tests.test_phase10_lakehouse import _write_psgc_and_weather

SPEC_PATH = Path("contracts/pipelines/flood_control_medallion.yaml")
FIXTURE_PATH = Path("tests/fixtures/phase10_two_snapshot_real_rows.json")


def _stage_real_fixture_raw_dir(tmp_path: Path) -> Path:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    raw_dir = tmp_path / "raw"
    _write_psgc_and_weather(raw_dir)

    rows = fixture["snapshot_1"]
    fieldnames = fixture["headers"]
    with (raw_dir / "bettergov_flood_control.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return raw_dir


def test_medallion_template_executes_real_rows_idempotently(tmp_path: Path) -> None:
    raw_dir = _stage_real_fixture_raw_dir(tmp_path)
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    lakehouse_dir = tmp_path / "lakehouse"
    lineage_path = tmp_path / "lineage" / "openlineage.jsonl"

    first = run_medallion_template(
        SPEC_PATH,
        raw_dir,
        db_path,
        lakehouse_dir=lakehouse_dir,
        batch_id="tpl-run-1",
        openlineage_path=lineage_path,
    )
    second = run_medallion_template(
        SPEC_PATH,
        raw_dir,
        db_path,
        lakehouse_dir=lakehouse_dir,
        batch_id="tpl-run-2",
        openlineage_path=lineage_path,
    )

    assert first["template_name"] == "bettergov-flood-control-medallion"
    assert first["contract_id"] == "infrapulse-bettergov-flood-control"
    assert first["warehouse"]["awap"]["awap_status"] == "PUBLISHED"
    assert first["warehouse"]["financial_reconciliation"]["reconciled"] is True
    assert first["warehouse"]["silver_rows_total"] == second["warehouse"]["silver_rows_total"]
    assert first["lakehouse"] is not None
    assert (
        first["lakehouse"]["tables"]["gold.fact_flood_projects"]["iceberg"][
            "duplicated_parquet_bytes"
        ]
        == 0
    )
    assert lineage_path.is_file()


def test_invalid_medallion_template_spec_fails_before_writing(tmp_path: Path) -> None:
    bad_spec = tmp_path / "bad_template.yaml"
    bad_spec.write_text(
        "apiVersion: infrapulse.ph/v1\nkind: MedallionPipelineSpec\nname: broken\n",
        encoding="utf-8",
    )

    with pytest.raises(ValidationError):
        load_medallion_spec(bad_spec)
