"""Hybrid Semantic Search (Okapi BM25 + dense embeddings + RRF) and offline IR eval harness (ADR-0011)."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import os
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import duckdb
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from infrapulse.semantic import resolve_serving_relations
from infrapulse.stores.base import SearchDocument, SearchResultItem

EMBEDDING_DIM = 128
DEFAULT_SEARCH_MODE = "bm25"
DEFAULT_SEARCH_QUERIES_PATH = Path("eval/search_queries.jsonl")
DEFAULT_SEARCH_BASELINE_PATH = Path("eval/search_baseline.json")
DEFAULT_EVAL_CORPUS_PATH = Path("eval/labeled_projects.jsonl")

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Domain concept expansions for deterministic Tier 1 dense projections over DPWH flood-control text.
_CONCEPT_MAP: dict[str, tuple[str, ...]] = {
    "concept_revetment": (
        "revetment",
        "slope",
        "stabilization",
        "protection",
        "riprap",
        "gabion",
        "masonry",
        "sheet",
        "pile",
        "spur",
        "bank",
        "erosion",
    ),
    "concept_dike_floodwall": (
        "dike",
        "dyke",
        "levee",
        "floodwall",
        "flood",
        "wall",
        "riverwall",
        "embankment",
        "retaining",
        "barricade",
    ),
    "concept_drainage": (
        "drainage",
        "canal",
        "culvert",
        "outfall",
        "estero",
        "sewer",
        "storm",
        "conduit",
        "interceptor",
        "waterway",
    ),
    "concept_pumping": (
        "pumping",
        "pump",
        "floodgate",
        "sluice",
        "gate",
        "station",
        "detention",
        "basin",
        "retarding",
    ),
    "concept_dredging": (
        "dredging",
        "desilting",
        "desiltation",
        "clearing",
        "excavation",
        "channel",
        "riverbed",
        "deepening",
    ),
    "concept_rehab": (
        "rehabilitation",
        "rehab",
        "repair",
        "improvement",
        "upgrading",
        "restoration",
        "retrofitting",
        "maintenance",
    ),
}


def tokenize(text: str) -> list[str]:
    """Extract lowercase alphanumeric tokens deterministically."""
    return _TOKEN_RE.findall(text.lower())


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Protocol for Tier 1 deterministic and Tier 2 neural embedding providers."""

    provider_name: str
    dim: int

    def embed(self, text: str) -> list[float]: ...

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]: ...


class DeterministicHashEmbedder:
    """Zero-network 128-dim feature-hashed dense projector using stable blake2b hashing."""

    provider_name = "offline_hash_128"

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self.dim = dim

    def _add_feature(self, vec: list[float], feature: str, weight: float) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest[:4], "big")
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[val % self.dim] += sign * weight

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = tokenize(text)
        if not tokens:
            return vec

        token_set = set(tokens)
        # 1. Word unigrams
        for tok in tokens:
            self._add_feature(vec, f"w:{tok}", 1.0)
            # Character 3-grams for morphological/typo resilience (e.g. barangay/river spellings)
            if len(tok) >= 4:
                padded = f"^{tok}$"
                for i in range(len(padded) - 2):
                    self._add_feature(vec, f"c3:{padded[i : i + 3]}", 0.25)

        # 2. Word bigrams
        for i in range(len(tokens) - 1):
            self._add_feature(vec, f"bg:{tokens[i]}_{tokens[i + 1]}", 0.8)

        # 3. Domain concept clusters (bridges plain-English queries to DPWH terminology)
        for concept, keywords in _CONCEPT_MAP.items():
            hits = sum(1 for kw in keywords if kw in token_set)
            if hits > 0:
                self._add_feature(vec, f"sem:{concept}", 1.6 * min(hits, 3))

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0.0:
            vec = [round(v / norm, 6) for v in vec]
        return vec

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


class SentenceTransformerEmbedder:
    """Opt-in Tier 2 neural embedder backed by sentence-transformers (Apache-2.0)."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is not installed. Run `uv sync --group ml` for Tier 2 neural embeddings."
            ) from exc
        self._model = SentenceTransformer(model_name)
        self.provider_name = f"sentence_transformers:{model_name}"
        dim_val = self._model.get_sentence_embedding_dimension()
        self.dim = int(dim_val) if dim_val is not None else 384

    def embed(self, text: str) -> list[float]:
        arr = self._model.encode([text], normalize_embeddings=True)[0]
        return [float(x) for x in arr]

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        arrs = self._model.encode(list(texts), normalize_embeddings=True)
        return [[float(x) for x in row] for row in arrs]


class TfidfSvdEmbedder:
    """Offline LSA dense embedder (TF-IDF + TruncatedSVD) learned from the real project corpus."""

    def __init__(self, dim: int = 64) -> None:
        self.dim = dim
        self.provider_name = f"offline_tfidf_svd_{dim}"
        self._vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=12_000,
            sublinear_tf=True,
            lowercase=True,
        )
        self._svd: TruncatedSVD | None = None

    def fit_transform(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        tfidf = self._vectorizer.fit_transform(list(texts))
        n_comp = min(self.dim, max(1, min(tfidf.shape[0] - 1, tfidf.shape[1] - 1)))
        self._svd = TruncatedSVD(n_components=n_comp, random_state=42)
        reduced = self._svd.fit_transform(tfidf)
        normed = normalize(reduced, norm="l2")
        return [[round(float(x), 6) for x in row] for row in normed]

    def embed(self, text: str) -> list[float]:
        if self._svd is None:
            raise RuntimeError("TfidfSvdEmbedder must be fitted with fit_transform() before embed().")
        tfidf = self._vectorizer.transform([text])
        reduced = self._svd.transform(tfidf)
        normed = normalize(reduced, norm="l2")[0]
        return [round(float(x), 6) for x in normed]

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        if self._svd is None:
            return self.fit_transform(texts)
        tfidf = self._vectorizer.transform(list(texts))
        reduced = self._svd.transform(tfidf)
        normed = normalize(reduced, norm="l2")
        return [[round(float(x), 6) for x in row] for row in normed]


def get_embedding_provider(provider: str | None = None) -> EmbeddingProvider:
    """Resolve Tier 1 offline embedder or opt-in Tier 2 sentence-transformers embedder."""
    selected = (provider or os.getenv("INFRAPULSE_EMBEDDING_PROVIDER", "offline")).strip().lower()
    if selected in ("offline", "deterministic", "hash", ""):
        return DeterministicHashEmbedder(dim=EMBEDDING_DIM)
    if selected in ("tfidf_svd", "lsa", "svd"):
        return TfidfSvdEmbedder(dim=64)
    if selected in ("sentence-transformers", "sentence_transformers", "neural"):
        model_name = os.getenv(
            "INFRAPULSE_EMBEDDING_MODEL",
            "sentence-transformers/all-MiniLM-L6-v2",
        )
        return SentenceTransformerEmbedder(model_name=model_name)
    raise ValueError(f"Unsupported embedding provider: {selected}")


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Compute cosine similarity between two dense vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def score_bm25(
    query: str,
    docs: Sequence[SearchDocument],
    *,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[float]:
    """Compute Okapi BM25 scores over searchable project text with exact ContractID boost."""
    if not docs:
        return []
    q_tokens = tokenize(query)
    if not q_tokens:
        return [0.0] * len(docs)

    q_set = set(q_tokens)
    doc_tokens = [tokenize(d.searchable_text()) for d in docs]
    doc_lens = [len(toks) for toks in doc_tokens]
    avgdl = sum(doc_lens) / len(doc_lens) if doc_lens else 1.0
    n_docs = len(docs)

    df: Counter[str] = Counter()
    tfs: list[Counter[str]] = []
    for toks in doc_tokens:
        tf = Counter(toks)
        tfs.append(tf)
        for term in set(tf.keys()):
            if term in q_set:
                df[term] += 1

    scores: list[float] = []
    for idx, doc in enumerate(docs):
        tf = tfs[idx]
        dl = doc_lens[idx]
        score = 0.0
        for term in q_tokens:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            term_df = df.get(term, 0)
            idf = math.log(1.0 + (n_docs - term_df + 0.5) / (term_df + 0.5))
            denom = freq + k1 * (1.0 - b + b * (dl / max(avgdl, 1e-9)))
            score += idf * (freq * (k1 + 1.0)) / max(denom, 1e-9)

        cid_norm = doc.contract_id.strip().lower()
        if cid_norm and (cid_norm in q_set or cid_norm == query.strip().lower()):
            score += 5.0
        scores.append(score)
    return scores


def fuse_hybrid_rankings(
    query: str,
    docs: Sequence[SearchDocument],
    doc_embeddings: Sequence[Sequence[float]],
    query_embedding: Sequence[float],
    *,
    limit: int = 10,
    rrf_k: int = 60,
) -> list[SearchResultItem]:
    """Fuse Okapi BM25 lexical ranks and dense cosine similarity ranks via Reciprocal Rank Fusion."""
    if not docs:
        return []

    bm25_scores = score_bm25(query, docs)
    dense_scores = [cosine_similarity(query_embedding, emb) for emb in doc_embeddings]

    bm25_order = sorted(
        (i for i, s in enumerate(bm25_scores) if s > 0.0),
        key=lambda i: (-bm25_scores[i], docs[i].contract_id),
    )
    dense_order = sorted(
        (i for i, s in enumerate(dense_scores) if s > 0.0),
        key=lambda i: (-dense_scores[i], docs[i].contract_id),
    )

    bm25_ranks = {doc_idx: rank for rank, doc_idx in enumerate(bm25_order, start=1)}
    dense_ranks = {doc_idx: rank for rank, doc_idx in enumerate(dense_order, start=1)}

    candidates = set(bm25_ranks.keys()) | set(dense_ranks.keys())
    scored_items: list[tuple[float, float, float, str, SearchResultItem]] = []
    for i in candidates:
        b_rank = bm25_ranks.get(i)
        d_rank = dense_ranks.get(i)
        rrf = (1.0 / (rrf_k + b_rank) if b_rank is not None else 0.0) + (
            1.0 / (rrf_k + d_rank) if d_rank is not None else 0.0
        )
        doc = docs[i]
        item = SearchResultItem(
            contract_id=doc.contract_id,
            global_id=doc.global_id,
            region_key=doc.region_key,
            province_reported=doc.province_reported,
            municipality_clean=doc.municipality_clean,
            project_description=doc.project_description,
            type_of_work=doc.type_of_work,
            contractor_clean=doc.contractor_clean,
            infra_year=doc.infra_year,
            contract_cost_php=doc.contract_cost_php,
            rrf_score=round(rrf, 6),
            bm25_score=round(bm25_scores[i], 4),
            bm25_rank=b_rank,
            dense_score=round(dense_scores[i], 4),
            dense_rank=d_rank,
        )
        scored_items.append((rrf, bm25_scores[i], dense_scores[i], doc.contract_id, item))

    scored_items.sort(key=lambda t: (-t[0], -t[1], -t[2], t[3]))
    return [entry[4] for entry in scored_items[:limit]]


def rank_bm25(query: str, docs: Sequence[SearchDocument], *, limit: int = 10) -> list[SearchResultItem]:
    """Rank by Okapi BM25 alone. This is the default: it beats hybrid on the committed query set."""
    scores = score_bm25(query, docs)
    order = sorted(
        (i for i, score in enumerate(scores) if score > 0.0),
        key=lambda i: (-scores[i], docs[i].contract_id),
    )
    return [
        SearchResultItem(**docs[i].model_dump(), rrf_score=0.0, bm25_score=round(scores[i], 4), bm25_rank=rank)
        for rank, i in enumerate(order[:limit], start=1)
    ]


def load_documents_from_duckdb(db_path: Path) -> list[SearchDocument]:
    """Load flood-control projects from governed dbt Gold OBT (or Silver fallback) as SearchDocuments."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        relations = resolve_serving_relations(con)
        proj_rel = relations["projects_serving"]
        rows = con.execute(
            f"""
            SELECT
                contract_id,
                global_id,
                COALESCE(region_key, 'UNKNOWN'),
                COALESCE(province_reported, ''),
                COALESCE(municipality_clean, ''),
                COALESCE(project_description, ''),
                COALESCE(type_of_work, ''),
                COALESCE(contractor_clean, ''),
                infra_year,
                COALESCE(CAST(contract_cost_php AS DOUBLE), 0.0)
            FROM {proj_rel}
            WHERE contract_id IS NOT NULL AND TRIM(contract_id) <> ''
            ORDER BY contract_id ASC
            """
        ).fetchall()
    finally:
        con.close()

    dedup: dict[str, SearchDocument] = {}
    for row in rows:
        cid = str(row[0])
        if cid not in dedup:
            dedup[cid] = SearchDocument(
                contract_id=cid,
                global_id=str(row[1]) if row[1] is not None else None,
                region_key=str(row[2]),
                province_reported=str(row[3]),
                municipality_clean=str(row[4]),
                project_description=str(row[5]),
                type_of_work=str(row[6]),
                contractor_clean=str(row[7]),
                infra_year=int(row[8]) if row[8] is not None else None,
                contract_cost_php=float(row[9]),
            )
    return list(dedup.values())


def load_documents_from_jsonl(corpus_path: Path = DEFAULT_EVAL_CORPUS_PATH) -> list[SearchDocument]:
    """Load real-project JSONL records (e.g. eval/labeled_projects.jsonl) as SearchDocuments."""
    dedup: dict[str, SearchDocument] = {}
    for line in corpus_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        cid = str(row.get("contract_id") or row.get("global_id") or "").strip()
        if not cid or cid in dedup:
            continue
        dedup[cid] = SearchDocument(
            contract_id=cid,
            global_id=str(row["global_id"]) if row.get("global_id") else None,
            region_key=str(row.get("region_key") or "UNKNOWN"),
            province_reported=str(row.get("province_reported") or ""),
            municipality_clean=str(row.get("municipality_clean") or ""),
            project_description=str(row.get("project_description") or ""),
            type_of_work=str(row.get("type_of_work") or ""),
            contractor_clean=str(row.get("contractor_clean") or ""),
            infra_year=int(row["infra_year"]) if row.get("infra_year") is not None else None,
            contract_cost_php=float(row.get("contract_cost_php") or 0.0),
        )
    return list(dedup.values())


def compute_ir_metrics(
    ranked_ids: Sequence[str],
    relevant_ids: set[str],
    *,
    k: int = 5,
) -> dict[str, float]:
    """Compute Recall@k, MRR, and NDCG@k for a single query."""
    if not relevant_ids:
        return {"recall_at_k": 0.0, "mrr": 0.0, "ndcg_at_k": 0.0}

    top_k = list(ranked_ids[:k])
    hits = [1 if cid in relevant_ids else 0 for cid in top_k]
    recall_at_k = sum(hits) / len(relevant_ids)

    mrr = 0.0
    for rank, cid in enumerate(ranked_ids, start=1):
        if cid in relevant_ids:
            mrr = 1.0 / rank
            break

    dcg = sum(rel / math.log2(rank + 1) for rank, rel in enumerate(hits, start=1))
    ideal_hits = min(len(relevant_ids), k)
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    ndcg_at_k = (dcg / idcg) if idcg > 0.0 else 0.0

    return {
        "recall_at_k": round(recall_at_k, 4),
        "mrr": round(mrr, 4),
        "ndcg_at_k": round(ndcg_at_k, 4),
    }


def run_search_evaluation(
    *,
    queries_path: Path = DEFAULT_SEARCH_QUERIES_PATH,
    corpus_path: Path = DEFAULT_EVAL_CORPUS_PATH,
    db_path: Path | None = None,
    provider: str = "offline",
    k: int = 5,
    rrf_k: int = 60,
) -> dict[str, Any]:
    """Evaluate BM25-only, Dense-only, and Hybrid RRF offline over real DPWH queries."""
    if db_path is not None and db_path.is_file():
        docs = load_documents_from_duckdb(db_path)
        corpus_source = f"duckdb_full_corpus:{db_path.name}"
    else:
        docs = load_documents_from_jsonl(corpus_path)
        corpus_source = f"jsonl_eval_corpus:{corpus_path.name}"

    embedder = get_embedding_provider(provider)
    doc_texts = [d.searchable_text() for d in docs]
    if isinstance(embedder, TfidfSvdEmbedder):
        doc_embeddings = embedder.fit_transform(doc_texts)
    else:
        doc_embeddings = embedder.embed_batch(doc_texts)
    doc_emb_matrix = np.asarray(doc_embeddings, dtype=float)

    queries: list[dict[str, Any]] = [
        json.loads(line)
        for line in queries_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    per_query: list[dict[str, Any]] = []
    totals: dict[str, dict[str, float]] = {
        "bm25_only": {"recall_at_5": 0.0, "mrr": 0.0, "ndcg_at_5": 0.0},
        "dense_only": {"recall_at_5": 0.0, "mrr": 0.0, "ndcg_at_5": 0.0},
        "hybrid_rrf": {"recall_at_5": 0.0, "mrr": 0.0, "ndcg_at_5": 0.0},
    }

    for q_row in queries:
        q_text = str(q_row["query"])
        relevant_ids = {str(cid) for cid in q_row["relevant_contract_ids"]}
        q_emb = embedder.embed(q_text)
        q_vec = np.asarray(q_emb, dtype=float)

        # Fast vectorized dense cosine + Okapi BM25 + RRF
        bm25_scores = score_bm25(q_text, docs)
        bm25_order = sorted(
            (i for i, s in enumerate(bm25_scores) if s > 0.0),
            key=lambda i: (-bm25_scores[i], docs[i].contract_id),
        )
        if doc_emb_matrix.size > 0 and q_vec.size > 0:
            norms = np.linalg.norm(doc_emb_matrix, axis=1) * max(float(np.linalg.norm(q_vec)), 1e-12)
            dense_arr = np.divide(
                doc_emb_matrix @ q_vec,
                np.where(norms > 0.0, norms, 1.0),
            )
            dense_scores = dense_arr.tolist()
        else:
            dense_scores = [0.0] * len(docs)

        dense_order = sorted(
            (i for i, s in enumerate(dense_scores) if s > 0.0),
            key=lambda i: (-dense_scores[i], docs[i].contract_id),
        )

        bm25_ids = [docs[i].contract_id for i in bm25_order[: max(k, 10)]]
        dense_ids = [docs[i].contract_id for i in dense_order[: max(k, 10)]]

        bm25_ranks = {doc_idx: rank for rank, doc_idx in enumerate(bm25_order, start=1)}
        dense_ranks = {doc_idx: rank for rank, doc_idx in enumerate(dense_order, start=1)}
        candidates = set(bm25_ranks.keys()) | set(dense_ranks.keys())
        rrf_scored = sorted(
            (
                (
                    (1.0 / (rrf_k + bm25_ranks[i]) if i in bm25_ranks else 0.0)
                    + (1.0 / (rrf_k + dense_ranks[i]) if i in dense_ranks else 0.0),
                    bm25_scores[i],
                    dense_scores[i],
                    docs[i].contract_id,
                )
                for i in candidates
            ),
            key=lambda t: (-t[0], -t[1], -t[2], t[3]),
        )
        hybrid_ids = [t[3] for t in rrf_scored[: max(k, 10)]]

        m_bm25 = compute_ir_metrics(bm25_ids, relevant_ids, k=k)
        m_dense = compute_ir_metrics(dense_ids, relevant_ids, k=k)
        m_hybrid = compute_ir_metrics(hybrid_ids, relevant_ids, k=k)

        for key, m in (("bm25_only", m_bm25), ("dense_only", m_dense), ("hybrid_rrf", m_hybrid)):
            totals[key]["recall_at_5"] += m["recall_at_k"]
            totals[key]["mrr"] += m["mrr"]
            totals[key]["ndcg_at_5"] += m["ndcg_at_k"]

        per_query.append(
            {
                "query_id": q_row["query_id"],
                "query_type": q_row.get("query_type", "general"),
                "query": q_text,
                "relevant_contract_ids": sorted(relevant_ids),
                "top_k_returned": hybrid_ids[:k],
                "recall_at_5": m_hybrid["recall_at_k"],
                "mrr": m_hybrid["mrr"],
                "ndcg_at_5": m_hybrid["ndcg_at_k"],
                "bm25_recall_at_5": m_bm25["recall_at_k"],
                "dense_recall_at_5": m_dense["recall_at_k"],
            }
        )

    n = len(queries)
    comparison = {
        mode: {
            "recall_at_5": round(vals["recall_at_5"] / n, 4) if n else 0.0,
            "mrr": round(vals["mrr"] / n, 4) if n else 0.0,
            "ndcg_at_5": round(vals["ndcg_at_5"] / n, 4) if n else 0.0,
        }
        for mode, vals in totals.items()
    }
    return {
        "evaluated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "provider": embedder.provider_name,
        "corpus_source": corpus_source,
        "corpus_size": len(docs),
        "query_count": n,
        "default_mode": DEFAULT_SEARCH_MODE,
        "k": k,
        "rrf_k": rrf_k,
        "recall_at_5": comparison["hybrid_rrf"]["recall_at_5"],
        "mrr": comparison["hybrid_rrf"]["mrr"],
        "ndcg_at_5": comparison["hybrid_rrf"]["ndcg_at_5"],
        "comparison": comparison,
        "per_query": per_query,
    }


def check_search_regression(
    report: dict[str, Any],
    *,
    baseline_path: Path = DEFAULT_SEARCH_BASELINE_PATH,
    tolerance: float = 0.02,
) -> dict[str, Any]:
    """Compare current IR metrics against committed baseline thresholds and fail on regression."""
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    checks: dict[str, dict[str, Any]] = {}
    passed = True
    pairs = {m: (baseline[m], report[m]) for m in ("recall_at_5", "mrr", "ndcg_at_5")}
    # BM25 is the default users get, so gate it too, not only the hybrid scores above.
    pairs["bm25_recall_at_5"] = (
        baseline["comparison"]["bm25_only"]["recall_at_5"],
        report["comparison"]["bm25_only"]["recall_at_5"],
    )
    for metric, (base_raw, curr_raw) in pairs.items():
        base_val, curr_val = float(base_raw), float(curr_raw)
        delta = round(curr_val - base_val, 4)
        metric_ok = curr_val >= (base_val - tolerance)
        if not metric_ok:
            passed = False
        checks[metric] = {
            "baseline": base_val,
            "current": curr_val,
            "delta": delta,
            "tolerance": tolerance,
            "passed": metric_ok,
        }
    return {
        "passed": passed,
        "baseline_path": str(baseline_path),
        "metrics": checks,
    }
