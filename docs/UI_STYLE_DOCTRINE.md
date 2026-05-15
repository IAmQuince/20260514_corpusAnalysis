# UI Style Doctrine

Package: `20260514_03_pdf-corpus-analysis-workstation_context-style-export-refinement`

## Purpose

The application uses a semantic style system so color and layout communicate meaning instead of acting as decoration.

## Semantic roles

| Role | Meaning |
|---|---|
| Corpus | PDF files, document loading, source selection, live corpus subset |
| Filters | Cleaning, tokenization, stopwords, text transformation |
| Analysis | Word counts, phrase counts, sentence statistics, charts |
| Comparison | Word/phrase/regex comparisons |
| Discovery | Random words, rarity, repeated sentences, exploration |
| Export | Export Studio, social cards, reports, bundles |
| Diagnostics | Logs, warnings, extraction notes, test outputs |
| Error | Failures and invalid states |

## Implementation rule

New GUI and export components should use `style_tokens.py`, `style_manager.py`, and the shared widget layer rather than hardcoded colors, spacing, or font sizes.

## Live corpus styling

The live corpus is part of the Corpus role. Checked PDFs in the Corpus dock define the live subset. Any analysis or export using `Live corpus` scope must show that scope in metadata and sidecars.
