from __future__ import annotations

import math
import logging
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings, settings
from .indexing import PersistentVectorIndex
from .models import Chunk, Document
from .providers import LocalProviders

logger = logging.getLogger("documind.retrieval")

TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "can", "did",
    "do", "does", "for", "from", "had", "has", "have", "how", "i", "in", "is", "it",
    "of", "on", "or", "that", "the", "this", "to", "was", "were", "what", "when",
    "where", "which", "who", "why", "with", "you",
}


def tokenize(text: str) -> list[str]:
    return [word.casefold() for word in TOKEN_RE.findall(text) if word.casefold() not in STOP_WORDS]


def bm25_scores(query: str, texts: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    tokenized = [tokenize(text) for text in texts]
    query_terms = set(tokenize(query))
    if not tokenized or not query_terms:
        return [0.0] * len(texts)
    average_length = sum(map(len, tokenized)) / len(tokenized) or 1.0
    document_frequency = {term: sum(term in set(tokens) for tokens in tokenized) for term in query_terms}
    scores: list[float] = []
    count = len(tokenized)
    for tokens in tokenized:
        length = len(tokens)
        score = 0.0
        for term in query_terms:
            frequency = tokens.count(term)
            if not frequency:
                continue
            inverse_frequency = math.log(1 + (count - document_frequency[term] + 0.5) / (document_frequency[term] + 0.5))
            score += inverse_frequency * (frequency * (k1 + 1)) / (frequency + k1 * (1 - b + b * length / average_length))
        scores.append(score)
    return scores


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: Chunk
    document: Document
    score: float
    lexical_score: float
    semantic_score: float | None


class HybridRetriever:
    def __init__(self, index: PersistentVectorIndex, providers: LocalProviders, config: Settings = settings):
        self.index = index
        self.providers = providers
        self.config = config

    def search(self, db: Session, query: str, top_k: int = 5, document_ids: list[str] | None = None) -> list[RetrievedChunk]:
        stmt = select(Chunk, Document).join(Document).where(Document.status == "ready")
        if document_ids:
            stmt = stmt.where(Document.id.in_(document_ids))
        rows = list(db.execute(stmt).all())
        if not rows:
            return []
        chunks = [row[0] for row in rows]
        documents = {row[1].id: row[1] for row in rows}
        lexical = bm25_scores(query, [chunk.text for chunk in chunks])
        lexical_max = max(lexical, default=0.0)
        lexical_normalized = [score / lexical_max if lexical_max else 0.0 for score in lexical]
        chunk_ids = {chunk.id for chunk in chunks}
        dense = self.index.search(query, min(max(top_k * 4, top_k), len(chunks)), allowed_ids=chunk_ids)
        dense_similarity = {chunk_id: max(0.0, min(1.0, (score + 1.0) / 2.0)) for chunk_id, score in dense.items()}
        lexical_by_id = {chunk.id: value for chunk, value in zip(chunks, lexical_normalized)}
        ranked: list[RetrievedChunk] = []
        for chunk in chunks:
            semantic = dense_similarity.get(chunk.id)
            score = 0.45 * lexical_by_id[chunk.id] + 0.55 * (semantic or 0.0)
            ranked.append(RetrievedChunk(chunk, documents[chunk.document_id], score, lexical_by_id[chunk.id], semantic))
        ranked.sort(key=lambda result: result.score, reverse=True)

        candidates = [
            item for item in ranked
            if item.score >= self.config.min_relevance
            and (item.lexical_score > 0 or (item.semantic_score is not None and item.semantic_score >= 0.62))
        ]
        if not candidates:
            logger.info("RAG retrieval produced no candidates query_chars=%d", len(query))
            return []
        rerank_candidates = candidates[:max(top_k * 3, top_k)]
        logger.info(
            "RAG initial candidates query_chars=%d count=%d top=%s",
            len(query), len(candidates),
            [
                (
                    item.document.id, item.chunk.id, item.chunk.page,
                    round(item.score, 4), round(item.lexical_score, 4),
                    round(item.semantic_score, 4) if item.semantic_score is not None else None,
                    re.sub(r"\s+", " ", item.chunk.text[:180]),
                )
                for item in rerank_candidates[:top_k]
            ],
        )
        rerank_scores = self.providers.rerank(query, [item.chunk.text for item in rerank_candidates])
        if rerank_scores is not None and len(rerank_scores) == len(rerank_candidates) and all(
            math.isfinite(score) for score in rerank_scores
        ):
            candidates = [
                RetrievedChunk(item.chunk, item.document, rerank_scores[index], item.lexical_score, item.semantic_score)
                for index, item in enumerate(rerank_candidates)
            ]
            candidates.sort(key=lambda item: item.score, reverse=True)
            logger.info(
                "RAG reranked candidates query_chars=%d top=%s",
                len(query),
                [
                    (
                        item.document.id, item.chunk.id, item.chunk.page,
                        round(item.score, 4), round(item.lexical_score, 4),
                        round(item.semantic_score, 4) if item.semantic_score is not None else None,
                        re.sub(r"\s+", " ", item.chunk.text[:180]),
                    )
                    for item in candidates[:top_k]
                ],
            )
        elif rerank_scores is not None:
            logger.warning(
                "RAG reranker returned invalid scores expected=%d received=%d; preserving hybrid ranking",
                len(rerank_candidates), len(rerank_scores),
            )
        results = candidates[:top_k]
        logger.info(
            "RAG selected results query_chars=%d count=%d results=%s",
            len(query), len(results),
            [
                (
                    item.document.id, item.chunk.id, item.chunk.page,
                    round(item.score, 4), round(item.lexical_score, 4),
                    round(item.semantic_score, 4) if item.semantic_score is not None else None,
                )
                for item in results
            ],
        )
        return results
