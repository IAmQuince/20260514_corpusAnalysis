# Discovery Lab Guide

Package: `20260514_03_pdf-corpus-analysis-workstation_context-style-export-refinement`

The Discovery Lab supports random exploration while still reporting analysis context.

## Random words

A discovered word now reports:

- count
- rank
- rarity band
- uses per 1,000 words
- document count
- page count
- first source location
- most concentrated page
- context snippets

## Random sentences

A random sentence reports location context when the extracted sentence index can match it.

## Repeated sentences

Repeated Sentence mode only chooses sentences with count greater than one in the current scope. Locations are reported as document, page, and extracted page-line range.

PDF line numbers are extraction-order line numbers inside a page, not source-code-style line numbers from the original PDF file.
