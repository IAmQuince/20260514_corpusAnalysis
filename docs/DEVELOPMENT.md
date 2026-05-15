# Development

The package uses a `src/` layout. Core analysis modules should remain usable without launching the GUI.

## Validation commands

```bat
python -m compileall src tools tests
python tools\smoke_test_imports.py
pytest
python tools\run_style_diagnostics.py
python tools\run_export_layout_stress_test.py
```

## UI style rule

Do not hardcode colors, spacing, or typography in feature code. Use `style_tokens.py`, `StyleManager`, and registered semantic roles.
