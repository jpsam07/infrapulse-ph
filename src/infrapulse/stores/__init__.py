"""Repository factories selecting Tier 1 embedded SQLite or Tier 2 PostgreSQL + pgvector."""

from __future__ import annotations

import os
from pathlib import Path

from infrapulse.stores.base import (
    Base,
    HumanReviewQueueRow,
    ProjectEmbeddingRow,
    ReviewAuditEvent,
    ReviewAuditLogRow,
    ReviewStore,
    SearchDocument,
    SearchResultItem,
    SearchStore,
)
from infrapulse.stores.embedded import EmbeddedReviewStore, EmbeddedSearchStore
from infrapulse.stores.postgres import PostgresReviewStore, PostgresSearchStore


def default_oltp_sqlite_path(db_path: Path) -> Path:
    """Derive a sidecar WAL SQLite path adjacent to the DuckDB warehouse file."""
    return db_path.parent / f"{db_path.stem}_oltp.sqlite3"


def build_review_store(
    db_path: Path,
    *,
    postgres_dsn: str | None = None,
) -> ReviewStore:
    """Instantiate Tier 2 PostgresReviewStore when DSN is configured, else Tier 1 EmbeddedReviewStore."""
    dsn = postgres_dsn if postgres_dsn is not None else os.getenv("INFRAPULSE_POSTGRES_DSN", "").strip()
    if dsn:
        return PostgresReviewStore(dsn)
    return EmbeddedReviewStore(default_oltp_sqlite_path(db_path))


def build_search_store(
    db_path: Path,
    *,
    postgres_dsn: str | None = None,
) -> SearchStore:
    """Instantiate Tier 2 PostgresSearchStore when DSN is configured, else Tier 1 EmbeddedSearchStore."""
    dsn = postgres_dsn if postgres_dsn is not None else os.getenv("INFRAPULSE_POSTGRES_DSN", "").strip()
    if dsn:
        return PostgresSearchStore(dsn)
    return EmbeddedSearchStore(default_oltp_sqlite_path(db_path))


__all__ = [
    "Base",
    "EmbeddedReviewStore",
    "EmbeddedSearchStore",
    "HumanReviewQueueRow",
    "PostgresReviewStore",
    "PostgresSearchStore",
    "ProjectEmbeddingRow",
    "ReviewAuditEvent",
    "ReviewAuditLogRow",
    "ReviewStore",
    "SearchDocument",
    "SearchResultItem",
    "SearchStore",
    "build_review_store",
    "build_search_store",
    "default_oltp_sqlite_path",
]
