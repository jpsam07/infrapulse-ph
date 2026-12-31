"""Bounded local PySpark batch MERGE INTO and Structured Streaming parity tests (CAP-13)."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from infrapulse.spark_runner import (
    run_spark_batch_merge_parity,
    run_spark_structured_streaming_parity,
    spark_is_available,
)
from infrapulse.warehouse import parse_decimal

FIXTURE_PATH = Path("tests/fixtures/phase10_two_snapshot_real_rows.json")


@pytest.mark.spark
def test_pyspark_batch_merge_matches_duckdb_centavo_totals(tmp_path: Path) -> None:
    if not spark_is_available():
        pytest.skip("Java runtime or PySpark not installed locally")

    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    v1_rows = fixture["snapshot_1"]
    v2_rows = fixture["snapshot_2"]

    # Expected exact Decimal totals from latest snapshot per ContractID
    latest_by_contract: dict[str, dict[str, object]] = {}
    for row in v1_rows:
        latest_by_contract[str(row["ContractID"])] = row
    for row in v2_rows:
        latest_by_contract[str(row["ContractID"])] = row

    expected_abc = sum(
        (parse_decimal(r["ABC"]) or Decimal("0.00"))
        for r in latest_by_contract.values()
    )
    expected_cost = sum(
        (parse_decimal(r["ContractCost"]) or Decimal("0.00"))
        for r in latest_by_contract.values()
    )

    result = run_spark_batch_merge_parity(v1_rows, v2_rows, tmp_path / "spark_merged")

    assert result["contract_count"] == len(latest_by_contract)
    assert Decimal(result["total_abc_php"]) == expected_abc
    assert Decimal(result["total_cost_php"]) == expected_cost
    assert result["rows_by_contract"]["24EE0036"]["province"] == "PALAWAN"


@pytest.mark.spark
def test_pyspark_structured_streaming_checkpoint_is_idempotent(tmp_path: Path) -> None:
    if not spark_is_available():
        pytest.skip("Java runtime or PySpark not installed locally")

    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    input_dir = tmp_path / "stream_in"
    checkpoint_dir = tmp_path / "checkpoint"
    sink_dir = tmp_path / "sink"
    input_dir.mkdir(parents=True, exist_ok=True)

    def _to_json_lines(rows: list[dict[str, object]], order: int) -> str:
        lines = []
        for row in rows:
            abc = parse_decimal(row["ABC"]) or Decimal("0.00")
            cost = parse_decimal(row["ContractCost"]) or Decimal("0.00")
            lines.append(
                json.dumps(
                    {
                        "contract_id": str(row["ContractID"]),
                        "global_id": str(row["GlobalID"]),
                        "region": str(row["Region"]),
                        "province": str(row["Province"]),
                        "contractor": str(row["Contractor"]),
                        "infra_year": int(row["InfraYear"]),  # type: ignore[arg-type]
                        "abc_php": float(abc),
                        "contract_cost_php": float(cost),
                        "snapshot_order": order,
                    }
                )
            )
        return "\n".join(lines) + "\n"

    (input_dir / "batch_01.jsonl").write_text(
        _to_json_lines(fixture["snapshot_1"], 1), encoding="utf-8"
    )
    (input_dir / "batch_02.jsonl").write_text(
        _to_json_lines(fixture["snapshot_2"], 2), encoding="utf-8"
    )

    first_run = run_spark_structured_streaming_parity(input_dir, checkpoint_dir, sink_dir)
    second_run = run_spark_structured_streaming_parity(input_dir, checkpoint_dir, sink_dir)

    assert first_run["contract_count"] == len(fixture["snapshot_1"])
    assert len(first_run["batches_committed"]) >= 1
    # Rerun with no new files commits zero new batches and preserves exact row count
    assert second_run["batches_committed"] == []
    assert second_run["contract_count"] == first_run["contract_count"]
    assert second_run["total_cost_php"] == first_run["total_cost_php"]
