# ADR-0018: Protect writes and costly endpoints with one API key

- **Status:** Accepted
- **Date:** 2027-01-01

## Context

Anyone who could reach the API could resolve human reviews, start a model retrain, or spend the operator's LLM credit. The OPA policy already says public viewers may read only Gold data, but the API did not enforce it.

## Decision

- An `X-API-Key` header, compared with `INFRAPULSE_API_KEY`, protects: the review queue (read, resolve, audit, sync), the quarantine list, triage that queues a review or calls an LLM, and live retraining.
- The Docker image sets `INFRAPULSE_REQUIRE_API_KEY=1`. Without a key configured, protected endpoints return 503 instead of opening up.
- Local development without either variable stays open.
- Errors sent to clients never include exception text.

## Considered options

- **OAuth or per-user accounts:** Rejected for now. There is one operator and no hosted API.
- **Call OPA on each request:** Rejected for now. It would make the optional Tier 2 stack a requirement.

## Consequences

One shared key cannot tell reviewers apart, so the audit log does not prove who made a decision. Rate limiting is left to the reverse proxy. Revisit both before several people use a hosted API.
