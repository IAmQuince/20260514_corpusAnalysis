from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import List

from .analysis_engine import ScopeSettings, scoped_pages, context_snippets
from .corpus_model import Corpus


@dataclass
class ComparisonItem:
    label: str
    pattern: str
    match_type: str = "word"  # word, phrase, regex
    enabled: bool = True

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ComparisonItem":
        return cls(**data)


@dataclass
class ComparisonRow:
    label: str
    pattern: str
    match_type: str
    count: int
    per_1000_words: float
    document_count: int
    page_count: int

    def to_dict(self) -> dict:
        return asdict(self)


def compile_item_regex(item: ComparisonItem, case_sensitive: bool = False) -> re.Pattern:
    flags = 0 if case_sensitive else re.IGNORECASE
    if item.match_type == "regex":
        return re.compile(item.pattern, flags)
    escaped = re.escape(item.pattern.strip())
    if item.match_type == "word":
        return re.compile(rf"\b{escaped}\b", flags)
    return re.compile(escaped, flags)


def run_comparison(
    corpus: Corpus,
    items: List[ComparisonItem],
    scope: ScopeSettings | None = None,
    *,
    case_sensitive: bool = False,
) -> List[ComparisonRow]:
    pages = scoped_pages(corpus, scope)
    total_words = sum(len(page.tokens) for page in pages)
    rows: List[ComparisonRow] = []
    for item in items:
        if not item.enabled or not item.pattern.strip():
            continue
        try:
            rx = compile_item_regex(item, case_sensitive)
        except re.error as exc:
            rows.append(ComparisonRow(item.label or item.pattern, item.pattern, item.match_type, 0, 0.0, 0, 0))
            continue
        count = 0
        docs = set()
        page_keys = set()
        for page in pages:
            matches = list(rx.finditer(page.raw_text or ""))
            if matches:
                count += len(matches)
                docs.add(page.document_id)
                page_keys.add((page.document_id, page.page_number))
        rows.append(
            ComparisonRow(
                label=item.label or item.pattern,
                pattern=item.pattern,
                match_type=item.match_type,
                count=count,
                per_1000_words=(count / total_words * 1000.0) if total_words else 0.0,
                document_count=len(docs),
                page_count=len(page_keys),
            )
        )
    return rows


def comparison_context(corpus: Corpus, item: ComparisonItem, scope: ScopeSettings | None = None) -> List[dict]:
    return context_snippets(corpus, item.pattern, scope, max_snippets=200)
