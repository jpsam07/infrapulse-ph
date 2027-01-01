"""Dagster Definitions entrypoint for InfraPulse PH Tier 2 orchestration (CAP-13)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from orchestration.dagster.assets import ASSET_GRAPH_SPEC, AssetSpec, build_dagster_assets
from orchestration.dagster.partitions import INFRA_YEAR_PARTITIONS


@dataclass(frozen=True)
class OfflineDefinitionsStub:
    """Lightweight offline Definitions summary used when Tier 2 dagster extra is not installed."""

    assets: tuple[AssetSpec, ...]
    jobs: tuple[str, ...]
    partitions: tuple[str, ...]
    dagster_installed: bool = False


def get_asset_lineage_edges() -> list[tuple[str, str]]:
    """Return directed (upstream, downstream) dependency edges across all defined assets."""
    edges: list[tuple[str, str]] = []
    for spec in ASSET_GRAPH_SPEC:
        for upstream in spec.deps:
            edges.append((upstream, spec.key))
    return edges


def load_definitions() -> Any:
    """Return native dagster.Definitions in Tier 2, or OfflineDefinitionsStub in Tier 1."""
    try:
        import dagster as dg
    except ImportError:
        return OfflineDefinitionsStub(
            assets=ASSET_GRAPH_SPEC,
            jobs=("medallion_pipeline_job", "infra_year_backfill_job", "weekly_refresh_job"),
            partitions=INFRA_YEAR_PARTITIONS,
            dagster_installed=False,
        )

    assets, jobs, schedules = build_dagster_assets()
    return dg.Definitions(assets=assets, jobs=jobs, schedules=schedules)


defs = load_definitions()
