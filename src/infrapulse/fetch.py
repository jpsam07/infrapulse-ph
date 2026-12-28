"""Download real publicly licensed Philippine open datasets with SHA-256 provenance."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any

import httpx

BETTERGOV_CSV_URL = (
    "https://raw.githubusercontent.com/bettergovph/bettergov/main/"
    "src/pages/flood-control-projects/flood-control-projects.csv"
)
PSGC_REGIONS_URL = "https://psgc.gitlab.io/api/regions/"
PSGC_PROVINCES_URL = "https://psgc.gitlab.io/api/provinces/"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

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


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_all(
    raw_dir: Path,
    start_date: str = "2021-01-01",
    end_date: str = "2024-12-31",
    timeout: float = 45.0,
) -> dict[str, Any]:
    """Download BetterGov CSV, PSA PSGC regions/provinces, and Open-Meteo daily rainfall."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "fetched_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "sources": {},
    }

    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        # 1. BetterGov DPWH Flood Control Projects CSV
        resp = client.get(BETTERGOV_CSV_URL)
        resp.raise_for_status()
        csv_bytes = resp.content
        csv_path = raw_dir / "bettergov_flood_control.csv"
        csv_path.write_bytes(csv_bytes)
        with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            row_count = sum(1 for _ in csv.reader(fh)) - 1
        manifest["sources"]["bettergov_flood_control.csv"] = {
            "url": BETTERGOV_CSV_URL,
            "license": "MIT (bettergovph/bettergov; public DPWH / sumbongsapangulo.ph records)",
            "sha256": _sha256_bytes(csv_bytes),
            "bytes": len(csv_bytes),
            "records": max(0, row_count),
        }

        # 2. PSA PSGC Regions
        resp = client.get(PSGC_REGIONS_URL)
        resp.raise_for_status()
        reg_bytes = resp.content
        (raw_dir / "psgc_regions.json").write_bytes(reg_bytes)
        manifest["sources"]["psgc_regions.json"] = {
            "url": PSGC_REGIONS_URL,
            "license": "Public Government Classification (PSA PSGC via psgc.gitlab.io)",
            "sha256": _sha256_bytes(reg_bytes),
            "bytes": len(reg_bytes),
            "records": len(json.loads(reg_bytes)),
        }

        # 3. PSA PSGC Provinces
        resp = client.get(PSGC_PROVINCES_URL)
        resp.raise_for_status()
        prov_bytes = resp.content
        (raw_dir / "psgc_provinces.json").write_bytes(prov_bytes)
        manifest["sources"]["psgc_provinces.json"] = {
            "url": PSGC_PROVINCES_URL,
            "license": "Public Government Classification (PSA PSGC via psgc.gitlab.io)",
            "sha256": _sha256_bytes(prov_bytes),
            "bytes": len(prov_bytes),
            "records": len(json.loads(prov_bytes)),
        }

        # 4. Open-Meteo Historical Daily Rainfall for regional hubs
        weather_records: list[dict[str, Any]] = []
        for hub in REGIONAL_HUBS:
            w_resp = client.get(
                OPEN_METEO_ARCHIVE_URL,
                params={
                    "latitude": hub["lat"],
                    "longitude": hub["lon"],
                    "start_date": start_date,
                    "end_date": end_date,
                    "daily": "precipitation_sum,rain_sum,temperature_2m_max",
                    "timezone": "Asia/Manila",
                },
            )
            w_resp.raise_for_status()
            payload = w_resp.json().get("daily", {})
            dates = payload.get("time", [])
            precips = payload.get("precipitation_sum", [])
            rains = payload.get("rain_sum", [])
            tmax = payload.get("temperature_2m_max", [])
            for d_str, p_val, r_val, t_val in zip(dates, precips, rains, tmax, strict=False):
                weather_records.append(
                    {
                        "region_key": hub["region_key"],
                        "hub_city": hub["hub_city"],
                        "weather_date": d_str,
                        "precipitation_mm": p_val,
                        "rain_mm": r_val,
                        "temp_max_c": t_val,
                    }
                )

        weather_bytes = json.dumps(weather_records, indent=2).encode("utf-8")
        (raw_dir / "open_meteo_daily.json").write_bytes(weather_bytes)
        manifest["sources"]["open_meteo_daily.json"] = {
            "url": OPEN_METEO_ARCHIVE_URL,
            "license": "CC BY 4.0 (Open-Meteo)",
            "sha256": _sha256_bytes(weather_bytes),
            "bytes": len(weather_bytes),
            "records": len(weather_records),
            "date_range": f"{start_date} to {end_date}",
        }

    (raw_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
