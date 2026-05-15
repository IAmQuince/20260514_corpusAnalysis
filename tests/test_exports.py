from pdf_corpus_workstation.core.export_engine import write_csv, write_json, write_text, zip_folder


def test_exports(tmp_path):
    csv_path = write_csv(tmp_path / "a.csv", [{"x": 1}])
    json_path = write_json(tmp_path / "a.json", {"x": 1})
    txt_path = write_text(tmp_path / "a.txt", "hello")
    zip_path = zip_folder(tmp_path, tmp_path / "bundle.zip")
    assert csv_path.exists()
    assert json_path.exists()
    assert txt_path.exists()
    assert zip_path.exists()
