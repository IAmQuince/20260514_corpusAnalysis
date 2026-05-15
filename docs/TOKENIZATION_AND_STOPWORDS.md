# Tokenization and Stopwords

Version: `20260514_05b_pcw`

## What is a stop word?

A stop word is a very common word that is often removed from a word-frequency analysis because it can dominate the result without saying much about the subject matter.

Common examples:

```text
the
and
a
of
to
in
is
it
you
so
all
```

Removing stop words is useful when the user wants the most meaningful topical words. Keeping stop words is useful when the user cares about sentence structure, style, dialogue, or exact wording.

## App behavior

Global Word Count and other analytical views can use the Filters dock setting:

```text
Ignore stopwords
```

Sentence Builder is different. It defaults to:

```text
Frequency source: All words in active scope
```

That means a sentence such as:

```text
So happy to meet all of you
```

will count `so`, `to`, `all`, `of`, and `you` if those words exist in the active corpus scope.

## Sentence Builder frequency sources

```text
All words in active scope
```

Counts all normal word tokens in the selected corpus scope. This is the default.

```text
Current analysis filters
```

Uses the same filtered token map as the main analysis panel. If stopwords are ignored, stopwords may show as zero.

## Live Corpus interaction

The frequency source controls filtering. The Live Corpus controls document scope.

Example:

```text
Live Corpus = 3 checked PDFs
Frequency source = All words in active scope
```

The Sentence Builder counts all words, including stop words, but only within those three PDFs.
