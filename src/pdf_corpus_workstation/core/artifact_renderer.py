from __future__ import annotations

import html
import json
import math
import re
import random
import zipfile
import textwrap
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Mapping, Sequence

from .analysis_engine import AnalysisResult, ScopeSettings, context_snippets, global_word_count, phrase_counts, scoped_pages, raw_token_counter
from .artifact_models import ArtifactExportResult, ArtifactSpec, export_metadata
from .comparison_engine import ComparisonItem, run_comparison
from .corpus_model import Corpus
from .discovery_engine import discovery_report_for_term, random_word
from .export_engine import ensure_dir, table_to_html, write_csv, write_html_report, write_json
from .export_presets import validate_pixel_dimensions
from .tokenizer import tokenize_surface_tokens

APP_VERSION = "20260514_05b"


def _matplotlib():
    # Use Figure + Agg canvas directly so file export works without requiring a GUI
    # and without switching the application's interactive backend after Qt starts.
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    return Figure, FigureCanvasAgg


def _safe_filename(text: str, fallback: str = "artifact") -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", (text or fallback).strip()).strip("._")
    return name[:90] or fallback


def _ellipsize(text: str, limit: int) -> str:
    text = str(text).replace("\n", " ").strip()
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 1)].rstrip() + "…"


def _wrap_label(text: str, width: int = 22, max_lines: int = 2) -> str:
    text = str(text).replace("\n", " ").strip()
    if not text:
        return ""
    words = text.split()
    if len(words) == 1 and len(text) > width:
        return _ellipsize(text, width)
    wrapped = textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=True)
    if max_lines and len(wrapped) > max_lines:
        wrapped = wrapped[:max_lines]
        wrapped[-1] = _ellipsize(wrapped[-1], max(4, width))
    return "\n".join(wrapped)


def _wrap_text(text: str, width: int, max_lines: int) -> list[str]:
    if not text:
        return []
    lines = textwrap.wrap(str(text).strip(), width=width, break_long_words=False, break_on_hyphens=True)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = _ellipsize(lines[-1], width)
    return lines


def _get_value(row, normalize_mode: str) -> float:
    if normalize_mode == "per_1000_words":
        return float(row.per_1000_words)
    if normalize_mode == "percent_of_corpus":
        return float(row.percent_of_corpus)
    return float(row.count)


def _value_label(normalize_mode: str) -> str:
    if normalize_mode == "per_1000_words":
        return "per 1,000 words"
    if normalize_mode == "percent_of_corpus":
        return "% of corpus"
    return "uses"


def _figure(spec: ArtifactSpec):
    Figure, FigureCanvasAgg = _matplotlib()
    preset = spec.preset
    fig = Figure(figsize=preset.figure_size_inches, dpi=preset.dpi)
    FigureCanvasAgg(fig)
    bg = _artifact_background(spec)
    fig.patch.set_facecolor("none" if bg == "none" else bg)
    # Optional gradient background for visual/social cards.  This is drawn behind
    # all other axes so it also works in the preview renderer.
    if spec.background_mode == "gradient" and bg != "none":
        try:
            import numpy as np
            from matplotlib.colors import LinearSegmentedColormap
            ax_bg = fig.add_axes([0, 0, 1, 1], zorder=-10)
            ax_bg.set_axis_off()
            grad = np.linspace(0, 1, 512).reshape(-1, 1)
            cmap = LinearSegmentedColormap.from_list("pcw_bg", [spec.background_gradient_start, spec.background_gradient_end])
            ax_bg.imshow(grad, aspect="auto", cmap=cmap, origin="lower", extent=[0, 1, 0, 1])
        except Exception:
            pass
    return fig


def _density_value(spec: ArtifactSpec, compact, balanced, spacious):
    return {"compact": compact, "balanced": balanced, "spacious": spacious}.get(spec.layout_density, balanced)


def _card_regions(spec: ArtifactSpec) -> dict[str, float]:
    # Explicit regions keep title/subtitle/footer out of the chart body.
    top = _density_value(spec, 0.805, 0.765, 0.725)
    bottom = _density_value(spec, 0.105, 0.140, 0.170)
    if spec.preset.aspect_ratio < 0.72:  # tall story/portrait cards can afford more vertical chart area
        top += 0.025
        bottom -= 0.015
    return {
        "left": 0.08,
        "right": 0.94,
        "chart_top": min(0.84, top),
        "chart_bottom": max(0.08, bottom),
        "title_y": 0.945,
        "footer_y": 0.035,
    }


def _decorate(fig, spec: ArtifactSpec, *, title: str | None = None, subtitle: str | None = None):
    t = spec.theme
    preset = spec.preset
    width_px = preset.width_px
    height_px = preset.height_px
    title_size = max(20, min(44, width_px * 0.029))
    subtitle_size = max(10, min(20, width_px * 0.0155))
    footer_size = max(8, min(15, width_px * 0.012))
    title_width = 22 if preset.aspect_ratio <= 1.05 else 44
    subtitle_width = 40 if preset.aspect_ratio <= 1.05 else 70
    title_lines = _wrap_text(title or spec.title, title_width, 2)
    title_text = "\n".join(title_lines)
    fig.text(0.06, 0.945, title_text, color=t.foreground, fontsize=title_size, fontweight="bold", va="top", linespacing=0.95)
    # Compute subtitle position from actual title line count to avoid title/subtitle overlap.
    title_line_norm = ((title_size * preset.dpi / 72.0) / max(1, height_px)) * 1.15
    sub_y = 0.945 - max(1, len(title_lines)) * title_line_norm - 0.018
    sub = subtitle if subtitle is not None else spec.subtitle
    if sub:
        fig.text(0.06, max(0.79, sub_y), "\n".join(_wrap_text(sub, subtitle_width, 2)), color=t.muted, fontsize=subtitle_size, va="top", linespacing=1.0)
    footer_mode = getattr(spec, "footer_mode", "standard") or "standard"
    footer = spec.footer or ""
    if footer_mode == "none":
        footer = ""
    elif footer_mode == "standard":
        stamp = datetime.now().strftime("%Y-%m-%d")
        footer = f"{footer} · {stamp}" if footer else stamp
    elif footer_mode == "detailed":
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        footer = f"{footer} · {stamp}" if footer else stamp
    elif spec.include_timestamp and footer_mode not in {"minimal", "none"}:
        stamp = datetime.now().strftime("%Y-%m-%d")
        footer = f"{footer} · {stamp}" if footer else stamp
    if footer:
        # Footers are intentionally one line by default.  Long audit details are
        # preserved in the JSON/HTML sidecars rather than wrapped into the image.
        footer_width = 52 if preset.aspect_ratio <= 1 else 96
        fig.text(0.06, 0.028, _ellipsize(footer, footer_width), color=t.muted, fontsize=footer_size, va="bottom", linespacing=0.95)


def _main_axes(fig, spec: ArtifactSpec, *, top: float | None = None, bottom: float | None = None, left: float = 0.10, right: float = 0.94):
    regions = _card_regions(spec)
    top = regions["chart_top"] if top is None else top
    bottom = regions["chart_bottom"] if bottom is None else bottom
    ax = fig.add_axes([left, bottom, right - left, top - bottom])
    ax.set_facecolor(spec.theme.card_background)
    return ax


def _select_rows(result: AnalysisResult, spec: ArtifactSpec):
    rows = list(result.rows)
    if spec.min_count:
        rows = [r for r in rows if r.count >= spec.min_count]
    if spec.min_document_count:
        rows = [r for r in rows if r.document_count >= spec.min_document_count]
    if spec.sort_by == "normalized":
        rows.sort(key=lambda r: _get_value(r, spec.normalize_mode), reverse=True)
    elif spec.sort_by == "document_count":
        rows.sort(key=lambda r: (r.document_count, r.count), reverse=True)
    elif spec.sort_by == "rarity":
        rows.sort(key=lambda r: (r.count, r.document_count, r.word))
    else:
        rows.sort(key=lambda r: r.count, reverse=True)
    return rows


def _visible_rows(result: AnalysisResult, spec: ArtifactSpec):
    rows = _select_rows(result, spec)
    regions = _card_regions(spec)
    chart_px = spec.preset.height_px * max(0.1, regions["chart_top"] - regions["chart_bottom"])
    min_row_px = _density_value(spec, 30, 39, 50)
    cap = max(4, int(chart_px / min_row_px))
    return rows[: max(1, min(spec.top_n, cap))]


def _format_value_label(row, value: float, spec: ArtifactSpec) -> str:
    if spec.label_mode == "none":
        return ""
    if spec.label_mode == "count":
        return f"{row.count:,}"
    if spec.label_mode == "normalized":
        if spec.normalize_mode == "percent_of_corpus":
            return f"{value:.2f}%"
        return f"{value:.2f}/1k" if spec.normalize_mode == "per_1000_words" else f"{value:,.0f}"
    if spec.label_mode == "percent":
        return f"{row.percent_of_corpus:.2f}%"
    # count_and_normalized
    if spec.normalize_mode == "per_1000_words":
        return f"{row.count:,} · {row.per_1000_words:.2f}/1k"
    if spec.normalize_mode == "percent_of_corpus":
        return f"{row.count:,} · {row.percent_of_corpus:.2f}%"
    return f"{row.count:,}"


def render_top_words_card(corpus: Corpus, result: AnalysisResult, spec: ArtifactSpec):
    fig = _figure(spec)
    t = spec.theme
    rows = _visible_rows(result, spec)
    values = [_get_value(r, spec.normalize_mode) for r in rows]
    max_label_width = 16 if spec.preset.aspect_ratio < 0.9 else (22 if spec.preset.aspect_ratio <= 1.05 else 26)
    labels = [_wrap_label(r.word, max_label_width, 2) for r in rows]
    subtitle = spec.subtitle or f"Top {len(rows)} terms · {_value_label(spec.normalize_mode)}"
    _decorate(fig, spec, title=spec.title or "Top Words", subtitle=subtitle)

    left = 0.36 if spec.preset.aspect_ratio < 0.9 else (0.32 if spec.preset.aspect_ratio <= 1.05 else 0.22)
    right = 0.91 if spec.label_mode != "none" else 0.95
    ax = _main_axes(fig, spec, left=left, right=right)
    y = list(range(len(labels)))
    label_font = max(8, min(16, spec.preset.height_px * (_card_regions(spec)["chart_top"] - _card_regions(spec)["chart_bottom"]) / max(1, len(labels)) / 5.0))
    value_font = max(8, min(14, label_font * 0.92))

    if spec.chart_type == "lollipop":
        ax.hlines(y, 0, values, color=t.grid, linewidth=2.0)
        ax.plot(values, y, "o", color=t.accent, markersize=max(5, min(10, label_font * 0.65)))
    else:
        bars = ax.barh(y, values, color=t.accent, edgecolor=t.edge, linewidth=0.5)

    ax.set_yticks(y)
    ax.set_yticklabels(labels, color=t.foreground, fontsize=label_font)
    ax.invert_yaxis()
    ax.set_xlabel(_value_label(spec.normalize_mode), color=t.muted, fontsize=max(8, value_font))
    ax.tick_params(axis="x", colors=t.muted, labelsize=max(8, value_font * 0.82))
    ax.tick_params(axis="y", colors=t.foreground)
    ax.grid(axis="x", color=t.grid, alpha=0.35)
    for spine in ax.spines.values():
        spine.set_color(t.edge)

    if values:
        maxv = max(values) or 1
        if spec.label_mode != "none":
            ax.set_xlim(0, maxv * 1.34)
            offset = maxv * 0.018
            for y_i, row, value in zip(y, rows, values):
                label = _format_value_label(row, value, spec)
                if label:
                    ax.text(value + offset, y_i, label, va="center", color=t.foreground, fontsize=value_font, clip_on=False)
        else:
            ax.set_xlim(0, maxv * 1.06)
    return fig


def render_corpus_summary_card(corpus: Corpus, result: AnalysisResult, spec: ArtifactSpec):
    fig = _figure(spec)
    t = spec.theme
    docs = corpus.document_list()
    top_word = result.rows[0].word if result.rows else "—"
    top_count = result.rows[0].count if result.rows else 0
    _decorate(fig, spec, title=spec.title or "Corpus Summary", subtitle=spec.subtitle or "PDF collection word-analysis snapshot")
    card_ax = _main_axes(fig, spec, top=0.84, bottom=0.52, left=0.06, right=0.94)
    card_ax.axis("off")
    stats = [
        ("PDFs", f"{len(docs):,}"),
        ("Pages", f"{sum(d.page_count for d in docs):,}"),
        ("Words", f"{result.total_words:,}"),
        ("Unique", f"{result.unique_words:,}"),
        ("Top word", f"{top_word}"),
        ("Uses", f"{top_count:,}"),
    ]
    cols = 3 if spec.preset.aspect_ratio >= 1.0 else 2
    for idx, (label, value) in enumerate(stats):
        col = idx % cols
        row = idx // cols
        x = 0.04 + col * (0.92 / cols)
        y = 0.78 - row * 0.38
        card_ax.text(x, y, label.upper(), transform=card_ax.transAxes, color=t.muted, fontsize=13, fontweight="bold")
        card_ax.text(x, y - 0.16, value, transform=card_ax.transAxes, color=t.foreground, fontsize=28 if len(value) < 10 else 20, fontweight="bold")
    # Top terms mini chart
    ax = _main_axes(fig, spec, top=0.47, bottom=0.11, left=0.18 if spec.preset.aspect_ratio < 1 else 0.14, right=0.94)
    rows = result.rows[: min(8, max(1, spec.top_n))]
    labels = [_wrap_label(r.word, 16) for r in rows]
    values = [r.count for r in rows]
    y = list(range(len(rows)))
    ax.barh(y, values, color=t.accent_2, edgecolor=t.edge, linewidth=0.5)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color=t.foreground)
    ax.invert_yaxis()
    ax.grid(axis="x", color=t.grid, alpha=0.45)
    ax.set_xlabel("uses", color=t.muted)
    ax.tick_params(axis="x", colors=t.muted)
    for spine in ax.spines.values():
        spine.set_color(t.edge)
    return fig


def render_donut_summary(corpus: Corpus, result: AnalysisResult, spec: ArtifactSpec):
    fig = _figure(spec)
    t = spec.theme
    top_n = max(2, min(8, spec.top_n))
    rows = result.rows[:top_n]
    labels = [r.word for r in rows]
    values = [r.count for r in rows]
    other = max(0, result.total_words - sum(values))
    if other:
        labels.append("Other")
        values.append(other)
    _decorate(fig, spec, title=spec.title or "Word Share", subtitle=spec.subtitle or f"Top {top_n} words + Other")
    ax = _main_axes(fig, spec, top=_card_regions(spec)["chart_top"], bottom=_card_regions(spec)["chart_bottom"], left=0.08, right=0.78 if spec.preset.aspect_ratio >= 1 else 0.92)
    ax.axis("equal")
    colors = [t.accent, t.accent_2, t.accent_3, "#60a5fa", "#34d399", "#f59e0b", "#f472b6", "#a78bfa", t.grid]
    wedgeprops = {"edgecolor": t.card_background, "linewidth": 2}
    if spec.chart_type != "pie":
        wedgeprops["width"] = 0.42
    wedges, texts = ax.pie(values, labels=None, startangle=90, colors=colors[: len(values)], wedgeprops=wedgeprops)
    if spec.chart_type != "pie":
        ax.text(0, 0.08, f"{result.total_words:,}", ha="center", va="center", color=t.foreground, fontsize=max(18, spec.preset.width_px * 0.026), fontweight="bold")
        ax.text(0, -0.11, "words", ha="center", va="center", color=t.muted, fontsize=max(10, spec.preset.width_px * 0.013))
    legend_labels = [f"{_ellipsize(label, 18)}: {value:,}" for label, value in zip(labels, values)]
    if spec.preset.aspect_ratio >= 1:
        ax.legend(wedges, legend_labels, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, labelcolor=t.foreground, fontsize=max(8, min(13, spec.preset.width_px * 0.0095)))
    else:
        ax.legend(wedges, legend_labels, loc="lower center", bbox_to_anchor=(0.5, -0.05), ncol=1, frameon=False, labelcolor=t.foreground, fontsize=max(8, min(12, spec.preset.width_px * 0.009)))
    return fig


def render_word_battle_card(corpus: Corpus, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    terms = [x.strip() for x in spec.comparison_terms if x.strip()]
    if len(terms) < 2:
        # Use top two terms as a helpful fallback.
        result = global_word_count(corpus, scope, top_n=2)
        terms = [r.word for r in result.rows[:2]]
    items = [ComparisonItem(label=t, pattern=t, match_type="phrase" if " " in t else "word") for t in terms[:6]]
    rows = run_comparison(corpus, items, scope)
    fig = _figure(spec)
    t = spec.theme
    _decorate(fig, spec, title=spec.title or "Word / Phrase Battle", subtitle=spec.subtitle or "Raw and normalized comparison")
    ax = _main_axes(fig, spec, left=0.22 if spec.preset.aspect_ratio < 1 else 0.18)
    labels = [_wrap_label(r.label, 20) for r in rows]
    values = [r.count for r in rows]
    y = list(range(len(rows)))
    bars = ax.barh(y, values, color=[t.accent, t.accent_2, t.accent_3, "#60a5fa", "#f472b6", "#f59e0b"][: len(rows)], edgecolor=t.edge, linewidth=0.6)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color=t.foreground)
    ax.invert_yaxis()
    ax.set_xlabel("uses", color=t.muted)
    ax.tick_params(axis="x", colors=t.muted)
    ax.grid(axis="x", color=t.grid, alpha=0.45)
    for spine in ax.spines.values():
        spine.set_color(t.edge)
    if values:
        offset = max(values) * 0.01 if max(values) else 0.1
        for bar, row in zip(bars, rows):
            ax.text(bar.get_width() + offset, bar.get_y() + bar.get_height() / 2, f"{row.count:,} · {row.per_1000_words:.2f}/1k", va="center", color=t.foreground, fontsize=max(8, min(15, spec.preset.width_px * 0.010)))
        ax.set_xlim(0, max(values) * 1.22 if max(values) else 1)
    return fig, [r.to_dict() for r in rows]


def render_random_discovery_card(corpus: Corpus, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    term = spec.random_term or random_word(corpus, scope, "medium") or random_word(corpus, scope, "uniform")
    report = discovery_report_for_term(corpus, term, scope) if term else {"term": "", "count": 0, "snippets": []}
    result = global_word_count(corpus, scope, top_n=100000)
    fig = _figure(spec)
    t = spec.theme
    _decorate(fig, spec, title=spec.title or "Random Discovery", subtitle=spec.subtitle or "A serendipitous term from the corpus")
    ax = _main_axes(fig, spec, top=0.84, bottom=0.11, left=0.06, right=0.94)
    ax.axis("off")
    count = report.get("count", 0)
    snippets = report.get("snippets", [])
    doc_count = len({s.get("document") for s in snippets}) if snippets else 0
    snippet = snippets[0]["snippet"] if snippets else "No context snippet found."
    if len(snippet) > 330:
        snippet = snippet[:327] + "..."
    ax.text(0.04, 0.78, f"“{term}”", transform=ax.transAxes, color=t.accent, fontsize=max(28, spec.preset.width_px * 0.045), fontweight="bold")
    ax.text(0.04, 0.62, f"{count:,} uses", transform=ax.transAxes, color=t.foreground, fontsize=max(18, spec.preset.width_px * 0.026), fontweight="bold")
    ax.text(0.04, 0.54, f"Seen in at least {doc_count:,} sampled document(s)", transform=ax.transAxes, color=t.muted, fontsize=max(11, spec.preset.width_px * 0.015))
    ax.text(0.04, 0.36, "Context sample", transform=ax.transAxes, color=t.muted, fontsize=max(12, spec.preset.width_px * 0.017), fontweight="bold")
    ax.text(0.04, 0.18, _wrap_label(snippet, 70), transform=ax.transAxes, color=t.foreground, fontsize=max(10, spec.preset.width_px * 0.014), va="top")
    return fig, report


def render_phrase_heatmap(corpus: Corpus, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    # Pick phrases from phrase count if no explicit terms are present.
    terms = [t.strip() for t in spec.comparison_terms if t.strip()]
    if not terms:
        terms = [row["phrase"] for row in phrase_counts(corpus, scope, n=2, top_n=min(12, max(4, spec.top_n)))]
    docs = corpus.document_list()
    if scope and getattr(scope, "mode", "all") in {"selected", "live"}:
        active_ids = set(getattr(scope, "selected_document_ids", []) if scope.mode == "selected" else getattr(scope, "live_document_ids", []))
        docs = [d for d in docs if d.document_id in active_ids]
    docs = docs[:24]
    matrix: list[list[int]] = []
    for term in terms[:20]:
        row = []
        rx = re.compile(re.escape(term), re.IGNORECASE)
        for doc in docs:
            row.append(sum(len(rx.findall(p.raw_text or "")) for p in doc.pages))
        matrix.append(row)
    fig = _figure(spec)
    t = spec.theme
    _decorate(fig, spec, title=spec.title or "Phrase Heatmap", subtitle=spec.subtitle or "Term concentration by document")
    ax = _main_axes(fig, spec, top=0.82, bottom=0.18, left=0.22 if spec.preset.aspect_ratio < 1 else 0.16, right=0.94)
    if matrix and docs:
        im = ax.imshow(matrix, aspect="auto", cmap="viridis")
        ax.set_yticks(range(len(terms[:20])))
        ax.set_yticklabels([_wrap_label(t, 18) for t in terms[:20]], color=t.foreground, fontsize=max(7, min(12, spec.preset.width_px * 0.009)))
        ax.set_xticks(range(len(docs)))
        ax.set_xticklabels([_wrap_label(d.title, 12) for d in docs], rotation=45, ha="right", color=t.foreground, fontsize=max(6, min(11, spec.preset.width_px * 0.008)))
        cbar = fig.colorbar(im, ax=ax, fraction=0.032, pad=0.02)
        cbar.ax.yaxis.set_tick_params(color=t.muted)
        cbar.outline.set_edgecolor(t.edge)
        for label in cbar.ax.get_yticklabels():
            label.set_color(t.muted)
    else:
        ax.text(0.5, 0.5, "No phrase heatmap data available", ha="center", va="center", color=t.foreground)
    for spine in ax.spines.values():
        spine.set_color(t.edge)
    rows = []
    for term, values in zip(terms[:20], matrix):
        data = {"term": term}
        for doc, value in zip(docs, values):
            data[doc.title] = value
        rows.append(data)
    return fig, rows


def render_document_fingerprint(corpus: Corpus, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    docs = corpus.document_list()
    if scope and getattr(scope, "mode", "all") in {"selected", "live"}:
        active_ids = set(getattr(scope, "selected_document_ids", []) if scope.mode == "selected" else getattr(scope, "live_document_ids", []))
        docs = [d for d in docs if d.document_id in active_ids]
    doc = docs[0] if docs else None
    local_scope = ScopeSettings(mode="selected", selected_document_ids=[doc.document_id]) if doc else scope
    result = global_word_count(corpus, local_scope, top_n=max(10, spec.top_n))
    fig = _figure(spec)
    t = spec.theme
    _decorate(fig, spec, title=spec.title or "Document Fingerprint", subtitle=spec.subtitle or (doc.title if doc else "No document loaded"))
    ax = _main_axes(fig, spec, top=0.84, bottom=0.50, left=0.06, right=0.94)
    ax.axis("off")
    stats = [
        ("Words", f"{result.total_words:,}"),
        ("Unique", f"{result.unique_words:,}"),
        ("Pages", f"{doc.page_count if doc else 0:,}"),
        ("Sentences", f"{doc.sentence_count if doc else 0:,}"),
    ]
    for idx, (label, value) in enumerate(stats):
        x = 0.05 + idx * 0.23
        ax.text(x, 0.74, label.upper(), transform=ax.transAxes, color=t.muted, fontsize=12, fontweight="bold")
        ax.text(x, 0.52, value, transform=ax.transAxes, color=t.foreground, fontsize=24, fontweight="bold")
    ax2 = _main_axes(fig, spec, top=0.46, bottom=0.11, left=0.20 if spec.preset.aspect_ratio < 1 else 0.14, right=0.94)
    rows = result.rows[: min(10, max(5, spec.top_n))]
    labels = [_wrap_label(r.word, 16) for r in rows]
    values = [r.count for r in rows]
    y = list(range(len(rows)))
    ax2.barh(y, values, color=t.accent_2, edgecolor=t.edge, linewidth=0.5)
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, color=t.foreground)
    ax2.invert_yaxis()
    ax2.grid(axis="x", color=t.grid, alpha=0.45)
    ax2.tick_params(axis="x", colors=t.muted)
    for spine in ax2.spines.values():
        spine.set_color(t.edge)
    return fig, result.to_table()



def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    text = (hex_color or "#000000").strip().lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    try:
        return tuple(int(text[i:i+2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]
    except Exception:
        return (0.0, 0.0, 0.0)


def _rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    vals = [max(0, min(255, int(round(x * 255)))) for x in rgb]
    return "#{:02x}{:02x}{:02x}".format(*vals)


def _relative_luminance(hex_color: str) -> float:
    r, g, b = _hex_to_rgb(hex_color)
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def _auto_text_color(background_hex: str, light: str = "#f8fafc", dark: str = "#111827") -> str:
    return dark if _relative_luminance(background_hex) > 0.55 else light


def _artifact_background(spec: ArtifactSpec) -> str:
    if spec.background_mode == "solid":
        return spec.background_color or spec.theme.background
    if spec.background_mode == "gradient":
        return spec.background_gradient_start or spec.background_color or spec.theme.background
    if spec.background_mode == "transparent" or spec.transparent_background:
        return "none"
    return spec.theme.background


def _mix(c1: str, c2: str, frac: float) -> str:
    frac = max(0.0, min(1.0, float(frac)))
    a = _hex_to_rgb(c1)
    b = _hex_to_rgb(c2)
    return _rgb_to_hex(tuple(a[i] * (1.0 - frac) + b[i] * frac for i in range(3)))



def _tokenize_sentence_for_display(sentence: str, mode: str = "normalize_words") -> list[dict]:
    """Tokenize a user sentence while preserving display punctuation.

    normalize_words: words and punctuation are separate display pieces; lookup is
    the normalized word, so "you!" uses the corpus count for "you".
    preserve_punctuation: trailing punctuation stays attached to the word and
    lookup uses the surface token, so "you!" can be analyzed separately.
    split_punctuation: words and punctuation are separate, and punctuation marks
    get their own counts from punctuation-only corpus counts.
    """
    sentence = sentence or ""
    pieces: list[dict] = []
    if mode == "preserve_punctuation":
        pattern = r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*(?:[.,!?;:]+)?|[^\w\s]"
    else:
        pattern = r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*|[^\w\s]"
    for match in re.finditer(pattern, sentence):
        text = match.group(0)
        is_word = bool(re.match(r"[A-Za-z0-9]", text))
        is_punctuation = (not is_word) and bool(re.match(r"[^\w\s]", text))
        if is_word:
            if mode == "preserve_punctuation":
                lookup = text.lower()
                token_type = "surface_word"
            else:
                lookup = re.sub(r"[^A-Za-z0-9_\-']+$", "", text).lower()
                token_type = "word"
        elif mode == "split_punctuation" and is_punctuation:
            lookup = text
            token_type = "punctuation"
        else:
            lookup = ""
            token_type = "punctuation"
        pieces.append({"text": text, "is_word": is_word or (mode == "split_punctuation" and is_punctuation), "is_punctuation": is_punctuation, "normalized": lookup, "token_type": token_type})
    return pieces


def _count_scale(count: int, max_count: int, mode: str) -> float:
    if max_count <= 0:
        return 0.0
    if mode == "log_absolute":
        return math.log1p(max(0, count)) / math.log1p(max_count)
    # custom_absolute currently uses the same mapping unless min/max overrides are supplied in spec.extra.
    return max(0.0, min(1.0, count / max_count))


def _sentence_frequency_maps(corpus: Corpus, result: AnalysisResult, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    """Return counters and rank maps for Sentence Builder.

    By default, this bypasses stopword filters and counts all words in the active
    corpus scope.  The user can explicitly switch to current_filters to make the
    sentence builder mirror the main analysis settings.
    """
    source = getattr(spec, "sentence_frequency_source", "all_words") or "all_words"
    mode = getattr(spec, "sentence_token_color_mode", "normalize_words") or "normalize_words"
    if source == "current_filters":
        word_counter = Counter(result.raw_counter)
    else:
        word_counter = raw_token_counter(corpus, scope, token_mode="word_only", lowercase=True)
    surface_counter = raw_token_counter(corpus, scope, token_mode="word_trailing_punctuation", lowercase=True)
    punctuation_counter = raw_token_counter(corpus, scope, token_mode="punctuation_only", lowercase=False)
    def ranks(counter: Counter) -> dict:
        return {word: idx for idx, (word, _count) in enumerate(counter.most_common(), start=1)}
    return {
        "word": word_counter,
        "surface_word": surface_counter,
        "punctuation": punctuation_counter,
        "word_ranks": ranks(word_counter),
        "surface_ranks": ranks(surface_counter),
        "punctuation_ranks": ranks(punctuation_counter),
    }


def _sentence_rows_from_spec(corpus: Corpus, result: AnalysisResult, spec: ArtifactSpec, scope: ScopeSettings | None = None) -> list[dict]:
    sentence = spec.sentence_text or spec.extra.get("sentence_text", "") or "Type a sentence made from corpus words."
    mode = getattr(spec, "sentence_token_color_mode", "normalize_words") or "normalize_words"
    maps = _sentence_frequency_maps(corpus, result, spec, scope)
    counters = {"word": maps["word"], "surface_word": maps["surface_word"], "punctuation": maps["punctuation"]}
    ranks = {"word": maps["word_ranks"], "surface_word": maps["surface_ranks"], "punctuation": maps["punctuation_ranks"]}
    scale_counter = counters["surface_word"] if mode == "preserve_punctuation" else counters["word"]
    if mode == "split_punctuation":
        scale_counter = counters["word"] + counters["punctuation"]

    # First pass: resolve lookup tokens and corpus counts without assigning colors.
    rows: list[dict] = []
    for piece in _tokenize_sentence_for_display(sentence, mode):
        token_type = piece.get("token_type", "word")
        if piece["is_word"] and piece["normalized"]:
            lookup = piece["normalized"]
            counter = counters.get(token_type, counters["word"])
            rank_map = ranks.get(token_type, ranks["word"])
            count = int(counter.get(lookup, 0))
            rows.append({
                "display_text": piece["text"],
                "lookup_token": lookup,
                "word": lookup,
                "token_type": token_type,
                "count": count,
                "rank": rank_map.get(lookup, ""),
                "scale_value": 0.0,
                "line_number": 1,
                "source_mode": getattr(spec, "sentence_frequency_source", "all_words"),
                "token_color_mode": mode,
                "is_word": True,
            })
        else:
            rows.append({
                "display_text": piece["text"],
                "lookup_token": "",
                "word": "",
                "token_type": piece.get("token_type", "punctuation"),
                "count": "",
                "rank": "",
                "scale_value": "",
                "line_number": 1,
                "source_mode": getattr(spec, "sentence_frequency_source", "all_words"),
                "token_color_mode": mode,
                "is_word": False,
            })

    word_counts = [int(r.get("count", 0) or 0) for r in rows if r.get("is_word")]
    scale_mode = getattr(spec, "sentence_scale_max_mode", "sentence_local_max") or "sentence_local_max"
    if scale_mode == "corpus_max":
        max_count = int(max(scale_counter.values()) if scale_counter else 0)
    elif scale_mode == "custom_max":
        max_count = int(spec.extra.get("scale_max_count", 0) or 0)
        if max_count <= 0:
            max_count = int(max(word_counts) if word_counts else 0)
    elif scale_mode == "percentile_cap":
        vals = sorted([int(v) for v in scale_counter.values() if int(v) > 0])
        if vals:
            idx = int(0.95 * (len(vals) - 1))
            max_count = vals[idx]
        else:
            max_count = int(max(word_counts) if word_counts else 0)
    else:
        # Default requested behavior: scale the legend and colors to the highest
        # frequency token actually used in this sentence.
        max_count = int(max(word_counts) if word_counts else 0)
    max_count = max(1, max_count)
    for r in rows:
        if r.get("is_word"):
            r["scale_value"] = _count_scale(int(r.get("count", 0) or 0), max_count, spec.sentence_scale_mode)
            r["scale_max_count"] = max_count
            r["scale_max_mode"] = scale_mode
    return rows

def _draw_gradient_legend(fig, spec: ArtifactSpec, max_count: int, *, y: float = 0.145):
    t = spec.theme
    if not spec.show_frequency_legend:
        return
    ax = fig.add_axes([0.14, y, 0.72, 0.030])
    ax.set_axis_off()
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap
    colors = [_mix(t.card_background, t.accent_2, 0.45), t.accent, t.accent_3]
    cmap = LinearSegmentedColormap.from_list("pcw_frequency", colors)
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax.imshow(grad, aspect="auto", cmap=cmap)
    label_ax = fig.add_axes([0.14, y - 0.034, 0.72, 0.03])
    label_ax.set_axis_off()
    if spec.sentence_scale_mode == "log_absolute":
        mid = int(round(math.sqrt(max(1, max_count))))
    else:
        mid = int(round(max_count / 2))
    label_ax.text(0.0, 0.5, "0 uses", color=t.muted, fontsize=max(8, spec.preset.width_px * 0.010), va="center", ha="left")
    label_ax.text(0.5, 0.5, f"{mid:,}", color=t.muted, fontsize=max(8, spec.preset.width_px * 0.010), va="center", ha="center")
    label_ax.text(1.0, 0.5, f"{max_count:,} uses", color=t.muted, fontsize=max(8, spec.preset.width_px * 0.010), va="center", ha="right")
    fig.text(0.14, y + 0.039, ("Corpus usage of words in this sentence" if spec.sentence_scale_max_mode == "sentence_local_max" else "Absolute token frequency in current scope"), color=t.muted, fontsize=max(8, spec.preset.width_px * 0.010), va="bottom")


def render_sentence_frequency_card(corpus: Corpus, result: AnalysisResult, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    fig = _figure(spec)
    t = spec.theme
    subtitle = spec.subtitle or "Words colored by absolute frequency in the active corpus scope"
    _decorate(fig, spec, title=spec.title or "Sentence Frequency Card", subtitle=subtitle)
    rows = _sentence_rows_from_spec(corpus, result, spec, scope)
    count_rows = [r for r in rows if r.get("is_word")]
    max_count = int(max([int(r.get("scale_max_count", 0) or 0) for r in count_rows], default=1) or 1)

    # Dedicated, reserved regions prevent title/subtitle/footer/legend collisions.
    legend_y = 0.135 if spec.show_frequency_legend else 0.08
    sentence_bottom = 0.245 if spec.show_frequency_legend else 0.12
    ax = fig.add_axes([0.075, sentence_bottom, 0.85, 0.52])
    ax.set_axis_off()
    ax.set_facecolor(t.card_background)

    max_lines = {"compact": 6, "balanced": 5, "spacious": 4}.get(spec.layout_density, 5)
    base_font = spec.preset.width_px * (0.026 if spec.preset.aspect_ratio <= 1.1 else 0.020)
    # Estimate rows using word count; reduce font before truncating/warning.
    estimated_words = max(1, len([r for r in rows if str(r.get("display_text", "")).strip()]))
    font_size = max(13, min(30, base_font))
    if estimated_words > 16 and spec.preset.aspect_ratio <= 1.1:
        font_size = max(12, font_size * 0.84)
    if estimated_words > 26 and spec.preset.aspect_ratio <= 1.1:
        font_size = max(10, font_size * 0.78)

    chip_pad = 0.022 if spec.sentence_word_style == "chips" else 0.010
    char_w = font_size / max(1, spec.preset.width_px) * (1.58 if spec.sentence_word_style == "text" else 0.88)
    line_height = max(0.105, font_size / max(1, spec.preset.height_px) * 3.5)
    # Center short sentences vertically within the sentence block.
    y = 0.66 if estimated_words <= 10 else 0.82
    x = 0.03
    max_x = 0.97
    line_no = 1
    previous_was_word = False
    layout_warning = ""
    weight_map = {"regular": "normal", "medium": "medium", "semibold": "semibold", "bold": "bold", "extra_bold": "black"}
    font_weight = weight_map.get(getattr(spec, "sentence_font_weight", "semibold"), "semibold")
    for row in rows:
        raw_text = str(row["display_text"])
        is_colored = bool(row["is_word"])
        max_chars = 13 if spec.preset.aspect_ratio <= 1.0 else 18
        text = _ellipsize(raw_text, max_chars) if is_colored else raw_text
        is_punct = row.get("token_type") == "punctuation"
        space = 0.015 if is_colored and previous_was_word else (0.001 if is_punct else 0.006)
        width = max(0.018, len(text) * char_w + (chip_pad * 2 if is_colored and spec.sentence_word_style == "chips" else 0.018))
        width = min(width, max_x - 0.04)
        if x + space + width > max_x and not is_punct:
            x = 0.03
            y -= line_height
            line_no += 1
        x += space
        if line_no > max_lines or y < 0.08:
            layout_warning = "Sentence is too long for this card. Use a portrait canvas, compact layout, or shorter sentence."
            break
        if is_colored:
            count = int(row.get("count", 0) or 0)
            frac = _count_scale(count, max_count, spec.sentence_scale_mode)
            color = _mix(_mix(t.card_background, t.accent_2, 0.42), t.accent_3, frac)
            row["line_number"] = line_no
            if spec.sentence_word_style == "text":
                ax.text(x, y, text, transform=ax.transAxes, color=color, fontsize=font_size, fontweight=font_weight, va="center")
            elif spec.sentence_word_style == "underline":
                ax.text(x, y, text, transform=ax.transAxes, color=t.foreground, fontsize=font_size, fontweight=font_weight, va="center")
                ax.plot([x, x + width - 0.010], [y - 0.033, y - 0.033], transform=ax.transAxes, color=color, linewidth=max(2.0, font_size * 0.11), solid_capstyle="round")
            elif spec.sentence_word_style == "highlight":
                ax.text(x, y, text, transform=ax.transAxes, color=t.foreground, fontsize=font_size, fontweight=font_weight, va="center", bbox={"boxstyle": "round,pad=0.16", "facecolor": color, "edgecolor": "none", "alpha": 0.46})
            else:
                ax.text(x, y, text, transform=ax.transAxes, color=t.foreground, fontsize=font_size, fontweight=font_weight, va="center", bbox={"boxstyle": "round,pad=0.20", "facecolor": color, "edgecolor": t.edge, "linewidth": 0.6})
        else:
            ax.text(x, y, text, transform=ax.transAxes, color=t.foreground, fontsize=font_size, fontweight=font_weight, va="center")
        x += width
        previous_was_word = is_colored
    if layout_warning:
        ax.text(0.03, 0.02, layout_warning, transform=ax.transAxes, color=t.muted, fontsize=max(9, font_size * 0.42), va="bottom")
    _draw_gradient_legend(fig, spec, max_count, y=legend_y)
    table_rows = [{k: v for k, v in r.items() if k != "is_word"} for r in rows if r.get("is_word")]
    return fig, table_rows


def render_comparison_chart_card(corpus: Corpus, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    terms = [x.strip() for x in spec.comparison_terms if x.strip()]
    if len(terms) < 1:
        result = global_word_count(corpus, scope, top_n=max(2, spec.top_n))
        terms = [r.word for r in result.rows[: min(6, max(2, spec.top_n))]]
    items = [ComparisonItem(label=t, pattern=t, match_type="phrase" if " " in t else "word") for t in terms]
    rows = run_comparison(corpus, items, scope)
    fig = _figure(spec)
    t = spec.theme
    _decorate(fig, spec, title=spec.title or "Comparison Chart", subtitle=spec.subtitle or "Corpus term comparison")
    ax = _main_axes(fig, spec, left=0.30 if spec.preset.aspect_ratio <= 1.0 else 0.20, right=0.91)
    labels = [_wrap_label(r.label, 20, 2) for r in rows]
    use_norm = spec.normalize_mode == "per_1000_words"
    values = [r.per_1000_words if use_norm else (r.count if spec.normalize_mode != "percent_of_corpus" else (r.per_1000_words / 10.0)) for r in rows]
    y = list(range(len(rows)))
    colors = [t.accent, t.accent_2, t.accent_3, "#60a5fa", "#f472b6", "#f59e0b", "#34d399", "#a78bfa"]
    ax.barh(y, values, color=colors[: len(rows)], edgecolor=t.edge, linewidth=0.7)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color=t.foreground, fontsize=max(9, min(15, spec.preset.width_px * 0.012)))
    ax.invert_yaxis()
    ax.grid(axis="x", color=t.grid, alpha=0.38)
    ax.set_xlabel(_value_label(spec.normalize_mode), color=t.muted)
    ax.tick_params(axis="x", colors=t.muted)
    for spine in ax.spines.values():
        spine.set_color(t.edge)
    if values:
        maxv = max(values) or 1.0
        ax.set_xlim(0, maxv * 1.40)
        for yy, row, value in zip(y, rows, values):
            if spec.label_mode == "none":
                label = ""
            elif spec.label_mode == "count":
                label = f"{row.count:,}"
            elif spec.label_mode == "normalized":
                label = f"{row.per_1000_words:.2f}/1k"
            else:
                label = f"{row.count:,} · {row.per_1000_words:.2f}/1k · {row.document_count} docs"
            ax.text(value + maxv * 0.02, yy, label, color=t.foreground, fontsize=max(8, min(13, spec.preset.width_px * 0.0095)), va="center", clip_on=False)
    return fig, [r.to_dict() for r in rows]


def _scale_word_map_font(count: float, min_count: float, max_count: float, spec: ArtifactSpec) -> float:
    lo = max(4.0, float(spec.word_map_min_font))
    hi = max(lo + 1.0, float(spec.word_map_max_font))
    if max_count <= min_count:
        frac = 1.0
    else:
        raw = max(0.0, min(1.0, (float(count) - min_count) / (max_count - min_count)))
        if spec.word_map_scale_mode == "linear":
            frac = raw
        elif spec.word_map_scale_mode == "log":
            frac = math.log1p(raw * 99.0) / math.log(100.0)
        else:  # sqrt is the default because it prevents one top word from dominating.
            frac = math.sqrt(raw)
    return lo + (hi - lo) * frac


def _rects_intersect(a, b, pad=0.0) -> bool:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return not (ax1 + pad < bx0 or bx1 + pad < ax0 or ay1 + pad < by0 or by1 + pad < ay0)


def render_word_map_card(corpus: Corpus, result: AnalysisResult, spec: ArtifactSpec, scope: ScopeSettings | None = None):
    fig = _figure(spec)
    t = spec.theme
    subtitle = spec.subtitle or f"Top {spec.top_n} terms · size by corpus frequency"
    _decorate(fig, spec, title=spec.title or "Corpus Word Map", subtitle=subtitle)
    ax = _main_axes(fig, spec, top=0.83, bottom=0.10, left=0.06, right=0.94)
    ax.set_axis_off()
    ax.set_facecolor("none")

    rows = _select_rows(result, spec)[: max(1, min(spec.top_n, 350))]
    if not rows:
        # Robust fallback for partially built/sample corpora whose raw text exists
        # but whose cleaned token index has not been rebuilt yet.
        counter = raw_token_counter(corpus, scope, token_mode="word_only", lowercase=True)
        rows = [
            type("WordMapRow", (), {"word": word, "count": count, "document_count": 0, "page_count": 0})()
            for word, count in counter.most_common(max(1, min(spec.top_n, 350)))
        ]
    if not rows:
        ax.text(0.5, 0.5, "No words available for word map", transform=ax.transAxes, ha="center", va="center", color=t.foreground)
        return fig, []

    counts = [float(r.count) for r in rows]
    min_count = min(counts)
    max_count = max(counts)
    seed = int(spec.word_map_random_seed or 0)
    rng = random.Random(seed)
    density_pad = {"sparse": 0.014, "balanced": 0.009, "dense": 0.004}.get(spec.word_map_density, 0.009)
    pad = max(0.0, float(spec.word_map_padding) / max(1.0, spec.preset.width_px)) + density_pad
    placed: list[tuple[float, float, float, float]] = []
    output: list[dict] = []
    palette = [t.accent, t.accent_2, t.accent_3, "#60a5fa", "#34d399", "#f59e0b", "#f472b6", "#a78bfa"]

    # Largest first gives the important words prime positions, while the seed
    # keeps the layout reproducible until the user regenerates it.
    for rank, row in enumerate(rows, start=1):
        word = str(row.word)
        font = _scale_word_map_font(row.count, min_count, max_count, spec)
        rotation = 0
        if spec.word_map_rotation == "slight":
            rotation = rng.uniform(-14, 14)
        elif spec.word_map_rotation == "right_angles" and rng.random() < 0.18:
            rotation = 90
        # Approximate text bounding box in axes coordinates. This is intentionally
        # conservative to prevent visual overlaps across Matplotlib backends.
        width = min(0.92, max(0.030, len(word) * font * 0.00120))
        height = min(0.22, max(0.020, font * 0.00245))
        if rotation:
            width, height = min(0.92, height * 1.15), min(0.45, width * 0.90)
        placed_rect = None
        attempts = 1200 if spec.word_map_layout_mode in {"packed_scatter", "spiral"} else 600
        for attempt in range(attempts):
            if spec.word_map_layout_mode == "spiral":
                theta = attempt * 0.52 + rng.random() * 0.25
                radius = min(0.46, 0.012 + attempt * 0.00055)
                x = 0.5 + math.cos(theta) * radius * 1.25
                y = 0.5 + math.sin(theta) * radius
            elif spec.word_map_layout_mode == "center_weighted":
                x = min(0.96 - width / 2, max(0.04 + width / 2, rng.gauss(0.5, 0.20)))
                y = min(0.94 - height / 2, max(0.06 + height / 2, rng.gauss(0.5, 0.18)))
            else:
                x = rng.uniform(0.05 + width / 2, 0.95 - width / 2)
                y = rng.uniform(0.07 + height / 2, 0.93 - height / 2)
            rect = (x - width / 2, y - height / 2, x + width / 2, y + height / 2)
            if all(not _rects_intersect(rect, other, pad) for other in placed):
                placed_rect = rect
                break
        if placed_rect is None:
            # Retry smaller before skipping. This keeps dense maps useful.
            small_font = max(spec.word_map_min_font, font * 0.72)
            width = min(0.92, max(0.030, len(word) * small_font * 0.00078))
            height = min(0.22, max(0.020, small_font * 0.00245))
            for attempt in range(300):
                x = rng.uniform(0.05 + width / 2, 0.95 - width / 2)
                y = rng.uniform(0.07 + height / 2, 0.93 - height / 2)
                rect = (x - width / 2, y - height / 2, x + width / 2, y + height / 2)
                if all(not _rects_intersect(rect, other, pad * 0.5) for other in placed):
                    placed_rect = rect
                    font = small_font
                    break
        if placed_rect is None:
            output.append({"word": word, "count": row.count, "rank": rank, "placed": False, "reason": "no space"})
            continue
        placed.append(placed_rect)
        x = (placed_rect[0] + placed_rect[2]) / 2
        y = (placed_rect[1] + placed_rect[3]) / 2
        frac = 0.0 if max_count <= min_count else (float(row.count) - min_count) / (max_count - min_count)
        if spec.word_map_color_mode == "rank":
            color = palette[(rank - 1) % len(palette)]
        elif spec.word_map_color_mode == "random":
            color = palette[rng.randrange(len(palette))]
        elif spec.word_map_color_mode == "single":
            color = t.accent
        else:
            color = _mix(t.accent_2, t.accent_3, frac)
        ax.text(x, y, word, transform=ax.transAxes, ha="center", va="center", color=color, fontsize=font, fontweight="bold", rotation=rotation)
        output.append({
            "word": word,
            "count": int(row.count),
            "rank": rank,
            "font_size": round(font, 2),
            "color_hex": color,
            "x": round(x, 5),
            "y": round(y, 5),
            "rotation": round(rotation, 2),
            "width": round(placed_rect[2] - placed_rect[0], 5),
            "height": round(placed_rect[3] - placed_rect[1], 5),
            "placed": True,
        })

    # Small, unobtrusive layout report inside the card; full details are in sidecars.
    placed_n = sum(1 for r in output if r.get("placed"))
    skipped_n = len(output) - placed_n
    fig.text(0.06, 0.066, f"Placed {placed_n}/{len(output)} words · seed {seed}" + (f" · skipped {skipped_n}" if skipped_n else ""), color=t.muted, fontsize=max(8, spec.preset.width_px * 0.009), va="bottom")
    return fig, output

def render_artifact(corpus: Corpus, spec: ArtifactSpec, result: AnalysisResult | None = None, scope: ScopeSettings | None = None):
    result = result or global_word_count(corpus, scope, top_n=max(100, spec.top_n))
    if spec.artifact_type == "corpus_summary_card":
        return render_corpus_summary_card(corpus, result, spec), result.to_table()
    if spec.artifact_type == "donut_summary":
        return render_donut_summary(corpus, result, spec), result.to_table()
    if spec.artifact_type == "word_battle_card":
        return render_word_battle_card(corpus, spec, scope)
    if spec.artifact_type == "random_discovery_card":
        return render_random_discovery_card(corpus, spec, scope)
    if spec.artifact_type == "phrase_heatmap":
        return render_phrase_heatmap(corpus, spec, scope)
    if spec.artifact_type == "document_fingerprint":
        return render_document_fingerprint(corpus, spec, scope)
    if spec.artifact_type in {"comparison_chart", "comparison_card", "comparison_report"}:
        return render_comparison_chart_card(corpus, spec, scope)
    if spec.artifact_type == "sentence_frequency_card":
        return render_sentence_frequency_card(corpus, result, spec, scope)
    if spec.artifact_type == "word_map_card":
        return render_word_map_card(corpus, result, spec, scope)
    return render_top_words_card(corpus, result, spec), result.to_table()


def save_figure(fig, path: Path, spec: ArtifactSpec) -> list[str]:
    ensure_dir(path.parent)
    warnings: list[str] = []
    fig.savefig(path, dpi=spec.preset.dpi, transparent=spec.transparent_background, facecolor=fig.get_facecolor())
    ok, msg = validate_pixel_dimensions(str(path), spec.preset.width_px, spec.preset.height_px)
    if not ok:
        warnings.append(f"Pixel dimension check failed: {msg}")
    else:
        warnings.append(f"Pixel dimension check: {msg}")
    return warnings


def export_visual_artifact(
    corpus: Corpus,
    spec: ArtifactSpec,
    output_folder: str | Path,
    *,
    result: AnalysisResult | None = None,
    scope: ScopeSettings | None = None,
    filters: dict | None = None,
    basename: str | None = None,
) -> ArtifactExportResult:
    out = ensure_dir(output_folder)
    base = _safe_filename(basename or spec.artifact_type)
    fig, data_rows = render_artifact(corpus, spec, result, scope)
    png_path = out / f"{base}.png"
    warnings = save_figure(fig, png_path, spec)
    if result is not None and spec.artifact_type == "top_words_card":
        visible = len(_visible_rows(result, spec))
        if spec.top_n > visible:
            warnings.append(f"Layout guard: displayed {visible} of requested {spec.top_n} items to prevent overcrowding on this canvas.")
    try:
        import matplotlib.pyplot as plt

        plt.close(fig)
    except Exception:
        pass
    csv_path = out / f"{base}.csv"
    json_path = out / f"{base}.settings.json"
    html_path = out / f"{base}.html"
    if isinstance(data_rows, Mapping):
        rows_for_csv = [data_rows]
        summary = data_rows
    elif isinstance(data_rows, Sequence) and data_rows and isinstance(data_rows[0], Mapping):
        rows_for_csv = list(data_rows)  # type: ignore[arg-type]
        summary = {"rows": len(rows_for_csv)}
    else:
        rows_for_csv = []
        summary = {"rows": 0}
    write_csv(csv_path, rows_for_csv)
    meta = export_metadata(
        spec,
        app_version=APP_VERSION,
        scope=scope.to_dict() if scope else {},
        filters=filters or {},
        data_summary={"corpus_documents": len(corpus.documents), **summary},
    )
    meta["warnings"] = warnings
    write_json(json_path, meta)
    write_html_report(
        html_path,
        spec.title or spec.artifact_type.replace("_", " ").title(),
        [
            ("Exported Image", f"<p><img src='{html.escape(png_path.name)}' style='max-width:100%;height:auto;'></p>"),
            ("Metadata", f"<pre>{html.escape(json.dumps(meta, indent=2, ensure_ascii=False))}</pre>"),
            ("Data", table_to_html(rows_for_csv, 100)),
        ],
    )
    return ArtifactExportResult(png_path=str(png_path), csv_path=str(csv_path), json_path=str(json_path), html_path=str(html_path), warnings=warnings)


def export_carousel_pack(
    corpus: Corpus,
    output_folder: str | Path,
    *,
    base_spec: ArtifactSpec | None = None,
    result: AnalysisResult | None = None,
    scope: ScopeSettings | None = None,
    filters: dict | None = None,
) -> ArtifactExportResult:
    base_spec = base_spec or ArtifactSpec()
    out = ensure_dir(output_folder)
    result = result or global_word_count(corpus, scope, top_n=max(100, base_spec.top_n))
    artifacts = [
        ("01_corpus_summary", "corpus_summary_card", "Corpus Summary"),
        ("02_top_words", "top_words_card", "Top Words"),
        ("03_donut_summary", "donut_summary", "Word Share"),
        ("04_word_battle", "word_battle_card", "Word Battle"),
        ("05_random_discovery", "random_discovery_card", "Random Discovery"),
        ("06_document_fingerprint", "document_fingerprint", "Document Fingerprint"),
    ]
    results: list[dict] = []
    for basename, artifact_type, title in artifacts:
        spec = ArtifactSpec(
            artifact_type=artifact_type,
            title=title,
            subtitle=base_spec.subtitle,
            footer=base_spec.footer,
            preset_key=base_spec.preset_key,
            theme_key=base_spec.theme_key,
            top_n=base_spec.top_n,
            normalize_mode=base_spec.normalize_mode,
            include_stopwords=base_spec.include_stopwords,
            include_timestamp=base_spec.include_timestamp,
            transparent_background=base_spec.transparent_background,
            comparison_terms=list(base_spec.comparison_terms),
            random_term=base_spec.random_term,
            extra=dict(base_spec.extra),
        )
        res = export_visual_artifact(corpus, spec, out, result=result, scope=scope, filters=filters, basename=basename)
        results.append(res.to_dict())
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "app_version": APP_VERSION,
        "artifacts": results,
        "scope": scope.to_dict() if scope else {},
        "filters": filters or {},
    }
    manifest_path = write_json(out / "carousel_manifest.json", manifest)
    zip_path = Path(str(out).rstrip("/\\") + ".zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in out.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(out))
    return ArtifactExportResult(bundle_path=str(zip_path), json_path=str(manifest_path), warnings=[])
