from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdf_corpus_workstation.core.diagnostics import write_diagnostic_report, build_diagnostic_report


def main() -> int:
    path = write_diagnostic_report(ROOT / "diagnostics")
    print(path)
    print("-" * 60)
    print(path.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
