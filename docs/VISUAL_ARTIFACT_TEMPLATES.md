# Visual Artifact Templates

The visual export layer uses a repeatable rendering pipeline:

```text
Analysis Result
    ↓
ArtifactSpec
    ↓
Template renderer
    ↓
PNG + CSV + JSON + HTML sidecars
```

## Key files

```text
core/export_presets.py      Canvas sizes and pixel validation
core/export_theme.py        Theme definitions
core/artifact_models.py     ArtifactSpec and export result objects
core/artifact_renderer.py   Matplotlib renderers and sidecar writing
core/social_export_engine.py Public wrapper API
```

## Template behavior

All templates should:

- Respect the active scope and filters.
- Preserve an audit trail in JSON sidecars.
- Export CSV whenever tabular data exists.
- Render at exact preset pixel dimensions when Pillow is available for validation.
- Avoid recomputing the corpus when a cached analysis result is supplied.

## Current templates

- `top_words_card`
- `corpus_summary_card`
- `donut_summary`
- `word_battle_card`
- `phrase_heatmap`
- `random_discovery_card`
- `document_fingerprint`

## Future candidates

- Co-occurrence network card
- Sentence-length histogram card
- Rare-word scatter card
- TF-IDF distinctive terms card
- Author/document group comparison card
- Animated GIF or multi-frame sequence export
