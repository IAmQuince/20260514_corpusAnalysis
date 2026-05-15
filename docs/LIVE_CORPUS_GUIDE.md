# Live Corpus Guide

Package: `20260514_03_pdf-corpus-analysis-workstation_context-style-export-refinement`

## What the live corpus is

The live corpus is the active subset of PDFs used for analysis when Scope Mode is set to:

```text
Live corpus (checked PDFs)
```

In the Corpus / PDFs dock, every PDF has a checkbox. Checked PDFs are in the live corpus; unchecked PDFs are loaded but inactive for live-scope analyses.

## Why this is useful

The user can keep a large folder loaded while exploring only a subset:

- compare one book against another
- analyze only selected chapters/documents
- temporarily remove noisy PDFs
- create export cards from a curated subset

## Controls

| Control | Behavior |
|---|---|
| All Live | Checks every loaded PDF |
| Clear Live | Unchecks every PDF |
| Checked = Selected Rows | Converts highlighted rows into the live corpus |
| Apply Scope / Run Word Count | Runs the current analysis using the current scope |

## Scope modes

| Mode | Meaning |
|---|---|
| All PDFs | All loaded PDFs are analyzed |
| Live corpus | Only checked PDFs are analyzed |
| Selected rows only | Only currently highlighted PDFs are analyzed |

## Important distinction

Selected rows are temporary UI selection. The live corpus is a persistent checked subset and is saved with the project.
