# InfraPulse PH knowledge base

This directory implements a Karpathy-style LLM wiki for grounded, compounding project knowledge.

## Directory layout

- `raw/<topic>/`: Immutable source snapshots collected with source URL or command origin, collection date, and publication date. Never edit after ingest.
- `wiki/<topic>/<article>.md`: Compiled knowledge articles, strictly one topic directory deep. Every non-archive article links to its backing `raw/` snapshot(s) in a `> Raw:` header line.
- `wiki/index.md`: Global catalog of compiled articles grouped by topic.
- `wiki/log.md`: Append-only operational log of ingests, archived queries, and lint passes.
- `scratch/` and `private/`: Gitignored working space for temporary notes or sensitive local scratchpads.

## Grounding invariant

Every load-bearing number, ISO date, and direct quote in `wiki/` must appear verbatim in the body of the `raw/` file(s) linked by that article's `> Raw:` header.

Verify grounding mechanically with:

```bash
python3 /Users/joaquinsamson/.agents/skills/karpathy-llm-wiki/scripts/check_evidence.py .knowledge
```
