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
    app_title="InfraPulse PH: Philippine Flood-Control Data Story",
)


@app.cell(hide_code=True)
def _():
    import csv
    import html
    import json
    from pathlib import Path

    import duckdb
    import marimo as mo

    from infrapulse.triage import TriageInput, triage_project

    root_dir = Path(__file__).resolve().parent.parent
    db_path = root_dir / "data" / "warehouse" / "infrapulse.duckdb"
    raw_csv_path = root_dir / "data" / "raw" / "bettergov_flood_control.csv"
    eval_baseline_path = root_dir / "eval" / "baseline.json"
    return (
        TriageInput,
        csv,
        db_path,
        duckdb,
        eval_baseline_path,
        html,
        json,
        mo,
        raw_csv_path,
        triage_project,
    )


@app.cell(hide_code=True)
def _(db_path, duckdb, eval_baseline_path, json):
    con = duckdb.connect(str(db_path), read_only=True)

    totals_row = con.execute(
        """
        SELECT
            COUNT(*) AS project_count,
            ROUND(SUM(contract_cost_php) / 1e9, 2) AS total_cost_b,
            COUNT(DISTINCT contractor_clean) AS contractor_count,
            MIN(infra_year) AS min_year,
            MAX(infra_year) AS max_year,
            SUM(CASE WHEN contract_cost_php > abc_php THEN 1 ELSE 0 END) AS over_abc_count,
            SUM(CASE WHEN has_psgc_region_mismatch THEN 1 ELSE 0 END) AS psgc_mismatch_count,
            SUM(CASE WHEN has_missing_municipality THEN 1 ELSE 0 END) AS missing_muni_count
        FROM silver_flood_projects
        """
    ).fetchone()

    dq_total_findings = con.execute("SELECT COUNT(*) FROM dq_findings").fetchone()[0]
    quarantine_count = con.execute("SELECT COUNT(*) FROM quarantine_records").fetchone()[0]

    regional_rows = con.execute(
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

    work_type_rows = con.execute(
        """
        SELECT type_of_work, COUNT(*) AS cnt
        FROM silver_flood_projects
        GROUP BY type_of_work
        ORDER BY cnt DESC
        LIMIT 8
        """
    ).fetchall()

    contractor_rows = con.execute(
        """
        SELECT
            contractor_clean,
            project_count,
            ROUND(total_contract_cost_php / 1e9, 2) AS cost_b,
            ROUND(spend_share_pct, 2) AS share_pct,
            ROUND(cumulative_spend_pct, 2) AS cum_pct,
            ROUND(national_hhi, 2) AS hhi
        FROM v_kpi_contractor_concentration
        LIMIT 10
        """
    ).fetchall()

    rainfall_rows = con.execute(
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

    fanout_true = con.execute(
        """
        SELECT COUNT(*), ROUND(SUM(contract_cost_php) / 1e9, 2)
        FROM fact_flood_projects
        WHERE region_key = 'Region III' AND infra_year = 2024
        """
    ).fetchone()

    fanout_broken = con.execute(
        """
        SELECT COUNT(*), ROUND(SUM(p.contract_cost_php) / 1e9, 2)
        FROM fact_flood_projects p
        JOIN fact_weather_daily w
            ON p.region_key = w.region_key
            AND p.infra_year = EXTRACT(YEAR FROM w.weather_date)
        WHERE p.region_key = 'Region III' AND p.infra_year = 2024
        """
    ).fetchone()

    trace_silver_rows = con.execute(
        """
        SELECT
            contract_id,
            global_id,
            region_reported,
            region_key,
            province_reported,
            psgc_expected_region_key,
            has_psgc_region_mismatch,
            municipality_clean,
            abc_php,
            contract_cost_php,
            ROUND(budget_variance_pct, 2) AS variance_pct,
            CAST(start_date AS VARCHAR) AS start_date,
            CAST(completion_date_original AS VARCHAR) AS completion_original,
            CAST(completion_date_actual AS VARCHAR) AS completion_actual,
            type_of_work,
            project_description
        FROM silver_flood_projects
        WHERE contract_id IN ('24EE0036', '23I00087')
        ORDER BY contract_id
        """
    ).fetchall()

    con.close()

    eval_baseline = json.loads(eval_baseline_path.read_text(encoding="utf-8"))
    return (
        contractor_rows,
        dq_total_findings,
        eval_baseline,
        fanout_broken,
        fanout_true,
        quarantine_count,
        rainfall_rows,
        regional_rows,
        totals_row,
        trace_silver_rows,
        work_type_rows,
    )


@app.cell(hide_code=True)
def _(csv, raw_csv_path):
    raw_trace_map = {}
    if raw_csv_path.is_file():
        with raw_csv_path.open(newline="", encoding="utf-8") as raw_fh:
            for raw_item in csv.DictReader(raw_fh):
                cid = raw_item.get("ContractID", "")
                if cid in {"24EE0036", "23I00087"} and cid not in raw_trace_map:
                    raw_trace_map[cid] = {
                        "ContractID": cid,
                        "Region": raw_item.get("Region", ""),
                        "Province": raw_item.get("Province", ""),
                        "Municipality": raw_item.get("Municipality", ""),
                        "ABC": raw_item.get("ABC", ""),
                        "ContractCost": raw_item.get("ContractCost", ""),
                        "StartDate": raw_item.get("StartDate", ""),
                        "CompletionDateOriginal": raw_item.get("CompletionDateOriginal", ""),
                        "CompletionDateActual": raw_item.get("CompletionDateActual", ""),
                        "TypeofWork": raw_item.get("TypeofWork", ""),
                        "ProjectDescription": raw_item.get("ProjectDescription", ""),
                    }
    return (raw_trace_map,)


@app.cell(hide_code=True)
def _(dq_total_findings, mo, totals_row):
    project_count, total_cost_b, contractor_count, min_year, max_year, over_abc_count, psgc_mismatch_count, missing_muni_count = totals_row

    hero_md = mo.md(
        f"""
    # InfraPulse PH: Reading PHP {total_cost_b:.2f}B in Philippine Flood-Control Contracts

    **A plain-English exploratory data story built directly from real public data.**

    Every year, typhoons and monsoon rains flood Philippine cities and river basins. Between **{min_year}** and **{max_year}**, public records from the Department of Public Works and Highways (DPWH) list **{project_count:,} flood-control contracts** worth **PHP {total_cost_b:.2f} billion**.

    This notebook walks through four simple questions that anyone (no data-engineering or Philippine procurement background required) should ask before trusting a public infrastructure dashboard:

    1. **What is in the raw public files, and where do they break?**
    2. **How do we clean broken rows without hiding real public-finance red flags?**
    3. **What physical structures did taxpayers actually fund when 64.5% of rows share one generic label?**
    4. **Where did the money go, does one contractor control the budget, and does spending match rainfall?**
    """
    )

    kpi_strip = mo.hstack(
        [
            mo.stat(
                label="Awarded contract spend",
                value=f"PHP {total_cost_b:.2f}B",
                caption=f"{project_count:,} validated contracts ({min_year}-{max_year})",
            ),
            mo.stat(
                label="Unique contractors",
                value=f"{contractor_count:,}",
                caption="Normalized from raw DPWH strings",
            ),
            mo.stat(
                label="Non-blocking audit flags",
                value=f"{dq_total_findings:,}",
                caption=f"{over_abc_count} over ABC, {missing_muni_count} blank towns, {psgc_mismatch_count} map conflicts",
            ),
            mo.stat(
                label="Generic label share",
                value="64.5%",
                caption="6,352 contracts under one catch-all label",
            ),
        ],
        widths="equal",
        gap=1,
    )

    mo.vstack([hero_md, kpi_strip])
    return (project_count,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---

    ## Act 1: Setup (Three Public Datasets and Six Physical Structures)

    InfraPulse PH joins **three free, official public data sources** so spending, location, and weather can be checked against each other:

    | Dataset | What it is in plain English | Records | Why we need it |
    |---|---|---|---|
    | **BetterGov.PH DPWH CSV** (MIT License) | The government ledger of flood-control contracts: project name, budget ceiling, contract price, dates, contractor, and reported location. | `9,855` contracts | Shows how much money was awarded, to whom, and what work was described. |
    | **PSA PSGC Open API** (Official Philippine code) | The national address standard maintained by the Philippine Statistics Authority mapping every Region, Province, City/Municipality, and Barangay. | `17` regions, `81` provinces | Acts as the geographic truth check to catch typos and impossible province-region pairs. |
    | **Open-Meteo Historical Archive** (CC BY 4.0) | Daily weather station and satellite rainfall records (2021 to 2024) across 8 major Philippine regional hubs. | `11,688` daily rows | Tests whether flood-control budgets line up with annual rainfall and heavy-rain days (`>= 50 mm`, PAGASA's Yellow Weather Advisory mark). |

    ### What physical structures do flood-control contracts actually build?

    Public contract titles use civil-engineering terms that sound technical until you picture what each one does during a typhoon:

    - **Revetment:** A heavy armor layer of boulders, wire stone baskets (gabions), or concrete laid along a riverbank slope so rushing water does not eat away the soil.
    - **Floodwall:** A tall vertical concrete wall along a river or coast, used in crowded cities where wide earthen embankments do not fit.
    - **Dike (Levee):** A raised hill of packed soil and clay built beside a river to keep high water inside the river channel.
    - **Pumping station and drainage:** Giant electric pumps, floodgates, and underground canals that lift trapped city rainwater up and over a floodwall when the river outside is already higher than the streets.
    - **Slope protection:** Concrete facing, riprap stone, or deep anchoring placed on steep banks and roadsides so heavy rain does not trigger landslides.
    - **Dredging / desilting:** Scooping mud, sand, and trash out of a shallow riverbed so the river can hold more water before overflowing.
    """)


@app.cell(hide_code=True)
def _(html, mo, project_count, work_type_rows):
    bars_svg = []
    max_cnt = work_type_rows[0][1] if work_type_rows else 1
    for wt_idx, (label, cnt) in enumerate(work_type_rows):
        pct = (cnt / project_count) * 100
        wt_bar_w = int((cnt / max_cnt) * 320)
        wt_y = 18 + wt_idx * 34
        fill_color = "#C2410C" if wt_idx == 0 else "#1D4ED8"
        short_label = label if len(label) <= 44 else label[:41] + "..."
        bars_svg.append(
            f'<text x="0" y="{wt_y + 14}" font-size="11.5" fill="#1C1917" font-family="system-ui, sans-serif">{html.escape(short_label)}</text>'
            f'<rect x="295" y="{wt_y}" width="{wt_bar_w}" height="20" rx="3" fill="{fill_color}" opacity="0.9"/>'
            f'<text x="{303 + wt_bar_w}" y="{wt_y + 14}" font-size="11.5" font-weight="600" fill="#1C1917" font-family="ui-monospace, monospace">{cnt:,} ({pct:.1f}%)</text>'
        )

    work_type_chart = mo.Html(
        f"""
    <div style="background:#F8F7F4;border:1px solid #E5E0D8;border-radius:10px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#1C1917;margin-bottom:4px;">
        Raw DPWH TypeofWork distribution: 64.5% collapse into one generic catch-all label
      </div>
      <div style="font-size:12px;color:#57534E;margin-bottom:12px;">
        Top 8 raw labels across {project_count:,} contracts. Orange bar marks the vague catch-all label that hides physical structure type.
      </div>
      <svg viewBox="0 0 740 {28 + len(work_type_rows) * 34}" width="100%" role="img" aria-label="Horizontal bar chart of raw DPWH TypeofWork labels showing 6,352 rows under Construction of Flood Mitigation Structure">
        {''.join(bars_svg)}
      </svg>
    </div>
    """
    )

    conflict_intro = mo.md(
        """
    ---

    ## Act 2: Conflict (Four Ways the Raw Spreadsheet Breaks Naive Analysis)

    If an analyst loads the raw BetterGov CSV directly into Excel or a BI tool and builds charts right away, four hidden defects distort the numbers:

    1. **Three conflicting date formats inside the exact same row:** Look at real contract `24EE0036` below. Its start date is US slash format (`05/20/2024`), its original target completion date is a 13-digit computer timestamp in milliseconds (`1734652800000`), and its actual completion date is ISO text (`2024-12-11`). Plain spreadsheet subtraction fails immediately.
    2. **Impossible geography (60 contracts):** In `24EE0036`, the project title places construction in **Roxas, Palawan** (which is in Region IV-B). Yet the spreadsheet lists Province = **`ISABELA`** and Municipality = **`ROXAS (ISABELA)`** because there is another town named Roxas hundreds of kilometers north in Isabela (Region II). Without checking against official PSA PSGC codes, Isabela gets falsely credited for Palawan's flood-control budget.
    3. **Contracts awarded above the legal budget ceiling (770 contracts):** Under Philippine procurement law (**RA 9184 Section 31**, carried forward in **RA 12009**), the **Approved Budget for the Contract (ABC)** is the strict legal maximum price a bid may reach; any bid above the ABC must be disqualified. Seeing 770 contracts where `ContractCost > ABC` (such as `23I00087` at `+3.26%` over ceiling) is an objective audit signal that could indicate clerical typos, post-award contract variations, or reporting errors.
    4. **The 64.5% generic label wall (6,352 contracts):** Nearly two-thirds of all rows carry the same vague `TypeofWork` label (`Construction of Flood Mitigation Structure`). You cannot tell how much funding built pumping stations versus revetments or dredging without reading the free-text `ProjectDescription`.
    """
    )

    mo.vstack([conflict_intro, work_type_chart])


@app.cell(hide_code=True)
def _(mo):
    trace_selector = mo.ui.dropdown(
        options={
            "24EE0036 (Roxas Palawan vs Isabela PSGC bug + 3 date formats)": "24EE0036",
            "23I00087 (PHP 110.97M high-value + 3.26% over legal ABC ceiling)": "23I00087",
        },
        value="24EE0036 (Roxas Palawan vs Isabela PSGC bug + 3 date formats)",
        label="Pick a real DPWH contract to trace end-to-end:",
    )
    return (trace_selector,)


@app.cell(hide_code=True)
def _(
    TriageInput,
    mo,
    raw_trace_map,
    trace_selector,
    trace_silver_rows,
    triage_project,
):
    selected_cid = trace_selector.value
    silver_map = {row[0]: row for row in trace_silver_rows}
    s_row = silver_map[selected_cid]
    raw_row = raw_trace_map.get(selected_cid, {})

    triage_out = triage_project(
        TriageInput(
            project_description=s_row[15],
            type_of_work=s_row[14],
            abc_php=float(s_row[8]),
            contract_cost_php=float(s_row[9]),
            has_psgc_region_mismatch=bool(s_row[6]),
        ),
        provider="offline",
    )

    comparison_rows = [
        {
            "Stage": "1. Raw CSV (BetterGov)",
            "Dates": f"Start={raw_row.get('StartDate', 'n/a')} | Orig={raw_row.get('CompletionDateOriginal', 'n/a')} | Actual={raw_row.get('CompletionDateActual', 'n/a')}",
            "Geography": f"Region={raw_row.get('Region', s_row[2])} | Province={raw_row.get('Province', s_row[4])} | Town={raw_row.get('Municipality', s_row[7])}",
            "Money & Label": f"ABC=PHP {float(s_row[8]):,.2f} | Cost=PHP {float(s_row[9]):,.2f} | Label={s_row[14]}",
        },
        {
            "Stage": "2. Silver Warehouse (Cleaned + Audited)",
            "Dates": f"Start={s_row[11]} | Orig={s_row[12]} | Actual={s_row[13]} (all ISO dates)",
            "Geography": f"Reported={s_row[3]} | PSGC Expected={s_row[5]} | Mismatch Flag={s_row[6]}",
            "Money & Label": f"Variance={s_row[10]:+.2f}% | Kept in Silver (not dropped) so auditors can inspect",
        },
        {
            "Stage": "3. AI Triage + 4-Trigger Human Review",
            "Dates": f"Predicted Class={triage_out.predicted_class} (Confidence {triage_out.confidence:.0%})",
            "Geography": f"Needs Human Review={triage_out.needs_human_review}",
            "Money & Label": f"Escalation Triggers={', '.join(triage_out.escalation_reasons) or 'None (Auto-approved)'}",
        },
    ]

    trace_header = mo.md(
        f"""
    ---

    ## Act 3: Rising Action (Tracing One Real Contract End-to-End)

    Abstract words like **Bronze**, **Silver**, **DQ Gate**, and **Human-in-the-Loop** become concrete when you watch a single real contract pass through every step.

    **Project description (`{selected_cid}`):** *"{s_row[15]}"*
    """
    )

    mo.vstack([trace_header, trace_selector, mo.ui.table(comparison_rows, selection=None)])


@app.cell(hide_code=True)
def _(fanout_broken, fanout_true, mo, quarantine_count):
    true_rows, true_b = fanout_true
    broken_rows, broken_b = fanout_broken
    multiplier = round(broken_b / true_b)

    dq_and_fanout_md = mo.md(
        f"""
    ### Why split Blocking Quarantine from Non-Blocking Hygiene Flags?

    Not every data problem deserves to be deleted:

    - **Blocking defects -> `quarantine_projects` (currently `{quarantine_count}` rows on the live snapshot):** Missing IDs, duplicate `GlobalID`, zero/negative money, or an actual completion date earlier than the start date mathematically break totals. Those rows stop at the DQ gate and save their raw JSON copy into quarantine for engineers to debug.
    - **Hygiene audit signals -> `silver_flood_projects` + `dq_findings` (`1,496` rows):** Cost-over-ABC (`770`), blank municipalities (`666`), and PSGC region mismatches (`60`) are **real public-sector findings**. Throwing them away would silently hide the exact anomalies journalists, auditors, and citizens want to see.

    ### Why a Star Schema instead of One Big Table? (The {multiplier}x Fan-Out Trap)

    Why does InfraPulse PH store projects in `fact_flood_projects` (1 row per contract) and daily rain in `fact_weather_daily` (1 row per region per day), instead of merging everything into one giant flat spreadsheet?

    Look at what happens on real **Region III (2024)** data if you naively join contracts straight to daily weather rows before summarizing rainfall by year:

    | Query approach (Region III, 2024) | Rows produced | Reported flood-control spend | Verdict |
    |---|---|---|---|
    | **Star Schema (True Grain):** Sum `fact_flood_projects` first, then join annual rainfall | `{true_rows:,}` rows | **PHP {true_b:,.2f} billion** | Exact real taxpayer spend |
    | **Naive One Big Table Join:** Join contracts directly to 366 daily weather rows (2024 leap year) | `{broken_rows:,}` rows | **PHP {broken_b:,.2f} billion (PHP {broken_b / 1000:.2f} TRILLION)** | **Inflated {multiplier}x by silent double-counting** |
    """
    )

    mo.callout(dq_and_fanout_md, kind="info")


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
    eval_baseline,
    mo,
    sim_abc,
    sim_cost,
    sim_desc,
    sim_psgc,
    triage_project,
):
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

    ai_intro = mo.md(
        f"""
    ---

    ## Act 4: Climax (Resolving the 64.5% Label Wall Safely with Evaluated AI)

    To turn 6,352 vague `"Construction of Flood Mitigation Structure"` rows into actionable categories without requiring paid API keys in CI, InfraPulse PH uses a **6-class structural classifier** evaluated offline on **`{eval_baseline['total_samples']}` hand-verified real contracts** (25 per class):

    - **Accuracy & Macro F1:** **`{eval_baseline['accuracy'] * 100:.1f}%`** accuracy and **`{eval_baseline['macro_f1']:.4f}`** Macro F1 (giving every structure type equal weight so rare categories like dikes cannot hide behind common ones).
    - **Safe failure on all `{eval_baseline['error_count']}` mistakes:** Every single misclassified test row (`23DB0016`, `23DI0053`, `22PA0187`) fell back conservatively to `multi_scope_unclear` at `68%` confidence (`< 80%`), so **zero** wrong labels slipped into auto-approval.
    - **4-Trigger Human-in-the-Loop Safety Net:** Even if the classifier is 95% confident, a contract STILL routes to `human_review_queue` (`{eval_baseline['escalation_count']}` of `{eval_baseline['total_samples']}` = `{eval_baseline['escalation_rate_pct']:.2f}%` escalated on the eval set) if **any** of four triggers fires:
      1. Model confidence `< 80%`
      2. PSA PSGC geography mismatch
      3. Awarded cost `> ABC` legal ceiling
      4. High-stakes value `>= PHP 100M`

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

    mo.vstack(
        [
            ai_intro,
            sim_desc,
            mo.hstack([sim_abc, sim_cost], widths="equal"),
            sim_psgc,
            mo.callout(mo.md(verdict_text), kind=verdict_kind),
        ]
    )


@app.cell(hide_code=True)
def _(mo, regional_rows):
    region_choices = [row[0] for row in regional_rows]
    region_picker = mo.ui.dropdown(
        options=region_choices,
        value=region_choices[0],
        label="Inspect a Philippine region's spend and anomalies:",
    )
    return (region_picker,)


@app.cell(hide_code=True)
def _(
    contractor_rows,
    db_path,
    duckdb,
    html,
    mo,
    rainfall_rows,
    region_picker,
    regional_rows,
):
    top10_reg = regional_rows[:10]
    max_reg_b = top10_reg[0][2] if top10_reg else 1.0
    reg_bars = []
    for reg_idx, (reg_name, proj_cnt, cost_b, share_pct, _psgc_cnt) in enumerate(top10_reg):
        reg_bar_w = int((cost_b / max_reg_b) * 380)
        reg_y = 16 + reg_idx * 30
        color = "#1D4ED8" if reg_name == region_picker.value else "#0F766E"
        reg_bars.append(
            f'<text x="0" y="{reg_y + 14}" font-size="12" font-weight="600" fill="#1C1917" font-family="system-ui, sans-serif">{html.escape(reg_name)}</text>'
            f'<rect x="115" y="{reg_y}" width="{reg_bar_w}" height="18" rx="3" fill="{color}" opacity="0.9"/>'
            f'<text x="{123 + reg_bar_w}" y="{reg_y + 14}" font-size="11.5" fill="#1C1917" font-family="ui-monospace, monospace">PHP {cost_b:.2f}B ({share_pct:.1f}% | {proj_cnt:,} projects)</text>'
        )

    regional_svg = mo.Html(
        f"""
    <div style="background:#F8F7F4;border:1px solid #E5E0D8;border-radius:10px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#1C1917;margin-bottom:4px;">
        Insight 1: Region III (Central Luzon) leads national spend at PHP {top10_reg[0][2]:.2f}B ({top10_reg[0][3]:.1f}% share)
      </div>
      <div style="font-size:12px;color:#57534E;margin-bottom:12px;">
        Selected region ({html.escape(region_picker.value)}) appears in blue. Top 3 regions (Region III, NCR, Region V) account for 36.6% of all flood-control funds.
      </div>
      <svg viewBox="0 0 740 {24 + len(top10_reg) * 30}" width="100%" role="img" aria-label="Horizontal bar chart of top 10 Philippine regions by flood-control contract spend">
        {''.join(reg_bars)}
      </svg>
    </div>
    """
    )

    con_reg = duckdb.connect(str(db_path), read_only=True)
    reg_sample_rows = con_reg.execute(
        """
        SELECT
            contract_id AS "Contract ID",
            province_reported AS "Province",
            infra_year AS "Year",
            ROUND(contract_cost_php / 1e6, 2) AS "Cost (PHP M)",
            ROUND(budget_variance_pct, 2) AS "vs ABC (%)",
            has_psgc_region_mismatch AS "PSGC Flag",
            LEFT(project_description, 75) AS "Description"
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

    hhi_val = contractor_rows[0][5] if contractor_rows else 0.0
    top1 = contractor_rows[0]
    top5_cum = contractor_rows[4][4] if len(contractor_rows) >= 5 else 0.0

    # Build Rainfall vs Spend comparison SVG across 8 Open-Meteo regional hubs (2021-2024)
    min_rain, max_rain = 2000.0, 3900.0
    max_spend = 105.0
    scatter_dots = []
    for reg_key, _yrs, avg_mm, avg_heavy, spend_b in rainfall_rows:
        cx = 75 + ((avg_mm - min_rain) / (max_rain - min_rain)) * 560
        cy = 250 - (spend_b / max_spend) * 205
        radius = max(7, min(18, avg_heavy * 2.2))
        dot_color = "#C2410C" if reg_key in {"Region XI", "Region III"} else "#0F766E"
        label_dy = -radius - 6 if reg_key != "Region IV-A" else radius + 13
        scatter_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="{dot_color}" opacity="0.82" stroke="#F8F7F4" stroke-width="1.5"/>'
            f'<text x="{cx:.1f}" y="{cy + label_dy:.1f}" text-anchor="middle" font-size="11" font-weight="600" fill="#1C1917" font-family="system-ui, sans-serif">{html.escape(reg_key)} (PHP {spend_b:.1f}B)</text>'
        )

    rainfall_svg = mo.Html(
        f"""
    <div style="background:#F8F7F4;border:1px solid #E5E0D8;border-radius:10px;padding:18px 20px;margin:10px 0;">
      <div style="font-weight:700;font-size:14px;color:#1C1917;margin-bottom:4px;">
        Insight 3: Wettest rainfall hub (Region XI, 3,666 mm/yr) received ~5x less funding than Region III (2,282 mm/yr)
      </div>
      <div style="font-size:12px;color:#57534E;margin-bottom:10px;">
        2021 to 2024 average annual rainfall (x-axis) vs total flood-control spend (y-axis) across 8 Open-Meteo regional hubs. Circle size encodes average heavy-rain days (&gt;= 50 mm, PAGASA Yellow Advisory mark).
      </div>
      <svg viewBox="0 0 700 295" width="100%" role="img" aria-label="Scatter plot comparing annual regional rainfall in millimeters against flood-control spending in PHP billions">
        <line x1="75" y1="250" x2="645" y2="250" stroke="#A8A29E" stroke-width="1"/>
        <line x1="75" y1="35" x2="75" y2="250" stroke="#A8A29E" stroke-width="1"/>
        <text x="360" y="284" text-anchor="middle" font-size="11.5" fill="#57534E" font-family="system-ui, sans-serif">Average Annual Rainfall (mm, 2021-2024) -></text>
        <text x="22" y="145" text-anchor="middle" font-size="11.5" fill="#57534E" font-family="system-ui, sans-serif" transform="rotate(-90 22 145)">Spend (PHP B)</text>
        <text x="75" y="266" font-size="10.5" fill="#57534E" font-family="ui-monospace, monospace">2,000 mm</text>
        <text x="355" y="266" text-anchor="middle" font-size="10.5" fill="#57534E" font-family="ui-monospace, monospace">2,950 mm</text>
        <text x="635" y="266" text-anchor="end" font-size="10.5" fill="#57534E" font-family="ui-monospace, monospace">3,900 mm</text>
        <text x="68" y="253" text-anchor="end" font-size="10.5" fill="#57534E" font-family="ui-monospace, monospace">0B</text>
        <text x="68" y="152" text-anchor="end" font-size="10.5" fill="#57534E" font-family="ui-monospace, monospace">50B</text>
        <text x="68" y="55" text-anchor="end" font-size="10.5" fill="#57534E" font-family="ui-monospace, monospace">100B</text>
        {''.join(scatter_dots)}
      </svg>
    </div>
    """
    )

    resolution_md = mo.md(
        f"""
    ---

    ## Act 5: Resolution (Three Clear Public-Finance Insights)

    Once broken dates, geographic conflicts, and join fan-out are fixed, three transparent findings stand out:

    ### Insight 2: Is the national contractor market dominated by one firm? (`HHI = {hhi_val:.2f}`)

    Economists measure market concentration using the **Herfindahl-Hirschman Index (HHI)** on a `0` to `10,000` scale (below `1,500` means a competitive, fragmented market; `10,000` means one monopoly firm controls 100%).

    At **`HHI = {hhi_val:.2f}`**, the **national** flood-control market is highly fragmented:
    - The #1 firm (`{top1[0]}`) won `{top1[1]}` contracts worth **PHP {top1[2]:.2f}B**, which is only **`{top1[3]:.2f}%`** of national spend.
    - The top 5 contractors combined hold just **`{top5_cum:.2f}%`** of total funding.
    - *Important nuance:* National fragmentation does not rule out local concentration inside a single province or legislative district, which analysts can filter directly in the `Projects` explorer.

    ### Reading Insight 3 honestly (Rainfall vs. Spend)

    **Region XI (Davao)** recorded the highest average annual rainfall (`3,666 mm/yr`) across the 8 weather hubs, yet received **PHP 20.53B** (2021 to 2024), while **Region III (Central Luzon)** averaged `2,282 mm/yr` and received **PHP 97.30B**. Rainfall alone does not measure flood danger because flat, densely populated river basins (like Pampanga and Bulacan in Region III) flood heavily from upstream runoff. InfraPulse PH surfaces this contrast as an **objective budget-planning question**, not an accusation.
    """
    )

    mo.vstack(
        [
            regional_svg,
            region_picker,
            mo.md(f"**Top 5 largest contracts in {region_picker.value}:**"),
            mo.ui.table(reg_sample_dicts, selection=None),
            resolution_md,
            rainfall_svg,
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---

    ## Act 6: Call to Action (From Exploratory Story to Production Platform)

    Every insight explored in this notebook feeds directly into the automated InfraPulse PH platform:

    1. **Automated SQL models (`dbt/`):** Six `dbt-duckdb` staging and mart models plus 21 schema and business-rule tests enforce the exact star-schema and spend-share math shown above on every run.
    2. **Typed REST API (`src/infrapulse/api.py`):** FastAPI `/api/v1` serves KPI summaries, filtered projects, quarantine rows, live AI triage, and human-review queue decisions with RFC 7807 error responses.
    3. **Interactive Civic-Ledger Web App (`web/`):** Compact Gold JSON exports (`~1.2 MB` gzipped) power instant filtering over all 9,855 contracts at `$0` hosting cost on GitHub Pages.

    ### Reproduce locally in three commands

    ```bash
    uv run infrapulse build --enforce-sla
    uv run marimo run notebooks/01_flood_control_story.py
    uv run marimo export html --no-sandbox notebooks/01_flood_control_story.py -o web/public/notebooks/flood-control-story.html -f
    ```
    """)


if __name__ == "__main__":
    app.run()
