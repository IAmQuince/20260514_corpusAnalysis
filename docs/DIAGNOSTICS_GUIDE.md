# Diagnostics Guide

Package: `20260514_03_pdf-corpus-analysis-workstation_context-style-export-refinement`

Run these from the package root:

```bat
python tools\run_diagnostics.py
python tools\run_style_diagnostics.py
python tools\generate_style_gallery.py
python tools\run_export_layout_stress_test.py
```

Useful outputs are written to:

```text
diagnostics/
```

Send the generated diagnostic report and, for visual issues, the generated stress-test PNGs.

## Repository readiness

Run this before uploading to GitHub:

```bat
RUN_REPO_CHECK.bat
```

or:

```bat
python tools\check_repo_readiness.py
```

The report checks required GitHub files and warns about common generated artifacts.
