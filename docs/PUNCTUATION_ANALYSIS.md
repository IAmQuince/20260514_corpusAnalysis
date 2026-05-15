# Punctuation Analysis

Version: `20260514_05b_pcw`

The workstation supports punctuation-aware token analysis for cases where punctuation is part of the question.

## Why punctuation matters

These can be different analytical questions:

```text
said
said,
said.
said!
you
you?
you!
...
—
```

Normal word-frequency analysis usually collapses punctuation away. Punctuation-aware analysis keeps it when the user asks for it.

## Token modes

### Word-only mode

Counts only normalized words.

```text
happy.
happy,
happy!
```

all count as:

```text
happy
```

### Preserve punctuation with word

Keeps trailing punctuation attached to the word.

```text
happy
happy.
happy,
happy!
happy?
```

are counted separately.

### Split punctuation

Splits words and punctuation into separate tokens.

```text
Are you sure?!
```

can become:

```text
Are
you
sure
?!
```

or separate punctuation tokens, depending on the extracted surface pattern.

### Punctuation-only counting

Used internally for punctuation-focused outputs and future comparison modes.

Examples:

```text
.
,
!
?
...
—
```

## Sentence Frequency Card

Sentence Frequency Card supports:

```text
Normalize words
Preserve punctuation with word
Split punctuation
```

The chosen mode is recorded in the CSV/JSON sidecars.
