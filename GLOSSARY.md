# InfraPulse PH glossary

Canonical plain-English vocabulary for Philippine public flood-control infrastructure, data engineering layers, and applied-AI evaluation in InfraPulse PH. Keep definitions concise and free of implementation details.

## Philippine governance, geography, and flood structures

**ABC (Approved Budget for the Contract)**:
The official legal upper budget ceiling approved by a government procuring entity before bidding a public works **Contract**. Under Philippine procurement law (RA 9184 and RA 12009), any bid above this ceiling must be disqualified.
_Avoid_: Estimate, target price

**Contract**:
An awarded public works agreement identified by a unique `ContractID` under a broader **Flood-control project**.
_Avoid_: Deal, order

**DEO (District Engineering Office)**:
A local field office of the **DPWH** responsible for implementing and supervising public works within a legislative district.
_Avoid_: Branch office, local bureau

**Dike (Levee)**:
A raised embankment of packed soil, sand, and clay built parallel to a river, lake, or coast to keep floodwater inside the channel.
_Avoid_: Dirt wall

**DPWH (Department of Public Works and Highways)**:
The Philippine executive department responsible for planning, designing, constructing, and maintaining national public infrastructure, including flood-control works.
_Avoid_: Public works agency

**Dredging (Desilting)**:
Excavating and removing accumulated mud, sand, silt, and debris from a riverbed or waterway so the channel can carry more storm water during typhoons.
_Avoid_: River cleaning

**Flood-control project**:
A public infrastructure record representing a flood-mitigation work such as a **Revetment**, **Floodwall**, drainage canal, **Dike (Levee)**, **Pumping station**, or **Slope protection** structure.
_Avoid_: Ticket, item

**Floodwall**:
A vertical reinforced concrete or masonry wall built along a riverbank or coast to hold back floodwater in dense urban areas where wide sloping earth dikes do not fit.
_Avoid_: Concrete fence

**Original due date**:
The date a contract had to finish when it was signed, without later extensions. An ongoing contract after this date is "past its original due date".
_Avoid_: Late, delayed, overdue (the sources do not record approved extensions)

**PAGASA Yellow Weather Advisory**:
The Philippine weather agency's daily rainfall alert tier triggered when 24-hour accumulated rain reaches 50 to 100 mm, signaling potential flooding in low-lying areas.
_Avoid_: Rain notice

**Procurement bidding**:
The competitive government process where private contractors submit price proposals for a public works project under a published **ABC** ceiling.
_Avoid_: Auction, shopping

**PSGC (Philippine Standard Geographic Code)**:
The official hierarchical coding standard maintained by the Philippine Statistics Authority (PSA) assigning unique codes to every region, province, city or municipality, and barangay.
_Avoid_: Zip code, area code

**PSGC region mismatch**:
A geographic hygiene anomaly where a **Flood-control project** reports a region that conflicts with the official **PSGC** region of its reported province.
_Avoid_: Bad address, location error

**Pumping station**:
A mechanical facility with electric pumps, motors, and floodgates that lifts trapped urban rainwater over a **Floodwall** or **Dike (Levee)** into a river or sea when gravity drainage fails.
_Avoid_: Water motor

**Region key**:
The canonical normalized label for a Philippine administrative region (such as `NCR`, `CAR`, `Region III`, or `Region IV-B`) used to join project, **PSGC**, and rainfall records.
_Avoid_: Region name, area string

**Revetment**:
A permanent protective armor layer (such as boulders, wire gabion baskets, or concrete) laid along a riverbank or dike slope to stop fast currents from eroding soil.
_Avoid_: Bank wall

**Slope protection**:
Structural facings, riprap stone, sheet piles, or vegetation applied to exposed banks and road shoulders to prevent erosion and landslides during heavy rain.
_Avoid_: Hill cover

## Data engineering and quality

**Apache XTable**:
An open-source omni-directional metadata translator that reads a **Delta Lake transaction log** and generates Apache Iceberg or Apache Hudi metadata pointers over the same underlying Parquet data files without duplicating storage bytes.
_Avoid_: Format copy, data duplication

**Audit-Write-Audit-Publish (AWAP)**:
A transactional table-publishing pattern that audits incoming records, writes candidate outputs to an isolated staging table, runs post-write quality and financial reconciliation checks, and atomically swaps or publishes to production only if every check passes.
_Avoid_: Overwrite in place

**Bronze layer**:
The raw landing zone that preserves source records exactly as received, tagged with batch metadata and verified against a SHA-256 **Provenance manifest**.
_Avoid_: Staging dump, raw folder

**Column lineage**:
A machine-readable map tracing how each target column in the **Silver layer** and **Gold layer** derives from upstream source fields and transformation rules.
_Avoid_: Field notes

**Cumulative dimensional table**:
A dimensional table built sequentially across time partitions (such as `infra_year` from `2018` to `2025`) by outer-joining the previous period's accumulated state with the current period's activity into compact arrays or bitmasks, allowing historical trend and retention queries without full-history self-joins.
_Avoid_: Wide summary dump

**Data contract**:
An explicit, versioned agreement specifying required columns, types, and quality rules between a data producer and downstream consumers.
_Avoid_: Informal schema

**Datelist bitmask**:
A compact integer or boolean-array representation inside a **Cumulative dimensional table** encoding which consecutive time periods an entity (such as a contractor) was active, enabling constant-time streak and activity-count calculations.
_Avoid_: Flag string

**Delta Lake transaction log**:
An append-only directory of ordered JSON commit entries (`_delta_log/`) and periodic checkpoints that gives Parquet files ACID transactions, optimistic concurrency control, schema enforcement, and historical time travel.
_Avoid_: File log

**DQ gate (Data Quality Gate)**:
The deterministic rule checkpoint between the **Bronze layer** and the **Silver layer** that isolates blocking defects into **Quarantine** and logs non-blocking hygiene findings.
_Avoid_: Cleanup script

**Gold layer**:
The analytics-ready dimensional **Star schema** and aggregated KPI views built from the **Silver layer**.
_Avoid_: Reporting dump

**HHI (Herfindahl-Hirschman Index)**:
A market-concentration measure equal to the sum of squared spend shares across contractors, ranging from near 0 (many small competing firms) to 10,000 (one single monopoly firm). Scores below 1,500 indicate a fragmented market.
_Avoid_: Monopoly score

**Idempotent rerun**:
Re-executing a pipeline batch over the same input without creating duplicate records or distorting downstream totals.
_Avoid_: Safe retry

**Join fan-out**:
Silent row multiplication caused by joining two tables at mismatched levels of detail (such as joining one contract to 366 daily weather rows), which inflates money totals unless aggregated first.
_Avoid_: Duplicate join bug

**Medallion architecture**:
A three-stage warehouse pattern separating raw receipts (**Bronze layer**), cleaned and checked records (**Silver layer**), and summary analytics tables (**Gold layer**).
_Avoid_: Three-folder setup

**No-op run**:
A refresh that checked every source, found no change in the files or the code, and therefore built nothing. It still records the date of the check.
_Avoid_: Skipped run, empty run

**One Big Table (OBT)**:
A wide, pre-joined analytical serving table built from governed **Gold layer** facts and conformed dimensions so dashboards, exports, and machine-learning queries scan one consistent dataset without repeating joins.
_Avoid_: Unmodeled flat dump

**Open Data Contract Standard (ODCS)**:
A vendor-neutral YAML specification hosted by the Linux Foundation Bitol project for declaring dataset schemas, data types, quality rules, and service-level agreements as versioned code validated at runtime and in CI.
_Avoid_: Informal config YAML

**OpenLineage**:
An open standard for emitting runtime `START`, `COMPLETE`, and `FAIL` job events with input/output dataset schemas and **Column lineage** facets to catalogs and lineage backends such as Marquez.
_Avoid_: Static lineage dict

**Plausibility gate**:
The check that compares new source files with the last published data and stops when the difference is too large. A person can accept one exact file by its SHA-256. The **DQ gate** checks rows inside a file instead.
_Avoid_: Sanity check

**Provenance manifest**:
A machine-readable record capturing each downloaded source's URL, license, SHA-256 fingerprint, byte size, record count, and UTC timestamp.
_Avoid_: Download log

**Quarantine**:
The isolated table holding source records rejected by blocking **DQ gate** rules so mathematically broken data never enters the **Silver layer** or **Gold layer**.
_Avoid_: Trash table, error log

**Reference date**:
The date that the records of the status source describe (`2025-10-27`). It changes only when a person reviews a newer revision.
_Avoid_: Today, as of now

**Reconciliation vs. validation**:
Validation checks individual rows against format, range, or business rules (such as non-negative cost), whereas reconciliation proves cross-layer conservation of totals (such as exact centavo `DECIMAL(18,2)` equality between **Bronze layer** spend and the sum of **Silver layer** plus **Quarantine** spend).
_Avoid_: Row checking only

**Reverse ETL**:
Syncing analyst-approved records or model outputs from operational systems back into the analytical **Gold layer** and evaluation datasets so human corrections improve future reporting and training.
_Avoid_: Manual database patch

**RFC 7807 problem detail**:
A standardized HTTP error response format (`application/problem+json`) carrying machine-readable error type, title, status code, and plain-English explanation.
_Avoid_: Raw stack trace

**Schema drift**:
An unexpected upstream change in source data structure, such as a renamed, missing, or retyped column, that breaks downstream queries unless caught early.
_Avoid_: Column surprise

**Silver layer**:
The cleaned, deduplicated, type-normalized, and **PSGC**-checked project table promoted from the **Bronze layer**.
_Avoid_: Clean CSV

**Slowly Changing Dimension Type 2 (SCD2)**:
A historical tracking pattern that preserves full attribute history by closing an existing versioned row (`valid_to`, `is_current = false`) and inserting a new active version (`valid_from`, `is_current = true`) whenever a tracked field changes across ingestion batches.
_Avoid_: History overwrite

**SLA gate**:
A numeric quality threshold evaluated during a pipeline run that warns or stops the build when anomaly or quarantine rates cross an agreed limit.
_Avoid_: Soft alert

**Star schema**:
An analytical database layout placing measurable event tables (facts, such as contracts or daily rainfall) in the center linked to descriptive lookup tables (dimensions, such as locations, contractors, and dates) to prevent **Join fan-out**.
_Avoid_: Flat table

**Static Gold snapshot**:
A compact, pre-exported JSON bundle derived from the **Gold layer** so the portfolio web app runs interactively on static hosting without a live backend server.
_Avoid_: Mock JSON

**Two-Tier Execution Contract**:
An architectural operating model that keeps Tier 1 (embedded DuckDB, `dbt-duckdb`, zero-JVM `delta-rs`, offline AI/IR evals, static GitHub Pages) `$0`, zero-daemon, and fast for CI and public demos while offering an opt-in Tier 2 Docker Compose stack (`--profile lakehouse` and `--profile observability`) for production cloud parity.
_Avoid_: Local-only hack

**Unity Catalog OSS**:
An open-source (Apache-2.0) multimodal data and AI catalog providing a three-level namespace (`catalog.schema.table`), table metadata discovery, and centralized governance parity with Databricks Unity Catalog. InfraPulse PH evaluated it in `ADR-0012` and does not run it.
_Avoid_: Folder listing

## Applied AI and evaluation

**Confidence calibration**:
The alignment between a model's stated confidence percentage and how often its predictions are actually right on labeled data.
_Avoid_: Score tuning

**Cost-matrix threshold**:
The decision probability cutoff (`tau*`) chosen to maximize net operational value by weighing the assumed cost of a missed high-risk project against the cost of reviewing a false alarm. It is chosen on validation data, never on the test year.
_Avoid_: Arbitrary 0.5 cutoff

**Drift monitoring (PSI and KS)**:
Measuring whether incoming feature or prediction distributions have shifted away from a historical training cohort using the Population Stability Index (PSI) and the two-sample Kolmogorov-Smirnov (KS) statistic.
_Avoid_: Accuracy guesswork

**Evaluation set**:
A stratified set of 150 real **Flood-control project** records with rule-derived labels, used offline to catch changes in classifier behavior. It measures agreement with the rules, not accuracy.
_Avoid_: Test prompt list

**Expected Calibration Error (ECE)**:
A numeric measure of the average gap between a classifier's predicted confidence and its real accuracy across confidence buckets (lower is closer to perfect calibration).
_Avoid_: Error score

**Human-review queue**:
A persistent triage queue for **Flood-control project** records routed to a human analyst due to low model confidence, high contract value, cost exceeding **ABC**, or **PSGC region mismatch**.
_Avoid_: Manual bucket

**Blind sample**:
A random set of contracts labeled without seeing any classifier output, used to estimate accuracy. The current labels come from an AI model and still need a human check.
_Avoid_: Rule-derived labels

**Hybrid search (Reciprocal Rank Fusion)**:
A retrieval strategy that combines exact lexical search (BM25 keyword matching) with semantic vector search (dense embeddings) and merges both ranked lists via Reciprocal Rank Fusion (`1 / (k + rank)`) so neither exact identifiers nor conceptual queries are missed.
_Avoid_: Keyword-only search

**Macro F1**:
The unweighted average of per-class F1 scores across all **Work-type taxonomy** categories, giving rare categories equal weight with common ones.
_Avoid_: Average accuracy

**PR-AUC (Precision-Recall Area Under the Curve)**:
A summary ranking metric measuring precision across all recall levels for imbalanced binary outcomes (such as severe schedule delays), where standard accuracy or ROC-AUC can look misleadingly high.
_Avoid_: Raw accuracy

**SHAP (SHapley Additive exPlanations)**:
A game-theoretic attribution method that breaks a single model prediction into additive per-feature contributions showing which factors pushed a contract's risk score up or down.
_Avoid_: Global feature guess

**Temporal leakage**:
Accidentally giving a predictive model information that would not exist at decision time (such as using actual completion dates to predict delay risk at contract award), inflating offline scores while failing in production.
_Avoid_: Training bonus

**Work-type taxonomy**:
The canonical six-class classification of Philippine **Flood-control project** structures (`floodwall_revetment`, `drainage_pumping`, `slope_protection`, `dredging_desilting`, `dike_levee`, `multi_scope_unclear`) used to normalize free-text DPWH descriptions.
_Avoid_: Tag list

## Statistical analysis and data storytelling

**Benjamini-Hochberg FDR (False Discovery Rate)**:
A multiple-testing adjustment that controls the expected share of false positives when running many statistical comparisons (such as testing all Philippine regions at once) without being overly conservative.
_Avoid_: Raw unadjusted p-values

**Bootstrap confidence interval**:
An uncertainty range estimated by repeatedly resampling observed records with replacement, well suited to skewed metrics such as **Median** contract cost and group ratios where normal-distribution formulas fail.
_Avoid_: Margin of error guess

**Choropleth normalization**:
Expressing map values as rates, shares, or per-project averages rather than raw counts so regions with more contracts or larger populations do not visually dominate the map by size alone.
_Avoid_: Raw count shading

**Completion window**:
The dates between which a project had to finish to appear in the source (`2022-07-01` to `2025-05-30`). Older projects are listed only if they finished late enough to fall inside it, and unfinished projects are never listed.
_Avoid_: Partial reporting

**Coverage bias**:
A distortion caused when a dataset leaves out part of what it seems to cover, so low counts reflect missing records rather than real-world drops. Here the cause is the **Completion window**.
_Avoid_: Data gap guess

**IQR (Interquartile Range)**:
The spread of the middle 50% of values (`Q75 - Q25`), used alongside the **Median** to describe typical variation without being pulled by extreme outliers.
_Avoid_: Normal range

**Local contractor HHI**:
The **HHI (Herfindahl-Hirschman Index)** computed inside a single province, region, or **DEO** to check whether market concentration looks much higher locally than it does nationally.
_Avoid_: Local monopoly score

**MAD (Median Absolute Deviation)**:
The median distance of every value from the dataset's **Median**, providing a stable measure of spread when extreme contracts skew the standard deviation.
_Avoid_: Average error

**Map area bias**:
A visual distortion in geographic maps where physically large provinces or regions draw more attention than small, dense, high-spend regions such as NCR; mitigated by pairing maps with sorted bar charts.
_Avoid_: Map clutter

**Median**:
The exact middle value when all records are sorted from smallest to largest, showing the typical contract even when a few unusually large projects pull the average upward.
_Avoid_: Average

**Mix-rate decomposition**:
A mathematical breakdown separating an overall metric change into true within-group rate shifts, changes in group composition (mix), and their interaction.
_Avoid_: Headline trend assumption

**Outlier sensitivity**:
Comparing metrics with and without extreme values (such as mean versus median or trimmed mean) to measure how much a few unusual records influence a headline number without silently deleting them.
_Avoid_: Dropping bad rows

**Permutation test**:
A nonparametric hypothesis test that shuffles group labels many times to measure how often an observed difference (such as regional delay medians) could occur by chance without assuming a bell curve.
_Avoid_: Assumed t-test

**Right-skewed distribution**:
A data shape where most contracts cluster around smaller or moderate values while a long tail of very expensive projects pulls the mean above the **Median**.
_Avoid_: Lopsided chart

**Scrollytelling**:
A guided reading layout where a sticky chart updates step by step as the reader scrolls through plain-English story sections, degrading cleanly to static stacked content when motion is reduced.
_Avoid_: Scroll animation gimmick

**Simpson's paradox**:
A statistical reversal where a trend appears inside individual subgroups (such as solo vs. joint-venture contracts or regions) but disappears or flips direction when groups are combined without checking composition shifts.
_Avoid_: Aggregation quirk

## Web interface and visual architecture

**Faceted combobox**:
An accessible search input paired with a live-filtered suggestion list (`role="combobox"` and `role="listbox"`) whose options narrow dynamically against active filters and display exact matching row counts so every selected value returns results.
_Avoid_: Free-text box, raw dropdown

**FOUC (Flash of Unstyled Content)**:
A brief visual flicker where a web page paints default light colors before JavaScript applies a saved dark theme, prevented by reading stored theme state in an inline head script before first paint.
_Avoid_: White flash

**html-wasm**:
A static web export format produced by Marimo that bundles a notebook and its frontend runtime so Python cells execute interactively inside the user's browser through **Pyodide** and **WebAssembly (WASM)** without a backend server.
_Avoid_: Static HTML dump

**Open Graph card**:
Structured `<meta property="og:*">` tags and a `1200x630` preview image that control how links to the live app or repository render when shared on LinkedIn, X, Slack, or chat apps.
_Avoid_: Link banner

**Pyodide**:
A distribution of CPython compiled to **WebAssembly (WASM)** that runs Python code directly inside a web browser sandbox with zero server-side compute.
_Avoid_: Browser server

**WebAssembly (WASM)**:
A portable binary instruction format supported by modern web browsers that lets non-JavaScript runtimes such as **Pyodide** execute safely on the client device at near-native speed.
_Avoid_: Plugin, applet
