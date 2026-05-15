from pdf_corpus_workstation.core.project_model import Project
from pdf_corpus_workstation.core.corpus_model import DocumentRecord


def test_project_save_load(tmp_path):
    project = Project()
    project.corpus.add_document(DocumentRecord(document_id="d", path="x.pdf", title="x.pdf"))
    path = tmp_path / "project.json"
    project.save(path)
    loaded = Project.load(path)
    assert "d" in loaded.corpus.documents
