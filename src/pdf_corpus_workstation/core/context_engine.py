from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Iterable, List

from .location_index import format_location, normalize_token_key
from .tokenizer import normalize_whitespace


def pages_for_scope(corpus, scope=None):
    if scope is None:
        return corpus.pages()
    mode = getattr(scope, "mode", "all") or "all"
    selected = list(getattr(scope, "selected_document_ids", []) or [])
    live_ids = list(getattr(scope, "live_document_ids", []) or [])
    if mode == "selected":
        pages = corpus.pages(selected) if selected else []
    elif mode == "live":
        pages = corpus.pages(live_ids) if live_ids else []
    else:
        pages = corpus.pages()
    out = []
    include = (getattr(scope, "include_term", "") or "").lower().strip()
    exclude = (getattr(scope, "exclude_term", "") or "").lower().strip()
    page_start = getattr(scope, "page_start", 0) or 0
    page_end = getattr(scope, "page_end", 0) or 0
    for page in pages:
        if page_start and page.page_number < page_start:
            continue
        if page_end and page.page_number > page_end:
            continue
        hay = (page.raw_text or "").lower()
        if include and include not in hay:
            continue
        if exclude and exclude in hay:
            continue
        out.append(page)
    return out


def _compile_term(term: str, match_type: str = "auto", case_sensitive: bool = False):
    flags = 0 if case_sensitive else re.IGNORECASE
    if match_type == "regex":
        return re.compile(term, flags)
    escaped = re.escape(term)
    if match_type == "word" or (match_type == "auto" and re.match(r"^\w+$", term or "")):
        return re.compile(rf"\b{escaped}\b", flags)
    return re.compile(escaped, flags)


def _line_context(page, line_number: int, radius: int = 1) -> str:
    lines = getattr(page, "lines", []) or []
    if not lines:
        return normalize_whitespace(page.raw_text or "")
    selected = [line.text for line in lines if line_number - radius <= line.line_number <= line_number + radius]
    return normalize_whitespace(" ".join(selected))


def find_text_occurrences(corpus, term: str, scope=None, *, match_type: str = "auto", max_results: int = 200, case_sensitive: bool = False) -> List[dict]:
    if not term:
        return []
    try:
        rx = _compile_term(term, match_type, case_sensitive)
    except re.error:
        return []
    rows: List[dict] = []
    for page in pages_for_scope(corpus, scope):
        doc = corpus.documents.get(page.document_id)
        lines = getattr(page, "lines", []) or []
        if lines:
            for line in lines:
                for match in rx.finditer(line.text):
                    row = {
                        "document_id": page.document_id,
                        "document": doc.title if doc else page.document_id,
                        "page": page.page_number,
                        "line": line.line_number,
                        "line_number": line.line_number,
                        "start_line": line.line_number,
                        "end_line": line.line_number,
                        "match": match.group(0),
                        "snippet": _line_context(page, line.line_number),
                    }
                    row["location"] = format_location(row)
                    rows.append(row)
                    if len(rows) >= max_results:
                        return rows
        else:
            text = page.raw_text or ""
            for match in rx.finditer(text):
                start = max(0, match.start() - 90)
                end = min(len(text), match.end() + 90)
                row = {
                    "document_id": page.document_id,
                    "document": doc.title if doc else page.document_id,
                    "page": page.page_number,
                    "line": "?",
                    "line_number": "?",
                    "start_line": "?",
                    "end_line": "?",
                    "match": match.group(0),
                    "snippet": normalize_whitespace(text[start:end]),
                }
                row["location"] = format_location(row)
                rows.append(row)
                if len(rows) >= max_results:
                    return rows
    return rows


def token_occurrence_rows(corpus, term: str, scope=None, *, max_results: int = 500) -> List[dict]:
    key = normalize_token_key(term)
    rows: List[dict] = []
    for page in pages_for_scope(corpus, scope):
        doc = corpus.documents.get(page.document_id)
        for occ in getattr(page, "token_occurrences", []) or []:
            if occ.normalized_token == key:
                row = {
                    "document_id": page.document_id,
                    "document": doc.title if doc else page.document_id,
                    "page": page.page_number,
                    "line": occ.line_number,
                    "line_number": occ.line_number,
                    "start_line": occ.line_number,
                    "end_line": occ.line_number,
                    "match": occ.token,
                    "snippet": _line_context(page, occ.line_number),
                    "sentence_id": occ.sentence_id,
                }
                row["location"] = format_location(row)
                rows.append(row)
                if len(rows) >= max_results:
                    return rows
    if not rows:
        rows = find_text_occurrences(corpus, term, scope, match_type="word", max_results=max_results)
    return rows


def term_profile(corpus, term: str, scope=None) -> dict:
    rows = token_occurrence_rows(corpus, term, scope, max_results=100000)
    docs = {r["document_id"] for r in rows}
    pages = {(r["document_id"], r["page"]) for r in rows}
    page_counts = Counter((r["document"], r["page"]) for r in rows)
    top_page = page_counts.most_common(1)[0] if page_counts else None
    return {
        "term": term,
        "count": len(rows),
        "document_count": len(docs),
        "page_count": len(pages),
        "first_location": rows[0]["location"] if rows else "",
        "last_location": rows[-1]["location"] if rows else "",
        "most_concentrated_page": f"{top_page[0][0]}, page {top_page[0][1]} ({top_page[1]} uses)" if top_page else "",
        "locations": rows,
        "snippets": rows[:50],
    }
