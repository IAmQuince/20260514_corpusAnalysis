# Changelog

## 20260514_05b — Sentence rendering, local scale, backgrounds, and Word Map exports

### Added

- Word Map / Corpus Frequency artifact in Export Studio with configurable Top N, scaling, layout, color, density, rotation, seed, font range, and padding.
- Sentence Frequency scale-max modes: highest word in sentence, highest word in active corpus, and custom max.
- Sentence Frequency background controls: theme default, solid color, gradient, transparent, and auto-contrast metadata.
- Colored text is now the default Sentence Frequency rendering style; chip mode remains available.
- Word Map CSV/JSON/HTML sidecars with word placement, font size, color, seed, coordinates, and skipped-word status.
- Sentence Builder frequency source modes: all words in active scope and current analysis filters.
- Punctuation-aware token analysis modes for sentence-frequency outputs.
- Enter-to-analyze and Ctrl+Enter-to-preview behavior for Sentence Builder.
- Optional debounced auto-analyze mode, off by default.
- Footer mode support for export cards: none, minimal, standard, and detailed.
- Documentation pages for stopwords, tokenization, punctuation analysis, and GitHub readiness.
- Repository readiness checker.

### Changed

- Sentence Builder now counts common stop words by default instead of silently inheriting stopword filtering.
- Sentence Frequency Card now defaults to a sentence-local scale so the legend max is the highest-frequency token in the sentence, not the entire corpus.
- Sentence Frequency Card uses colored text by default, improved wrapping, legend placement, and one-line standard footers.
- Sentence Frequency sidecars now record sentence frequency source, token color mode, and footer mode.

### Fixed

- Common words such as `so`, `to`, `all`, `of`, and `you` no longer show as zero in Sentence Builder unless filtered mode is explicitly selected.
- Fast typing in Sentence Builder no longer triggers expensive analysis/rendering on every keystroke.

## 20260514_04 — Usability, export, and GitHub readiness

### Added

- Comparison Lab delete controls: Delete Selected, Clear All, Delete key shortcut, and right-click context menu.
- Enter-to-add behavior for comparison terms.
- Export Studio auto-preview with debounced rendering.
- Export Studio chart controls: chart type, label mode, layout density, sort mode, minimum count, and minimum document count.
- Subtle semantic tab accents and dock-header accents.
- GitHub-ready files: MIT `LICENSE`, `.gitignore`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue templates, PR template, and GitHub Actions workflow.
- Convenience batch files for diagnostics, style diagnostics, and export stress tests.

### Changed

- Export card renderer now uses explicit safe regions for title, subtitle, chart body, labels, and footer.
- Top Words card now wraps/truncates labels, reserves right-side label space, and caps visible Top-N on small canvases to avoid overcrowding.
- Donut/pie cards use improved legend placement and guardrails.
- README and docs now include GitHub publishing guidance.

### Preserved

- Existing v03 workflows: PDF import, extraction, live corpus, word count, discovery, comparison, social exports, sidecars, project persistence, and diagnostics.

## 20260514_03 — Context, style, and live corpus

- Added live corpus subset using checked PDFs.
- Added location-aware word/sentence indexing and repeated sentence discovery.
- Added semantic style governance, style diagnostics, and style gallery tooling.

## 20260514_02 — Visual export polish

- Added Export Studio and social-media-ready artifact exports.

## 20260514_01 — Runnable baseline

- Added initial PySide6 GUI, PDF extraction, word count, comparison, discovery, exports, project save/load, and diagnostics.

## 20260514_05_pcw

- Added Comparison Chart, Comparison Card, and Comparison Report artifact choices inside Export Studio.
- Added a `Send to Export Studio` workflow from Comparison Lab.
- Added automatic creation of `exports/social_artifacts` and related export folders through a central path manager.
- Added Sentence Builder and Sentence Frequency Card export with absolute corpus-count color scale and legend.
- Added CSV/JSON/HTML sidecars for sentence-frequency exports.
- Expanded diagnostics and export layout stress tests to cover comparison and sentence-frequency artifacts.
