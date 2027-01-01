"""The live download retries, checks every source, and never leaves a mixed raw folder. No network."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from infrapulse.contracts import PinnedSource, ProvenanceManifest, load_pinned_status_source
from infrapulse.fetch import SourceFetchError, newest_edit_date
from infrapulse.ingest_dlt import fetch_with_backoff
from infrapulse.refresh import refresh_sources
from tests.raw_fixtures import FIXTURE_TWO_SNAPSHOT, write_psgc_and_weather
from tests.status_fixture import status_parquet

COMMIT = "0123456789abcdef0123456789abcdef01234567"
NOW = 1_798_788_400.0


class Sources:
    """Answer like the real hosts. `overrides` maps part of a URL to the replies to give first."""

    def __init__(self, tmp_path: Path, **overrides: list[httpx.Response]) -> None:
        seed = tmp_path / "seed"
        write_psgc_and_weather(seed)
        fixture = json.loads(FIXTURE_TWO_SNAPSHOT.read_text(encoding="utf-8"))
        text = io.StringIO(newline="")
        writer = csv.DictWriter(text, fieldnames=fixture["headers"])
        writer.writeheader()
        writer.writerows(fixture["snapshot_1"])
        self.csv = text.getvalue().encode()
        self.rows = fixture["snapshot_1"]
        weather = json.loads((seed / "open_meteo_daily.json").read_text(encoding="utf-8"))[0]
        status = status_parquet(seed / "status.parquet").read_bytes()
        self.pin: PinnedSource = load_pinned_status_source().model_copy(
            update={"sha256": hashlib.sha256(status).hexdigest(), "bytes": len(status)}
        )
        self.bodies: dict[str, Any] = {
            "huggingface.co/api": json.dumps({"sha": self.pin.revision}).encode(),
            f"resolve/{self.pin.revision}": status,
            "api.github.com": json.dumps([{"sha": COMMIT}]).encode(),
            "raw.githubusercontent.com": self.csv,
            "regions": (seed / "psgc_regions.json").read_bytes(),
            "provinces": (seed / "psgc_provinces.json").read_bytes(),
            "open-meteo": json.dumps(
                {
                    "daily": {
                        "time": [weather["weather_date"]],
                        "precipitation_sum": [weather["precipitation_mm"]],
                        "rain_sum": [weather["rain_mm"]],
                        "temperature_2m_max": [weather["temp_max_c"]],
                    }
                }
            ).encode(),
        }
        self.overrides = {key.replace("_", "-"): replies for key, replies in overrides.items()}
        self.urls: list[str] = []
        self.sleeps: list[float] = []

    def reply(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.urls.append(url)
        for key, replies in self.overrides.items():
            if key in url and replies:
                return replies.pop(0)
        body = next((body for key, body in self.bodies.items() if key in url), None)
        return httpx.Response(404) if body is None else httpx.Response(200, content=body)

    def refresh(self, raw_dir: Path, published: str | Path, **options: Any) -> dict[str, Any]:
        return refresh_sources(
            raw_dir,
            published,
            start_date="2024-07-01",
            end_date="2024-07-01",
            status_source=self.pin,
            transport=httpx.MockTransport(self.reply),
            sleep_fn=self.sleeps.append,
            **options,
        )

    def fetch(self, raw_dir: Path) -> dict[str, Any]:
        return self.refresh(raw_dir, raw_dir / "nothing-published")["manifest"]


def _weather(day: str, value: float | None) -> httpx.Response:
    columns = ("precipitation_sum", "rain_sum", "temperature_2m_max")
    return httpx.Response(200, json={"daily": {"time": [day], **{column: [value] for column in columns}}})


def _files(raw_dir: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in raw_dir.iterdir()}


def _backoff(responses: Callable[[int], httpx.Response], sleeps: list[float]) -> tuple[httpx.Response | None, int]:
    calls = 0

    def requester(url: str) -> httpx.Response:
        nonlocal calls
        calls += 1
        response = responses(calls)
        response.request = httpx.Request("GET", url)
        return response

    try:
        return fetch_with_backoff("https://example.org", requester=requester, sleep_fn=sleeps.append, now_fn=lambda: NOW), calls
    except httpx.HTTPStatusError:
        return None, calls


def test_permanent_error_is_not_retried() -> None:
    sleeps: list[float] = []
    assert _backoff(lambda _: httpx.Response(404), sleeps) == (None, 1)
    assert sleeps == []


@pytest.mark.parametrize(
    "headers",
    [
        {"Retry-After": "60"},
        {"Retry-After": "Fri, 01 Jan 2027 07:27:40 GMT"},
        {"X-RateLimit-Reset": str(int(NOW) + 60)},
    ],
)
def test_waits_as_long_as_the_server_asks(headers: dict[str, str]) -> None:
    sleeps: list[float] = []
    response, calls = _backoff(lambda n: httpx.Response(429, headers=headers) if n == 1 else httpx.Response(200), sleeps)
    assert response is not None and calls == 2
    assert sleeps == [60.0]


@pytest.mark.parametrize("headers", [{"Retry-After": "121"}, {"X-RateLimit-Reset": str(int(NOW) + 3600)}])
def test_gives_up_when_the_server_asks_for_too_long(headers: dict[str, str]) -> None:
    sleeps: list[float] = []
    assert _backoff(lambda _: httpx.Response(429, headers=headers), sleeps) == (None, 1)
    assert sleeps == []


def test_default_waits_outlast_a_one_minute_limit() -> None:
    sleeps: list[float] = []
    response, _ = _backoff(lambda _: httpx.Response(429 if sum(sleeps) < 60 else 200), sleeps)
    assert response is not None


def test_connection_error_is_retried() -> None:
    sleeps: list[float] = []

    def responses(call: int) -> httpx.Response:
        if call == 1:
            raise httpx.ConnectError("refused")
        return httpx.Response(200)

    response, calls = _backoff(responses, sleeps)
    assert response is not None and calls == 2 and len(sleeps) == 1


@pytest.mark.parametrize("source", ["raw.githubusercontent", "regions", "provinces", "open_meteo", "resolve"])
def test_download_retries_every_source(tmp_path: Path, source: str) -> None:
    sources = Sources(tmp_path, **{source: [httpx.Response(503)]})
    sources.fetch(tmp_path / "raw")
    assert len(sources.sleeps) == 1


def test_manifest_describes_the_files(tmp_path: Path) -> None:
    sources = Sources(tmp_path)
    raw_dir = tmp_path / "raw"
    manifest = sources.fetch(raw_dir)

    assert ProvenanceManifest.model_validate(manifest).missing_required_sources() == []
    assert json.loads((raw_dir / "manifest.json").read_text(encoding="utf-8")) == manifest
    assert set(_files(raw_dir)) == {*manifest["sources"], "manifest.json", "refresh.json"}
    for name, entry in manifest["sources"].items():
        assert entry["sha256"] == hashlib.sha256((raw_dir / name).read_bytes()).hexdigest()
    assert (raw_dir / "bettergov_flood_control.csv").read_bytes() == sources.csv

    entry = manifest["sources"]["bettergov_flood_control.csv"]
    assert entry["records"] == len(sources.rows)
    assert entry["total_contract_cost_php"] == "255681599.40"
    assert entry["newest_edit_date"] is None  # The committed rows have no EditDate column


def test_newest_edit_date_uses_the_newest_row() -> None:
    newest_in_live_csv = "1754303523936"
    assert newest_edit_date([{"EditDate": "1754000000000"}, {"EditDate": newest_in_live_csv}, {"EditDate": ""}]) == "2025-08-04"


def test_csv_is_downloaded_at_the_recorded_commit(tmp_path: Path) -> None:
    sources = Sources(tmp_path)
    entry = sources.fetch(tmp_path / "raw")["sources"]["bettergov_flood_control.csv"]
    assert entry["version"] == COMMIT
    assert f"/{COMMIT}/" in entry["url"]
    assert entry["url"] in sources.urls


@pytest.mark.parametrize(
    "answer",
    [httpx.Response(403), httpx.Response(200, text="<html>"), httpx.Response(200, json=[]), httpx.Response(200, json=[{"sha": "../x"}])],
)
def test_download_continues_without_a_version(tmp_path: Path, answer: httpx.Response) -> None:
    sources = Sources(tmp_path, **{"api.github.com": [answer]})
    entry = sources.fetch(tmp_path / "raw")["sources"]["bettergov_flood_control.csv"]
    assert entry["version"] is None
    assert "/main/" in entry["url"]
    assert sources.sleeps == []


@pytest.mark.parametrize(
    ("source", "replies", "name"),
    [
        ("open_meteo", [httpx.Response(503)] * 99, "open_meteo_daily.json"),
        ("open_meteo", [httpx.Response(200, json={"daily": {"time": []}})], "open_meteo_daily.json"),
        ("open_meteo", [_weather("2024-07-01", None)], "open_meteo_daily.json"),
        ("open_meteo", [_weather("1999-01-01", 62.5)], "open_meteo_daily.json"),
        ("regions", [httpx.Response(200, text="<html>Sorry</html>")], "psgc_regions.json"),
        ("provinces", [httpx.Response(200, json=[])], "psgc_provinces.json"),
        ("raw.githubusercontent", [httpx.Response(200, text="<html>Sorry</html>")], "bettergov_flood_control.csv"),
    ],
)
def test_one_bad_source_leaves_every_old_file(
    tmp_path: Path, source: str, replies: list[httpx.Response], name: str
) -> None:
    raw_dir = tmp_path / "raw"
    Sources(tmp_path).fetch(raw_dir)
    before = _files(raw_dir)

    broken = Sources(tmp_path, **{source: replies})
    broken.bodies["raw.githubusercontent.com"] = broken.csv.rsplit(b"\r\n", 2)[0]  # A newer file, one row shorter
    with pytest.raises(SourceFetchError, match=name):
        broken.fetch(raw_dir)
    assert _files(raw_dir) == before


def test_csv_without_rows_is_rejected(tmp_path: Path) -> None:
    sources = Sources(tmp_path)
    sources.bodies["raw.githubusercontent.com"] = sources.csv.split(b"\r\n")[0]
    with pytest.raises(SourceFetchError, match=r"bettergov_flood_control\.csv"):
        sources.fetch(tmp_path / "raw")
