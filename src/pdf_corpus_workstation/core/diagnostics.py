from __future__ import annotations

import importlib
import os
import platform
import sys
import traceback
from datetime import datetime
from pathlib import Path


def module_status(name: str) -> str:
    try:
        mod = importlib.import_module(name)
        version = getattr(mod, "__version__", "unknown")
        return f"OK version={version}"
    except Exception as exc:
        return f"MISSING/ERROR {type(exc).__name__}: {exc}"


def run_core_self_test() -> list[str]:
    lines: list[str] = []
    try:
        from .corpus_model import Corpus, DocumentRecord, PageRecord
        from .text_cleaner import CleanerSettings
        from .analysis_engine import global_word_count
        corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False))
        doc = DocumentRecord(document_id="sample", path="sample.pdf", title="sample.pdf", page_count=1)
        doc.pages.append(PageRecord(document_id="sample", page_number=1, raw_text="Cat cat dog. A cat sat."))
        corpus.add_document(doc)
        corpus.rebuild_tokens(corpus.cleaner_settings)
        result = global_word_count(corpus, top_n=10)
        lines.append(f"Core self-test words={result.total_words} unique={result.unique_words}")
        lines.append(f"Core self-test top={result.rows[0].word if result.rows else 'none'}")
    except Exception:
        lines.append("Core self-test failed:")
        lines.append(traceback.format_exc())
    return lines


def run_visual_export_self_test(folder: str | Path = "diagnostics") -> list[str]:
    lines: list[str] = []
    try:
        from .analysis_engine import global_word_count
        from .artifact_models import ArtifactSpec
        from .artifact_renderer import export_visual_artifact
        from .corpus_model import Corpus, DocumentRecord, PageRecord
        from .text_cleaner import CleanerSettings

        root = Path(folder)
        root.mkdir(parents=True, exist_ok=True)
        corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False))
        doc = DocumentRecord(document_id="visual_sample", path="visual_sample.pdf", title="visual_sample.pdf", page_count=1)
        doc.pages.append(PageRecord(document_id="visual_sample", page_number=1, raw_text="Hydrogen oxygen hydrogen membrane. Oxygen cell voltage. Current current cell."))
        corpus.add_document(doc)
        corpus.rebuild_tokens(corpus.cleaner_settings)
        result = global_word_count(corpus, top_n=100)
        spec = ArtifactSpec(artifact_type="top_words_card", title="Diagnostic Top Words", preset_key="square_social", theme_key="social_card", top_n=5)
        exported = export_visual_artifact(corpus, spec, root, result=result, basename="diagnostic_sample_export")
        lines.append(f"Visual export PNG: {exported.png_path}")
        lines.append(f"Visual export CSV: {exported.csv_path}")
        lines.append(f"Visual export JSON: {exported.json_path}")
        lines.extend(f"Visual export note: {w}" for w in exported.warnings)
        comp_spec = ArtifactSpec(artifact_type="comparison_chart", title="Diagnostic Comparison", preset_key="square_social", theme_key="midnight", comparison_terms=["hydrogen", "oxygen", "current"])
        comp = export_visual_artifact(corpus, comp_spec, root, result=result, basename="diagnostic_comparison_export")
        lines.append(f"Comparison export PNG: {comp.png_path}")
        sent_spec = ArtifactSpec(artifact_type="sentence_frequency_card", title="Diagnostic Sentence", preset_key="square_social", theme_key="social_card", sentence_text="Hydrogen and oxygen current cell.", sentence_scale_mode="linear_absolute")
        sent = export_visual_artifact(corpus, sent_spec, root, result=result, basename="diagnostic_sentence_frequency_export")
        lines.append(f"Sentence frequency export PNG: {sent.png_path}")
    except Exception:
        lines.append("Visual export self-test failed:")
        lines.append(traceback.format_exc())
    return lines


def build_diagnostic_report() -> str:
    lines: list[str] = []
    lines.append("PDF Corpus Analysis Workstation Diagnostic Report")
    lines.append("=" * 60)
    lines.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"Python: {sys.version}")
    lines.append(f"Executable: {sys.executable}")
    lines.append(f"Platform: {platform.platform()}")
    lines.append(f"Machine: {platform.machine()}")
    lines.append(f"Processor: {platform.processor()}")
    lines.append(f"CWD: {os.getcwd()}")
    lines.append(f"PATH entries: {len(os.environ.get('PATH', '').split(os.pathsep))}")
    lines.append("")
    lines.append("Dependency status")
    lines.append("-" * 60)
    for name in ["PySide6", "fitz", "matplotlib", "numpy", "PIL", "sklearn", "pytest"]:
        lines.append(f"{name}: {module_status(name)}")
    lines.append("")
    lines.append("Filesystem checks")
    lines.append("-" * 60)
    try:
        from .path_manager import ensure_app_dirs, write_permission_check
        paths = ensure_app_dirs()
        for folder in paths.all_dirs():
            ok, msg = write_permission_check(folder)
            lines.append(("PASS: " if ok else "FAIL: ") + msg)
    except Exception as exc:
        lines.append(f"Path manager check failed: {exc}")
    lines.append("")
    lines.append("Core self-test")
    lines.append("-" * 60)
    lines.extend(run_core_self_test())
    lines.append("")
    lines.append("Visual export self-test")
    lines.append("-" * 60)
    lines.extend(run_visual_export_self_test("diagnostics"))
    return "\n".join(lines) + "\n"


def write_diagnostic_report(folder: str | Path = "diagnostics") -> Path:
    p = Path(folder)
    p.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = p / f"diagnostic_report_{timestamp}.txt"
    target.write_text(build_diagnostic_report(), encoding="utf-8")
    return target
