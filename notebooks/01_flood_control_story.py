# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo>=0.13.0",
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
    import re
    from pathlib import Path

    import marimo as mo

    return Path, html, json, mo, re


@app.cell(hide_code=True)
def _(html, json, mo):
    ECHARTS_CDN_URL = "https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js"
    # The browser refuses the file if its contents change. Update this with the version.
    ECHARTS_INTEGRITY = "sha384-C2iskrW/uPW46KzOjrvJIQo4YkV8lkD+QS0CrDN18IIPIpT/g2USu8bTP3nvmIAD"

    def render_echarts_card(
        *,
        chart_id: str,
        title: str,
        subtitle: str,
        aria_label: str,
        option: dict,
        height: int = 310,
    ):
        """Render a responsive, interactive Apache ECharts card inside a Marimo iframe."""
        full_option = {
            "animationDuration": 450,
            "textStyle": {"fontFamily": "system-ui, -apple-system, sans-serif", "color": "#14171A"},
            "toolbox": {
                "right": 8,
                "top": 0,
                "feature": {
                    "saveAsImage": {
                        "title": "Save PNG",
                        "name": chart_id,
                        "pixelRatio": 2,
                        "backgroundColor": "#FFFFFF",
                    }
                },
            },
            **option,
        }
        tooltip_cfg = dict(full_option.get("tooltip", {}))
        tooltip_cfg.setdefault("confine", True)
        tooltip_cfg.setdefault("renderMode", "richText")
        full_option["tooltip"] = tooltip_cfg

        option_json = json.dumps(full_option, separators=(",", ":")).replace("</", "<\\/")
        doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background: #FFFFFF;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: #14171A;
      overflow: hidden;
    }}
    .card {{
      background: #FFFFFF;
      border: 1px solid #E4E2DC;
      border-radius: 8px;
      padding: 16px 18px 12px 18px;
    }}
    .title {{
      font-weight: 700;
      font-size: 14px;
      line-height: 1.35;
      color: #14171A;
      margin: 0 0 4px 0;
    }}
    .subtitle {{
      font-size: 12px;
      line-height: 1.45;
      color: #4F565E;
      margin: 0 0 10px 0;
    }}
    .chart-box {{
      width: 100%;
      height: {height}px;
    }}
    .fallback {{
      font-size: 12px;
      color: #4F565E;
      padding: 16px;
      border: 1px dashed #CBD5E1;
      border-radius: 6px;
    }}
  </style>
</head>
<body>
  <div class="card" data-chart-id="{html.escape(chart_id)}">
    <div class="title">{html.escape(title)}</div>
    <div class="subtitle">{html.escape(subtitle)}</div>
    <div id="chart" class="chart-box" role="img" aria-label="{html.escape(aria_label)}"></div>
  </div>
  <script src="{ECHARTS_CDN_URL}" integrity="{ECHARTS_INTEGRITY}" crossorigin="anonymous"></script>
  <script>
    (function () {{
      var el = document.getElementById("chart");
      if (!window.echarts) {{
        el.innerHTML = '<div class="fallback">Interactive chart requires network access to load Apache ECharts 6.1.0.</div>';
        return;
      }}
      var chart = window.echarts.init(el);
      var option = {option_json};
      if (option && option._scatterTooltip === true) {{
        delete option._scatterTooltip;
        option.tooltip = Object.assign({{}}, option.tooltip, {{
          formatter: function (p) {{
            var d = p.data || {{}};
            var v = d.value || [];
            return (
              String(d.name || "") +
              "\\nAvg rain: " + Number(v[0] || 0).toLocaleString() + " mm/yr" +
              "\\nSpend: PHP " + Number(v[1] || 0).toFixed(2) + "B" +
              "\\nHeavy rain (>=50mm): " + Number(v[2] || 0).toFixed(1) + " days/yr"
            );
          }}
        }});
      }}
      if (option && option._barTooltipSuffix) {{
        var meta = option._barTooltipMeta || {{}};
        delete option._barTooltipSuffix;
        delete option._barTooltipMeta;
        option.tooltip = Object.assign({{}}, option.tooltip, {{
          formatter: function (params) {{
            var item = Array.isArray(params) ? params[0] : params;
            var key = item && item.name ? String(item.name) : "";
            var detail = meta[key];
            if (detail) {{
              return key + "\\n" + detail;
            }}
            return key + ": " + String(item && item.value !== undefined ? item.value : "");
          }}
        }});
      }}
      chart.setOption(option);
      var ro = new ResizeObserver(function () {{
        chart.resize();
      }});
      ro.observe(el);
      window.addEventListener("beforeunload", function () {{
        ro.disconnect();
        chart.dispose();
      }});
    }})();
  </script>
</body>
</html>"""
        return mo.iframe(
            doc,
            width="100%",
            height=f"{height + 98}px",
        ).style({"border": "0", "borderRadius": "8px", "margin": "10px 0"})

    return (render_echarts_card,)


@app.cell(hide_code=True)
def _(Path, json, re):
    CONFIDENCE_THRESHOLD = 0.80
    HIGH_VALUE_PHP_THRESHOLD = 100_000_000.0

    CLASS_PATTERNS: dict[str, tuple[tuple[str, float], ...]] = {
        "dredging_desilting": (
            (r"\bdredg\w*\b", 2.4),
            (r"\bdesilt\w*\b", 2.4),
            (r"\bchannel excavation\b", 2.2),
            (r"\bcut-off channel\b", 2.0),
            (r"\bchannelization\b", 2.0),
            (r"\bchannel improvement\b", 1.8),
            (r"\bwaterways?\b", 1.6),
        ),
        "floodwall_revetment": (
            (r"\brevetment\b", 2.0),
            (r"\bflood\s?wall\b", 2.0),
            (r"\briver\s?wall\b", 1.9),
            (r"\bsheet\s?piles?\b", 1.8),
            (r"\bsea\s?wall\b", 1.9),
            (r"\bbank protection\b", 1.7),
        ),
        "drainage_pumping": (
            (r"\bdrainage\b|\bdrainaige\b", 2.0),
            (r"\bpumping station\b|\bpump station\b", 2.2),
            (r"\bculvert\b|\brcbc\b", 1.9),
            (r"\boutfall\b|\binterceptor\b", 1.8),
            (r"\bstorm drain\b", 1.9),
            (r"\bcanal\b", 1.5),
        ),
        "slope_protection": (
            (r"\bslope protection\b", 2.1),
            (r"\bgabions?\b", 2.0),
            (r"\briprap\b", 1.9),
            (r"\bstone masonry\b", 1.7),
            (r"\bretaining wall\b", 1.7),
            (r"\berosion control\b|\brockfall\b", 1.8),
        ),
        "dike_levee": (
            (r"\bdikes?\b|\bdykes?\b", 2.1),
            (r"\blevees?\b", 2.1),
            (r"\bembankment\b", 1.8),
            (r"\bsabo dam\b|\bcheck dam\b", 2.0),
            (r"\bearthfill\b|\bspur dike\b", 1.9),
        ),
    }

    def evaluate_escalation_local(
        *,
        confidence: float,
        has_psgc_region_mismatch: bool,
        abc_php: float | None,
        contract_cost_php: float | None,
    ) -> list[str]:
        reasons: list[str] = []
        if confidence < CONFIDENCE_THRESHOLD:
            reasons.append(f"low_confidence (< {CONFIDENCE_THRESHOLD:.2f})")
        if has_psgc_region_mismatch:
            reasons.append("psgc_region_mismatch")
        if abc_php is not None and contract_cost_php is not None and contract_cost_php > abc_php:
            reasons.append("cost_exceeds_abc")
        if contract_cost_php is not None and contract_cost_php >= HIGH_VALUE_PHP_THRESHOLD:
            reasons.append("high_value_contract (>= PHP 100M)")
        return reasons

    def classify_offline_local(
        project_description: str,
        type_of_work: str = "",
    ) -> tuple[str, float, str, list[str]]:
        desc_lower = project_description.lower()
        full_text = f"{project_description} {type_of_work}".lower()

        scores: dict[str, float] = {}
        signals: dict[str, list[str]] = {}

        for cls, patterns in CLASS_PATTERNS.items():
            target = desc_lower if cls == "dredging_desilting" else full_text
            cls_score = 0.0
            cls_hits: list[str] = []
            for pattern, weight in patterns:
                match = re.search(pattern, target)
                if match:
                    cls_score += weight
                    cls_hits.append(match.group(0))
            if cls_score > 0:
                scores[cls] = cls_score
                signals[cls] = cls_hits

        if "dredging_desilting" in scores:
            pure_drain_canal = (
                "drainage_pumping" in scores
                and "canal" in desc_lower
                and "desilt" not in desc_lower
                and "dredg" not in desc_lower
            )
            if not pure_drain_canal:
                conf = min(0.95, 0.82 + 0.04 * len(signals["dredging_desilting"]))
                return (
                    "dredging_desilting",
                    round(conf, 4),
                    f"Matched channel/desilting signals: {', '.join(signals['dredging_desilting'])}",
                    signals["dredging_desilting"],
                )
            scores.pop("dredging_desilting", None)

        active_classes = list(scores.keys())
        if len(active_classes) == 0:
            return (
                "multi_scope_unclear",
                0.68,
                "No single structural work-type signal found in generic description; routed for review.",
                [],
            )

        if len(active_classes) == 1:
            winner = active_classes[0]
            hits = signals[winner]
            conf = min(0.96, 0.84 + 0.04 * len(hits))
            return (
                winner,
                round(conf, 4),
                f"Single clear structural category ({winner}) via: {', '.join(hits)}",
                hits,
            )

        all_hits = [hit for cls_name in active_classes for hit in signals[cls_name]]
        return (
            "multi_scope_unclear",
            0.74,
            f"Composite multi-scope work spanning {', '.join(sorted(active_classes))}; routed for review.",
            all_hits,
        )

    def triage_offline_local(
        *,
        project_description: str,
        type_of_work: str = "",
        abc_php: float | None = None,
        contract_cost_php: float | None = None,
        has_psgc_region_mismatch: bool = False,
    ) -> dict[str, object]:
        predicted_class, confidence, rationale, matched_signals = classify_offline_local(
            project_description,
            type_of_work,
        )
        escalation_reasons = evaluate_escalation_local(
            confidence=confidence,
            has_psgc_region_mismatch=has_psgc_region_mismatch,
            abc_php=abc_php,
            contract_cost_php=contract_cost_php,
        )
        return {
            "predicted_class": predicted_class,
            "confidence": confidence,
            "provider": "offline",
            "rationale": rationale,
            "matched_signals": matched_signals,
            "needs_human_review": len(escalation_reasons) > 0,
            "escalation_reasons": escalation_reasons,
        }

    def load_gold_json(embedded: str | None, candidate_paths: list[Path], label: str) -> dict:
        if embedded is not None:
            return json.loads(embedded)
        for path in candidate_paths:
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        searched = ", ".join(str(p) for p in candidate_paths)
        raise FileNotFoundError(
            f"Missing {label}. Run `uv run infrapulse export-bi` first. Checked: {searched}"
        )

    return load_gold_json, triage_offline_local


@app.cell(hide_code=True)
def _(Path, embedded_eda_json, embedded_eval_json, embedded_summary_json, load_gold_json):
    root_dir = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path.cwd()

    eda = load_gold_json(
        embedded_eda_json,
        [
            root_dir / "data" / "exports" / "web" / "eda.json",
            root_dir / "web" / "public" / "data" / "eda.json",
        ],
        "eda.json",
    )
    summary = load_gold_json(
        embedded_summary_json,
        [
            root_dir / "data" / "exports" / "web" / "summary.json",
            root_dir / "web" / "public" / "data" / "summary.json",
        ],
        "summary.json",
    )
    eval_baseline = load_gold_json(
        embedded_eval_json,
        [
            root_dir / "eval" / "baseline.json",
            root_dir / "web" / "public" / "data" / "eval.json",
        ],
        "eval.json",
    )

    regional_rows = sorted(
        [
            (
                str(r["region_key"]),
                int(r["project_count"]),
                round(float(r["total_contract_cost_php"]) / 1e9, 2),
                round(float(r["national_spend_share_pct"]), 2),
                int(r["psgc_mismatch_count"]),
            )
            for r in summary["regional_summary"]
        ],
        key=lambda item: item[2],
        reverse=True,
    )

    rain_by_region: dict[str, list[dict]] = {}
    for row in summary["rainfall_vs_spend"]:
        rain_by_region.setdefault(str(row["region_key"]), []).append(row)

    rainfall_rows = sorted(
        [
            (
                reg_key,
                len(items),
                round(sum(float(i["annual_precipitation_mm"]) for i in items) / len(items), 0),
                round(sum(float(i["heavy_rain_days"]) for i in items) / len(items), 1),
                round(sum(float(i["total_contract_cost_php"]) for i in items) / 1e9, 2),
            )
            for reg_key, items in rain_by_region.items()
        ],
        key=lambda item: item[4],
        reverse=True,
    )

    top_contracts_by_region = summary.get("top_contracts_by_region", {})

    return eda, eval_baseline, rainfall_rows, regional_rows, top_contracts_by_region


@app.cell(hide_code=True)
def _(eda, mo):
    hero_inv = eda["inventory"]
    hero_cost = eda["cost_distribution"]
    hero_bv = eda["budget_variance"]
    hero_sv = eda["schedule_variance"]

    hero_md = mo.md(
        f"""
    # InfraPulse PH: Six-Chapter Exploratory Data Story

    **A plain-English audit of PHP {hero_cost['total_spend_php_b']:.2f}B across {hero_inv['silver_rows']:,} Philippine flood-control projects completed from {eda['coverage']['completion_window_start']} to {eda['coverage']['completion_window_end']}.**

    > **Live browser Python (Marimo WASM app mode with visible code):** Python is running live inside your browser through Pyodide WebAssembly with zero backend server. Hover over any of the 9 Apache ECharts visuals for exact numbers or save any chart as PNG, use the dropdowns, sliders, and checkboxes below to re-run calculations live, and use the code toggle to inspect or hide the Python source.

    This interactive notebook reads the same verified Gold JSON receipts (`eda.json`, `summary.json`, `eval.json`) that power the static web app. Every headline, distribution, anomaly, and limitation below traces to public records from BetterGov.PH (DPWH, MIT License), PSA PSGC, and Open-Meteo (CC BY 4.0).

    **Six questions this story answers:**
    1. **What is in the ledger?** Which projects does the source include, and which does it leave out?
    2. **Where do raw spreadsheets break?** Date format collisions, missing towns, province mix-ups, and the `366x` join fan-out trap.
    3. **Where does the money cluster?** Two common project sizes, tight `ABC` bidding, `509` centavo overages vs `116` > `+1%` overages, and `109` multi-component packages.
    4. **Do projects finish on time?** `{hero_sv['over_30d_count']:,}` projects (`{hero_sv['over_30d_pct']:.2f}%`) ran more than 30 days late, a figure the completion window inflates.
    5. **Who builds the work, and where?** Why national fragmentation (`HHI = {eda['national_hhi']:.2f}`) hides high local concentration inside provinces.
    6. **Does spending match rain, and how do AI plus humans read `6,352` vague titles safely?**
    """
    )

    kpi_strip = mo.hstack(
        [
            mo.stat(
                label="Awarded spend (Silver)",
                value=f"PHP {hero_cost['total_spend_php_b']:.2f}B",
                caption=f"{hero_inv['silver_rows']:,} projects | {hero_inv['unique_contract_ids']:,} contracts",
            ),
            mo.stat(
                label="Typical project (Median)",
                value=f"PHP {hero_cost['median_php_m']:.2f}M",
                caption=f"Mean PHP {hero_cost['mean_php_m']:.2f}M | IQR PHP {hero_cost['iqr_php_m']:.2f}M",
            ),
            mo.stat(
                label="Over 30 days late",
                value=f"{hero_sv['over_30d_pct']:.1f}%",
                caption=f"{hero_sv['over_30d_count']:,} projects (max +{hero_sv['max_days']:,}d)",
            ),
            mo.stat(
                label="Over legal ABC ceiling",
                value=f"{hero_bv['over_abc_total_count']:,}",
                caption=f"{hero_bv['over_abc_rounding_only_count']} near-zero rounding | 116 over +1%",
            ),
        ],
        widths="equal",
        gap=1,
    )

    mo.vstack([hero_md, kpi_strip])
    return


@app.cell(hide_code=True)
def _(eda, mo, render_echarts_card):
    years = eda["coverage"]["by_year"]
    yr_labels = [str(y["infra_year"]) for y in years]
    yr_meta = {
        str(y["infra_year"]): (
            f"Projects: {y['project_count']:,} | Spend: PHP {y['spend_php_b']:.2f}B"
            + (" (mostly outside the completion window)" if y["is_partial_coverage"] else " (main years)")
        )
        for y in years
    }
    coverage_chart = render_echarts_card(
        chart_id="ch1-coverage-by-year",
        title="Chapter 1 chart: 92.9% of listed projects sit inside 2022 to 2024",
        subtitle="The source lists only projects completed July 2022 to May 2025. Amber bars mark years mostly outside that window (< 1% of rows each). Hover any bar for exact spend.",
        aria_label="Interactive bar chart of flood-control project counts by year from 2018 to 2025 showing few projects in 2018 to 2020 and 2025 because of the completion window",
        height=275,
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": yr_meta,
            "grid": {"left": 56, "right": 24, "top": 32, "bottom": 36},
            "xAxis": {"type": "category", "data": yr_labels, "axisLine": {"lineStyle": {"color": "#CBD5E1"}}},
            "yAxis": {"type": "value", "name": "Projects", "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "series": [
                {
                    "name": "Projects",
                    "type": "bar",
                    "barMaxWidth": 46,
                    "data": [
                        {
                            "value": y["project_count"],
                            "itemStyle": {
                                "color": "#D97706" if y["is_partial_coverage"] else "#1B5E9E",
                                "borderRadius": [4, 4, 0, 0],
                            },
                        }
                        for y in years
                    ],
                    "label": {"show": True, "position": "top", "fontSize": 11, "color": "#14171A"},
                }
            ],
        },
    )

    ch1_md = mo.md(
        f"""
    ---

    ## Chapter 1: What is in the ledger? (And what is left out?)

    Before trusting any chart, check what the source leaves out. Every project here was completed between `{eda['coverage']['completion_window_start']}` and `{eda['coverage']['completion_window_end']}`. Older work appears only if it finished after the window opened, and unfinished work never appears. InfraPulse PH joins three free public sources:
    - **BetterGov.PH DPWH Flood-Control CSV** (MIT License): `{eda['inventory']['silver_rows']:,}` validated projects under `{eda['inventory']['unique_contract_ids']:,}` contracts (`{eda['inventory']['bronze_total_rows']:,}` raw Bronze rows across `{eda['inventory']['bronze_batch_count']}` historical pipeline batches).
    - **PSA PSGC Open API:** `17` official Philippine regions and `81` provinces used as the geographic truth check.
    - **Open-Meteo Historical Archive** (CC BY 4.0): `11,688` daily rainfall records (`2021-2024`) across `8` regional hubs.

    Across the `{eda['inventory']['silver_rows']:,}` projects, `{eda['coverage']['same_funding_and_infra_year_count']:,}` match `funding_year` to `infra_year` (only `{eda['coverage']['different_funding_year_count']}` differ).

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
            "**What this data cannot prove (Coverage bias):** Yearly totals here are not budgets. Low totals in `2018-2020` (`46` rows combined) and `2025` (`35` rows) come from the completion window. `2021` and `2024` are also incomplete, so treat year-over-year comparisons as rough."
        ),
        kind="warn",
    )

    mo.vstack([ch1_md, coverage_chart, ch1_limit])
    return


@app.cell(hide_code=True)
def _(eda, mo, render_echarts_card):
    date_rows = [
        {
            "Raw date column": d["column"],
            "US MM/DD/YYYY": f"{d['us_mm_dd_yyyy']:,}",
            "13-digit Unix ms": f"{d['unix_epoch_ms']:,}",
            "ISO YYYY-MM-DD": f"{d['iso_yyyy_mm_dd']:,}",
            "Blank / NULL": f"{d['blank_null']:,}",
        }
        for d in eda["inventory"]["date_format_mix"]
    ]

    missing_rows = [
        {
            "Bronze column (21 audited)": m["column"],
            "Missing or N/A rows": f"{m['missing_count']:,}",
            "Share of latest batch": f"{m['missing_pct']:.2f}%",
        }
        for m in eda["inventory"]["bronze_missing_columns"]
    ]

    psgc_top = eda["psgc_mismatch_patterns"][:8]
    psgc_items = list(reversed(psgc_top))
    psgc_labels = [
        f"{p['reported_region']} -> {'BARMM' if 'Bangsamoro' in p['expected_psgc_region'] else p['expected_psgc_region']}"
        for p in psgc_items
    ]
    psgc_meta = {
        lbl: f"{p['count']} projects ({'Legacy BARMM boundary overlap' if 'Bangsamoro' in p['expected_psgc_region'] else 'Same-name town mix-up'})"
        for lbl, p in zip(psgc_labels, psgc_items, strict=True)
    }
    psgc_chart = render_echarts_card(
        chart_id="ch2-psgc-mismatches",
        title="Chapter 2 chart: 60 PSGC geographic mismatches split into two clear error types",
        subtitle="Amber bars (26 rows): BARMM provinces logged under Region IX or Region X. Red bars (33 rows): Region IV-B records pointing to provinces in other regions.",
        aria_label="Interactive horizontal bar chart showing the top 8 PSGC region mismatch pairs across 60 projects",
        height=max(240, 32 * len(psgc_items) + 44),
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": psgc_meta,
            "grid": {"left": 210, "right": 60, "top": 24, "bottom": 28},
            "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "yAxis": {"type": "category", "data": psgc_labels, "axisLabel": {"fontSize": 11}},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 18,
                    "data": [
                        {
                            "value": p["count"],
                            "itemStyle": {
                                "color": "#92400E" if "Bangsamoro" in p["expected_psgc_region"] else "#991B1B",
                                "borderRadius": [0, 4, 4, 0],
                            },
                        }
                        for p in psgc_items
                    ],
                    "label": {"show": True, "position": "right", "fontSize": 11, "color": "#14171A"},
                }
            ],
        },
    )

    ch2_md = mo.md(
        f"""
    ---

    ## Chapter 2: Where raw public spreadsheets break naive math

    Auditing all **21 raw Bronze columns** on the latest batch (`{eda['inventory']['latest_batch_rows']:,}` rows) shows that missing values occur in only **two columns** (`municipality`: `666` rows, and `completion_date_original_raw`: `4` rows). Yet naive spreadsheet analysis still breaks immediately on four concrete defects:

    1. **Systematic 3-format date collision on every row:** `StartDate` is 100% US `MM/DD/YYYY`, `CompletionDateOriginal` is 99.96% 13-digit Unix epoch milliseconds, and `CompletionDateActual` is 100% ISO `YYYY-MM-DD`.
    2. **60 official PSA PSGC geographic conflicts:** Cross-checking reported provinces against official PSA region codes catches both legacy BARMM overlaps (`26` rows) and same-name town dropdown mix-ups (`33` rows under `Region IV-B`, including `24EE0036` in Roxas, Palawan tagged as Isabela).
    3. **Non-blocking audit flags vs blocking Quarantine:** Blocking math defects (missing keys, duplicate IDs, zero/negative money, end date before start date) stop in `quarantine_projects` (`{eda['inventory']['quarantine_rows']}` rows on the live snapshot; verified via fault-injection tests). Hygiene anomalies (`{eda['inventory']['dq_findings_rows']:,}` latest-batch findings) stay visible in Silver so auditors can inspect them.
    """
    )

    fanout_md = ""
    fp = eda.get("fanout_proof")
    if fp:
        fanout_md = (
            f"**4. The {fp['inflation_multiplier']}x Join Fan-Out Trap ({fp['region_key']}, {fp['infra_year']}):** "
            f"Summing `fact_flood_projects` at its true project grain yields `{fp['true_rows']:,}` rows totaling **PHP {fp['true_spend_php_b']:.2f}B**. "
            f"Naively joining projects straight to `fact_weather_daily` (366 daily rows in leap year 2024) explodes to `{fp['naive_joined_rows']:,}` rows totaling **PHP {fp['naive_spend_php_b']:,.2f}B (PHP {fp['naive_spend_php_b'] / 1000:.2f} trillion)**, inflating public spending **{fp['inflation_multiplier']}x**."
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
            psgc_chart,
            ch2_callout,
        ]
    )
    return


@app.cell(hide_code=True)
def _(eda, mo):
    trace_options = {
        f"{t['contract_id']} - {t['role_label']}": t["contract_id"]
        for t in eda["trace_contracts"]
    }
    first_trace_label = next(iter(trace_options), None)
    trace_selector = (
        mo.ui.dropdown(
            options=trace_options,
            value=first_trace_label,
            label="Trace one real DPWH contract end-to-end (5 featured receipts):",
        )
        if first_trace_label is not None
        else None
    )
    return (trace_selector,)


@app.cell(hide_code=True)
def _(eda, mo, trace_selector):
    selected_trace = (
        next(
            (t for t in eda["trace_contracts"] if t["contract_id"] == trace_selector.value),
            None,
        )
        if trace_selector is not None
        else None
    )
    if selected_trace is None:
        trace_view = mo.callout(
            mo.md("No featured trace contracts are present in this compact fixture snapshot."),
            kind="info",
        )
    else:
        sched_days = selected_trace.get("schedule_variance_days")
        trace_rows_tbl = [
            {
                "Pipeline stage": "1. Raw Bronze CSV",
                "Dates": f"Start={selected_trace.get('start_date_raw') or 'n/a'} | Orig={selected_trace.get('completion_date_original_raw') or 'n/a'} | Actual={selected_trace.get('completion_date_actual_raw') or 'n/a'}",
                "Geography": f"Reported={selected_trace['region_reported']} / {selected_trace['province_reported']} / {selected_trace.get('municipality_clean') or '(blank)'}",
                "Money & Label": f"ABC=PHP {selected_trace['abc_php']:,.2f} | Cost=PHP {selected_trace['contract_cost_php']:,.2f} | {selected_trace['type_of_work']}",
            },
            {
                "Pipeline stage": "2. Cleaned Silver + DQ Gate",
                "Dates": f"ISO: {selected_trace['start_date_iso']} -> orig {selected_trace['completion_date_original_iso']} vs actual {selected_trace['completion_date_actual_iso']} ({sched_days:+d}d)"
                if sched_days is not None
                else f"ISO: {selected_trace['start_date_iso']} -> actual {selected_trace['completion_date_actual_iso']} (target date blank)",
                "Geography": f"Region={selected_trace['region_key']} | PSGC Expected={selected_trace['psgc_expected_region_key']} | Mismatch={selected_trace['has_psgc_region_mismatch']}",
                "Money & Label": f"Budget variance={selected_trace['budget_variance_pct']:+.2f}% (kept in Silver with explicit audit flags)",
            },
            {
                "Pipeline stage": "3. AI Triage + 4-Trigger Review",
                "Dates": f"Predicted={selected_trace['triage_class']} (Confidence {selected_trace['triage_confidence']:.0%})",
                "Geography": f"Needs Human Review={selected_trace['needs_human_review']}",
                "Money & Label": f"Triggers: {', '.join(selected_trace['escalation_reasons']) or 'None (Auto-approved)'}",
            },
        ]
        trace_view = mo.vstack(
            [
                mo.md(
                    f"### Interactive contract tracer: `{selected_trace['contract_id']}`\n"
                    f"**Why this row matters:** {selected_trace['role_label']}\n\n"
                    f"**Project title:** *\"{selected_trace['project_description']}\"*"
                ),
                trace_selector,
                mo.ui.table(trace_rows_tbl, selection=None),
            ]
        )

    mo.vstack([trace_view])
    return


@app.cell(hide_code=True)
def _(eda, mo, render_echarts_card):
    ch3_cd = eda["cost_distribution"]
    ch3_bv = eda["budget_variance"]

    cost_items = list(reversed(ch3_cd["buckets"]))
    cost_labels = [b["label"] for b in cost_items]
    cost_meta = {
        b["label"]: f"{b['count']:,} projects ({b['pct']:.1f}%) | Spend: PHP {b['spend_php_b']:.2f}B"
        for b in cost_items
    }
    cost_chart = render_echarts_card(
        chart_id="ch3a-cost-distribution",
        title="Chapter 3a chart: Project sizes peak at PHP 25M-50M and PHP 75M-100M",
        subtitle="Nearly 39% of all national spending (PHP 211.11B across 2,295 projects) sits inside the PHP 75M-100M bracket just below the PHP 100M threshold.",
        aria_label="Interactive horizontal bar chart of contract cost distribution showing two peaks at 25M-50M and 75M-100M PHP",
        height=max(240, 34 * len(cost_items) + 44),
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": cost_meta,
            "grid": {"left": 96, "right": 64, "top": 24, "bottom": 28},
            "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "yAxis": {"type": "category", "data": cost_labels, "axisLabel": {"fontSize": 11}},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 20,
                    "data": [
                        {
                            "value": b["count"],
                            "itemStyle": {
                                "color": "#1B5E9E" if b["label"] in {"25M-50M", "75M-100M"} else "#64748B",
                                "borderRadius": [0, 4, 4, 0],
                            },
                        }
                        for b in cost_items
                    ],
                    "label": {"show": True, "position": "right", "fontSize": 11, "color": "#14171A"},
                }
            ],
        },
    )

    bv_items = list(reversed(ch3_bv["buckets"]))
    bv_labels = [b["label"] for b in bv_items]
    bv_meta = {
        b["label"]: f"{b['count']:,} projects ({b['pct']:.1f}%) | Spend: PHP {b['spend_php_b']:.2f}B"
        for b in bv_items
    }
    bv_chart = render_echarts_card(
        chart_id="ch3b-abc-variance",
        title="Chapter 3b chart: 62.7% of projects land within -0.5% to 0% of the legal ABC ceiling",
        subtitle=f"Red bars isolate all {ch3_bv['over_abc_total_count']} strict over-ABC projects ({ch3_bv['over_abc_rounding_only_count']} near-zero centavo overages + 145 up to +1% + 116 strictly above +1%).",
        aria_label="Interactive horizontal bar chart of budget variance relative to legal ABC ceiling",
        height=max(240, 34 * len(bv_items) + 44),
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": bv_meta,
            "grid": {"left": 168, "right": 64, "top": 24, "bottom": 28},
            "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "yAxis": {"type": "category", "data": bv_labels, "axisLabel": {"fontSize": 11}},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 20,
                    "data": [
                        {
                            "value": b["count"],
                            "itemStyle": {
                                "color": (
                                    "#991B1B"
                                    if b["label"].startswith("Over ABC")
                                    else ("#1B5E9E" if b["label"].startswith("-0.5%") else "#0F766E")
                                ),
                                "borderRadius": [0, 4, 4, 0],
                            },
                        }
                        for b in bv_items
                    ],
                    "label": {"show": True, "position": "right", "fontSize": 11, "color": "#14171A"},
                }
            ],
        },
    )

    ch3_md = mo.md(
        f"""
    ---

    ## Chapter 3: Follow the money, the legal ABC ceiling, and 109 multi-component packages

    Comparing robust statistics against the simple average shows how right-skewed public spending is without deleting a single outlier:
    - **Median (exact middle project):** `PHP {ch3_cd['median_php_m']:.2f}M` (Q25 `PHP {ch3_cd['q25_php_m']:.2f}M`, Q75 `PHP {ch3_cd['q75_php_m']:.2f}M`, IQR `PHP {ch3_cd['iqr_php_m']:.2f}M`, MAD `PHP {ch3_cd['mad_php_m']:.2f}M`).
    - **Mean (average):** `PHP {ch3_cd['mean_php_m']:.2f}M` (SD `PHP {ch3_cd['sd_php_m']:.2f}M`), pulled up by large projects (`P95 = PHP {ch3_cd['p95_php_m']:.2f}M`, max `PHP {ch3_cd['max_php_m']:.2f}M`).
    - **5% Trimmed Mean:** `PHP {ch3_cd['trimmed_mean_5pct_php_m']:.2f}M` (removing the top and bottom 5% moves the mean `PHP {ch3_cd['mean_php_m'] - ch3_cd['trimmed_mean_5pct_php_m']:.2f}M` closer to the median).

    ### Reading the legal ABC ceiling honestly
    Under **RA 9184 Section 31** (carried into **RA 12009**), the **Approved Budget for the Contract (`ABC`)** is the strict legal maximum bid price. Across all `{ch3_bv['count']:,}` rows:
    - **Median variance is `{ch3_bv['median_pct']:.2f}%`**, and **`{ch3_bv['exact_equal_abc_count']:,}` projects (`{100.0 * ch3_bv['exact_equal_abc_count'] / ch3_bv['count']:.2f}%`)** match `ABC` to the exact centavo.
    - **Inside the `{ch3_bv['over_abc_total_count']}` over-ABC rows (`{ch3_bv['over_abc_pct']:.2f}%`):** `{ch3_bv['over_abc_rounding_only_count']}` exceed `ABC` by less than `0.005%` (rounding to `0.00%`), `145` sit between `0.005%` and `+1%`, and **`116` exceed `ABC` by more than `+1%`** (`PHP 6.07B`, topped by `22JA0038` at `+7.72%`, `22JA0040` at `+4.48%`, and `23I00087` at `+3.26%`).
    - **Why the lowest row reads `{ch3_bv['min_pct']:.2f}%` (`{ch3_bv['multi_component_contract_ids']}` multi-component contracts):** Contract `23FA0034` (Albay, Region V) splits one parent `ABC` (`PHP 118.74M`) across three sub-project rows (`PHP 2.94M`, `PHP 19.30M`, and `PHP 96.50M`) that sum to the exact `PHP 118.74M` parent `ABC`. Deep negative variance reflects package splitting, not a 97% discount.
    """
    )

    ch3_limit = mo.callout(
        mo.md(
            "**What this data cannot prove:** Bids landing at or slightly above `ABC` are objective procurement audit signals (which can stem from clerical typos, rounding, or post-award variation orders), not legal findings of overpricing."
        ),
        kind="warn",
    )

    mo.vstack([ch3_md, cost_chart, bv_chart, ch3_limit])
    return


@app.cell(hide_code=True)
def _(eda, mo, render_echarts_card):
    ch4_sv = eda["schedule_variance"]
    sv_items = list(reversed(ch4_sv["buckets"]))
    sv_labels = [b["label"] for b in sv_items]
    sv_meta = {
        b["label"]: f"{b['count']:,} projects ({b['pct']:.1f}%) | Spend: PHP {b['spend_php_b']:.2f}B"
        for b in sv_items
    }
    sv_chart = render_echarts_card(
        chart_id="ch4-schedule-variance",
        title=f"Chapter 4 chart: {ch4_sv['over_30d_pct']:.1f}% of dated projects ran more than 30 days late",
        subtitle=f"0 to +1 day counts as on time. {ch4_sv['one_day_after_count']:,} projects are dated exactly one day after target.",
        aria_label="Interactive horizontal bar chart of schedule variance buckets across 9,855 projects",
        height=max(240, 34 * len(sv_items) + 44),
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": sv_meta,
            "grid": {"left": 152, "right": 64, "top": 24, "bottom": 28},
            "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "yAxis": {"type": "category", "data": sv_labels, "axisLabel": {"fontSize": 11}},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 20,
                    "data": [
                        {
                            "value": b["count"],
                            "itemStyle": {
                                "color": (
                                    "#991B1B"
                                    if b["label"].startswith("Late (> 180")
                                    else (
                                        "#D97706"
                                        if b["label"].startswith("Late")
                                        else ("#0F766E" if b["label"].startswith("Early") else "#64748B")
                                    )
                                ),
                                "borderRadius": [0, 4, 4, 0],
                            },
                        }
                        for b in sv_items
                    ],
                    "label": {"show": True, "position": "right", "fontSize": 11, "color": "#14171A"},
                }
            ],
        },
    )

    delayed_tbl = [
        {
            "Contract ID": e["contract_id"],
            "Region": e["region_key"],
            "Province": e["province"],
            "Delay (days)": f"+{e['schedule_variance_days']:,}",
            "Cost (PHP M)": f"{e['contract_cost_php_m']:.2f}",
            "Description": e["description"][:72],
        }
        for e in ch4_sv["most_delayed_examples"]
    ]

    ch4_md = mo.md(
        f"""
    ---

    ## Chapter 4: Follow the clock (`{ch4_sv['over_30d_count']:,}` projects ran more than 30 days late)

    Out of `{ch4_sv['dated_count']:,}` projects with an original target completion date (`{ch4_sv['missing_target_date_count']}` missing), **`{ch4_sv['late_count']:,}` (`{ch4_sv['late_pct']:.2f}%`) finished late**, **`{ch4_sv['early_count']:,}` finished early**, and **`{ch4_sv['on_time_count']:,}` were on time**.

    On time includes `{ch4_sv['one_day_after_count']:,}` projects dated exactly one day after target. That spike looks like a date recording convention, but the source does not document it. `620` projects took `31` to `180` extra days, and **`291` projects worth `PHP 12.44B` ran more than 6 months (`> 180` days) late**. All four longest delays (`18EB0118` at `+1,628` days, plus `18EB0112`, `18EB0114`, and `18EB0117`) started on `2018-04-20` in Occidental Mindoro (`Region IV-B`).

    **The completion window inflates the late count.** `{ch4_sv['due_before_window_count']:,}` projects were due before `{eda['coverage']['completion_window_start']}`, so they are listed only because they finished after their due date. `{ch4_sv['due_before_window_over_30d_count']:,}` of them were more than 30 days late. Without them, the rate falls from `{ch4_sv['over_30d_pct']:.2f}%` to `{ch4_sv['due_in_window_over_30d_pct']:.2f}%`.
    """
    )

    ch4_limit = mo.callout(
        mo.md(
            "**What this data cannot prove:** The true late rate, because projects still unfinished in May 2025 are missing. The dates also do not record why a project slipped."
        ),
        kind="warn",
    )

    mo.vstack(
        [
            ch4_md,
            sv_chart,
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
def _(eda, mo, region_picker, regional_rows, render_echarts_card, top_contracts_by_region):
    top10_reg = regional_rows[:10]
    reg_items = list(reversed(top10_reg))
    reg_labels = [r[0] for r in reg_items]
    reg_meta = {
        r[0]: f"Spend: PHP {r[2]:.2f}B ({r[3]:.1f}% of national) | Projects: {r[1]:,}"
        for r in reg_items
    }
    regional_chart = render_echarts_card(
        chart_id="ch5a-regional-spend",
        title=f"Chapter 5a chart: Region III (Central Luzon) leads national spend at PHP {top10_reg[0][2]:.2f}B ({top10_reg[0][3]:.1f}%)",
        subtitle=f"Selected region ({region_picker.value}) appears in blue. Top 3 regions (Region III, NCR, Region V) account for 36.6% of all flood-control funds.",
        aria_label="Interactive horizontal bar chart of top 10 Philippine regions by flood-control contract spend",
        height=max(280, 30 * len(reg_items) + 44),
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": reg_meta,
            "grid": {"left": 116, "right": 64, "top": 24, "bottom": 28},
            "xAxis": {"type": "value", "name": "PHP B", "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "yAxis": {"type": "category", "data": reg_labels, "axisLabel": {"fontSize": 11}},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 18,
                    "data": [
                        {
                            "value": r[2],
                            "itemStyle": {
                                "color": "#1B5E9E" if r[0] == region_picker.value else "#0F766E",
                                "borderRadius": [0, 4, 4, 0],
                            },
                        }
                        for r in reg_items
                    ],
                    "label": {"show": True, "position": "right", "formatter": "PHP {c}B", "fontSize": 11, "color": "#14171A"},
                }
            ],
        },
    )

    local_rows = eda["local_hhi_top_provinces"][:10]
    hhi_items = list(reversed(local_rows))
    hhi_labels = [f"{h['province']} ({h['region_key']})" for h in hhi_items]
    hhi_meta = {
        f"{h['province']} ({h['region_key']})": (
            f"Local HHI: {h['local_hhi']:,.1f} | Top contractor share: {h['top_contractor_share_pct']:.1f}% | Projects: {h['project_count']:,}"
        )
        for h in hhi_items
    }
    hhi_chart = render_echarts_card(
        chart_id="ch5b-local-hhi",
        title=f"Chapter 5b chart: National HHI ({eda['national_hhi']:.2f}) hides 4 highly concentrated local markets (>= 2,500)",
        subtitle=f"Top 10 provinces/cities with at least {eda['local_hhi_min_projects']} projects. Vertical dashed lines mark DOJ/FTC moderate (1,500) and high (2,500) concentration thresholds.",
        aria_label="Interactive horizontal bar chart comparing local provincial contractor HHI scores against 1500 and 2500 thresholds",
        height=max(290, 30 * len(hhi_items) + 48),
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": hhi_meta,
            "grid": {"left": 188, "right": 56, "top": 32, "bottom": 28},
            "xAxis": {"type": "value", "max": 3400, "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "yAxis": {"type": "category", "data": hhi_labels, "axisLabel": {"fontSize": 11}},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 18,
                    "data": [
                        {
                            "value": round(h["local_hhi"], 1),
                            "itemStyle": {
                                "color": "#991B1B" if h["local_hhi"] >= 2500 else "#D97706",
                                "borderRadius": [0, 4, 4, 0],
                            },
                        }
                        for h in hhi_items
                    ],
                    "label": {"show": True, "position": "right", "fontSize": 11, "color": "#14171A"},
                    "markLine": {
                        "silent": True,
                        "symbol": "none",
                        "data": [
                            {
                                "xAxis": 1500,
                                "lineStyle": {"color": "#92400E", "type": "dashed"},
                                "label": {"formatter": "1,500", "color": "#92400E", "fontSize": 10},
                            },
                            {
                                "xAxis": 2500,
                                "lineStyle": {"color": "#991B1B", "type": "dashed"},
                                "label": {"formatter": "2,500", "color": "#991B1B", "fontSize": 10},
                            },
                        ],
                    },
                }
            ],
        },
    )

    reg_sample_dicts = [
        {
            "Contract ID": r["contract_id"],
            "Province": r["province_reported"],
            "Year": r["infra_year"],
            "Cost (PHP M)": r["contract_cost_php_m"],
            "vs ABC (%)": r["budget_variance_pct"],
            "PSGC Flag": "Mismatch" if r["has_psgc_region_mismatch"] else "OK",
            "Description": r["description"],
        }
        for r in top_contracts_by_region.get(region_picker.value, [])
    ]

    jv_table = [
        {
            "Contractor type": j["group"],
            "Projects": f"{j['project_count']:,}",
            "Total spend (PHP B)": f"{j['spend_php_b']:.2f} ({j['spend_share_pct']:.1f}%)",
            "Median cost (PHP M)": f"{j['median_cost_php_m']:.2f}",
            "Mean cost (PHP M)": f"{j['mean_cost_php_m']:.2f}",
            "Over ABC rate": f"{j['over_abc_pct']:.2f}%",
        }
        for j in eda["joint_ventures"]
    ]

    coord = eda["coordinates"]
    top_pin = coord["top_shared_points"][0] if coord["top_shared_points"] else None
    pin_note = (
        f"Up to `{top_pin['project_count']}` projects share one exact site pin (`{top_pin['latitude']}, {top_pin['longitude']}` in {top_pin['sample_province']})."
        if top_pin
        else ""
    )

    ch5_md = mo.md(
        f"""
    ---

    ## Chapter 5: Who builds it, and where? (National competition vs local concentration)

    At the national level, the **Herfindahl-Hirschman Index (`HHI = {eda['national_hhi']:.2f}`)** looks highly competitive (below `1,500`; the top firm holds just `1.51%`). Zooming into provinces with at least `{eda['local_hhi_min_projects']}` projects reveals **Simpson's Paradox**:
    - **Four provinces/cities exceed `2,500` (highly concentrated):** `MUNTINLUPA CITY` (`3,055.6`), `APAYAO` (`2,834.0`), `IFUGAO` (`2,570.1`), and `LAS PIÑAS CITY` (`2,530.8`), where one firm holds `46.2%` to `52.5%` of local spend.
    - **Large moderately concentrated markets (`1,500-2,499`):** `ABRA` (`2,399.6` across `105` projects worth `PHP 7.65B` and only `12` unique contractors) and `BUKIDNON` (`1,939.2` across `110` projects worth `PHP 7.70B`).
    - **Joint ventures vs solo contractors:** Joint ventures win projects **60% larger at the median** (`PHP 77.16M` vs `PHP 48.25M`) and represent `19.34%` of national funding (`PHP 105.93B`).
    - **Coordinate sanity check:** `{coord['in_ph_bounding_box_count']:,}` of `{coord['total_rows']:,}` rows (`100%`) fall inside the Philippines bounding box (`lat` `{coord['min_lat']:.2f}` to `{coord['max_lat']:.2f} N`, `lon` `{coord['min_lon']:.2f}` to `{coord['max_lon']:.2f} E`), with `0` null-island errors. {pin_note}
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
            hhi_chart,
            mo.ui.table(jv_table, selection=None),
            regional_chart,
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
    eda,
    eval_baseline,
    mo,
    rainfall_rows,
    render_echarts_card,
    sim_abc,
    sim_cost,
    sim_desc,
    sim_psgc,
    triage_offline_local,
):
    scatter_points = [
        {
            "name": reg_key,
            "value": [avg_mm, spend_b, avg_heavy],
            "symbolSize": max(14, min(36, round(avg_heavy * 4.2, 1))),
            "itemStyle": {
                "color": "#991B1B" if reg_key in {"Region XI", "Region III"} else "#0F766E",
                "opacity": 0.85,
                "borderColor": "#FFFFFF",
                "borderWidth": 1.5,
            },
        }
        for reg_key, _yrs, avg_mm, avg_heavy, spend_b in rainfall_rows
    ]
    rainfall_chart = render_echarts_card(
        chart_id="ch6a-rainfall-vs-spend",
        title="Chapter 6a chart: Wettest weather hub (Region XI, 3,666 mm/yr) received ~5x less funding than Region III",
        subtitle="2021-2024 average annual rainfall (x-axis) vs total flood-control spend (y-axis) across 8 Open-Meteo hubs. Bubble size encodes PAGASA heavy-rain days (>= 50 mm).",
        aria_label="Interactive scatter plot comparing annual regional rainfall against flood-control spending across 8 Philippine weather hubs",
        height=310,
        option={
            "tooltip": {"trigger": "item"},
            "_scatterTooltip": True,
            "grid": {"left": 64, "right": 36, "top": 32, "bottom": 46},
            "xAxis": {
                "type": "value",
                "name": "Avg Annual Rainfall (mm, 2021-2024)",
                "nameLocation": "middle",
                "nameGap": 28,
                "min": 1900,
                "max": 3950,
                "splitLine": {"lineStyle": {"color": "#F1F5F9"}},
            },
            "yAxis": {
                "type": "value",
                "name": "Spend (PHP B)",
                "nameLocation": "middle",
                "nameGap": 44,
                "min": 0,
                "max": 110,
                "splitLine": {"lineStyle": {"color": "#F1F5F9"}},
            },
            "series": [
                {
                    "type": "scatter",
                    "data": scatter_points,
                    "label": {
                        "show": True,
                        "position": "top",
                        "formatter": "{b}",
                        "fontSize": 11,
                        "color": "#14171A",
                    },
                    "emphasis": {"scale": 1.15},
                }
            ],
        },
    )

    flt = eda["full_ledger_triage"]
    cls_items = list(reversed(flt["classes"]))
    cls_labels = [c["predicted_class"] for c in cls_items]
    cls_meta = {
        c["predicted_class"]: f"{c['project_count']:,} projects ({c['project_share_pct']:.1f}%) | Spend: PHP {c['spend_php_b']:.2f}B"
        for c in cls_items
    }
    triage_chart = render_echarts_card(
        chart_id="ch6b-full-ledger-triage",
        title=f"Chapter 6b chart: Full-ledger AI triage across all {flt['total_projects']:,} projects ({flt['escalated_pct']:.1f}% escalate safely)",
        subtitle="Amber bar shows 5,781 projects whose raw titles omit a concrete physical structure and route safely to human review instead of guessing.",
        aria_label="Interactive horizontal bar chart of full-ledger 6-class AI triage predictions across all 9,855 projects",
        height=max(240, 34 * len(cls_items) + 44),
        option={
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "_barTooltipSuffix": True,
            "_barTooltipMeta": cls_meta,
            "grid": {"left": 168, "right": 64, "top": 24, "bottom": 28},
            "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#F1F5F9"}}},
            "yAxis": {"type": "category", "data": cls_labels, "axisLabel": {"fontSize": 11}},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 20,
                    "data": [
                        {
                            "value": c["project_count"],
                            "itemStyle": {
                                "color": "#D97706" if c["predicted_class"] == "multi_scope_unclear" else "#1B5E9E",
                                "borderRadius": [0, 4, 4, 0],
                            },
                        }
                        for c in cls_items
                    ],
                    "label": {"show": True, "position": "right", "fontSize": 11, "color": "#14171A"},
                }
            ],
        },
    )

    live_res = triage_offline_local(
        project_description=sim_desc.value,
        type_of_work="Construction of Flood Mitigation Structure",
        abc_php=float(sim_abc.value) * 1_000_000,
        contract_cost_php=float(sim_cost.value) * 1_000_000,
        has_psgc_region_mismatch=bool(sim_psgc.value),
    )

    ch6_md = mo.md(
        f"""
    ---

    ## Chapter 6: Rainfall vs spend, and reading `{flt['generic_type_of_work_count']:,}` generic titles safely

    ### Honest rainfall comparison
    Across 8 regional hubs (`2021-2024`), **Region XI (Davao)** recorded the highest average rain (`3,666 mm/yr`) with `PHP 20.53B` in flood-control spending, while **Region III (Central Luzon)** averaged `2,282 mm/yr` and received `PHP 97.30B`. Rainfall alone does not measure flood danger because flat, heavily populated river basins (like Pampanga and Bulacan in Region III) receive massive upstream runoff.

    ### Balanced check (`28.67%` escalated) vs full real ledger (`{flt['escalated_pct']:.2f}%` escalated)
    Because **`{flt['generic_type_of_work_count']:,}` projects (`{flt['generic_type_of_work_pct']:.2f}%`)** carry the vague label `Construction of Flood Mitigation Structure`, our 6-class rules are checked against `{eval_baseline['total_samples']}` rule-derived labels (`{eval_baseline['macro_f1']:.4f}` Macro F1). That shows the rules are stable, not that they are accurate. A separate blind check on 150 other contracts, labeled by an AI model and not yet by a person, is in the web app's ML & AI Lab. Running them across all `{flt['total_projects']:,}` real projects tells the honest operational story:
    - **`{flt['auto_approved_count']:,}` projects (`{flt['auto_approved_pct']:.2f}%`)** auto-approve into concrete structures (`1,392` floodwall/revetment, `1,235` drainage/pumping, `925` slope protection, `404` dike/levee, `118` dredging/desilting).
    - **`{flt['escalated_count']:,}` projects (`{flt['escalated_pct']:.2f}%`)** escalate to human review across four triggers: low confidence `< 80%` (`5,781`), `cost_exceeds_abc` (`770`), high value `>= PHP 100M` (`599`), and `psgc_region_mismatch` (`60`).

    ### Try the 4-trigger classifier live
    """
    )

    verdict_kind = "warn" if live_res["needs_human_review"] else "success"
    reasons = live_res["escalation_reasons"]
    verdict_text = (
        f"**Predicted structure:** `{live_res['predicted_class']}` (Confidence: **{live_res['confidence']:.0%}**)  \n"
        f"**Decision:** {'Escalate to human review' if live_res['needs_human_review'] else 'Auto-approved'}  \n"
        f"**Triggers fired:** `{', '.join(reasons) if reasons else 'None'}`  \n"
        f"**Why:** {live_res['rationale']}"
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
            rainfall_chart,
            triage_chart,
            sim_desc,
            mo.hstack([sim_abc, sim_cost], widths="equal"),
            sim_psgc,
            mo.callout(mo.md(verdict_text), kind=verdict_kind),
            ch6_limit,
            closing_md,
        ]
    )
    return


@app.cell(hide_code=True)
def _():
    # Optional embedded JSON strings populated by `infrapulse export-notebook` for browser WASM builds.
    # Placed at the bottom so `--mode run --show-code` opens directly on the story and charts.
    # When running locally (`marimo run` or `marimo edit`), these stay None and the notebook reads
    # the verified Gold JSON receipts from `data/exports/web/` (or `web/public/data/`).
    embedded_eda_json: str | None = None
    embedded_summary_json: str | None = None
    embedded_eval_json: str | None = None
    return embedded_eda_json, embedded_eval_json, embedded_summary_json


if __name__ == "__main__":
    app.run()
