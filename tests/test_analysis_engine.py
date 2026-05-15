from pdf_corpus_workstation.core.corpus_model import Corpus, DocumentRecord, PageRecord
from pdf_corpus_workstation.core.text_cleaner import CleanerSettings
from pdf_corpus_workstation.core.analysis_engine import global_word_count, context_snippets


def make_corpus():
    corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False))
    doc = DocumentRecord(document_id="doc1", path="doc1.pdf", title="doc1.pdf", page_count=1)
    doc.pages.append(PageRecord(document_id="doc1", page_number=1, raw_text="Cat cat dog. Cat sat."))
    corpus.add_document(doc)
    corpus.rebuild_tokens(corpus.cleaner_settings)
    return corpus


def test_global_word_count():
    result = global_word_count(make_corpus(), top_n=5)
    assert result.total_words == 5
    assert result.rows[0].word == "cat"
    assert result.rows[0].count == 3


def test_context_snippets():
    snippets = context_snippets(make_corpus(), "dog")
    assert len(snippets) == 1
    assert "dog" in snippets[0]["snippet"].lower()
