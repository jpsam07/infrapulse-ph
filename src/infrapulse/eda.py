"""Deterministic DuckDB exploratory data analysis (EDA) profiling and typed JSON receipts."""

from __future__ import annotations

import csv
import datetime as dt
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import duckdb
from pydantic import BaseModel, Field

from infrapulse.triage import TriageInput, triage_project
from infrapulse.warehouse import PUBLISHED_BATCH_SQL

# Approximate Philippines national geographic bounding box (degrees)
PH_LAT_MIN = 4.5
PH_LAT_MAX = 21.5
PH_LON_MIN = 116.5
PH_LON_MAX = 127.0

# Representative real DPWH contracts for verifiable end-to-end tracing
FEATURED_TRACE_IDS: tuple[str, ...] = (
    "24EE0036",
    "23I00087",
    "18EB0118",
    "23FA0034",
    "22JA0038",
)


class MissingColumnStat(BaseModel):
    column: str
    missing_count: int
    missing_pct: float


class DateColumnFormatStat(BaseModel):
    column: str
    us_mm_dd_yyyy: int
    unix_epoch_ms: int
    iso_yyyy_mm_dd: int
    blank_null: int
    other: int


class HistogramBucket(BaseModel):
    label: str
    count: int
    pct: float
    spend_php_b: float | None = None


class InventoryAudit(BaseModel):
    bronze_total_rows: int
    bronze_batch_count: int
    latest_batch_id: str | None
    latest_batch_rows: int
    silver_rows: int
    unique_contract_ids: int
    quarantine_rows: int
    dq_findings_rows: int
    unique_contractors: int
    min_year: int | None
    max_year: int | None
    bronze_missing_columns: list[MissingColumnStat]
    date_format_mix: list[DateColumnFormatStat]


class CostDistribution(BaseModel):
    count: int
    total_spend_php_b: float
    min_php_m: float
    q25_php_m: float
    median_php_m: float
    mean_php_m: float
    sd_php_m: float
    q75_php_m: float
    p90_php_m: float
    p95_php_m: float
    max_php_m: float
    iqr_php_m: float
    mad_php_m: float
    trimmed_mean_5pct_php_m: float
    buckets: list[HistogramBucket]


class ExtremeContractSample(BaseModel):
    contract_id: str
    region_key: str
    province: str
    abc_php_m: float
    contract_cost_php_m: float
    budget_variance_pct: float
    schedule_variance_days: int | None = None
    description: str


class BudgetVarianceAudit(BaseModel):
    count: int
    min_pct: float
    median_pct: float
    mean_pct: float
    max_pct: float
    exact_equal_abc_count: int
    over_abc_total_count: int
    over_abc_rounding_only_count: int
    over_abc_pct: float
    multi_component_contract_ids: int
    buckets: list[HistogramBucket]
    lowest_examples: list[ExtremeContractSample]
    highest_examples: list[ExtremeContractSample]


class ScheduleVarianceAudit(BaseModel):
    dated_count: int
    missing_target_date_count: int
    early_count: int
    on_time_count: int
    late_count: int
    late_pct: float
    one_day_after_count: int
    over_30d_count: int
    over_30d_pct: float
    due_before_window_count: int
    due_before_window_over_30d_count: int
    due_in_window_over_30d_pct: float
    min_days: int | None
    q25_days: float | None
    median_days: float | None
    mean_days: float | None
    q75_days: float | None
    max_days: int | None
    buckets: list[HistogramBucket]
    most_delayed_examples: list[ExtremeContractSample]


class YearCoverageRow(BaseModel):
    infra_year: int
    project_count: int
    spend_php_b: float
    share_of_projects_pct: float
    is_partial_coverage: bool


class CoverageAudit(BaseModel):
    completion_window_start: str | None
    completion_window_end: str | None
    by_year: list[YearCoverageRow]
    same_funding_and_infra_year_count: int
    different_funding_year_count: int


class DuplicateCoordinateCluster(BaseModel):
    latitude: float
    longitude: float
    project_count: int
    sample_province: str


class CoordinateAudit(BaseModel):
    total_rows: int
    in_ph_bounding_box_count: int
    outside_ph_bounding_box_count: int
    missing_coord_count: int
    min_lat: float | None
    max_lat: float | None
    min_lon: float | None
    max_lon: float | None
    top_shared_points: list[DuplicateCoordinateCluster]


class JointVentureRow(BaseModel):
    group: str
    is_joint_venture: bool
    project_count: int
    spend_php_b: float
    spend_share_pct: float
    median_cost_php_m: float
    mean_cost_php_m: float
    over_abc_pct: float


class LocalHhiRow(BaseModel):
    province: str
    region_key: str
    project_count: int
    spend_php_b: float
    unique_contractors: int
    local_hhi: float
    top_contractor_share_pct: float
    concentration_tier: str


class PsgcMismatchPattern(BaseModel):
    reported_region: str
    expected_psgc_region: str
    count: int


class TriageClassBreakdown(BaseModel):
    predicted_class: str
    project_count: int
    project_share_pct: float
    spend_php_b: float


class TriageTriggerBreakdown(BaseModel):
    trigger: str
    count: int
    pct: float


class FullLedgerTriageAudit(BaseModel):
    total_projects: int
    generic_type_of_work_count: int
    generic_type_of_work_pct: float
    escalated_count: int
    escalated_pct: float
    auto_approved_count: int
    auto_approved_pct: float
    classes: list[TriageClassBreakdown]
    triggers: list[TriageTriggerBreakdown]


class FanoutProof(BaseModel):
    region_key: str
    infra_year: int
    true_rows: int
    true_spend_php_b: float
    naive_joined_rows: int
    naive_spend_php_b: float
    inflation_multiplier: int


class TraceContractReceipt(BaseModel):
    contract_id: str
    role_label: str
    region_reported: str
    region_key: str
    province_reported: str
    psgc_expected_region_key: str | None
    has_psgc_region_mismatch: bool
    municipality_clean: str | None
    abc_php: float
    contract_cost_php: float
    budget_variance_pct: float
    start_date_raw: str | None
    completion_date_original_raw: str | None
    completion_date_actual_raw: str | None
    start_date_iso: str | None
    completion_date_original_iso: str | None
    completion_date_actual_iso: str | None
    schedule_variance_days: int | None
    type_of_work: str
    project_description: str
    triage_class: str
    triage_confidence: float
    needs_human_review: bool
    escalation_reasons: list[str]


class EdaReport(BaseModel):
    """Typed Phase 8 EDA statistical report powering both Marimo and the static web Story tab."""

    generated_at_utc: str
    inventory: InventoryAudit
    cost_distribution: CostDistribution
    budget_variance: BudgetVarianceAudit
    schedule_variance: ScheduleVarianceAudit
    coverage: CoverageAudit
    coordinates: CoordinateAudit
    joint_ventures: list[JointVentureRow]
    national_hhi: float
    local_hhi_min_projects: int
    local_hhi_top_provinces: list[LocalHhiRow]
    psgc_mismatch_patterns: list[PsgcMismatchPattern]
    full_ledger_triage: FullLedgerTriageAudit
    fanout_proof: FanoutProof | None = None
    trace_contracts: list[TraceContractReceipt] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


_UNIX_MS_RE = re.compile(r"^\d{12,13}(\.0)?$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
_US_DATE_RE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")


def _classify_date_string(value: str | None) -> str:
    if value is None:
        return "blank_null"
    text = str(value).strip()
    if not text:
        return "blank_null"
    if _UNIX_MS_RE.match(text):
        return "unix_epoch_ms"
    if _ISO_DATE_RE.match(text):
        return "iso_yyyy_mm_dd"
    if _US_DATE_RE.match(text):
        return "us_mm_dd_yyyy"
    return "other"


def _pct(part: int, whole: int) -> float:
    return round((100.0 * part / whole), 2) if whole > 0 else 0.0


def _hhi_tier(hhi_value: float) -> str:
    if hhi_value >= 2500.0:
        return "Highly concentrated (>= 2,500)"
    if hhi_value >= 1500.0:
        return "Moderately concentrated (1,500-2,499)"
    return "Competitive (< 1,500)"


def _fetch_one(
    con: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | None = None
) -> tuple[Any, ...]:
    row = con.execute(sql, params).fetchone() if params is not None else con.execute(sql).fetchone()
    if row is None:
        raise RuntimeError(f"Expected aggregate row from query, got None: {sql.strip()[:80]}")
    return row


def _read_raw_trace_map(raw_dir: Path | None, contract_ids: set[str]) -> dict[str, dict[str, str]]:
    raw_map: dict[str, dict[str, str]] = {}
    if not raw_dir:
        return raw_map
    csv_path = raw_dir / "bettergov_flood_control.csv"
    if not csv_path.is_file():
        return raw_map
    with csv_path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cid = (row.get("ContractID") or "").strip()
            if cid in contract_ids and cid not in raw_map:
                raw_map[cid] = {
                    "StartDate": (row.get("StartDate") or "").strip(),
                    "CompletionDateOriginal": (row.get("CompletionDateOriginal") or "").strip(),
                    "CompletionDateActual": (row.get("CompletionDateActual") or "").strip(),
                }
    return raw_map


def compute_eda_report(
    db_path: Path,
    raw_dir: Path | None = None,
    *,
    local_hhi_min_projects: int = 20,
) -> EdaReport:
    """Compute all verified Phase 8 statistical EDA metrics from DuckDB in read-only mode."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        # 1. Inventory, batch lineage, Bronze missingness, and raw date format mix
        bronze_total_rows = int(_fetch_one(con, "SELECT COUNT(*) FROM bronze_flood_projects")[0])
        bronze_batch_count = int(
            _fetch_one(con, "SELECT COUNT(DISTINCT batch_id) FROM bronze_flood_projects")[0]
        )
        latest_batch_row = con.execute(PUBLISHED_BATCH_SQL).fetchone()
        latest_batch_id = str(latest_batch_row[0]) if latest_batch_row else None

        latest_batch_rows = (
            int(
                _fetch_one(
                    con,
                    "SELECT COUNT(*) FROM bronze_flood_projects WHERE batch_id = ?",
                    [latest_batch_id],
                )[0]
            )
            if latest_batch_id
            else 0
        )

        silver_rows = int(_fetch_one(con, "SELECT COUNT(*) FROM silver_flood_projects")[0])
        quarantine_rows = int(
            _fetch_one(con, f"SELECT COUNT(*) FROM quarantine_records WHERE batch_id = ({PUBLISHED_BATCH_SQL})")[0]
        )
        dq_findings_rows = (
            int(
                _fetch_one(
                    con,
                    "SELECT COUNT(*) FROM dq_findings WHERE batch_id = ?",
                    [latest_batch_id],
                )[0]
            )
            if latest_batch_id
            else 0
        )
        meta_row = _fetch_one(
            con,
            """
            SELECT COUNT(DISTINCT contractor_clean), MIN(infra_year), MAX(infra_year),
                   COUNT(DISTINCT contract_id), MIN(completion_date_actual), MAX(completion_date_actual)
            FROM silver_flood_projects
            """,
        )
        unique_contractors = int(meta_row[0]) if meta_row[0] is not None else 0
        min_year = int(meta_row[1]) if meta_row[1] is not None else None
        max_year = int(meta_row[2]) if meta_row[2] is not None else None
        unique_contract_ids = int(meta_row[3] or 0)
        # The source lists only work completed inside this window (ADR-0017)
        window_start, window_end = meta_row[4], meta_row[5]

        bronze_cols = [
            str(r[0])
            for r in con.execute("DESCRIBE bronze_flood_projects").fetchall()
            if str(r[0]) not in {"batch_id", "ingested_at"}
        ]
        missing_stats: list[MissingColumnStat] = []
        if latest_batch_id and latest_batch_rows > 0:
            for col in bronze_cols:
                miss_cnt = int(
                    _fetch_one(
                        con,
                        f"""
                        SELECT COUNT(*)
                        FROM bronze_flood_projects
                        WHERE batch_id = ?
                          AND (
                            {col} IS NULL
                            OR TRIM(CAST({col} AS VARCHAR)) = ''
                            OR UPPER(TRIM(CAST({col} AS VARCHAR))) IN ('N/A', 'NA', 'NULL', 'NONE')
                          )
                        """,
                        [latest_batch_id],
                    )[0]
                )
                if miss_cnt > 0:
                    missing_stats.append(
                        MissingColumnStat(
                            column=col,
                            missing_count=miss_cnt,
                            missing_pct=_pct(miss_cnt, latest_batch_rows),
                        )
                    )
        missing_stats.sort(key=lambda item: (-item.missing_count, item.column))

        date_format_stats: list[DateColumnFormatStat] = []
        if latest_batch_id and latest_batch_rows > 0:
            for col in ("start_date_raw", "completion_date_original_raw", "completion_date_actual_raw"):
                counts: Counter[str] = Counter()
                for (val,) in con.execute(
                    f"SELECT {col} FROM bronze_flood_projects WHERE batch_id = ?",
                    [latest_batch_id],
                ).fetchall():
                    counts[_classify_date_string(val)] += 1
                date_format_stats.append(
                    DateColumnFormatStat(
                        column=col,
                        us_mm_dd_yyyy=counts["us_mm_dd_yyyy"],
                        unix_epoch_ms=counts["unix_epoch_ms"],
                        iso_yyyy_mm_dd=counts["iso_yyyy_mm_dd"],
                        blank_null=counts["blank_null"],
                        other=counts["other"],
                    )
                )

        inventory = InventoryAudit(
            bronze_total_rows=bronze_total_rows,
            bronze_batch_count=bronze_batch_count,
            latest_batch_id=latest_batch_id,
            latest_batch_rows=latest_batch_rows,
            silver_rows=silver_rows,
            unique_contract_ids=unique_contract_ids,
            quarantine_rows=quarantine_rows,
            dq_findings_rows=dq_findings_rows,
            unique_contractors=unique_contractors,
            min_year=min_year,
            max_year=max_year,
            bronze_missing_columns=missing_stats,
            date_format_mix=date_format_stats,
        )

        # 2. Cost distribution + outlier sensitivity (mean/SD vs median/IQR/MAD/5% trimmed mean)
        cost_row = _fetch_one(
            con,
            """
            SELECT
                COUNT(*),
                ROUND(COALESCE(SUM(contract_cost_php), 0) / 1e9, 2),
                ROUND(COALESCE(MIN(contract_cost_php), 0) / 1e6, 2),
                ROUND(COALESCE(QUANTILE_CONT(contract_cost_php, 0.25), 0) / 1e6, 2),
                ROUND(COALESCE(MEDIAN(contract_cost_php), 0) / 1e6, 2),
                ROUND(COALESCE(AVG(contract_cost_php), 0) / 1e6, 2),
                ROUND(COALESCE(STDDEV_POP(contract_cost_php), 0) / 1e6, 2),
                ROUND(COALESCE(QUANTILE_CONT(contract_cost_php, 0.75), 0) / 1e6, 2),
                ROUND(COALESCE(QUANTILE_CONT(contract_cost_php, 0.90), 0) / 1e6, 2),
                ROUND(COALESCE(QUANTILE_CONT(contract_cost_php, 0.95), 0) / 1e6, 2),
                ROUND(COALESCE(MAX(contract_cost_php), 0) / 1e6, 2)
            FROM silver_flood_projects
            """,
        )
        mad_row = con.execute(
            """
            WITH m AS (SELECT MEDIAN(contract_cost_php) AS med FROM silver_flood_projects)
            SELECT ROUND(COALESCE(MEDIAN(ABS(contract_cost_php - m.med)), 0) / 1e6, 2)
            FROM silver_flood_projects, m
            """
        ).fetchone()
        trimmed_row = con.execute(
            """
            WITH q AS (
                SELECT
                    QUANTILE_CONT(contract_cost_php, 0.05) AS lo,
                    QUANTILE_CONT(contract_cost_php, 0.95) AS hi
                FROM silver_flood_projects
            )
            SELECT ROUND(AVG(contract_cost_php) / 1e6, 2)
            FROM silver_flood_projects, q
            WHERE contract_cost_php BETWEEN q.lo AND q.hi
            """
        ).fetchone()

        cost_bucket_order = [
            "< 10M",
            "10M-25M",
            "25M-50M",
            "50M-75M",
            "75M-100M",
            "100M-150M",
            "150M+",
        ]
        cost_bucket_map = {
            str(r[0]): (int(r[1]), float(r[2]))
            for r in con.execute(
                """
                SELECT
                    CASE
                        WHEN contract_cost_php < 10e6 THEN '< 10M'
                        WHEN contract_cost_php < 25e6 THEN '10M-25M'
                        WHEN contract_cost_php < 50e6 THEN '25M-50M'
                        WHEN contract_cost_php < 75e6 THEN '50M-75M'
                        WHEN contract_cost_php < 100e6 THEN '75M-100M'
                        WHEN contract_cost_php < 150e6 THEN '100M-150M'
                        ELSE '150M+'
                    END AS bucket,
                    COUNT(*) AS cnt,
                    ROUND(COALESCE(SUM(contract_cost_php), 0) / 1e9, 2) AS spend_b
                FROM silver_flood_projects
                GROUP BY 1
                """
            ).fetchall()
        }
        cost_buckets = [
            HistogramBucket(
                label=lbl,
                count=cost_bucket_map.get(lbl, (0, 0.0))[0],
                pct=_pct(cost_bucket_map.get(lbl, (0, 0.0))[0], silver_rows),
                spend_php_b=cost_bucket_map.get(lbl, (0, 0.0))[1],
            )
            for lbl in cost_bucket_order
        ]

        q25_m = float(cost_row[3])
        q75_m = float(cost_row[7])
        cost_distribution = CostDistribution(
            count=int(cost_row[0]),
            total_spend_php_b=float(cost_row[1]),
            min_php_m=float(cost_row[2]),
            q25_php_m=q25_m,
            median_php_m=float(cost_row[4]),
            mean_php_m=float(cost_row[5]),
            sd_php_m=float(cost_row[6]),
            q75_php_m=q75_m,
            p90_php_m=float(cost_row[8]),
            p95_php_m=float(cost_row[9]),
            max_php_m=float(cost_row[10]),
            iqr_php_m=round(q75_m - q25_m, 2),
            mad_php_m=float(mad_row[0]) if mad_row and mad_row[0] is not None else 0.0,
            trimmed_mean_5pct_php_m=(
                float(trimmed_row[0])
                if trimmed_row and trimmed_row[0] is not None
                else float(cost_row[5])
            ),
            buckets=cost_buckets,
        )

        # 3. Budget variance audit (separating strict contract_cost_php > abc_php from <= 0% rounding)
        bv_stats = _fetch_one(
            con,
            """
            SELECT
                COUNT(*),
                ROUND(COALESCE(MIN(budget_variance_pct), 0), 2),
                ROUND(COALESCE(MEDIAN(budget_variance_pct), 0), 2),
                ROUND(COALESCE(AVG(budget_variance_pct), 0), 2),
                ROUND(COALESCE(MAX(budget_variance_pct), 0), 2),
                SUM(CASE WHEN contract_cost_php = abc_php THEN 1 ELSE 0 END),
                SUM(CASE WHEN contract_cost_php > abc_php THEN 1 ELSE 0 END),
                SUM(CASE WHEN contract_cost_php > abc_php AND ROUND(budget_variance_pct, 2) = 0 THEN 1 ELSE 0 END)
            FROM silver_flood_projects
            """,
        )
        bv_bucket_order = [
            "< -10%",
            "-10% to -2%",
            "-2% to -0.5%",
            "-0.5% to 0% (<= ABC)",
            "Over ABC (<= +1%)",
            "Over ABC (> +1%)",
        ]
        bv_bucket_map = {
            str(r[0]): (int(r[1]), float(r[2]))
            for r in con.execute(
                """
                SELECT
                    CASE
                        WHEN contract_cost_php > abc_php AND budget_variance_pct > 1.0 THEN 'Over ABC (> +1%)'
                        WHEN contract_cost_php > abc_php THEN 'Over ABC (<= +1%)'
                        WHEN budget_variance_pct < -10.0 THEN '< -10%'
                        WHEN budget_variance_pct < -2.0 THEN '-10% to -2%'
                        WHEN budget_variance_pct < -0.5 THEN '-2% to -0.5%'
                        ELSE '-0.5% to 0% (<= ABC)'
                    END AS bucket,
                    COUNT(*) AS cnt,
                    ROUND(COALESCE(SUM(contract_cost_php), 0) / 1e9, 2) AS spend_b
                FROM silver_flood_projects
                GROUP BY 1
                """
            ).fetchall()
        }
        bv_buckets = [
            HistogramBucket(
                label=lbl,
                count=bv_bucket_map.get(lbl, (0, 0.0))[0],
                pct=_pct(bv_bucket_map.get(lbl, (0, 0.0))[0], silver_rows),
                spend_php_b=bv_bucket_map.get(lbl, (0, 0.0))[1],
            )
            for lbl in bv_bucket_order
        ]

        def _fetch_extremes(order_sql: str, where_sql: str = "TRUE", limit: int = 3) -> list[ExtremeContractSample]:
            rows = con.execute(
                f"""
                SELECT
                    contract_id,
                    region_key,
                    province_reported,
                    ROUND(abc_php / 1e6, 2),
                    ROUND(contract_cost_php / 1e6, 2),
                    ROUND(budget_variance_pct, 2),
                    schedule_variance_days,
                    LEFT(project_description, 120)
                FROM silver_flood_projects
                WHERE {where_sql}
                ORDER BY {order_sql}
                LIMIT {limit}
                """
            ).fetchall()
            return [
                ExtremeContractSample(
                    contract_id=str(r[0]),
                    region_key=str(r[1]),
                    province=str(r[2]),
                    abc_php_m=float(r[3]),
                    contract_cost_php_m=float(r[4]),
                    budget_variance_pct=float(r[5]),
                    schedule_variance_days=int(r[6]) if r[6] is not None else None,
                    description=str(r[7] or ""),
                )
                for r in rows
            ]

        multi_comp_cids = int(
            _fetch_one(
                con,
                "SELECT COUNT(*) FROM (SELECT contract_id FROM silver_flood_projects GROUP BY 1 HAVING COUNT(*) > 1)",
            )[0]
        )

        over_abc_total = int(bv_stats[6] or 0)
        budget_variance = BudgetVarianceAudit(
            count=int(bv_stats[0] or 0),
            min_pct=float(bv_stats[1]),
            median_pct=float(bv_stats[2]),
            mean_pct=float(bv_stats[3]),
            max_pct=float(bv_stats[4]),
            exact_equal_abc_count=int(bv_stats[5] or 0),
            over_abc_total_count=over_abc_total,
            over_abc_rounding_only_count=int(bv_stats[7] or 0),
            over_abc_pct=_pct(over_abc_total, silver_rows),
            multi_component_contract_ids=multi_comp_cids,
            buckets=bv_buckets,
            lowest_examples=_fetch_extremes("budget_variance_pct ASC, contract_id ASC", limit=3),
            highest_examples=_fetch_extremes("budget_variance_pct DESC, contract_id ASC", limit=3),
        )

        # 4. Schedule variance audit
        sv_stats = _fetch_one(
            con,
            """
            SELECT
                COUNT(schedule_variance_days),
                SUM(CASE WHEN schedule_variance_days IS NULL THEN 1 ELSE 0 END),
                SUM(CASE WHEN schedule_variance_days < 0 THEN 1 ELSE 0 END),
                SUM(CASE WHEN schedule_variance_days BETWEEN 0 AND 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN schedule_variance_days > 1 THEN 1 ELSE 0 END),
                MIN(schedule_variance_days),
                ROUND(QUANTILE_CONT(schedule_variance_days, 0.25), 1),
                ROUND(MEDIAN(schedule_variance_days), 1),
                ROUND(AVG(schedule_variance_days), 1),
                ROUND(QUANTILE_CONT(schedule_variance_days, 0.75), 1),
                MAX(schedule_variance_days),
                SUM(CASE WHEN schedule_variance_days = 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN schedule_variance_days > 30 THEN 1 ELSE 0 END),
                SUM(CASE WHEN completion_date_original < CAST(? AS DATE) THEN 1 ELSE 0 END),
                SUM(CASE WHEN completion_date_original < CAST(? AS DATE)
                          AND schedule_variance_days > 30 THEN 1 ELSE 0 END)
            FROM silver_flood_projects
            """,
            [window_start, window_start],
        )
        dated_count = int(sv_stats[0] or 0)
        late_count = int(sv_stats[4] or 0)
        over_30d_count = int(sv_stats[12] or 0)
        due_before_window = int(sv_stats[13] or 0)
        due_before_window_late = int(sv_stats[14] or 0)

        sv_bucket_order = [
            "Early (> 30d)",
            "Early (1-30d)",
            "On time (0 to +1d)",
            "Late (2-30d)",
            "Late (31-180d)",
            "Late (> 180d)",
            "Missing target date",
        ]
        sv_bucket_map = {
            str(r[0]): (int(r[1]), float(r[2]))
            for r in con.execute(
                """
                SELECT
                    CASE
                        WHEN schedule_variance_days IS NULL THEN 'Missing target date'
                        WHEN schedule_variance_days < -30 THEN 'Early (> 30d)'
                        WHEN schedule_variance_days < 0 THEN 'Early (1-30d)'
                        WHEN schedule_variance_days <= 1 THEN 'On time (0 to +1d)'
                        WHEN schedule_variance_days <= 30 THEN 'Late (2-30d)'
                        WHEN schedule_variance_days <= 180 THEN 'Late (31-180d)'
                        ELSE 'Late (> 180d)'
                    END AS bucket,
                    COUNT(*) AS cnt,
                    ROUND(COALESCE(SUM(contract_cost_php), 0) / 1e9, 2) AS spend_b
                FROM silver_flood_projects
                GROUP BY 1
                """
            ).fetchall()
        }
        sv_buckets = [
            HistogramBucket(
                label=lbl,
                count=sv_bucket_map.get(lbl, (0, 0.0))[0],
                pct=_pct(sv_bucket_map.get(lbl, (0, 0.0))[0], silver_rows),
                spend_php_b=sv_bucket_map.get(lbl, (0, 0.0))[1],
            )
            for lbl in sv_bucket_order
        ]
        schedule_variance = ScheduleVarianceAudit(
            dated_count=dated_count,
            missing_target_date_count=int(sv_stats[1] or 0),
            early_count=int(sv_stats[2] or 0),
            on_time_count=int(sv_stats[3] or 0),
            late_count=late_count,
            late_pct=_pct(late_count, dated_count),
            one_day_after_count=int(sv_stats[11] or 0),
            over_30d_count=over_30d_count,
            over_30d_pct=_pct(over_30d_count, dated_count),
            due_before_window_count=due_before_window,
            due_before_window_over_30d_count=due_before_window_late,
            due_in_window_over_30d_pct=_pct(
                over_30d_count - due_before_window_late, dated_count - due_before_window
            ),
            min_days=int(sv_stats[5]) if sv_stats[5] is not None else None,
            q25_days=float(sv_stats[6]) if sv_stats[6] is not None else None,
            median_days=float(sv_stats[7]) if sv_stats[7] is not None else None,
            mean_days=float(sv_stats[8]) if sv_stats[8] is not None else None,
            q75_days=float(sv_stats[9]) if sv_stats[9] is not None else None,
            max_days=int(sv_stats[10]) if sv_stats[10] is not None else None,
            buckets=sv_buckets,
            most_delayed_examples=_fetch_extremes(
                "schedule_variance_days DESC, contract_id ASC",
                where_sql="schedule_variance_days IS NOT NULL",
                limit=5,
            ),
        )

        # 5. Coverage over time (explicit partial-year flags for years < 2% of total rows when large)
        year_rows = con.execute(
            """
            SELECT infra_year, COUNT(*) AS cnt, ROUND(COALESCE(SUM(contract_cost_php), 0) / 1e9, 2) AS spend_b
            FROM silver_flood_projects
            WHERE infra_year IS NOT NULL
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchall()
        by_year = [
            YearCoverageRow(
                infra_year=int(r[0]),
                project_count=int(r[1]),
                spend_php_b=float(r[2]),
                share_of_projects_pct=_pct(int(r[1]), silver_rows),
                is_partial_coverage=(silver_rows >= 100 and _pct(int(r[1]), silver_rows) < 2.0),
            )
            for r in year_rows
        ]
        lag_row = _fetch_one(
            con,
            """
            SELECT
                SUM(CASE WHEN infra_year = funding_year THEN 1 ELSE 0 END),
                SUM(CASE WHEN infra_year IS DISTINCT FROM funding_year THEN 1 ELSE 0 END)
            FROM silver_flood_projects
            """,
        )
        coverage = CoverageAudit(
            completion_window_start=str(window_start) if window_start is not None else None,
            completion_window_end=str(window_end) if window_end is not None else None,
            by_year=by_year,
            same_funding_and_infra_year_count=int(lag_row[0] or 0),
            different_funding_year_count=int(lag_row[1] or 0),
        )

        # 6. Coordinate sanity (Philippines bounding box + shared pin clusters)
        coord_row = _fetch_one(
            con,
            f"""
            SELECT
                COUNT(*),
                SUM(CASE WHEN latitude BETWEEN {PH_LAT_MIN} AND {PH_LAT_MAX}
                          AND longitude BETWEEN {PH_LON_MIN} AND {PH_LON_MAX} THEN 1 ELSE 0 END),
                SUM(CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL
                          AND NOT (latitude BETWEEN {PH_LAT_MIN} AND {PH_LAT_MAX}
                                   AND longitude BETWEEN {PH_LON_MIN} AND {PH_LON_MAX}) THEN 1 ELSE 0 END),
                SUM(CASE WHEN latitude IS NULL OR longitude IS NULL THEN 1 ELSE 0 END),
                ROUND(MIN(latitude), 6),
                ROUND(MAX(latitude), 6),
                ROUND(MIN(longitude), 6),
                ROUND(MAX(longitude), 6)
            FROM silver_flood_projects
            """,
        )
        shared_coords = [
            DuplicateCoordinateCluster(
                latitude=float(r[0]),
                longitude=float(r[1]),
                project_count=int(r[2]),
                sample_province=str(r[3]),
            )
            for r in con.execute(
                """
                SELECT ROUND(latitude, 5), ROUND(longitude, 5), COUNT(*) AS cnt, MIN(province_reported)
                FROM silver_flood_projects
                WHERE latitude IS NOT NULL AND longitude IS NOT NULL
                GROUP BY 1, 2
                HAVING COUNT(*) > 1
                ORDER BY cnt DESC, 1 ASC
                LIMIT 5
                """
            ).fetchall()
        ]
        coordinates = CoordinateAudit(
            total_rows=int(coord_row[0] or 0),
            in_ph_bounding_box_count=int(coord_row[1] or 0),
            outside_ph_bounding_box_count=int(coord_row[2] or 0),
            missing_coord_count=int(coord_row[3] or 0),
            min_lat=float(coord_row[4]) if coord_row[4] is not None else None,
            max_lat=float(coord_row[5]) if coord_row[5] is not None else None,
            min_lon=float(coord_row[6]) if coord_row[6] is not None else None,
            max_lon=float(coord_row[7]) if coord_row[7] is not None else None,
            top_shared_points=shared_coords,
        )

        # 7. Joint Ventures vs Solo Contractors
        total_spend_php = float(
            _fetch_one(
                con,
                "SELECT COALESCE(SUM(contract_cost_php), 0) FROM silver_flood_projects",
            )[0]
        )
        jv_rows = con.execute(
            """
            SELECT
                is_joint_venture,
                COUNT(*) AS cnt,
                COALESCE(SUM(contract_cost_php), 0) AS spend_php,
                ROUND(COALESCE(MEDIAN(contract_cost_php), 0) / 1e6, 2) AS med_m,
                ROUND(COALESCE(AVG(contract_cost_php), 0) / 1e6, 2) AS avg_m,
                SUM(CASE WHEN contract_cost_php > abc_php THEN 1 ELSE 0 END) AS over_cnt
            FROM silver_flood_projects
            GROUP BY 1
            ORDER BY 1 DESC
            """
        ).fetchall()
        joint_ventures = [
            JointVentureRow(
                group="Joint Venture" if bool(r[0]) else "Solo Contractor",
                is_joint_venture=bool(r[0]),
                project_count=int(r[1]),
                spend_php_b=round(float(r[2]) / 1e9, 2),
                spend_share_pct=round((100.0 * float(r[2]) / total_spend_php), 2) if total_spend_php > 0 else 0.0,
                median_cost_php_m=float(r[3]),
                mean_cost_php_m=float(r[4]),
                over_abc_pct=_pct(int(r[5]), int(r[1])),
            )
            for r in jv_rows
        ]

        # 8. National HHI vs Local Province HHI
        nat_hhi_row = con.execute(
            "SELECT national_hhi FROM v_kpi_contractor_concentration LIMIT 1"
        ).fetchone()
        national_hhi = round(float(nat_hhi_row[0]), 2) if nat_hhi_row and nat_hhi_row[0] is not None else 0.0

        effective_min_projects = local_hhi_min_projects if silver_rows >= 100 else 1
        local_hhi_rows = [
            LocalHhiRow(
                province=str(r[0]),
                region_key=str(r[1]),
                project_count=int(r[2]),
                spend_php_b=float(r[3]),
                unique_contractors=int(r[4]),
                local_hhi=float(r[5]),
                top_contractor_share_pct=round(float(r[6]), 2),
                concentration_tier=_hhi_tier(float(r[5])),
            )
            for r in con.execute(
                """
                WITH prov_tot AS (
                    SELECT
                        province_reported,
                        region_key,
                        COUNT(*) AS prov_projects,
                        SUM(contract_cost_php) AS prov_spend
                    FROM silver_flood_projects
                    GROUP BY 1, 2
                    HAVING COUNT(*) >= ?
                ),
                c_share AS (
                    SELECT
                        s.province_reported,
                        s.region_key,
                        s.contractor_clean,
                        100.0 * SUM(s.contract_cost_php) / p.prov_spend AS share_pct,
                        p.prov_projects,
                        p.prov_spend
                    FROM silver_flood_projects s
                    JOIN prov_tot p
                      ON s.province_reported = p.province_reported
                     AND s.region_key = p.region_key
                    GROUP BY 1, 2, 3, p.prov_projects, p.prov_spend
                )
                SELECT
                    province_reported,
                    region_key,
                    prov_projects,
                    ROUND(prov_spend / 1e9, 2) AS spend_b,
                    COUNT(*) AS unique_contractors,
                    ROUND(SUM(share_pct * share_pct), 1) AS local_hhi,
                    MAX(share_pct) AS top1_share_pct
                FROM c_share
                GROUP BY 1, 2, 3, 4
                ORDER BY local_hhi DESC, prov_projects DESC, province_reported, region_key
                LIMIT 12
                """,
                [effective_min_projects],
            ).fetchall()
        ]

        # 9. PSGC mismatch patterns
        psgc_patterns = [
            PsgcMismatchPattern(
                reported_region=str(r[0]),
                expected_psgc_region=str(r[1]),
                count=int(r[2]),
            )
            for r in con.execute(
                """
                SELECT region_key, psgc_expected_region_key, COUNT(*) AS cnt
                FROM silver_flood_projects
                WHERE has_psgc_region_mismatch
                GROUP BY 1, 2
                ORDER BY cnt DESC, 1 ASC, 2 ASC
                """
            ).fetchall()
        ]

        # 10. Full-ledger AI triage distribution across all Silver rows
        generic_cnt = int(
            _fetch_one(
                con,
                "SELECT COUNT(*) FROM silver_flood_projects WHERE type_of_work = 'Construction of Flood Mitigation Structure'",
            )[0]
        )
        triage_rows = con.execute(
            """
            SELECT project_description, type_of_work, abc_php, contract_cost_php, has_psgc_region_mismatch
            FROM silver_flood_projects
            """
        ).fetchall()
        cls_counts: Counter[str] = Counter()
        cls_spend: defaultdict[str, float] = defaultdict(float)
        trigger_counts: Counter[str] = Counter()
        escalated_count = 0
        for desc, tow, abc, cost, psgc in triage_rows:
            res = triage_project(
                TriageInput(
                    project_description=str(desc or ""),
                    type_of_work=str(tow or ""),
                    abc_php=float(abc),
                    contract_cost_php=float(cost),
                    has_psgc_region_mismatch=bool(psgc),
                ),
                provider="offline",
            )
            cls_counts[res.predicted_class] += 1
            cls_spend[res.predicted_class] += float(cost)
            if res.needs_human_review:
                escalated_count += 1
            for reason in res.escalation_reasons:
                trigger_counts[reason] += 1

        auto_approved_count = silver_rows - escalated_count
        full_ledger_triage = FullLedgerTriageAudit(
            total_projects=silver_rows,
            generic_type_of_work_count=generic_cnt,
            generic_type_of_work_pct=_pct(generic_cnt, silver_rows),
            escalated_count=escalated_count,
            escalated_pct=_pct(escalated_count, silver_rows),
            auto_approved_count=auto_approved_count,
            auto_approved_pct=_pct(auto_approved_count, silver_rows),
            classes=[
                TriageClassBreakdown(
                    predicted_class=cls_name,
                    project_count=cnt,
                    project_share_pct=_pct(cnt, silver_rows),
                    spend_php_b=round(cls_spend[cls_name] / 1e9, 2),
                )
                for cls_name, cnt in cls_counts.most_common()
            ],
            triggers=[
                TriageTriggerBreakdown(
                    trigger=trig,
                    count=cnt,
                    pct=_pct(cnt, silver_rows),
                )
                for trig, cnt in trigger_counts.most_common()
            ],
        )

        # 11. Concrete Star-Schema vs One Big Table join fan-out proof (Region III, 2024)
        fanout_proof: FanoutProof | None = None
        f_true = con.execute(
            """
            SELECT COUNT(*), ROUND(COALESCE(SUM(contract_cost_php), 0) / 1e9, 2)
            FROM fact_flood_projects
            WHERE region_key = 'Region III' AND infra_year = 2024
            """
        ).fetchone()
        f_broken = con.execute(
            """
            SELECT COUNT(*), ROUND(COALESCE(SUM(p.contract_cost_php), 0) / 1e9, 2)
            FROM fact_flood_projects p
            JOIN fact_weather_daily w
              ON p.region_key = w.region_key
             AND p.infra_year = EXTRACT(YEAR FROM w.weather_date)
            WHERE p.region_key = 'Region III' AND p.infra_year = 2024
            """
        ).fetchone()
        if f_true and f_broken and int(f_true[0]) > 0 and float(f_true[1]) > 0 and int(f_broken[0]) > 0:
            fanout_proof = FanoutProof(
                region_key="Region III",
                infra_year=2024,
                true_rows=int(f_true[0]),
                true_spend_php_b=float(f_true[1]),
                naive_joined_rows=int(f_broken[0]),
                naive_spend_php_b=float(f_broken[1]),
                inflation_multiplier=round(float(f_broken[1]) / float(f_true[1])),
            )

        # 12. Featured real contract trace receipts
        role_labels = {
            "24EE0036": "3 mixed date formats + Roxas Palawan vs Isabela PSGC mix-up",
            "23I00087": "High-value (>= PHP 100M) + 3.26% over legal ABC ceiling",
            "18EB0118": "Longest recorded schedule delay (+1,628 days / 4.5 years late)",
            "23FA0034": "Multi-component contract sharing one parent ABC (-97.52% on sub-row; 3 sub-rows sum to exact PHP 118.74M ABC)",
            "22JA0038": "Highest over-ABC variance (+7.72%, PHP 4.80M vs PHP 4.46M ABC)",
        }
        placeholders = ", ".join(["?"] * len(FEATURED_TRACE_IDS))
        trace_rows = con.execute(
            f"""
            SELECT
                contract_id,
                region_reported,
                region_key,
                province_reported,
                psgc_expected_region_key,
                has_psgc_region_mismatch,
                municipality_clean,
                abc_php,
                contract_cost_php,
                ROUND(budget_variance_pct, 2),
                CAST(start_date AS VARCHAR),
                CAST(completion_date_original AS VARCHAR),
                CAST(completion_date_actual AS VARCHAR),
                schedule_variance_days,
                type_of_work,
                project_description
            FROM silver_flood_projects
            WHERE contract_id IN ({placeholders})
            ORDER BY budget_variance_pct ASC, contract_id ASC
            """,
            list(FEATURED_TRACE_IDS),
        ).fetchall()
        raw_trace_map = _read_raw_trace_map(raw_dir, set(FEATURED_TRACE_IDS))
        trace_by_id: dict[str, TraceContractReceipt] = {}
        for r in trace_rows:
            cid = str(r[0])
            if cid in trace_by_id:
                continue
            raw_dates = raw_trace_map.get(cid, {})
            tri = triage_project(
                TriageInput(
                    project_description=str(r[15] or ""),
                    type_of_work=str(r[14] or ""),
                    abc_php=float(r[7]),
                    contract_cost_php=float(r[8]),
                    has_psgc_region_mismatch=bool(r[5]),
                ),
                provider="offline",
            )
            trace_by_id[cid] = TraceContractReceipt(
                contract_id=cid,
                role_label=role_labels.get(cid, "Featured public contract"),
                region_reported=str(r[1]),
                region_key=str(r[2]),
                province_reported=str(r[3]),
                psgc_expected_region_key=str(r[4]) if r[4] is not None else None,
                has_psgc_region_mismatch=bool(r[5]),
                municipality_clean=str(r[6]) if r[6] is not None else None,
                abc_php=float(r[7]),
                contract_cost_php=float(r[8]),
                budget_variance_pct=float(r[9]),
                start_date_raw=raw_dates.get("StartDate") or None,
                completion_date_original_raw=raw_dates.get("CompletionDateOriginal") or None,
                completion_date_actual_raw=raw_dates.get("CompletionDateActual") or None,
                start_date_iso=str(r[10]) if r[10] is not None else None,
                completion_date_original_iso=str(r[11]) if r[11] is not None else None,
                completion_date_actual_iso=str(r[12]) if r[12] is not None else None,
                schedule_variance_days=int(r[13]) if r[13] is not None else None,
                type_of_work=str(r[14] or ""),
                project_description=str(r[15] or ""),
                triage_class=tri.predicted_class,
                triage_confidence=round(float(tri.confidence), 4),
                needs_human_review=bool(tri.needs_human_review),
                escalation_reasons=list(tri.escalation_reasons),
            )
        ordered_traces = [trace_by_id[cid] for cid in FEATURED_TRACE_IDS if cid in trace_by_id]

        caveats = [
            f"Coverage bias: the source lists only projects completed from {window_start} to {window_end}. Early years show only work that finished late enough to enter the window, and recent years omit unfinished work, so yearly totals are not budgets.",
            f"Multi-component contracts: {multi_comp_cids} ContractIDs span multiple sub-project rows that repeat the parent contract ABC (in the source data edited 2025-08-04, the 3 rows of 23FA0034, worth PHP 2.94M, 19.30M, and 96.50M, sum to the exact PHP 118.74M ABC). Deep negative variance rows reflect package splitting, not 97% price discounts.",
            "Audit signals are not legal findings: Cost-over-ABC rows, PSGC mismatches, late completions, and high local contractor HHI flag records for human inspection, not proof of corruption.",
            "Rainfall is not a complete flood-risk measure: Open-Meteo covers 8 regional hubs (2021-2024) and omits river-basin runoff, elevation, and population density.",
            "Shared coordinates: All coordinates in the full ledger fall inside the Philippines bounding box, but several projects can share one river or district reference pin.",
            "Exploratory vs causal scope: Patterns in this EDA generate testable audit questions and do not establish causal claims.",
        ]

        return EdaReport(
            generated_at_utc=dt.datetime.now(dt.UTC).isoformat(),
            inventory=inventory,
            cost_distribution=cost_distribution,
            budget_variance=budget_variance,
            schedule_variance=schedule_variance,
            coverage=coverage,
            coordinates=coordinates,
            joint_ventures=joint_ventures,
            national_hhi=national_hhi,
            local_hhi_min_projects=effective_min_projects,
            local_hhi_top_provinces=local_hhi_rows,
            psgc_mismatch_patterns=psgc_patterns,
            full_ledger_triage=full_ledger_triage,
            fanout_proof=fanout_proof,
            trace_contracts=ordered_traces,
            caveats=caveats,
        )
    finally:
        con.close()
