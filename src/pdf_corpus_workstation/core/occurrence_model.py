from __future__ import annotations

from dataclasses import dataclass, asdict


@dataclass
class LineRecord:
    """One extracted text line on one PDF page.

    Line numbers are extraction-order line numbers within the page, not guaranteed
    source-code-style line numbers from the original PDF layout.
    """

    document_id: str
    page_number: int
    line_number: int
    text: str = ""
    block_index: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "LineRecord":
        return cls(**data)


@dataclass
class SentenceRecord:
    sentence_id: str
    document_id: str
    page_number: int
    start_line: int
    end_line: int
    raw_text: str
    normalized_text: str
    word_count: int
    character_count: int

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SentenceRecord":
        return cls(**data)


@dataclass
class TokenOccurrence:
    token: str
    normalized_token: str
    document_id: str
    page_number: int
    line_number: int
    sentence_id: str = ""
    token_index_on_page: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "TokenOccurrence":
        return cls(**data)


@dataclass
class PhraseOccurrence:
    phrase: str
    normalized_phrase: str
    document_id: str
    page_number: int
    start_line: int
    end_line: int
    context_before: str = ""
    context_after: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PhraseOccurrence":
        return cls(**data)
