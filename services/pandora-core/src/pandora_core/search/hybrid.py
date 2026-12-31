from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from pandora_core.domain.models import PandoraItem


TOKEN_RE = re.compile(r"[a-z0-9_À-ÿ]{2,}", re.IGNORECASE)


def _tokenize(text: str) -> list[str]:
    base = [m.group(0).lower() for m in TOKEN_RE.finditer(text or "")]
    # Add character 3-grams for partial/fuzzy semantic matching without external deps
    grams: list[str] = []
    for tok in base:
        grams.append(tok)
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                grams.append(f"~{tok[i:i+3]}")
    return grams


class EmbeddingProvider:
    """Extensible interface for local or API-based embedding providers."""

    def embed_sparse(self, text: str) -> dict[str, float]:
        raise NotImplementedError


class LocalTfidfEmbedder(EmbeddingProvider):
    """Zero-dependency local TF-IDF + char-ngram vector embedder."""

    def __init__(self, corpus_texts: list[str]) -> None:
        doc_freq: Counter[str] = Counter()
        total_docs = max(len(corpus_texts), 1)
        for text in corpus_texts:
            unique_toks = set(_tokenize(text))
            for tok in unique_toks:
                doc_freq[tok] += 1
        self._idf: dict[str, float] = {
            tok: math.log((1 + total_docs) / (1 + df)) + 1.0 for tok, df in doc_freq.items()
        }

    def embed_sparse(self, text: str) -> dict[str, float]:
        toks = _tokenize(text)
        if not toks:
            return {}
        tf = Counter(toks)
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for tok, count in tf.items():
            w = (1.0 + math.log(count)) * self._idf.get(tok, 1.5)
            vec[tok] = w
            norm_sq += w * w
        norm = math.sqrt(norm_sq) or 1.0
        return {k: v / norm for k, v in vec.items()}


def cosine_sparse(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b[k] for k, v in a.items() if k in b)


def hybrid_rank(
    query: str,
    bm25_hits: list[PandoraItem],
    all_items: list[PandoraItem],
    *,
    limit: int = 20,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    """Combine SQLite FTS5 BM25 hits with local vector cosine similarity via RRF."""
    if not query.strip():
        return [
            {"item": it, "score": 1.0, "matchedVia": "list"}
            for it in all_items[:limit]
        ]

    corpus = [f"{it.name} {it.description} {' '.join(it.tags)} {' '.join(it.triggers)} {it.body}" for it in all_items]
    embedder = LocalTfidfEmbedder(corpus)
    q_vec = embedder.embed_sparse(query)

    vector_scored: list[tuple[float, PandoraItem]] = []
    for it, doc_text in zip(all_items, corpus):
        sim = cosine_sparse(q_vec, embedder.embed_sparse(doc_text))
        if sim > 0.04:
            vector_scored.append((sim, it))
    vector_scored.sort(key=lambda pair: pair[0], reverse=True)

    bm25_rank = {it.id: idx + 1 for idx, it in enumerate(bm25_hits)}
    vec_rank = {it.id: idx + 1 for idx, (_, it) in enumerate(vector_scored)}
    by_id = {it.id: it for it in all_items}

    candidate_ids = set(bm25_rank.keys()) | set(vec_rank.keys())
    fused: list[dict[str, Any]] = []
    for iid in candidate_ids:
        item = by_id.get(iid)
        if not item:
            continue
        score = 0.0
        in_bm25 = iid in bm25_rank
        in_vec = iid in vec_rank
        if in_bm25:
            score += 1.0 / (rrf_k + bm25_rank[iid])
        if in_vec:
            score += 1.0 / (rrf_k + vec_rank[iid])
        matched_via = "hybrid" if (in_bm25 and in_vec) else ("bm25" if in_bm25 else "vector")
        fused.append({"item": item, "score": round(score * 100, 4), "matchedVia": matched_via})

    fused.sort(key=lambda row: row["score"], reverse=True)
    return fused[:limit]
