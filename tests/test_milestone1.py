"""Milestone 1 tests: mixed date parsing, real PSGC mismatch detection, quarantine, and idempotent recovery."""

from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

import duckdb
import pytest

from infrapulse.warehouse import build_warehouse, parse_mixed_date


def _write_real_sample_fixture(raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    # Real PSGC reference subset
    regions = [
        {"code": "170000000", "name": "MIMAROPA Region", "regionName": "Region IV-B", "islandGroupCode": "luzon", "psgc10DigitCode": "1700000000"},
        {"code": "100000000", "name": "Northern Mindanao", "regionName": "Region X", "islandGroupCode": "mindanao", "psgc10DigitCode": "1000000000"},
        {"code": "040000000", "name": "CALABARZON", "regionName": "Region IV-A", "islandGroupCode": "luzon", "psgc10DigitCode": "0400000000"},
    ]
    provinces = [
        {"code": "175300000", "name": "Palawan", "regionCode": "170000000", "psgc10DigitCode": "1705300000"},
        {"code": "101300000", "name": "Bukidnon", "regionCode": "100000000", "psgc10DigitCode": "1001300000"},
        {"code": "045800000", "name": "Rizal", "regionCode": "040000000", "psgc10DigitCode": "0405800000"},
    ]
    weather = [
        {"region_key": "Region IV-B", "hub_city": "Puerto Princesa", "weather_date": "2024-07-01", "precipitation_mm": 62.5, "rain_mm": 62.5, "temp_max_c": 31.2},
        {"region_key": "Region IV-B", "hub_city": "Puerto Princesa", "weather_date": "2024-07-02", "precipitation_mm": 12.0, "rain_mm": 12.0, "temp_max_c": 32.0},
    ]
    (raw_dir / "psgc_regions.json").write_text(json.dumps(regions), encoding="utf-8")
    (raw_dir / "psgc_provinces.json").write_text(json.dumps(provinces), encoding="utf-8")
    (raw_dir / "open_meteo_daily.json").write_text(json.dumps(weather), encoding="utf-8")

    # Real rows modeled directly from BetterGov DPWH CSV (including real Bukidnon/Palawan mismatch + dirty rows)
    headers = [
        "GlobalID", "InfraYear", "Region", "Province", "Municipality", "ImplementingOffice",
        "ProjectID", "ProjectDescription", "TypeofWork", "Longitude", "Latitude", "ContractID",
        "ABC", "ContractCost", "CompletionDateOriginal", "CompletionDateActual", "StartDate",
        "Contractor", "FundingYear", "LegislativeDistrict", "DistrictEngineeringOffice",
    ]
    rows = [
        # 1. Clean real Palawan row
        [
            "79e8be69-90ab-488d-bf10-9204d41338ab", "2024", "Region IV-B", "PALAWAN",
            "PUERTO PRINCESA CITY (CAPITAL) (PALAWAN)", "Palawan 3rd DEO", "P00824759LZ",
            "Construction of Babuyan River Flood Control Strucure Downstream (RS), Palawan",
            "Construction of Flood Mitigation Structure", "118.89245", "9.99653", "24EG0058",
            "17963475", "17961569.07", "1720828800000", "2024-05-23", "02/15/2024",
            "AZARRAGA CONSTRUCTION", "2024", "PALAWAN (THIRD)", "Palawan 3rd DEO",
        ],
        # 2. Real PSGC mismatch row (Region IV-B paired with BUKIDNON)
        [
            "mismatch-bukidnon-001", "2024", "Region IV-B", "BUKIDNON", "QUEZON (BUKIDNON)",
            "Palawan 2nd DEO", "P00899999LZ",
            "Construction of Aramaywan River Flood Control Structure, Aramaywan, Quezon, Palawan",
            "Construction of Flood Mitigation Structure", "118.0", "9.2", "24EF0099",
            "30000000", "29303558.24", "1721692800000", "2024-07-19", "02/23/2024",
            "RDF TRADING / JOINT VENTURE CORP", "2024", "PALAWAN (SECOND)", "Palawan 2nd DEO",
        ],
        # 3. Quarantine: zero ContractCost
        [
            "bad-cost-001", "2024", "Region IV-B", "PALAWAN", "N/A",
            "Palawan 3rd DEO", "P00800001LZ", "Broken Cost Record",
            "Construction of Revetment", "118.8", "9.9", "24EG9999",
            "10000000", "0", "1721692800000", "2024-07-19", "02/23/2024",
            "TEST BUILDERS", "2024", "PALAWAN", "Palawan 3rd DEO",
        ],
        # 4. Quarantine: duplicate GlobalID within batch
        [
            "79e8be69-90ab-488d-bf10-9204d41338ab", "2024", "Region IV-B", "PALAWAN",
            "PUERTO PRINCESA CITY (CAPITAL) (PALAWAN)", "Palawan 3rd DEO", "P00824759LZ",
            "Duplicate row", "Construction of Flood Mitigation Structure", "118.89", "9.99",
            "24EG0058", "17963475", "17961569.07", "1720828800000", "2024-05-23", "02/15/2024",
            "AZARRAGA CONSTRUCTION", "2024", "PALAWAN (THIRD)", "Palawan 3rd DEO",
        ],
        # 5. Quarantine: completion before start date
        [
            "bad-date-001", "2024", "Region IV-B", "PALAWAN", "ABORLAN (PALAWAN)",
            "Palawan 3rd DEO", "P00800002LZ", "Impossible date order",
            "Construction of Waterway", "118.8", "9.9", "24EG8888",
            "15000000", "14500000", "1721692800000", "2024-01-10", "05/01/2024",
            "DATE BUILDERS", "2024", "PALAWAN", "Palawan 3rd DEO",
        ],
    ]
    with (raw_dir / "bettergov_flood_control.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)


def test_parse_mixed_date_formats() -> None:
    assert parse_mixed_date("2024-05-23") == dt.date(2024, 5, 23)
    assert parse_mixed_date("02/15/2024") == dt.date(2024, 2, 15)
    assert parse_mixed_date("1720828800000") == dt.date(2024, 7, 13)
    assert parse_mixed_date("N/A") is None


def test_dq_gate_quarantine_and_psgc_mismatch(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    summary = build_warehouse(raw_dir, db_path, batch_id="test-batch-1")
    assert summary["bronze_rows"] == 5
    assert summary["silver_rows_total"] == 2
    assert summary["quarantined_rows"] == 3
    assert summary["psgc_mismatch_rows"] == 1

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        rules = {r[0] for r in con.execute("SELECT rule_name FROM quarantine_records").fetchall()}
        assert rules == {"invalid_cost", "duplicate_global_id", "invalid_date_order"}

        kpi = con.execute(
            "SELECT region_key, project_count, psgc_mismatch_count, national_spend_share_pct "
            "FROM v_kpi_regional_summary"
        ).fetchone()
        assert kpi == ("Region IV-B", 2, 1, 100.0)

        rain_join = con.execute(
            "SELECT region_key, infra_year, annual_precipitation_mm, heavy_rain_days "
            "FROM v_kpi_rainfall_vs_spend"
        ).fetchone()
        assert rain_join == ("Region IV-B", 2024, 74.5, 1)
    finally:
        con.close()


def test_failure_and_idempotent_rerun_produces_zero_duplicates(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse.duckdb"
    _write_real_sample_fixture(raw_dir)

    # Deliberate mid-load crash after Bronze landing
    with pytest.raises(RuntimeError, match="Simulated mid-pipeline crash"):
        build_warehouse(raw_dir, db_path, batch_id="crash-batch", fail_after_bronze=True)

    # Recovery rerun #1
    s1 = build_warehouse(raw_dir, db_path, batch_id="crash-batch")
    assert s1["silver_rows_total"] == 2

    # Idempotent rerun #2 with same data -> still exact 2 Silver rows, zero duplicates
    s2 = build_warehouse(raw_dir, db_path, batch_id="rerun-batch")
    assert s2["silver_rows_total"] == 2

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        distinct_gids = con.execute("SELECT COUNT(DISTINCT global_id) FROM silver_flood_projects").fetchone()[0]
        total_gids = con.execute("SELECT COUNT(*) FROM silver_flood_projects").fetchone()[0]
        assert distinct_gids == total_gids == 2
    finally:
        con.close()
