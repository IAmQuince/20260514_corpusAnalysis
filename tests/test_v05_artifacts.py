from pathlib import Path

from pdf_corpus_workstation.core.analysis_engine import global_word_count
from pdf_corpus_workstation.core.artifact_models import ArtifactSpec
from pdf_corpus_workstation.core.artifact_renderer import export_visual_artifact
from pdf_corpus_workstation.core.corpus_model import Corpus, DocumentRecord, PageRecord
from pdf_corpus_workstation.core.text_cleaner import CleanerSettings


def sample_corpus():
    corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False, min_word_length=1))
    doc = DocumentRecord(document_id="doc1", path="doc1.pdf", title="doc1.pdf", page_count=1)
    doc.pages.append(PageRecord(document_id="doc1", page_number=1, raw_text="Jake said the ship would leave soon. Jake said hi. The ship left."))
    corpus.add_document(doc)
    corpus.rebuild_tokens(corpus.cleaner_settings)
    return corpus


def test_comparison_chart_artifact_export(tmp_path: Path):
    corpus = sample_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="comparison_chart",
        title="Comparison Chart",
        preset_key="square_social",
        theme_key="midnight",
        comparison_terms=["jake", "ship", "hi"],
        normalize_mode="per_1000_words",
    )
    out = export_visual_artifact(corpus, spec, tmp_path, result=result)
    assert Path(out.png_path).exists()
    assert Path(out.csv_path).exists()
    assert Path(out.json_path).exists()


def test_sentence_frequency_card_export(tmp_path: Path):
    corpus = sample_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="sentence_frequency_card",
        title="Sentence Frequency",
        preset_key="square_social",
        theme_key="social_card",
        sentence_text="Jake said the ship would leave soon.",
        sentence_scale_mode="linear_absolute",
        sentence_word_style="chips",
    )
    out = export_visual_artifact(corpus, spec, tmp_path, result=result)
    assert Path(out.png_path).exists()
    assert Path(out.csv_path).exists()
    csv_text = Path(out.csv_path).read_text(encoding="utf-8")
    assert "jake" in csv_text.lower()
    assert "scale_value" in csv_text
