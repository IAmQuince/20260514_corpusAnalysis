# Code-Side Delivery Notes

This package implements the first runnable baseline for the PDF Corpus Analysis Workstation.

## Design rules

- Preserve document/page structure instead of collapsing the corpus into one string.
- Make combined text export available as a convenience artifact.
- Keep GUI state persistent using QSettings.
- Keep analysis state exportable using JSON/CSV/HTML/PNG/ZIP artifacts.
- Treat OCR as a future optional extension; flag suspected scanned PDFs now.
- Include a diagnostics harness that can run without launching the GUI.

## Known limitations

- Extraction uses PyMuPDF text order heuristics. Some complex PDFs may still have imperfect reading order.
- OCR is not implemented in this baseline.
- Long-running extraction currently processes sequentially from the GUI thread. The architecture should move extraction to a worker thread in the next performance pass.
- Comparison approximate/fuzzy matching is not implemented yet.
- Full semantic sentence similarity is not implemented yet.
