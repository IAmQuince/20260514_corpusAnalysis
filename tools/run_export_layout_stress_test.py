from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdf_corpus_workstation.core.artifact_models import ArtifactSpec
from pdf_corpus_workstation.core.artifact_renderer import export_visual_artifact
from pdf_corpus_workstation.core.analysis_engine import ScopeSettings, global_word_count
from pdf_corpus_workstation.core.corpus_model import Corpus, DocumentRecord, PageRecord
from pdf_corpus_workstation.core.text_cleaner import CleanerSettings


def synthetic_corpus() -> Corpus:
    corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False, min_word_length=1))
    text = " ".join([
        "electrochemical-supercalifragilistic", "hydrogen", "hydrogen", "oxygen", "membrane", "membrane", "membrane",
        "This repeated sentence is intentionally present twice.",
        "This repeated sentence is intentionally present twice.",
        "layoutstressword" * 2,
    ] * 18)
    doc = DocumentRecord(document_id="stress_doc", path="stress_doc.pdf", title="stress_doc.pdf", page_count=1)
    doc.pages.append(PageRecord(document_id="stress_doc", page_number=1, raw_text=text))
    corpus.add_document(doc)
    corpus.rebuild_tokens(corpus.cleaner_settings)
    return corpus


def main() -> int:
    out_dir = ROOT / "diagnostics" / "export_layout_stress_test"
    out_dir.mkdir(parents=True, exist_ok=True)
    corpus = synthetic_corpus()
    scope = ScopeSettings(mode="all")
    result = global_word_count(corpus, scope, top_n=200)
    cases = [
        ArtifactSpec(artifact_type="top_words_card", title="Top Words Stress Test", preset_key="square_social", theme_key="dark_technical", top_n=15),
        ArtifactSpec(artifact_type="top_words_card", title="Long Label Stress Test", preset_key="portrait_social", theme_key="light_technical", top_n=25),
        ArtifactSpec(artifact_type="donut_summary", title="Donut Stress Test", preset_key="square_social", theme_key="midnight", top_n=8),
        ArtifactSpec(artifact_type="random_discovery_card", title="Random Discovery Stress Test", preset_key="portrait_social", theme_key="dark_technical", top_n=10),
        ArtifactSpec(artifact_type="comparison_chart", title="Comparison Chart Stress Test", preset_key="square_social", theme_key="midnight", comparison_terms=["hydrogen", "oxygen", "membrane", "layoutstresswordlayoutstressword"], normalize_mode="per_1000_words"),
        ArtifactSpec(artifact_type="sentence_frequency_card", title="Sentence Frequency Stress Test", preset_key="portrait_social", theme_key="social_card", sentence_text="Hydrogen membrane layoutstresswordlayoutstressword unknownword oxygen current.", sentence_scale_mode="log_absolute", sentence_scale_max_mode="sentence_local_max", sentence_word_style="text", sentence_frequency_source="all_words"),
        ArtifactSpec(artifact_type="sentence_frequency_card", title="Stopwords Sentence Test", preset_key="square_social", theme_key="social_card", sentence_text="So happy to meet all of you!", sentence_frequency_source="all_words", sentence_token_color_mode="normalize_words", footer_mode="standard"),
        ArtifactSpec(artifact_type="sentence_frequency_card", title="Punctuation Sentence Test", preset_key="square_social", theme_key="midnight", sentence_text="Well... are you sure? You! said, said. said!", sentence_frequency_source="all_words", sentence_token_color_mode="preserve_punctuation", footer_mode="standard", sentence_word_style="text", background_mode="solid", background_color="#0F172A"),
        ArtifactSpec(artifact_type="sentence_frequency_card", title="Custom Background Sentence", preset_key="square_social", theme_key="social_card", sentence_text="Very happy to find a crowd of like-mind fans!", sentence_frequency_source="all_words", sentence_scale_max_mode="sentence_local_max", sentence_word_style="text", background_mode="gradient", background_gradient_start="#EEF2F8", background_gradient_end="#DDE7F5"),
        ArtifactSpec(artifact_type="word_map_card", title="Word Map Stress Test", preset_key="square_social", theme_key="social_card", top_n=50, word_map_scale_mode="sqrt", word_map_layout_mode="packed_scatter", word_map_random_seed=12345),
        ArtifactSpec(artifact_type="word_map_card", title="Dense Word Map Stress Test", preset_key="portrait_social", theme_key="midnight", top_n=100, word_map_scale_mode="log", word_map_layout_mode="center_weighted", word_map_density="dense", word_map_rotation="slight", word_map_random_seed=999),
    ]
    lines = ["Export layout stress test", f"Generated: {datetime.now().isoformat(timespec='seconds')}"]
    for idx, spec in enumerate(cases, start=1):
        res = export_visual_artifact(corpus, spec, out_dir, result=result, scope=scope, basename=f"stress_{idx}_{spec.artifact_type}")
        lines.append(f"PASS {spec.artifact_type}: {res.png_path}")
        for warning in res.warnings:
            lines.append(f"  {warning}")
    report_path = out_dir / "stress_test_report.txt"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(report_path)
    print(report_path.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
