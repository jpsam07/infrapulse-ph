"""Config-driven reusable medallion ETL template runner (DuckDB default engine)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from infrapulse.contracts import load_odcs_contract
from infrapulse.lakehouse import export_lakehouse_delta_and_iceberg
from infrapulse.templates.spec import load_medallion_spec
from infrapulse.warehouse import build_warehouse


def _resolve_contract_path(contract_path: str, spec_path: Path) -> Path:
    candidate = Path(contract_path)
    if candidate.is_file():
        return candidate
    # Resolve relative to repository root (two parents above contracts/pipelines/*.yaml) or spec dir
    for base in (spec_path.parent, spec_path.parent.parent, spec_path.parent.parent.parent):
        resolved = base / contract_path
        if resolved.is_file():
            return resolved
    return candidate


def run_medallion_template(
    spec_path: Path,
    raw_dir: Path,
    db_path: Path,
    *,
    lakehouse_dir: Path | None = None,
    batch_id: str | None = None,
    enforce_sla: bool | None = None,
    fail_gold_audit: bool = False,
    openlineage_path: Path | None = None,
) -> dict[str, Any]:
    """Validate a declarative medallion template spec and execute the medallion build."""
    spec = load_medallion_spec(spec_path)
    if spec.engine != "duckdb":
        raise ValueError(
            f"Template engine '{spec.engine}' requires the PySpark runner (`infrapulse.spark_runner`)."
        )

    contract_file = _resolve_contract_path(spec.contract_path, spec_path)
    contract = load_odcs_contract(contract_file)

    effective_enforce_sla = spec.enforce_sla if enforce_sla is None else enforce_sla
    warehouse_summary = build_warehouse(
        raw_dir=raw_dir,
        db_path=db_path,
        batch_id=batch_id,
        fail_gold_audit=fail_gold_audit,
        enforce_sla=effective_enforce_sla,
        openlineage_path=openlineage_path,
    )

    lakehouse_receipt: dict[str, Any] | None = None
    if lakehouse_dir is not None:
        lakehouse_receipt = export_lakehouse_delta_and_iceberg(
            db_path=db_path,
            lakehouse_dir=lakehouse_dir,
            export_iceberg=True,
        )

    return {
        "template_name": spec.name,
        "template_version": spec.version,
        "engine": spec.engine,
        "contract_id": contract.id,
        "contract_version": contract.version,
        "primary_key": spec.primary_key,
        "monetary_columns": list(spec.monetary_columns),
        "awap_enabled": spec.awap_enabled,
        "warehouse": warehouse_summary,
        "lakehouse": lakehouse_receipt,
    }
