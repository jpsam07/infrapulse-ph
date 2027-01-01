# InfraPulse PH agent instructions

This file is the root operating contract for every contributor and coding agent working in `infrapulse-ph`. Keep it concise and tool-agnostic.

## Startup reading order

Read these three files first (combined budget stays under 500 lines):

1. `AGENTS.md` (this contract)
2. [conductor/tracks.md](conductor/tracks.md) (active milestones and status)
3. [.knowledge/wiki/index.md](.knowledge/wiki/index.md) (grounded project knowledge)

Load deeper docs only when the task enters their scope:

- Product scope, personas, KPIs, and non-goals: [PRODUCT.md](PRODUCT.md)
- Plain-English tutorial, tradeoffs, methodology, and findings: [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md), [docs/DESIGN-TRADEOFFS.md](docs/DESIGN-TRADEOFFS.md), [docs/METHODOLOGY.md](docs/METHODOLOGY.md), [docs/FINDINGS.md](docs/FINDINGS.md)
- Module boundaries, ownership, and build DAG: [CAPABILITY-MAP.md](CAPABILITY-MAP.md)
- Canonical domain vocabulary: [GLOSSARY.md](GLOSSARY.md)
- UI design system and WCAG rules: [DESIGN.md](DESIGN.md)
- Branching, commits, and promotion policy: [docs/GIT-WORKFLOW.md](docs/GIT-WORKFLOW.md)
- Skill routing by domain: [docs/SKILL-ROUTING.md](docs/SKILL-ROUTING.md)
- Architecture decision records: [docs/adr/README.md](docs/adr/README.md)
- Current programme, its gates, and its phases: [conductor/production-grade-prompt.md](conductor/production-grade-prompt.md)

## Source-of-truth precedence

When two documents conflict, resolve in this order:

1. Passing code and tests under `src/` and `tests/`
2. Accepted ADRs in `docs/adr/`
3. Root authorities (`PRODUCT.md`, `CAPABILITY-MAP.md`, `DESIGN.md`, `GLOSSARY.md`)
4. Compiled wiki articles in `.knowledge/wiki/` (backed by immutable `.knowledge/raw/` evidence)
5. `conductor/` summaries and `README.md`

Never duplicate a rule across two files. Link to the owning file instead.

## Non-negotiable guardrails

- **100% free OSS stack:** Never require paid cloud accounts, paid APIs, or paid SaaS to run, test, or host the demo. Map enterprise cloud patterns to free OSS equivalents in `docs/ARCHITECTURE.md`.
- **Real public data only:** Use BetterGov.PH DPWH flood-control CSV (MIT), PSA PSGC API, and Open-Meteo Historical Archive (CC BY 4.0). Commit only compact real-row test fixtures so CI runs 100% offline with zero API keys.
- **Hard privacy boundary:** Never copy code, data, metrics, or private details from any other local repository. Author every InfraPulse PH artifact fresh.
- **Raw and binary artifacts stay untracked:** Keep downloaded raw datasets, `.duckdb` files, `.knowledge/scratch/`, and `.knowledge/private/` gitignored.

## Delivery workflow (gated SDD)

1. Confirm requirements and design tradeoffs before writing code. Record hard-to-reverse choices as ADRs in `docs/adr/` and new domain terms in `GLOSSARY.md`.
2. Write or update tests alongside behavior changes. Keep offline deterministic tests green without network access.
3. Separate what is **planned**, **approved**, **built**, and **verified** with exact commands and observed outputs.
4. Pause at phase boundaries for explicit human approval before committing, merging, or advancing.

## Skill stack

Skills follow the task, never the delivery phase. Read a skill's `SKILL.md` before the work it covers, every time its trigger occurs:

| Trigger | Core skills |
|---|---|
| A requirement, term, or tradeoff is unclear, or a decision is hard to reverse | `grilling`, `domain-modeling` |
| Any code, script, SQL, or CI change | `pragmatic-programmer`, `ponytail`, `tdd` |
| Any failure or unexpected result, before proposing a fix | `diagnosing-bugs`, `systematic-debugging`, `debugging-and-error-recovery` |
| Any prose, before it is called done | `technical-writing`, `reviewing-technical-prose`, `humanizer` |
| Any branch, commit, or release | `git-workflow-and-versioning` |
| End of a session that changed something | `karpathy-llm-wiki` |

Then load the specialists that [docs/SKILL-ROUTING.md](docs/SKILL-ROUTING.md) lists for the task. When skills disagree, this file wins, then the smaller correct change. List the skills you loaded in every handoff and pull request, and only those.

## Architecture boundaries

- `src/infrapulse/fetch.py` & `refresh.py`: Live public dataset acquisition, SHA-256 provenance manifest, and the plausibility gate against the last published data.
- `src/infrapulse/contracts.py` & `lineage.py`: Pydantic v2 schema/manifest contracts, SQL assertions, DQ SLA gates, and column lineage.
- `src/infrapulse/warehouse.py` & `contract_status.py`: DuckDB Bronze, Silver, and Gold medallion builds, DQ gate, and quarantine isolation.
- `src/infrapulse/export.py` & `dbt/`: `dbt-duckdb` Silver/Gold SQL models, partitioned Parquet/CSV BI exports, and static Gold JSON snapshots.
- `src/infrapulse/triage.py`, `eval.py`, & `api.py`: 6-class flood-control taxonomy, offline eval gate, 4-trigger human-review queue, and FastAPI `/api/v1`.
- `src/infrapulse/cli.py`, `notebooks/`, & `web/`: CLI entrypoints, reactive Marimo EDA storytelling notebook, and dual-theme React/ECharts web app per [CAPABILITY-MAP.md](CAPABILITY-MAP.md).

## End-of-session knowledge and context maintenance

Every session that changes code, datasets, architecture, documentation, or analytical findings must update project memory before closing:

1. Save immutable evidence snapshots under `.knowledge/raw/<topic>/` (never edit existing raw files).
2. Compile or update affected articles under `.knowledge/wiki/<topic>/<article>.md` (strictly one topic level deep), refresh [.knowledge/wiki/index.md](.knowledge/wiki/index.md), and append to [.knowledge/wiki/log.md](.knowledge/wiki/log.md).
3. Keep [conductor/tracks.md](conductor/tracks.md), `conductor/product.md`, and `conductor/tech-stack.md` synchronized while keeping total startup context (`AGENTS.md` + `conductor/tracks.md` + `.knowledge/wiki/index.md`) under 500 lines.
4. Run `check_evidence.py` against `.knowledge` and `bash tool/check_docs.sh` before claiming the session complete.

## Plain-English writing rules

- Lead with the conclusion and practical impact before implementation detail.
- Define unfamiliar terms on first use and add them to [GLOSSARY.md](GLOSSARY.md) in the same change.
- Use sentence-case headings.
- Write clean punctuation: avoid em dashes, en dashes, and spaced double hyphens in prose.
- Avoid AI filler phrases (`delve`, `crucial`, `pivotal`, `tapestry`, `showcase`, `meticulous`, `testament`, `landscape`, `underscore`, `highlight`, `additionally`, `serves as`, `stands as`).
- Use relative Markdown links inside the repo. Never commit `file://` or `obsidian://` links.

## Verification commands

Run these checks before requesting commit approval:

```bash
uv run ruff check .
uv run pytest -v
bash tool/check_docs.sh
bash tool/check_promotion_policy.sh
```

When `.knowledge/` changes, also run the evidence check script (`check_evidence.py`) against `.knowledge`.

## Git safety and approval gates

- Promote strictly along `feat|fix|docs|chore/<slug> -> dev -> main`.
- Never commit, merge, create remotes, tag, or push without explicit user approval.
- Inspect `git diff --cached` before every commit for secrets, private data, raw downloads, or `.duckdb` files.

## Stop conditions and handoff

- **3-failure stop rule:** If the same check or approach fails three times, stop iterating, state the exact failing command and root-cause hypothesis, and ask the user for direction.
- **Restartable handoff:** At any pause or stop, report exact check statuses (`PASSED`, `FAILED`, `NOT RUN`, `BLOCKED`), files changed, untouched scope, skills loaded, and the next concrete decision needed.
