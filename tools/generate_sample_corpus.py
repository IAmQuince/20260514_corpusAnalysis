from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sample_data" / "generated_pdfs"

SAMPLES = [
    ("sample_alpha.pdf", "The cat watched the stars. The stars watched the cat. Hydrogen and oxygen formed water."),
    ("sample_beta.pdf", "Water moved through the membrane. Voltage, current, and power were recorded. The cat slept."),
    ("sample_gamma.pdf", "A random sentence appears here. Another random sentence mentions oxygen. Hydrogen appears again."),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        import fitz
    except Exception as exc:
        print(f"PyMuPDF is required to generate sample PDFs: {exc}")
        return 2
    for name, text in SAMPLES:
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=12)
        target = OUT / name
        doc.save(str(target))
        doc.close()
        print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
