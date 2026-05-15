from __future__ import annotations

import re
from collections import Counter
from typing import Iterable, List, Sequence, Tuple

WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-']*")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'\(])")


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def split_sentences(text: str) -> List[str]:
    text = normalize_whitespace(text)
    if not text:
        return []
    parts = SENTENCE_RE.split(text)
    return [p.strip() for p in parts if p.strip()]


def tokenize_words(
    text: str,
    *,
    lowercase: bool = True,
    remove_numbers: bool = False,
    min_word_length: int = 1,
    max_word_length: int = 0,
) -> List[str]:
    if not text:
        return []
    words = [m.group(0) for m in WORD_RE.finditer(text)]
    out: List[str] = []
    for word in words:
        if lowercase:
            word = word.lower()
        if remove_numbers and any(ch.isdigit() for ch in word):
            continue
        if len(word) < min_word_length:
            continue
        if max_word_length and len(word) > max_word_length:
            continue
        out.append(word)
    return out


def count_tokens(tokens: Iterable[str]) -> Counter:
    return Counter(tokens)


def generate_ngrams(tokens: Sequence[str], n: int) -> List[Tuple[str, ...]]:
    if n <= 0:
        raise ValueError("n must be positive")
    if len(tokens) < n:
        return []
    return [tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def ngram_counter(tokens: Sequence[str], n: int) -> Counter:
    return Counter(" ".join(g) for g in generate_ngrams(tokens, n))

TRAILING_PUNCT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-']*[.,!?;:]+|[A-Za-z0-9][A-Za-z0-9_\-']*")
SURFACE_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-']*(?:[.,!?;:]+)?|\.{3,}|[!?]+|[.,;:()\[\]{}\"'\u2014\u2013-]")
PUNCT_TOKEN_RE = re.compile(r"\.{3,}|[!?]+|[.,;:()\[\]{}\"'\u2014\u2013-]")


def tokenize_surface_tokens(
    text: str,
    *,
    lowercase: bool = True,
    mode: str = "word_trailing_punctuation",
    custom_regex: str = "",
) -> List[str]:
    """Return tokens for punctuation-aware analysis.

    Modes:
    - word_only: same normalized word tokens used by standard word counts.
    - word_trailing_punctuation: keeps final . , ! ? ; : attached to words.
    - exact_surface_token: keeps word+punctuation and standalone punctuation tokens.
    - punctuation_only: returns only punctuation tokens.
    - custom_regex: uses the supplied regular expression.
    """
    text = text or ""
    if mode == "word_only":
        return tokenize_words(text, lowercase=lowercase)
    if mode == "custom_regex" and custom_regex:
        try:
            rx = re.compile(custom_regex)
        except re.error:
            return []
        tokens = [m.group(0) for m in rx.finditer(text)]
    elif mode == "punctuation_only":
        tokens = [m.group(0) for m in PUNCT_TOKEN_RE.finditer(text)]
    elif mode == "exact_surface_token":
        tokens = [m.group(0) for m in SURFACE_TOKEN_RE.finditer(text)]
    else:
        tokens = [m.group(0) for m in TRAILING_PUNCT_RE.finditer(text)]
    if lowercase:
        tokens = [t.lower() for t in tokens]
    return tokens

