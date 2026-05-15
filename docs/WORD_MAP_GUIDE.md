# Word Map Guide

Version: 20260514_05b

The Word Map artifact creates a scattered map of words where each word's **size** is based on its frequency in the active corpus scope. It is available in Export Studio as **Word Map: Corpus Frequency**.

## Basic workflow

1. Load PDFs and extract/rebuild the corpus.
2. Choose the active scope: All PDFs, Live Corpus, or Selected Rows.
3. Run Global Word Count.
4. Open Export Studio.
5. Select **Word Map: Corpus Frequency**.
6. Configure Top N, scale, layout, color, background, and random seed.
7. Preview and export.

## Configuration controls

### Data

- **Top N** controls how many words are considered.
- **Min count** and **Min docs** filter out low-frequency or narrow-coverage words.
- **Sort by** controls which words are selected first.
- The active corpus scope determines which PDFs are included.

### Size scaling

- **Square-root** is the default because it prevents one dominant word from making everything else unreadably small.
- **Linear** makes size proportional to count.
- **Logarithmic** compresses large differences and is useful for corpora with a long tail.
- **Min/Max font** controls the allowed size range.

### Layout

- **Packed scatter** is the default general-purpose layout.
- **Random scatter** gives a looser randomized map.
- **Center-weighted** biases placement toward the middle.
- **Spiral** attempts a more center-out arrangement.
- **Density** adjusts spacing.
- **Padding** increases or decreases collision margins.
- **Random seed** makes the layout reproducible.

### Color

- **Frequency gradient** maps color to frequency.
- **Rank palette** cycles colors by rank.
- **Random palette** assigns colors from the active theme palette.
- **Single accent** uses one theme accent color.

## Sidecars

Every Word Map export can include:

```text
word_map.png
word_map.csv
word_map.settings.json
word_map.html
```

The CSV includes each placed word, count, rank, font size, color, position, rotation, and whether it was placed successfully.

## Notes

The layout is random-looking but deterministic when the seed is fixed. Dense maps may skip a few words if they cannot be placed without overlap. Increase the canvas size, reduce Top N, reduce font size, or choose a denser layout to fit more words.
