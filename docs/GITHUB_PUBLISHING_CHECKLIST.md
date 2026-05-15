# GitHub Publishing Checklist

Version: `20260514_05b_pcw`

Before uploading to GitHub:

## Repository files

Confirm these exist:

```text
README.md
LICENSE
CHANGELOG.md
CONTRIBUTING.md
CODE_OF_CONDUCT.md
SECURITY.md
.gitignore
pyproject.toml
requirements.txt
requirements-dev.txt
.github/workflows/python-tests.yml
.github/ISSUE_TEMPLATE/bug_report.md
.github/ISSUE_TEMPLATE/feature_request.md
.github/PULL_REQUEST_TEMPLATE.md
```

## Remove private/generated material

Do not commit:

```text
private PDFs
user projects
large generated exports
diagnostics output containing local paths
logs
__pycache__ folders
.pytest_cache
```

The `.gitignore` is configured to ignore runtime contents of `exports/`, `logs/`, and `diagnostics/` while keeping folder placeholders.

## Run readiness checks

```bat
RUN_REPO_CHECK.bat
python tools\check_repo_readiness.py
```

## Run validation

```bat
python -m compileall src tools tests
python tools\smoke_test_imports.py
python tools\run_diagnostics.py
python tools\run_style_diagnostics.py
python tools\run_export_layout_stress_test.py
pytest
```

## README cleanup

Before publishing, add screenshots and replace placeholder repository URLs in `pyproject.toml`.
