"""Runtime OpenLineage v2 event emitter with schema and column-lineage facets (CAP-14)."""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import uuid
from pathlib import Path
from typing import Any, Literal

import httpx

from infrapulse.lineage import build_lineage_manifest

logger = logging.getLogger(__name__)

OPENLINEAGE_SPEC_URL = "https://openlineage.io/spec/2-0-2/OpenLineage.json#/$defs/RunEvent"
OPENLINEAGE_PRODUCER = "https://github.com/jpsam07/infrapulse-ph"
SCHEMA_FACET_URL = "https://openlineage.io/spec/facets/1-1-1/SchemaDatasetFacet.json"
COLUMN_LINEAGE_FACET_URL = "https://openlineage.io/spec/facets/1-2-0/ColumnLineageDatasetFacet.json"
ERROR_FACET_URL = "https://openlineage.io/spec/facets/1-0-1/ErrorMessageRunFacet.json"

EventType = Literal["START", "COMPLETE", "FAIL"]


def _build_column_lineage_facet(model_name: str, namespace: str) -> dict[str, Any] | None:
    manifest = build_lineage_manifest()
    model = manifest.get("models", {}).get(model_name)
    if not isinstance(model, dict):
        return None
    fields: dict[str, Any] = {}
    for col_name, col_meta in model.get("columns", {}).items():
        input_fields = []
        for upstream in col_meta.get("upstream", []):
            if "." in upstream:
                ds_name, field_name = upstream.split(".", 1)
            else:
                ds_name, field_name = "bronze_flood_projects", upstream
            input_fields.append(
                {
                    "namespace": namespace,
                    "name": ds_name,
                    "field": field_name,
                }
            )
        fields[col_name] = {
            "inputFields": input_fields,
            "transformationDescription": col_meta.get("transformation", ""),
            "transformationType": "TRANSFORMATION",
        }
    return {
        "_producer": OPENLINEAGE_PRODUCER,
        "_schemaURL": COLUMN_LINEAGE_FACET_URL,
        "fields": fields,
    }


def _build_schema_facet(fields: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "_producer": OPENLINEAGE_PRODUCER,
        "_schemaURL": SCHEMA_FACET_URL,
        "fields": [{"name": name, "type": dtype} for name, dtype in fields],
    }


def build_default_warehouse_datasets(namespace: str = "infrapulse-ph") -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build OpenLineage input and output dataset descriptors with schema and column-lineage facets."""
    inputs = [
        {
            "namespace": namespace,
            "name": "bronze_flood_projects",
            "facets": {
                "schema": _build_schema_facet(
                    [
                        ("global_id", "VARCHAR"),
                        ("contract_id", "VARCHAR"),
                        ("region", "VARCHAR"),
                        ("province", "VARCHAR"),
                        ("abc_raw", "VARCHAR"),
                        ("contract_cost_raw", "VARCHAR"),
                        ("infra_year", "INTEGER"),
                    ]
                )
            },
        },
        {
            "namespace": namespace,
            "name": "bronze_psgc_provinces",
            "facets": {
                "schema": _build_schema_facet(
                    [("code", "VARCHAR"), ("name", "VARCHAR"), ("region_code", "VARCHAR")]
                )
            },
        },
        {
            "namespace": namespace,
            "name": "bronze_weather_daily",
            "facets": {
                "schema": _build_schema_facet(
                    [("region_key", "VARCHAR"), ("weather_date", "DATE"), ("precipitation_mm", "DOUBLE")]
                )
            },
        },
    ]

    silver_cl = _build_column_lineage_facet("silver_flood_projects", namespace)
    fact_cl = _build_column_lineage_facet("fact_flood_projects", namespace)

    silver_facets: dict[str, Any] = {
        "schema": _build_schema_facet(
            [
                ("global_id", "VARCHAR"),
                ("contract_id", "VARCHAR"),
                ("region_key", "VARCHAR"),
                ("psgc_province_code", "VARCHAR"),
                ("abc_php", "DECIMAL(18,2)"),
                ("contract_cost_php", "DECIMAL(18,2)"),
                ("budget_variance_pct", "DOUBLE"),
                ("contractor_clean", "VARCHAR"),
            ]
        )
    }
    if silver_cl is not None:
        silver_facets["columnLineage"] = silver_cl

    fact_facets: dict[str, Any] = {
        "schema": _build_schema_facet(
            [
                ("global_id", "VARCHAR"),
                ("contract_id", "VARCHAR"),
                ("location_key", "VARCHAR"),
                ("contractor_key", "BIGINT"),
                ("abc_php", "DECIMAL(18,2)"),
                ("contract_cost_php", "DECIMAL(18,2)"),
                ("budget_variance_pct", "DOUBLE"),
                ("infra_year", "INTEGER"),
            ]
        )
    }
    if fact_cl is not None:
        fact_facets["columnLineage"] = fact_cl

    outputs = [
        {"namespace": namespace, "name": "silver_flood_projects", "facets": silver_facets},
        {"namespace": namespace, "name": "fact_flood_projects", "facets": fact_facets},
    ]
    return inputs, outputs


class OpenLineageEmitter:
    """Emit OpenLineage v2 RunEvents to local JSONL (Tier 1) and optional Marquez HTTP (Tier 2)."""

    def __init__(
        self,
        *,
        output_path: Path | None = None,
        namespace: str = "infrapulse-ph",
        marquez_url: str | None = None,
        http_timeout_seconds: float = 2.0,
    ) -> None:
        self.output_path = output_path
        self.namespace = namespace
        self.marquez_url = marquez_url if marquez_url is not None else os.getenv("OPENLINEAGE_URL")
        self.http_timeout_seconds = http_timeout_seconds

    def new_run_id(self) -> str:
        return str(uuid.uuid4())

    def emit(
        self,
        *,
        event_type: EventType,
        job_name: str,
        run_id: str,
        inputs: list[dict[str, Any]] | None = None,
        outputs: list[dict[str, Any]] | None = None,
        error_message: str | None = None,
        run_facets: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        facets: dict[str, Any] = dict(run_facets or {})
        if error_message is not None:
            facets["errorMessage"] = {
                "_producer": OPENLINEAGE_PRODUCER,
                "_schemaURL": ERROR_FACET_URL,
                "message": error_message,
                "programmingLanguage": "PYTHON",
            }

        event: dict[str, Any] = {
            "eventType": event_type,
            "eventTime": dt.datetime.now(dt.UTC).isoformat().replace("+00:00", "Z"),
            "run": {
                "runId": run_id,
                "facets": facets,
            },
            "job": {
                "namespace": self.namespace,
                "name": job_name,
                "facets": {},
            },
            "inputs": inputs or [],
            "outputs": outputs or [],
            "producer": OPENLINEAGE_PRODUCER,
            "schemaURL": OPENLINEAGE_SPEC_URL,
        }

        if self.output_path is not None:
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            with self.output_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(event, default=str) + "\n")

        if self.marquez_url:
            endpoint = self.marquez_url.rstrip("/")
            if not endpoint.endswith("/api/v1/lineage"):
                endpoint = f"{endpoint}/api/v1/lineage"
            try:
                httpx.post(endpoint, json=event, timeout=self.http_timeout_seconds).raise_for_status()
            except Exception as exc:
                # Lineage must not stop the pipeline. The message can hold credentials, so log only the type.
                logger.warning("Marquez is configured but did not accept a lineage event (%s).", type(exc).__name__)

        return event
