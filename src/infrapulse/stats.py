"""Deterministic inferential statistics, mix-rate decomposition, bootstrap CIs, and FDR permutation tests (ADR-0014)."""

from __future__ import annotations

import datetime as dt
from collections import defaultdict
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
from pydantic import BaseModel
from scipy import stats as scipy_stats
from statsmodels.stats.multitest import multipletests

from infrapulse.semantic import resolve_serving_relations


class MixRateGroupDetail(BaseModel):
    """Per-group contribution inside a mix-rate decomposition."""

    group: str
    n_t0: int
    n_t1: int
    weight_t0: float
    weight_t1: float
    rate_t0: float
    rate_t1: float
    rate_contribution: float
    mix_contribution: float
    interaction_contribution: float


class MixRateDecompositionResult(BaseModel):
    """Exact accounting decomposition of aggregate change into rate, mix, and interaction."""

    metric_name: str
    period_t0_label: str
    period_t1_label: str
    group_dimension: str
    aggregate_t0: float
    aggregate_t1: float
    total_delta: float
    rate_effect: float
    mix_effect: float
    interaction_effect: float
    identity_residual: float
    simpson_reversal_detected: bool
    groups: list[MixRateGroupDetail]


class BootstrapCI(BaseModel):
    """Deterministic percentile bootstrap 95% confidence interval."""

    metric_name: str
    n: int
    point_estimate: float
    ci_low: float
    ci_high: float
    confidence_level: float
    n_resamples: int


class RegionalPermutationResult(BaseModel):
    """Two-sided nonparametric permutation test with Benjamini-Hochberg FDR q-value."""

    region_key: str
    n_region: int
    n_rest: int
    region_median: float
    rest_median: float
    median_diff: float
    p_value: float
    q_value_bh: float
    significant_fdr_05: bool


class CausalFramingNotice(BaseModel):
    """Explicit observational-vs-causal boundary documenting confounders and colliders."""

    problem_class: str
    causal_claim_allowed: bool
    confounders: list[str]
    colliders: list[str]
    guidance: str


class InferentialStatsReport(BaseModel):
    """Complete deterministic inferential statistics bundle exported to Gold stats.json."""

    computed_at_utc: str
    semantic_source: str
    seed: int
    total_projects: int
    cost_mix_rate_by_jv: MixRateDecompositionResult | None
    delay_mix_rate_by_region: MixRateDecompositionResult | None
    bootstrap_cis: list[BootstrapCI]
    regional_cost_permutation_fdr: list[RegionalPermutationResult]
    regional_delay_permutation_fdr: list[RegionalPermutationResult]
    causal_framing: CausalFramingNotice


def compute_mix_rate_decomposition(
    group_values_t0: dict[str, list[float]],
    group_values_t1: dict[str, list[float]],
    *,
    metric_name: str,
    period_t0_label: str,
    period_t1_label: str,
    group_dimension: str,
) -> MixRateDecompositionResult:
    """Decompose aggregate change: delta_y = rate_effect + mix_effect + interaction_effect."""
    all_groups = sorted(set(group_values_t0.keys()) | set(group_values_t1.keys()))
    n_total_0 = sum(len(v) for v in group_values_t0.values())
    n_total_1 = sum(len(v) for v in group_values_t1.values())
    if n_total_0 == 0 or n_total_1 == 0:
        return MixRateDecompositionResult(
            metric_name=metric_name,
            period_t0_label=period_t0_label,
            period_t1_label=period_t1_label,
            group_dimension=group_dimension,
            aggregate_t0=0.0,
            aggregate_t1=0.0,
            total_delta=0.0,
            rate_effect=0.0,
            mix_effect=0.0,
            interaction_effect=0.0,
            identity_residual=0.0,
            simpson_reversal_detected=False,
            groups=[],
        )

    agg_0 = 0.0
    agg_1 = 0.0
    rate_effect = 0.0
    mix_effect = 0.0
    interaction_effect = 0.0
    details: list[MixRateGroupDetail] = []
    within_group_signs: list[int] = []

    for g in all_groups:
        vals_0 = group_values_t0.get(g, [])
        vals_1 = group_values_t1.get(g, [])
        n0 = len(vals_0)
        n1 = len(vals_1)
        w0 = n0 / n_total_0
        w1 = n1 / n_total_1
        r0 = float(np.mean(vals_0)) if n0 > 0 else 0.0
        r1 = float(np.mean(vals_1)) if n1 > 0 else 0.0

        agg_0 += w0 * r0
        agg_1 += w1 * r1

        rc = w0 * (r1 - r0)
        mc = (w1 - w0) * r0
        ic = (w1 - w0) * (r1 - r0)
        rate_effect += rc
        mix_effect += mc
        interaction_effect += ic

        if n0 > 0 and n1 > 0 and abs(r1 - r0) > 1e-12:
            within_group_signs.append(1 if (r1 - r0) > 0 else -1)

        details.append(
            MixRateGroupDetail(
                group=g,
                n_t0=n0,
                n_t1=n1,
                weight_t0=round(w0, 6),
                weight_t1=round(w1, 6),
                rate_t0=round(r0, 6),
                rate_t1=round(r1, 6),
                rate_contribution=round(rc, 6),
                mix_contribution=round(mc, 6),
                interaction_contribution=round(ic, 6),
            )
        )

    total_delta = agg_1 - agg_0
    residual = abs((rate_effect + mix_effect + interaction_effect) - total_delta)

    # Simpson's paradox check: all non-zero within-group changes point opposite to aggregate delta
    agg_sign = 1 if total_delta > 1e-12 else (-1 if total_delta < -1e-12 else 0)
    simpson_reversal = (
        agg_sign != 0
        and len(within_group_signs) >= 2
        and all(s == -agg_sign for s in within_group_signs)
    )

    return MixRateDecompositionResult(
        metric_name=metric_name,
        period_t0_label=period_t0_label,
        period_t1_label=period_t1_label,
        group_dimension=group_dimension,
        aggregate_t0=round(agg_0, 6),
        aggregate_t1=round(agg_1, 6),
        total_delta=round(total_delta, 6),
        rate_effect=round(rate_effect, 6),
        mix_effect=round(mix_effect, 6),
        interaction_effect=round(interaction_effect, 6),
        identity_residual=float(residual),
        simpson_reversal_detected=simpson_reversal,
        groups=details,
    )


def compute_bootstrap_median_ci(
    values: list[float],
    *,
    metric_name: str,
    confidence_level: float = 0.95,
    n_resamples: int = 1000,
    seed: int = 42,
) -> BootstrapCI:
    """Compute a deterministic percentile bootstrap CI for a sample median."""
    arr = np.asarray(values, dtype=float)
    n = int(arr.size)
    if n == 0:
        return BootstrapCI(
            metric_name=metric_name,
            n=0,
            point_estimate=0.0,
            ci_low=0.0,
            ci_high=0.0,
            confidence_level=confidence_level,
            n_resamples=n_resamples,
        )
    point = float(np.median(arr))
    if n == 1 or float(np.ptp(arr)) == 0.0:
        return BootstrapCI(
            metric_name=metric_name,
            n=n,
            point_estimate=round(point, 4),
            ci_low=round(point, 4),
            ci_high=round(point, 4),
            confidence_level=confidence_level,
            n_resamples=n_resamples,
        )

    rng = np.random.default_rng(seed)
    res = scipy_stats.bootstrap(
        (arr,),
        np.median,
        confidence_level=confidence_level,
        n_resamples=n_resamples,
        method="percentile",
        rng=rng,
    )
    return BootstrapCI(
        metric_name=metric_name,
        n=n,
        point_estimate=round(point, 4),
        ci_low=round(float(res.confidence_interval.low), 4),
        ci_high=round(float(res.confidence_interval.high), 4),
        confidence_level=confidence_level,
        n_resamples=n_resamples,
    )


def compute_bootstrap_ratio_ci(
    group_a: list[float],
    group_b: list[float],
    *,
    metric_name: str,
    confidence_level: float = 0.95,
    n_resamples: int = 1000,
    seed: int = 42,
) -> BootstrapCI:
    """Compute a deterministic bootstrap 95% CI for median(group_a) / median(group_b)."""
    a = np.asarray(group_a, dtype=float)
    b = np.asarray(group_b, dtype=float)
    if a.size == 0 or b.size == 0:
        return BootstrapCI(
            metric_name=metric_name,
            n=int(a.size + b.size),
            point_estimate=0.0,
            ci_low=0.0,
            ci_high=0.0,
            confidence_level=confidence_level,
            n_resamples=n_resamples,
        )
    med_b = float(np.median(b))
    point = float(np.median(a)) / med_b if med_b != 0.0 else 0.0
    rng = np.random.default_rng(seed)
    idx_a = rng.integers(0, a.size, size=(n_resamples, a.size))
    idx_b = rng.integers(0, b.size, size=(n_resamples, b.size))
    meds_a = np.median(a[idx_a], axis=1)
    meds_b = np.median(b[idx_b], axis=1)
    valid = meds_b != 0.0
    ratios = meds_a[valid] / meds_b[valid]
    alpha = 1.0 - confidence_level
    ci_low = float(np.quantile(ratios, alpha / 2.0)) if ratios.size else point
    ci_high = float(np.quantile(ratios, 1.0 - alpha / 2.0)) if ratios.size else point
    return BootstrapCI(
        metric_name=metric_name,
        n=int(a.size + b.size),
        point_estimate=round(point, 4),
        ci_low=round(ci_low, 4),
        ci_high=round(ci_high, 4),
        confidence_level=confidence_level,
        n_resamples=n_resamples,
    )


def compute_regional_permutation_fdr(
    region_values: dict[str, list[float]],
    *,
    min_group_size: int = 5,
    n_resamples: int = 400,
    alpha: float = 0.05,
    seed: int = 42,
) -> list[RegionalPermutationResult]:
    """Run two-sided median permutation tests per region vs rest-of-country with Benjamini-Hochberg FDR."""
    eligible = sorted(k for k, v in region_values.items() if len(v) >= min_group_size)
    if len(eligible) < 2:
        return []

    raw_rows: list[dict[str, Any]] = []
    p_values: list[float] = []

    def _median_diff(x: np.ndarray, y: np.ndarray, axis: int = -1) -> Any:
        return np.median(x, axis=axis) - np.median(y, axis=axis)

    for idx, reg in enumerate(eligible):
        reg_arr = np.asarray(region_values[reg], dtype=float)
        rest_list = [val for other, vals in region_values.items() if other != reg for val in vals]
        if len(rest_list) < min_group_size:
            continue
        rest_arr = np.asarray(rest_list, dtype=float)
        rng = np.random.default_rng(seed + idx)
        perm = scipy_stats.permutation_test(
            (reg_arr, rest_arr),
            _median_diff,
            n_resamples=n_resamples,
            alternative="two-sided",
            vectorized=True,
            rng=rng,
        )
        reg_med = float(np.median(reg_arr))
        rest_med = float(np.median(rest_arr))
        p_val = float(perm.pvalue)
        p_values.append(p_val)
        raw_rows.append(
            {
                "region_key": reg,
                "n_region": int(reg_arr.size),
                "n_rest": int(rest_arr.size),
                "region_median": round(reg_med, 4),
                "rest_median": round(rest_med, 4),
                "median_diff": round(reg_med - rest_med, 4),
                "p_value": round(p_val, 6),
            }
        )

    if not raw_rows:
        return []

    rejected, q_vals, _, _ = multipletests(p_values, alpha=alpha, method="fdr_bh")
    results: list[RegionalPermutationResult] = []
    for row, q_val, is_sig in zip(raw_rows, q_vals, rejected, strict=True):
        results.append(
            RegionalPermutationResult(
                **row,
                q_value_bh=round(float(q_val), 6),
                significant_fdr_05=bool(is_sig),
            )
        )
    results.sort(key=lambda r: (r.q_value_bh, -abs(r.median_diff), r.region_key))
    return results


def compute_inferential_stats_report(
    db_path: Path,
    *,
    seed: int = 42,
    n_bootstrap: int = 1000,
    n_permutations: int = 400,
) -> InferentialStatsReport:
    """Execute deterministic inferential checks over the governed dbt Gold serving layer."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        relations = resolve_serving_relations(con)
        proj_rel = relations["projects_serving"]
        rows = con.execute(
            f"""
            SELECT
                region_key,
                infra_year,
                is_joint_venture,
                CAST(contract_cost_php AS DOUBLE) AS contract_cost_php,
                schedule_variance_days
            FROM {proj_rel}
            """
        ).fetchall()
    finally:
        con.close()

    all_costs: list[float] = []
    jv_costs: list[float] = []
    solo_costs: list[float] = []
    all_delays: list[float] = []

    cost_t0_by_jv: dict[str, list[float]] = defaultdict(list)
    cost_t1_by_jv: dict[str, list[float]] = defaultdict(list)
    delay_t0_by_reg: dict[str, list[float]] = defaultdict(list)
    delay_t1_by_reg: dict[str, list[float]] = defaultdict(list)
    region_costs: dict[str, list[float]] = defaultdict(list)
    region_delays: dict[str, list[float]] = defaultdict(list)

    for reg, year, is_jv, cost_val, sched_days in rows:
        reg_str = str(reg or "UNKNOWN")
        cost_m = float(cost_val) / 1e6
        all_costs.append(cost_m)
        region_costs[reg_str].append(cost_m)
        jv_lbl = "Joint Venture" if bool(is_jv) else "Solo Contractor"
        if bool(is_jv):
            jv_costs.append(cost_m)
        else:
            solo_costs.append(cost_m)

        if year is not None:
            yr = int(year)
            if 2021 <= yr <= 2022:
                cost_t0_by_jv[jv_lbl].append(cost_m)
            elif 2023 <= yr <= 2024:
                cost_t1_by_jv[jv_lbl].append(cost_m)

        if sched_days is not None:
            d = float(sched_days)
            all_delays.append(d)
            region_delays[reg_str].append(d)
            severe_flag = 1.0 if d > 90.0 else 0.0
            if year is not None:
                yr = int(year)
                if 2021 <= yr <= 2022:
                    delay_t0_by_reg[reg_str].append(severe_flag)
                elif 2023 <= yr <= 2024:
                    delay_t1_by_reg[reg_str].append(severe_flag)

    cost_mix_rate = (
        compute_mix_rate_decomposition(
            cost_t0_by_jv,
            cost_t1_by_jv,
            metric_name="mean_contract_cost_php_m",
            period_t0_label="2021-2022",
            period_t1_label="2023-2024",
            group_dimension="is_joint_venture",
        )
        if cost_t0_by_jv and cost_t1_by_jv
        else None
    )
    delay_mix_rate = (
        compute_mix_rate_decomposition(
            delay_t0_by_reg,
            delay_t1_by_reg,
            metric_name="severe_delay_rate_over_90d",
            period_t0_label="2021-2022",
            period_t1_label="2023-2024",
            group_dimension="region_key",
        )
        if delay_t0_by_reg and delay_t1_by_reg
        else None
    )

    bootstrap_cis = [
        compute_bootstrap_median_ci(
            all_costs,
            metric_name="national_median_contract_cost_php_m",
            n_resamples=n_bootstrap,
            seed=seed,
        ),
        compute_bootstrap_ratio_ci(
            jv_costs,
            solo_costs,
            metric_name="jv_to_solo_median_cost_ratio",
            n_resamples=n_bootstrap,
            seed=seed + 1,
        ),
        compute_bootstrap_median_ci(
            all_delays,
            metric_name="national_median_schedule_variance_days",
            n_resamples=n_bootstrap,
            seed=seed + 2,
        ),
    ]

    reg_cost_fdr = compute_regional_permutation_fdr(
        region_costs,
        n_resamples=n_permutations,
        seed=seed + 10,
    )
    reg_delay_fdr = compute_regional_permutation_fdr(
        region_delays,
        n_resamples=n_permutations,
        seed=seed + 100,
    )

    return InferentialStatsReport(
        computed_at_utc=dt.datetime.now(dt.UTC).isoformat(),
        semantic_source=relations["semantic_source"],
        seed=seed,
        total_projects=len(rows),
        cost_mix_rate_by_jv=cost_mix_rate,
        delay_mix_rate_by_region=delay_mix_rate,
        bootstrap_cis=bootstrap_cis,
        regional_cost_permutation_fdr=reg_cost_fdr,
        regional_delay_permutation_fdr=reg_delay_fdr,
        causal_framing=CausalFramingNotice(
            problem_class="observational_descriptive_and_predictive",
            causal_claim_allowed=False,
            confounders=[
                "region_metro_density_and_land_values",
                "engineering_structure_type_and_scale",
                "river_basin_flood_exposure",
                "construction_cost_inflation_by_infra_year",
            ],
            colliders=[
                "completion_reporting_selection",
                "post_award_contract_variation_orders",
            ],
            guidance=(
                "These metrics describe observational associations and out-of-time risk patterns in public DPWH records. "
                "They do not prove causal treatment effects (for example, joint-venture awards skew toward larger urban projects, "
                "and regional rainfall does not mechanically cause budget allocation)."
            ),
        ),
    )
