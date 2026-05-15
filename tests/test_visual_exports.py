from pathlib import Path

from pdf_corpus_workstation.core.analysis_engine import global_word_count
from pdf_corpus_workstation.core.artifact_models import ArtifactSpec
from pdf_corpus_workstation.core.artifact_renderer import export_carousel_pack, export_visual_artifact
from pdf_corpus_workstation.core.corpus_model import Corpus, DocumentRecord, PageRecord
from pdf_corpus_workstation.core.text_cleaner import CleanerSettings


def sample_corpus():
    corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False))
    doc = DocumentRecord(document_id="doc1", path="doc1.pdf", title="doc1.pdf", page_count=1)
    doc.pages.append(PageRecord(document_id="doc1", page_number=1, raw_text="Hydrogen oxygen hydrogen membrane. Oxygen cell voltage."))
    doc2 = DocumentRecord(document_id="doc2", path="doc2.pdf", title="doc2.pdf", page_count=1)
    doc2.pages.append(PageRecord(document_id="doc2", page_number=1, raw_text="Membrane current hydrogen. Cell current current."))
    corpus.add_document(doc)
    corpus.add_document(doc2)
    corpus.rebuild_tokens(corpus.cleaner_settings)
    return corpus


def test_top_words_social_artifact_export(tmp_path: Path):
    corpus = sample_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(artifact_type="top_words_card", preset_key="square_social", theme_key="social_card", top_n=5)
    out = export_visual_artifact(corpus, spec, tmp_path, result=result)
    assert Path(out.png_path).exists()
    assert Path(out.csv_path).exists()
    assert Path(out.json_path).exists()
    assert Path(out.html_path).exists()


def test_donut_social_artifact_export(tmp_path: Path):
    corpus = sample_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(artifact_type="donut_summary", preset_key="square_social", theme_key="midnight", top_n=4)
    out = export_visual_artifact(corpus, spec, tmp_path, result=result)
    assert Path(out.png_path).exists()
    assert "Pixel dimension" in "; ".join(out.warnings)


def test_carousel_export(tmp_path: Path):
    corpus = sample_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(preset_key="square_social", theme_key="social_card", top_n=5, comparison_terms=["hydrogen", "oxygen"])
    out = export_carousel_pack(corpus, tmp_path / "carousel", base_spec=spec, result=result)
    assert Path(out.bundle_path).exists()
    assert Path(out.json_path).exists()
