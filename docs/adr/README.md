# Architecture decision records

Architecture decision records (ADRs) capture *why* hard-to-reverse technical and product choices were made. Code remains the source of truth for *what* the system does.

## When to add an ADR

Create an ADR only when all three criteria hold:

1. **Hard to reverse:** Changing direction later carries meaningful rework.
2. **Surprising without context:** A future reader would ask why this path was chosen.
3. **Real tradeoff:** Genuine alternatives existed and were evaluated.

## Naming and format

- Files live in `docs/adr/` with sequential four-digit prefixes: `0001-short-slug.md`, `0002-short-slug.md`.
- Keep each ADR concise: context, decision, and rationale in 1 to 3 short paragraphs, plus optional **Considered options** and **Consequences** sections when non-obvious.
- When a decision is superseded, write a new ADR referencing the old option under **Considered options** and remove or mark the superseded ADR clearly.

## Decision index

| ID | Title | Status | Date |
|---|---|---|---|
| (none yet) | Phase 2 `/grill-with-docs` decisions will populate `0001+` | Planned | Pending Phase 2 |
