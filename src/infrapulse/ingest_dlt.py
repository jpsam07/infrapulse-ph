"""Incremental dlt ingestion with bounded HTTP 429 retry, poison-pill DLQ, and SHA-256 provenance."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import dlt
import duckdb
import httpx

from infrapulse.contracts import load_odcs_contract, validate_csv_schema


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_with_backoff(
    url: str,
    *,
    requester: Callable[[str], httpx.Response] | None = None,
    max_retries: int = 3,
    base_delay_seconds: float = 0.05,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> httpx.Response:
    """Fetch a URL with bounded exponential backoff on HTTP 429 and transient 5xx responses."""
    call = requester or (lambda target: httpx.get(target, timeout=30.0, follow_redirects=True))
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            resp = call(url)
            if resp.status_code in {429, 500, 502, 503, 504}:
                if attempt < max_retries:
                    retry_after = resp.headers.get("Retry-After")
                    delay = float(retry_after) if (retry_after and retry_after.isdigit()) else base_delay_seconds * (2**attempt)
                    sleep_fn(min(delay, 5.0))
                    continue
                resp.raise_for_status()
            resp.raise_for_status()
            return resp
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt < max_retries:
                sleep_fn(base_delay_seconds * (2**attempt))
                continue
            raise
    assert last_exc is not None
    raise last_exc


def parse_json_payloads_with_dlq(
    raw_payloads: list[str],
    dlq_path: Path,
    *,
    batch_id: str,
) -> tuple[list[dict[str, Any]], int]:
    """Parse JSON payloads and route malformed poison-pill entries to a JSONL dead-letter queue."""
    valid: list[dict[str, Any]] = []
    dlq_entries: list[dict[str, Any]] = []
    ts = dt.datetime.now(dt.UTC).isoformat()

    for idx, raw in enumerate(raw_payloads):
        try:
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise ValueError("Expected JSON object")
            valid.append(parsed)
        except Exception as exc:
            dlq_entries.append(
                {
                    "batch_id": batch_id,
                    "quarantined_at_utc": ts,
                    "record_index": idx,
                    "error": str(exc),
                    "raw_payload": raw,
                }
            )

    if dlq_entries:
        dlq_path.parent.mkdir(parents=True, exist_ok=True)
        with dlq_path.open("a", encoding="utf-8") as fh:
            for entry in dlq_entries:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return valid, len(dlq_entries)


def ingest_raw_batch_dlt(
    raw_dir: Path,
    db_path: Path,
    *,
    work_dir: Path | None = None,
    batch_id: str | None = None,
    dataset_name: str = "dlt_bronze",
) -> dict[str, Any]:
    """Ingest BetterGov flood-control CSV via dlt with hermetic pipeline state and merge deduplication."""
    odcs_contract = load_odcs_contract()
    csv_path = raw_dir / "bettergov_flood_control.csv"
    if not csv_path.is_file():
        raise FileNotFoundError(f"BetterGov CSV not found at {csv_path}")

    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        validate_csv_schema(reader.fieldnames or [], contract=odcs_contract)
        rows = list(reader)

    run_batch = batch_id or dt.datetime.now(dt.UTC).strftime("dlt-%Y%m%dT%H%M%SZ")
    ingested_at = dt.datetime.now(dt.UTC).isoformat()
    csv_sha256 = sha256_file(csv_path)

    pipelines_root = (work_dir or db_path.parent) / ".dlt_pipelines"
    pipelines_root.mkdir(parents=True, exist_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    dlq_path = pipelines_root / f"dlq_{run_batch}.jsonl"
    dlq_count = 0

    @dlt.resource(
        name="bettergov_flood_control_raw",
        write_disposition="merge",
        primary_key="global_id",
    )
    def flood_control_rows() -> Iterator[dict[str, Any]]:
        nonlocal dlq_count
        state = dlt.current.resource_state()
        state["last_batch_id"] = run_batch
        state["last_csv_sha256"] = csv_sha256
        state["last_ingested_at_utc"] = ingested_at

        seen_in_batch: set[str] = set()
        for idx, row in enumerate(rows):
            gid = (row.get("GlobalID") or "").strip()
            if not gid or gid in seen_in_batch:
                dlq_count += 1
                dlq_path.parent.mkdir(parents=True, exist_ok=True)
                with dlq_path.open("a", encoding="utf-8") as dlq_fh:
                    dlq_fh.write(
                        json.dumps(
                            {
                                "batch_id": run_batch,
                                "record_index": idx,
                                "reason": "missing_or_duplicate_global_id",
                                "raw_payload": row,
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
                continue
            seen_in_batch.add(gid)
            normalized = {k: (v or "").strip() for k, v in row.items() if k is not None}
            normalized["global_id"] = gid
            normalized["batch_id"] = run_batch
            normalized["ingested_at_utc"] = ingested_at
            yield normalized

    con = duckdb.connect(str(db_path))
    try:
        pipeline = dlt.pipeline(
            pipeline_name="infrapulse_bettergov",
            pipelines_dir=str(pipelines_root),
            destination=dlt.destinations.duckdb(credentials=con),
            dataset_name=dataset_name,
        )
        load_info = pipeline.run(flood_control_rows())
        load_info.raise_on_failed_jobs()

        total_loaded = con.execute(
            f"SELECT COUNT(*) FROM {dataset_name}.bettergov_flood_control_raw"
        ).fetchone()
        loaded_rows = int(total_loaded[0]) if total_loaded else 0
    finally:
        con.close()

    return {
        "batch_id": run_batch,
        "odcs_contract": f"{odcs_contract.id}@{odcs_contract.version}",
        "source_csv_sha256": csv_sha256,
        "input_rows": len(rows),
        "dlt_table": f"{dataset_name}.bettergov_flood_control_raw",
        "dlt_loaded_rows": loaded_rows,
        "dlq_rows": dlq_count,
        "dlq_path": str(dlq_path) if dlq_count > 0 else None,
        "pipelines_dir": str(pipelines_root),
    }
