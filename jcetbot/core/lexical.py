"""Immutable pure-Python dual TF-IDF (word 1-2-grams + char_wb 3-5-grams) lexical index."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType
from typing import Any

from jcetbot.core.normalize import normalize_text
from jcetbot.core.stopwords import STOPWORDS


@dataclass(frozen=True)
class Candidate:
    """Ranked retrieval candidate with lexical component scores."""

    slug: str
    score: float
    cos_word: float
    cos_char: float


def _word_ngrams(norm_text: str) -> Counter[str]:
    tokens = [t for t in norm_text.split() if t not in STOPWORDS]
    grams = list(tokens)
    if len(tokens) > 1:
        grams.extend(f"{tokens[idx]} {tokens[idx + 1]}" for idx in range(len(tokens) - 1))
    return Counter(grams)


@lru_cache(maxsize=4096)
def _single_word_char_grams(word: str) -> tuple[str, ...]:
    padded = f" {word} "
    length = len(padded)
    return tuple(
        padded[start : start + n]
        for n in (3, 4, 5)
        if length >= n
        for start in range(length - n + 1)
    )


def _char_wb_ngrams(norm_text: str) -> Counter[str]:
    counts: Counter[str] = Counter()
    for word in norm_text.split():
        counts.update(_single_word_char_grams(word))
    return counts


@dataclass(frozen=True)
class _TfidfSpace:
    """Immutable TF-IDF vector space for a single n-gram representation."""

    idf: Mapping[str, float]
    doc_vectors: tuple[Mapping[str, float], ...]

    @classmethod
    def fit(cls, term_counts: Sequence[Counter[str]]) -> _TfidfSpace:
        n_docs = len(term_counts)
        df: Counter[str] = Counter()
        for counts in term_counts:
            df.update(counts.keys())

        idf = {term: math.log((1.0 + n_docs) / (1.0 + freq)) + 1.0 for term, freq in df.items()}
        vectors: list[Mapping[str, float]] = []
        for counts in term_counts:
            weighted = {term: float(tf) * idf[term] for term, tf in counts.items()}
            norm_sq = sum(val * val for val in weighted.values())
            if norm_sq > 0.0:
                inv_norm = 1.0 / math.sqrt(norm_sq)
                weighted = {term: val * inv_norm for term, val in weighted.items()}
            vectors.append(MappingProxyType(weighted))
        return cls(idf=MappingProxyType(idf), doc_vectors=tuple(vectors))

    def cosine_scores(self, query_counts: Counter[str]) -> list[float]:
        if not query_counts:
            return [0.0] * len(self.doc_vectors)
        q_weighted = {
            term: float(tf) * self.idf[term]
            for term, tf in query_counts.items()
            if term in self.idf
        }
        q_norm = math.sqrt(sum(val * val for val in q_weighted.values()))
        if q_norm == 0.0:
            return [0.0] * len(self.doc_vectors)
        q_vec = {term: val / q_norm for term, val in q_weighted.items()}
        return [
            sum(q_val * doc_vec[term] for term, q_val in q_vec.items() if term in doc_vec)
            for doc_vec in self.doc_vectors
        ]


@dataclass(frozen=True)
class LexicalIndex:
    """Immutable lexical index over approved FAQ entries."""

    slugs: tuple[str, ...]
    word_space: _TfidfSpace
    char_space: _TfidfSpace
    synonyms: Mapping[str, tuple[str, ...]]
    lambda_weight: float

    @classmethod
    def build(
        cls,
        faqs: Sequence[Mapping[str, Any]],
        *,
        synonyms: Mapping[str, tuple[str, ...]] | None = None,
        lambda_weight: float = 0.6,
    ) -> LexicalIndex:
        """Build a LexicalIndex from approved FAQs only."""
        if not 0.0 <= lambda_weight <= 1.0:
            raise ValueError(f"lambda_weight must be in [0, 1], got {lambda_weight}")

        approved = [f for f in faqs if f.get("status") == "approved"]
        if not approved:
            raise ValueError("Cannot build LexicalIndex: no approved FAQs provided")

        syn_map: Mapping[str, tuple[str, ...]] = MappingProxyType(
            dict(synonyms) if synonyms else {}
        )
        slugs: list[str] = []
        word_counts: list[Counter[str]] = []
        char_counts: list[Counter[str]] = []
        for faq in approved:
            slugs.append(str(faq["slug"]))
            parts = [
                str(faq.get("question", "")),
                " ".join(str(a) for a in faq.get("aliases", [])),
                " ".join(str(k) for k in faq.get("keywords", [])),
            ]
            norm_doc = normalize_text(" ".join(parts), syn_map)
            word_counts.append(_word_ngrams(norm_doc))
            char_counts.append(_char_wb_ngrams(norm_doc))

        return cls(
            slugs=tuple(slugs),
            word_space=_TfidfSpace.fit(word_counts),
            char_space=_TfidfSpace.fit(char_counts),
            synonyms=syn_map,
            lambda_weight=lambda_weight,
        )

    def query(self, text: str, k: int = 5) -> list[Candidate]:
        """Return top-k candidates sorted by (-score, slug)."""
        if k <= 0:
            return []
        norm_q = normalize_text(text, self.synonyms)
        if not norm_q:
            return []

        cos_w = self.word_space.cosine_scores(_word_ngrams(norm_q))
        cos_c = self.char_space.cosine_scores(_char_wb_ngrams(norm_q))

        lam = self.lambda_weight
        candidates = [
            Candidate(
                slug=self.slugs[idx],
                score=lam * cos_w[idx] + (1.0 - lam) * cos_c[idx],
                cos_word=cos_w[idx],
                cos_char=cos_c[idx],
            )
            for idx in range(len(self.slugs))
        ]
        candidates.sort(key=lambda c: (-c.score, c.slug))
        return candidates[:k]
