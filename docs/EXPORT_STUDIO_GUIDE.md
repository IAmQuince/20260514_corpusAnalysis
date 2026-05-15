# Export Studio Guide

Export Studio creates presentation and social-media-ready artifacts from the current corpus scope.

## Auto preview

Most settings automatically refresh the preview after a short delay. Turn off **Auto preview** if a very large corpus makes preview rendering slow. The **Refresh Preview Now** button remains available.

## Key controls

- **Artifact**: top words, corpus summary, donut/pie, word battle, heatmap, random discovery, or document fingerprint.
- **Canvas preset**: square, portrait, story, widescreen, and other export sizes.
- **Chart type**: automatic, horizontal bar, lollipop, donut, or pie where applicable.
- **Value labels**: count, normalized value, percent, combined labels, or none.
- **Layout**: compact, balanced, or spacious.
- **Sort by**: count, normalized value, document count, or rarity.

## Layout guardrails

The renderer reserves explicit regions for the title, subtitle, chart, labels, and footer. If Top-N is too high for the chosen canvas, the image may display fewer rows and record a layout warning in the sidecar JSON.

## Exports

Each artifact can produce:

- PNG image
- CSV data sidecar
- JSON settings/metadata sidecar
- HTML mini-report

Use CSV/JSON sidecars for auditability and the PNG for sharing.

## v05a Sentence Frequency and punctuation updates

Sentence Frequency Card now supports:

```text
Frequency source: All words in active scope / Current analysis filters
Token mode: Normalize words / Preserve punctuation with word / Split punctuation
Footer mode: None / Minimal / Standard / Detailed
```

The default frequency source is `All words in active scope`, so common stop words are counted for sentence exports.

The export still writes PNG, CSV, JSON settings, and HTML report files. The JSON sidecar records the sentence frequency source, token color mode, scale mode, and footer mode.

Use `Refresh Preview Now` to render the card after editing a long sentence. This avoids expensive rendering while typing quickly.


## Word Map artifact

Export Studio includes **Word Map: Corpus Frequency**, which creates a frequency-sized, randomly scattered but seed-reproducible word map. See `docs/WORD_MAP_GUIDE.md`.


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
