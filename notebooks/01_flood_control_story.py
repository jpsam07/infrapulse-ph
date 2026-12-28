# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "duckdb>=1.1.0",
#     "marimo>=0.13.0",
#     "pydantic>=2.14.4",
# ]
# ///

import marimo

__generated_with = "0.26.1"
app = marimo.App(
    width="medium",
    app_title="InfraPulse PH: Six-Chapter Flood-Control EDA Story",
)


@app.cell(hide_code=True)
def _():
    import html
    import json
    from pathlib import Path

    import duckdb
    import marimo as mo

    from infrapulse.eda import compute_eda_report
    from infrapulse.triage import TriageInput, triage_project

    root_dir = Path(__file__).resolve().parent.parent
    db_path = root_dir / "data" / "warehouse" / "infrapulse.duckdb"
    raw_dir = root_dir / "data" / "raw"
    eval_baseline_path = root_dir / "eval" / "baseline.json"
    return (
        TriageInput,
        compute_eda_report,
        db_path,
        duckdb,
        eval_baseline_path,
        html,
        json,
        mo,
        raw_dir,
        triage_project,
    )


@app.cell(hide_code=True)
def _(compute_eda_report, db_path, duckdb, eval_baseline_path, json, raw_dir):
    eda = compute_eda_report(db_path, raw_dir=raw_dir)
    eval_baseline = json.loads(eval_baseline_path.read_text(encoding="utf-8"))

    con_load = duckdb.connect(str(db_path), read_only=True)
    regional_rows = con_load.execute(
        """
        SELECT
            region_key,
            project_count,
            ROUND(total_contract_cost_php / 1e9, 2) AS cost_b,
            ROUND(national_spend_share_pct, 2) AS share_pct,
            psgc_mismatch_count
        FROM v_kpi_regional_summary
        ORDER BY total_contract_cost_php DESC
        """
    ).fetchall()

    rainfall_rows = con_load.execute(
        """
        SELECT
            region_key,
            COUNT(*) AS years_covered,
            ROUND(AVG(annual_precipitation_mm), 0) AS avg_rain_mm,
            ROUND(AVG(heavy_rain_days), 1) AS avg_heavy_days,
            ROUND(SUM(total_contract_cost_php) / 1e9, 2) AS total_spend_b
        FROM v_kpi_rainfall_vs_spend
        GROUP BY region_key
        ORDER BY total_spend_b DESC
        """
    ).fetchall()

    con_load.close()

    return eda, eval_baseline, rainfall_rows, regional_rows


@app.cell(hide_code=True)
def _(eda, mo):
    hero_inv = eda.inventory
    hero_cost = eda.cost_distribution
    hero_bv = eda.budget_variance
    hero_sv = eda.schedule_variance

    hero_md = mo.md(
        f"""
    # InfraPulse PH: Six-Chapter Exploratory Data Story

    **A plain-English audit of PHP {hero_cost.total_spend_php_b:.2f}B across {hero_inv.silver_rows:,} real Philippine flood-control contracts ({hero_inv.min_year} to {hero_inv.max_year}).**

    This reactive notebook reads directly from `infrapulse.duckdb` using the exact `compute_eda_report()` engine that feeds the static web app. Every headline, distribution, anomaly, and limitation below traces to verified public records from BetterGov.PH (DPWH, MIT License), PSA PSGC, and Open-Meteo (CC BY 4.0).

    **Six questions this story answers:**
    1. **What is in the ledger?** Which years have complete data, and which years are partial?
    2. **Where do raw spreadsheets break?** Date format collisions, missing towns, province mix-ups, and the `366x` join fan-out trap.
    3. **Where does the money cluster?** Bimodal contract sizes, tight `ABC` bidding, `509` centavo overages vs `116` > `+1%` overages, and `109` multi-component packages.
    4. **Do projects finish on time?** `5,483` late completions (`55.66%`), stretching up to `4.5` years behind schedule.
    5. **Who builds the work, and where?** Why national fragmentation (`HHI = {eda.national_hhi:.2f}`) hides high local concentration inside provinces.
    6. **Does spending match rain, and how do AI plus humans read `6,352` vague titles safely?**
    """
    )

    kpi_strip = mo.hstack(
        [
            mo.stat(
                label="Awarded spend (Silver)",
                value=f"PHP {hero_cost.total_spend_php_b:.2f}B",
                caption=f"{hero_inv.silver_rows:,} contracts | {hero_inv.unique_contractors:,} contractors",
            ),
            mo.stat(
                label="Typical contract (Median)",
                value=f"PHP {hero_cost.median_php_m:.2f}M",
                caption=f"Mean PHP {hero_cost.mean_php_m:.2f}M | IQR PHP {hero_cost.iqr_php_m:.2f}M",
            ),
            mo.stat(
                label="Finished late",
                value=f"{hero_sv.late_pct:.1f}%",
                caption=f"{hero_sv.late_count:,} late vs {hero_sv.early_count:,} early (max +{hero_sv.max_days:,}d)",
            ),
            mo.stat(
                label="Over legal ABC ceiling",
                value=f"{hero_bv.over_abc_total_count:,}",
                caption=f"{hero_bv.over_abc_rounding_only_count} near-zero rounding | 116 over +1%",
            ),
        ],
        widths="equal",
        gap=1,
    )

    mo.vstack([hero_md, kpi_strip])
    return


@app.cell(hide_code=True)
def _(eda, html, mo):
    years = eda.coverage.by_year
    max_yr_cnt = max((y.project_count for y in years), default=1)

    yr_bars = []
    bar_w = 56
    gap = 22
    chart_h = 190
    base_y = 215
    for idx, y_row in enumerate(years):
        x = 64 + idx * (bar_w + gap)
        h = max(4, int((y_row.project_count / max_yr_cnt) * chart_h))
        y_top = base_y - h
        fill = "#D97706" if y_row.is_partial_coverage else "#1B5E9E"
        tag = " (partial)" if y_row.is_partial_coverage else ""
        yr_bars.append(
            f'<rect x="{x}" y="{y_top}" width="{bar_w}" height="{h}" rx="4" fill="{fill}" opacity="0.9"/>'
            f'<text x="{x + bar_w / 2:.1f}" y="{y_top - 6}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#14171A" font-family="ui-monospace, monospace">{y_row.project_count:,}</text>'
            f'<text x="{x + bar_w / 2:.1f}" y="{base_y + 16}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#14171A" font-family="system-ui, sans-serif">{y_row.infra_year}</text>'
            f'<text x="{x + bar_w / 2:.1f}" y="{base_y + 30}" text-anchor="middle" font-size="9.5" fill="#4F565E" font-family="ui-monospace, monospace">P{y_row.spend_php_b:.1f}B{html.escape(tag)}</text>'
        )

    coverage_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 1 chart: 92.9% of recorded contracts sit inside 2022 to 2024
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Amber bars mark partial-coverage years (&lt; 1% of rows each: 2018-2020 and 2025). Blue bars show main multi-year ledger coverage (2021-2024).
      </div>
      <svg viewBox="0 0 700 262" width="100%" role="img" aria-label="Bar chart of flood-control contract counts by year from 2018 to 2025 showing partial reporting in 2018 to 2020 and 2025">
        <line x1="50" y1="{base_y}" x2="680" y2="{base_y}" stroke="#CBD5E1" stroke-width="1"/>
        {''.join(yr_bars)}
      </svg>
    </div>
    """
    )

    ch1_md = mo.md(
        f"""
    ---

    ## Chapter 1: What is in the ledger? (And which years are complete?)

    Before trusting any chart, check whether every year has full reporting. InfraPulse PH joins three free public sources:
    - **BetterGov.PH DPWH Flood-Control CSV** (MIT License): `{eda.inventory.silver_rows:,}` validated contracts (`{eda.inventory.bronze_total_rows:,}` raw Bronze rows across `{eda.inventory.bronze_batch_count}` historical pipeline batches).
    - **PSA PSGC Open API:** `17` official Philippine regions and `81` provinces used as the geographic truth check.
    - **Open-Meteo Historical Archive** (CC BY 4.0): `11,688` daily rainfall records (`2021-2024`) across `8` regional hubs.

    Across the `{eda.inventory.silver_rows:,}` contracts, `{eda.coverage.same_funding_and_infra_year_count:,}` match `funding_year` to `infra_year` (only `{eda.coverage.different_funding_year_count}` differ).

    ### Six physical structures explained plainly
    - **Revetment:** Stone, wire gabion baskets, or concrete armor laid on a riverbank slope to stop erosion.
    - **Floodwall:** Tall vertical concrete wall along a river or coast where wide earthen dikes do not fit.
    - **Dike (Levee):** Raised embankment of packed soil and clay built beside a river to hold high water inside the channel.
    - **Pumping station and drainage:** Underground storm drains, floodgates, and electric pumps that lift trapped rainwater over a floodwall.
    - **Slope protection:** Concrete facing, riprap stone, or anchors stabilizing steep banks against rain-triggered landslides.
    - **Dredging / desilting:** Scooping mud, sand, and debris out of a shallow riverbed to restore flood capacity.
    """
    )

    ch1_limit = mo.callout(
        mo.md(
            "**What this data cannot prove (Coverage bias):** Low totals in `2018-2020` (`46` rows combined) and `2025` (`35` rows) reflect partial public reporting, not real national budget cuts. Year-over-year trend comparisons should focus on `2021-2024`."
        ),
        kind="warn",
    )

    mo.vstack([ch1_md, coverage_svg, ch1_limit])
    return


@app.cell(hide_code=True)
def _(eda, html, mo):
    date_rows = [
        {
            "Raw date column": d.column,
            "US MM/DD/YYYY": f"{d.us_mm_dd_yyyy:,}",
            "13-digit Unix ms": f"{d.unix_epoch_ms:,}",
            "ISO YYYY-MM-DD": f"{d.iso_yyyy_mm_dd:,}",
            "Blank / NULL": f"{d.blank_null:,}",
        }
        for d in eda.inventory.date_format_mix
    ]

    missing_rows = [
        {
            "Bronze column (21 audited)": m.column,
            "Missing or N/A rows": f"{m.missing_count:,}",
            "Share of latest batch": f"{m.missing_pct:.2f}%",
        }
        for m in eda.inventory.bronze_missing_columns
    ]

    psgc_top = eda.psgc_mismatch_patterns[:8]
    max_psgc = max((p.count for p in psgc_top), default=1)
    psgc_bars = []
    for p_idx, p_row in enumerate(psgc_top):
        pw = max(6, int((p_row.count / max_psgc) * 280))
        py = 14 + p_idx * 28
        is_barmm = "Bangsamoro" in p_row.expected_psgc_region
        p_color = "#92400E" if is_barmm else "#991B1B"
        expected_short = "BARMM" if is_barmm else p_row.expected_psgc_region
        label_txt = f"{p_row.reported_region} -> PSGC {expected_short}"
        psgc_bars.append(
            f'<text x="0" y="{py + 13}" font-size="11.5" fill="#14171A" font-family="system-ui, sans-serif">{html.escape(label_txt)}</text>'
            f'<rect x="245" y="{py}" width="{pw}" height="17" rx="3" fill="{p_color}" opacity="0.88"/>'
            f'<text x="{253 + pw}" y="{py + 13}" font-size="11.5" font-weight="600" fill="#14171A" font-family="ui-monospace, monospace">{p_row.count} contracts</text>'
        )

    psgc_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 2 chart: 60 PSGC geographic mismatches split into two clear error types
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Amber bars (26 rows): BARMM provinces logged under Region IX or Region X (legacy boundary overlap). Red bars (33 rows): Region IV-B records pointing to provinces in other regions (same-name town mix-ups).
      </div>
      <svg viewBox="0 0 650 {20 + len(psgc_top) * 28}" width="100%" role="img" aria-label="Horizontal bar chart showing the top 8 PSGC region mismatch pairs across 60 contracts">
        {''.join(psgc_bars)}
      </svg>
    </div>
    """
    )

    ch2_md = mo.md(
        f"""
    ---

    ## Chapter 2: Where raw public spreadsheets break naive math

    Auditing all **21 raw Bronze columns** on the latest batch (`{eda.inventory.latest_batch_rows:,}` rows) shows that missing values occur in only **two columns** (`municipality`: `666` rows, and `completion_date_original_raw`: `4` rows). Yet naive spreadsheet analysis still breaks immediately on four concrete defects:

    1. **Systematic 3-format date collision on every row:** `StartDate` is 100% US `MM/DD/YYYY`, `CompletionDateOriginal` is 99.96% 13-digit Unix epoch milliseconds, and `CompletionDateActual` is 100% ISO `YYYY-MM-DD`.
    2. **60 official PSA PSGC geographic conflicts:** Cross-checking reported provinces against official PSA region codes catches both legacy BARMM overlaps (`26` rows) and same-name town dropdown mix-ups (`33` rows under `Region IV-B`, including `24EE0036` in Roxas, Palawan tagged as Isabela).
    3. **Non-blocking audit flags vs blocking Quarantine:** Blocking math defects (missing keys, duplicate IDs, zero/negative money, end date before start date) stop in `quarantine_projects` (`{eda.inventory.quarantine_rows}` rows on the live snapshot; verified via fault-injection tests). Hygiene anomalies (`{eda.inventory.dq_findings_rows:,}` latest-batch findings) stay visible in Silver so auditors can inspect them.
    """
    )

    fanout_md = ""
    if eda.fanout_proof:
        fp = eda.fanout_proof
        fanout_md = (
            f"**4. The {fp.inflation_multiplier}x Join Fan-Out Trap ({fp.region_key}, {fp.infra_year}):** "
            f"Summing `fact_flood_projects` at its true contract grain yields `{fp.true_rows:,}` rows totaling **PHP {fp.true_spend_php_b:.2f}B**. "
            f"Naively joining contracts straight to `fact_weather_daily` (366 daily rows in leap year 2024) explodes to `{fp.naive_joined_rows:,}` rows totaling **PHP {fp.naive_spend_php_b:,.2f}B (PHP {fp.naive_spend_php_b / 1000:.2f} trillion)**, inflating public spending **{fp.inflation_multiplier}x**."
        )

    ch2_callout = mo.callout(
        mo.md(
            f"{fanout_md}\n\n"
            "**What this data cannot prove:** A PSGC mismatch or blank municipality signals a clerical or administrative reporting error, not proof of a ghost project."
        ),
        kind="info",
    )

    mo.vstack(
        [
            ch2_md,
            mo.ui.table(date_rows, selection=None),
            mo.ui.table(missing_rows, selection=None),
            psgc_svg,
            ch2_callout,
        ]
    )
    return


@app.cell(hide_code=True)
def _(eda, mo):
    trace_options = {
        f"{t.contract_id} - {t.role_label}": t.contract_id
        for t in eda.trace_contracts
    }
    first_trace_label = next(iter(trace_options))
    trace_selector = mo.ui.dropdown(
        options=trace_options,
        value=first_trace_label,
        label="Trace one real DPWH contract end-to-end (5 featured receipts):",
    )
    return (trace_selector,)


@app.cell(hide_code=True)
def _(eda, mo, trace_selector):
    selected_trace = next(
        t for t in eda.trace_contracts if t.contract_id == trace_selector.value
    )
    trace_rows_tbl = [
        {
            "Pipeline stage": "1. Raw Bronze CSV",
            "Dates": f"Start={selected_trace.start_date_raw or 'n/a'} | Orig={selected_trace.completion_date_original_raw or 'n/a'} | Actual={selected_trace.completion_date_actual_raw or 'n/a'}",
            "Geography": f"Reported={selected_trace.region_reported} / {selected_trace.province_reported} / {selected_trace.municipality_clean or '(blank)'}",
            "Money & Label": f"ABC=PHP {selected_trace.abc_php:,.2f} | Cost=PHP {selected_trace.contract_cost_php:,.2f} | {selected_trace.type_of_work}",
        },
        {
            "Pipeline stage": "2. Cleaned Silver + DQ Gate",
            "Dates": f"ISO: {selected_trace.start_date_iso} -> orig {selected_trace.completion_date_original_iso} vs actual {selected_trace.completion_date_actual_iso} ({selected_trace.schedule_variance_days:+d}d)"
            if selected_trace.schedule_variance_days is not None
            else f"ISO: {selected_trace.start_date_iso} -> actual {selected_trace.completion_date_actual_iso} (target date blank)",
            "Geography": f"Region={selected_trace.region_key} | PSGC Expected={selected_trace.psgc_expected_region_key} | Mismatch={selected_trace.has_psgc_region_mismatch}",
            "Money & Label": f"Budget variance={selected_trace.budget_variance_pct:+.2f}% (kept in Silver with explicit audit flags)",
        },
        {
            "Pipeline stage": "3. AI Triage + 4-Trigger Review",
            "Dates": f"Predicted={selected_trace.triage_class} (Confidence {selected_trace.triage_confidence:.0%})",
            "Geography": f"Needs Human Review={selected_trace.needs_human_review}",
            "Money & Label": f"Triggers: {', '.join(selected_trace.escalation_reasons) or 'None (Auto-approved)'}",
        },
    ]

    mo.vstack(
        [
            mo.md(
                f"### Interactive contract tracer: `{selected_trace.contract_id}`\n"
                f"**Why this row matters:** {selected_trace.role_label}\n\n"
                f"**Project title:** *\"{selected_trace.project_description}\"*"
            ),
            trace_selector,
            mo.ui.table(trace_rows_tbl, selection=None),
        ]
    )
    return


@app.cell(hide_code=True)
def _(eda, html, mo):
    ch3_cd = eda.cost_distribution
    ch3_bv = eda.budget_variance

    # Chart 3: Bimodal cost histogram
    max_cost_cnt = max((item.count for item in ch3_cd.buckets), default=1)
    cost_bars = []
    for c_idx, c_bucket in enumerate(ch3_cd.buckets):
        c_bw = max(6, int((c_bucket.count / max_cost_cnt) * 320))
        c_by = 14 + c_idx * 30
        is_peak = c_bucket.label in {"25M-50M", "75M-100M"}
        c_fill = "#1B5E9E" if is_peak else "#64748B"
        cost_bars.append(
            f'<text x="0" y="{c_by + 14}" font-size="11.5" font-weight="600" fill="#14171A" font-family="ui-monospace, monospace">{html.escape(c_bucket.label)}</text>'
            f'<rect x="92" y="{c_by}" width="{c_bw}" height="19" rx="3" fill="{c_fill}" opacity="0.9"/>'
            f'<text x="{100 + c_bw}" y="{c_by + 14}" font-size="11.5" fill="#14171A" font-family="ui-monospace, monospace">{c_bucket.count:,} ({c_bucket.pct:.1f}%) | PHP {c_bucket.spend_php_b:.2f}B</text>'
        )

    cost_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 3a chart: Bimodal contract sizes peak at PHP 25M-50M and PHP 75M-100M
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Nearly 39% of all national spending (PHP 211.11B across 2,295 contracts) sits inside the PHP 75M-100M bracket just below the PHP 100M threshold.
      </div>
      <svg viewBox="0 0 700 {20 + len(ch3_cd.buckets) * 30}" width="100%" role="img" aria-label="Horizontal bar chart of contract cost distribution showing two peaks at 25M-50M and 75M-100M PHP">
        {''.join(cost_bars)}
      </svg>
    </div>
    """
    )

    # Chart 4: Budget variance vs legal ABC
    max_bv_cnt = max((item.count for item in ch3_bv.buckets), default=1)
    bv_bars = []
    for b_idx, bv_bucket in enumerate(ch3_bv.buckets):
        bv_bw = max(6, int((bv_bucket.count / max_bv_cnt) * 300))
        bv_by = 14 + b_idx * 30
        if bv_bucket.label.startswith("Over ABC"):
            b_fill = "#991B1B"
        elif bv_bucket.label.startswith("-0.5%"):
            b_fill = "#1B5E9E"
        else:
            b_fill = "#0F766E"
        bv_bars.append(
            f'<text x="0" y="{bv_by + 14}" font-size="11.5" font-weight="600" fill="#14171A" font-family="system-ui, sans-serif">{html.escape(bv_bucket.label)}</text>'
            f'<rect x="172" y="{bv_by}" width="{bv_bw}" height="19" rx="3" fill="{b_fill}" opacity="0.9"/>'
            f'<text x="{180 + bv_bw}" y="{bv_by + 14}" font-size="11.5" fill="#14171A" font-family="ui-monospace, monospace">{bv_bucket.count:,} ({bv_bucket.pct:.1f}%) | PHP {bv_bucket.spend_php_b:.2f}B</text>'
        )

    bv_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 3b chart: 62.7% of contracts land within -0.5% to 0% of the legal ABC ceiling
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Red bars isolate all {ch3_bv.over_abc_total_count} strict over-ABC contracts ({ch3_bv.over_abc_rounding_only_count} near-zero centavo overages + 145 up to +1% + 116 strictly above +1%).
      </div>
      <svg viewBox="0 0 720 {20 + len(ch3_bv.buckets) * 30}" width="100%" role="img" aria-label="Horizontal bar chart of budget variance relative to legal ABC ceiling">
        {''.join(bv_bars)}
      </svg>
    </div>
    """
    )

    ch3_md = mo.md(
        f"""
    ---

    ## Chapter 3: Follow the money, the legal ABC ceiling, and 109 multi-component packages

    Comparing robust statistics against the simple average shows how right-skewed public spending is without deleting a single outlier:
    - **Median (exact middle contract):** `PHP {ch3_cd.median_php_m:.2f}M` (Q25 `PHP {ch3_cd.q25_php_m:.2f}M`, Q75 `PHP {ch3_cd.q75_php_m:.2f}M`, IQR `PHP {ch3_cd.iqr_php_m:.2f}M`, MAD `PHP {ch3_cd.mad_php_m:.2f}M`).
    - **Mean (average):** `PHP {ch3_cd.mean_php_m:.2f}M` (SD `PHP {ch3_cd.sd_php_m:.2f}M`), pulled up by large contracts (`P95 = PHP {ch3_cd.p95_php_m:.2f}M`, max `PHP {ch3_cd.max_php_m:.2f}M`).
    - **5% Trimmed Mean:** `PHP {ch3_cd.trimmed_mean_5pct_php_m:.2f}M` (removing the top and bottom 5% moves the mean `PHP {ch3_cd.mean_php_m - ch3_cd.trimmed_mean_5pct_php_m:.2f}M` closer to the median).

    ### Reading the legal ABC ceiling honestly
    Under **RA 9184 Section 31** (carried into **RA 12009**), the **Approved Budget for the Contract (`ABC`)** is the strict legal maximum bid price. Across all `{ch3_bv.count:,}` rows:
    - **Median variance is `{ch3_bv.median_pct:.2f}%`**, and **`{ch3_bv.exact_equal_abc_count:,}` contracts (`{100.0 * ch3_bv.exact_equal_abc_count / ch3_bv.count:.2f}%`)** match `ABC` to the exact centavo.
    - **Inside the `{ch3_bv.over_abc_total_count}` over-ABC rows (`{ch3_bv.over_abc_pct:.2f}%`):** `{ch3_bv.over_abc_rounding_only_count}` exceed `ABC` by less than `0.005%` (rounding to `0.00%`), `145` sit between `0.005%` and `+1%`, and **`116` exceed `ABC` by more than `+1%`** (`PHP 6.07B`, topped by `22JA0038` at `+7.72%`, `22JA0040` at `+4.48%`, and `23I00087` at `+3.26%`).
    - **Why the lowest row reads `{ch3_bv.min_pct:.2f}%` (`{ch3_bv.multi_component_contract_ids}` multi-component contracts):** Contract `23FA0034` (Albay, Region V) splits one parent `ABC` (`PHP 118.74M`) across three sub-project rows (`PHP 2.94M`, `PHP 19.30M`, and `PHP 96.50M`) that sum to the exact `PHP 118.74M` parent `ABC`. Deep negative variance reflects package splitting, not a 97% discount.
    """
    )

    ch3_limit = mo.callout(
        mo.md(
            "**What this data cannot prove:** Bids landing at or slightly above `ABC` are objective procurement audit signals (which can stem from clerical typos, rounding, or post-award variation orders), not legal findings of overpricing."
        ),
        kind="warn",
    )

    mo.vstack([ch3_md, cost_svg, bv_svg, ch3_limit])
    return


@app.cell(hide_code=True)
def _(eda, html, mo):
    ch4_sv = eda.schedule_variance
    max_sv_cnt = max((item.count for item in ch4_sv.buckets), default=1)
    sv_bars = []
    for s_idx, sv_bucket in enumerate(ch4_sv.buckets):
        sw = max(4, int((sv_bucket.count / max_sv_cnt) * 320))
        sy = 14 + s_idx * 29
        if sv_bucket.label.startswith("Late (> 180"):
            s_fill = "#991B1B"
        elif sv_bucket.label.startswith("Late"):
            s_fill = "#D97706"
        elif sv_bucket.label.startswith("Early"):
            s_fill = "#0F766E"
        else:
            s_fill = "#64748B"
        sv_bars.append(
            f'<text x="0" y="{sy + 14}" font-size="11.5" font-weight="600" fill="#14171A" font-family="system-ui, sans-serif">{html.escape(sv_bucket.label)}</text>'
            f'<rect x="148" y="{sy}" width="{sw}" height="18" rx="3" fill="{s_fill}" opacity="0.9"/>'
            f'<text x="{156 + sw}" y="{sy + 14}" font-size="11.5" fill="#14171A" font-family="ui-monospace, monospace">{sv_bucket.count:,} ({sv_bucket.pct:.1f}%) | PHP {sv_bucket.spend_php_b:.2f}B</text>'
        )

    sv_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 4 chart: 55.7% of dated contracts finished late, including 291 delayed over 6 months
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Median schedule variance is +{ch4_sv.median_days:.0f} day (late), while the mean reads {ch4_sv.mean_days:.1f} days (early) because 2,531 contracts finished more than 30 days ahead of schedule.
      </div>
      <svg viewBox="0 0 720 {20 + len(ch4_sv.buckets) * 29}" width="100%" role="img" aria-label="Horizontal bar chart of schedule variance buckets across 9,855 contracts">
        {''.join(sv_bars)}
      </svg>
    </div>
    """
    )

    delayed_tbl = [
        {
            "Contract ID": e.contract_id,
            "Region": e.region_key,
            "Province": e.province,
            "Delay (days)": f"+{e.schedule_variance_days:,}",
            "Cost (PHP M)": f"{e.contract_cost_php_m:.2f}",
            "Description": e.description[:72],
        }
        for e in ch4_sv.most_delayed_examples
    ]

    ch4_md = mo.md(
        f"""
    ---

    ## Chapter 4: Follow the clock (`{ch4_sv.late_count:,}` late completions, up to 4.5 years behind schedule)

    Out of `{ch4_sv.dated_count:,}` contracts with an original target completion date (`{ch4_sv.missing_target_date_count}` missing target dates), **`{ch4_sv.late_count:,}` (`{ch4_sv.late_pct:.2f}%`) finished late**, **`{ch4_sv.early_count:,}` finished early**, and **`{ch4_sv.on_time_count}` finished on the exact target day**.

    Most delays (`4,572` contracts, `46.39%`) fall within `1` to `30` days. However, `620` contracts took `31` to `180` extra days, and **`291` contracts worth `PHP 12.44B` ran more than 6 months (`> 180` days) late**. All four longest delays in the entire ledger (`18EB0118` at `+1,628` days, plus `18EB0112`, `18EB0114`, and `18EB0117`) started on `2018-04-20` in Occidental Mindoro (`Region IV-B`).
    """
    )

    ch4_limit = mo.callout(
        mo.md(
            "**What this data cannot prove:** Public contract dates do not record the cause of delay (such as typhoon suspensions, right-of-way disputes, pandemic shutdowns, or contractor capacity)."
        ),
        kind="warn",
    )

    mo.vstack(
        [
            ch4_md,
            sv_svg,
            mo.md("**Five longest recorded schedule delays:**"),
            mo.ui.table(delayed_tbl, selection=None),
            ch4_limit,
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo, regional_rows):
    region_choices = [row[0] for row in regional_rows]
    region_picker = mo.ui.dropdown(
        options=region_choices,
        value=region_choices[0],
        label="Inspect a Philippine region's top contracts:",
    )
    return (region_picker,)


@app.cell(hide_code=True)
def _(db_path, duckdb, eda, html, mo, region_picker, regional_rows):
    # Chart 6: Top 10 regions by spend
    top10_reg = regional_rows[:10]
    max_reg_b = top10_reg[0][2] if top10_reg else 1.0
    reg_bars = []
    for reg_idx, (reg_name, proj_cnt, cost_b, share_pct, _psgc_cnt) in enumerate(top10_reg):
        reg_bar_w = int((cost_b / max_reg_b) * 340)
        reg_y = 14 + reg_idx * 28
        color = "#1B5E9E" if reg_name == region_picker.value else "#0F766E"
        reg_bars.append(
            f'<text x="0" y="{reg_y + 13}" font-size="11.5" font-weight="600" fill="#14171A" font-family="system-ui, sans-serif">{html.escape(reg_name)}</text>'
            f'<rect x="110" y="{reg_y}" width="{reg_bar_w}" height="17" rx="3" fill="{color}" opacity="0.9"/>'
            f'<text x="{118 + reg_bar_w}" y="{reg_y + 13}" font-size="11" fill="#14171A" font-family="ui-monospace, monospace">PHP {cost_b:.2f}B ({share_pct:.1f}% | {proj_cnt:,})</text>'
        )

    regional_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 5a chart: Region III (Central Luzon) leads national spend at PHP {top10_reg[0][2]:.2f}B ({top10_reg[0][3]:.1f}%)
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Selected region ({html.escape(region_picker.value)}) appears in blue. Top 3 regions (Region III, NCR, Region V) account for 36.6% of all flood-control funds.
      </div>
      <svg viewBox="0 0 720 {20 + len(top10_reg) * 28}" width="100%" role="img" aria-label="Horizontal bar chart of top 10 Philippine regions by flood-control contract spend">
        {''.join(reg_bars)}
      </svg>
    </div>
    """
    )

    # Chart 7: Simpson's Paradox - National HHI vs Local Province HHI
    local_rows = eda.local_hhi_top_provinces[:10]
    max_hhi = 3400.0
    x_1500 = 190 + (1500.0 / max_hhi) * 330
    x_2500 = 190 + (2500.0 / max_hhi) * 330
    hhi_bars = []
    for h_idx, h_row in enumerate(local_rows):
        hw = max(6, int((h_row.local_hhi / max_hhi) * 330))
        hy = 24 + h_idx * 28
        h_fill = "#991B1B" if h_row.local_hhi >= 2500 else "#D97706"
        h_label = f"{h_row.province} ({h_row.region_key})"
        hhi_bars.append(
            f'<text x="0" y="{hy + 13}" font-size="11" font-weight="600" fill="#14171A" font-family="system-ui, sans-serif">{html.escape(h_label[:26])}</text>'
            f'<rect x="190" y="{hy}" width="{hw}" height="17" rx="3" fill="{h_fill}" opacity="0.88"/>'
            f'<text x="{198 + hw}" y="{hy + 13}" font-size="11" fill="#14171A" font-family="ui-monospace, monospace">{h_row.local_hhi:,.1f} (top1 {h_row.top_contractor_share_pct:.1f}% | {h_row.project_count})</text>'
        )

    hhi_svg_h = 34 + len(local_rows) * 28
    hhi_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 5b chart: National HHI ({eda.national_hhi:.2f}) hides 4 highly concentrated local markets (&gt;= 2,500)
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Top 10 provinces/cities with at least {eda.local_hhi_min_projects} contracts. Dashed lines mark DOJ/FTC moderate (1,500) and high (2,500) concentration thresholds.
      </div>
      <svg viewBox="0 0 740 {hhi_svg_h}" width="100%" role="img" aria-label="Horizontal bar chart comparing local provincial contractor HHI scores against 1500 and 2500 thresholds">
        <line x1="{x_1500:.1f}" y1="14" x2="{x_1500:.1f}" y2="{hhi_svg_h - 6}" stroke="#92400E" stroke-dasharray="4 3" stroke-width="1"/>
        <line x1="{x_2500:.1f}" y1="14" x2="{x_2500:.1f}" y2="{hhi_svg_h - 6}" stroke="#991B1B" stroke-dasharray="4 3" stroke-width="1"/>
        <text x="{x_1500:.1f}" y="11" text-anchor="middle" font-size="9.5" fill="#92400E" font-family="ui-monospace, monospace">1,500</text>
        <text x="{x_2500:.1f}" y="11" text-anchor="middle" font-size="9.5" fill="#991B1B" font-family="ui-monospace, monospace">2,500</text>
        {''.join(hhi_bars)}
      </svg>
    </div>
    """
    )

    con_reg = duckdb.connect(str(db_path), read_only=True)
    reg_sample_rows = con_reg.execute(
        """
        SELECT
            contract_id,
            province_reported,
            infra_year,
            ROUND(contract_cost_php / 1e6, 2),
            ROUND(budget_variance_pct, 2),
            has_psgc_region_mismatch,
            LEFT(project_description, 70)
        FROM silver_flood_projects
        WHERE region_key = ?
        ORDER BY contract_cost_php DESC
        LIMIT 5
        """,
        [region_picker.value],
    ).fetchall()
    con_reg.close()

    reg_sample_dicts = [
        {
            "Contract ID": r[0],
            "Province": r[1],
            "Year": r[2],
            "Cost (PHP M)": r[3],
            "vs ABC (%)": r[4],
            "PSGC Flag": "Mismatch" if r[5] else "OK",
            "Description": r[6],
        }
        for r in reg_sample_rows
    ]

    jv_table = [
        {
            "Contractor type": j.group,
            "Contracts": f"{j.project_count:,}",
            "Total spend (PHP B)": f"{j.spend_php_b:.2f} ({j.spend_share_pct:.1f}%)",
            "Median cost (PHP M)": f"{j.median_cost_php_m:.2f}",
            "Mean cost (PHP M)": f"{j.mean_cost_php_m:.2f}",
            "Over ABC rate": f"{j.over_abc_pct:.2f}%",
        }
        for j in eda.joint_ventures
    ]

    coord = eda.coordinates
    top_pin = coord.top_shared_points[0] if coord.top_shared_points else None
    pin_note = (
        f"Up to `{top_pin.project_count}` contracts share one exact site pin (`{top_pin.latitude}, {top_pin.longitude}` in {top_pin.sample_province})."
        if top_pin
        else ""
    )

    ch5_md = mo.md(
        f"""
    ---

    ## Chapter 5: Who builds it, and where? (National competition vs local concentration)

    At the national level, the **Herfindahl-Hirschman Index (`HHI = {eda.national_hhi:.2f}`)** looks highly competitive (below `1,500`; the top firm holds just `1.51%`). Zooming into provinces with at least `{eda.local_hhi_min_projects}` contracts reveals **Simpson's Paradox**:
    - **Four provinces/cities exceed `2,500` (highly concentrated):** `MUNTINLUPA CITY` (`3,055.6`), `APAYAO` (`2,834.0`), `IFUGAO` (`2,570.1`), and `LAS PIÑAS CITY` (`2,530.8`), where one firm holds `46.2%` to `52.5%` of local spend.
    - **Large moderately concentrated markets (`1,500-2,499`):** `ABRA` (`2,399.6` across `105` projects worth `PHP 7.65B` and only `12` unique contractors) and `BUKIDNON` (`1,939.2` across `110` projects worth `PHP 7.70B`).
    - **Joint ventures vs solo contractors:** Joint ventures win contracts **60% larger at the median** (`PHP 77.16M` vs `PHP 48.25M`) and represent `19.34%` of national funding (`PHP 105.93B`).
    - **Coordinate sanity check:** `{coord.in_ph_bounding_box_count:,}` of `{coord.total_rows:,}` rows (`100%`) fall inside the Philippines bounding box (`lat` `{coord.min_lat:.2f}` to `{coord.max_lat:.2f} N`, `lon` `{coord.min_lon:.2f}` to `{coord.max_lon:.2f} E`), with `0` null-island errors. {pin_note}
    """
    )

    ch5_limit = mo.callout(
        mo.md(
            "**What this data cannot prove:** High local HHI in mountainous or island provinces (like Apayao, Ifugao, or Abra) can reflect a small pool of licensed contractors able to move heavy equipment locally, not proof of bid rigging."
        ),
        kind="warn",
    )

    mo.vstack(
        [
            ch5_md,
            hhi_svg,
            mo.ui.table(jv_table, selection=None),
            regional_svg,
            region_picker,
            mo.md(f"**Top 5 largest contracts in {region_picker.value}:**"),
            mo.ui.table(reg_sample_dicts, selection=None),
            ch5_limit,
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    sim_desc = mo.ui.text(
        value="Construction of Flood Mitigation Structure with Desilting along Bulacao River, Cebu City",
        label="Project description",
        full_width=True,
    )
    sim_abc = mo.ui.slider(
        start=10,
        stop=200,
        step=5,
        value=95,
        label="Approved Budget ceiling - ABC (PHP Millions)",
    )
    sim_cost = mo.ui.slider(
        start=10,
        stop=200,
        step=5,
        value=102,
        label="Awarded Contract Cost (PHP Millions)",
    )
    sim_psgc = mo.ui.checkbox(value=False, label="Simulate PSA PSGC province-region mismatch")
    return sim_abc, sim_cost, sim_desc, sim_psgc


@app.cell(hide_code=True)
def _(
    TriageInput,
    eda,
    eval_baseline,
    html,
    mo,
    rainfall_rows,
    sim_abc,
    sim_cost,
    sim_desc,
    sim_psgc,
    triage_project,
):
    # Chart 8: 8-Hub Rainfall vs Spend scatter
    min_rain, max_rain = 2000.0, 3900.0
    max_spend = 105.0
    scatter_dots = []
    for reg_key, _yrs, avg_mm, avg_heavy, spend_b in rainfall_rows:
        dot_cx = 75 + ((avg_mm - min_rain) / (max_rain - min_rain)) * 560
        dot_cy = 245 - (spend_b / max_spend) * 200
        radius = max(7, min(18, avg_heavy * 2.2))
        dot_color = "#991B1B" if reg_key in {"Region XI", "Region III"} else "#0F766E"
        label_dy = -radius - 6 if reg_key != "Region IV-A" else radius + 13
        scatter_dots.append(
            f'<circle cx="{dot_cx:.1f}" cy="{dot_cy:.1f}" r="{radius:.1f}" fill="{dot_color}" opacity="0.82" stroke="#FFFFFF" stroke-width="1.5"/>'
            f'<text x="{dot_cx:.1f}" y="{dot_cy + label_dy:.1f}" text-anchor="middle" font-size="11" font-weight="600" fill="#14171A" font-family="system-ui, sans-serif">{html.escape(reg_key)} (PHP {spend_b:.1f}B)</text>'
        )

    rainfall_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 6a chart: Wettest weather hub (Region XI, 3,666 mm/yr) received ~5x less funding than Region III
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        2021-2024 average annual rainfall (x-axis) vs total flood-control spend (y-axis) across 8 Open-Meteo hubs. Bubble size encodes PAGASA heavy-rain days (&gt;= 50 mm).
      </div>
      <svg viewBox="0 0 700 290" width="100%" role="img" aria-label="Scatter plot comparing annual regional rainfall against flood-control spending across 8 Philippine weather hubs">
        <line x1="75" y1="245" x2="645" y2="245" stroke="#94A3B8" stroke-width="1"/>
        <line x1="75" y1="35" x2="75" y2="245" stroke="#94A3B8" stroke-width="1"/>
        <text x="360" y="279" text-anchor="middle" font-size="11.5" fill="#4F565E" font-family="system-ui, sans-serif">Average Annual Rainfall (mm, 2021-2024)</text>
        <text x="22" y="140" text-anchor="middle" font-size="11.5" fill="#4F565E" font-family="system-ui, sans-serif" transform="rotate(-90 22 140)">Spend (PHP B)</text>
        <text x="75" y="261" font-size="10.5" fill="#4F565E" font-family="ui-monospace, monospace">2,000 mm</text>
        <text x="355" y="261" text-anchor="middle" font-size="10.5" fill="#4F565E" font-family="ui-monospace, monospace">2,950 mm</text>
        <text x="635" y="261" text-anchor="end" font-size="10.5" fill="#4F565E" font-family="ui-monospace, monospace">3,900 mm</text>
        <text x="68" y="248" text-anchor="end" font-size="10.5" fill="#4F565E" font-family="ui-monospace, monospace">0B</text>
        <text x="68" y="148" text-anchor="end" font-size="10.5" fill="#4F565E" font-family="ui-monospace, monospace">50B</text>
        <text x="68" y="52" text-anchor="end" font-size="10.5" fill="#4F565E" font-family="ui-monospace, monospace">100B</text>
        {''.join(scatter_dots)}
      </svg>
    </div>
    """
    )

    # Chart 9: Full-ledger AI triage classes across all 9,855 contracts
    flt = eda.full_ledger_triage
    max_cls_cnt = max((c.project_count for c in flt.classes), default=1)
    cls_bars = []
    for t_idx, c_row in enumerate(flt.classes):
        tw = max(6, int((c_row.project_count / max_cls_cnt) * 310))
        ty = 14 + t_idx * 29
        t_fill = "#D97706" if c_row.predicted_class == "multi_scope_unclear" else "#1B5E9E"
        cls_bars.append(
            f'<text x="0" y="{ty + 14}" font-size="11.5" font-weight="600" fill="#14171A" font-family="ui-monospace, monospace">{html.escape(c_row.predicted_class)}</text>'
            f'<rect x="172" y="{ty}" width="{tw}" height="18" rx="3" fill="{t_fill}" opacity="0.9"/>'
            f'<text x="{180 + tw}" y="{ty + 14}" font-size="11.5" fill="#14171A" font-family="ui-monospace, monospace">{c_row.project_count:,} ({c_row.project_share_pct:.1f}%) | PHP {c_row.spend_php_b:.2f}B</text>'
        )

    triage_svg = mo.Html(
        f"""
    <div style="background:#FFFFFF;border:1px solid #E4E2DC;border-radius:8px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#14171A;margin-bottom:4px;">
        Chapter 6b chart: Full-ledger AI triage across all {flt.total_projects:,} contracts ({flt.escalated_pct:.1f}% escalate safely)
      </div>
      <div style="font-size:12px;color:#4F565E;margin-bottom:10px;">
        Amber bar shows 5,781 contracts whose raw titles omit a concrete physical structure and route safely to human review instead of guessing.
      </div>
      <svg viewBox="0 0 720 {20 + len(flt.classes) * 29}" width="100%" role="img" aria-label="Horizontal bar chart of full-ledger 6-class AI triage predictions across all 9,855 contracts">
        {''.join(cls_bars)}
      </svg>
    </div>
    """
    )

    live_res = triage_project(
        TriageInput(
            project_description=sim_desc.value,
            type_of_work="Construction of Flood Mitigation Structure",
            abc_php=float(sim_abc.value) * 1_000_000,
            contract_cost_php=float(sim_cost.value) * 1_000_000,
            has_psgc_region_mismatch=bool(sim_psgc.value),
        ),
        provider="offline",
    )

    ch6_md = mo.md(
        f"""
    ---

    ## Chapter 6: Rainfall vs spend, and reading `{flt.generic_type_of_work_count:,}` generic titles safely

    ### Honest rainfall comparison
    Across 8 regional hubs (`2021-2024`), **Region XI (Davao)** recorded the highest average rain (`3,666 mm/yr`) with `PHP 20.53B` in flood-control spending, while **Region III (Central Luzon)** averaged `2,282 mm/yr` and received `PHP 97.30B`. Rainfall alone does not measure flood danger because flat, heavily populated river basins (like Pampanga and Bulacan in Region III) receive massive upstream runoff.

    ### Balanced eval (`28.67%` escalated) vs full real ledger (`{flt.escalated_pct:.2f}%` escalated)
    Because **`{flt.generic_type_of_work_count:,}` contracts (`{flt.generic_type_of_work_pct:.2f}%`)** carry the vague label `Construction of Flood Mitigation Structure`, our 6-class classifier is tested on `{eval_baseline['total_samples']}` hand-verified real rows (`{eval_baseline['macro_f1']:.4f}` Macro F1, `0` silent errors). Running it across all `{flt.total_projects:,}` real contracts tells the honest operational story:
    - **`{flt.auto_approved_count:,}` contracts (`{flt.auto_approved_pct:.2f}%`)** auto-approve into concrete structures (`1,392` floodwall/revetment, `1,235` drainage/pumping, `925` slope protection, `404` dike/levee, `118` dredging/desilting).
    - **`{flt.escalated_count:,}` contracts (`{flt.escalated_pct:.2f}%`)** escalate to human review across four triggers: low confidence `< 80%` (`5,781`), `cost_exceeds_abc` (`770`), high value `>= PHP 100M` (`599`), and `psgc_region_mismatch` (`60`).

    ### Try the 4-trigger classifier live
    """
    )

    verdict_kind = "warn" if live_res.needs_human_review else "success"
    verdict_text = (
        f"**Predicted structure:** `{live_res.predicted_class}` (Confidence: **{live_res.confidence:.0%}**)  \n"
        f"**Decision:** {'Escalate to human review' if live_res.needs_human_review else 'Auto-approved'}  \n"
        f"**Triggers fired:** `{', '.join(live_res.escalation_reasons) if live_res.escalation_reasons else 'None'}`  \n"
        f"**Why:** {live_res.rationale}"
    )

    closing_md = mo.md(
        """
    ---

    ### Reproduce locally in three commands

    ```bash
    uv run infrapulse build --enforce-sla
    uv run infrapulse export-bi
    uv run marimo run notebooks/01_flood_control_story.py
    ```
    """
    )

    ch6_limit = mo.callout(
        mo.md(
            "**What this data cannot prove:** Rainfall alone does not measure flood risk, and an automated text classifier cannot infer a missing physical structure without inspecting engineering plans or Bills of Quantities."
        ),
        kind="warn",
    )

    mo.vstack(
        [
            ch6_md,
            rainfall_svg,
            triage_svg,
            sim_desc,
            mo.hstack([sim_abc, sim_cost], widths="equal"),
            sim_psgc,
            mo.callout(mo.md(verdict_text), kind=verdict_kind),
            ch6_limit,
            closing_md,
        ]
    )
    return


if __name__ == "__main__":
    app.run()
