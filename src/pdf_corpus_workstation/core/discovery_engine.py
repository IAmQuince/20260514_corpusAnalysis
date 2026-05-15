from __future__ import annotations

import random
from collections import Counter
from typing import List

from .analysis_engine import ScopeSettings, global_word_count, scoped_pages, context_snippets
from .context_engine import term_profile
from .corpus_model import Corpus
from .location_index import repeated_sentence_rows


def rarity_band(count: int, total_words: int, unique_words: int, rank: int | None = None) -> str:
    """Classify rarity relative to the active scope.

    This is intentionally simple and transparent; more advanced corpus statistics can
    be layered in later without changing the UI contract.
    """
    if count <= 0:
        return "absent"
    if count == 1:
        return "single-use"
    if unique_words and rank is not None:
        percentile = rank / max(unique_words, 1)
        if percentile <= 0.01:
            return "very common"
        if percentile <= 0.05:
            return "common"
        if percentile <= 0.25:
            return "medium"
    per_1000 = (count / total_words * 1000.0) if total_words else 0.0
    if per_1000 >= 10:
        return "very common"
    if per_1000 >= 3:
        return "common"
    if per_1000 >= 0.5:
        return "medium"
    if count <= 3:
        return "very rare"
    return "rare"


def random_word(corpus: Corpus, scope: ScopeSettings | None = None, mode: str = "uniform") -> str:
    result = global_word_count(corpus, scope, top_n=100000)
    if not result.raw_counter:
        return ""
    words = list(result.raw_counter.keys())
    if mode == "weighted":
        weights = [result.raw_counter[w] for w in words]
        return random.choices(words, weights=weights, k=1)[0]
    if mode == "rare":
        rare = [w for w, c in result.raw_counter.items() if c <= 3]
        return random.choice(rare or words)
    if mode == "medium":
        medium = [w for w, c in result.raw_counter.items() if 4 <= c <= 20]
        return random.choice(medium or words)
    if mode == "common":
        common = [w for w, c in result.raw_counter.most_common(max(10, min(100, len(words) // 10 or 10)))]
        return random.choice(common or words)
    return random.choice(words)


def random_words(corpus: Corpus, scope: ScopeSettings | None = None, count: int = 5, mode: str = "uniform") -> List[str]:
    out: List[str] = []
    seen = set()
    for _ in range(max(1, count * 5)):
        w = random_word(corpus, scope, mode)
        if w and w not in seen:
            seen.add(w)
            out.append(w)
        if len(out) >= count:
            break
    return out


def random_sentence(corpus: Corpus, scope: ScopeSettings | None = None, *, repeated_only: bool = False) -> str:
    if repeated_only:
        rows = repeated_sentence_rows(corpus, scope, min_count=2, top_n=10000)
        return random.choice(rows)["sentence"] if rows else ""
    sentences: List[str] = []
    for page in scoped_pages(corpus, scope):
        records = getattr(page, "sentence_records", None) or []
        if records:
            sentences.extend([rec.raw_text for rec in records])
        else:
            sentences.extend(page.sentences)
    return random.choice(sentences) if sentences else ""


def sentence_discovery_report(corpus: Corpus, sentence: str, scope: ScopeSettings | None = None) -> dict:
    if not sentence:
        return {"sentence": "", "count": 0, "locations": []}
    from .location_index import normalize_sentence_key

    key = normalize_sentence_key(sentence)
    rows = repeated_sentence_rows(corpus, scope, min_count=1, top_n=100000)
    for row in rows:
        if row.get("normalized_sentence") == key:
            return row
    return {"sentence": sentence, "normalized_sentence": key, "count": 1, "locations": []}


def random_repeated_sentence_report(corpus: Corpus, scope: ScopeSettings | None = None) -> dict:
    rows = repeated_sentence_rows(corpus, scope, min_count=2, top_n=10000)
    return random.choice(rows) if rows else {"sentence": "", "count": 0, "locations": []}


def discovery_report_for_term(corpus: Corpus, term: str, scope: ScopeSettings | None = None) -> dict:
    result = global_word_count(corpus, scope, top_n=100000)
    ranked = {row.word: row.rank for row in result.rows}
    profile = term_profile(corpus, term, scope) if term else {"term": "", "count": 0, "locations": [], "snippets": []}
    count = result.raw_counter.get(term, profile.get("count", 0))
    profile.update(
        {
            "term": term,
            "count": count,
            "rank": ranked.get(term, 0),
            "total_words": result.total_words,
            "unique_words": result.unique_words,
            "per_1000_words": (count / result.total_words * 1000.0) if result.total_words else 0.0,
            "rarity": rarity_band(count, result.total_words, result.unique_words, ranked.get(term)),
            "snippets": profile.get("snippets") or context_snippets(corpus, term, scope, max_snippets=25),
        }
    )
    return profile
