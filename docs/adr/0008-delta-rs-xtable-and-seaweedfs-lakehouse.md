# 0008: Adopt zero-JVM Delta Lake (delta-rs), Apache XTable Iceberg export, and SeaweedFS S3

**Amendment (2027-01-01, [ADR-0019](0019-remove-seaweedfs-opentofu-and-opa.md)):** SeaweedFS was removed. Delta Lake and the Iceberg export stay.

Plain local Parquet exports in `src/infrapulse/export.py` (originally adopted in [ADR-0002](0002-pydantic-contracts-parquet-lakehouse-and-dq-sla.md)) lack an ACID transaction log, snapshot time travel, schema evolution, and atomic rollback. At the same time, deploying a JVM-based Spark cluster or proprietary cloud object store would violate the project's `$0` free OSS guardrail and break sub-10-second offline CI runs.

We will adopt **Delta Lake OSS** via the Rust-backed, zero-JVM Python binding `delta-rs` (`deltalake`) as the canonical Tier 1 lakehouse table format for Bronze, Silver, and Gold outputs, pair it with **Apache XTable** metadata export so Apache Iceberg readers can query the same Parquet files without duplicating bytes, and use **SeaweedFS** (Apache-2.0) as the opt-in Tier 2 S3-compatible object store under Docker Compose `--profile lakehouse`. Plain Parquet and CSV BI exports remain available for lightweight downstream consumers.

## Considered options

- **Plain Parquet files only:** Simple and zero-overhead, but provides no transaction log, no time travel, and no atomic commit isolation during partial failures.
- **Apache Iceberg primary with JVM Spark or REST catalog required in Tier 1:** Strong open-table governance, but adds a running catalog daemon or JVM dependency to the default offline Tier 1 loop; exporting Iceberg metadata via Apache XTable over `delta-rs` achieves multi-engine interoperability without paying that runtime tax in Tier 1.
- **MinIO for Tier 2 S3 storage:** Widely known, but carries AGPLv3 licensing and recent community-edition packaging restrictions compared with SeaweedFS's permissive Apache-2.0 license and lower memory footprint.

## Consequences

- Tier 1 remains 100% offline, zero-JVM, and fast in CI while gaining real `_delta_log/` ACID commits, version history, and time-travel queries.
- Tier 2 (`--profile lakehouse`) mirrors AWS S3 and Azure ADLS Gen2 with Databricks Delta + UniForm parity on local hardware within roughly 2.0 to 2.5 GB of RAM.
- `src/infrapulse/lakehouse.py` owns Delta writes, time-travel verification, and XTable Iceberg metadata export under `CAP-11`.
