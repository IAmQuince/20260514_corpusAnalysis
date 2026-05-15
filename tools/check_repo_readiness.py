from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "LICENSE",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
    ".gitignore",
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "MANIFEST.in",
    ".github/workflows/python-tests.yml",
    ".github/ISSUE_TEMPLATE/bug_report.md",
    ".github/ISSUE_TEMPLATE/feature_request.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    "docs/GETTING_STARTED.md",
    "docs/INSTALLATION.md",
    "docs/USER_GUIDE.md",
    "docs/EXPORT_STUDIO_GUIDE.md",
    "docs/SENTENCE_BUILDER_GUIDE.md",
    "docs/TOKENIZATION_AND_STOPWORDS.md",
    "docs/PUNCTUATION_ANALYSIS.md",
    "docs/GITHUB_PUBLISHING_CHECKLIST.md",
]

GENERATED_PATTERNS = ["__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"]


def main() -> int:
    lines = ["Repository readiness check", f"Root: {ROOT}", ""]
    failures = 0
    for rel in REQUIRED:
        path = ROOT / rel
        if path.exists():
            lines.append(f"PASS required file exists: {rel}")
        else:
            failures += 1
            lines.append(f"FAIL missing required file: {rel}")
    lines.append("")
    for pattern in GENERATED_PATTERNS:
        found = list(ROOT.rglob(pattern))
        if found:
            lines.append(f"WARNING generated/cache artifact found: {pattern} -> {len(found)} path(s)")
            for item in found[:10]:
                lines.append(f"  {item.relative_to(ROOT)}")
        else:
            lines.append(f"PASS no generated/cache artifact found: {pattern}")
    # Warn about generated runtime files; .gitignore should prevent publishing them.
    for folder in ["exports", "logs", "diagnostics"]:
        folder_path = ROOT / folder
        generated = [p for p in folder_path.rglob("*") if p.is_file() and p.name != ".gitkeep"] if folder_path.exists() else []
        if generated:
            lines.append(f"WARNING runtime folder contains generated files: {folder} ({len(generated)})")
        else:
            lines.append(f"PASS runtime folder clean or placeholder-only: {folder}")
    out_dir = ROOT / "diagnostics"
    out_dir.mkdir(parents=True, exist_ok=True)
    report = out_dir / "repo_readiness_report.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(report)
    print(report.read_text(encoding="utf-8"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
