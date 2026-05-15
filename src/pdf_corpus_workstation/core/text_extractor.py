from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, Iterable, List

from .corpus_model import Corpus, DocumentRecord, PageRecord, make_document_id
from .text_cleaner import CleanerSettings, TextCleaner
from .location_index import rebuild_page_location_index

ProgressCallback = Callable[[str], None]


def find_pdfs(paths: Iterable[str | Path]) -> List[Path]:
    found: List[Path] = []
    for item in paths:
        p = Path(item)
        if p.is_dir():
            found.extend(sorted(p.rglob("*.pdf")))
        elif p.is_file() and p.suffix.lower() == ".pdf":
            found.append(p)
    return sorted(dict.fromkeys(found))


def extract_pdf(
    pdf_path: str | Path,
    cleaner_settings: CleanerSettings | None = None,
    progress: ProgressCallback | None = None,
) -> DocumentRecord:
    """Extract one PDF using PyMuPDF if available."""
    p = Path(pdf_path)
    cleaner = TextCleaner(cleaner_settings or CleanerSettings())
    doc_id = make_document_id(p)
    record = DocumentRecord(document_id=doc_id, path=str(p), title=p.name)
    started = time.time()

    try:
        import fitz  # PyMuPDF
    except Exception as exc:
        record.extraction_status = "error"
        record.errors.append(f"PyMuPDF is not available: {exc}")
        return record

    try:
        if progress:
            progress(f"Opening {p.name}")
        pdf = fitz.open(str(p))
        record.page_count = len(pdf)
        total_chars = 0
        low_text_pages = 0
        for index in range(len(pdf)):
            page_number = index + 1
            page = pdf[index]
            try:
                # sort=True improves natural reading order in many PDFs, but it cannot fix every layout.
                raw_text = page.get_text("text", sort=True) or ""
                if len(raw_text.strip()) < 20:
                    low_text_pages += 1
                total_chars += len(raw_text)
                page_record = PageRecord(
                    document_id=doc_id,
                    page_number=page_number,
                    raw_text=raw_text,
                    extraction_status="ok",
                )
                rebuild_page_location_index(page_record, cleaner)
            except Exception as page_exc:
                page_record = PageRecord(
                    document_id=doc_id,
                    page_number=page_number,
                    extraction_status="error",
                    warnings=[str(page_exc)],
                )
                record.warnings.append(f"Page {page_number}: {page_exc}")
            record.pages.append(page_record)
            if progress and (page_number == 1 or page_number % 10 == 0 or page_number == len(pdf)):
                progress(f"Extracted {p.name}: page {page_number}/{len(pdf)}")
        pdf.close()
        if record.page_count and low_text_pages / max(record.page_count, 1) > 0.6:
            record.suspected_scanned_pdf = True
            record.warnings.append("Likely scanned/image PDF or low-text extraction result.")
        record.extraction_status = "ok" if not record.errors else "partial"
        if total_chars < 100 and record.page_count:
            record.suspected_scanned_pdf = True
            record.warnings.append("Very little text extracted from the document.")
        record.warnings.append(f"Extraction time: {time.time() - started:.2f} s")
        return record
    except Exception as exc:
        record.extraction_status = "error"
        record.errors.append(str(exc))
        return record


def build_corpus_from_paths(
    paths: Iterable[str | Path],
    cleaner_settings: CleanerSettings | None = None,
    progress: ProgressCallback | None = None,
) -> Corpus:
    corpus = Corpus(cleaner_settings=cleaner_settings or CleanerSettings())
    pdfs = find_pdfs(paths)
    for idx, pdf in enumerate(pdfs, start=1):
        if progress:
            progress(f"[{idx}/{len(pdfs)}] {pdf.name}")
        corpus.add_document(extract_pdf(pdf, corpus.cleaner_settings, progress))
    return corpus
