"""Pydantic v2 schema for config-driven reusable medallion ETL pipeline templates."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator


class MedallionLayersSpec(BaseModel):
    """Logical table names for each medallion layer."""

    model_config = ConfigDict(extra="forbid")

    bronze: str = Field(min_length=1)
    silver: str = Field(min_length=1)
    quarantine: str = Field(min_length=1)
    gold: list[str] = Field(min_length=1)


class MedallionPipelineSpec(BaseModel):
    """Declarative YAML contract driving reusable Bronze/Silver/Gold medallion builds."""

    model_config = ConfigDict(extra="forbid")

    apiVersion: str = Field(default="infrapulse.ph/v1")
    kind: Literal["MedallionPipelineSpec"] = "MedallionPipelineSpec"
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    engine: Literal["duckdb", "pyspark"] = "duckdb"
    primary_key: str = Field(min_length=1)
    business_key: str = Field(min_length=1)
    contract_path: str = Field(min_length=1)
    monetary_columns: list[str] = Field(min_length=1)
    partition_column: str = Field(default="infra_year")
    awap_enabled: bool = True
    enforce_sla: bool = False
    layers: MedallionLayersSpec
    dq_rules: list[str] = Field(min_length=1)

    @field_validator("monetary_columns", "dq_rules")
    @classmethod
    def _no_empty_entries(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value if item and item.strip()]
        if len(cleaned) != len(value):
            raise ValueError("List entries must be non-empty strings.")
        return cleaned


def load_medallion_spec(spec_path: Path) -> MedallionPipelineSpec:
    """Load and validate a YAML medallion pipeline template specification."""
    if not spec_path.is_file():
        raise FileNotFoundError(f"Medallion template spec not found: {spec_path}")
    raw = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Medallion template spec must be a YAML mapping: {spec_path}")
    return MedallionPipelineSpec.model_validate(raw)
