#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python3 - "$ROOT_DIR" <<'PY'
import re
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
errors: list[str] = []

required_files = [
    "AGENTS.md",
    "CLAUDE.md",
    ".github/copilot-instructions.md",
    "PRODUCT.md",
    "CAPABILITY-MAP.md",
    "DESIGN.md",
    "GLOSSARY.md",
    "docs/GIT-WORKFLOW.md",
    "docs/SKILL-ROUTING.md",
    "docs/adr/README.md",
    "conductor/tracks.md",
    ".knowledge/README.md",
    ".knowledge/wiki/index.md",
    ".knowledge/wiki/log.md",
]

for rel in required_files:
    if not (root / rel).is_file():
        errors.append(f"Missing required file: {rel}")

def line_count(rel: str) -> int:
    path = root / rel
    if not path.is_file():
        return 0
    return len(path.read_text(encoding="utf-8").splitlines())

budgets = [
    ("AGENTS.md", 160),
    ("CLAUDE.md", 15),
    (".github/copilot-instructions.md", 15),
]
for rel, limit in budgets:
    cnt = line_count(rel)
    if cnt > limit:
        errors.append(f"Line budget exceeded: {rel} has {cnt} lines (limit <= {limit})")

startup_total = (
    line_count("AGENTS.md")
    + line_count("conductor/tracks.md")
    + line_count(".knowledge/wiki/index.md")
)
if startup_total >= 500:
    errors.append(
        f"Startup context budget exceeded: AGENTS.md + conductor/tracks.md + .knowledge/wiki/index.md = {startup_total} lines (limit < 500)"
    )

# Skills follow the task, so routing must not tie them to a delivery phase
routing = root / "docs" / "SKILL-ROUTING.md"
if routing.is_file():
    for lineno, line in enumerate(routing.read_text(encoding="utf-8").splitlines(), start=1):
        if re.search(r"\bphases?\s+\d", line, re.IGNORECASE):
            errors.append(f"docs/SKILL-ROUTING.md:{lineno}: skills must not be tied to a phase number")
agents = root / "AGENTS.md"
if agents.is_file():
    agents_text = agents.read_text(encoding="utf-8")
    for skill in ("pragmatic-programmer", "ponytail", "tdd", "diagnosing-bugs", "grilling", "domain-modeling"):
        if f"`{skill}`" not in agents_text:
            errors.append(f"AGENTS.md: core skill `{skill}` is missing from the skill stack")

wiki_root = root / ".knowledge" / "wiki"
if wiki_root.is_dir():
    for md in sorted(wiki_root.rglob("*.md")):
        rel_parts = md.relative_to(wiki_root).parts
        if len(rel_parts) == 1 and rel_parts[0] in {"index.md", "log.md"}:
            continue
        if len(rel_parts) != 2:
            errors.append(
                f"Wiki depth violation (must be wiki/<topic>/<article>.md): .knowledge/wiki/{'/'.join(rel_parts)}"
            )

skip_dirs = {".git", ".venv", "node_modules", ".pytest_cache", ".ruff_cache", "dist", "build"}

def should_skip(path: Path) -> bool:
    rel = path.relative_to(root)
    if any(part in skip_dirs for part in rel.parts):
        return True
    if len(rel.parts) >= 2 and rel.parts[0] == ".knowledge" and rel.parts[1] in {"scratch", "private"}:
        return True
    return False

inline_code_re = re.compile(r"`[^`\n]*`")
link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
banned_phrases = [
    r"\bdelve\b",
    r"\bcrucial\b",
    r"\bpivotal\b",
    r"\btapestry\b",
    r"\bshowcase\b",
    r"\bmeticulous\b",
    r"\btestament\b",
    r"\blandscape\b",
    r"\bunderscore\b",
    r"\bhighlight\b",
    r"\badditionally\b",
    r"\bserves as\b",
    r"\bstands as\b",
]
banned_phrase_re = re.compile("|".join(banned_phrases), re.IGNORECASE)

tool_agnostic_files = {
    "AGENTS.md",
    "PRODUCT.md",
    "CAPABILITY-MAP.md",
    "DESIGN.md",
    "GLOSSARY.md",
    "docs/GIT-WORKFLOW.md",
    "docs/adr/README.md",
}
tool_lockin_re = re.compile(
    r"\b(CLAUDE\.md|copilot-instructions|\.cursorrules|Claude Code|GitHub Copilot)\b",
    re.IGNORECASE,
)

for md in sorted(root.rglob("*.md")):
    if should_skip(md):
        continue
    rel_str = md.relative_to(root).as_posix()
    in_fence = False
    for lineno, raw_line in enumerate(md.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = raw_line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        # Strip inline code spans before prose and link checks
        prose = inline_code_re.sub("", raw_line)

        if "file://" in prose or "obsidian://" in prose:
            errors.append(f"{rel_str}:{lineno}: forbidden file:// or obsidian:// reference")

        if "\u2014" in prose or "\u2013" in prose or " -- " in prose:
            errors.append(f"{rel_str}:{lineno}: banned dash (em dash, en dash, or spaced double hyphen)")

        m_phrase = banned_phrase_re.search(prose)
        if m_phrase:
            errors.append(f"{rel_str}:{lineno}: banned AI stock phrase '{m_phrase.group(0)}'")

        if rel_str in tool_agnostic_files:
            m_tool = tool_lockin_re.search(prose)
            if m_tool:
                errors.append(f"{rel_str}:{lineno}: tool lock-in string '{m_tool.group(0)}' in tool-agnostic doc")

        for m_link in link_re.finditer(prose):
            target = m_link.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = target.split("#", 1)[0].split("?", 1)[0]
            if not target_path:
                continue
            resolved = (md.parent / target_path).resolve()
            if not resolved.exists():
                errors.append(f"{rel_str}:{lineno}: broken relative link '{target}'")

if errors:
    print("check_docs.sh FAILED:")
    for err in errors:
        print(f"  - {err}")
    sys.exit(1)

print(
    f"check_docs.sh PASSED (AGENTS.md={line_count('AGENTS.md')}L, "
    f"CLAUDE.md={line_count('CLAUDE.md')}L, "
    f"copilot={line_count('.github/copilot-instructions.md')}L, "
    f"startup_budget={startup_total}/500L)"
)
PY
