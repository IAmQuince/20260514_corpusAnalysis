from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from typing import Iterable, List, Sequence

from .corpus_model import Corpus, PageRecord
from .tokenizer import ngram_counter, normalize_whitespace, tokenize_surface_tokens
from .context_engine import find_text_occurrences, pages_for_scope


@dataclass
class ScopeSettings:
    mode: str = "all"  # all, live, selected
    selected_document_ids: List[str] = field(default_factory=list)
    live_document_ids: List[str] = field(default_factory=list)
    page_start: int = 0
    page_end: int = 0
    include_term: str = ""
    exclude_term: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict | None) -> "ScopeSettings":
        data = dict(data or {})
        valid = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in valid})


@dataclass
class WordCountRow:
    rank: int
    word: str
    count: int
    per_1000_words: float
    percent_of_corpus: float
    document_count: int
    page_count: int
    first_occurrence: str = ""
    last_occurrence: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AnalysisResult:
    scope: ScopeSettings
    total_words: int
    unique_words: int
    rows: List[WordCountRow]
    raw_counter: Counter

    def to_table(self) -> List[dict]:
        return [row.to_dict() for row in self.rows]


def scoped_pages(corpus: Corpus, scope: ScopeSettings | None = None) -> List[PageRecord]:
    # Public compatibility wrapper; actual scope handling is shared with
    # the location/context engine so all views use identical page subsets.
    return list(pages_for_scope(corpus, scope))


def global_word_count(corpus: Corpus, scope: ScopeSettings | None = None, top_n: int = 2000) -> AnalysisResult:
    scope = scope or ScopeSettings()
    pages = scoped_pages(corpus, scope)
    counter: Counter = Counter()
    doc_map = defaultdict(set)
    page_map = defaultdict(set)
    first = {}
    last = {}
    doc_title_by_id = {doc.document_id: doc.title for doc in corpus.document_list()}
    for page in pages:
        document_id = page.document_id
        occs = getattr(page, "token_occurrences", None) or []
        if occs:
            for occ_rec in occs:
                token = occ_rec.token
                counter[token] += 1
                doc_map[token].add(document_id)
                page_key = f"{document_id}:p{page.page_number}"
                page_map[token].add(page_key)
                doc_title = doc_title_by_id.get(document_id, document_id)
                occ = f"{doc_title}, page {page.page_number}, line {occ_rec.line_number}"
                first.setdefault(token, occ)
                last[token] = occ
        else:
            for token in page.tokens:
                counter[token] += 1
                doc_map[token].add(document_id)
                page_key = f"{document_id}:p{page.page_number}"
                page_map[token].add(page_key)
                doc_title = doc_title_by_id.get(document_id, document_id)
                occ = f"{doc_title}, page {page.page_number}"
                first.setdefault(token, occ)
                last[token] = occ
    total = sum(counter.values())
    rows: List[WordCountRow] = []
    for rank, (word, count) in enumerate(counter.most_common(top_n), start=1):
        rows.append(
            WordCountRow(
                rank=rank,
                word=word,
                count=count,
                per_1000_words=(count / total * 1000.0) if total else 0.0,
                percent_of_corpus=(count / total * 100.0) if total else 0.0,
                document_count=len(doc_map[word]),
                page_count=len(page_map[word]),
                first_occurrence=first.get(word, ""),
                last_occurrence=last.get(word, ""),
            )
        )
    return AnalysisResult(scope=scope, total_words=total, unique_words=len(counter), rows=rows, raw_counter=counter)


def context_snippets(
    corpus: Corpus,
    term: str,
    scope: ScopeSettings | None = None,
    *,
    window_chars: int = 90,
    max_snippets: int = 100,
    case_sensitive: bool = False,
) -> List[dict]:
    # Location-aware implementation.  window_chars is retained for API
    # compatibility; snippets now use extracted page-line context where possible.
    return find_text_occurrences(corpus, term, scope, match_type="auto", max_results=max_snippets, case_sensitive=case_sensitive)


def phrase_counts(corpus: Corpus, scope: ScopeSettings | None = None, n: int = 2, top_n: int = 200) -> List[dict]:
    c: Counter = Counter()
    for page in scoped_pages(corpus, scope):
        c.update(ngram_counter(page.tokens, n))
    total = sum(c.values())
    rows = []
    for rank, (phrase, count) in enumerate(c.most_common(top_n), start=1):
        rows.append({
            "rank": rank,
            "phrase": phrase,
            "count": count,
            "per_1000_phrases": (count / total * 1000.0) if total else 0.0,
        })
    return rows


def sentence_statistics(corpus: Corpus, scope: ScopeSettings | None = None) -> dict:
    sentences: List[tuple[str, int, str]] = []
    doc_title_by_id = {doc.document_id: doc.title for doc in corpus.document_list()}
    for page in scoped_pages(corpus, scope):
        records = getattr(page, "sentence_records", None) or []
        if records:
            for rec in records:
                sentences.append((rec.raw_text, page.page_number, doc_title_by_id.get(page.document_id, page.document_id), rec.start_line, rec.end_line))
        else:
            for s in page.sentences:
                sentences.append((s, page.page_number, doc_title_by_id.get(page.document_id, page.document_id), "?", "?"))
    lengths = [len(s.split()) for s, _, _, _, _ in sentences]
    if not lengths:
        return {"count": 0, "average_words": 0, "longest": [], "shortest": []}
    indexed = [
        {"sentence": s, "page": p, "document": d, "start_line": sl, "end_line": el, "word_count": len(s.split())}
        for s, p, d, sl, el in sentences
    ]
    return {
        "count": len(sentences),
        "average_words": sum(lengths) / len(lengths),
        "longest": sorted(indexed, key=lambda x: x["word_count"], reverse=True)[:25],
        "shortest": sorted(indexed, key=lambda x: x["word_count"])[:25],
        "questions": sum(1 for s, _, _, _, _ in sentences if s.strip().endswith("?")),
        "exclamations": sum(1 for s, _, _, _, _ in sentences if s.strip().endswith("!")),
    }

def raw_token_counter(
    corpus: Corpus,
    scope: ScopeSettings | None = None,
    *,
    token_mode: str = "word_only",
    lowercase: bool = True,
    custom_regex: str = "",
) -> Counter:
    """Count tokens directly from raw page text, ignoring stopword filters by default.

    This is used by Sentence Builder and punctuation-aware analysis so common
    sentence words such as "so", "to", "of", and "you" are not silently
    zeroed just because the main analysis panel has stopword filtering enabled.
    """
    counter: Counter = Counter()
    for page in scoped_pages(corpus, scope):
        counter.update(tokenize_surface_tokens(page.raw_text or "", lowercase=lowercase, mode=token_mode, custom_regex=custom_regex))
    return counter

