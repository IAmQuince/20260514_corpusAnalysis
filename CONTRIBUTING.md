# Contributing

This project is structured to keep the analysis engine, GUI, export templates, and diagnostics independently testable.

## Local setup

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt -r requirements-dev.txt
set PYTHONPATH=%CD%\src
pytest
```

## Contribution rules

- Preserve existing user workflows unless a change is explicitly documented.
- Add or update tests for analysis/export behavior.
- Route colors, spacing, and fonts through the style-token system.
- Do not introduce hardcoded UI colors outside approved style files.
- Include diagnostics or a reproducible smoke test for new export features.
