# UI Semantic Color System

Package: `20260514_03_pdf-corpus-analysis-workstation_context-style-export-refinement`

Color meanings are centralized in:

```text
src/pdf_corpus_workstation/gui/style_tokens.py
```

| Semantic role | Intended use |
|---|---|
| Blue / corpus | PDFs, file list, source scope, live corpus |
| Violet / filters | Cleaning and text transformation |
| Green / analysis | Counts, tables, charts, results |
| Green variant / comparison | Comparison Lab outputs |
| Amber / discovery | Random exploration and repeated sentence discovery |
| Teal / export | Export Studio, social cards, reports |
| Orange / diagnostics | Warnings, logs, likely scanned PDFs |
| Red / error | Runtime failures and invalid export states |
| Gray / neutral | Empty, inactive, disabled, placeholder states |

Do not invent one-off color meanings inside individual panels.
