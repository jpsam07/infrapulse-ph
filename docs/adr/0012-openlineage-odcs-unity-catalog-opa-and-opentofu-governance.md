# 0012: Adopt OpenLineage, ODCS YAML, Unity Catalog OSS, OPA, and OpenTofu as the FOSS governance plane

**Amendment (2027-01-01, [ADR-0019](0019-remove-seaweedfs-opentofu-and-opa.md)):** OPA and OpenTofu were removed. OpenLineage and ODCS stay.

In Phases 3 to 9, dataset schemas and SLA thresholds were hardcoded in Python (`src/infrapulse/contracts.py`), lineage was emitted as a static dictionary (`src/infrapulse/lineage.py`), and access-control or infrastructure definitions had no executable policy or IaC layer. Enterprise data platforms expect declarative contracts, runtime lineage events, catalog discovery, policy-as-code tests, telemetry, and reproducible infrastructure.

We will adopt a minimum viable 100% FOSS governance plane split cleanly across our Two-Tier Execution Contract. In Tier 1 (offline, zero-daemon), contracts move to versioned **Open Data Contract Standard (ODCS)** YAML (`contracts/bettergov_flood_control.odcs.yaml`), pipeline runs emit runtime **OpenLineage** JSON events (`START`, `COMPLETE`, `FAIL` with schema and column-lineage facets), **OPA** Rego policies (`policies/opa/`) are unit-tested against role-based access and column-masking rules, FastAPI exposes **OpenTelemetry** spans and **Prometheus `/metrics`**, and **OpenTofu** HCL (`infra/opentofu/`) defines SeaweedFS buckets and least-privilege policies. In Tier 2 (`--profile governance`), opt-in containers run **Unity Catalog OSS** (`infrapulse.silver.*` three-level namespace), **Marquez** (OpenLineage UI), an OPA server, and Prometheus.

**Amendment (2026-12-31, `ADR-0013`):** The profile is now `--profile observability` (`make observability-up`) and runs Marquez, OPA, and Prometheus. The Unity Catalog OSS container was removed because nothing registered tables in it.

## Considered options

- **Run Unity Catalog OSS, Marquez, OPA, and Prometheus in the default profile:** Increases baseline RAM past 4 GB and slows local iteration for contributors who only need the core lakehouse.
- **Keep custom Python lineage and contract classes:** Lower initial effort, but non-standard formats cannot interoperate with OpenLineage consumers, Marquez, or Bitol ODCS tooling.
- **Use Terraform instead of OpenTofu:** Terraform's BSL 1.1 license is not OSI-approved FOSS; OpenTofu (MPL-2.0) preserves our 100% free OSS license guardrail.

## Consequences

- Every governance artifact (ODCS YAML, OpenLineage JSON schema, OPA Rego tests, OpenTofu HCL validation, and chaos failure-injection tests) is verified offline in Tier 1 CI.
- Contributors opt into the full live governance UIs only when needed via `make governance-up` (`--profile lakehouse --profile governance`).
- `CAP-14` owns the governance emitter, policies, IaC module, and chaos test suite.
