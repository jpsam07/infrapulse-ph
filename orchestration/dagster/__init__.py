"""Tier 2 Dagster software-defined assets and infra_year partition backfills (CAP-13)."""

from orchestration.dagster.definitions import ASSET_GRAPH_SPEC, defs, get_asset_lineage_edges
from orchestration.dagster.partitions import INFRA_YEAR_PARTITIONS, materialize_infra_year_partition

__all__ = [
    "ASSET_GRAPH_SPEC",
    "INFRA_YEAR_PARTITIONS",
    "defs",
    "get_asset_lineage_edges",
    "materialize_infra_year_partition",
]
