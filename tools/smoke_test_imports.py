from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

MODULES = [
    "pdf_corpus_workstation",
    "pdf_corpus_workstation.core.corpus_model",
    "pdf_corpus_workstation.core.text_cleaner",
    "pdf_corpus_workstation.core.tokenizer",
    "pdf_corpus_workstation.core.analysis_engine",
    "pdf_corpus_workstation.core.comparison_engine",
    "pdf_corpus_workstation.core.discovery_engine",
    "pdf_corpus_workstation.core.export_engine",
    "pdf_corpus_workstation.core.export_presets",
    "pdf_corpus_workstation.core.export_theme",
    "pdf_corpus_workstation.core.artifact_models",
    "pdf_corpus_workstation.core.artifact_renderer",
    "pdf_corpus_workstation.core.social_export_engine",
    "pdf_corpus_workstation.core.path_manager",
    "pdf_corpus_workstation.core.project_model",
    "pdf_corpus_workstation.core.diagnostics",
]


def main() -> int:
    for name in MODULES:
        importlib.import_module(name)
        print(f"OK {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
