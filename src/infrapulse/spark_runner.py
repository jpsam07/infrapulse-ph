"""Bounded local PySpark batch MERGE INTO and Structured Streaming parity runner (CAP-13)."""

from __future__ import annotations

import shutil
from decimal import Decimal
from pathlib import Path
from typing import Any

from infrapulse.warehouse import parse_decimal


def spark_is_available() -> bool:
    """Return True if PySpark and a working Java runtime are available locally."""
    if shutil.which("java") is None:
        return False
    try:
        import pyspark  # noqa: F401
    except ImportError:
        return False
    return True


def _require_pyspark() -> Any:
    try:
        from pyspark.sql import SparkSession
    except ImportError as exc:
        raise RuntimeError(
            "PySpark is not installed. Install the optional `spark` dependency group "
            "(`uv sync --group spark`) to run `pytest -m spark`."
        ) from exc
    return SparkSession


def create_bounded_spark_session(app_name: str = "infrapulse-spark-parity") -> Any:
    """Create a bounded local[2] SparkSession with UI disabled for deterministic parity tests."""
    SparkSession = _require_pyspark()
    return (
        SparkSession.builder.master("local[2]")
        .appName(app_name)
        .config("spark.ui.enabled", "false")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.default.parallelism", "2")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )


def _normalize_spark_row(row: dict[str, Any], snapshot_order: int) -> dict[str, Any]:
    abc = parse_decimal(
        row.get("ABC") or row.get("ApprovedBudgetForContract") or row.get("abc_php")
    )
    cost = parse_decimal(row.get("ContractCost") or row.get("contract_cost_php"))
    return {
        "contract_id": str(row.get("ContractID") or row.get("contract_id") or "").strip(),
        "global_id": str(row.get("GlobalID") or row.get("global_id") or "").strip(),
        "region": str(row.get("Region") or row.get("region") or "").strip(),
        "province": str(row.get("Province") or row.get("province") or "").strip(),
        "contractor": str(row.get("Contractor") or row.get("contractor") or "").strip(),
        "infra_year": int(row.get("InfraYear") or row.get("infra_year") or 0),
        "abc_php": abc if abc is not None else Decimal("0.00"),
        "contract_cost_php": cost if cost is not None else Decimal("0.00"),
        "snapshot_order": int(snapshot_order),
    }


def run_spark_batch_merge_parity(
    snapshot_v1_rows: list[dict[str, Any]],
    snapshot_v2_rows: list[dict[str, Any]],
    target_dir: Path,
) -> dict[str, Any]:
    """Run bounded local PySpark batch MERGE/upsert parity with exact DECIMAL(18, 2) totals."""
    from pyspark.sql import Window
    from pyspark.sql import functions as F
    from pyspark.sql.types import DecimalType, IntegerType, StringType, StructField, StructType

    schema = StructType(
        [
            StructField("contract_id", StringType(), False),
            StructField("global_id", StringType(), False),
            StructField("region", StringType(), False),
            StructField("province", StringType(), False),
            StructField("contractor", StringType(), False),
            StructField("infra_year", IntegerType(), False),
            StructField("abc_php", DecimalType(18, 2), False),
            StructField("contract_cost_php", DecimalType(18, 2), False),
            StructField("snapshot_order", IntegerType(), False),
        ]
    )

    spark = create_bounded_spark_session("infrapulse-batch-merge-parity")
    try:
        v1_data = [_normalize_spark_row(r, 1) for r in snapshot_v1_rows]
        v2_data = [_normalize_spark_row(r, 2) for r in snapshot_v2_rows]

        df_v1 = spark.createDataFrame(v1_data, schema=schema)
        df_v2 = spark.createDataFrame(v2_data, schema=schema)

        # Deterministic MERGE INTO semantics: union base + updates and keep latest snapshot_order per contract_id
        merged_union = df_v1.unionByName(df_v2)
        window = Window.partitionBy("contract_id").orderBy(F.col("snapshot_order").desc())
        merged = (
            merged_union.withColumn("_rn", F.row_number().over(window))
            .filter(F.col("_rn") == 1)
            .drop("_rn")
        )

        target_dir.parent.mkdir(parents=True, exist_ok=True)
        merged.write.mode("overwrite").parquet(str(target_dir))

        persisted = spark.read.parquet(str(target_dir))
        agg = persisted.agg(
            F.count("*").alias("cnt"),
            F.sum("abc_php").alias("sum_abc"),
            F.sum("contract_cost_php").alias("sum_cost"),
        ).collect()[0]

        rows_by_contract = {
            r["contract_id"]: {
                "province": r["province"],
                "region": r["region"],
                "abc_php": f"{r['abc_php']:.2f}",
                "contract_cost_php": f"{r['contract_cost_php']:.2f}",
                "snapshot_order": int(r["snapshot_order"]),
            }
            for r in persisted.collect()
        }

        return {
            "engine": "pyspark-local[2]",
            "contract_count": int(agg["cnt"]),
            "total_abc_php": f"{agg['sum_abc']:.2f}",
            "total_cost_php": f"{agg['sum_cost']:.2f}",
            "rows_by_contract": rows_by_contract,
            "target_dir": str(target_dir),
        }
    finally:
        spark.stop()


def run_spark_structured_streaming_parity(
    input_dir: Path,
    checkpoint_dir: Path,
    sink_dir: Path,
) -> dict[str, Any]:
    """Run micro-batch Structured Streaming with durable checkpointing and idempotent foreachBatch upsert."""
    from pyspark.sql import Window
    from pyspark.sql import functions as F
    from pyspark.sql.types import DecimalType, IntegerType, StringType, StructField, StructType

    schema = StructType(
        [
            StructField("contract_id", StringType(), False),
            StructField("global_id", StringType(), False),
            StructField("region", StringType(), False),
            StructField("province", StringType(), False),
            StructField("contractor", StringType(), False),
            StructField("infra_year", IntegerType(), False),
            StructField("abc_php", DecimalType(18, 2), False),
            StructField("contract_cost_php", DecimalType(18, 2), False),
            StructField("snapshot_order", IntegerType(), False),
        ]
    )

    spark = create_bounded_spark_session("infrapulse-streaming-parity")
    batches_committed: list[int] = []
    try:
        sink_dir.mkdir(parents=True, exist_ok=True)
        checkpoint_dir.mkdir(parents=True, exist_ok=True)

        def _idempotent_foreach_batch(batch_df: Any, batch_id: int) -> None:
            if batch_df.isEmpty():
                return
            batches_committed.append(int(batch_id))
            existing_parquet = list(sink_dir.glob("*.parquet"))
            if existing_parquet:
                existing_df = spark.read.schema(schema).parquet(str(sink_dir))
                combined = existing_df.unionByName(batch_df)
            else:
                combined = batch_df

            window = Window.partitionBy("contract_id").orderBy(F.col("snapshot_order").desc())
            deduped = (
                combined.withColumn("_rn", F.row_number().over(window))
                .filter(F.col("_rn") == 1)
                .drop("_rn")
            )
            staging_dir = sink_dir.parent / f"{sink_dir.name}_staging_{batch_id}"
            deduped.write.mode("overwrite").parquet(str(staging_dir))
            if sink_dir.exists():
                shutil.rmtree(sink_dir)
            staging_dir.rename(sink_dir)

        stream_df = spark.readStream.schema(schema).json(str(input_dir))
        query = (
            stream_df.writeStream.option("checkpointLocation", str(checkpoint_dir))
            .trigger(availableNow=True)
            .foreachBatch(_idempotent_foreach_batch)
            .start()
        )
        query.awaitTermination()

        persisted = spark.read.schema(schema).parquet(str(sink_dir))
        agg = persisted.agg(
            F.count("*").alias("cnt"),
            F.sum("abc_php").alias("sum_abc"),
            F.sum("contract_cost_php").alias("sum_cost"),
        ).collect()[0]

        return {
            "engine": "pyspark-structured-streaming",
            "batches_committed": batches_committed,
            "contract_count": int(agg["cnt"]),
            "total_abc_php": f"{agg['sum_abc']:.2f}",
            "total_cost_php": f"{agg['sum_cost']:.2f}",
            "checkpoint_dir": str(checkpoint_dir),
            "sink_dir": str(sink_dir),
        }
    finally:
        spark.stop()
