"""Declarative ODCS YAML and Pydantic v2 data contracts, schema drift detection, reconciliation, and DQ SLA gates."""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import duckdb
import yaml
from pydantic import BaseModel, Field

DEFAULT_ODCS_CONTRACT_PATH = (
    Path(__file__).resolve().parents[2] / "contracts" / "bettergov_flood_control.odcs.yaml"
)

REQUIRED_MANIFEST_SOURCES: tuple[str, ...] = (
    "bettergov_flood_control.csv",
    "psgc_regions.json",
    "psgc_provinces.json",
    "open_meteo_daily.json",
)


STATUS_CONTRACT_PATH = DEFAULT_ODCS_CONTRACT_PATH.with_name("dpwh_contract_status.odcs.yaml")
STATUS_FILE_NAME = "dpwh_transparency_details.parquet"


class SchemaDriftError(ValueError):
    """Raised when an upstream raw dataset is missing required contract columns."""


class DQSlaViolationError(RuntimeError):
    """Raised when a pipeline run breaches blocking DQ SLA thresholds under strict enforcement."""


class FinancialReconciliationError(RuntimeError):
    """Raised when centavo-exact DECIMAL(18,2) reconciliation fails across Bronze, Silver, and Quarantine."""


class OdcsColumnSpec(BaseModel):
    """Single column specification in an ODCS YAML contract."""

    name: str = Field(min_length=1)
    logicalType: str = Field(min_length=1)
    physicalType: str = Field(min_length=1)
    required: bool = True
    primaryKey: bool = False


class OdcsTableSpec(BaseModel):
    """Table/dataset schema entry in an ODCS YAML contract."""

    name: str = Field(min_length=1)
    physicalType: str = Field(min_length=1)
    description: str = ""
    properties: list[OdcsColumnSpec] = Field(min_length=1)


class OdcsSlaSpec(BaseModel):
    """SLA thresholds declared in an ODCS YAML contract."""

    max_quarantine_rate_pct: float = Field(default=5.0, ge=0.0, le=100.0)
    min_silver_rows: int = Field(default=1, ge=0)
    warn_psgc_mismatch_pct: float = Field(default=2.0, ge=0.0, le=100.0)
    warn_cost_exceeds_abc_pct: float = Field(default=10.0, ge=0.0, le=100.0)
    financial_reconciliation_tolerance_php: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    max_project_count_change_pct: Decimal = Field(default=Decimal("5"), ge=Decimal("0"))
    max_total_cost_change_pct: Decimal = Field(default=Decimal("10"), ge=Decimal("0"))
    min_due_date_agreement_pct: Decimal = Field(default=Decimal("99"), ge=Decimal("0"), le=Decimal("100"))


class OdcsCustomProperty(BaseModel):
    """One named value in an ODCS YAML contract."""

    property: str = Field(min_length=1)
    value: Any


class PinnedSource(BaseModel):
    """One reviewed revision of a published file, and the date its records describe."""

    repository: str = Field(pattern=r"^[\w.-]+/[\w.-]+$")
    revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    path: str = Field(min_length=1)
    license: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)
    records: int = Field(gt=0)
    reference_date: dt.date
    statuses: tuple[str, ...] = Field(min_length=1)


class OdcsDataContract(BaseModel):
    """Versioned Open Data Contract Standard (ODCS v3) contract."""

    apiVersion: str = Field(min_length=1)
    kind: Literal["DataContract"] = "DataContract"
    id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    status: str = Field(min_length=1)
    name: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    schema_tables: list[OdcsTableSpec] = Field(alias="schema", min_length=1)
    slaProperties: OdcsSlaSpec
    customProperties: list[OdcsCustomProperty] = Field(default_factory=list)

    def required_columns(self, table_name: str = "bettergov_flood_control") -> tuple[str, ...]:
        for table in self.schema_tables:
            if table.name == table_name:
                return tuple(col.name for col in table.properties if col.required)
        raise KeyError(f"Table '{table_name}' not found in ODCS contract '{self.id}'")

    def to_sla_thresholds(self) -> DQSlaThresholds:
        return DQSlaThresholds(
            max_quarantine_rate_pct=self.slaProperties.max_quarantine_rate_pct,
            min_silver_rows=self.slaProperties.min_silver_rows,
            warn_psgc_mismatch_pct=self.slaProperties.warn_psgc_mismatch_pct,
            warn_cost_exceeds_abc_pct=self.slaProperties.warn_cost_exceeds_abc_pct,
        )


@lru_cache(maxsize=4)
def load_odcs_contract(contract_path: Path = DEFAULT_ODCS_CONTRACT_PATH) -> OdcsDataContract:
    """Load and validate an ODCS YAML contract from disk."""
    raw = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"ODCS contract at {contract_path} must be a YAML mapping")
    return OdcsDataContract.model_validate(raw)


def load_pinned_status_source() -> PinnedSource:
    """Return the pinned DPWH status file that the data contract names."""
    contract = load_odcs_contract(STATUS_CONTRACT_PATH)
    return PinnedSource.model_validate({item.property: item.value for item in contract.customProperties})


def _default_required_columns() -> tuple[str, ...]:
    return load_odcs_contract().required_columns("bettergov_flood_control")


REQUIRED_BETTERGOV_COLUMNS: tuple[str, ...] = _default_required_columns()


class SourceManifestEntry(BaseModel):
    """Contract for a single downloaded source entry in data/raw/manifest.json."""

    url: str = Field(min_length=1)
    license: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)
    records: int = Field(ge=0)
    date_range: str | None = None
    version: str | None = None
    total_contract_cost_php: Decimal | None = None
    newest_edit_date: str | None = None


class ProvenanceManifest(BaseModel):
    """Contract for the full raw acquisition provenance manifest."""

    fetched_at_utc: str = Field(min_length=10)
    sources: dict[str, SourceManifestEntry]

    def missing_required_sources(self) -> list[str]:
        return [name for name in REQUIRED_MANIFEST_SOURCES if name not in self.sources]


def read_manifest(raw_dir: Path) -> ProvenanceManifest | None:
    """Return the manifest of the downloaded files, or None if it is missing or unreadable."""
    try:
        return ProvenanceManifest.model_validate_json((raw_dir / "manifest.json").read_bytes())
    except (OSError, ValueError):
        return None


class DQSlaThresholds(BaseModel):
    """ADR-0002 / ODCS SLA gate thresholds for blocking failures and hygiene warnings."""

    max_quarantine_rate_pct: float = Field(default=5.0, ge=0.0, le=100.0)
    min_silver_rows: int = Field(default=1, ge=0)
    warn_psgc_mismatch_pct: float = Field(default=2.0, ge=0.0, le=100.0)
    warn_cost_exceeds_abc_pct: float = Field(default=10.0, ge=0.0, le=100.0)


class FinancialReconciliationResult(BaseModel):
    """Centavo-exact DECIMAL(18,2) conservation receipt across Bronze, Silver, and Quarantine."""

    bronze_parseable_abc_php: Decimal
    silver_abc_php: Decimal
    quarantine_parseable_abc_php: Decimal
    abc_diff_php: Decimal
    bronze_parseable_cost_php: Decimal
    silver_cost_php: Decimal
    quarantine_parseable_cost_php: Decimal
    cost_diff_php: Decimal
    tolerance_php: Decimal = Decimal("0.00")
    reconciled: bool

    def to_json_dict(self) -> dict[str, Any]:
        return {
            "bronze_parseable_abc_php": f"{self.bronze_parseable_abc_php:.2f}",
            "silver_abc_php": f"{self.silver_abc_php:.2f}",
            "quarantine_parseable_abc_php": f"{self.quarantine_parseable_abc_php:.2f}",
            "abc_diff_php": f"{self.abc_diff_php:.2f}",
            "bronze_parseable_cost_php": f"{self.bronze_parseable_cost_php:.2f}",
            "silver_cost_php": f"{self.silver_cost_php:.2f}",
            "quarantine_parseable_cost_php": f"{self.quarantine_parseable_cost_php:.2f}",
            "cost_diff_php": f"{self.cost_diff_php:.2f}",
            "tolerance_php": f"{self.tolerance_php:.2f}",
            "reconciled": self.reconciled,
        }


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


def validate_csv_schema(
    headers: Sequence[str],
    contract: OdcsDataContract | None = None,
) -> list[str]:
    """Return missing required BetterGov CSV columns from ODCS YAML; raises SchemaDriftError if any are missing."""
    active_contract = contract or load_odcs_contract()
    required = active_contract.required_columns("bettergov_flood_control")
    present = {h.strip() for h in headers if h}
    missing = [col for col in required if col not in present]
    if missing:
        raise SchemaDriftError(
            f"BetterGov CSV schema drift detected against ODCS contract "
            f"'{active_contract.id}@{active_contract.version}'; "
            f"missing required columns: {', '.join(missing)}"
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
    """Evaluate batch counts against ODCS/ADR-0002 blocking and warning SLA thresholds."""
    limits = thresholds or load_odcs_contract().to_sla_thresholds()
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
            "silver_exact_decimal_types",
            "SELECT COUNT(*) FROM duckdb_columns() WHERE table_name = 'silver_flood_projects' AND column_name IN ('abc_php', 'contract_cost_php') AND data_type <> 'DECIMAL(18,2)'",
            "abc_php and contract_cost_php in silver_flood_projects must be exact DECIMAL(18,2)",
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
