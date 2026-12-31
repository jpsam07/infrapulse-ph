"""SQLAlchemy 2.0 ORM models and repository protocols for HITL review and Hybrid Search (ADR-0011)."""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from infrapulse.triage import ReviewQueueItem, ReviewResolutionRequest, TriageInput, TriageResult


class Base(DeclarativeBase):
    """Declarative base for InfraPulse PH OLTP and vector-index tables."""


class HumanReviewQueueRow(Base):
    """Transactional human-in-the-loop review item."""

    __tablename__ = "human_review_queue"

    review_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(), nullable=False, index=True)
    global_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    contract_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    region_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    project_description: Mapped[str] = mapped_column(Text(), nullable=False)
    predicted_class: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float(), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    escalation_reasons_json: Mapped[str] = mapped_column(Text(), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", index=True)
    resolved_class: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reviewer_note: Mapped[str | None] = mapped_column(Text(), nullable=True)
    resolved_at: Mapped[dt.datetime | None] = mapped_column(DateTime(), nullable=True)


class ReviewAuditLogRow(Base):
    """Append-only audit trail for every HITL review enqueue and resolution event."""

    __tablename__ = "review_audit_log"

    audit_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    review_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("human_review_queue.review_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    actor: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text(), nullable=False)
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime(), nullable=False, index=True)


class ProjectEmbeddingRow(Base):
    """Indexed flood-control project document and normalized dense embedding."""

    __tablename__ = "project_embeddings"

    contract_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    global_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    region_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    province_reported: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    municipality_clean: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    project_description: Mapped[str] = mapped_column(Text(), nullable=False)
    type_of_work: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    contractor_clean: Mapped[str] = mapped_column(String(256), nullable=False, default="")
    infra_year: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    contract_cost_php: Mapped[float] = mapped_column(Float(), nullable=False, default=0.0)
    embedding_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    embedding_dim: Mapped[int] = mapped_column(Integer(), nullable=False)
    embedding_json: Mapped[str] = mapped_column(Text(), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(), nullable=False)


class ReviewAuditEvent(BaseModel):
    """Serialized append-only audit log event."""

    audit_id: str
    review_id: str
    event_type: str
    actor: str
    payload: dict[str, object]
    recorded_at: str


class SearchDocument(BaseModel):
    """Canonical flood-control document indexed for Hybrid Semantic Search."""

    contract_id: str
    global_id: str | None = None
    region_key: str = "UNKNOWN"
    province_reported: str = ""
    municipality_clean: str = ""
    project_description: str
    type_of_work: str = ""
    contractor_clean: str = ""
    infra_year: int | None = None
    contract_cost_php: float = 0.0

    def searchable_text(self) -> str:
        """Return concatenated searchable fields for BM25 and dense embedding."""
        parts = [
            self.contract_id,
            self.project_description,
            self.type_of_work,
            self.region_key,
            self.province_reported,
            self.municipality_clean,
            self.contractor_clean,
        ]
        return " ".join(p.strip() for p in parts if p and p.strip())


class SearchResultItem(BaseModel):
    """Single Hybrid Semantic Search hit with lexical, dense, and RRF rank receipts."""

    contract_id: str
    global_id: str | None = None
    region_key: str
    province_reported: str = ""
    municipality_clean: str = ""
    project_description: str
    type_of_work: str = ""
    contractor_clean: str = ""
    infra_year: int | None = None
    contract_cost_php: float = 0.0
    rrf_score: float = Field(..., ge=0.0)
    bm25_score: float = 0.0
    bm25_rank: int | None = None
    dense_score: float = 0.0
    dense_rank: int | None = None


@runtime_checkable
class ReviewStore(Protocol):
    """Repository protocol for transactional HITL review queue and append-only audit log."""

    def ensure_schema(self) -> None: ...

    def enqueue(
        self,
        item: TriageInput,
        result: TriageResult,
        *,
        actor: str = "api_triage",
    ) -> str: ...

    def list_items(
        self,
        *,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ReviewQueueItem]: ...

    def resolve(
        self,
        review_id: str,
        resolution: ReviewResolutionRequest,
        *,
        actor: str = "human_reviewer",
    ) -> ReviewQueueItem | None: ...

    def list_audit_events(
        self,
        review_id: str | None = None,
        *,
        limit: int = 100,
    ) -> list[ReviewAuditEvent]: ...

    def pending_count(self) -> int: ...


@runtime_checkable
class SearchStore(Protocol):
    """Repository protocol for indexed project documents and Hybrid Semantic Search."""

    def ensure_schema(self) -> None: ...

    def upsert_documents(
        self,
        docs: Sequence[SearchDocument],
        embeddings: Sequence[Sequence[float]],
        *,
        provider: str,
    ) -> int: ...

    def count_documents(self) -> int: ...

    def load_documents(
        self,
        *,
        region_key: str | None = None,
    ) -> list[tuple[SearchDocument, list[float]]]: ...

    def hybrid_search(
        self,
        query: str,
        query_embedding: Sequence[float],
        *,
        region_key: str | None = None,
        limit: int = 10,
        rrf_k: int = 60,
    ) -> list[SearchResultItem]: ...
