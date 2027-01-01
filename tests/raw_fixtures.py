"""Write the raw input files for a build from committed real rows. Shared by the tests and tool/check_stack.sh."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

FIXTURE_TWO_SNAPSHOT = Path(__file__).resolve().parent / "fixtures" / "phase10_two_snapshot_real_rows.json"


def write_psgc_and_weather(raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    regions = [
        {"code": "170000000", "name": "MIMAROPA Region", "regionName": "Region IV-B", "islandGroupCode": "luzon", "psgc10DigitCode": "1700000000"},
        {"code": "020000000", "name": "Cagayan Valley", "regionName": "Region II", "islandGroupCode": "luzon", "psgc10DigitCode": "0200000000"},
        {"code": "030000000", "name": "Central Luzon", "regionName": "Region III", "islandGroupCode": "luzon", "psgc10DigitCode": "0300000000"},
        {"code": "040000000", "name": "CALABARZON", "regionName": "Region IV-A", "islandGroupCode": "luzon", "psgc10DigitCode": "0400000000"},
        {"code": "050000000", "name": "Bicol Region", "regionName": "Region V", "islandGroupCode": "luzon", "psgc10DigitCode": "0500000000"},
        {"code": "010000000", "name": "Ilocos Region", "regionName": "Region I", "islandGroupCode": "luzon", "psgc10DigitCode": "0100000000"},
    ]
    provinces = [
        {"code": "175300000", "name": "Palawan", "regionCode": "170000000", "psgc10DigitCode": "1705300000"},
        {"code": "023100000", "name": "Isabela", "regionCode": "020000000", "psgc10DigitCode": "0203100000"},
        {"code": "035400000", "name": "Pampanga", "regionCode": "030000000", "psgc10DigitCode": "0305400000"},
        {"code": "031400000", "name": "Bulacan", "regionCode": "030000000", "psgc10DigitCode": "0301400000"},
        {"code": "051700000", "name": "Camarines Sur", "regionCode": "050000000", "psgc10DigitCode": "0501700000"},
        {"code": "015500000", "name": "Pangasinan", "regionCode": "010000000", "psgc10DigitCode": "0105500000"},
    ]
    weather = [
        {"region_key": "Region IV-B", "hub_city": "Puerto Princesa", "weather_date": "2024-07-01", "precipitation_mm": 62.5, "rain_mm": 62.5, "temp_max_c": 31.2},
    ]
    (raw_dir / "psgc_regions.json").write_text(json.dumps(regions), encoding="utf-8")
    (raw_dir / "psgc_provinces.json").write_text(json.dumps(provinces), encoding="utf-8")
    (raw_dir / "open_meteo_daily.json").write_text(json.dumps(weather), encoding="utf-8")


def write_snapshot_csv(raw_dir: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    with (raw_dir / "bettergov_flood_control.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    target = Path(sys.argv[1])
    fixture = json.loads(FIXTURE_TWO_SNAPSHOT.read_text(encoding="utf-8"))
    write_psgc_and_weather(target)
    write_snapshot_csv(target, fixture["headers"], fixture["snapshot_1"])

    from tests.status_fixture import CLEAN_ROWS, status_parquet

    status_parquet(target / "dpwh_transparency_details.parquet", CLEAN_ROWS)
