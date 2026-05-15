from pathlib import Path

from pdf_corpus_workstation.core.path_manager import ensure_app_dirs, default_export_dir, write_permission_check, safe_filename


def test_default_social_artifacts_folder_created(tmp_path: Path):
    paths = ensure_app_dirs(tmp_path)
    assert paths.exports.exists()
    assert paths.social_artifacts.exists()
    assert default_export_dir("social_artifacts", tmp_path).exists()


def test_write_permission_check(tmp_path: Path):
    ok, msg = write_permission_check(tmp_path / "exports" / "social_artifacts")
    assert ok, msg


def test_safe_filename():
    assert safe_filename("Comparison: said / hi?") == "Comparison_said_hi"
