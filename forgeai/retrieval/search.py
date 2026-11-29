"""Hybrid retrieval engine — SQLite FTS5 BM25 + TF-IDF + char-ngram cosine fused via RRF."""
from __future__ import annotations

import math
import re
import sqlite3
import threading
from collections import Counter
from typing import Any, Optional

from forgeai.schemas.documents import Chunk

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could",
    "did", "do", "does", "for", "from", "had", "has", "have", "how", "i",
    "if", "in", "into", "is", "it", "its", "may", "me", "my", "no", "not",
    "of", "on", "or", "our", "out", "should", "so", "some", "such", "than",
    "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "to", "us", "was", "we", "were", "what", "when", "where", "which", "who",
    "will", "with", "would", "you", "your",
}


class RetrievalIndex:
    """Hybrid retrieval index combining SQLite FTS5 BM25 and TF-IDF cosine similarity via RRF.

    Handles:
    - SQLite FTS5 negative BM25 ordering (ORDER BY bm25(chunks_fts) ASC)
    - FTS5 punctuation / boolean keyword (NOT, OR, AND, NEAR) escaping
    - English stopword removal
    - Reciprocal Rank Fusion (k=60) with configurable hybrid_alpha
    """

    def __init__(self, chunks: list[Chunk] | None = None, db_path: str = ":memory:"):
        self._chunks: list[Chunk] = []
        self._chunk_by_id: dict[str, Chunk] = {}
        self._doc_freqs: Counter = Counter()
        self._total_docs: int = 0
        self._tfidf_vectors: list[dict[str, float]] = []
        self._sem_idf: dict[str, float] = {}
        self._sem_vectors: list[dict[str, float]] = []
        self._db_path = db_path
        self._db_lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None
        self._managed_by_cache: bool = False
        if chunks is not None:
            self.build(chunks)

    def close(self, force: bool = False) -> None:
        if self._managed_by_cache and not force:
            return
        with self._db_lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                except Exception:
                    pass
                self._conn = None

    def __del__(self) -> None:
        self.close(force=True)

    def build(self, chunks: list[Chunk]) -> None:
        """Build SQLite FTS5 table and TF-IDF index from chunks."""
        self._chunks = list(chunks)
        self._chunk_by_id = {c.chunk_id: c for c in self._chunks}
        self._total_docs = len(self._chunks)

        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

        if not self._chunks:
            self._tfidf_vectors = []
            self._sem_idf = {}
            self._sem_vectors = []
            return

        # Build in-memory (or persisted) SQLite FTS5 database
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.execute("DROP TABLE IF EXISTS chunks_fts")
        self._conn.execute(
            "CREATE VIRTUAL TABLE chunks_fts USING fts5(chunk_id UNINDEXED, doc_id, content, tokenize='unicode61')"
        )
        self._conn.executemany(
            "INSERT INTO chunks_fts (chunk_id, doc_id, content) VALUES (?, ?, ?)",
            [(c.chunk_id, c.document_id, c.content) for c in self._chunks],
        )
        self._conn.commit()

        # Build TF-IDF vectors for dense/lexical fallback + RRF fusion
        tokenized = [self._tokenize(c.content) for c in self._chunks]
        self._doc_freqs = Counter()
        for tokens in tokenized:
            for token in set(tokens):
                self._doc_freqs[token] += 1

        self._tfidf_vectors = []
        for tokens in tokenized:
            tf = Counter(tokens)
            vec: dict[str, float] = {}
            denom = len(tokens) or 1
            for term, count in tf.items():
                tf_val = count / denom
                idf = math.log(1 + (self._total_docs - self._doc_freqs[term] + 0.5) / (self._doc_freqs[term] + 0.5))
                vec[term] = tf_val * idf
            self._tfidf_vectors.append(vec)

        # Build local character-ngram semantic embeddings (plus LSA compression when >=4 docs)
        self._build_semantic_embeddings([c.content for c in self._chunks])

    @staticmethod
    def _char_ngrams(text: str) -> Counter:
        """Word-bounded 3..5 char n-grams for lightweight fuzzy/morphological matching."""
        counts: Counter = Counter()
        for tok in re.findall(r"[a-z0-9]+", text.lower()):
            padded = f" {tok} "
            t_len = len(padded)
            for n in (3, 4, 5):
                if t_len >= n:
                    for i in range(t_len - n + 1):
                        counts[padded[i : i + n]] += 1
        return counts

    @staticmethod
    def _l2_normalize(vec: dict[str, float]) -> dict[str, float]:
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm <= 0.0:
            return {}
        return {k: v / norm for k, v in vec.items()}

    def _build_semantic_embeddings(self, texts: list[str]) -> None:
        ng_lists = [self._char_ngrams(t) for t in texts]
        if not any(ng_lists):
            self._sem_idf = {}
            self._sem_vectors = []
            return
        df: Counter = Counter()
        for cnt in ng_lists:
            for gram in cnt:
                df[gram] += 1
        n_docs = len(texts)
        self._sem_idf = {
            gram: math.log((1.0 + n_docs) / (1.0 + freq)) + 1.0
            for gram, freq in df.items()
        }
        self._sem_vectors = []
        for cnt in ng_lists:
            raw = {g: (1.0 + math.log(c)) * self._sem_idf[g] for g, c in cnt.items()}
            self._sem_vectors.append(self._l2_normalize(raw))

    @staticmethod
    def _expand_semantic_query(query: str) -> str:
        low = query.lower()
        extras: list[str] = []
        expansions = [
            ("mfa", "multi-factor authentication"),
            ("multi-factor", "mfa authentication"),
            ("pto", "annual leave vacation"),
            ("sso", "single sign-on"),
            ("vpn", "virtual private network"),
        ]
        for k, v in expansions:
            if k in low:
                extras.append(v)
        return f"{query} {' '.join(extras)}".strip() if extras else query

    def _semantic_scores(self, query: str) -> list[tuple[int, float]]:
        if not self._sem_vectors or not self._sem_idf:
            return []
        expanded = self._expand_semantic_query(query)
        q_cnt = self._char_ngrams(expanded)
        q_raw = {g: (1.0 + math.log(c)) * self._sem_idf[g] for g, c in q_cnt.items() if g in self._sem_idf}
        q_vec = self._l2_normalize(q_raw)
        if not q_vec:
            return []
        scored: list[tuple[int, float]] = []
        for idx, d_vec in enumerate(self._sem_vectors):
            sim = sum(qv * d_vec[g] for g, qv in q_vec.items() if g in d_vec)
            if sim > 0.14:
                scored.append((idx, sim))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def _sanitize_fts_query(self, query: str) -> str:
        """Tokenize query, remove stopwords & FTS5 boolean operators, quote tokens, join with OR."""
        raw_tokens = re.findall(r"[A-Za-z0-9_]+", query.lower())
        filtered = [t for t in raw_tokens if t not in STOPWORDS and len(t) > 1]
        if not filtered:
            filtered = [t for t in raw_tokens if len(t) > 1]
        if not filtered:
            return ""
        # Deduplicate preserving order
        seen = set()
        unique = []
        for t in filtered:
            if t not in seen:
                seen.add(t)
                unique.append(f'"{t}"')
        return " OR ".join(unique)

    def _fts5_ranks(self, query: str, limit: int) -> dict[str, int]:
        """Query FTS5 with ORDER BY bm25 ASC (SQLite BM25 scores are negative!)."""
        with self._db_lock:
            if not self._conn:
                return {}
            fts_query = self._sanitize_fts_query(query)
            if not fts_query:
                return {}
            try:
                rows = self._conn.execute(
                    "SELECT chunk_id, bm25(chunks_fts, 1.0, 2.0) AS score "
                    "FROM chunks_fts WHERE chunks_fts MATCH ? "
                    "ORDER BY bm25(chunks_fts, 1.0, 2.0) ASC LIMIT ?",
                    (fts_query, limit),
                ).fetchall()
                return {cid: rank + 1 for rank, (cid, _score) in enumerate(rows)}
            except sqlite3.OperationalError:
                return {}

    def _tfidf_scores(self, query: str) -> list[tuple[int, float]]:
        """Compute TF-IDF cosine similarity for all chunks."""
        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []
        query_tf = Counter(query_tokens)
        query_vec: dict[str, float] = {}
        denom = len(query_tokens) or 1
        for term, count in query_tf.items():
            tf_val = count / denom
            df = self._doc_freqs.get(term, 0)
            idf = math.log(1 + (self._total_docs - df + 0.5) / (df + 0.5))
            query_vec[term] = tf_val * idf

        q_norm = math.sqrt(sum(v ** 2 for v in query_vec.values())) or 1.0
        scored: list[tuple[int, float]] = []
        for idx, doc_vec in enumerate(self._tfidf_vectors):
            dot = sum(query_vec[t] * doc_vec[t] for t in query_vec if t in doc_vec)
            if dot > 0:
                d_norm = math.sqrt(sum(v ** 2 for v in doc_vec.values())) or 1.0
                scored.append((idx, dot / (q_norm * d_norm)))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def search(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.0,
        hybrid_alpha: float = 0.5,
        metadata_filters: dict[str, Any] | None = None,
    ) -> list[tuple[Chunk, float]]:
        """Search index using RRF fusion over SQLite FTS5 BM25 and TF-IDF cosine similarity."""
        if not self._chunks or not query or not query.strip():
            return []

        candidate_limit = max(top_k * 4, 20)
        expanded_query = self._expand_semantic_query(query)
        fts_ranks = self._fts5_ranks(expanded_query, limit=candidate_limit)
        tfidf_list = self._tfidf_scores(expanded_query)
        tfidf_ranks = {self._chunks[idx].chunk_id: rank + 1 for rank, (idx, _) in enumerate(tfidf_list[:candidate_limit])}
        tfidf_raw = {self._chunks[idx].chunk_id: score for idx, score in tfidf_list}
        sem_list = self._semantic_scores(query)
        sem_ranks = {self._chunks[idx].chunk_id: rank + 1 for rank, (idx, _) in enumerate(sem_list[:candidate_limit])}
        sem_raw = {self._chunks[idx].chunk_id: score for idx, score in sem_list}

        rrf_k = 60.0
        lex_weight = 1.0 - hybrid_alpha
        sem_weight = hybrid_alpha

        # Boost exact alphanumeric IDs / SKUs (e.g., SP-1002, HW-101)
        exact_codes = re.findall(r"\b[a-z]{1,6}-?\d{2,6}\b", query.lower())

        combined_scores: list[tuple[Chunk, float]] = []
        for chunk in self._chunks:
            if metadata_filters and not self._matches_filters(chunk, metadata_filters):
                continue
            cid = chunk.chunk_id
            r_fts = fts_ranks.get(cid)
            r_tfidf = tfidf_ranks.get(cid)
            r_sem = sem_ranks.get(cid)
            c_low = chunk.content.lower()
            code_hit = any(code in c_low for code in exact_codes) if exact_codes else False
            if r_fts is None and r_tfidf is None and r_sem is None and not code_hit:
                continue

            rrf = 0.0
            if r_fts is not None:
                rrf += lex_weight * (1.0 / (rrf_k + r_fts))
            if r_tfidf is not None:
                rrf += sem_weight * 0.5 * (1.0 / (rrf_k + r_tfidf))
            if r_sem is not None:
                rrf += sem_weight * 0.5 * (1.0 / (rrf_k + r_sem))

            # Normalize RRF into readable [0, 1] range blended with cosine score for threshold stability
            max_possible = (lex_weight + sem_weight) * (1.0 / (rrf_k + 1.0))
            norm_rrf = rrf / max_possible if max_possible > 0 else 0.0
            cos = max(tfidf_raw.get(cid, 0.0), sem_raw.get(cid, 0.0) * 0.75)
            score = round(0.55 * norm_rrf + 0.45 * cos + (0.35 if code_hit else 0.0), 4)

            if score > min_score:
                combined_scores.append((chunk, score))

        combined_scores.sort(key=lambda x: x[1], reverse=True)
        return combined_scores[:top_k]

    @staticmethod
    def _matches_filters(chunk: Chunk, filters: dict[str, Any]) -> bool:
        for key, val in filters.items():
            if key == "document_id" and chunk.document_id != val:
                return False
            elif key in chunk.metadata and chunk.metadata[key] != val:
                return False
        return True

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        """Lowercase alphanumeric tokenization with stopword removal."""
        tokens = re.findall(r"[a-z0-9_]+", text.lower())
        filtered = [t for t in tokens if t not in STOPWORDS]
        return filtered if filtered else tokens
