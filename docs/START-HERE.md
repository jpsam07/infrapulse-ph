# Start here: Plain-English guide to InfraPulse PH

InfraPulse PH turns messy Philippine public flood-control spreadsheets into a trustworthy, searchable civic ledger. Between 2018 and 2025, public records from the Department of Public Works and Highways (DPWH) list **9,855 flood-control contracts** worth **PHP 547.60 billion**. This project checks whether those spreadsheet numbers are accurate, figures out what physical structures taxpayers actually funded, compares regional spending against real rainfall, and publishes the results at zero hosting cost.

You do not need prior knowledge of Philippine public works or data engineering to follow this guide. Every technical term is explained in everyday language before it is used. For quick word lookups, see [GLOSSARY.md](../GLOSSARY.md).

## The real-world question

Typhoons and monsoon rains cause severe flooding across the Philippines every year. Citizens, journalists, and budget reviewers want answers to four basic questions:

1. **Can we trust the raw public spreadsheets?** Or do date errors, missing towns, and wrong province labels quietly break the totals?
2. **What physical structures did the money actually buy?** Did funds go to floodwalls, pumping stations, river dredging, or slope protection?
3. **Does a single contractor dominate the national budget?** Or is the work spread across thousands of firms?
4. **Does spending match heavy rainfall?** Do the rainiest regions get the largest flood-control budgets?

InfraPulse PH answers all four questions using 100% free open-source tools and real public government and weather records.

## The three public datasets

InfraPulse PH combines three free datasets so spending, geography, and weather can cross-check one another:

| Dataset | Plain-English meaning | Size in this repo | Why we need it |
|---|---|---|---|
| **BetterGov.PH DPWH Flood-Control CSV** (MIT License) | A public ledger of government flood-control contracts listing project title, budget ceiling, awarded price, dates, contractor name, and reported location. | `9,855` contracts (`2018` to `2025`) | Tells us how much money was awarded, to which contractor, and what the project claims to build. |
| **PSA PSGC Open API** (Official Philippine code) | The national address book run by the Philippine Statistics Authority (PSA) that assigns one official code to every Region, Province, City/Municipality, and Barangay. | `17` regions, `81` provinces | Acts as an official map check so impossible region-and-province pairs get caught automatically. |
| **Open-Meteo Historical Weather Archive** (CC BY 4.0) | Daily historical rainfall totals across 8 major Philippine regional hubs from 2021 to 2024. | `11,688` daily rows | Lets us compare multi-year flood-control spending against actual annual rain and heavy-rain days. |

## Six physical flood-control structures explained plainly

Nearly two-thirds of raw DPWH records (`6,352` of `9,855`, or `64.5%`) share a single vague label: `Construction of Flood Mitigation Structure`. That label hides what was physically built. InfraPulse PH reads each contract's free-text description and sorts it into six real-world structure types:

1. **Revetment (`floodwall_revetment`):** A heavy protective armor layer made of stacked boulders, wire stone baskets (gabions), or concrete placed along a sloping riverbank so fast river water does not wash away the soil.
2. **Floodwall (`floodwall_revetment`):** A tall vertical concrete wall built along a river or coast in crowded cities where wide earthen embankments do not fit.
3. **Pumping station and drainage (`drainage_pumping`):** Underground storm drains, floodgates, and large electric pumps that lift trapped rainwater out of low-lying streets and push it over a floodwall when the river outside is already higher than the city.
4. **Slope protection (`slope_protection`):** Concrete facings, riprap stone walls, steel sheet piles, or vegetation anchoring steep banks and roadsides so heavy rain does not cause landslides.
5. **Dredging and desilting (`dredging_desilting`):** Scooping accumulated mud, sand, and debris out of a shallow riverbed so the channel can hold more storm water before overflowing.
6. **Dike or levee (`dike_levee`):** A wide, raised embankment of packed soil and clay built parallel to a river or coast to keep floodwater inside the channel.

When a project description combines several of these works or stays too vague to tell, the classifier assigns `multi_scope_unclear` and routes it to a human reviewer.

## Four Philippine public-sector rules behind every warning badge

Every warning flag in InfraPulse PH traces to an official Philippine standard or economic measure:

- **Approved Budget for the Contract (`ABC`):** Under Philippine procurement law (Republic Act No. 9184 Section 31, continued in Republic Act No. 12009), the `ABC` is the strict legal maximum price the government can accept for a public works bid. Any bid above the `ABC` must be disqualified outright. InfraPulse PH finds **770 contracts** where the reported awarded cost exceeds the `ABC`: **509** are tiny centavo/rounding overages (`0.00%` rounded), **145** sit within `+1%`, and **116** exceed `ABC` by more than `+1%` (`PHP 6.07B`, topped by `22JA0038` at `+7.72%` and `23I00087` at `+3.26%`). Separately, **109 multi-component ContractIDs** (such as `23FA0034`) repeat one parent `ABC` across sub-rows. None of these flags automatically prove wrongdoing, but they are objective audit signals worth inspecting.
- **PSA `PSGC` map conflict:** Every Philippine province officially belongs to exactly one administrative region under PSA's Philippine Standard Geographic Code. InfraPulse PH checks every contract's reported region against its province's official PSGC region and flags **60 mismatches**.
- **PAGASA `50 mm` daily rainfall mark:** The Philippine weather agency (PAGASA) issues a **Yellow Weather Advisory** when 24-hour accumulated rainfall reaches **50 to 100 mm**, warning that flooding is possible in low-lying areas (`100 to 200 mm` is Orange; over `200 mm` is Red). That official standard is why InfraPulse PH counts heavy-rain days at `>= 50 mm`.
- **Herfindahl-Hirschman Index (`HHI`):** A standard economic score from `0` (many small competing firms) to `10,000` (one single monopoly firm). Any score under `1,500` indicates a competitive market, `1,500` to `2,499` is moderately concentrated, and `2,500+` is highly concentrated. Nationally, DPWH flood-control contracts score **`28.99`** (the #1 firm holds `1.51%`, and the top 5 combined hold `6.34%`). Zooming into local provinces with at least 20 contracts flips the picture: **4 markets cross `2,500`** (`MUNTINLUPA CITY` `3,055.6`, `APAYAO` `2,834.0`, `IFUGAO` `2,570.1`, `LAS PIÑAS CITY` `2,530.8`).

## Life of one real contract: tracing `24EE0036` from raw CSV to dashboard

Engineering terms like *Bronze*, *DQ Gate*, *Silver*, *Gold*, and *Human-in-the-Loop* make immediate sense when you watch **one real contract** move through the system.

Look at actual DPWH contract **`24EE0036`** (global ID `10ebced6-f95c-4190-bd69-e010457825a3`):

### Step 1: What arrives in the raw public CSV

In `data/raw/bettergov_flood_control.csv`, contract `24EE0036` looks like this:

- **Project description:** `Construction of Flood Control Structure along Tulariquin River (RS), Roxas, Palawan`
- **Reported region:** `Region IV-B` (MIMAROPA, where Palawan is located)
- **Reported province and municipality:** `Province = ISABELA`, `Municipality = ROXAS (ISABELA)`
- **Dates inside this single row:**
  - `StartDate`: `05/20/2024` (US month/day/year text)
  - `CompletionDateOriginal`: `1734652800000` (13-digit Unix timestamp in milliseconds)
  - `CompletionDateActual`: `2024-12-11` (ISO year-month-day text)
- **Money:** `ABC = PHP 48,249,976.12`, `ContractCost = PHP 48,249,914.40`
- **Work type label:** `Construction of Flood Mitigation Structure` (the generic catch-all label)

Notice what went wrong in the raw government file: there is a town named **Roxas in Palawan** (Region IV-B) and a different town named **Roxas in Isabela** (Region II, hundreds of kilometers north). Someone picked `ROXAS (ISABELA)` instead of `ROXAS (PALAWAN)`, mixing up two provinces. Meanwhile, all three date columns use three different formats, so ordinary date subtraction fails.

### Step 2: Acquisition and Bronze landing (`fetch.py` -> `contracts.py` -> `warehouse.py`)

1. `fetch.py` downloads the raw files and records a **SHA-256 fingerprint** (a cryptographic checksum proving nobody altered the file) in `data/raw/manifest.json`.
2. `contracts.py` checks that all required CSV column names still exist before loading a single row. If an upstream website renames a column, the pipeline stops immediately instead of quietly loading blank values.
3. `warehouse.py` copies `24EE0036` verbatim into the **Bronze layer** (`bronze_flood_projects`) tagged with a `batch_id`. Bronze is the permanent receipt of what arrived.

### Step 3: The 6-rule Data Quality Gate (`warehouse.py`)

The DQ gate splits problems into two buckets:

- **Blocking errors -> Quarantine (`quarantine_projects`):** Missing primary ID, duplicate `GlobalID`, zero/negative money, or a completion date earlier than the start date. Those break arithmetic, so they are blocked from analytics.
- **Hygiene audit signals -> Silver with flags (`silver_flood_projects` + `dq_findings`):** Missing municipality, `ContractCost > ABC`, or PSA PSGC region mismatch. Those are real public-sector anomalies, so we keep the row and attach an explicit flag.

For `24EE0036`:
- All three dates normalize cleanly to ISO format (`2024-05-20`, `2024-12-20`, `2024-12-11`), giving a schedule variance of `-9` days (finished 9 days early).
- The PSGC check compares `Region IV-B` against Isabela's official PSGC region (`Region II`), sets `has_psgc_region_mismatch = true`, and logs a `WARN` row in `dq_findings`.

### Step 4: Gold Star Schema (`warehouse.py` and `dbt/`)

`24EE0036` joins into the **Gold layer** (`fact_flood_projects` plus lookup tables for locations, contractors, and dates). Storing projects (1 row per contract) separately from daily weather (1 row per region per day) prevents **join fan-out**: on Region III's 2024 contracts alone, naively joining contracts straight to 366 daily weather rows inflates real spend from **PHP 35.25 billion** to **PHP 12.90 trillion** (366x double-counting).

### Step 5: AI Triage and 4-Trigger Human Review (`triage.py`)

Because `24EE0036` carries the vague `Construction of Flood Mitigation Structure` label and its description does not name a specific structure like "revetment" or "pumping station", the offline classifier assigns `multi_scope_unclear` at low confidence (`< 80%`). Combined with `has_psgc_region_mismatch = true`, two of the four human-review triggers fire, routing `24EE0036` into `human_review_queue` so a person reviews it instead of letting software guess.

Compare that with a second real contract, **`23I00087`** (Tigbao River, Tacloban City, Leyte): its awarded cost (**PHP 110.97M**) exceeds both its legal `ABC` ceiling (**PHP 107.47M**, `+3.26%`) and the **PHP 100M** high-value audit threshold, routing it to human review even if a model were confident about its category.

### Step 6: Serving the result (`export.py`, `eda.py`, `api.py`, `web/`)

`export.py` and `eda.py` write partitioned Parquet files for BI tools and compact Gold JSON files (`summary.json`, `eda.json`, `projects.json`, `dq.json`, `eval.json`, `lineage.json`, `~1.2 MB` gzipped) for the free GitHub Pages web app, which opens on a 6-chapter accessible sticky `Story` tab backed by the same DuckDB receipts as the Marimo notebook. `api.py` exposes the same warehouse over FastAPI `/api/v1`.

## Where to go next

1. **See the real data break and recover step by step:** Open the in-app **Story** tab (`web/`), open the [live interactive Marimo WASM notebook](https://jpsam07.github.io/infrapulse-ph/notebook/) (with 9 interactive Apache ECharts charts and visible Python code), or run [notebooks/01_flood_control_story.py](../notebooks/01_flood_control_story.py) locally (`uv run marimo run notebooks/01_flood_control_story.py`).
2. **Understand every architectural tradeoff:** Read [docs/WHY-AND-HOW.md](WHY-AND-HOW.md).
3. **Prepare for technical and system-design interviews:** Read [docs/INTERVIEW-PLAYBOOK.md](INTERVIEW-PLAYBOOK.md).
4. **Look up any term in one sentence:** Check [GLOSSARY.md](../GLOSSARY.md).
