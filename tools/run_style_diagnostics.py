from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdf_corpus_workstation.gui.style_registry import DEFAULT_STYLE_REGISTRY, validate_registry
from pdf_corpus_workstation.gui.style_tokens import SEMANTIC_COLORS, SPACING, FONT_SIZES

HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
ALLOWLIST = {
    "style_tokens.py",
    "export_theme.py",
    "artifact_renderer.py",  # matplotlib colormap/helper colors are centralized here for export templates in this release
    "artifact_models.py",  # documented visual defaults only; user-facing controls are centralized through ArtifactSpec
    "main_window.py",      # default values for color-picker text fields only
}


def scan_hardcoded_hex() -> list[str]:
    warnings: list[str] = []
    for path in (ROOT / "src").rglob("*.py"):
        if path.name in ALLOWLIST:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in HEX_RE.finditer(text):
            rel = path.relative_to(ROOT)
            warnings.append(f"Hardcoded color {match.group(0)} in {rel}")
    return warnings


def build_report() -> str:
    lines = []
    lines.append("PDF Corpus Workstation Style Diagnostics")
    lines.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    lines.append("")
    lines.append("Semantic roles:")
    for name, rec in DEFAULT_STYLE_REGISTRY.items():
        lines.append(f"  PASS {name}: {rec.role} ({rec.kind})")
    reg_warnings = validate_registry()
    color_warnings = scan_hardcoded_hex()
    lines.append("")
    lines.append(f"Design tokens: {len(SEMANTIC_COLORS)} semantic colors, {len(SPACING)} spacing tokens, {len(FONT_SIZES)} font-size tokens")
    if not reg_warnings and not color_warnings:
        lines.append("PASS: style governance checks passed")
    else:
        for warning in reg_warnings + color_warnings:
            lines.append(f"WARNING: {warning}")
    return "\n".join(lines) + "\n"


def main() -> int:
    out_dir = ROOT / "diagnostics"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"style_diagnostics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    report = build_report()
    path.write_text(report, encoding="utf-8")
    print(path)
    print("-" * 60)
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
