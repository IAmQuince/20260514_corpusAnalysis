from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Iterable, List

from .occurrence_model import LineRecord, SentenceRecord, TokenOccurrence
from .text_cleaner import TextCleaner
from .tokenizer import normalize_whitespace, split_sentences, tokenize_words

_SENTENCE_END_RE = re.compile(r"[.!?][\"')\]]*\s*$")


def normalize_sentence_key(text: str) -> str:
    """Normalize a sentence for repeat detection without changing display text."""
    text = normalize_whitespace(text or "").lower()
    text = re.sub(r"[\u2018\u2019]", "'", text)
    text = re.sub(r"[\u201c\u201d]", '"', text)
    text = re.sub(r"[^\w\s']+", "", text)
    return normalize_whitespace(text)


def normalize_token_key(text: str) -> str:
    return normalize_whitespace(text or "").lower()


def extract_line_records(raw_text: str, document_id: str, page_number: int) -> List[LineRecord]:
    lines: List[LineRecord] = []
    raw_lines = (raw_text or "").splitlines()
    line_number = 0
    for raw_line in raw_lines:
        cleaned = normalize_whitespace(raw_line)
        if not cleaned:
            continue
        line_number += 1
        lines.append(LineRecord(document_id=document_id, page_number=page_number, line_number=line_number, text=cleaned))
    if not lines and normalize_whitespace(raw_text):
        lines.append(LineRecord(document_id=document_id, page_number=page_number, line_number=1, text=normalize_whitespace(raw_text)))
    return lines


def sentence_records_from_lines(lines: Iterable[LineRecord], document_id: str, page_number: int) -> List[SentenceRecord]:
    records: List[SentenceRecord] = []
    buffer: List[str] = []
    start_line = 1
    last_line = 1

    def flush() -> None:
        nonlocal buffer, start_line, last_line
        text = normalize_whitespace(" ".join(buffer))
        if not text:
            buffer = []
            return
        # Some lines can contain multiple sentences. Split them but keep the same
        # approximate line range because exact layout positions are not always available.
        parts = split_sentences(text) or [text]
        for idx, part in enumerate(parts):
            key = normalize_sentence_key(part)
            if not key:
                continue
            sid = f"{document_id}:p{page_number}:s{len(records)+1}"
            wc = len(tokenize_words(part, lowercase=True))
            records.append(
                SentenceRecord(
                    sentence_id=sid,
                    document_id=document_id,
                    page_number=page_number,
                    start_line=start_line,
                    end_line=last_line,
                    raw_text=normalize_whitespace(part),
                    normalized_text=key,
                    word_count=wc,
                    character_count=len(part),
                )
            )
        buffer = []

    for line in lines:
        if not buffer:
            start_line = line.line_number
        buffer.append(line.text)
        last_line = line.line_number
        if _SENTENCE_END_RE.search(line.text):
            flush()
    if buffer:
        flush()
    return records


def _sentence_for_line(sentence_records: List[SentenceRecord], line_number: int) -> str:
    for sentence in sentence_records:
        if sentence.start_line <= line_number <= sentence.end_line:
            return sentence.sentence_id
    return ""


def token_occurrences_from_lines(lines: Iterable[LineRecord], sentence_records: List[SentenceRecord], cleaner: TextCleaner) -> List[TokenOccurrence]:
    occurrences: List[TokenOccurrence] = []
    index_on_page = 0
    for line in lines:
        sentence_id = _sentence_for_line(sentence_records, line.line_number)
        for token in cleaner.tokens(line.text):
            occurrences.append(
                TokenOccurrence(
                    token=token,
                    normalized_token=normalize_token_key(token),
                    document_id=line.document_id,
                    page_number=line.page_number,
                    line_number=line.line_number,
                    sentence_id=sentence_id,
                    token_index_on_page=index_on_page,
                )
            )
            index_on_page += 1
    return occurrences


def rebuild_page_location_index(page, cleaner: TextCleaner) -> None:
    """Rebuild all page-level derived text/index fields in one place."""
    page.cleaned_text = cleaner.clean_text(page.raw_text)
    page.lines = extract_line_records(page.raw_text, page.document_id, page.page_number)
    page.sentence_records = sentence_records_from_lines(page.lines, page.document_id, page.page_number)
    page.sentences = [s.raw_text for s in page.sentence_records]
    page.token_occurrences = token_occurrences_from_lines(page.lines, page.sentence_records, cleaner)
    page.tokens = [occ.token for occ in page.token_occurrences]


def repeated_sentence_rows(corpus, scope=None, *, min_count: int = 2, top_n: int = 250) -> List[dict]:
    from .context_engine import pages_for_scope

    counter: Counter = Counter()
    examples: dict[str, str] = {}
    locations: dict[str, list[dict]] = defaultdict(list)
    for page in pages_for_scope(corpus, scope):
        records = getattr(page, "sentence_records", None) or []
        if not records and getattr(page, "sentences", None):
            # Backward-compatible fallback for old projects.
            records = sentence_records_from_lines(extract_line_records(page.raw_text, page.document_id, page.page_number), page.document_id, page.page_number)
        doc = corpus.documents.get(page.document_id)
        for sentence in records:
            key = sentence.normalized_text or normalize_sentence_key(sentence.raw_text)
            if not key:
                continue
            counter[key] += 1
            examples.setdefault(key, sentence.raw_text)
            locations[key].append(
                {
                    "document_id": sentence.document_id,
                    "document": doc.title if doc else sentence.document_id,
                    "page": sentence.page_number,
                    "start_line": sentence.start_line,
                    "end_line": sentence.end_line,
                    "sentence": sentence.raw_text,
                    "normalized_sentence": key,
                    "word_count": sentence.word_count,
                    "character_count": sentence.character_count,
                }
            )
    rows = []
    for rank, (key, count) in enumerate(counter.most_common(), start=1):
        if count < min_count:
            continue
        locs = locations[key]
        docs = {loc["document_id"] for loc in locs}
        pages = {(loc["document_id"], loc["page"]) for loc in locs}
        rows.append(
            {
                "rank": len(rows) + 1,
                "sentence": examples[key],
                "normalized_sentence": key,
                "count": count,
                "document_count": len(docs),
                "page_count": len(pages),
                "first_location": format_location(locs[0]),
                "last_location": format_location(locs[-1]),
                "word_count": locs[0].get("word_count", 0),
                "character_count": locs[0].get("character_count", 0),
                "locations": locs,
            }
        )
        if len(rows) >= top_n:
            break
    return rows


def format_location(row: dict) -> str:
    start = row.get("start_line") or row.get("line") or row.get("line_number") or "?"
    end = row.get("end_line", start)
    line = f"line {start}" if start == end else f"lines {start}-{end}"
    return f"{row.get('document', row.get('document_id', 'document'))}, page {row.get('page', '?')}, {line}"
