# Export Artifact Style Guide

Package: `20260514_03_pdf-corpus-analysis-workstation_context-style-export-refinement`

## Goals

Exported images should be readable, auditable, and suitable for sharing.

## Standard artifact structure

Each social/export card should reserve these conceptual regions:

```text
safe margin
header/title
subtitle/scope
main chart or quote area
annotation/context area
footer/metadata
```

## Required metadata

Every export should record:

- artifact type
- app version
- active scope, including live corpus subset when used
- filters
- canvas preset
- theme
- generation timestamp

## Guardrails

- Pie/donut charts should use small category counts, ideally Top 5 to Top 8 plus Other.
- Long labels should be wrapped, truncated, or preserved in the sidecar CSV/JSON.
- Export diagnostics should be run before package delivery.
