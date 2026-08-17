import logging
import re
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from models.database import db
from models.regulation import RegulatoryDocument
from models.regulatory_chunk import RegulatoryChunk

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self):
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._chunks: list[RegulatoryChunk] = []

    def rebuild_index(self) -> int:
        self._chunks = RegulatoryChunk.query.order_by(
            RegulatoryChunk.document_id, RegulatoryChunk.chunk_index
        ).all()
        texts = [c.text for c in self._chunks]
        if not texts:
            self._vectorizer = None
            self._matrix = None
            logger.info("RAG index empty")
            return 0
        self._vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
        self._matrix = self._vectorizer.fit_transform(texts)
        logger.info("RAG index rebuilt with %d chunks", len(texts))
        return len(texts)

    def retrieve(self, query: str, top_k: int = 5, jurisdiction: str | None = None) -> list[dict[str, Any]]:
        if not self._chunks or self._vectorizer is None or self._matrix is None:
            self.rebuild_index()
        if not self._chunks or self._vectorizer is None or self._matrix is None:
            return self._keyword_fallback(query, top_k, jurisdiction)

        query_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self._matrix).flatten()
        ranked = sorted(enumerate(scores), key=lambda x: (-x[1], self._chunks[x[0]].id))

        results = []
        for idx, score in ranked:
            chunk = self._chunks[idx]
            meta = chunk.chunk_metadata or {}
            jur = meta.get("jurisdiction")
            if jurisdiction and jur and jur != jurisdiction:
                continue
            doc = db.session.get(RegulatoryDocument, chunk.document_id)
            results.append(
                {
                    "document": meta.get("document") or (doc.filename if doc else "unknown"),
                    "page": meta.get("page"),
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                    "jurisdiction": jur,
                    "score": float(score),
                }
            )
            if len(results) >= top_k:
                break
        if not results:
            return self._keyword_fallback(query, top_k, jurisdiction)
        return results

    def _keyword_fallback(
        self, query: str, top_k: int, jurisdiction: str | None
    ) -> list[dict[str, Any]]:
        tokens = set(re.findall(r"\w+", query.lower()))
        chunks = RegulatoryChunk.query.all()
        scored = []
        for chunk in chunks:
            meta = chunk.chunk_metadata or {}
            jur = meta.get("jurisdiction")
            if jurisdiction and jur and jur != jurisdiction:
                continue
            text_lower = chunk.text.lower()
            score = sum(1 for t in tokens if t in text_lower)
            if score > 0:
                doc = db.session.get(RegulatoryDocument, chunk.document_id)
                scored.append(
                    (
                        score,
                        {
                            "document": meta.get("document") or (doc.filename if doc else "unknown"),
                            "page": meta.get("page"),
                            "chunk_index": chunk.chunk_index,
                            "text": chunk.text,
                            "jurisdiction": jur,
                            "score": float(score),
                        },
                    )
                )
        scored.sort(key=lambda x: (-x[0], x[1]["chunk_index"]))
        return [item[1] for item in scored[:top_k]]

    def build_query_from_context(self, matches: list[dict], conflict: bool) -> str:
        parts = ["maritime regulatory precedence jurisdiction boundary conflict resolution"]
        for m in matches:
            parts.append(m.get("jurisdiction", ""))
            parts.append(m.get("rule_type", ""))
            parts.append(m.get("rule_description") or "")
        if conflict:
            parts.append("conflicting regulations anchoring transit port authority")
        return " ".join(p for p in parts if p)
