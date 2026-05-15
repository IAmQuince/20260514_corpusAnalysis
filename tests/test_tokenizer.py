from pdf_corpus_workstation.core.tokenizer import tokenize_words, split_sentences, generate_ngrams


def test_tokenize_words_basic():
    assert tokenize_words("Cat, cat; dog!", lowercase=True) == ["cat", "cat", "dog"]


def test_split_sentences_basic():
    assert split_sentences("One. Two? Three!") == ["One.", "Two?", "Three!"]


def test_generate_ngrams():
    assert generate_ngrams(["a", "b", "c"], 2) == [("a", "b"), ("b", "c")]
