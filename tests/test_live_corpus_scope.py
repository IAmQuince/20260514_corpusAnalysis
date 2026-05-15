from pdf_corpus_workstation.core.analysis_engine import ScopeSettings, global_word_count
from pdf_corpus_workstation.core.context_engine import pages_for_scope
from pdf_corpus_workstation.core.corpus_model import Corpus, DocumentRecord, PageRecord
from pdf_corpus_workstation.core.text_cleaner import CleanerSettings


def make_two_doc_corpus():
    corpus = Corpus(cleaner_settings=CleanerSettings(ignore_stopwords=False))
    doc1 = DocumentRecord(document_id="doc1", path="doc1.pdf", title="doc1.pdf", page_count=1)
    doc1.pages.append(PageRecord(document_id="doc1", page_number=1, raw_text="alpha alpha shared"))
    doc2 = DocumentRecord(document_id="doc2", path="doc2.pdf", title="doc2.pdf", page_count=1)
    doc2.pages.append(PageRecord(document_id="doc2", page_number=1, raw_text="beta beta shared"))
    corpus.add_document(doc1)
    corpus.add_document(doc2)
    corpus.rebuild_tokens(corpus.cleaner_settings)
    return corpus


def test_live_corpus_scope_limits_pages_and_counts():
    corpus = make_two_doc_corpus()
    scope = ScopeSettings(mode="live", live_document_ids=["doc2"])
    pages = pages_for_scope(corpus, scope)
    assert [p.document_id for p in pages] == ["doc2"]
    result = global_word_count(corpus, scope, top_n=10)
    assert result.raw_counter["beta"] == 2
    assert result.raw_counter["alpha"] == 0
    assert result.raw_counter["shared"] == 1


def test_empty_live_corpus_scope_returns_no_pages():
    corpus = make_two_doc_corpus()
    scope = ScopeSettings(mode="live", live_document_ids=[])
    assert pages_for_scope(corpus, scope) == []
    assert global_word_count(corpus, scope, top_n=10).total_words == 0
