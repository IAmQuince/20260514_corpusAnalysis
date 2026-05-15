# Sentence Builder Guide

Version: `20260514_05b_pcw`

Sentence Builder lets the user create a sentence from corpus words and color each token by its absolute frequency in the active corpus scope.

## Basic workflow

1. Load and extract PDFs.
2. Choose the active scope or Live Corpus.
3. Open `Sentence Builder`.
4. Type a sentence.
5. Click `Analyze Sentence` or press `Enter`.
6. Review counts, ranks, and lookup tokens.
7. Click `Preview in Export Studio` to create a social-card artifact.

## Keyboard behavior

```text
Enter       Analyze Sentence
Ctrl+Enter  Preview in Export Studio
Shift+Enter Insert newline
```

The builder does not analyze every keystroke by default. This avoids freezes when typing quickly.

## Auto-analyze

`Auto-analyze while typing` is available but off by default. When enabled, analysis is debounced so it waits briefly after typing before recomputing.

## Frequency source

```text
All words in active scope
```

Default. Counts common stop words and all normal words in the active scope.

```text
Current analysis filters
```

Uses the active filter panel. Stopwords may be zero if stopword filtering is enabled.

## Token modes

```text
Normalize words
```

`you!` is displayed with punctuation, but the lookup count uses `you`.

```text
Preserve punctuation with word
```

`you!` uses the count for the exact surface token `you!`.

```text
Split punctuation
```

The word and punctuation are analyzed separately where possible.

## Export behavior

The Sentence Frequency Card export includes:

```text
PNG image
CSV token table
JSON settings sidecar
HTML mini-report
```

The legend shows actual usage counts, not a vague density scale.


## v05b sentence-card rendering updates

Sentence Frequency Cards now default to **Highest word in sentence** for the color scale. The colors still represent absolute corpus usage counts, but the legend maximum is the highest-count token used in the sentence unless the user chooses corpus-wide scale.

Available scale maximum modes:

- **Highest word in sentence**: best default for readable social cards.
- **Highest word in active corpus**: useful when comparing multiple sentence cards on the same color scale.
- **Custom max**: useful for a fixed external scale.

The default word rendering mode is now **Colored text**. Chip, underline, and highlight styles remain available. Colored text uses less horizontal space, wraps more naturally, and is better for social-media exports.

Background controls are available in Export Studio:

- Theme default
- Solid color
- Subtle gradient
- Transparent

The card sidecar JSON records the frequency source, token mode, scale mode, scale max mode, background settings, word style, and footer mode.
