# PDF Corpus Analysis Workstation

A local desktop application for extracting text from folders of PDFs, exploring word/phrase/sentence patterns, comparing terms, managing a Live Corpus subset, and exporting polished social-media-ready analysis cards.

## Quick start

```bat
python -m pip install -r requirements.txt
RUN_ME.bat
```

The main entry point is `RUN_ME.bat`. You can also run the module directly:

```bat
python -m pdf_corpus_workstation
```

## Recommended unzip location

Use the short package folder name `20260514_05b_pcw`, especially on Windows, to avoid path-length problems under folders like `C:\Users\iaq16\Documents\Code`.

Suggested location:

```text
C:\Users\iaq16\Documents\Code\20260514_05b_pcw
```

## Core workflow

1. Add a folder of PDFs or select individual PDFs.
2. Extract/rebuild the corpus.
3. Choose a scope: all PDFs, checked PDFs in the Live Corpus, or selected rows.
4. Run Global Word Count.
5. Explore comparisons, discovery results, phrase counts, sentence statistics, and Sentence Builder.
6. Open Export Studio to preview and export PNG charts with CSV/JSON/HTML sidecars.

## v05b highlights

- Sentence Frequency Card now defaults to **Highest word in sentence** for its absolute-count color scale.
- Colored text is now the default sentence rendering style; chip, underline, and highlight modes remain available.
- Added background controls for export cards: theme default, solid color, gradient, transparent, and auto-contrast metadata.
- Added Word Map / Corpus Frequency artifact with configurable Top N, scaling, layout, density, rotation, seed, font range, color mapping, and sidecars.
- Sentence Builder still counts common stop words by default using **All words in active scope**.
- Sentence Builder does not recompute on every keystroke by default. Use **Analyze Sentence** or press **Enter**.
- Punctuation-aware token modes remain available for sentence-frequency analysis.
- Documentation has been updated for GitHub upload, including the new Word Map guide.

## Feature overview

- PDF folder and file import.
- Text extraction with page-aware corpus records.
- Live Corpus subset using checked PDFs.
- Global word count with scope and filter controls.
- Comparison Lab for words, phrases, and punctuation-sensitive terms.
- Discovery Lab for random words, repeated sentences, and context lookup.
- Sentence Builder for making frequency-colored sentences from corpus terms.
- Word Map exports where word size is based on corpus frequency and placement is reproducible by random seed.
- Export Studio for social-media-ready cards and reports.
- PNG, CSV, JSON, HTML, and ZIP export outputs.
- Diagnostics, style diagnostics, export stress tests, and repo readiness checks.

## Diagnostic tools

```bat
RUN_DIAGNOSTICS.bat
RUN_STYLE_DIAGNOSTICS.bat
RUN_EXPORT_STRESS_TEST.bat
RUN_REPO_CHECK.bat
```

Or run directly:

```bat
python tools\run_diagnostics.py
python tools\run_style_diagnostics.py
python tools\run_export_layout_stress_test.py
python tools\check_repo_readiness.py
```

## GitHub preparation

This package includes an MIT license, `.gitignore`, contributor/security/code-of-conduct docs, issue templates, PR template, and a GitHub Actions workflow. Before publishing, review `LICENSE`, update repository URLs in `pyproject.toml`, add screenshots, and confirm no private PDFs or generated exports are committed. See `docs/GITHUB_PUBLISHING_CHECKLIST.md`.

## Known limitations

- Scanned PDFs are detected/flagged but OCR is not implemented in this package.
- PDF line numbers are extracted-text line indexes, not source-code-style line numbers.
- Sentence punctuation modes are deterministic token modes, not grammatical parsing.
- Export cards prioritize readable social images; full data is preserved in CSV/JSON sidecars.

## License

MIT License. See `LICENSE`.
