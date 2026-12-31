"""Leakage-free Classical Tabular ML for Severe Schedule Delay Risk (>90 days late) (ADR-0014)."""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from pydantic import BaseModel
from scipy import stats as scipy_stats
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from infrapulse.features import log_mlflow_run
from infrapulse.semantic import resolve_serving_relations

DEFAULT_ML_BASELINE_PATH = Path("eval/ml_baseline.json")

# Illustrative peso values, not measured audit costs. See value_scenarios for sensitivity.
BENEFIT_CATCH_DELAY_PHP = 500_000.0
AUDIT_REVIEW_COST_PHP = 25_000.0
MISSED_DELAY_PENALTY_PHP = 250_000.0

AT_AWARD_NUMERIC_FEATURES: tuple[str, ...] = (
    "abc_php",
    "contract_cost_php",
    "log_contract_cost",
    "budget_variance_pct",
    "is_cost_exceeds_abc",
    "is_joint_venture",
    "start_month",
    "planned_duration_days",
    "has_psgc_region_mismatch",
    "has_missing_municipality",
    "contractor_prior_count",
    "contractor_prior_delay_rate",
)

AT_AWARD_CATEGORICAL_FEATURES: tuple[str, ...] = (
    "region_key",
    "type_of_work",
)

ALLOWED_AT_AWARD_FEATURES: frozenset[str] = frozenset(
    (*AT_AWARD_NUMERIC_FEATURES, *AT_AWARD_CATEGORICAL_FEATURES)
)

FORBIDDEN_POST_AWARD_COLUMNS: frozenset[str] = frozenset(
    {
        "completion_date_actual",
        "schedule_variance_days",
        "is_severely_delayed",
        "actual_duration_days",
        "days_late",
        "target_severe_delay",
    }
)


class TemporalLeakageError(ValueError):
    """Raised when post-award or non-whitelisted columns enter the at-award ML feature matrix."""


def validate_no_temporal_leakage(feature_columns: Sequence[str]) -> None:
    """Reject any post-award column or non-whitelisted feature before training or scoring."""
    forbidden_hits = sorted(c for c in feature_columns if c in FORBIDDEN_POST_AWARD_COLUMNS)
    if forbidden_hits:
        raise TemporalLeakageError(
            f"Temporal leakage blocked: post-award columns cannot be used at contract award: {forbidden_hits}"
        )
    unknown = sorted(c for c in feature_columns if c not in ALLOWED_AT_AWARD_FEATURES)
    if unknown:
        raise TemporalLeakageError(
            f"Non-whitelisted ML feature columns rejected by at-award contract: {unknown}"
        )


class ModelScorecard(BaseModel):
    """Binary probabilistic evaluation scorecard."""

    model_name: str
    pr_auc: float
    roc_auc: float
    brier_score: float
    expected_calibration_error: float


class SubgroupSliceMetric(BaseModel):
    """Performance slice across Region, JV vs Solo, or Cost Tier."""

    dimension: str
    slice_value: str
    support: int
    positive_count: int
    positive_rate: float
    pr_auc: float | None
    brier_score: float


class ConfidenceInterval(BaseModel):
    """Percentile bootstrap 95% interval, resampling whole ContractIDs in the test year."""

    metric: str
    point_estimate: float
    ci_low: float
    ci_high: float


class ValueScenario(BaseModel):
    """Held-out result when one assumed peso value changes. tau is re-chosen on validation rows."""

    scenario: str
    benefit_catch_delay_php: float
    audit_review_cost_php: float
    missed_delay_penalty_php: float
    tau: float
    flagged_count: int
    recall: float
    net_value_php: float


class CostMatrixThreshold(BaseModel):
    """Decision threshold chosen on validation rows, then reported once on the test year."""

    selected_on: str
    validation_size: int
    validation_positive_count: int
    peso_values_are_assumptions: bool = True
    tau_star: float
    benefit_catch_delay_php: float
    audit_review_cost_php: float
    missed_delay_penalty_php: float
    flagged_count: int
    flagged_rate_pct: float
    precision_at_tau: float
    recall_at_tau: float
    expected_net_value_php: float


class FeatureDriver(BaseModel):
    """Per-contract additive feature attribution."""

    feature: str
    value: Any
    contribution: float


class ContractRiskExplanation(BaseModel):
    """Scored out-of-time contract with additive feature attributions summing to predicted risk."""

    contract_id: str
    region_key: str
    infra_year: int
    contract_cost_php_m: float
    predicted_delay_prob: float
    base_value: float
    actual_severely_delayed: bool
    attribution_sum_error: float
    top_drivers: list[FeatureDriver]


class DriftMetric(BaseModel):
    """Covariate or prediction drift check comparing reference (<=2023) vs scoring (>=2024) cohorts."""

    feature: str
    psi: float
    psi_status: str
    ks_statistic: float
    ks_p_value: float
    reference_mean: float
    scoring_mean: float


class DelayRiskEvalReport(BaseModel):
    """Complete Classical Tabular ML evaluation, explainability, and drift report."""

    evaluated_at_utc: str
    target_definition: str
    feature_source: str
    split_strategy: str
    train_years: list[int]
    test_years: list[int]
    train_size: int
    test_size: int
    train_positive_rate: float
    test_positive_rate: float
    feature_columns: list[str]
    heuristic_baseline: ModelScorecard
    classical_ml: ModelScorecard
    pr_auc_lift: float
    beats_heuristic_on_pr_auc: bool
    subgroup_slices: list[SubgroupSliceMetric]
    cost_matrix_threshold: CostMatrixThreshold
    test_positive_count: int
    confidence_intervals: list[ConfidenceInterval]
    value_scenarios: list[ValueScenario]
    label_availability_rule: str
    limitations: list[str]
    top_risk_explanations: list[ContractRiskExplanation]
    drift_report: list[DriftMetric]
    mlflow_run_id: str
    mlflow_mode: str


def _compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    if y_true.size == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            avg_conf = float(np.mean(y_prob[mask]))
            emp_acc = float(np.mean(y_true[mask]))
            ece += (cnt / float(y_true.size)) * abs(emp_acc - avg_conf)
    return round(float(ece), 4)


def compute_psi(reference: np.ndarray, scoring: np.ndarray, n_bins: int = 10) -> float:
    """Compute Population Stability Index (PSI) between reference and scoring numeric arrays."""
    ref = reference[np.isfinite(reference)]
    scr = scoring[np.isfinite(scoring)]
    if ref.size < 2 or scr.size < 2:
        return 0.0
    quantiles = np.unique(np.quantile(ref, np.linspace(0.0, 1.0, n_bins + 1)))
    if quantiles.size < 3:
        return 0.0
    quantiles[0] = -np.inf
    quantiles[-1] = np.inf
    ref_counts, _ = np.histogram(ref, bins=quantiles)
    scr_counts, _ = np.histogram(scr, bins=quantiles)
    eps = 1e-6
    ref_pct = np.clip(ref_counts / max(ref.size, 1), eps, 1.0)
    scr_pct = np.clip(scr_counts / max(scr.size, 1), eps, 1.0)
    psi = float(np.sum((scr_pct - ref_pct) * np.log(scr_pct / ref_pct)))
    return round(max(psi, 0.0), 4)


def _psi_status(psi: float) -> str:
    if psi < 0.10:
        return "stable"
    if psi < 0.25:
        return "moderate_shift"
    return "significant_shift"


def load_delay_risk_dataframe(
    *,
    db_path: Path | None = None,
    feature_parquet_path: Path | None = None,
) -> tuple[pd.DataFrame, str]:
    """Load contract rows with at-award features and severe-delay target from Parquet snapshot or DuckDB."""
    con = duckdb.connect(str(db_path), read_only=True) if db_path and not feature_parquet_path else duckdb.connect()
    try:
        if feature_parquet_path is not None:
            pq_sql = "'" + str(feature_parquet_path.resolve()).replace("'", "''") + "'"
            cols_desc = con.execute(f"SELECT * FROM read_parquet({pq_sql}) LIMIT 0").description or []
            avail = {d[0] for d in cols_desc}
            df = con.execute(f"SELECT * FROM read_parquet({pq_sql})").fetchdf()
            source_label = f"delta_feature_snapshot:{feature_parquet_path.name}"
            if "type_of_work" not in avail:
                df["type_of_work"] = "UNKNOWN"
            if "contractor_clean" not in avail:
                df["contractor_clean"] = df["contractor_key"].astype(str) if "contractor_key" in avail else "UNKNOWN"
            if "is_joint_venture" not in avail:
                df["is_joint_venture"] = False
            if "start_month" not in avail:
                df["start_month"] = 6
            if "planned_duration_days" not in avail:
                df["planned_duration_days"] = 180
        else:
            if db_path is None:
                raise ValueError("Provide either db_path or feature_parquet_path.")
            relations = resolve_serving_relations(con)
            proj_rel = relations["projects_serving"]
            df = con.execute(
                f"""
                SELECT
                    contract_id,
                    region_key,
                    infra_year,
                    COALESCE(type_of_work, 'UNKNOWN') AS type_of_work,
                    COALESCE(contractor_clean, 'UNKNOWN') AS contractor_clean,
                    COALESCE(is_joint_venture, FALSE) AS is_joint_venture,
                    CAST(abc_php AS DOUBLE) AS abc_php,
                    CAST(contract_cost_php AS DOUBLE) AS contract_cost_php,
                    COALESCE(budget_variance_pct, 0.0) AS budget_variance_pct,
                    (CAST(contract_cost_php AS DOUBLE) > CAST(abc_php AS DOUBLE)) AS is_cost_exceeds_abc,
                    COALESCE(EXTRACT(MONTH FROM start_date)::INTEGER, 6) AS start_month,
                    DATEDIFF('day', start_date, completion_date_original)::DOUBLE AS planned_duration_days,
                    COALESCE(has_psgc_region_mismatch, FALSE) AS has_psgc_region_mismatch,
                    COALESCE(has_missing_municipality, FALSE) AS has_missing_municipality,
                    start_date,
                    completion_date_original,
                    schedule_variance_days
                FROM {proj_rel}
                WHERE schedule_variance_days IS NOT NULL
                  AND infra_year IS NOT NULL
                ORDER BY infra_year ASC, contract_id ASC
                """
            ).fetchdf()
            source_label = f"{relations['semantic_source']}:{proj_rel}"
    finally:
        con.close()

    df = df.dropna(subset=["schedule_variance_days", "infra_year"]).copy()
    df["infra_year"] = df["infra_year"].astype(int)
    df["abc_php"] = pd.to_numeric(df["abc_php"], errors="coerce").fillna(0.0)
    df["contract_cost_php"] = pd.to_numeric(df["contract_cost_php"], errors="coerce").fillna(0.0)
    df["log_contract_cost"] = np.log1p(np.maximum(df["contract_cost_php"].to_numpy(dtype=float), 0.0))
    df["budget_variance_pct"] = pd.to_numeric(df["budget_variance_pct"], errors="coerce").fillna(0.0)
    if "is_cost_exceeds_abc" not in df.columns:
        df["is_cost_exceeds_abc"] = (df["contract_cost_php"] > df["abc_php"]).astype(float)
    else:
        df["is_cost_exceeds_abc"] = df["is_cost_exceeds_abc"].astype(float)
    df["is_joint_venture"] = df["is_joint_venture"].astype(float)
    df["has_psgc_region_mismatch"] = df["has_psgc_region_mismatch"].astype(float)
    df["has_missing_municipality"] = df["has_missing_municipality"].astype(float)
    df["start_month"] = pd.to_numeric(df["start_month"], errors="coerce").fillna(6.0)
    df["planned_duration_days"] = pd.to_numeric(df["planned_duration_days"], errors="coerce")
    df["region_key"] = df["region_key"].fillna("UNKNOWN").astype(str)
    df["type_of_work"] = df["type_of_work"].fillna("UNKNOWN").astype(str)
    df["contractor_clean"] = df["contractor_clean"].fillna("UNKNOWN").astype(str)
    for col in ("start_date", "completion_date_original"):
        df[col] = pd.to_datetime(df[col], errors="coerce") if col in df.columns else pd.NaT
    # A contract's outcome is settled when it completes, or on day 91 past its due date if still open.
    settled_after = pd.to_numeric(df["schedule_variance_days"], errors="coerce").clip(upper=91.0)
    df["outcome_known_on"] = df["completion_date_original"] + pd.to_timedelta(settled_after, unit="D")
    df["target_severe_delay"] = (pd.to_numeric(df["schedule_variance_days"], errors="coerce") > 90.0).astype(int)
    return df, source_label


def attach_point_in_time_contractor_priors(
    df: pd.DataFrame,
    *,
    global_rate: float,
    smoothing_m: float = 5.0,
) -> pd.DataFrame:
    """Give each contract the contractor history already settled before its own start date.

    The start date stands in for the award date, which the public ledger does not publish.
    """
    out = df.copy()
    counts = np.zeros(len(out))
    sums = np.zeros(len(out))
    for positions in out.groupby("contractor_clean").indices.values():
        grp = out.iloc[positions]
        settled = grp[grp["outcome_known_on"].notna()].sort_values("outcome_known_on")
        known_on = settled["outcome_known_on"].to_numpy()
        cum_late = np.concatenate([[0.0], np.cumsum(settled["target_severe_delay"].to_numpy(dtype=float))])
        starts = grp["start_date"]
        # side="left" keeps only outcomes settled strictly before the start date
        n_known = np.where(starts.notna(), np.searchsorted(known_on, starts.to_numpy(), side="left"), 0)
        counts[positions] = n_known
        sums[positions] = cum_late[n_known]
    out["contractor_prior_count"] = counts
    out["contractor_prior_delay_rate"] = (sums + smoothing_m * global_rate) / (counts + smoothing_m)
    return out


def _labels_known_before(df: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    return df[df["outcome_known_on"] < cutoff].copy()


def _predict_heuristic_baseline(train_df: pd.DataFrame, test_df: pd.DataFrame) -> np.ndarray:
    """Naive region + work-type historical delay rate baseline computed strictly on train_df."""
    global_rate = float(train_df["target_severe_delay"].mean()) if len(train_df) else 0.05
    reg_stats = train_df.groupby("region_key")["target_severe_delay"].agg(["count", "sum"])
    reg_rate = ((reg_stats["sum"] + 5.0 * global_rate) / (reg_stats["count"] + 5.0)).to_dict()

    pair_stats = train_df.groupby(["region_key", "type_of_work"])["target_severe_delay"].agg(["count", "sum"])
    pair_rate = ((pair_stats["sum"] + 5.0 * global_rate) / (pair_stats["count"] + 5.0)).to_dict()

    preds: list[float] = []
    for reg, work in zip(test_df["region_key"], test_df["type_of_work"], strict=True):
        if (reg, work) in pair_rate:
            preds.append(float(pair_rate[(reg, work)]))
        elif reg in reg_rate:
            preds.append(float(reg_rate[reg]))
        else:
            preds.append(global_rate)
    return np.asarray(preds, dtype=float)


def _threshold_outcome(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    tau: float,
    benefit: float,
    review_cost: float,
    miss_penalty: float,
) -> tuple[int, float, float, float]:
    """Return flagged count, precision, recall, and net value at a fixed threshold."""
    pred = y_prob >= tau
    tp = int(np.sum(pred & (y_true == 1)))
    flagged = int(np.sum(pred))
    positives = int(np.sum(y_true == 1))
    value = tp * benefit - flagged * review_cost - (positives - tp) * miss_penalty
    return flagged, tp / flagged if flagged else 0.0, tp / positives if positives else 0.0, value


def choose_threshold(
    y_val: np.ndarray,
    p_val: np.ndarray,
    *,
    benefit: float = BENEFIT_CATCH_DELAY_PHP,
    review_cost: float = AUDIT_REVIEW_COST_PHP,
    miss_penalty: float = MISSED_DELAY_PENALTY_PHP,
) -> float:
    """Pick the threshold with the highest net value on validation rows only."""
    grid = [round(float(t), 4) for t in np.linspace(0.03, 0.50, 48)]
    return max(grid, key=lambda t: _threshold_outcome(y_val, p_val, t, benefit, review_cost, miss_penalty)[3])


def _bootstrap_intervals(
    y_true: np.ndarray,
    ml_probs: np.ndarray,
    heur_probs: np.ndarray,
    contract_ids: np.ndarray,
    tau: float,
    *,
    n_resamples: int = 1000,
    seed: int = 42,
) -> list[ConfidenceInterval]:
    """Bootstrap whole contracts so multi-component rows of one ContractID stay together."""

    def metrics(idx: np.ndarray) -> dict[str, float]:
        y, ml, heur = y_true[idx], ml_probs[idx], heur_probs[idx]
        pr_ml = float(average_precision_score(y, ml))
        pr_heur = float(average_precision_score(y, heur))
        _, precision, recall, _ = _threshold_outcome(y, ml, tau, 0.0, 0.0, 0.0)
        return {
            "ml_pr_auc": pr_ml,
            "heuristic_pr_auc": pr_heur,
            "pr_auc_lift": pr_ml - pr_heur,
            "precision_at_tau": precision,
            "recall_at_tau": recall,
        }

    if y_true.sum() == 0:
        return []
    groups = list(pd.Series(np.arange(y_true.size)).groupby(contract_ids).indices.values())
    rng = np.random.default_rng(seed)
    draws: list[dict[str, float]] = []
    for _ in range(n_resamples):
        idx = np.concatenate([groups[g] for g in rng.integers(0, len(groups), size=len(groups))])
        if y_true[idx].sum() > 0:
            draws.append(metrics(idx))
    point = metrics(np.arange(y_true.size))
    return [
        ConfidenceInterval(
            metric=name,
            point_estimate=round(value, 4),
            ci_low=round(float(np.quantile([d[name] for d in draws], 0.025)), 4),
            ci_high=round(float(np.quantile([d[name] for d in draws], 0.975)), 4),
        )
        for name, value in point.items()
    ]


def _compute_additive_attributions(
    model: Any,
    train_x: pd.DataFrame,
    row_x: pd.DataFrame,
    feature_cols: list[str],
) -> tuple[float, float, list[FeatureDriver], float]:
    """Compute exact efficiency-normalized additive marginal attributions per contract."""
    baseline_row: dict[str, Any] = {}
    for col in feature_cols:
        if col in AT_AWARD_CATEGORICAL_FEATURES:
            mode_vals = train_x[col].mode()
            baseline_row[col] = str(mode_vals.iloc[0]) if len(mode_vals) else "UNKNOWN"
        else:
            baseline_row[col] = float(train_x[col].median())

    base_df = pd.DataFrame([baseline_row])[feature_cols]
    base_prob = float(model.predict_proba(base_df)[0, 1])
    pred_prob = float(model.predict_proba(row_x[feature_cols])[0, 1])

    # Marginal drop-in/leave-one-out average (first-order Shapley approximation) + efficiency scaling
    raw_contribs: dict[str, float] = {}
    for col in feature_cols:
        with_col = base_df.copy()
        with_col[col] = row_x[col].iloc[0]
        p_with = float(model.predict_proba(with_col)[0, 1])

        without_col = row_x[feature_cols].copy()
        without_col[col] = baseline_row[col]
        p_without = float(model.predict_proba(without_col)[0, 1])

        raw_contribs[col] = 0.5 * ((p_with - base_prob) + (pred_prob - p_without))

    raw_sum = sum(raw_contribs.values())
    target_diff = pred_prob - base_prob
    if abs(raw_sum) > 1e-9:
        scale = target_diff / raw_sum
        scaled = {k: v * scale for k, v in raw_contribs.items()}
    else:
        scaled = {k: target_diff / max(len(feature_cols), 1) for k in feature_cols}

    sum_err = abs((base_prob + sum(scaled.values())) - pred_prob)
    drivers = [
        FeatureDriver(
            feature=col,
            value=(
                str(row_x[col].iloc[0])
                if col in AT_AWARD_CATEGORICAL_FEATURES
                else round(float(row_x[col].iloc[0]), 4)
            ),
            contribution=round(float(scaled[col]), 6),
        )
        for col in feature_cols
    ]
    drivers.sort(key=lambda d: abs(d.contribution), reverse=True)
    return base_prob, pred_prob, drivers[:5], round(float(sum_err), 9)


def _fit_model(train_df: pd.DataFrame, features: list[str]) -> Any:
    """Fit the calibrated gradient-boosting pipeline on one training window."""
    num_cols = [c for c in features if c in AT_AWARD_NUMERIC_FEATURES]
    cat_cols = [c for c in features if c in AT_AWARD_CATEGORICAL_FEATURES]
    y_train = train_df["target_severe_delay"].to_numpy(dtype=int)
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), num_cols),
            (
                "cat",
                Pipeline(
                    steps=[
                        ("impute", SimpleImputer(strategy="constant", fill_value="UNKNOWN")),
                        ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                cat_cols,
            ),
        ]
    )
    base_estimator = HistGradientBoostingClassifier(
        max_depth=4,
        learning_rate=0.05,
        max_iter=150,
        min_samples_leaf=min(20, max(2, len(train_df) // 20)),
        l2_regularization=1.0,
        random_state=42,
    )
    base_pipe = Pipeline(steps=[("prep", preprocessor), ("clf", base_estimator)])

    min_class_count = int(min(np.sum(y_train == 0), np.sum(y_train == 1)))
    if min_class_count >= 3:
        cv_folds = min(3, min_class_count)
        model: Any = CalibratedClassifierCV(base_pipe, method="sigmoid", cv=cv_folds)
    else:
        model = base_pipe
    model.fit(train_df[features], y_train)
    return model


def train_and_evaluate_delay_risk(
    *,
    db_path: Path | None = None,
    feature_parquet_path: Path | None = None,
    feature_columns: Sequence[str] | None = None,
    mlflow_receipt_path: Path = Path("data/mlflow/runs.jsonl"),
    tracking_uri: str | None = None,
) -> DelayRiskEvalReport:
    """Train and evaluate the leakage-free chronological Severe Schedule Delay Risk model."""
    selected_features = list(
        feature_columns
        if feature_columns is not None
        else (*AT_AWARD_NUMERIC_FEATURES, *AT_AWARD_CATEGORICAL_FEATURES)
    )
    validate_no_temporal_leakage(selected_features)

    df, source_label = load_delay_risk_dataframe(
        db_path=db_path,
        feature_parquet_path=feature_parquet_path,
    )

    # Fit <= 2022, choose tau on 2023, refit <= 2023, then score 2024 once.
    # Each fit uses only labels already settled when that model would have been trained.
    fit_df = _labels_known_before(df[df["infra_year"] <= 2022], pd.Timestamp("2023-01-01"))
    val_df = df[df["infra_year"] == 2023].copy()
    train_df = _labels_known_before(df[df["infra_year"] <= 2023], pd.Timestamp("2024-01-01"))
    test_df = df[df["infra_year"] == 2024].copy()
    split_strategy = "fit_le_2022_tune_2023_refit_le_2023_test_2024"
    threshold_source = "infra_year 2023 rows scored by a model fit on infra_year <= 2022"

    if (
        min(len(fit_df), len(train_df)) < 10
        or min(len(val_df), len(test_df)) < 5
        or fit_df["target_severe_delay"].nunique() < 2
    ):
        # Deterministic chronological fallback for tiny unit-test fixtures
        df_sorted = df.sort_values(["infra_year", "contract_id"]).reset_index(drop=True)
        n = len(df_sorted)
        fit_end, train_end = max(int(n * 0.5), 1), max(int(n * 0.75), 1)
        fit_df = df_sorted.iloc[:fit_end].copy()
        val_df = df_sorted.iloc[fit_end:train_end].copy()
        train_df = df_sorted.iloc[:train_end].copy()
        test_df = df_sorted.iloc[train_end:].copy()
        split_strategy = "chronological_50_25_25_fixture_fallback"
        threshold_source = "chronological middle 25 percent of fixture rows"

    def with_priors(part: pd.DataFrame, rate: float) -> pd.DataFrame:
        history = attach_point_in_time_contractor_priors(df, global_rate=rate)
        return history.loc[part.index].copy()

    if split_strategy.endswith("fixture_fallback"):
        df = df_sorted
    fit_rate = float(fit_df["target_severe_delay"].mean())
    train_rate = float(train_df["target_severe_delay"].mean())
    fit_df, val_df = with_priors(fit_df, fit_rate), with_priors(val_df, fit_rate)
    train_df, test_df = with_priors(train_df, train_rate), with_priors(test_df, train_rate)

    y_train = train_df["target_severe_delay"].to_numpy(dtype=int)
    y_test = test_df["target_severe_delay"].to_numpy(dtype=int)

    # 1. Heuristic baseline (Region + Work-Type historical rate)
    heur_probs = _predict_heuristic_baseline(train_df, test_df)
    heur_pr_auc = float(average_precision_score(y_test, heur_probs)) if y_test.sum() > 0 else 0.0
    heur_roc_auc = float(roc_auc_score(y_test, heur_probs)) if len(np.unique(y_test)) > 1 else 0.5
    heur_brier = float(brier_score_loss(y_test, heur_probs))
    heur_ece = _compute_ece(y_test, heur_probs)

    # 2. Classical Tabular ML Pipeline (HistGradientBoosting + Sigmoid Probability Calibration)
    x_train = train_df[selected_features]
    x_test = test_df[selected_features]
    model = _fit_model(train_df, selected_features)

    ml_probs = model.predict_proba(x_test)[:, 1]
    train_probs = model.predict_proba(x_train)[:, 1]

    ml_pr_auc = float(average_precision_score(y_test, ml_probs)) if y_test.sum() > 0 else 0.0
    ml_roc_auc = float(roc_auc_score(y_test, ml_probs)) if len(np.unique(y_test)) > 1 else 0.5
    ml_brier = float(brier_score_loss(y_test, ml_probs))
    ml_ece = _compute_ece(y_test, ml_probs)

    # 3. Subgroup slice checks (JV vs Solo, Cost Tier, top Regions)
    slices: list[SubgroupSliceMetric] = []
    test_eval = test_df.copy()
    test_eval["ml_prob"] = ml_probs
    test_eval["jv_label"] = np.where(test_eval["is_joint_venture"] > 0.5, "Joint Venture", "Solo Contractor")
    test_eval["cost_tier"] = np.where(
        test_eval["contract_cost_php"] >= 100_000_000.0,
        ">=100M PHP",
        np.where(test_eval["contract_cost_php"] >= 50_000_000.0, "50M-100M PHP", "<50M PHP"),
    )

    for dim_col in ("jv_label", "cost_tier", "region_key"):
        for val, grp in test_eval.groupby(dim_col):
            if dim_col == "region_key" and len(grp) < 50:
                continue
            y_g = grp["target_severe_delay"].to_numpy(dtype=int)
            p_g = grp["ml_prob"].to_numpy(dtype=float)
            pos_cnt = int(y_g.sum())
            slice_pr = round(float(average_precision_score(y_g, p_g)), 4) if pos_cnt > 0 else None
            slices.append(
                SubgroupSliceMetric(
                    dimension=dim_col,
                    slice_value=str(val),
                    support=int(len(grp)),
                    positive_count=pos_cnt,
                    positive_rate=round(pos_cnt / max(len(grp), 1), 4),
                    pr_auc=slice_pr,
                    brier_score=round(float(brier_score_loss(y_g, p_g)), 4),
                )
            )

    # 4. Choose tau on validation rows, then apply it unchanged to the test year
    val_model = _fit_model(fit_df, selected_features)
    y_val = val_df["target_severe_delay"].to_numpy(dtype=int)
    val_probs = val_model.predict_proba(val_df[selected_features])[:, 1]

    scenarios: list[ValueScenario] = []
    for name, benefit, review_cost, penalty in (
        ("base", BENEFIT_CATCH_DELAY_PHP, AUDIT_REVIEW_COST_PHP, MISSED_DELAY_PENALTY_PHP),
        ("half_benefit", BENEFIT_CATCH_DELAY_PHP / 2, AUDIT_REVIEW_COST_PHP, MISSED_DELAY_PENALTY_PHP),
        ("double_review_cost", BENEFIT_CATCH_DELAY_PHP, AUDIT_REVIEW_COST_PHP * 2, MISSED_DELAY_PENALTY_PHP),
        ("no_missed_delay_penalty", BENEFIT_CATCH_DELAY_PHP, AUDIT_REVIEW_COST_PHP, 0.0),
    ):
        tau = choose_threshold(
            y_val, val_probs, benefit=benefit, review_cost=review_cost, miss_penalty=penalty
        )
        flagged, precision, recall, value = _threshold_outcome(
            y_test, ml_probs, tau, benefit, review_cost, penalty
        )
        scenarios.append(
            ValueScenario(
                scenario=name,
                benefit_catch_delay_php=benefit,
                audit_review_cost_php=review_cost,
                missed_delay_penalty_php=penalty,
                tau=tau,
                flagged_count=flagged,
                recall=round(recall, 4),
                net_value_php=round(value, 2),
            )
        )
        if name == "base":
            cost_threshold = CostMatrixThreshold(
                selected_on=threshold_source,
                validation_size=int(len(val_df)),
                validation_positive_count=int(y_val.sum()),
                tau_star=tau,
                benefit_catch_delay_php=benefit,
                audit_review_cost_php=review_cost,
                missed_delay_penalty_php=penalty,
                flagged_count=flagged,
                flagged_rate_pct=round(100.0 * flagged / max(int(y_test.size), 1), 2),
                precision_at_tau=round(precision, 4),
                recall_at_tau=round(recall, 4),
                expected_net_value_php=round(value, 2),
            )
    intervals = _bootstrap_intervals(
        y_test, ml_probs, heur_probs, test_df["contract_id"].to_numpy(), cost_threshold.tau_star
    )

    # 5. Per-contract additive attributions for top 10 highest-risk contracts
    top_idx = np.argsort(-ml_probs)[: min(10, len(test_df))]
    explanations: list[ContractRiskExplanation] = []
    for idx in top_idx:
        row_slice = x_test.iloc[[int(idx)]]
        meta_row = test_df.iloc[int(idx)]
        base_val, pred_val, top_drivers, sum_err = _compute_additive_attributions(
            model, x_train, row_slice, selected_features
        )
        explanations.append(
            ContractRiskExplanation(
                contract_id=str(meta_row["contract_id"]),
                region_key=str(meta_row["region_key"]),
                infra_year=int(meta_row["infra_year"]),
                contract_cost_php_m=round(float(meta_row["contract_cost_php"]) / 1e6, 2),
                predicted_delay_prob=round(pred_val, 4),
                base_value=round(base_val, 4),
                actual_severely_delayed=bool(meta_row["target_severe_delay"] == 1),
                attribution_sum_error=sum_err,
                top_drivers=top_drivers,
            )
        )

    # 6. Covariate & prediction drift report (PSI + two-sample KS)
    drift_metrics: list[DriftMetric] = []
    drift_pairs: list[tuple[str, np.ndarray, np.ndarray]] = [
        ("abc_php", train_df["abc_php"].to_numpy(dtype=float), test_df["abc_php"].to_numpy(dtype=float)),
        (
            "contract_cost_php",
            train_df["contract_cost_php"].to_numpy(dtype=float),
            test_df["contract_cost_php"].to_numpy(dtype=float),
        ),
        (
            "planned_duration_days",
            train_df["planned_duration_days"].dropna().to_numpy(dtype=float),
            test_df["planned_duration_days"].dropna().to_numpy(dtype=float),
        ),
        (
            "budget_variance_pct",
            train_df["budget_variance_pct"].to_numpy(dtype=float),
            test_df["budget_variance_pct"].to_numpy(dtype=float),
        ),
        ("predicted_delay_prob", train_probs, ml_probs),
    ]
    for feat_name, ref_arr, scr_arr in drift_pairs:
        psi_val = compute_psi(ref_arr, scr_arr)
        if ref_arr.size >= 2 and scr_arr.size >= 2:
            ks_res = scipy_stats.ks_2samp(ref_arr, scr_arr)
            ks_stat = round(float(ks_res.statistic), 4)
            ks_p = round(float(ks_res.pvalue), 6)
        else:
            ks_stat, ks_p = 0.0, 1.0
        drift_metrics.append(
            DriftMetric(
                feature=feat_name,
                psi=psi_val,
                psi_status=_psi_status(psi_val),
                ks_statistic=ks_stat,
                ks_p_value=ks_p,
                reference_mean=round(float(np.mean(ref_arr)), 4) if ref_arr.size else 0.0,
                scoring_mean=round(float(np.mean(scr_arr)), 4) if scr_arr.size else 0.0,
            )
        )

    pr_auc_lift = round(ml_pr_auc - heur_pr_auc, 4)
    mlflow_rec = log_mlflow_run(
        experiment_name="infrapulse-ph-classical-ml-delay-risk",
        params={
            "model": "CalibratedHistGradientBoostingClassifier",
            "split_strategy": split_strategy,
            "feature_source": source_label,
            "feature_count": str(len(selected_features)),
        },
        metrics={
            "heuristic_pr_auc": round(heur_pr_auc, 4),
            "ml_pr_auc": round(ml_pr_auc, 4),
            "pr_auc_lift": pr_auc_lift,
            "ml_roc_auc": round(ml_roc_auc, 4),
            "ml_brier_score": round(ml_brier, 4),
            "ml_ece": ml_ece,
            "tau_star": cost_threshold.tau_star,
        },
        tags={"track": "classical_tabular_ml", "adr": "ADR-0014"},
        receipt_path=mlflow_receipt_path,
        tracking_uri=tracking_uri,
    )

    return DelayRiskEvalReport(
        evaluated_at_utc=dt.datetime.now(dt.UTC).isoformat(),
        target_definition="schedule_variance_days > 90 (severe schedule delay)",
        feature_source=source_label,
        split_strategy=split_strategy,
        train_years=sorted(int(y) for y in train_df["infra_year"].unique()),
        test_years=sorted(int(y) for y in test_df["infra_year"].unique()),
        train_size=int(len(train_df)),
        test_size=int(len(test_df)),
        train_positive_rate=round(float(y_train.mean()), 4),
        test_positive_rate=round(float(y_test.mean()), 4),
        feature_columns=selected_features,
        heuristic_baseline=ModelScorecard(
            model_name="heuristic_region_work_type_rate",
            pr_auc=round(heur_pr_auc, 4),
            roc_auc=round(heur_roc_auc, 4),
            brier_score=round(heur_brier, 4),
            expected_calibration_error=heur_ece,
        ),
        classical_ml=ModelScorecard(
            model_name="calibrated_hist_gradient_boosting",
            pr_auc=round(ml_pr_auc, 4),
            roc_auc=round(ml_roc_auc, 4),
            brier_score=round(ml_brier, 4),
            expected_calibration_error=ml_ece,
        ),
        pr_auc_lift=pr_auc_lift,
        beats_heuristic_on_pr_auc=(ml_pr_auc >= heur_pr_auc),
        subgroup_slices=slices,
        cost_matrix_threshold=cost_threshold,
        test_positive_count=int(y_test.sum()),
        confidence_intervals=intervals,
        value_scenarios=scenarios,
        label_availability_rule=(
            "Training labels must be settled before the model's training date. Contractor history counts only "
            "contracts settled before the scored contract's start date."
        ),
        limitations=[
            "The ledger lists completed contracts only, so 2024 contracts still open at the snapshot are missing.",
            "Start date stands in for award date, which the source does not publish.",
            "Peso benefits and costs are illustrative assumptions, not measured audit outcomes.",
        ],
        top_risk_explanations=explanations,
        drift_report=drift_metrics,
        mlflow_run_id=str(mlflow_rec["run_id"]),
        mlflow_mode=str(mlflow_rec["mode"]),
    )


def check_ml_regression(
    report: DelayRiskEvalReport,
    *,
    baseline_path: Path = DEFAULT_ML_BASELINE_PATH,
    tolerance: float = 0.02,
) -> dict[str, Any]:
    """Verify Classical ML delay-risk PR-AUC meets committed baseline and beats heuristic."""
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    base_pr = float(baseline["classical_ml"]["pr_auc"])
    curr_pr = float(report.classical_ml.pr_auc)
    delta = round(curr_pr - base_pr, 4)
    passed = (curr_pr >= base_pr - tolerance) and report.beats_heuristic_on_pr_auc
    return {
        "passed": passed,
        "tolerance": tolerance,
        "baseline_pr_auc": base_pr,
        "current_pr_auc": curr_pr,
        "pr_auc_delta": delta,
        "beats_heuristic_on_pr_auc": report.beats_heuristic_on_pr_auc,
    }
