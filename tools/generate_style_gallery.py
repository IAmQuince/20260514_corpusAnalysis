from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdf_corpus_workstation.gui.style_tokens import SEMANTIC_COLORS


def main() -> int:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    out_dir = ROOT / "diagnostics" / "style_gallery"
    out_dir.mkdir(parents=True, exist_ok=True)
    roles = list(SEMANTIC_COLORS.items())
    fig = Figure(figsize=(12, max(4, len(roles) * 0.42)), dpi=160)
    FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    fig.patch.set_facecolor("#111827")
    y_step = 1.0 / (len(roles) + 1)
    ax.text(0.04, 0.97, "PDF Corpus Workstation Semantic Color Gallery", color="#F9FAFB", fontsize=18, fontweight="bold", va="top")
    for idx, (role, color) in enumerate(roles, start=1):
        y = 0.94 - idx * y_step
        ax.add_patch(plt.Rectangle((0.05, y - 0.018), 0.10, 0.034, color=color, transform=ax.transAxes))
        ax.text(0.18, y, role, color="#F9FAFB", fontsize=12, fontweight="bold", va="center", transform=ax.transAxes)
        ax.text(0.42, y, color, color="#9CA3AF", fontsize=11, va="center", transform=ax.transAxes)
    path = out_dir / "semantic_palette.png"
    fig.savefig(path, dpi=160, facecolor=fig.get_facecolor())
    print(path)
    return 0


if __name__ == "__main__":
    import matplotlib.pyplot as plt
    raise SystemExit(main())
