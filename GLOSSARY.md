# InfraPulse PH glossary

Canonical vocabulary for Philippine public flood-control infrastructure, data engineering layers, and applied-AI evaluation in InfraPulse PH. Keep definitions concise and free of implementation details.

## Philippine governance and geography

**ABC (Approved Budget for the Contract)**:
The official upper budget ceiling approved by a government procuring entity before bidding a public works **Contract**.
_Avoid_: Estimate, target price

**Contract**:
An awarded public works agreement identified by a unique `ContractID` under a broader **Flood-control project**.
_Avoid_: Deal, order

**DEO (District Engineering Office)**:
A local field office of the **DPWH** responsible for implementing and supervising public works within a legislative district.
_Avoid_: Branch office, local bureau

**DPWH (Department of Public Works and Highways)**:
The Philippine executive department responsible for planning, designing, constructing, and maintaining national public infrastructure, including flood-control works.
_Avoid_: Public works agency

**Flood-control project**:
A public infrastructure record representing a flood-mitigation work such as a revetment, floodwall, drainage canal, dike, pumping station, or slope-protection structure.
_Avoid_: Ticket, item

**PSGC (Philippine Standard Geographic Code)**:
The official hierarchical coding standard maintained by the Philippine Statistics Authority (PSA) for regions, provinces, cities, municipalities, and barangays.
_Avoid_: Zip code, area code

**PSGC region mismatch**:
A geographic hygiene anomaly where a **Flood-control project** reports a region that conflicts with the official **PSGC** region of its reported province.
_Avoid_: Bad address, location error

**Region key**:
The canonical normalized label for a Philippine administrative region (such as `NCR`, `CAR`, `Region III`, or `Region IV-B`) used to join project, **PSGC**, and rainfall records.
_Avoid_: Region name, area string

## Data engineering and quality

**Bronze layer**:
The raw landing zone that preserves source records as received, tagged with batch metadata and verified against a SHA-256 **Provenance manifest**.
_Avoid_: Staging dump, raw folder

**Column lineage**:
A machine-readable map tracing how each target column in the **Silver layer** and **Gold layer** derives from upstream source fields and transformations.
_Avoid_: Field notes

**Data contract**:
An explicit, versioned schema and quality agreement between a data producer and downstream consumers.
_Avoid_: Informal schema

**DQ gate (Data Quality Gate)**:
The deterministic rule checkpoint between the **Bronze layer** and the **Silver layer** that isolates blocking defects into **Quarantine** and logs non-blocking hygiene findings.
_Avoid_: Cleanup script

**Gold layer**:
The analytics-ready dimensional star schema and aggregated KPI views built from the **Silver layer**.
_Avoid_: Reporting dump

**HHI (Herfindahl-Hirschman Index)**:
A market-concentration measure equal to the sum of squared spend shares across contractors, ranging from near 0 (fragmented) to 10,000 (single contractor monopoly).
_Avoid_: Monopoly score

**Idempotent rerun**:
Re-executing a pipeline batch over the same input without creating duplicate records or corrupting downstream metrics.
_Avoid_: Safe retry

**Provenance manifest**:
A machine-readable record capturing each downloaded source's URL, license, SHA-256 digest, byte size, record count, and UTC timestamp.
_Avoid_: Download log

**Quarantine**:
The isolated table holding source records rejected by blocking **DQ gate** rules so invalid data never enters the **Silver layer** or **Gold layer**.
_Avoid_: Trash table, error log

**Silver layer**:
The cleaned, deduplicated, type-normalized, and **PSGC**-enriched project table promoted from the **Bronze layer**.
_Avoid_: Clean CSV

**SLA gate**:
A numeric quality threshold evaluated during a pipeline run that warns or fails the build when anomaly or quarantine rates cross an agreed limit.
_Avoid_: Soft alert

**Static Gold snapshot**:
A compact, pre-exported JSON bundle derived from the **Gold layer** so the portfolio web app runs interactively on static hosting without a live backend server.
_Avoid_: Mock JSON

**RFC 7807 problem detail**:
A standardized HTTP error response format (`application/problem+json`) carrying machine-readable error type, title, status code, and plain-English detail.
_Avoid_: Raw stack trace

## Applied AI and evaluation

**Confidence calibration**:
The alignment between a model's predicted confidence score and its observed empirical accuracy on labeled data.
_Avoid_: Score tuning

**Evaluation set**:
A stratified, human-labeled dataset of real **Flood-control project** records used to measure classification quality and detect regressions offline.
_Avoid_: Test prompt list

**Human-review queue**:
A persistent triage queue for **Flood-control project** records routed to a human analyst due to low model confidence, high budget variance, or **PSGC region mismatch**.
_Avoid_: Manual bucket

**Macro F1**:
The unweighted mean of per-class F1 scores across all **Work-type taxonomy** categories, giving rare categories equal weight with frequent ones.
_Avoid_: Average accuracy

**Work-type taxonomy**:
The canonical six-class classification of Philippine **Flood-control project** structures (`floodwall_revetment`, `drainage_pumping`, `slope_protection`, `dredging_desilting`, `dike_levee`, `multi_scope_unclear`) used to normalize free-text DPWH descriptions.
_Avoid_: Tag list

## Web interface and visual architecture

**Faceted combobox**:
An accessible search input paired with a live-filtered suggestion list (`role="combobox"` and `role="listbox"`) whose options narrow dynamically against active filters and display exact matching row counts so every selected value returns results.
_Avoid_: Free-text box, raw dropdown

**FOUC (Flash of Unstyled Content)**:
A brief visual flicker where a web page paints default light colors before JavaScript applies a saved dark theme, prevented by reading stored theme state in an inline head script before first paint.
_Avoid_: White flash

**Open Graph card**:
Structured `<meta property="og:*">` tags and a `1200x630` preview image that control how links to the live app or repository render when shared on LinkedIn, X, Slack, or chat apps.
_Avoid_: Link banner
