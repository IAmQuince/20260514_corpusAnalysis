from __future__ import annotations

import csv
import html
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Mapping, Sequence

from .corpus_model import Corpus
from .analysis_engine import AnalysisResult


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_csv(path: str | Path, rows: Sequence[Mapping]) -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    fieldnames = sorted({key for row in rows for key in row.keys()}) if rows else ["empty"]
    with p.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return p


def write_json(path: str | Path, data) -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def write_text(path: str | Path, text: str) -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    p.write_text(text or "", encoding="utf-8", errors="replace")
    return p


def export_combined_text(corpus: Corpus, path: str | Path) -> Path:
    return write_text(path, corpus.all_text())


def export_per_document_text(corpus: Corpus, folder: str | Path) -> List[Path]:
    out_dir = ensure_dir(folder)
    paths: List[Path] = []
    for doc in corpus.document_list():
        safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in doc.title)
        target = out_dir / f"{safe}.txt"
        write_text(target, doc.all_text())
        paths.append(target)
    return paths


def export_word_count(result: AnalysisResult, folder: str | Path, basename: str = "global_word_count") -> dict:
    out = ensure_dir(folder)
    csv_path = write_csv(out / f"{basename}.csv", result.to_table())
    json_path = write_json(
        out / f"{basename}.json",
        {
            "scope": result.scope.to_dict(),
            "total_words": result.total_words,
            "unique_words": result.unique_words,
            "rows": result.to_table(),
        },
    )
    return {"csv": str(csv_path), "json": str(json_path)}


def write_html_report(path: str | Path, title: str, sections: Sequence[tuple[str, str]]) -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    body = [f"<h1>{html.escape(title)}</h1>", f"<p>Generated: {datetime.now().isoformat(timespec='seconds')}</p>"]
    for heading, content in sections:
        body.append(f"<h2>{html.escape(heading)}</h2>")
        body.append(content)
    text = "<!doctype html><html><head><meta charset='utf-8'><title>{}</title>".format(html.escape(title))
    text += "<style>body{font-family:Arial,sans-serif;margin:2rem;} table{border-collapse:collapse;} td,th{border:1px solid #ccc;padding:4px 8px;} code{background:#eee;padding:2px 4px;}</style>"
    text += "</head><body>" + "\n".join(body) + "</body></html>"
    p.write_text(text, encoding="utf-8")
    return p


def table_to_html(rows: Sequence[Mapping], max_rows: int = 100) -> str:
    if not rows:
        return "<p>No rows.</p>"
    fields = list(rows[0].keys())
    out = ["<table><thead><tr>"]
    out.extend(f"<th>{html.escape(str(f))}</th>" for f in fields)
    out.append("</tr></thead><tbody>")
    for row in rows[:max_rows]:
        out.append("<tr>")
        for f in fields:
            out.append(f"<td>{html.escape(str(row.get(f, '')))}</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def zip_folder(folder: str | Path, zip_path: str | Path) -> Path:
    folder = Path(folder)
    zip_path = Path(zip_path)
    ensure_dir(zip_path.parent)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in folder.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(folder))
    return zip_path


def export_analysis_bundle(corpus: Corpus, result: AnalysisResult | None, target_folder: str | Path) -> Path:
    root = ensure_dir(target_folder)
    export_combined_text(corpus, root / "combined_text.txt")
    export_per_document_text(corpus, root / "extracted_text")
    if result:
        export_word_count(result, root, "global_word_count")
        write_html_report(
            root / "report.html",
            "PDF Corpus Analysis Report",
            [
                ("Scope", f"<pre>{html.escape(json.dumps(result.scope.to_dict(), indent=2))}</pre>"),
                ("Global Word Count", table_to_html(result.to_table(), 100)),
            ],
        )
    write_json(root / "corpus_summary.json", corpus_summary(corpus))
    zip_path = root.with_suffix(".zip")
    return zip_folder(root, zip_path)


def corpus_summary(corpus: Corpus) -> dict:
    return {
        "documents": len(corpus.documents),
        "pages": sum(doc.page_count for doc in corpus.document_list()),
        "words": corpus.total_words(),
        "sentences": corpus.total_sentences(),
        "titles": [doc.title for doc in corpus.document_list()],
        "cleaner_settings": corpus.cleaner_settings.to_dict(),
    }
