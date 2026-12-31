"""Machine-readable column-level lineage manifest for InfraPulse PH."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any


def build_lineage_manifest() -> dict[str, Any]:
    """Return deterministic column-level lineage across Bronze, Silver, and Gold."""
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "models": {
            "silver_flood_projects": {
                "layer": "silver",
                "grain": "1 row per unique GlobalID",
                "columns": {
                    "global_id": {
                        "upstream": ["bronze_flood_projects.global_id"],
                        "transformation": "TRIM(GlobalID); blocking DQ gate requires non-empty and unique per batch",
                    },
                    "contract_id": {
                        "upstream": ["bronze_flood_projects.contract_id"],
                        "transformation": "TRIM(ContractID); blocking DQ gate requires non-empty",
                    },
                    "region_key": {
                        "upstream": ["bronze_flood_projects.region"],
                        "transformation": "normalize_region_key() canonical alias map (NCR, CAR, Region I..XIII, BARMM, NIR)",
                    },
                    "psgc_province_code": {
                        "upstream": [
                            "bronze_flood_projects.province",
                            "bronze_psgc_provinces.code",
                            "bronze_psgc_provinces.province_key",
                        ],
                        "transformation": "Exact lookup on normalize_province_key(Province) against PSA PSGC provinces",
                    },
                    "has_psgc_region_mismatch": {
                        "upstream": [
                            "bronze_flood_projects.region",
                            "bronze_flood_projects.province",
                            "bronze_psgc_provinces.region_code",
                            "bronze_psgc_regions.region_key",
                        ],
                        "transformation": "True when PSGC expected region differs from reported region_key",
                    },
                    "has_missing_municipality": {
                        "upstream": ["bronze_flood_projects.municipality"],
                        "transformation": "True when Municipality is blank or equals 'N/A'",
                    },
                    "abc_php": {
                        "upstream": ["bronze_flood_projects.abc_raw"],
                        "transformation": "parse_decimal() stripping commas and peso symbol into exact DECIMAL(18,2); blocking DQ gate requires > 0.00",
                    },
                    "contract_cost_php": {
                        "upstream": ["bronze_flood_projects.contract_cost_raw"],
                        "transformation": "parse_decimal() stripping commas and peso symbol into exact DECIMAL(18,2); blocking DQ gate requires > 0.00",
                    },
                    "budget_variance_pct": {
                        "upstream": [
                            "bronze_flood_projects.abc_raw",
                            "bronze_flood_projects.contract_cost_raw",
                        ],
                        "transformation": "ROUND(((contract_cost_php - abc_php) / abc_php) * 100.0, 4)",
                    },
                    "start_date": {
                        "upstream": ["bronze_flood_projects.start_date_raw"],
                        "transformation": "parse_mixed_date() handling YYYY-MM-DD, MM/DD/YYYY, and Unix epoch ms",
                    },
                    "completion_date_actual": {
                        "upstream": ["bronze_flood_projects.completion_date_actual_raw"],
                        "transformation": "parse_mixed_date(); blocking DQ gate rejects completion_date_actual < start_date",
                    },
                    "schedule_variance_days": {
                        "upstream": [
                            "bronze_flood_projects.completion_date_actual_raw",
                            "bronze_flood_projects.completion_date_original_raw",
                        ],
                        "transformation": "(completion_date_actual - completion_date_original).days",
                    },
                    "contractor_clean": {
                        "upstream": ["bronze_flood_projects.contractor"],
                        "transformation": "Whitespace-collapsed contractor name; defaults to UNKNOWN",
                    },
                    "is_joint_venture": {
                        "upstream": ["bronze_flood_projects.contractor"],
                        "transformation": "True when '/' appears in contractor_clean",
                    },
                },
            },
            "fact_flood_projects": {
                "layer": "gold",
                "grain": "1 row per validated flood-control project",
                "columns": {
                    "location_key": {
                        "upstream": [
                            "silver_flood_projects.psgc_province_code",
                            "silver_flood_projects.province_key",
                        ],
                        "transformation": "COALESCE(psgc_province_code, 'UNMAPPED-' || province_key)",
                    },
                    "contractor_key": {
                        "upstream": [
                            "silver_flood_projects.contractor_clean",
                            "dim_contractor.contractor_key",
                        ],
                        "transformation": "Surrogate key join on contractor_clean",
                    },
                    "contract_cost_php": {
                        "upstream": ["silver_flood_projects.contract_cost_php"],
                        "transformation": "Direct projection from Silver",
                    },
                    "budget_variance_pct": {
                        "upstream": ["silver_flood_projects.budget_variance_pct"],
                        "transformation": "Direct projection from Silver",
                    },
                },
            },
            "v_kpi_regional_summary": {
                "layer": "gold",
                "grain": "1 row per normalized region_key",
                "columns": {
                    "total_contract_cost_php": {
                        "upstream": ["fact_flood_projects.contract_cost_php"],
                        "transformation": "ROUND(SUM(contract_cost_php), 2) grouped by region_key",
                    },
                    "national_spend_share_pct": {
                        "upstream": ["fact_flood_projects.contract_cost_php"],
                        "transformation": "Window function: 100 * regional_spend / SUM(regional_spend) OVER ()",
                    },
                    "psgc_mismatch_pct": {
                        "upstream": ["fact_flood_projects.has_psgc_region_mismatch"],
                        "transformation": "100 * psgc_mismatch_count / project_count",
                    },
                    "spend_rank": {
                        "upstream": ["fact_flood_projects.contract_cost_php"],
                        "transformation": "DENSE_RANK() OVER (ORDER BY total_contract_cost_php DESC)",
                    },
                },
            },
            "v_kpi_contractor_concentration": {
                "layer": "gold",
                "grain": "1 row per normalized contractor_clean",
                "columns": {
                    "spend_share_pct": {
                        "upstream": [
                            "fact_flood_projects.contract_cost_php",
                            "dim_contractor.contractor_clean",
                        ],
                        "transformation": "100 * contractor_spend / SUM(contractor_spend) OVER ()",
                    },
                    "cumulative_spend_pct": {
                        "upstream": ["fact_flood_projects.contract_cost_php"],
                        "transformation": "Running sum of spend_share_pct ordered by total_contract_cost_php DESC",
                    },
                    "national_hhi": {
                        "upstream": ["fact_flood_projects.contract_cost_php"],
                        "transformation": "Herfindahl-Hirschman Index: ROUND(SUM(POWER(spend_share_pct, 2)) OVER (), 2)",
                    },
                },
            },
            "v_kpi_rainfall_vs_spend": {
                "layer": "gold",
                "grain": "1 row per (region_key, infra_year) with weather coverage",
                "columns": {
                    "annual_precipitation_mm": {
                        "upstream": ["fact_weather_daily.precipitation_mm"],
                        "transformation": "ROUND(SUM(precipitation_mm), 1) grouped by (region_key, weather_year)",
                    },
                    "heavy_rain_days": {
                        "upstream": ["fact_weather_daily.precipitation_mm"],
                        "transformation": "COUNT of days with precipitation_mm >= 50.0",
                    },
                    "total_contract_cost_php": {
                        "upstream": ["fact_flood_projects.contract_cost_php"],
                        "transformation": "Joined on (region_key, infra_year = weather_year)",
                    },
                },
            },
        },
    }


def write_lineage_manifest(out_path: Path) -> Path:
    """Write the column-level lineage manifest JSON to disk."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_lineage_manifest()
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path
