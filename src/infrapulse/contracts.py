"""Declarative Pydantic v2 data contracts, schema drift detection, and DQ SLA gates."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

import duckdb
from pydantic import BaseModel, Field

REQUIRED_BETTERGOV_COLUMNS: tuple[str, ...] = (
    "GlobalID",
    "InfraYear",
    "Region",
    "Province",
    "Municipality",
    "ImplementingOffice",
    "ProjectID",
    "ProjectDescription",
    "TypeofWork",
    "Longitude",
    "Latitude",
    "ContractID",
    "ABC",
    "ContractCost",
    "CompletionDateOriginal",
    "CompletionDateActual",
    "StartDate",
    "Contractor",
    "FundingYear",
    "LegislativeDistrict",
    "DistrictEngineeringOffice",
)

REQUIRED_MANIFEST_SOURCES: tuple[str, ...] = (
    "bettergov_flood_control.csv",
    "psgc_regions.json",
    "psgc_provinces.json",
    "open_meteo_daily.json",
)


class SchemaDriftError(ValueError):
    """Raised when an upstream raw dataset is missing required contract columns."""


class DQSlaViolationError(RuntimeError):
    """Raised when a pipeline run breaches blocking DQ SLA thresholds under strict enforcement."""


class SourceManifestEntry(BaseModel):
    """Contract for a single downloaded source entry in data/raw/manifest.json."""

    url: str = Field(min_length=1)
    license: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)
    records: int = Field(ge=0)
    date_range: str | None = None


class ProvenanceManifest(BaseModel):
    """Contract for the full raw acquisition provenance manifest."""

    fetched_at_utc: str = Field(min_length=10)
    sources: dict[str, SourceManifestEntry]

    def missing_required_sources(self) -> list[str]:
        return [name for name in REQUIRED_MANIFEST_SOURCES if name not in self.sources]


class DQSlaThresholds(BaseModel):
    """ADR-0002 SLA gate thresholds for blocking failures and hygiene warnings."""

    max_quarantine_rate_pct: float = Field(default=5.0, ge=0.0, le=100.0)
    min_silver_rows: int = Field(default=1, ge=0)
    warn_psgc_mismatch_pct: float = Field(default=2.0, ge=0.0, le=100.0)
    warn_cost_exceeds_abc_pct: float = Field(default=10.0, ge=0.0, le=100.0)


class DQSlaEvaluation(BaseModel):
    """Structured result of evaluating a pipeline batch against DQ SLA thresholds."""

    status: Literal["PASS", "WARN", "FAIL"]
    bronze_rows: int
    silver_rows: int
    quarantined_rows: int
    quarantine_rate_pct: float
    psgc_mismatch_count: int
    psgc_mismatch_pct: float
    missing_municipality_count: int
    cost_exceeds_abc_count: int
    cost_exceeds_abc_pct: float
    violations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SqlAssertionResult(BaseModel):
    """Result of a single warehouse-level DuckDB SQL contract assertion."""

    name: str
    passed: bool
    failing_rows: int
    detail: str


def validate_csv_schema(headers: Sequence[str]) -> list[str]:
    """Return missing required BetterGov CSV columns; raises SchemaDriftError if any are missing."""
    present = {h.strip() for h in headers if h}
    missing = [col for col in REQUIRED_BETTERGOV_COLUMNS if col not in present]
    if missing:
        raise SchemaDriftError(
            f"BetterGov CSV schema drift detected; missing required columns: {', '.join(missing)}"
        )
    return missing


def evaluate_dq_sla(
    *,
    bronze_rows: int,
    silver_rows: int,
    quarantined_rows: int,
    psgc_mismatch_count: int,
    missing_municipality_count: int,
    cost_exceeds_abc_count: int,
    thresholds: DQSlaThresholds | None = None,
) -> DQSlaEvaluation:
    """Evaluate batch counts against ADR-0002 blocking and warning SLA thresholds."""
    limits = thresholds or DQSlaThresholds()
    quarantine_rate_pct = round((100.0 * quarantined_rows / bronze_rows), 4) if bronze_rows > 0 else 0.0
    psgc_mismatch_pct = round((100.0 * psgc_mismatch_count / silver_rows), 4) if silver_rows > 0 else 0.0
    cost_exceeds_abc_pct = round((100.0 * cost_exceeds_abc_count / silver_rows), 4) if silver_rows > 0 else 0.0

    violations: list[str] = []
    warnings: list[str] = []

    if silver_rows < limits.min_silver_rows:
        violations.append(
            f"silver_rows ({silver_rows}) below minimum threshold ({limits.min_silver_rows})"
        )
    if quarantine_rate_pct > limits.max_quarantine_rate_pct:
        violations.append(
            f"quarantine_rate_pct ({quarantine_rate_pct:.2f}%) exceeds limit ({limits.max_quarantine_rate_pct:.2f}%)"
        )

    if psgc_mismatch_pct > limits.warn_psgc_mismatch_pct:
        warnings.append(
            f"psgc_mismatch_pct ({psgc_mismatch_pct:.2f}%) exceeds warning threshold ({limits.warn_psgc_mismatch_pct:.2f}%)"
        )
    if cost_exceeds_abc_pct > limits.warn_cost_exceeds_abc_pct:
        warnings.append(
            f"cost_exceeds_abc_pct ({cost_exceeds_abc_pct:.2f}%) exceeds warning threshold ({limits.warn_cost_exceeds_abc_pct:.2f}%)"
        )

    status: Literal["PASS", "WARN", "FAIL"]
    if violations:
        status = "FAIL"
    elif warnings:
        status = "WARN"
    else:
        status = "PASS"

    return DQSlaEvaluation(
        status=status,
        bronze_rows=bronze_rows,
        silver_rows=silver_rows,
        quarantined_rows=quarantined_rows,
        quarantine_rate_pct=quarantine_rate_pct,
        psgc_mismatch_count=psgc_mismatch_count,
        psgc_mismatch_pct=psgc_mismatch_pct,
        missing_municipality_count=missing_municipality_count,
        cost_exceeds_abc_count=cost_exceeds_abc_count,
        cost_exceeds_abc_pct=cost_exceeds_abc_pct,
        violations=violations,
        warnings=warnings,
    )


def run_warehouse_sql_assertions(con: duckdb.DuckDBPyConnection) -> list[SqlAssertionResult]:
    """Run deterministic DuckDB SQL contract checks against Silver and Gold tables."""
    checks: list[tuple[str, str, str]] = [
        (
            "silver_no_null_keys",
            "SELECT COUNT(*) FROM silver_flood_projects WHERE global_id IS NULL OR global_id = '' OR contract_id IS NULL OR contract_id = ''",
            "Every Silver project must have non-empty global_id and contract_id",
        ),
        (
            "silver_unique_global_id",
            "SELECT COUNT(*) FROM (SELECT global_id FROM silver_flood_projects GROUP BY global_id HAVING COUNT(*) > 1)",
            "global_id must be unique in silver_flood_projects",
        ),
        (
            "silver_positive_amounts",
            "SELECT COUNT(*) FROM silver_flood_projects WHERE abc_php IS NULL OR abc_php <= 0 OR contract_cost_php IS NULL OR contract_cost_php <= 0",
            "Every Silver project must have positive abc_php and contract_cost_php",
        ),
        (
            "silver_valid_date_order",
            "SELECT COUNT(*) FROM silver_flood_projects WHERE start_date IS NOT NULL AND completion_date_actual IS NOT NULL AND completion_date_actual < start_date",
            "completion_date_actual must not precede start_date in Silver",
        ),
        (
            "gold_fact_matches_silver_count",
            "SELECT ABS((SELECT COUNT(*) FROM fact_flood_projects) - (SELECT COUNT(*) FROM silver_flood_projects))",
            "fact_flood_projects row count must match silver_flood_projects exactly",
        ),
        (
            "gold_regional_share_sums_to_100",
            "SELECT CASE WHEN (SELECT COUNT(*) FROM fact_flood_projects) = 0 THEN 0 WHEN ABS((SELECT SUM(national_spend_share_pct) FROM v_kpi_regional_summary) - 100.0) <= 0.1 THEN 0 ELSE 1 END",
            "Regional national_spend_share_pct must sum to approximately 100%",
        ),
    ]

    results: list[SqlAssertionResult] = []
    for name, sql, detail in checks:
        row = con.execute(sql).fetchone()
        failing = int(row[0]) if row and row[0] is not None else 0
        results.append(
            SqlAssertionResult(
                name=name,
                passed=(failing == 0),
                failing_rows=failing,
                detail=detail,
            )
        )
    return results


def summarize_sql_assertions(results: Sequence[SqlAssertionResult]) -> dict[str, Any]:
    """Summarize SQL assertion outcomes for JSON logging and CLI output."""
    passed = sum(1 for r in results if r.passed)
    failed = [r.model_dump() for r in results if not r.passed]
    return {
        "total": len(results),
        "passed": passed,
        "failed": len(failed),
        "all_passed": len(failed) == 0,
        "failures": failed,
    }
