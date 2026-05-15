from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .text_cleaner import CleanerSettings, TextCleaner
from .occurrence_model import LineRecord, SentenceRecord, TokenOccurrence


@dataclass
class PageRecord:
    document_id: str
    page_number: int
    raw_text: str = ""
    cleaned_text: str = ""
    tokens: List[str] = field(default_factory=list)
    sentences: List[str] = field(default_factory=list)
    lines: List[LineRecord] = field(default_factory=list)
    sentence_records: List[SentenceRecord] = field(default_factory=list)
    token_occurrences: List[TokenOccurrence] = field(default_factory=list)
    extraction_status: str = "pending"
    warnings: List[str] = field(default_factory=list)

    @property
    def char_count(self) -> int:
        return len(self.raw_text or "")

    @property
    def word_count(self) -> int:
        return len(self.tokens)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PageRecord":
        data = dict(data or {})
        data["lines"] = [LineRecord.from_dict(x) for x in data.get("lines", [])]
        data["sentence_records"] = [SentenceRecord.from_dict(x) for x in data.get("sentence_records", [])]
        data["token_occurrences"] = [TokenOccurrence.from_dict(x) for x in data.get("token_occurrences", [])]
        valid = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in valid})


@dataclass
class DocumentRecord:
    document_id: str
    path: str
    title: str
    page_count: int = 0
    pages: List[PageRecord] = field(default_factory=list)
    extraction_status: str = "pending"
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    suspected_scanned_pdf: bool = False

    @property
    def word_count(self) -> int:
        return sum(page.word_count for page in self.pages)

    @property
    def char_count(self) -> int:
        return sum(page.char_count for page in self.pages)

    @property
    def sentence_count(self) -> int:
        return sum(len(page.sentence_records) if page.sentence_records else len(page.sentences) for page in self.pages)

    def all_text(self) -> str:
        return "\n\n".join(page.raw_text for page in self.pages if page.raw_text)

    def all_tokens(self) -> List[str]:
        out: List[str] = []
        for page in self.pages:
            out.extend(page.tokens)
        return out

    def to_dict(self) -> dict:
        data = asdict(self)
        data["pages"] = [p.to_dict() for p in self.pages]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "DocumentRecord":
        data = dict(data)
        pages = [PageRecord.from_dict(p) for p in data.pop("pages", [])]
        return cls(pages=pages, **data)


@dataclass
class Corpus:
    documents: Dict[str, DocumentRecord] = field(default_factory=dict)
    cleaner_settings: CleanerSettings = field(default_factory=CleanerSettings)

    def add_document(self, doc: DocumentRecord) -> None:
        self.documents[doc.document_id] = doc

    def remove_document(self, document_id: str) -> None:
        self.documents.pop(document_id, None)

    def document_list(self) -> List[DocumentRecord]:
        return list(self.documents.values())

    def pages(self, document_ids: Optional[Iterable[str]] = None) -> List[PageRecord]:
        ids = set(document_ids) if document_ids else set(self.documents.keys())
        out: List[PageRecord] = []
        for doc_id in ids:
            doc = self.documents.get(doc_id)
            if doc:
                out.extend(doc.pages)
        return out

    def total_words(self, document_ids: Optional[Iterable[str]] = None) -> int:
        return sum(len(p.tokens) for p in self.pages(document_ids))

    def total_sentences(self, document_ids: Optional[Iterable[str]] = None) -> int:
        return sum(len(p.sentence_records) if p.sentence_records else len(p.sentences) for p in self.pages(document_ids))

    def all_text(self, document_ids: Optional[Iterable[str]] = None) -> str:
        ids = set(document_ids) if document_ids else set(self.documents.keys())
        chunks: List[str] = []
        for doc_id in ids:
            doc = self.documents.get(doc_id)
            if doc:
                chunks.append(f"\n\n===== {doc.title} =====\n\n")
                chunks.append(doc.all_text())
        return "".join(chunks)

    def rebuild_tokens(self, settings: CleanerSettings | None = None) -> None:
        if settings is not None:
            self.cleaner_settings = settings
        cleaner = TextCleaner(self.cleaner_settings)
        for doc in self.documents.values():
            for page in doc.pages:
                from .location_index import rebuild_page_location_index

                rebuild_page_location_index(page, cleaner)

    def to_dict(self) -> dict:
        return {
            "cleaner_settings": self.cleaner_settings.to_dict(),
            "documents": [doc.to_dict() for doc in self.document_list()],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Corpus":
        cleaner = CleanerSettings.from_dict(data.get("cleaner_settings"))
        corpus = cls(cleaner_settings=cleaner)
        for doc_data in data.get("documents", []):
            corpus.add_document(DocumentRecord.from_dict(doc_data))
        return corpus


def make_document_id(path: str | Path) -> str:
    p = Path(path)
    # Stable enough for local project use; include name and a short path hash.
    import hashlib

    digest = hashlib.sha1(str(p.resolve()).encode("utf-8", errors="replace")).hexdigest()[:10]
    return f"{p.stem}_{digest}"
