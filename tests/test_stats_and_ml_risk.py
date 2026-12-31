"""Phase C tests: inferential statistics, Simpson's paradox, leakage-free Classical ML, SHAP drivers, and PSI/KS drift."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from infrapulse.features import export_feature_snapshot
from infrapulse.lakehouse import export_lakehouse_delta_and_iceberg
from infrapulse.ml_risk import (
    AT_AWARD_NUMERIC_FEATURES,
    DEFAULT_ML_BASELINE_PATH,
    TemporalLeakageError,
    attach_point_in_time_contractor_priors,
    check_ml_regression,
    choose_threshold,
    compute_psi,
    train_and_evaluate_delay_risk,
    validate_no_temporal_leakage,
)
from infrapulse.stats import (
    compute_bootstrap_median_ci,
    compute_bootstrap_ratio_ci,
    compute_inferential_stats_report,
    compute_mix_rate_decomposition,
    compute_regional_permutation_fdr,
)
from infrapulse.warehouse import build_warehouse
from tests.test_milestone1 import _write_real_sample_fixture


def test_mix_rate_decomposition_exact_identity_and_simpson_reversal() -> None:
    # Classic Simpson's paradox scenario: both groups improve (+0.05), but mix shifts toward higher-base group
    t0 = {
        "GroupA": [0.10] * 90,
        "GroupB": [0.50] * 10,
    }
    t1 = {
        "GroupA": [0.05] * 20,
        "GroupB": [0.45] * 80,
    }
    res = compute_mix_rate_decomposition(
        t0,
        t1,
        metric_name="delay_rate",
        period_t0_label="t0",
        period_t1_label="t1",
        group_dimension="group",
    )
    assert res.identity_residual < 1e-9
    assert abs((res.rate_effect + res.mix_effect + res.interaction_effect) - res.total_delta) < 1e-5
    assert res.total_delta > 0  # Aggregate rate rose
    assert res.rate_effect < 0  # Within every group, rate fell
    assert res.simpson_reversal_detected is True


def test_bootstrap_cis_and_permutation_fdr_are_deterministic(tmp_path: Path) -> None:
    vals = [10.0, 12.5, 14.0, 18.0, 22.0, 45.0, 80.0, 120.0]
    ci_a = compute_bootstrap_median_ci(vals, metric_name="cost", n_resamples=300, seed=42)
    ci_b = compute_bootstrap_median_ci(vals, metric_name="cost", n_resamples=300, seed=42)
    assert ci_a == ci_b
    assert ci_a.ci_low <= ci_a.point_estimate <= ci_a.ci_high

    ratio_ci = compute_bootstrap_ratio_ci(
        [80.0, 90.0, 100.0, 110.0, 120.0],
        [40.0, 45.0, 50.0, 55.0, 60.0],
        metric_name="jv_ratio",
        n_resamples=300,
        seed=42,
    )
    assert ratio_ci.point_estimate == pytest.approx(2.0, rel=1e-3)
    assert ratio_ci.ci_low <= ratio_ci.point_estimate <= ratio_ci.ci_high

    reg_vals = {
        "NCR": [90.0, 95.0, 100.0, 110.0, 120.0, 130.0],
        "Region III": [45.0, 50.0, 52.0, 55.0, 58.0, 60.0],
        "Region V": [20.0, 22.0, 24.0, 25.0, 28.0, 30.0],
    }
    fdr_res = compute_regional_permutation_fdr(reg_vals, min_group_size=5, n_resamples=200, seed=42)
    assert len(fdr_res) == 3
    for item in fdr_res:
        assert 0.0 <= item.p_value <= item.q_value_bh <= 1.0

    # End-to-end report over real fixture warehouse
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    _write_real_sample_fixture(raw_dir)
    build_warehouse(raw_dir, db_path, batch_id="stats-test")
    report = compute_inferential_stats_report(db_path, n_bootstrap=200, n_permutations=100)
    assert report.total_projects > 0
    assert report.causal_framing.causal_claim_allowed is False
    assert len(report.bootstrap_cis) == 3


@pytest.mark.parametrize(
    "bad_col",
    [
        "completion_date_actual",
        "schedule_variance_days",
        "is_severely_delayed",
        "actual_duration_days",
        "unknown_leaky_feature",
    ],
)
def test_temporal_leakage_guard_rejects_post_award_columns(bad_col: str) -> None:
    with pytest.raises(TemporalLeakageError):
        validate_no_temporal_leakage([*AT_AWARD_NUMERIC_FEATURES, bad_col])


def test_delta_feature_snapshot_feeds_classical_ml_and_psi_ks_drift(tmp_path: Path) -> None:
    # Verify PSI detects a clear distribution shift cleanly
    rng = np.random.default_rng(42)
    ref = rng.normal(0.0, 1.0, size=500)
    same = rng.normal(0.0, 1.0, size=500)
    shifted = rng.normal(1.5, 1.0, size=500)
    assert compute_psi(ref, same) < 0.10
    assert compute_psi(ref, shifted) > 0.25

    # Export Delta-pinned feature snapshot from real fixture warehouse
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse" / "infrapulse.duckdb"
    lakehouse_dir = tmp_path / "lakehouse"
    feat_dir = tmp_path / "features"
    _write_real_sample_fixture(raw_dir)
    build_warehouse(raw_dir, db_path, batch_id="ml-feat-1")
    export_lakehouse_delta_and_iceberg(db_path, lakehouse_dir, export_iceberg=False)

    receipt = export_feature_snapshot(
        lakehouse_dir / "gold" / "fact_flood_projects",
        feat_dir,
        mlflow_receipt_path=tmp_path / "mlflow" / "runs.jsonl",
    )
    assert "planned_duration_days" in receipt.feature_columns
    assert "start_month" in receipt.feature_columns
    assert Path(receipt.snapshot_parquet_path).is_file()

    # Verify leakage guard also blocks inside train_and_evaluate_delay_risk
    with pytest.raises(TemporalLeakageError):
        train_and_evaluate_delay_risk(
            feature_parquet_path=Path(receipt.snapshot_parquet_path),
            feature_columns=["abc_php", "schedule_variance_days"],
        )


def test_contractor_history_counts_only_outcomes_settled_before_start() -> None:
    df = pd.DataFrame(
        {
            "contractor_clean": ["A", "A", "A", "B"],
            "start_date": pd.to_datetime(["2023-01-01", "2023-06-01", "2024-01-01", "2024-01-01"]),
            "outcome_known_on": pd.to_datetime(["2023-06-01", "2023-12-31", "2024-09-01", "2024-02-01"]),
            "target_severe_delay": [1, 0, 1, 1],
        }
    )
    out = attach_point_in_time_contractor_priors(df, global_rate=0.1)
    # Row 2 starts the day row 1 settles, so it must not see it. Row 3 sees both. No row sees itself.
    assert out["contractor_prior_count"].tolist() == [0, 0, 2, 0]
    assert out["contractor_prior_delay_rate"].tolist() == pytest.approx([0.1, 0.1, 1.5 / 7, 0.1])


def test_threshold_choice_follows_validation_rows() -> None:
    y_val = np.array([0, 0, 1, 1])
    p_val = np.array([0.05, 0.20, 0.30, 0.45])
    assert 0.20 < choose_threshold(y_val, p_val) <= 0.30


def test_full_warehouse_ml_beats_heuristic_if_present(tmp_path: Path) -> None:
    local_db = Path("data/warehouse/infrapulse.duckdb")
    if not local_db.is_file():
        pytest.skip("Local full warehouse not present in minimal CI checkout")

    report = train_and_evaluate_delay_risk(
        db_path=local_db,
        mlflow_receipt_path=tmp_path / "mlflow_runs.jsonl",
    )
    assert report.split_strategy == "fit_le_2022_tune_2023_refit_le_2023_test_2024"
    assert "2023" in report.cost_matrix_threshold.selected_on
    lift = next(ci for ci in report.confidence_intervals if ci.metric == "pr_auc_lift")
    assert lift.ci_low <= lift.point_estimate <= lift.ci_high
    assert max(report.train_years) <= 2023
    assert report.test_years == [2024]
    assert report.beats_heuristic_on_pr_auc is True
    assert report.pr_auc_lift > 0.05
    assert len(report.subgroup_slices) >= 5
    assert len(report.top_risk_explanations) > 0
    for exp in report.top_risk_explanations:
        assert exp.attribution_sum_error < 1e-5
    assert len(report.drift_report) == 5
    assert (tmp_path / "mlflow_runs.jsonl").is_file()

    if DEFAULT_ML_BASELINE_PATH.is_file():
        reg = check_ml_regression(report, baseline_path=DEFAULT_ML_BASELINE_PATH)
        assert reg["passed"] is True
