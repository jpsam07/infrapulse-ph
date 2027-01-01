# ADR-0019: Remove SeaweedFS, OpenTofu, and OPA from Tier 2

- **Status:** Accepted
- **Date:** 2027-01-01

## Context

[ADR-0013](0013-dbt-gold-semantic-serving-and-closed-loop-feedback.md) says every running container must take part in a real read or write. SeaweedFS and OPA never did. No application code stored a file in SeaweedFS or asked OPA for a decision. The OpenTofu code existed only to create SeaweedFS buckets.

The data is small and changes rarely: 9,855 projects that fit on one disk, read by one operator's pipeline.

## Decision

- Remove the SeaweedFS and OPA containers, `infra/opentofu/`, and `policies/opa/`.
- Files stay under `data/`. The API key ([ADR-0018](0018-api-key-for-protected-endpoints.md)) keeps protecting reviews, quarantine, and costly endpoints.
- This replaces the SeaweedFS part of [ADR-0008](0008-delta-rs-xtable-and-seaweedfs-lakehouse.md), the OPA and OpenTofu parts of [ADR-0012](0012-openlineage-odcs-unity-catalog-opa-and-opentofu-governance.md), and the service list in ADR-0013.

## Considered options

- **Publish the Delta tables to SeaweedFS:** Works with `delta-rs`, but creates a second copy on the same disk that nothing reads. It would not protect against losing that disk.
- **Ask OPA on every API request:** Needs user identities first. Today there is one key and no roles.
- **Keep both as examples:** Rejected because each one still needs upgrades and security fixes, and the docs would describe controls that do not exist.

## Consequences

The project no longer demonstrates object storage, infrastructure as code, or policy as code. Bring object storage back when a second machine needs the tables, and policies back together with per-user accounts.
