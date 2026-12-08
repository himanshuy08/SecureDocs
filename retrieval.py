"""
retrieval.py - Find the best chunks for a question, using ONLY chunks the user may see.

Steps: permission filter -> vector search + BM25 -> merge (RRF) -> rerank -> top 4.
Test: python test_retrieval.py
"""

import re
from functools import cache

from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder

from config import (
    ALL_GROUPS, BM25_CANDIDATES, RELEVANCE_THRESHOLD, RERANK_CANDIDATES, RERANKER_DEVICE,
    RERANKER_MODEL, RRF_K, TOP_K, VECTOR_CANDIDATES,
)
from ingest import get_collection
from llm import embed_query


@cache  # load once, then reuse
def get_reranker() -> CrossEncoder:
    """Load the cross-encoder reranker (first run downloads it, ~90 MB)."""
    print("Loading reranker...")
    return CrossEncoder(RERANKER_MODEL, device=RERANKER_DEVICE)


def build_filter(groups: list[str]) -> dict | None:
    """ChromaDB filter: a chunk is allowed if any of the user's groups is True."""
    conditions = [{f"allow_{group}": True} for group in groups if group in ALL_GROUPS]
    if not conditions:
        return None  # no valid groups = no access
    if len(conditions) == 1:
        return conditions[0]  # ChromaDB's $or needs 2+ conditions
    return {"$or": conditions}


def load_allowed_chunks(collection, where: dict) -> dict[str, dict]:
    """Fetch every chunk the user may see, as {chunk_id: chunk}."""
    result = collection.get(where=where)
    return {
        chunk_id: {"id": chunk_id, "text": text, **metadata}
        for chunk_id, text, metadata in zip(result["ids"], result["documents"], result["metadatas"])
    }


def vector_search(collection, question: str, where: dict) -> list[str]:
    """Meaning-based search. Returns chunk ids, best first."""
    result = collection.query(query_embeddings=[embed_query(question)], n_results=VECTOR_CANDIDATES, where=where)
    return result["ids"][0]


def tokenize(text: str) -> list[str]:
    """Lowercase words, e.g. "Annual Leave!" -> ["annual", "leave"]."""
    return re.findall(r"\w+", text.lower())


def keyword_search(question: str, allowed: dict[str, dict]) -> list[str]:
    """BM25 keyword search over allowed chunks only. Returns chunk ids, best first."""
    chunk_ids = list(allowed)
    bm25 = BM25Okapi([tokenize(allowed[chunk_id]["text"]) for chunk_id in chunk_ids])
    scores = bm25.get_scores(tokenize(question))
    ranked = sorted(zip(chunk_ids, scores), key=lambda pair: pair[1], reverse=True)
    return [chunk_id for chunk_id, score in ranked[:BM25_CANDIDATES] if score > 0]


def rrf_merge(vector_ids: list[str], keyword_ids: list[str]) -> list[str]:
    """Reciprocal rank fusion: score = sum of 1 / (RRF_K + rank) over both lists."""
    scores: dict[str, float] = {}
    for ranking in (vector_ids, keyword_ids):
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (RRF_K + rank)
    return sorted(scores, key=scores.get, reverse=True)


def rerank(question: str, chunks: list[dict]) -> list[dict]:
    """Score each chunk against the question with the cross-encoder, best first."""
    if not chunks:
        return []
    scores = get_reranker().predict([(question, chunk["text"]) for chunk in chunks])
    for chunk, score in zip(chunks, scores):
        chunk["score"] = float(score)
    return sorted(chunks, key=lambda chunk: chunk["score"], reverse=True)


def retrieve(question: str, groups: list[str], top_k: int = TOP_K) -> list[dict]:
    """Return the top chunks for a question, searching only chunks the user's groups allow."""
    # Filter BEFORE searching, never after: forbidden chunks are never scored or returned,
    # so a later bug can't leak them, and the top results can't all be forbidden.
    where = build_filter(groups)
    if where is None:
        return []

    collection = get_collection()
    allowed = load_allowed_chunks(collection, where)
    vector_ids = vector_search(collection, question, where)  # filter applied inside ChromaDB
    keyword_ids = keyword_search(question, allowed)  # BM25 sees allowed chunks only

    candidate_ids = rrf_merge(vector_ids, keyword_ids)[:RERANK_CANDIDATES]
    return rerank(question, [allowed[chunk_id] for chunk_id in candidate_ids])[:top_k]


def has_restricted_match(question: str, groups: list[str]) -> bool:
    """Search ALL chunks; True if a forbidden one matches well. Only True/False leaves here."""
    for chunk in retrieve(question, ALL_GROUPS):
        allowed = any(chunk.get(f"allow_{group}") for group in groups)
        if not allowed and chunk["score"] >= RELEVANCE_THRESHOLD:
            return True
    return False
