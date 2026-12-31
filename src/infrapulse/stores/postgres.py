"""Tier 2 PostgreSQL 17 + pgvector HNSW implementations of ReviewStore and SearchStore (ADR-0011)."""

from __future__ import annotations

import datetime as dt
import json
import uuid
from collections.abc import Sequence

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from infrapulse.stores.base import (
    Base,
    HumanReviewQueueRow,
    ProjectEmbeddingRow,
    ReviewAuditEvent,
    ReviewAuditLogRow,
    SearchDocument,
    SearchResultItem,
)
from infrapulse.stores.embedded import _row_to_review_item
from infrapulse.triage import ReviewQueueItem, ReviewResolutionRequest, TriageInput, TriageResult


def _format_pgvector_literal(vec: Sequence[float]) -> str:
    return "[" + ",".join(f"{float(x):.6f}" for x in vec) + "]"


class PostgresReviewStore:
    """Tier 2 concurrent PostgreSQL ReviewStore with row-level FOR UPDATE locking and audit log."""

    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None

    def _get_engine(self) -> Engine:
        if self._engine is None:
            self._engine = create_engine(self.dsn, future=True, pool_pre_ping=True)
            self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)
        return self._engine

    def _get_session_factory(self) -> sessionmaker[Session]:
        self._get_engine()
        assert self._session_factory is not None
        return self._session_factory

    def ensure_schema(self) -> None:
        Base.metadata.create_all(self._get_engine())

    def enqueue(
        self,
        item: TriageInput,
        result: TriageResult,
        *,
        actor: str = "api_triage",
    ) -> str:
        self.ensure_schema()
        review_id = f"rev-{uuid.uuid4().hex[:12]}"
        audit_id = f"aud-{uuid.uuid4().hex[:12]}"
        now_ts = dt.datetime.now(dt.UTC).replace(tzinfo=None)
        with self._get_session_factory().begin() as session:
            session.add(
                HumanReviewQueueRow(
                    review_id=review_id,
                    created_at=now_ts,
                    global_id=item.global_id,
                    contract_id=item.contract_id,
                    region_key=item.region_key,
                    project_description=item.project_description,
                    predicted_class=result.predicted_class,
                    confidence=float(result.confidence),
                    provider=result.provider,
                    escalation_reasons_json=json.dumps(result.escalation_reasons),
                    status="pending",
                    resolved_class=None,
                    reviewer_note=None,
                    resolved_at=None,
                )
            )
            session.add(
                ReviewAuditLogRow(
                    audit_id=audit_id,
                    review_id=review_id,
                    event_type="enqueued",
                    actor=actor,
                    payload_json=json.dumps(
                        {
                            "predicted_class": result.predicted_class,
                            "confidence": result.confidence,
                            "escalation_reasons": result.escalation_reasons,
                        }
                    ),
                    recorded_at=now_ts,
                )
            )
        return review_id

    def list_items(
        self,
        *,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ReviewQueueItem]:
        self.ensure_schema()
        stmt = select(HumanReviewQueueRow).order_by(HumanReviewQueueRow.created_at.desc())
        if status:
            stmt = stmt.where(HumanReviewQueueRow.status == status)
        stmt = stmt.limit(limit).offset(offset)
        with Session(self._get_engine()) as session:
            rows = session.scalars(stmt).all()
            return [_row_to_review_item(r) for r in rows]

    def resolve(
        self,
        review_id: str,
        resolution: ReviewResolutionRequest,
        *,
        actor: str = "human_reviewer",
    ) -> ReviewQueueItem | None:
        self.ensure_schema()
        now_ts = dt.datetime.now(dt.UTC).replace(tzinfo=None)
        audit_id = f"aud-{uuid.uuid4().hex[:12]}"
        with self._get_session_factory().begin() as session:
            stmt = (
                select(HumanReviewQueueRow)
                .where(HumanReviewQueueRow.review_id == review_id)
                .with_for_update()
            )
            row = session.scalar(stmt)
            if row is None:
                return None
            final_class = resolution.resolved_class or (
                row.predicted_class if resolution.status == "approved" else None
            )
            row.status = resolution.status
            row.resolved_class = final_class
            row.reviewer_note = resolution.reviewer_note
            row.resolved_at = now_ts
            session.add(
                ReviewAuditLogRow(
                    audit_id=audit_id,
                    review_id=review_id,
                    event_type="resolved",
                    actor=actor,
                    payload_json=json.dumps(
                        {
                            "status": resolution.status,
                            "resolved_class": final_class,
                            "reviewer_note": resolution.reviewer_note,
                        }
                    ),
                    recorded_at=now_ts,
                )
            )
            session.flush()
            return _row_to_review_item(row)

    def list_audit_events(
        self,
        review_id: str | None = None,
        *,
        limit: int = 100,
    ) -> list[ReviewAuditEvent]:
        self.ensure_schema()
        stmt = select(ReviewAuditLogRow).order_by(ReviewAuditLogRow.recorded_at.asc())
        if review_id:
            stmt = stmt.where(ReviewAuditLogRow.review_id == review_id)
        stmt = stmt.limit(limit)
        with Session(self._get_engine()) as session:
            rows = session.scalars(stmt).all()
            return [
                ReviewAuditEvent(
                    audit_id=r.audit_id,
                    review_id=r.review_id,
                    event_type=r.event_type,
                    actor=r.actor,
                    payload=json.loads(r.payload_json) if r.payload_json else {},
                    recorded_at=r.recorded_at.isoformat(),
                )
                for r in rows
            ]

    def pending_count(self) -> int:
        self.ensure_schema()
        with Session(self._get_engine()) as session:
            val = session.scalar(
                select(func.count()).select_from(HumanReviewQueueRow).where(HumanReviewQueueRow.status == "pending")
            )
            return int(val or 0)


class PostgresSearchStore:
    """Tier 2 PostgreSQL + pgvector HNSW SearchStore."""

    def __init__(self, dsn: str, *, embedding_dim: int = 128) -> None:
        self.dsn = dsn
        self.embedding_dim = embedding_dim
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None

    def _get_engine(self) -> Engine:
        if self._engine is None:
            self._engine = create_engine(self.dsn, future=True, pool_pre_ping=True)
            self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)
        return self._engine

    def _get_session_factory(self) -> sessionmaker[Session]:
        self._get_engine()
        assert self._session_factory is not None
        return self._session_factory

    def ensure_schema(self) -> None:
        engine = self._get_engine()
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(engine)
        with engine.begin() as conn:
            conn.execute(
                text(
                    f"ALTER TABLE project_embeddings ADD COLUMN IF NOT EXISTS embedding_vec vector({self.embedding_dim})"
                )
            )
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_project_embeddings_vec_hnsw "
                    "ON project_embeddings USING hnsw (embedding_vec vector_cosine_ops)"
                )
            )

    def upsert_documents(
        self,
        docs: Sequence[SearchDocument],
        embeddings: Sequence[Sequence[float]],
        *,
        provider: str,
    ) -> int:
        self.ensure_schema()
        now_ts = dt.datetime.now(dt.UTC).replace(tzinfo=None)
        count = 0
        with self._get_session_factory().begin() as session:
            for doc, emb in zip(docs, embeddings, strict=True):
                vec = [float(x) for x in emb]
                row = ProjectEmbeddingRow(
                    contract_id=doc.contract_id,
                    global_id=doc.global_id,
                    region_key=doc.region_key,
                    province_reported=doc.province_reported,
                    municipality_clean=doc.municipality_clean,
                    project_description=doc.project_description,
                    type_of_work=doc.type_of_work,
                    contractor_clean=doc.contractor_clean,
                    infra_year=doc.infra_year,
                    contract_cost_php=float(doc.contract_cost_php),
                    embedding_provider=provider,
                    embedding_dim=len(vec),
                    embedding_json=json.dumps(vec, separators=(",", ":")),
                    updated_at=now_ts,
                )
                session.merge(row)
                session.execute(
                    text(
                        "UPDATE project_embeddings "
                        "SET embedding_vec = CAST(:vec AS vector) "
                        "WHERE contract_id = :cid"
                    ),
                    {"vec": _format_pgvector_literal(vec), "cid": doc.contract_id},
                )
                count += 1
        return count

    def count_documents(self) -> int:
        self.ensure_schema()
        with Session(self._get_engine()) as session:
            val = session.scalar(select(func.count()).select_from(ProjectEmbeddingRow))
            return int(val or 0)

    def load_documents(
        self,
        *,
        region_key: str | None = None,
    ) -> list[tuple[SearchDocument, list[float]]]:
        self.ensure_schema()
        stmt = select(ProjectEmbeddingRow).order_by(ProjectEmbeddingRow.contract_id.asc())
        if region_key:
            stmt = stmt.where(ProjectEmbeddingRow.region_key == region_key)
        with Session(self._get_engine()) as session:
            rows = session.scalars(stmt).all()
            return [
                (
                    SearchDocument(
                        contract_id=r.contract_id,
                        global_id=r.global_id,
                        region_key=r.region_key,
                        province_reported=r.province_reported,
                        municipality_clean=r.municipality_clean,
                        project_description=r.project_description,
                        type_of_work=r.type_of_work,
                        contractor_clean=r.contractor_clean,
                        infra_year=r.infra_year,
                        contract_cost_php=float(r.contract_cost_php),
                    ),
                    [float(x) for x in json.loads(r.embedding_json)],
                )
                for r in rows
            ]

    def hybrid_search(
        self,
        query: str,
        query_embedding: Sequence[float],
        *,
        region_key: str | None = None,
        limit: int = 10,
        rrf_k: int = 60,
    ) -> list[SearchResultItem]:
        loaded = self.load_documents(region_key=region_key)
        if not loaded:
            return []
        docs = [pair[0] for pair in loaded]
        embeddings = [pair[1] for pair in loaded]
        from infrapulse.search import fuse_hybrid_rankings

        return fuse_hybrid_rankings(
            query,
            docs,
            embeddings,
            query_embedding,
            limit=limit,
            rrf_k=rrf_k,
        )
