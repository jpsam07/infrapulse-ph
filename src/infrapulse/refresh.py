"""Download the sources, compare them with the published data, and replace the raw files only if they look plausible."""

from __future__ import annotations

import datetime as dt
import json
import logging
import re
import time
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field

from infrapulse.contracts import (
    STATUS_FILE_NAME,
    PinnedSource,
    ProvenanceManifest,
    load_odcs_contract,
    load_pinned_status_source,
    read_manifest,
)
from infrapulse.fetch import (
    SourceFetchError,
    describe_pinned,
    download_pinned,
    download_sources,
    newest_revision,
    replace_files,
)
from infrapulse.ingest_dlt import fetch_with_backoff, sha256_file

logger = logging.getLogger(__name__)

CSV_NAME = "bettergov_flood_control.csv"
MAX_RUNS = 52


class ImplausibleChangeError(RuntimeError):
    """Raised when a source changed so much that a person must review it first."""


class RefreshRun(BaseModel):
    """One successful refresh."""

    checked_at_utc: str
    outcome: Literal["published", "unchanged"]
    commit: str | None = None
    accepted_sha256: str | None = None
    checks_not_run: list[str] = Field(default_factory=list)
    newer_status_revision: str | None = None


class RefreshRecord(BaseModel):
    """Contract for refresh.json, which is published beside the data it describes."""

    last_checked_at_utc: str
    last_published_at_utc: str
    commit: str | None = None
    runs: list[RefreshRun]


def _read_published(
    location: str | Path, client: httpx.Client, sleep_fn: Callable[[float], None]
) -> tuple[ProvenanceManifest | None, RefreshRecord | None]:
    """Read summary.json and refresh.json from a folder or a site. A folder without them has published nothing yet."""
    is_site = str(location).startswith(("https://", "http://"))

    def read(name: str) -> bytes | None:
        if not is_site:
            path = Path(location) / name
            return path.read_bytes() if path.is_file() else None
        try:
            return fetch_with_backoff(f"{str(location).rstrip('/')}/{name}", requester=client.get, sleep_fn=sleep_fn).content
        except httpx.HTTPStatusError as exc:
            if name == "refresh.json" and exc.response.status_code == 404:
                return None  # Published before run records existed
            raise

    try:
        summary, record = read("summary.json"), read("refresh.json")
        return (
            ProvenanceManifest.model_validate(json.loads(summary)["provenance"]) if summary else None,
            RefreshRecord.model_validate_json(record) if record else None,
        )
    except (httpx.HTTPError, ValueError, LookupError, TypeError) as exc:
        raise SourceFetchError(f"published data at {location}: {type(exc).__name__}: {exc}") from exc


def _hashes(manifest: ProvenanceManifest) -> dict[str, str]:
    return {name: entry.sha256 for name, entry in manifest.sources.items()}


def _moved(before: Decimal | int | None, after: Decimal | int | None, limit_pct: Decimal) -> bool:
    if before is None:
        return False
    return after is None or abs(Decimal(after) - before) * 100 > limit_pct * before


def _compare(old: ProvenanceManifest | None, new: ProvenanceManifest) -> tuple[dict[str, list[str]], list[str]]:
    """Return the exceeded limits for each file, and the checks that had nothing to compare with."""
    limits = load_odcs_contract().slaProperties
    problems: dict[str, list[str]] = {}
    not_run: list[str] = []
    for name, entry in new.sources.items():
        if name == STATUS_FILE_NAME:
            continue  # Changes only with its data contract, which a person reviews
        prior = old.sources.get(name) if old else None
        records = prior.records if prior else None
        checks: list[tuple[str, Any, Any, bool]]
        if name == CSV_NAME:
            cost = prior.total_contract_cost_php if prior else None
            new_cost = entry.total_contract_cost_php
            edited = prior.newest_edit_date if prior else None
            went_back = (entry.newest_edit_date or "") < (edited or "")  # ISO dates sort as text
            checks = [
                ("projects", records, entry.records, _moved(records, entry.records, limits.max_project_count_change_pct)),
                ("total contract cost", cost, new_cost, _moved(cost, new_cost, limits.max_total_cost_change_pct)),
                ("newest edit date", edited, entry.newest_edit_date, went_back),
            ]
        else:
            checks = [("records", records, entry.records, entry.records < (records or 0))]
        for label, before, after, is_problem in checks:
            if before is None:
                not_run.append(f"{name}: {label}")
            elif is_problem:
                problems.setdefault(name, []).append(f"{label}: {before} to {after}")
    return problems, not_run


def refresh_sources(
    raw_dir: Path,
    published: str | Path,
    *,
    commit: str | None = None,
    accept_sha256: str | None = None,
    allow_unreadable: bool = False,
    always_build: bool = False,
    start_date: str = "2021-01-01",
    end_date: str = "2024-12-31",
    status_source: PinnedSource | None = None,
    transport: httpx.BaseTransport | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Refresh raw_dir, and say whether the published data must be built again.

    `published` is the folder or site that holds the last published summary.json and refresh.json. The new
    refresh.json goes to raw_dir, and counts only once it is published together with the data.
    """
    if accept_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", accept_sha256):
        raise ValueError("the accepted file must be given as a lowercase SHA-256")

    old: ProvenanceManifest | None = None
    record: RefreshRecord | None = None
    with httpx.Client(timeout=45.0, follow_redirects=True, transport=transport) as client:
        try:
            old, record = _read_published(published, client, sleep_fn)
        except SourceFetchError as exc:
            if not allow_unreadable:
                raise
            logger.warning("Continuing without comparing: %s", exc)

    pin = status_source or load_pinned_status_source()
    files, manifest = download_sources(start_date, end_date, transport=transport, sleep_fn=sleep_fn)
    manifest["sources"][STATUS_FILE_NAME] = describe_pinned(pin)
    new = ProvenanceManifest.model_validate(manifest)
    problems, not_run = _compare(old, new)
    accepted = [name for name in problems if new.sources[name].sha256 == accept_sha256]
    rejected = {name: found for name, found in problems.items() if name not in accepted}
    if rejected:
        raise ImplausibleChangeError(
            "Review these changes before accepting them:\n"
            + "\n".join(f"{name} (sha256 {new.sources[name].sha256}) {'; '.join(found)}" for name, found in rejected.items())
        )

    # Unchanged files keep their download time, even if their build failed. The files here decide before the site
    # does: if the site still shows an older version, a source that changed back needs a new time.
    prior = read_manifest(raw_dir) or old
    if prior and _hashes(prior) == _hashes(new):
        manifest["fetched_at_utc"] = prior.fetched_at_utc

    sources_changed = old is None or _hashes(old) != _hashes(new)
    build_needed = always_build or sources_changed or record is None or record.commit != commit
    status_file = raw_dir / STATUS_FILE_NAME
    # The pin says whether this large file changed, so a run without a build does not need it
    if build_needed and not (status_file.is_file() and sha256_file(status_file) == pin.sha256):
        files[STATUS_FILE_NAME] = download_pinned(pin, transport=transport, sleep_fn=sleep_fn)
    newest = newest_revision(pin, transport=transport)
    if newest is None:
        not_run.append(f"{STATUS_FILE_NAME}: newest revision")

    now = dt.datetime.now(dt.UTC).isoformat()
    run = RefreshRun(
        checked_at_utc=now,
        outcome="published" if build_needed else "unchanged",
        commit=commit,
        accepted_sha256=accept_sha256 if accepted else None,
        checks_not_run=not_run,
        newer_status_revision=newest if newest != pin.revision else None,
    )
    new_record = RefreshRecord(
        last_checked_at_utc=now,
        last_published_at_utc=now if build_needed or record is None else record.last_published_at_utc,
        commit=commit,
        runs=[run, *(record.runs if record else [])][:MAX_RUNS],
    )
    replace_files(
        raw_dir,
        {
            **files,
            "manifest.json": json.dumps(manifest, indent=2).encode("utf-8"),
            "refresh.json": new_record.model_dump_json(indent=2).encode("utf-8"),
        },
    )
    return {
        "outcome": run.outcome,
        "build_needed": build_needed,
        "sources_changed": sources_changed,
        "run": run.model_dump(),
        "manifest": manifest,
    }
