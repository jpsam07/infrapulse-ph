"""Download real publicly licensed Philippine open datasets with SHA-256 provenance."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import re
import tempfile
import time
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx

from infrapulse.contracts import STATUS_FILE_NAME, PinnedSource, validate_csv_schema
from infrapulse.ingest_dlt import fetch_with_backoff
from infrapulse.warehouse import parse_decimal

BETTERGOV_CSV_PATH = "src/pages/flood-control-projects/flood-control-projects.csv"
BETTERGOV_RAW_URL = "https://raw.githubusercontent.com/bettergovph/bettergov"
BETTERGOV_COMMITS_URL = "https://api.github.com/repos/bettergovph/bettergov/commits"
PSGC_REGIONS_URL = "https://psgc.gitlab.io/api/regions/"
PSGC_PROVINCES_URL = "https://psgc.gitlab.io/api/provinces/"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HUGGING_FACE_URL = "https://huggingface.co"

# Representative regional capitals for Open-Meteo historical daily precipitation (2021 to 2024)
REGIONAL_HUBS: list[dict[str, Any]] = [
    {"region_key": "NCR", "hub_city": "Manila", "lat": 14.5995, "lon": 120.9842},
    {"region_key": "Region I", "hub_city": "Vigan", "lat": 17.5747, "lon": 120.3869},
    {"region_key": "Region III", "hub_city": "San Fernando", "lat": 15.0286, "lon": 120.6898},
    {"region_key": "Region IV-A", "hub_city": "Calamba", "lat": 14.2117, "lon": 121.1653},
    {"region_key": "Region IV-B", "hub_city": "Puerto Princesa", "lat": 9.7392, "lon": 118.7353},
    {"region_key": "Region V", "hub_city": "Legazpi", "lat": 13.1391, "lon": 123.7438},
    {"region_key": "Region VII", "hub_city": "Cebu City", "lat": 10.3157, "lon": 123.8854},
    {"region_key": "Region XI", "hub_city": "Davao City", "lat": 7.1907, "lon": 125.4553},
]


class SourceFetchError(RuntimeError):
    """Raised when a source cannot be downloaded or is not the data it should be."""


def newest_edit_date(rows: list[dict[str, str]]) -> str | None:
    """Return the newest EditDate (Unix ms) as an ISO date: the true age of the data."""
    stamps = [int(v) for r in rows if (v := (r.get("EditDate") or "").strip()).isdigit()]
    return dt.datetime.fromtimestamp(max(stamps) / 1000, dt.UTC).date().isoformat() if stamps else None


def _latest_csv_commit(client: httpx.Client) -> str | None:
    """Return the newest commit that changed the CSV. Best effort: hashes, not versions, decide what changed."""
    try:
        resp = client.get(BETTERGOV_COMMITS_URL, params={"path": BETTERGOV_CSV_PATH, "per_page": 1})
        sha = str(resp.raise_for_status().json()[0]["sha"])
    except (httpx.HTTPError, ValueError, LookupError, TypeError):
        return None
    return sha if re.fullmatch(r"[0-9a-f]{40}", sha) else None


def describe_pinned(source: PinnedSource) -> dict[str, Any]:
    """Return the manifest entry of the pinned status file. The pin already says everything, so nothing is read."""
    return {
        "url": f"{HUGGING_FACE_URL}/datasets/{source.repository}/resolve/{source.revision}/{source.path}",
        "license": source.license,
        "sha256": source.sha256,
        "bytes": source.bytes,
        "records": source.records,
        "version": source.revision,
    }


def download_pinned(
    source: PinnedSource, *, transport: httpx.BaseTransport | None = None, sleep_fn: Callable[[float], None] = time.sleep
) -> bytes:
    """Download the pinned status file, and refuse any other content."""
    with httpx.Client(timeout=45.0, follow_redirects=True, transport=transport) as client:
        try:
            content = fetch_with_backoff(describe_pinned(source)["url"], requester=client.get, sleep_fn=sleep_fn).content
        except httpx.HTTPError as exc:
            raise SourceFetchError(f"{STATUS_FILE_NAME}: {type(exc).__name__}: {exc}") from exc
    found = hashlib.sha256(content).hexdigest()
    if found != source.sha256:
        raise SourceFetchError(f"{STATUS_FILE_NAME}: SHA-256 is {found}, but the data contract pins {source.sha256}")
    return content


def newest_revision(source: PinnedSource, *, transport: httpx.BaseTransport | None = None) -> str | None:
    """Return the publisher's newest revision, or None if there is no clear answer."""
    try:
        with httpx.Client(timeout=45.0, follow_redirects=True, transport=transport) as client:
            resp = client.get(f"{HUGGING_FACE_URL}/api/datasets/{source.repository}/revision/main")
            sha = str(resp.raise_for_status().json()["sha"])
    except (httpx.HTTPError, ValueError, LookupError, TypeError):
        return None
    return sha if re.fullmatch(r"[0-9a-f]{40}", sha) else None


def _describe_csv(content: bytes) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8", errors="replace"), newline=""))
    validate_csv_schema(reader.fieldnames or [])
    rows = list(reader)
    if not rows:
        raise ValueError("no rows")
    total = sum((parse_decimal(r.get("ContractCost")) or Decimal(0) for r in rows), Decimal(0))
    return {
        "records": len(rows),
        "total_contract_cost_php": f"{total:.2f}",
        "newest_edit_date": newest_edit_date(rows),
    }


def _describe_psgc(content: bytes) -> dict[str, Any]:
    places = json.loads(content)
    if not isinstance(places, list) or not places or not all(isinstance(p, dict) and p.get("code") for p in places):
        raise ValueError("expected a list of places with codes")
    return {"records": len(places)}


def _parse_hub_weather(content: bytes, hub: dict[str, Any], dates: list[str]) -> list[dict[str, Any]]:
    daily = json.loads(content)["daily"]
    columns = [daily[name] for name in ("time", "precipitation_sum", "rain_sum", "temperature_2m_max")]
    if columns[0] != dates or any(len(column) != len(dates) or None in column for column in columns):
        raise ValueError(f"expected a value for each of {len(dates)} days for {hub['hub_city']}")
    return [
        {
            "region_key": hub["region_key"],
            "hub_city": hub["hub_city"],
            "weather_date": day,
            "precipitation_mm": precipitation,
            "rain_mm": rain,
            "temp_max_c": temp_max,
        }
        for day, precipitation, rain, temp_max in zip(*columns, strict=True)
    ]


def replace_files(raw_dir: Path, files: dict[str, bytes]) -> None:
    """Write every file beside its target first, so a full disk cannot leave a mix of old and new files."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=raw_dir, prefix=".fetch-") as staging:
        for name, content in files.items():
            (Path(staging) / name).write_bytes(content)
        for name in files:
            (Path(staging) / name).replace(raw_dir / name)


def download_sources(
    start_date: str = "2021-01-01",
    end_date: str = "2024-12-31",
    timeout: float = 45.0,
    *,
    transport: httpx.BaseTransport | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[dict[str, bytes], dict[str, Any]]:
    """Download every source and check that it parses. Return the files and their manifest without writing them."""
    files: dict[str, bytes] = {}
    sources: dict[str, dict[str, Any]] = {}
    first_day = dt.date.fromisoformat(start_date)
    days = (dt.date.fromisoformat(end_date) - first_day).days + 1
    dates = [(first_day + dt.timedelta(days=n)).isoformat() for n in range(days)]

    with httpx.Client(timeout=timeout, follow_redirects=True, transport=transport) as client:

        def download(url: str, **params: Any) -> bytes:
            return fetch_with_backoff(
                url, requester=lambda target: client.get(target, params=params or None), sleep_fn=sleep_fn
            ).content

        def rainfall() -> bytes:
            records: list[dict[str, Any]] = []
            for hub in REGIONAL_HUBS:
                content = download(
                    OPEN_METEO_ARCHIVE_URL,
                    latitude=hub["lat"],
                    longitude=hub["lon"],
                    start_date=start_date,
                    end_date=end_date,
                    daily="precipitation_sum,rain_sum,temperature_2m_max",
                    timezone="Asia/Manila",
                )
                records.extend(_parse_hub_weather(content, hub, dates))
            return json.dumps(records, indent=2).encode("utf-8")

        def add(
            name: str, url: str, license_name: str, get: Callable[[], bytes], describe: Callable[[bytes], dict[str, Any]]
        ) -> None:
            try:
                content = get()
                details = describe(content)
            except (httpx.HTTPError, ValueError, LookupError, TypeError, AttributeError) as exc:
                raise SourceFetchError(f"{name}: {type(exc).__name__}: {exc}") from exc
            files[name] = content
            sources[name] = {
                "url": url,
                "license": license_name,
                "sha256": hashlib.sha256(content).hexdigest(),
                "bytes": len(content),
                **details,
            }

        commit = _latest_csv_commit(client)
        csv_url = f"{BETTERGOV_RAW_URL}/{commit or 'main'}/{BETTERGOV_CSV_PATH}"
        add(
            "bettergov_flood_control.csv",
            csv_url,
            "MIT (bettergovph/bettergov; public DPWH / sumbongsapangulo.ph records)",
            lambda: download(csv_url),
            lambda content: {"version": commit, **_describe_csv(content)},
        )
        for name, url in (("psgc_regions.json", PSGC_REGIONS_URL), ("psgc_provinces.json", PSGC_PROVINCES_URL)):
            add(
                name,
                url,
                "Public Government Classification (PSA PSGC via psgc.gitlab.io)",
                lambda url=url: download(url),  # type: ignore[misc]
                _describe_psgc,
            )
        add(
            "open_meteo_daily.json",
            OPEN_METEO_ARCHIVE_URL,
            "CC BY 4.0 (Open-Meteo)",
            rainfall,
            lambda content: {"records": days * len(REGIONAL_HUBS), "date_range": f"{start_date} to {end_date}"},
        )

    return files, {"fetched_at_utc": dt.datetime.now(dt.UTC).isoformat(), "sources": sources}
