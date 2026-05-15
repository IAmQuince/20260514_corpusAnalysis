from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Iterable, List, Set

from .tokenizer import normalize_whitespace, split_sentences, tokenize_words

DEFAULT_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any",
    "are", "as", "at", "be", "because", "been", "before", "being", "below", "between",
    "both", "but", "by", "can", "did", "do", "does", "doing", "down", "during", "each",
    "few", "for", "from", "further", "had", "has", "have", "having", "he", "her", "here",
    "hers", "herself", "him", "himself", "his", "how", "i", "if", "in", "into", "is",
    "it", "its", "itself", "just", "me", "more", "most", "my", "myself", "no", "nor",
    "not", "now", "of", "off", "on", "once", "only", "or", "other", "our", "ours",
    "ourselves", "out", "over", "own", "same", "she", "should", "so", "some", "such",
    "than", "that", "the", "their", "theirs", "them", "themselves", "then", "there",
    "these", "they", "this", "those", "through", "to", "too", "under", "until", "up",
    "very", "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom",
    "why", "will", "with", "you", "your", "yours", "yourself", "yourselves"
}


@dataclass
class CleanerSettings:
    lowercase: bool = True
    remove_numbers: bool = False
    remove_punctuation: bool = False
    min_word_length: int = 1
    max_word_length: int = 0
    ignore_stopwords: bool = True
    custom_stopwords: Set[str] = field(default_factory=set)
    include_regex: str = ""
    exclude_regex: str = ""
    case_sensitive: bool = False

    def to_dict(self) -> dict:
        data = asdict(self)
        data["custom_stopwords"] = sorted(self.custom_stopwords)
        return data

    @classmethod
    def from_dict(cls, data: dict | None) -> "CleanerSettings":
        data = dict(data or {})
        custom = data.get("custom_stopwords", [])
        data["custom_stopwords"] = set(custom or [])
        valid = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in valid})


class TextCleaner:
    def __init__(self, settings: CleanerSettings | None = None):
        self.settings = settings or CleanerSettings()

    @property
    def stopwords(self) -> Set[str]:
        return set(DEFAULT_STOPWORDS) | {w.lower() for w in self.settings.custom_stopwords}

    def clean_text(self, text: str) -> str:
        text = text or ""
        if self.settings.remove_punctuation:
            text = re.sub(r"[^\w\s\-']+", " ", text)
        text = normalize_whitespace(text)
        if self.settings.lowercase:
            text = text.lower()
        return text

    def tokens(self, text: str) -> List[str]:
        flags = 0 if self.settings.case_sensitive else re.IGNORECASE
        include_re = re.compile(self.settings.include_regex, flags) if self.settings.include_regex else None
        exclude_re = re.compile(self.settings.exclude_regex, flags) if self.settings.exclude_regex else None
        tokens = tokenize_words(
            text,
            lowercase=self.settings.lowercase,
            remove_numbers=self.settings.remove_numbers,
            min_word_length=self.settings.min_word_length,
            max_word_length=self.settings.max_word_length,
        )
        if self.settings.ignore_stopwords:
            sw = self.stopwords
            tokens = [t for t in tokens if t.lower() not in sw]
        if include_re:
            tokens = [t for t in tokens if include_re.search(t)]
        if exclude_re:
            tokens = [t for t in tokens if not exclude_re.search(t)]
        return tokens

    def sentences(self, text: str) -> List[str]:
        return split_sentences(text)


def load_stopwords_file(path: str | Path) -> Set[str]:
    p = Path(path)
    if not p.exists():
        return set()
    return {line.strip().lower() for line in p.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()}
