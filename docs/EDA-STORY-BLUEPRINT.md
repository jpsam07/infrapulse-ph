# Flood-control EDA narrative blueprint

This document defines the six-chapter story structure, chart specifications, plain-English copy, deep links, and honesty boundaries shared by the Marimo notebook (`notebooks/01_flood_control_story.py`) and the web `Story` tab (`web/src/views/StoryView.tsx`). Every number traces to `web/public/data/eda.json` and [ADR-0006](adr/0006-phased-eda-storytelling-and-accessible-scrollytelling.md). Project context and ethical rules live in [EDA-STORY-CONTEXT.md](EDA-STORY-CONTEXT.md).

## Chapter map

| Chapter | Human question | Narrative shape | Main visual (sticky chart) | Deep-link target in web app |
|---|---|---|---|---|
| 1. What is in the ledger? | How big is the public flood-control dataset, and which years are complete? | Situation, complication, resolution | Year-by-year bar chart (`2018-2025`) with partial-year callouts (`2018-2020`, `2025`) | `Overview` tab |
| 2. Where raw spreadsheets break | What concrete errors distort naive Excel or flat-table analysis? | Contract trace (`24EE0036`) + pipeline choreography | 3-date-format audit + PSGC mismatch breakdown (`60` rows) + `366x` join fan-out comparison | `Data Quality` tab |
| 3. Follow the money and the ceiling | How much does a typical contract cost, and why do 770 exceed the legal `ABC`? | Situation, complication, resolution | Bimodal cost histogram (`25M-50M` and `75M-100M` peaks) + `ABC` variance buckets (`509` rounding vs `116` > `+1%` vs `109` multi-component packages) | `Projects` filtered to `Over ABC` |
| 4. Follow the clock | Do flood-control projects finish on time, or years late? | Distribution + extreme contract trace (`18EB0118`) | Schedule variance histogram (`4,182` early, `186` on time, `5,483` late, `291` > 180 days late) | `Projects` explorer |
| 5. Who builds it, and where? | Does national competition hide local contractor concentration? | Contrast (national vs local) | National HHI (`28.99`) vs top 12 local province HHI bars (`MUNTINLUPA CITY` `3055.6`, `APAYAO` `2834.0`, `ABRA` `2399.6`) + Joint Venture vs Solo median cost | `Projects` filtered by province/region |
| 6. Rain, spend, and 6,352 vague titles | Does spending track rainfall, and how do AI plus humans read generic project labels safely? | Choreography (weather + AI + 4-trigger review) | Dual visual toggle: 8-hub Rainfall vs Spend scatter + Full-ledger AI triage bar chart (`6,265` escalated / `63.57%` vs `3,590` auto-approved) | `AI Triage Lab` tab |

## Simplified-English chapter script

### Chapter 1: Reading PHP 547.60B in public flood-control records (and checking which years are complete)

- **Takeaway first:** Between 2018 and 2025, public DPWH records list `9,855` flood-control contracts worth `PHP 547.60B` across `2,409` normalized contractors, yet `92.9%` of those rows (`9,154` contracts) fall inside `2022-2024`.
- **Plain-English narrative:** Before charting any trend, a careful analyst checks whether every year has complete records. Years `2018` (`7` rows), `2019` (`3`), `2020` (`36`), and `2025` (`35`) hold less than `1%` of the dataset each. A chart that draws a smooth line from `2023` (`PHP 203.22B`) down to `2025` (`PHP 1.45B`) would trick readers into thinking flood funding vanished, when the real reason is partial reporting. Across the `9,855` contracts, `9,852` match their `funding_year` to their `infra_year`.
- **Plain-English terms defined inline (`TermExplainer`):** `Coverage bias`, `DPWH`, `Static Gold snapshot`.
- **What this data cannot prove:** Low totals in `2018-2020` and `2025` reflect partial public reporting, not real national budget cuts.

### Chapter 2: Four concrete ways raw public spreadsheets break naive math

- **Takeaway first:** Every single complete row mixes three incompatible date formats, `666` rows (`6.76%`) omit a municipality, `60` rows list impossible province-region pairs, and a naive join to daily rainfall inflates Region III's 2024 spend `366x` from `PHP 35.25B` to `PHP 12.90T`.
- **Plain-English narrative:** Out of 21 raw columns in the latest Bronze batch (`9,855` rows), only two have missing values: `municipality` (`666`) and `completion_date_original_raw` (`4`). Yet date columns fail standard spreadsheet subtraction on every row because `StartDate` uses US `MM/DD/YYYY` (`9,855` rows), `CompletionDateOriginal` uses 13-digit Unix milliseconds (`9,851` rows), and `CompletionDateActual` uses ISO `YYYY-MM-DD` (`9,855` rows). Geography fails in two distinct ways across `60` PSGC mismatches: `26` stem from BARMM provinces still logged under `Region IX` (`13`) or `Region X` (`13`), while `33` sit under `Region IV-B` pointing to provinces elsewhere. Real contract `24EE0036` shows both bugs in one row: the project builds along Tulariquin River in **Roxas, Palawan** (`Region IV-B`), yet someone selected `ROXAS (ISABELA)` (`Region II`). Instead of deleting these `1,496` audit findings, InfraPulse PH keeps them visible in Silver with flags while reserving Quarantine strictly for math-breaking errors.
- **Plain-English terms defined inline (`TermExplainer`):** `PSGC`, `Join fan-out`, `Quarantine`, `Bronze layer` / `Silver layer`.
- **What this data cannot prove:** A PSGC mismatch or missing municipality is a clerical or administrative reporting error until field records show otherwise.

### Chapter 3: Bimodal contract sizes, tight ABC clustering, and the 109 multi-component packages

- **Takeaway first:** Typical contracts sit at a median of `PHP 48.99M` (mean `PHP 55.57M`, 5% trimmed mean `PHP 52.56M`, IQR `PHP 60.80M`, MAD `PHP 28.21M`), with spending piling into two sharp brackets: `PHP 25M-50M` (`3,365` contracts, `PHP 143.76B`) and `PHP 75M-100M` (`2,295` contracts, `PHP 211.11B`).
- **Plain-English narrative:** Averages hide the shape of public spending. Almost `39%` of total funding sits inside the `PHP 75M-100M` band right below the `PHP 100M` threshold. Against the legal Approved Budget for the Contract (`ABC`), the median bid lands at `-0.01%`, and `1,777` contracts (`18.03%`) match `ABC` to the exact centavo. Looking closely at the `770` contracts (`7.81%`) where awarded cost exceeds `ABC` separates two very different groups: `509` are tiny centavo or rounding overages (`0.00%` rounded), `145` sit between `0.005%` and `+1%`, and `116` exceed `ABC` by more than `+1%` (`PHP 6.07B`, topped by `22JA0038` at `+7.72%` and `23I00087` at `+3.26%`). At the opposite extreme, `-97.52%` on `23FA0034` (Baybay Seawall, Albay) is a data-structure quirk, not a 97% discount: `109` ContractIDs split one parent `ABC` across multiple sub-projects. The three rows of `23FA0034` (`PHP 2.94M`, `PHP 19.30M`, and `PHP 96.50M`) add up to the exact `PHP 118.74M` parent `ABC`.
- **Plain-English terms defined inline (`TermExplainer`):** `ABC`, `Median`, `IQR`, `MAD`, `Outlier sensitivity`, `Right-skewed distribution`.
- **What this data cannot prove:** Bids landing near or slightly above `ABC` are objective procurement audit signals, not legal findings of overpricing or collusion.

### Chapter 4: Follow the clock (`5,483` late completions, stretching up to 4.5 years)

- **Takeaway first:** Out of `9,851` contracts with target dates, `5,483` (`55.66%`) finished late, `4,182` (`42.45%`) finished early, and `186` (`1.89%`) finished on the exact target day.
- **Plain-English narrative:** The median contract finished `1` day late, while the average reads `-10.3` days early because `2,531` contracts (`25.68%`) finished more than 30 days ahead of schedule (up to `327` days early). Most late projects (`4,572`, or `46.39%`) slipped by 1 to 30 days, yet `620` took 1 to 6 months extra and `291` (`PHP 12.44B`) ran more than 6 months behind schedule. The four longest delays in the ledger (`18EB0118` at `+1,628` days or 4.5 years late, plus `18EB0112`, `18EB0114`, and `18EB0117`) all began on `2018-04-20` in Occidental Mindoro (`Region IV-B`) and finished between late 2022 and early 2023.
- **Plain-English terms defined inline (`TermExplainer`):** `Median`, `Schedule variance`.
- **What this data cannot prove:** Public contract dates do not record why a project was delayed (weather suspensions, right-of-way disputes, pandemic shutdowns, or contractor performance).

### Chapter 5: National competition (`HHI = 28.99`) hides high local concentration

- **Takeaway first:** Nationally, no single firm controls flood-control spending (`HHI = 28.99`; top firm holds `1.51%`). Zooming into provinces with at least 20 contracts flips the picture: four provinces and cities cross the `2,500` highly concentrated threshold, and joint ventures win contracts `60%` larger at the median than solo firms.
- **Plain-English narrative:** Looking only at national totals creates a statistical illusion. Inside `MUNTINLUPA CITY` (`HHI = 3,055.6`, `21` projects), `APAYAO` (`2,834.0`, `34` projects), `IFUGAO` (`2,570.1`, `27` projects), and `LAS PIÑAS CITY` (`2,530.8`, `30` projects), one contractor holds between `46.2%` and `52.5%` of total local spend. Larger provincial markets also show moderate concentration (`1,500` to `2,499`), including `ABRA` (`2,399.6`, `105` projects worth `PHP 7.65B` across just `12` unique contractors) and `BUKIDNON` (`1,939.2`, `110` projects worth `PHP 7.70B`). Meanwhile, joint ventures (`1,347` contracts, `19.34%` of national spend at `PHP 105.93B`) carry a median value of `PHP 77.16M` compared to `PHP 48.25M` for solo firms (`8,508` contracts), with a slightly higher over-ABC rate (`8.76%` vs `7.66%`). Every single coordinate (`9,855` of `9,855`) lands inside the Philippines bounding box (`lat` `5.77` to `20.46 N`, `lon` `117.06` to `126.57 E`), though up to `10` contracts share one site pin (`9.56847, 123.3206` in Cebu).
- **Plain-English terms defined inline (`TermExplainer`):** `HHI`, `Local contractor HHI`, `Joint venture`.
- **What this data cannot prove:** High local HHI in remote or mountainous provinces (such as Apayao, Ifugao, or Abra) can reflect a small pool of licensed local contractors able to mobilize heavy equipment, rather than anti-competitive behavior.

### Chapter 6: Rainfall vs spend, and reading `6,352` generic titles safely with AI and humans

- **Takeaway first:** Across 8 regional weather hubs (`2021-2024`), the wettest hub (`Region XI`, `3,666 mm/yr`) received `PHP 20.53B` while `Region III` (`2,282 mm/yr`) received `PHP 97.30B`. Separately, because `6,352` contracts (`64.45%`) share one vague work-type label, our evaluated AI triage routes `6,265` of `9,855` full-ledger contracts (`63.57%`) to human review instead of guessing.
- **Plain-English narrative:** Comparing Open-Meteo daily rain and PAGASA `>= 50 mm` heavy-rain days against multi-year spending raises practical budget questions, while reminding readers that flat, populated river basins (like Pampanga and Bulacan in Region III) flood from upstream mountain runoff even when local rain is lower. To unpack what taxpayers actually built behind `Construction of Flood Mitigation Structure`, our 6-class classifier scores `0.9802` Macro F1 on `150` hand-labeled real contracts (`28.67%` escalation on that balanced set, with all `3` errors safely downgraded below `80%` confidence). Running that exact model across all `9,855` contracts tells an honest operational story: `3,590` contracts (`36.43%`) auto-approve into concrete structures (`1,392` floodwall/revetment, `1,235` drainage/pumping, `925` slope protection, `404` dike/levee, `118` dredging/desilting), while `6,265` (`63.57%`) escalate to humans because `5,781` (`58.66%`, `PHP 337.69B`) genuinely omit the physical structure in their title, alongside `770` over-ABC, `599` high-value (`>= PHP 100M`), and `60` PSGC mismatch triggers.
- **Plain-English terms defined inline (`TermExplainer`):** `PAGASA Yellow Weather Advisory`, `Macro F1`, `Expected Calibration Error (ECE)`, `Human-review queue`.
- **What this data cannot prove:** Rainfall alone does not measure flood risk, and an automated text classifier cannot infer a missing physical structure without reading engineering plans or Bills of Quantities.

## Storytelling refusal check (alignment gate)

1. **No smoothed fake arcs:** Partial years (`2018-2020`, `2025`), rounding-only over-ABC rows (`509`), multi-component packages (`109`), and full-ledger AI escalation (`63.57%`) stay explicit.
2. **No invented tension:** Every complication comes straight from verified DuckDB queries in `web/public/data/eda.json`.
3. **No story substituted for proof:** Every chapter pairs plain-English copy with an interactive chart, exact counts, and verifiable public DPWH contract IDs.
4. **No forced hero's journey:** Steady distributions, contrasts (national vs local HHI), and pipeline choreography keep their natural shape.
5. **No hidden caveats:** Each of the six chapters ends with a dedicated `What this data cannot prove` boundary.
