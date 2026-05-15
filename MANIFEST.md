# Package Manifest

Package: `20260514_05b_pcw`

## Entry points

- `RUN_ME.bat` — launch the desktop application.
- `RUN_DIAGNOSTICS.bat` — run core diagnostics.
- `RUN_STYLE_DIAGNOSTICS.bat` — run style governance diagnostics.
- `RUN_EXPORT_STRESS_TEST.bat` — generate export layout stress-test artifacts.
- `RUN_REPO_CHECK.bat` — verify GitHub/repository readiness.
- `python -m pdf_corpus_workstation` — module entry point.

## Important folders

- `src/pdf_corpus_workstation/` — application source.
- `tools/` — diagnostics and developer utilities.
- `tests/` — unit/smoke tests.
- `docs/` — user, developer, export, style, tokenization, and GitHub documentation.
- `.github/` — GitHub issue templates, PR template, and CI workflow.
- `exports/`, `logs/`, and `diagnostics/` — runtime folders; generated contents are gitignored.

## v05a focus

- Sentence Builder stopword behavior fixed.
- Punctuation-aware sentence-frequency modes added.
- Sentence Builder no longer recomputes on every keystroke by default.
- Documentation updated for GitHub upload.
