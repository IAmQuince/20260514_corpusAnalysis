from pathlib import Path

from pdf_corpus_workstation.core.analysis_engine import global_word_count
from pdf_corpus_workstation.core.artifact_models import ArtifactSpec
from pdf_corpus_workstation.core.artifact_renderer import export_visual_artifact, render_artifact
from pdf_corpus_workstation.core.corpus_model import Corpus, DocumentRecord, PageRecord
from pdf_corpus_workstation.core.text_cleaner import CleanerSettings


def make_corpus() -> Corpus:
    corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False, min_word_length=1))
    text = (
        "very happy happy happy to find a crowd of like mind fans! "
        "to of you you all the the the the sentence sentence frequency map map map."
    )
    doc = DocumentRecord(document_id="doc", path="doc.pdf", title="doc.pdf", page_count=1)
    doc.pages.append(PageRecord(document_id="doc", page_number=1, raw_text=text))
    corpus.add_document(doc)
    corpus.rebuild_tokens(corpus.cleaner_settings)
    return corpus


def test_sentence_local_scale_uses_highest_token_in_sentence():
    corpus = make_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="sentence_frequency_card",
        sentence_text="very happy to find",
        sentence_scale_max_mode="sentence_local_max",
        sentence_word_style="text",
        sentence_frequency_source="all_words",
    )
    _fig, rows = render_artifact(corpus, spec, result, None)
    maxes = {row["scale_max_count"] for row in rows if row.get("count") != ""}
    assert maxes == {3}  # happy appears 3 times; corpus max is "the" with 4.


def test_sentence_corpus_scale_remains_available():
    corpus = make_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="sentence_frequency_card",
        sentence_text="very happy to find",
        sentence_scale_max_mode="corpus_max",
        sentence_word_style="text",
        sentence_frequency_source="all_words",
    )
    _fig, rows = render_artifact(corpus, spec, result, None)
    maxes = {row["scale_max_count"] for row in rows if row.get("count") != ""}
    assert maxes == {4}


def test_word_map_exports_with_layout_sidecar(tmp_path: Path):
    corpus = make_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="word_map_card",
        title="Word Map",
        top_n=12,
        word_map_random_seed=777,
        word_map_scale_mode="sqrt",
        word_map_layout_mode="packed_scatter",
        word_map_color_mode="frequency",
    )
    exported = export_visual_artifact(corpus, spec, tmp_path, result=result, basename="word_map_test")
    assert Path(exported.png_path).exists()
    assert Path(exported.csv_path).exists()
    assert Path(exported.json_path).exists()
    csv_text = Path(exported.csv_path).read_text(encoding="utf-8")
    assert "font_size" in csv_text
    assert "color_hex" in csv_text
    assert "placed" in csv_text


def test_background_settings_are_recorded_in_sidecar(tmp_path: Path):
    corpus = make_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="sentence_frequency_card",
        sentence_text="very happy to find",
        background_mode="solid",
        background_color="#112233",
        auto_contrast=True,
    )
    exported = export_visual_artifact(corpus, spec, tmp_path, result=result, basename="sentence_bg")
    meta = Path(exported.json_path).read_text(encoding="utf-8")
    assert '"background_mode": "solid"' in meta
    assert '"background_color": "#112233"' in meta
