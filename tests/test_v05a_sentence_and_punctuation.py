from pathlib import Path
import json

from pdf_corpus_workstation.core.analysis_engine import global_word_count, raw_token_counter
from pdf_corpus_workstation.core.artifact_models import ArtifactSpec
from pdf_corpus_workstation.core.artifact_renderer import export_visual_artifact
from pdf_corpus_workstation.core.corpus_model import Corpus, DocumentRecord, PageRecord
from pdf_corpus_workstation.core.text_cleaner import CleanerSettings
from pdf_corpus_workstation.core.tokenizer import tokenize_surface_tokens


def sample_stopword_corpus():
    corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=True, min_word_length=1))
    doc = DocumentRecord(document_id="doc1", path="doc1.pdf", title="doc1.pdf", page_count=1)
    doc.pages.append(PageRecord(document_id="doc1", page_number=1, raw_text="So happy to meet all of you! So you said, hello. You!"))
    corpus.add_document(doc)
    corpus.rebuild_tokens(corpus.cleaner_settings)
    return corpus


def test_raw_token_counter_counts_stopwords_even_when_analysis_filters_remove_them():
    corpus = sample_stopword_corpus()
    filtered = global_word_count(corpus, top_n=100)
    assert filtered.raw_counter.get("so", 0) == 0
    all_words = raw_token_counter(corpus, token_mode="word_only")
    assert all_words["so"] == 2
    assert all_words["to"] == 1
    assert all_words["all"] == 1
    assert all_words["of"] == 1
    assert all_words["you"] == 3


def test_punctuation_aware_tokenization_modes():
    text = "said, said. said! You? well..."
    word = tokenize_surface_tokens(text, mode="word_only")
    trailing = tokenize_surface_tokens(text, mode="word_trailing_punctuation")
    punct = tokenize_surface_tokens(text, mode="punctuation_only", lowercase=False)
    assert word.count("said") == 3
    assert "said," in trailing
    assert "said." in trailing
    assert "said!" in trailing
    assert "?" in punct or "..." in punct


def test_sentence_frequency_card_all_words_counts_stopwords_and_records_modes(tmp_path: Path):
    corpus = sample_stopword_corpus()
    filtered = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="sentence_frequency_card",
        title="Sentence Frequency",
        preset_key="square_social",
        theme_key="social_card",
        sentence_text="So happy to meet all of you!",
        sentence_frequency_source="all_words",
        sentence_token_color_mode="normalize_words",
        footer_mode="standard",
    )
    out = export_visual_artifact(corpus, spec, tmp_path, result=filtered)
    csv_text = Path(out.csv_path).read_text(encoding="utf-8")
    assert "so" in csv_text.lower()
    assert ",2," in csv_text or ",2\r" in csv_text
    data = json.loads(Path(out.json_path).read_text(encoding="utf-8"))
    assert data["sentence_frequency_source"] == "all_words"
    assert data["sentence_token_color_mode"] == "normalize_words"


def test_sentence_frequency_card_preserve_punctuation_counts_surface_token(tmp_path: Path):
    corpus = sample_stopword_corpus()
    result = global_word_count(corpus, top_n=100)
    spec = ArtifactSpec(
        artifact_type="sentence_frequency_card",
        title="Sentence Frequency",
        preset_key="square_social",
        theme_key="social_card",
        sentence_text="You! said,",
        sentence_frequency_source="all_words",
        sentence_token_color_mode="preserve_punctuation",
    )
    out = export_visual_artifact(corpus, spec, tmp_path, result=result)
    csv_text = Path(out.csv_path).read_text(encoding="utf-8")
    assert "you!" in csv_text.lower()
    assert "said," in csv_text.lower()
