from __future__ import annotations

import html
import traceback
from pathlib import Path
from typing import List

from PySide6.QtCore import QByteArray, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDockWidget,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QScrollArea,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QMenu,
    QPushButton,
    QSpinBox,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .core.analysis_engine import ScopeSettings, global_word_count, context_snippets, phrase_counts, sentence_statistics
from .core.comparison_engine import ComparisonItem, run_comparison
from .core.corpus_model import Corpus, DocumentRecord, PageRecord
from .core.discovery_engine import random_sentence, random_word, random_words, discovery_report_for_term, sentence_discovery_report, random_repeated_sentence_report
from .core.export_engine import (
    ensure_dir,
    export_analysis_bundle,
    export_combined_text,
    export_per_document_text,
    export_word_count,
    table_to_html,
    write_csv,
    write_html_report,
    write_json,
)
from .core.artifact_models import ArtifactSpec
from .core.artifact_renderer import export_carousel_pack, export_visual_artifact, render_artifact
from .core.export_presets import DEFAULT_EXPORT_PRESETS, preset_by_label
from .core.export_theme import DEFAULT_THEMES, theme_by_label
from .core.project_model import Project
from .core.path_manager import default_export_dir, ensure_app_dirs
from .core.settings_manager import SettingsManager
from .core.text_cleaner import CleanerSettings
from .core.text_extractor import extract_pdf, find_pdfs
from .gui.style_tokens import THEME_BASE, semantic_color
from .gui.style_manager import StyleManager
from .gui.style_registry import role_for
from .gui.semantic_tabs import SemanticTabBar

try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
except Exception:  # pragma: no cover - optional runtime fallback
    FigureCanvas = None  # type: ignore
    Figure = None  # type: ignore


class SentenceInputEdit(QTextEdit):
    """QTextEdit that can analyze on Enter without recomputing on every keystroke.

    Shift+Enter inserts a newline. Enter emits analyzeRequested. Ctrl+Enter emits
    previewRequested. This keeps Sentence Builder responsive during fast typing.
    """

    analyzeRequested = Signal()
    previewRequested = Signal()

    def keyPressEvent(self, event):  # pragma: no cover - Qt runtime behavior
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            modifiers = event.modifiers()
            if modifiers & Qt.ShiftModifier:
                super().keyPressEvent(event)
                return
            if modifiers & Qt.ControlModifier:
                self.previewRequested.emit()
                return
            self.analyzeRequested.emit()
            return
        super().keyPressEvent(event)


class ChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.last_kind = "none"
        if FigureCanvas and Figure:
            self.figure = Figure(figsize=(8, 5), tight_layout=True)
            self.canvas = FigureCanvas(self.figure)
            self.layout.addWidget(self.canvas)
        else:
            self.figure = None
            self.canvas = None
            self.layout.addWidget(QLabel("Matplotlib is not available. Charts are disabled."))

    def clear(self):
        if self.figure:
            self.figure.clear()
            self.canvas.draw_idle()

    def plot_bar(self, labels: List[str], values: List[float], title: str, ylabel: str = "Count"):
        if not self.figure:
            return
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        y_pos = list(range(len(labels)))
        ax.barh(y_pos, values)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels)
        ax.invert_yaxis()
        ax.set_title(title)
        ax.set_xlabel(ylabel)
        self.last_kind = title
        self.canvas.draw_idle()

    def save_png(self, path: str | Path):
        if not self.figure:
            raise RuntimeError("Matplotlib figure is not available.")
        self.figure.savefig(str(path), dpi=160)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = SettingsManager()
        self.paths = ensure_app_dirs()
        self.project = Project()
        self.corpus: Corpus = self.project.corpus
        self.current_result = None
        self.current_project_path: Path | None = None
        self.setWindowTitle("PDF Corpus Analysis Workstation — v05b Sentence Rendering and Word Map")
        self.resize(1400, 900)
        self.style_manager = StyleManager("dark")
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(self.style_manager.application_stylesheet())
        self._build_actions()
        self._build_menus()
        self._build_status_bar()
        self._build_center_tabs()
        self._build_docks()
        self._restore_layout()
        self.refresh_all()

    # ---------- construction ----------
    def _build_actions(self):
        self.act_add_folder = QAction("Add PDF Folder...", self)
        self.act_add_folder.triggered.connect(self.add_pdf_folder)
        self.act_add_files = QAction("Add PDF Files...", self)
        self.act_add_files.triggered.connect(self.add_pdf_files)
        self.act_extract = QAction("Extract/Rebuild Corpus", self)
        self.act_extract.triggered.connect(self.extract_listed_pdfs)
        self.act_open_project = QAction("Open Project...", self)
        self.act_open_project.triggered.connect(self.open_project)
        self.act_save_project = QAction("Save Project", self)
        self.act_save_project.triggered.connect(self.save_project)
        self.act_save_project_as = QAction("Save Project As...", self)
        self.act_save_project_as.triggered.connect(self.save_project_as)
        self.act_export_bundle = QAction("Export Analysis Bundle...", self)
        self.act_export_bundle.triggered.connect(self.export_bundle_dialog)
        self.act_exit = QAction("Exit", self)
        self.act_exit.triggered.connect(self.close)
        self.act_run_word_count = QAction("Run Global Word Count", self)
        self.act_run_word_count.triggered.connect(self.run_global_word_count)
        self.act_open_export_studio = QAction("Open Export Studio", self)
        self.act_open_export_studio.triggered.connect(lambda: self.tabs.setCurrentWidget(self.export_studio_tab))
        self.act_restore_layout = QAction("Restore Default Layout", self)
        self.act_restore_layout.triggered.connect(self.restore_default_layout)
        self.act_diagnostics = QAction("Write Diagnostic Report", self)
        self.act_diagnostics.triggered.connect(self.write_diagnostics)

    def _build_menus(self):
        # Keep explicit Python references to QMenu instances.  Relying on
        # self.menuBar().actions()[index].menu() can produce deleted-wrapper
        # failures on some PySide6/Windows combinations.
        self.menu_file = self.menuBar().addMenu("File")
        self.menu_file.addAction(self.act_open_project)
        self.menu_file.addAction(self.act_save_project)
        self.menu_file.addAction(self.act_save_project_as)
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.act_add_folder)
        self.menu_file.addAction(self.act_add_files)
        self.menu_file.addAction(self.act_extract)
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.act_export_bundle)
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.act_exit)

        self.menu_analysis = self.menuBar().addMenu("Analysis")
        self.menu_analysis.addAction(self.act_run_word_count)

        self.menu_export = self.menuBar().addMenu("Export")
        self.menu_export.addAction(self.act_open_export_studio)
        self.menu_export.addAction(self.act_export_bundle)

        self.menu_view = self.menuBar().addMenu("View")
        self.menu_view.addAction(self.act_restore_layout)
        # Dock toggle actions are populated after dock construction.

        self.menu_help = self.menuBar().addMenu("Help")
        self.menu_help.addAction(self.act_diagnostics)

    def _build_status_bar(self):
        status = QStatusBar()
        self.status_label = QLabel("Ready")
        status.addWidget(self.status_label, 1)
        self.setStatusBar(status)

    def _build_center_tabs(self):
        self.tabs = QTabWidget()
        self.semantic_tab_bar = SemanticTabBar()
        self.tabs.setTabBar(self.semantic_tab_bar)
        self.setCentralWidget(self.tabs)

        self.dashboard = QTextEdit()
        self.dashboard.setReadOnly(True)
        self.tabs.addTab(self.dashboard, "Dashboard")

        self.global_tab = QWidget()
        self._build_global_tab()
        self.tabs.addTab(self.global_tab, "Global Word Count")

        self.comparison_tab = QWidget()
        self._build_comparison_tab()
        self.tabs.addTab(self.comparison_tab, "Comparison Lab")

        self.discovery_tab = QWidget()
        self._build_discovery_tab()
        self.tabs.addTab(self.discovery_tab, "Discovery Lab")

        self.phrase_tab = QWidget()
        self._build_phrase_tab()
        self.tabs.addTab(self.phrase_tab, "Phrase Explorer")

        self.sentence_tab = QWidget()
        self._build_sentence_tab()
        self.tabs.addTab(self.sentence_tab, "Sentence Explorer")

        self.sentence_builder_tab = QWidget()
        self._build_sentence_builder_tab()
        self.tabs.addTab(self.sentence_builder_tab, "Sentence Builder")

        self.chart_tab = QWidget()
        layout = QVBoxLayout(self.chart_tab)
        self.chart_widget = ChartWidget()
        layout.addWidget(self.chart_widget)
        self.tabs.addTab(self.chart_tab, "Chart Studio")

        self.export_studio_tab = QWidget()
        self._build_export_studio_tab()
        self.tabs.addTab(self.export_studio_tab, "Export Studio")

        self._apply_tab_semantic_roles()

    def _build_export_studio_tab(self):
        layout = QHBoxLayout(self.export_studio_tab)

        controls_box = QGroupBox("Artifact Settings")
        controls = QFormLayout(controls_box)
        self.export_artifact_type = QComboBox()
        self.export_artifact_type.addItem("Top Words Card", "top_words_card")
        self.export_artifact_type.addItem("Corpus Summary Card", "corpus_summary_card")
        self.export_artifact_type.addItem("Donut / Pie Summary", "donut_summary")
        self.export_artifact_type.addItem("Word / Phrase Battle Card", "word_battle_card")
        self.export_artifact_type.addItem("Phrase Heatmap", "phrase_heatmap")
        self.export_artifact_type.addItem("Random Discovery Card", "random_discovery_card")
        self.export_artifact_type.addItem("Document Fingerprint Card", "document_fingerprint")
        self.export_artifact_type.addItem("Comparison: Modern Chart", "comparison_chart")
        self.export_artifact_type.addItem("Comparison: Card", "comparison_card")
        self.export_artifact_type.addItem("Comparison: Report", "comparison_report")
        self.export_artifact_type.addItem("Sentence Frequency Card", "sentence_frequency_card")
        self.export_artifact_type.addItem("Word Map: Corpus Frequency", "word_map_card")

        self.export_preset = QComboBox()
        for preset in DEFAULT_EXPORT_PRESETS.values():
            self.export_preset.addItem(f"{preset.label} ({preset.width_px}×{preset.height_px})", preset.key)
        self.export_theme = QComboBox()
        for theme in DEFAULT_THEMES.values():
            self.export_theme.addItem(theme.label, theme.key)
        idx = self.export_theme.findData("social_card")
        if idx >= 0:
            self.export_theme.setCurrentIndex(idx)
        self.export_title = QLineEdit("Most Common Words")
        self.export_subtitle = QLineEdit("All PDFs · current scope and filters")
        self.export_footer = QLineEdit("PDF Corpus Analysis Workstation")
        self.export_top_n = QSpinBox()
        self.export_top_n.setRange(2, 100)
        self.export_top_n.setValue(15)
        self.export_normalize = QComboBox()
        self.export_normalize.addItem("Raw count", "raw_count")
        self.export_normalize.addItem("Per 1,000 words", "per_1000_words")
        self.export_normalize.addItem("Percent of corpus", "percent_of_corpus")
        self.export_chart_type = QComboBox()
        self.export_chart_type.addItem("Automatic", "auto")
        self.export_chart_type.addItem("Horizontal bar", "horizontal_bar")
        self.export_chart_type.addItem("Lollipop", "lollipop")
        self.export_chart_type.addItem("Donut", "donut")
        self.export_chart_type.addItem("Pie", "pie")
        self.export_label_mode = QComboBox()
        self.export_label_mode.addItem("Count + normalized", "count_and_normalized")
        self.export_label_mode.addItem("Count only", "count")
        self.export_label_mode.addItem("Normalized only", "normalized")
        self.export_label_mode.addItem("Percent only", "percent")
        self.export_label_mode.addItem("No value labels", "none")
        self.export_layout_density = QComboBox()
        self.export_layout_density.addItem("Compact", "compact")
        self.export_layout_density.addItem("Balanced", "balanced")
        self.export_layout_density.addItem("Spacious", "spacious")
        self.export_layout_density.setCurrentIndex(1)
        self.export_sort_by = QComboBox()
        self.export_sort_by.addItem("Raw count", "count")
        self.export_sort_by.addItem("Normalized value", "normalized")
        self.export_sort_by.addItem("Document count", "document_count")
        self.export_sort_by.addItem("Rarity", "rarity")
        self.export_min_count = QSpinBox()
        self.export_min_count.setRange(0, 100000000)
        self.export_min_count.setValue(0)
        self.export_min_doc_count = QSpinBox()
        self.export_min_doc_count.setRange(0, 1000000)
        self.export_min_doc_count.setValue(0)
        self.export_terms = QLineEdit()
        self.export_terms.setPlaceholderText("Optional terms/phrases for battle, comparison, or heatmap, comma-separated")
        self.export_sentence_text = QTextEdit()
        self.export_sentence_text.setPlaceholderText("Type a sentence using words from the corpus. Words are colored by absolute corpus frequency.")
        self.export_sentence_text.setMaximumHeight(90)
        self.export_sentence_source = QComboBox()
        self.export_sentence_source.addItem("All words in active scope", "all_words")
        self.export_sentence_source.addItem("Current analysis filters", "current_filters")
        self.export_sentence_token_mode = QComboBox()
        self.export_sentence_token_mode.addItem("Normalize words", "normalize_words")
        self.export_sentence_token_mode.addItem("Preserve punctuation with word", "preserve_punctuation")
        self.export_sentence_token_mode.addItem("Split punctuation", "split_punctuation")
        self.export_footer_mode = QComboBox()
        self.export_footer_mode.addItem("No footer", "none")
        self.export_footer_mode.addItem("Minimal footer", "minimal")
        self.export_footer_mode.addItem("Standard footer", "standard")
        self.export_footer_mode.addItem("Detailed footer", "detailed")
        self.export_footer_mode.setCurrentIndex(2)
        self.export_sentence_scale = QComboBox()
        self.export_sentence_scale.addItem("Linear absolute count", "linear_absolute")
        self.export_sentence_scale.addItem("Log absolute count", "log_absolute")
        self.export_sentence_scale_max = QComboBox()
        self.export_sentence_scale_max.addItem("Highest word in sentence", "sentence_local_max")
        self.export_sentence_scale_max.addItem("Highest word in active corpus", "corpus_max")
        self.export_sentence_scale_max.addItem("Custom max", "custom_max")
        self.export_sentence_word_style = QComboBox()
        self.export_sentence_word_style.addItem("Colored text", "text")
        self.export_sentence_word_style.addItem("Colored chips", "chips")
        self.export_sentence_word_style.addItem("Colored underline", "underline")
        self.export_sentence_word_style.addItem("Highlight", "highlight")
        self.export_sentence_font_weight = QComboBox()
        self.export_sentence_font_weight.addItem("Regular", "regular")
        self.export_sentence_font_weight.addItem("Medium", "medium")
        self.export_sentence_font_weight.addItem("Semibold", "semibold")
        self.export_sentence_font_weight.addItem("Bold", "bold")
        self.export_sentence_font_weight.addItem("Extra bold", "extra_bold")
        self.export_sentence_font_weight.setCurrentIndex(2)
        self.export_sentence_legend = QCheckBox("Show absolute frequency legend")
        self.export_sentence_legend.setChecked(True)
        self.export_background_mode = QComboBox()
        self.export_background_mode.addItem("Theme default", "theme_default")
        self.export_background_mode.addItem("Solid color", "solid")
        self.export_background_mode.addItem("Subtle gradient", "gradient")
        self.export_background_mode.addItem("Transparent", "transparent")
        self.export_background_color = QLineEdit("#EEF2F8")
        self.export_gradient_start = QLineEdit("#EEF2F8")
        self.export_gradient_end = QLineEdit("#DDE7F5")
        self.export_auto_contrast = QCheckBox("Auto contrast text")
        self.export_auto_contrast.setChecked(True)
        self.export_word_map_scale = QComboBox()
        self.export_word_map_scale.addItem("Square-root", "sqrt")
        self.export_word_map_scale.addItem("Linear", "linear")
        self.export_word_map_scale.addItem("Logarithmic", "log")
        self.export_word_map_layout = QComboBox()
        self.export_word_map_layout.addItem("Packed scatter", "packed_scatter")
        self.export_word_map_layout.addItem("Random scatter", "random_scatter")
        self.export_word_map_layout.addItem("Center-weighted", "center_weighted")
        self.export_word_map_layout.addItem("Spiral", "spiral")
        self.export_word_map_color = QComboBox()
        self.export_word_map_color.addItem("Frequency gradient", "frequency")
        self.export_word_map_color.addItem("Rank palette", "rank")
        self.export_word_map_color.addItem("Random palette", "random")
        self.export_word_map_color.addItem("Single accent", "single")
        self.export_word_map_density = QComboBox()
        self.export_word_map_density.addItem("Sparse", "sparse")
        self.export_word_map_density.addItem("Balanced", "balanced")
        self.export_word_map_density.addItem("Dense", "dense")
        self.export_word_map_density.setCurrentIndex(1)
        self.export_word_map_rotation = QComboBox()
        self.export_word_map_rotation.addItem("No rotation", "none")
        self.export_word_map_rotation.addItem("Slight rotation", "slight")
        self.export_word_map_rotation.addItem("0/90 rotation", "right_angles")
        self.export_word_map_seed = QSpinBox()
        self.export_word_map_seed.setRange(0, 999999999)
        self.export_word_map_seed.setValue(12345)
        self.export_word_map_min_font = QSpinBox()
        self.export_word_map_min_font.setRange(6, 80)
        self.export_word_map_min_font.setValue(14)
        self.export_word_map_max_font = QSpinBox()
        self.export_word_map_max_font.setRange(12, 200)
        self.export_word_map_max_font.setValue(76)
        self.export_word_map_padding = QSpinBox()
        self.export_word_map_padding.setRange(0, 40)
        self.export_word_map_padding.setValue(6)
        self.export_transparent = QCheckBox("Transparent background")
        self.export_timestamp = QCheckBox("Include timestamp")
        self.export_timestamp.setChecked(True)
        self.export_auto_preview = QCheckBox("Auto preview")
        self.export_auto_preview.setChecked(True)
        self.export_preview_timer = QTimer(self)
        self.export_preview_timer.setSingleShot(True)
        self.export_preview_timer.setInterval(450)
        self.export_preview_timer.timeout.connect(self.preview_export_artifact)
        controls.addRow("Artifact", self.export_artifact_type)
        controls.addRow("Canvas preset", self.export_preset)
        controls.addRow("Theme", self.export_theme)
        controls.addRow("Title", self.export_title)
        controls.addRow("Subtitle", self.export_subtitle)
        controls.addRow("Footer", self.export_footer)
        controls.addRow("Top N", self.export_top_n)
        controls.addRow("Sort by", self.export_sort_by)
        controls.addRow("Normalize", self.export_normalize)
        controls.addRow("Chart type", self.export_chart_type)
        controls.addRow("Value labels", self.export_label_mode)
        controls.addRow("Layout", self.export_layout_density)
        controls.addRow("Min count", self.export_min_count)
        controls.addRow("Min docs", self.export_min_doc_count)
        controls.addRow("Terms", self.export_terms)
        controls.addRow("Sentence", self.export_sentence_text)
        controls.addRow("Sentence source", self.export_sentence_source)
        controls.addRow("Sentence token mode", self.export_sentence_token_mode)
        controls.addRow("Footer mode", self.export_footer_mode)
        controls.addRow("Sentence scale", self.export_sentence_scale)
        controls.addRow("Scale max", self.export_sentence_scale_max)
        controls.addRow("Word style", self.export_sentence_word_style)
        controls.addRow("Font weight", self.export_sentence_font_weight)
        controls.addRow(self.export_sentence_legend)
        controls.addRow("Background", self.export_background_mode)
        controls.addRow("Background color", self.export_background_color)
        controls.addRow("Gradient start", self.export_gradient_start)
        controls.addRow("Gradient end", self.export_gradient_end)
        controls.addRow(self.export_auto_contrast)
        controls.addRow("Word map scale", self.export_word_map_scale)
        controls.addRow("Word map layout", self.export_word_map_layout)
        controls.addRow("Word map color", self.export_word_map_color)
        controls.addRow("Word map density", self.export_word_map_density)
        controls.addRow("Word map rotation", self.export_word_map_rotation)
        controls.addRow("Word map seed", self.export_word_map_seed)
        controls.addRow("Word map min font", self.export_word_map_min_font)
        controls.addRow("Word map max font", self.export_word_map_max_font)
        controls.addRow("Word map padding", self.export_word_map_padding)
        controls.addRow(self.export_transparent)
        controls.addRow(self.export_timestamp)
        controls.addRow(self.export_auto_preview)
        self.btn_preview_export_artifact = QPushButton("Refresh Preview Now")
        self.btn_preview_export_artifact.clicked.connect(self.preview_export_artifact)
        self.btn_export_artifact = QPushButton("Export Artifact PNG + Sidecars")
        self.btn_export_artifact.clicked.connect(self.export_social_artifact_dialog)
        self.btn_export_carousel = QPushButton("Export Carousel Pack ZIP")
        self.btn_export_carousel.clicked.connect(self.export_carousel_pack_dialog)
        controls.addRow(self.btn_preview_export_artifact)
        controls.addRow(self.btn_export_artifact)
        controls.addRow(self.btn_export_carousel)

        preview_group = QGroupBox("Live Preview")
        preview_layout = QVBoxLayout(preview_group)
        self.export_preview_label = QLabel("Preview will update automatically after export settings change.")
        self.export_preview_label.setAlignment(Qt.AlignCenter)
        self.export_preview_label.setMinimumSize(640, 480)
        preview_border = THEME_BASE["dark"]["border"]
        preview_bg = THEME_BASE["dark"]["panel"]
        preview_fg = THEME_BASE["dark"]["text"]
        self.export_preview_label.setStyleSheet(f"QLabel {{ border: 1px solid {preview_border}; background: {preview_bg}; color: {preview_fg}; }}")
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.export_preview_label)
        preview_layout.addWidget(scroll)
        self.export_preview_info = QLabel("Exports include PNG, CSV, JSON settings, and an HTML mini-report.")
        preview_layout.addWidget(self.export_preview_info)

        layout.addWidget(controls_box, 0)
        layout.addWidget(preview_group, 1)
        self._connect_export_auto_preview_controls()

    def _connect_export_auto_preview_controls(self):
        widgets = [
            self.export_artifact_type,
            self.export_preset,
            self.export_theme,
            self.export_top_n,
            self.export_normalize,
            self.export_chart_type,
            self.export_label_mode,
            self.export_layout_density,
            self.export_sort_by,
            self.export_min_count,
            self.export_min_doc_count,
            self.export_sentence_source,
            self.export_sentence_token_mode,
            self.export_footer_mode,
            self.export_sentence_scale,
            self.export_sentence_scale_max,
            self.export_sentence_word_style,
            self.export_sentence_font_weight,
            self.export_sentence_legend,
            self.export_background_mode,
            self.export_auto_contrast,
            self.export_word_map_scale,
            self.export_word_map_layout,
            self.export_word_map_color,
            self.export_word_map_density,
            self.export_word_map_rotation,
            self.export_word_map_seed,
            self.export_word_map_min_font,
            self.export_word_map_max_font,
            self.export_word_map_padding,
            self.export_transparent,
            self.export_timestamp,
        ]
        for widget in widgets:
            if hasattr(widget, "currentIndexChanged"):
                widget.currentIndexChanged.connect(self.schedule_export_preview)
            if hasattr(widget, "valueChanged"):
                widget.valueChanged.connect(self.schedule_export_preview)
            if hasattr(widget, "stateChanged"):
                widget.stateChanged.connect(self.schedule_export_preview)
        for line in [self.export_title, self.export_subtitle, self.export_footer, self.export_terms, self.export_background_color, self.export_gradient_start, self.export_gradient_end]:
            line.textChanged.connect(self.schedule_export_preview)
            line.returnPressed.connect(self.preview_export_artifact)
        # Sentence text can be expensive to render; refresh manually or with the main preview button.

    def schedule_export_preview(self, *args):
        if not hasattr(self, "export_auto_preview") or not self.export_auto_preview.isChecked():
            return
        if not hasattr(self, "export_preview_timer"):
            return
        self.export_preview_info.setText("Preview queued...")
        self.export_preview_timer.start()

    def current_artifact_spec(self) -> ArtifactSpec:
        terms = [t.strip() for t in self.export_terms.text().split(",") if t.strip()]
        return ArtifactSpec(
            artifact_type=self.export_artifact_type.currentData(),
            title=self.export_title.text().strip() or self.export_artifact_type.currentText(),
            subtitle=self.export_subtitle.text().strip(),
            footer=self.export_footer.text().strip(),
            preset_key=self.export_preset.currentData(),
            theme_key=self.export_theme.currentData(),
            top_n=self.export_top_n.value(),
            normalize_mode=self.export_normalize.currentData(),
            chart_type=self.export_chart_type.currentData(),
            label_mode=self.export_label_mode.currentData(),
            layout_density=self.export_layout_density.currentData(),
            sort_by=self.export_sort_by.currentData(),
            min_count=self.export_min_count.value(),
            min_document_count=self.export_min_doc_count.value(),
            transparent_background=self.export_transparent.isChecked(),
            include_timestamp=self.export_timestamp.isChecked(),
            comparison_terms=terms,
            sentence_text=self.export_sentence_text.toPlainText().strip(),
            sentence_scale_mode=self.export_sentence_scale.currentData(),
            sentence_scale_max_mode=self.export_sentence_scale_max.currentData(),
            sentence_word_style=self.export_sentence_word_style.currentData(),
            sentence_font_weight=self.export_sentence_font_weight.currentData(),
            sentence_frequency_source=self.export_sentence_source.currentData(),
            sentence_token_color_mode=self.export_sentence_token_mode.currentData(),
            footer_mode=self.export_footer_mode.currentData(),
            show_frequency_legend=self.export_sentence_legend.isChecked(),
            background_mode="transparent" if self.export_transparent.isChecked() else self.export_background_mode.currentData(),
            background_color=self.export_background_color.text().strip() or "#EEF2F8",
            background_gradient_start=self.export_gradient_start.text().strip() or "#EEF2F8",
            background_gradient_end=self.export_gradient_end.text().strip() or "#DDE7F5",
            auto_contrast=self.export_auto_contrast.isChecked(),
            word_map_scale_mode=self.export_word_map_scale.currentData(),
            word_map_layout_mode=self.export_word_map_layout.currentData(),
            word_map_color_mode=self.export_word_map_color.currentData(),
            word_map_density=self.export_word_map_density.currentData(),
            word_map_rotation=self.export_word_map_rotation.currentData(),
            word_map_random_seed=self.export_word_map_seed.value(),
            word_map_min_font=self.export_word_map_min_font.value(),
            word_map_max_font=self.export_word_map_max_font.value(),
            word_map_padding=self.export_word_map_padding.value(),
        )

    def current_filter_metadata(self) -> dict:
        settings = self.current_cleaner_settings()
        data = settings.to_dict()
        # Sets are not JSON-serializable by default.
        if isinstance(data.get("custom_stopwords"), set):
            data["custom_stopwords"] = sorted(data["custom_stopwords"])
        return data

    def preview_export_artifact(self):
        try:
            if getattr(self, "_preview_rendering", False):
                return
            self._preview_rendering = True
            scope = self.current_scope()
            if not self.current_result:
                self.current_result = global_word_count(self.corpus, scope, top_n=max(100, self.export_top_n.value()))
            spec = self.current_artifact_spec()
            fig, _ = render_artifact(self.corpus, spec, self.current_result, scope)
            preview_dir = default_export_dir("diagnostics")
            preview_path = Path(preview_dir) / "export_studio_preview.png"
            fig.savefig(preview_path, dpi=spec.preset.dpi, transparent=spec.transparent_background, facecolor=fig.get_facecolor())
            try:
                import matplotlib.pyplot as plt
                plt.close(fig)
            except Exception:
                pass
            pixmap = QPixmap(str(preview_path))
            if pixmap.isNull():
                raise RuntimeError(f"Could not load preview image: {preview_path}")
            scaled = pixmap.scaled(self.export_preview_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.export_preview_label.setPixmap(scaled)
            self.export_preview_info.setText(f"Preview: {spec.preset.label} · {spec.preset.width_px}×{spec.preset.height_px}px · {preview_path}")
            self.log("Export Studio preview rendered.")
        except Exception as exc:
            self.export_preview_info.setText(f"Preview error: {exc}")
            self.log(f"Export Preview Error: {exc}")
        finally:
            self._preview_rendering = False

    def export_social_artifact_dialog(self):
        try:
            if not self.current_result:
                self.run_global_word_count()
            default_folder = str(default_export_dir("social_artifacts"))
            folder = QFileDialog.getExistingDirectory(self, "Select Social Artifact Export Folder", default_folder)
            if not folder:
                return
            spec = self.current_artifact_spec()
            result = export_visual_artifact(
                self.corpus,
                spec,
                folder,
                result=self.current_result,
                scope=self.current_scope(),
                filters=self.current_filter_metadata(),
            )
            self.log(f"Social artifact exported: {result.png_path}")
            if result.warnings:
                self.log("; ".join(result.warnings))
            self.preview_export_artifact()
        except Exception as exc:
            self.show_error("Social Artifact Export Error", exc)

    def export_carousel_pack_dialog(self):
        try:
            if not self.current_result:
                self.run_global_word_count()
            default_folder = str(default_export_dir("bundles") / "carousel_pack")
            ensure_dir(default_folder)
            folder = QFileDialog.getExistingDirectory(self, "Select Carousel Export Folder", default_folder)
            if not folder:
                return
            spec = self.current_artifact_spec()
            result = export_carousel_pack(
                self.corpus,
                folder,
                base_spec=spec,
                result=self.current_result,
                scope=self.current_scope(),
                filters=self.current_filter_metadata(),
            )
            self.log(f"Carousel pack exported: {result.bundle_path}")
        except Exception as exc:
            self.show_error("Carousel Export Error", exc)

    def _build_global_tab(self):
        layout = QVBoxLayout(self.global_tab)
        top = QHBoxLayout()
        self.summary_total_words = QLabel("Total words: 0")
        self.summary_unique_words = QLabel("Unique words: 0")
        self.summary_top_word = QLabel("Top word: —")
        self.btn_run_global = QPushButton("Run / Refresh")
        self.btn_run_global.clicked.connect(self.run_global_word_count)
        self.btn_export_global = QPushButton("Export CSV/JSON")
        self.btn_export_global.clicked.connect(self.export_global_word_count_dialog)
        self.btn_export_chart = QPushButton("Export Chart PNG")
        self.btn_export_chart.clicked.connect(self.export_chart_dialog)
        self.btn_compare_selected = QPushButton("Compare Selected")
        self.btn_compare_selected.clicked.connect(self.selected_words_to_comparison)
        top.addWidget(self.summary_total_words)
        top.addWidget(self.summary_unique_words)
        top.addWidget(self.summary_top_word)
        top.addStretch(1)
        top.addWidget(self.btn_run_global)
        top.addWidget(self.btn_compare_selected)
        top.addWidget(self.btn_export_global)
        top.addWidget(self.btn_export_chart)
        layout.addLayout(top)

        self.word_table = QTableWidget(0, 8)
        self.word_table.setHorizontalHeaderLabels([
            "Rank", "Word", "Count", "Per 1000", "% Corpus", "Docs", "Pages", "First Occurrence"
        ])
        self.word_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.word_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.word_table.itemSelectionChanged.connect(self.word_selection_changed)
        self.word_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.word_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.word_table, 3)

    def _build_comparison_tab(self):
        layout = QVBoxLayout(self.comparison_tab)
        entry = QHBoxLayout()
        self.comparison_input = QLineEdit()
        self.comparison_input.setPlaceholderText("word, phrase, or regex")
        self.comparison_type = QComboBox()
        self.comparison_type.addItems(["word", "phrase", "regex"])
        btn_add = QPushButton("Add")
        btn_add.clicked.connect(self.add_comparison_item)
        self.comparison_input.returnPressed.connect(self.add_comparison_item)
        btn_delete = QPushButton("Delete Selected")
        btn_delete.clicked.connect(self.delete_selected_comparison_items)
        btn_clear = QPushButton("Clear All")
        btn_clear.clicked.connect(self.clear_comparison_items)
        btn_run = QPushButton("Run Comparison")
        btn_run.clicked.connect(self.run_comparison)
        btn_export = QPushButton("Export Comparison CSV")
        btn_export.clicked.connect(self.export_comparison_dialog)
        btn_send_export = QPushButton("Send to Export Studio")
        btn_send_export.clicked.connect(self.send_comparison_to_export_studio)
        entry.addWidget(QLabel("Term:"))
        entry.addWidget(self.comparison_input, 1)
        entry.addWidget(self.comparison_type)
        entry.addWidget(btn_add)
        entry.addWidget(btn_delete)
        entry.addWidget(btn_clear)
        entry.addWidget(btn_run)
        entry.addWidget(btn_export)
        entry.addWidget(btn_send_export)
        layout.addLayout(entry)

        self.comparison_items_table = QTableWidget(0, 4)
        self.comparison_items_table.setHorizontalHeaderLabels(["Enabled", "Label", "Pattern", "Type"])
        self.comparison_items_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.comparison_items_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.comparison_items_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.comparison_items_table.customContextMenuRequested.connect(self.show_comparison_context_menu)
        QShortcut(QKeySequence.Delete, self.comparison_items_table).activated.connect(self.delete_selected_comparison_items)
        self.comparison_items_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.comparison_items_table, 1)

        self.comparison_results_table = QTableWidget(0, 7)
        self.comparison_results_table.setHorizontalHeaderLabels(["Label", "Pattern", "Type", "Count", "Per 1000", "Docs", "Pages"])
        self.comparison_results_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.comparison_results_table, 2)

    def _build_discovery_tab(self):
        layout = QVBoxLayout(self.discovery_tab)
        controls = QHBoxLayout()
        self.discovery_mode = QComboBox()
        self.discovery_mode.addItems(["uniform", "weighted", "rare", "medium"])
        self.discovery_set_size = QSpinBox()
        self.discovery_set_size.setRange(1, 100)
        self.discovery_set_size.setValue(5)
        btn_word = QPushButton("Random Word")
        btn_word.clicked.connect(self.pick_random_word)
        btn_sentence = QPushButton("Random Sentence")
        btn_sentence.clicked.connect(self.pick_random_sentence)
        btn_repeated_sentence = QPushButton("Random Repeated Sentence")
        btn_repeated_sentence.clicked.connect(self.pick_random_repeated_sentence)
        btn_set = QPushButton("Random Word Set")
        btn_set.clicked.connect(self.pick_random_set)
        controls.addWidget(QLabel("Mode:"))
        controls.addWidget(self.discovery_mode)
        controls.addWidget(QLabel("Set size:"))
        controls.addWidget(self.discovery_set_size)
        controls.addWidget(btn_word)
        controls.addWidget(btn_sentence)
        controls.addWidget(btn_repeated_sentence)
        controls.addWidget(btn_set)
        controls.addStretch(1)
        layout.addLayout(controls)
        self.discovery_output = QTextEdit()
        self.discovery_output.setReadOnly(True)
        layout.addWidget(self.discovery_output)

    def _build_phrase_tab(self):
        layout = QVBoxLayout(self.phrase_tab)
        controls = QHBoxLayout()
        self.ngram_n = QSpinBox()
        self.ngram_n.setRange(2, 8)
        self.ngram_n.setValue(2)
        self.ngram_top_n = QSpinBox()
        self.ngram_top_n.setRange(10, 1000)
        self.ngram_top_n.setValue(100)
        btn = QPushButton("Run Phrase Count")
        btn.clicked.connect(self.run_phrase_count)
        controls.addWidget(QLabel("N-gram length:"))
        controls.addWidget(self.ngram_n)
        controls.addWidget(QLabel("Top N:"))
        controls.addWidget(self.ngram_top_n)
        controls.addWidget(btn)
        controls.addStretch(1)
        layout.addLayout(controls)
        self.phrase_table = QTableWidget(0, 4)
        self.phrase_table.setHorizontalHeaderLabels(["Rank", "Phrase", "Count", "Per 1000 Phrases"])
        self.phrase_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.phrase_table)

    def _build_sentence_tab(self):
        layout = QVBoxLayout(self.sentence_tab)
        btn = QPushButton("Run Sentence Statistics")
        btn.clicked.connect(self.run_sentence_stats)
        layout.addWidget(btn)
        self.sentence_output = QTextEdit()
        self.sentence_output.setReadOnly(True)
        layout.addWidget(self.sentence_output)


    def _build_sentence_builder_tab(self):
        layout = QVBoxLayout(self.sentence_builder_tab)
        intro = QLabel(
            "Create a sentence from corpus words. The export card colors each word by absolute usage count in the active scope."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.sentence_builder_input = SentenceInputEdit()
        self.sentence_builder_input.setPlaceholderText("Example: Jake said the ship would leave soon.")
        self.sentence_builder_input.setMaximumHeight(130)
        layout.addWidget(self.sentence_builder_input)
        controls = QHBoxLayout()
        self.sentence_builder_source = QComboBox()
        self.sentence_builder_source.addItem("All words in active scope", "all_words")
        self.sentence_builder_source.addItem("Current analysis filters", "current_filters")
        self.sentence_builder_token_mode = QComboBox()
        self.sentence_builder_token_mode.addItem("Normalize words", "normalize_words")
        self.sentence_builder_token_mode.addItem("Preserve punctuation with word", "preserve_punctuation")
        self.sentence_builder_token_mode.addItem("Split punctuation", "split_punctuation")
        self.sentence_builder_auto = QCheckBox("Auto-analyze while typing")
        self.sentence_builder_auto.setChecked(False)
        self.sentence_builder_auto_timer = QTimer(self)
        self.sentence_builder_auto_timer.setSingleShot(True)
        self.sentence_builder_auto_timer.setInterval(750)
        self.sentence_builder_auto_timer.timeout.connect(self.update_sentence_builder_stats)
        self.sentence_builder_scale = QComboBox()
        self.sentence_builder_scale.addItem("Linear absolute count", "linear_absolute")
        self.sentence_builder_scale.addItem("Log absolute count", "log_absolute")
        self.sentence_builder_scale_max = QComboBox()
        self.sentence_builder_scale_max.addItem("Highest word in sentence", "sentence_local_max")
        self.sentence_builder_scale_max.addItem("Highest word in active corpus", "corpus_max")
        self.sentence_builder_scale_max.addItem("Custom max", "custom_max")
        self.sentence_builder_style = QComboBox()
        self.sentence_builder_style.addItem("Colored text", "text")
        self.sentence_builder_style.addItem("Colored chips", "chips")
        self.sentence_builder_style.addItem("Colored underline", "underline")
        self.sentence_builder_style.addItem("Highlight", "highlight")
        btn_analyze = QPushButton("Analyze Sentence")
        btn_analyze.clicked.connect(self.update_sentence_builder_stats)
        btn_preview = QPushButton("Preview in Export Studio")
        btn_preview.clicked.connect(self.send_sentence_builder_to_export_studio)
        controls.addWidget(QLabel("Source:"))
        controls.addWidget(self.sentence_builder_source)
        controls.addWidget(QLabel("Token mode:"))
        controls.addWidget(self.sentence_builder_token_mode)
        controls.addWidget(QLabel("Scale:"))
        controls.addWidget(self.sentence_builder_scale)
        controls.addWidget(QLabel("Scale max:"))
        controls.addWidget(self.sentence_builder_scale_max)
        controls.addWidget(QLabel("Style:"))
        controls.addWidget(self.sentence_builder_style)
        controls.addWidget(self.sentence_builder_auto)
        controls.addStretch(1)
        controls.addWidget(btn_analyze)
        controls.addWidget(btn_preview)
        layout.addLayout(controls)
        self.sentence_builder_output = QTextEdit()
        self.sentence_builder_output.setReadOnly(True)
        layout.addWidget(self.sentence_builder_output, 1)
        self.sentence_builder_input.analyzeRequested.connect(self.update_sentence_builder_stats)
        self.sentence_builder_input.previewRequested.connect(self.send_sentence_builder_to_export_studio)
        self.sentence_builder_input.textChanged.connect(self.schedule_sentence_builder_auto_analyze)
        self.sentence_builder_source.currentIndexChanged.connect(self.update_sentence_builder_stats)
        self.sentence_builder_token_mode.currentIndexChanged.connect(self.update_sentence_builder_stats)
        self.sentence_builder_scale.currentIndexChanged.connect(self.update_sentence_builder_stats)
        self.sentence_builder_scale_max.currentIndexChanged.connect(self.update_sentence_builder_stats)

    def _build_docks(self):
        self.corpus_dock = QDockWidget("Corpus / PDFs", self)
        corpus_widget = QWidget()
        layout = QVBoxLayout(corpus_widget)
        self.pdf_list = QListWidget()
        self.pdf_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.pdf_list.itemChanged.connect(self._live_corpus_item_changed)
        self.pdf_list.itemSelectionChanged.connect(self.update_live_corpus_summary)
        layout.addWidget(self.pdf_list)
        self.live_corpus_label = QLabel("Live corpus: 0 / 0 PDFs active")
        self.live_corpus_label.setToolTip("Checked PDFs form the live corpus subset used by Live Corpus scope.")
        layout.addWidget(self.live_corpus_label)
        row = QHBoxLayout()
        btn_folder = QPushButton("Add Folder")
        btn_folder.clicked.connect(self.add_pdf_folder)
        btn_files = QPushButton("Add PDFs")
        btn_files.clicked.connect(self.add_pdf_files)
        btn_extract = QPushButton("Extract")
        btn_extract.clicked.connect(self.extract_listed_pdfs)
        row.addWidget(btn_folder)
        row.addWidget(btn_files)
        row.addWidget(btn_extract)
        layout.addLayout(row)
        live_row = QHBoxLayout()
        btn_live_all = QPushButton("All Live")
        btn_live_all.clicked.connect(self.set_all_documents_live)
        btn_live_none = QPushButton("Clear Live")
        btn_live_none.clicked.connect(self.clear_live_corpus)
        btn_live_selected = QPushButton("Checked = Selected Rows")
        btn_live_selected.clicked.connect(self.set_live_from_selected_rows)
        live_row.addWidget(btn_live_all)
        live_row.addWidget(btn_live_none)
        live_row.addWidget(btn_live_selected)
        layout.addLayout(live_row)
        self.corpus_dock.setWidget(corpus_widget)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.corpus_dock)

        self.scope_dock = QDockWidget("Scope Builder / Live Corpus", self)
        scope_widget = QWidget()
        form = QFormLayout(scope_widget)
        self.scope_mode = QComboBox()
        self.scope_mode.addItem("All PDFs", "all")
        self.scope_mode.addItem("Live corpus (checked PDFs)", "live")
        self.scope_mode.addItem("Selected rows only", "selected")
        self.scope_page_start = QSpinBox()
        self.scope_page_start.setRange(0, 999999)
        self.scope_page_end = QSpinBox()
        self.scope_page_end.setRange(0, 999999)
        self.scope_include = QLineEdit()
        self.scope_exclude = QLineEdit()
        self.scope_summary = QLabel("Scope: all PDFs")
        self.scope_summary.setWordWrap(True)
        form.addRow("Mode", self.scope_mode)
        form.addRow("Page start (0=any)", self.scope_page_start)
        form.addRow("Page end (0=any)", self.scope_page_end)
        form.addRow("Only pages containing", self.scope_include)
        form.addRow("Exclude pages containing", self.scope_exclude)
        form.addRow("Current scope", self.scope_summary)
        btn_apply_scope = QPushButton("Apply Scope / Run Word Count")
        btn_apply_scope.clicked.connect(self.run_global_word_count)
        form.addRow(btn_apply_scope)
        for widget in [self.scope_mode, self.scope_page_start, self.scope_page_end, self.scope_include, self.scope_exclude]:
            if hasattr(widget, "currentIndexChanged"):
                widget.currentIndexChanged.connect(self.update_live_corpus_summary)
            if hasattr(widget, "valueChanged"):
                widget.valueChanged.connect(self.update_live_corpus_summary)
            if hasattr(widget, "textChanged"):
                widget.textChanged.connect(self.update_live_corpus_summary)
        self.scope_include.returnPressed.connect(self.run_global_word_count)
        self.scope_exclude.returnPressed.connect(self.run_global_word_count)
        self.scope_dock.setWidget(scope_widget)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.scope_dock)

        self.filters_dock = QDockWidget("Filters", self)
        filters = QWidget()
        form = QFormLayout(filters)
        self.chk_lowercase = QCheckBox()
        self.chk_lowercase.setChecked(True)
        self.chk_remove_numbers = QCheckBox()
        self.chk_remove_punct = QCheckBox()
        self.chk_ignore_stopwords = QCheckBox()
        self.chk_ignore_stopwords.setChecked(True)
        self.min_word_length = QSpinBox()
        self.min_word_length.setRange(1, 100)
        self.min_word_length.setValue(1)
        self.max_word_length = QSpinBox()
        self.max_word_length.setRange(0, 100)
        self.max_word_length.setValue(0)
        self.custom_stopwords = QTextEdit()
        self.custom_stopwords.setPlaceholderText("One custom stopword per line")
        self.custom_stopwords.setMaximumHeight(120)
        form.addRow("Lowercase", self.chk_lowercase)
        form.addRow("Remove numbers", self.chk_remove_numbers)
        form.addRow("Remove punctuation", self.chk_remove_punct)
        form.addRow("Ignore stopwords", self.chk_ignore_stopwords)
        form.addRow("Min word length", self.min_word_length)
        form.addRow("Max word length (0=none)", self.max_word_length)
        form.addRow("Custom stopwords", self.custom_stopwords)
        btn_apply = QPushButton("Apply Filters/Re-tokenize")
        btn_apply.clicked.connect(self.apply_filters)
        form.addRow(btn_apply)
        self.filters_dock.setWidget(filters)
        self.addDockWidget(Qt.RightDockWidgetArea, self.filters_dock)

        self.analysis_dock = QDockWidget("Analysis Controls", self)
        controls = QWidget()
        form = QFormLayout(controls)
        self.top_n_spin = QSpinBox()
        self.top_n_spin.setRange(5, 10000)
        self.top_n_spin.setValue(100)
        self.chart_top_n_spin = QSpinBox()
        self.chart_top_n_spin.setRange(5, 200)
        self.chart_top_n_spin.setValue(25)
        form.addRow("Word table Top N", self.top_n_spin)
        form.addRow("Chart Top N", self.chart_top_n_spin)
        btn_run = QPushButton("Run Word Count")
        btn_run.clicked.connect(self.run_global_word_count)
        form.addRow(btn_run)
        self.analysis_dock.setWidget(controls)
        self.addDockWidget(Qt.RightDockWidgetArea, self.analysis_dock)

        self.export_dock = QDockWidget("Export Settings", self)
        export_widget = QWidget()
        layout = QVBoxLayout(export_widget)
        btn_csv = QPushButton("Export Global CSV/JSON")
        btn_csv.clicked.connect(self.export_global_word_count_dialog)
        btn_combined = QPushButton("Export Combined TXT")
        btn_combined.clicked.connect(self.export_combined_text_dialog)
        btn_perdoc = QPushButton("Export Per-Document TXT")
        btn_perdoc.clicked.connect(self.export_per_document_text_dialog)
        btn_bundle = QPushButton("Export Bundle ZIP")
        btn_bundle.clicked.connect(self.export_bundle_dialog)
        btn_studio = QPushButton("Open Export Studio")
        btn_studio.clicked.connect(lambda: self.tabs.setCurrentWidget(self.export_studio_tab))
        layout.addWidget(btn_studio)
        layout.addWidget(btn_csv)
        layout.addWidget(btn_combined)
        layout.addWidget(btn_perdoc)
        layout.addWidget(btn_bundle)
        layout.addStretch(1)
        self.export_dock.setWidget(export_widget)
        self.addDockWidget(Qt.RightDockWidgetArea, self.export_dock)

        self.logs_dock = QDockWidget("Logs / Diagnostics", self)
        self.logs = QTextEdit()
        self.logs.setReadOnly(True)
        self.logs_dock.setWidget(self.logs)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.logs_dock)

        self.context_dock = QDockWidget("Context Snippets", self)
        self.context_output = QTextEdit()
        self.context_output.setReadOnly(True)
        self.context_dock.setWidget(self.context_output)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.context_dock)

        self.tabifyDockWidget(self.logs_dock, self.context_dock)
        self.logs_dock.raise_()
        self._apply_dock_semantic_roles()
        self.menu_view.addSeparator()
        for dock in [self.corpus_dock, self.scope_dock, self.filters_dock, self.analysis_dock, self.export_dock, self.logs_dock, self.context_dock]:
            self.menu_view.addAction(dock.toggleViewAction())

    def _apply_tab_semantic_roles(self):
        if not hasattr(self, "semantic_tab_bar"):
            return
        for idx in range(self.tabs.count()):
            name = self.tabs.tabText(idx)
            role = role_for(name)
            self.semantic_tab_bar.set_tab_role(idx, role)
            self.tabs.setTabToolTip(idx, f"{name} — {role}")

    def _apply_dock_semantic_role(self, dock: QDockWidget, role: str):
        dock.setProperty("semantic_role", role)
        dock.setObjectName(f"dock_{role}_{abs(hash(dock.windowTitle()))}")
        accent = semantic_color(role)
        base = THEME_BASE["dark"]
        dock.setStyleSheet(
            f"QDockWidget#{dock.objectName()} {{ border-top: 3px solid {accent}; }}"
            f"QDockWidget#{dock.objectName()}::title {{ background: {base['panel']}; color: {base['text']}; padding-left: 8px; border-left: 4px solid {accent}; }}"
        )

    def _apply_dock_semantic_roles(self):
        for dock in [self.corpus_dock, self.scope_dock, self.filters_dock, self.analysis_dock, self.export_dock, self.logs_dock, self.context_dock]:
            self._apply_dock_semantic_role(dock, role_for(dock.windowTitle()))

    # ---------- settings/layout ----------
    def _restore_layout(self):
        geom = self.settings.value("geometry")
        state = self.settings.value("windowState")
        if isinstance(geom, QByteArray):
            self.restoreGeometry(geom)
        if isinstance(state, QByteArray):
            self.restoreState(state)

    def closeEvent(self, event):  # noqa: N802 Qt API
        self.settings.set_value("geometry", self.saveGeometry())
        self.settings.set_value("windowState", self.saveState())
        self.settings.sync()
        super().closeEvent(event)

    def restore_default_layout(self):
        for dock in [self.corpus_dock, self.scope_dock, self.filters_dock, self.analysis_dock, self.export_dock, self.logs_dock, self.context_dock]:
            dock.setVisible(True)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.corpus_dock)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.scope_dock)
        self.addDockWidget(Qt.RightDockWidgetArea, self.filters_dock)
        self.addDockWidget(Qt.RightDockWidgetArea, self.analysis_dock)
        self.addDockWidget(Qt.RightDockWidgetArea, self.export_dock)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.logs_dock)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.context_dock)
        self.tabifyDockWidget(self.logs_dock, self.context_dock)
        self._apply_dock_semantic_roles()
        self.log("Default layout restored.")

    # ---------- helpers ----------
    def log(self, message: str):
        self.logs.append(message)
        self.status_label.setText(message)
        QApplication.processEvents()

    def show_error(self, title: str, exc: Exception | str):
        message = str(exc)
        self.log(f"ERROR: {title}: {message}")
        QMessageBox.critical(self, title, message)

    def current_cleaner_settings(self) -> CleanerSettings:
        custom = set(self.custom_stopwords.toPlainText().split())
        return CleanerSettings(
            lowercase=self.chk_lowercase.isChecked(),
            remove_numbers=self.chk_remove_numbers.isChecked(),
            remove_punctuation=self.chk_remove_punct.isChecked(),
            min_word_length=self.min_word_length.value(),
            max_word_length=self.max_word_length.value(),
            ignore_stopwords=self.chk_ignore_stopwords.isChecked(),
            custom_stopwords=custom,
        )

    def current_scope(self) -> ScopeSettings:
        selected_ids = []
        for item in self.pdf_list.selectedItems():
            doc_id = item.data(Qt.UserRole)
            if doc_id:
                selected_ids.append(doc_id)
        mode = self.scope_mode.currentData() or self.scope_mode.currentText() or "all"
        return ScopeSettings(
            mode=str(mode),
            selected_document_ids=selected_ids,
            live_document_ids=self.live_document_ids(),
            page_start=self.scope_page_start.value(),
            page_end=self.scope_page_end.value(),
            include_term=self.scope_include.text().strip(),
            exclude_term=self.scope_exclude.text().strip(),
        )

    def live_document_ids(self) -> List[str]:
        ids: List[str] = []
        for i in range(self.pdf_list.count()):
            item = self.pdf_list.item(i)
            if item and item.checkState() == Qt.Checked:
                doc_id = item.data(Qt.UserRole)
                if doc_id:
                    ids.append(doc_id)
        return ids

    def _live_corpus_item_changed(self, item=None):
        # Persist the checked subset as the project-level live corpus.
        self.project.live_document_ids = self.live_document_ids()
        self.project.live_corpus_initialized = True
        self.update_live_corpus_summary()

    def set_all_documents_live(self):
        self.pdf_list.blockSignals(True)
        for i in range(self.pdf_list.count()):
            self.pdf_list.item(i).setCheckState(Qt.Checked)
        self.pdf_list.blockSignals(False)
        self.project.live_document_ids = self.live_document_ids()
        self.project.live_corpus_initialized = True
        self.update_live_corpus_summary()

    def clear_live_corpus(self):
        self.pdf_list.blockSignals(True)
        for i in range(self.pdf_list.count()):
            self.pdf_list.item(i).setCheckState(Qt.Unchecked)
        self.pdf_list.blockSignals(False)
        self.project.live_document_ids = []
        self.project.live_corpus_initialized = True
        self.update_live_corpus_summary()

    def set_live_from_selected_rows(self):
        selected = {item.data(Qt.UserRole) for item in self.pdf_list.selectedItems()}
        self.pdf_list.blockSignals(True)
        for i in range(self.pdf_list.count()):
            item = self.pdf_list.item(i)
            item.setCheckState(Qt.Checked if item.data(Qt.UserRole) in selected else Qt.Unchecked)
        self.pdf_list.blockSignals(False)
        self.project.live_document_ids = self.live_document_ids()
        self.project.live_corpus_initialized = True
        self.update_live_corpus_summary()

    def update_live_corpus_summary(self):
        total = self.pdf_list.count() if hasattr(self, "pdf_list") else 0
        active = len(self.live_document_ids()) if hasattr(self, "pdf_list") else 0
        if hasattr(self, "live_corpus_label"):
            self.live_corpus_label.setText(f"Live corpus: {active} / {total} PDFs active")
        if hasattr(self, "scope_summary"):
            mode = self.scope_mode.currentData() if hasattr(self, "scope_mode") else "all"
            if mode == "live":
                self.scope_summary.setText(f"Scope: live corpus ({active} checked PDFs)")
            elif mode == "selected":
                self.scope_summary.setText(f"Scope: selected rows ({len(self.pdf_list.selectedItems())} highlighted PDFs)")
            else:
                self.scope_summary.setText(f"Scope: all PDFs ({total} PDFs)")

    def apply_scope_to_ui(self, scope: ScopeSettings):
        target = getattr(scope, "mode", "all") or "all"
        for i in range(self.scope_mode.count()):
            if self.scope_mode.itemData(i) == target:
                self.scope_mode.setCurrentIndex(i)
                break
        self.scope_page_start.setValue(getattr(scope, "page_start", 0) or 0)
        self.scope_page_end.setValue(getattr(scope, "page_end", 0) or 0)
        self.scope_include.setText(getattr(scope, "include_term", "") or "")
        self.scope_exclude.setText(getattr(scope, "exclude_term", "") or "")
        live_ids = list(getattr(scope, "live_document_ids", []) or self.project.live_document_ids or [])
        if live_ids:
            self.project.live_document_ids = live_ids
            self.project.live_corpus_initialized = True
        self.refresh_pdf_list()
        self.update_live_corpus_summary()

    def refresh_all(self):
        self.refresh_pdf_list()
        self.refresh_dashboard()

    def refresh_pdf_list(self):
        self.pdf_list.blockSignals(True)
        self.pdf_list.clear()
        docs = self.corpus.document_list()
        if not self.project.live_corpus_initialized:
            live_ids = {doc.document_id for doc in docs}
        else:
            live_ids = set(self.project.live_document_ids)
        for doc in docs:
            label = f"{doc.title} | {doc.extraction_status} | pages={doc.page_count} | words={doc.word_count}"
            if doc.suspected_scanned_pdf:
                label += " | likely scanned"
            item = QListWidgetItem(label)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if doc.document_id in live_ids else Qt.Unchecked)
            item.setData(Qt.UserRole, doc.document_id)
            self.pdf_list.addItem(item)
        self.pdf_list.blockSignals(False)
        if not self.project.live_corpus_initialized and docs:
            self.project.live_document_ids = [doc.document_id for doc in docs]
        self.update_live_corpus_summary()

    def refresh_dashboard(self):
        docs = self.corpus.document_list()
        text = ["<h1>PDF Corpus Analysis Workstation</h1>"]
        text.append(f"<p><b>Documents:</b> {len(docs)}</p>")
        text.append(f"<p><b>Total pages:</b> {sum(d.page_count for d in docs)}</p>")
        text.append(f"<p><b>Total words:</b> {self.corpus.total_words()}</p>")
        text.append(f"<p><b>Total sentences:</b> {self.corpus.total_sentences()}</p>")
        text.append("<h2>Loaded Documents</h2><ul>")
        for doc in docs:
            warn = " ⚠ likely scanned" if doc.suspected_scanned_pdf else ""
            text.append(f"<li>{html.escape(doc.title)} — {doc.word_count} words{warn}</li>")
        text.append("</ul>")
        self.dashboard.setHtml("\n".join(text))
        self.status_label.setText(f"Documents={len(docs)} Words={self.corpus.total_words()}")

    # ---------- import/extraction ----------
    def add_pdf_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select PDF Folder")
        if not folder:
            return
        pdfs = find_pdfs([folder])
        if not pdfs:
            QMessageBox.information(self, "No PDFs", "No PDF files were found in that folder.")
            return
        self._extract_paths(pdfs)

    def add_pdf_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Select PDF Files", "", "PDF files (*.pdf)")
        if files:
            self._extract_paths(files)

    def extract_listed_pdfs(self):
        paths = [doc.path for doc in self.corpus.document_list()]
        if not paths:
            QMessageBox.information(self, "No PDFs", "Add PDFs first.")
            return
        self._extract_paths(paths)

    def _extract_paths(self, paths):
        try:
            settings = self.current_cleaner_settings()
            for idx, path in enumerate(paths, start=1):
                self.log(f"Extracting [{idx}/{len(paths)}] {Path(path).name}")
                doc = extract_pdf(path, settings, self.log)
                self.corpus.add_document(doc)
                if doc.errors:
                    self.log(f"Extraction errors for {doc.title}: {'; '.join(doc.errors)}")
            self.corpus.cleaner_settings = settings
            self.refresh_all()
            self.run_global_word_count()
        except Exception as exc:
            self.show_error("Extraction Error", exc)

    def apply_filters(self):
        try:
            settings = self.current_cleaner_settings()
            self.corpus.rebuild_tokens(settings)
            self.refresh_all()
            self.run_global_word_count()
            self.log("Filters applied and corpus re-tokenized.")
        except Exception as exc:
            self.show_error("Filter Error", exc)

    # ---------- global word count ----------
    def run_global_word_count(self):
        try:
            scope = self.current_scope()
            self.current_result = global_word_count(self.corpus, scope, top_n=self.top_n_spin.value())
            self.project.scope = scope
            self.populate_word_table(self.current_result.rows)
            self.summary_total_words.setText(f"Total words: {self.current_result.total_words}")
            self.summary_unique_words.setText(f"Unique words: {self.current_result.unique_words}")
            top = self.current_result.rows[0] if self.current_result.rows else None
            self.summary_top_word.setText(f"Top word: {top.word} ({top.count})" if top else "Top word: —")
            chart_rows = self.current_result.rows[: self.chart_top_n_spin.value()]
            self.chart_widget.plot_bar([r.word for r in chart_rows], [r.count for r in chart_rows], "Top Words", "Count")
            self.tabs.setCurrentWidget(self.global_tab)
            self.log("Global word count updated.")
        except Exception as exc:
            self.show_error("Analysis Error", exc)

    def populate_word_table(self, rows):
        self.word_table.setRowCount(0)
        for row in rows:
            data = [
                row.rank,
                row.word,
                row.count,
                f"{row.per_1000_words:.3f}",
                f"{row.percent_of_corpus:.4f}",
                row.document_count,
                row.page_count,
                row.first_occurrence,
            ]
            r = self.word_table.rowCount()
            self.word_table.insertRow(r)
            for c, value in enumerate(data):
                item = QTableWidgetItem(str(value))
                if c in [0, 2, 5, 6]:
                    item.setData(Qt.UserRole, int(value) if str(value).isdigit() else value)
                self.word_table.setItem(r, c, item)

    def word_selection_changed(self):
        rows = sorted({idx.row() for idx in self.word_table.selectedIndexes()})
        if not rows:
            return
        word = self.word_table.item(rows[0], 1).text()
        snippets = context_snippets(self.corpus, word, self.current_scope(), max_snippets=50)
        html_parts = [f"<h2>Context for {html.escape(word)}</h2>"]
        for snip in snippets:
            html_parts.append(
                f"<p><b>{html.escape(snip['document'])}, page {snip['page']}:</b><br>{html.escape(snip['snippet'])}</p>"
            )
        self.context_output.setHtml("\n".join(html_parts) if snippets else f"No snippets found for {html.escape(word)}.")

    # ---------- comparison ----------
    def add_comparison_item(self):
        term = self.comparison_input.text().strip()
        if not term:
            return
        item = ComparisonItem(label=term, pattern=term, match_type=self.comparison_type.currentText())
        self.project.comparison_items.append(item)
        self.comparison_input.clear()
        self.refresh_comparison_items_table()

    def refresh_comparison_items_table(self):
        self.comparison_items_table.setRowCount(0)
        for item in self.project.comparison_items:
            r = self.comparison_items_table.rowCount()
            self.comparison_items_table.insertRow(r)
            vals = ["yes" if item.enabled else "no", item.label, item.pattern, item.match_type]
            for c, val in enumerate(vals):
                self.comparison_items_table.setItem(r, c, QTableWidgetItem(val))

    def sync_comparison_items_from_table(self) -> List[ComparisonItem]:
        items: List[ComparisonItem] = []
        for r in range(self.comparison_items_table.rowCount()):
            enabled_item = self.comparison_items_table.item(r, 0)
            label_item = self.comparison_items_table.item(r, 1)
            pattern_item = self.comparison_items_table.item(r, 2)
            type_item = self.comparison_items_table.item(r, 3)
            label = label_item.text().strip() if label_item else ""
            pattern = pattern_item.text().strip() if pattern_item else label
            mtype = type_item.text().strip() if type_item else "word"
            if not label and not pattern:
                continue
            enabled = True if not enabled_item else enabled_item.text().lower().startswith("y")
            items.append(ComparisonItem(label=label or pattern, pattern=pattern or label, match_type=mtype, enabled=enabled))
        self.project.comparison_items = items
        return items

    def delete_selected_comparison_items(self):
        self.sync_comparison_items_from_table()
        rows = sorted({idx.row() for idx in self.comparison_items_table.selectedIndexes()}, reverse=True)
        if not rows and self.comparison_items_table.currentRow() >= 0:
            rows = [self.comparison_items_table.currentRow()]
        if not rows:
            self.log("No comparison rows selected for deletion.")
            return
        for row in rows:
            if 0 <= row < len(self.project.comparison_items):
                del self.project.comparison_items[row]
        self.refresh_comparison_items_table()
        self.log(f"Deleted {len(rows)} comparison item(s).")

    def clear_comparison_items(self):
        self.project.comparison_items = []
        self.refresh_comparison_items_table()
        self.comparison_results_table.setRowCount(0)
        self.log("Comparison table cleared.")

    def show_comparison_context_menu(self, pos):
        menu = QMenu(self)
        act_delete = menu.addAction("Delete selected row(s)")
        act_disable = menu.addAction("Disable selected row(s)")
        act_enable = menu.addAction("Enable selected row(s)")
        menu.addSeparator()
        act_clear = menu.addAction("Clear all")
        chosen = menu.exec(self.comparison_items_table.viewport().mapToGlobal(pos))
        if chosen == act_delete:
            self.delete_selected_comparison_items()
        elif chosen == act_disable:
            self.set_selected_comparison_enabled(False)
        elif chosen == act_enable:
            self.set_selected_comparison_enabled(True)
        elif chosen == act_clear:
            self.clear_comparison_items()

    def set_selected_comparison_enabled(self, enabled: bool):
        rows = sorted({idx.row() for idx in self.comparison_items_table.selectedIndexes()})
        if not rows and self.comparison_items_table.currentRow() >= 0:
            rows = [self.comparison_items_table.currentRow()]
        for row in rows:
            item = self.comparison_items_table.item(row, 0)
            if item:
                item.setText("yes" if enabled else "no")
        self.sync_comparison_items_from_table()
        self.log(("Enabled" if enabled else "Disabled") + f" {len(rows)} comparison item(s).")

    def selected_words_to_comparison(self):
        rows = sorted({idx.row() for idx in self.word_table.selectedIndexes()})
        for r in rows:
            word = self.word_table.item(r, 1).text()
            self.project.comparison_items.append(ComparisonItem(label=word, pattern=word, match_type="word"))
        self.refresh_comparison_items_table()
        self.tabs.setCurrentWidget(self.comparison_tab)

    def run_comparison(self):
        try:
            # Pull edits from table back to model.
            self.sync_comparison_items_from_table()
            rows = run_comparison(self.corpus, self.project.comparison_items, self.current_scope())
            self.comparison_results_table.setRowCount(0)
            for row in rows:
                r = self.comparison_results_table.rowCount()
                self.comparison_results_table.insertRow(r)
                vals = [row.label, row.pattern, row.match_type, row.count, f"{row.per_1000_words:.3f}", row.document_count, row.page_count]
                for c, val in enumerate(vals):
                    self.comparison_results_table.setItem(r, c, QTableWidgetItem(str(val)))
            self.chart_widget.plot_bar([r.label for r in rows], [r.count for r in rows], "Comparison Counts", "Count")
            self.tabs.setCurrentWidget(self.comparison_tab)
            self.log("Comparison updated.")
        except Exception as exc:
            self.show_error("Comparison Error", exc)


    def send_comparison_to_export_studio(self):
        self.sync_comparison_items_from_table()
        terms = [item.pattern for item in self.project.comparison_items if item.enabled and item.pattern.strip()]
        if not terms:
            self.log("No comparison terms available to send to Export Studio.")
            return
        idx = self.export_artifact_type.findData("comparison_chart")
        if idx >= 0:
            self.export_artifact_type.setCurrentIndex(idx)
        self.export_terms.setText(", ".join(terms))
        self.export_title.setText("Comparison Chart")
        self.export_subtitle.setText("Current comparison terms · active corpus scope")
        self.tabs.setCurrentWidget(self.export_studio_tab)
        self.preview_export_artifact()
        self.log("Comparison terms sent to Export Studio.")

    def send_sentence_builder_to_export_studio(self):
        sentence = self.sentence_builder_input.toPlainText().strip()
        if not sentence:
            self.log("Sentence Builder has no sentence to send to Export Studio.")
            return
        idx = self.export_artifact_type.findData("sentence_frequency_card")
        if idx >= 0:
            self.export_artifact_type.setCurrentIndex(idx)
        self.export_sentence_text.setPlainText(sentence)
        source_idx = self.export_sentence_source.findData(self.sentence_builder_source.currentData())
        if source_idx >= 0:
            self.export_sentence_source.setCurrentIndex(source_idx)
        token_idx = self.export_sentence_token_mode.findData(self.sentence_builder_token_mode.currentData())
        if token_idx >= 0:
            self.export_sentence_token_mode.setCurrentIndex(token_idx)
        scale_idx = self.export_sentence_scale.findData(self.sentence_builder_scale.currentData())
        if scale_idx >= 0:
            self.export_sentence_scale.setCurrentIndex(scale_idx)
        scale_max_idx = self.export_sentence_scale_max.findData(self.sentence_builder_scale_max.currentData())
        if scale_max_idx >= 0:
            self.export_sentence_scale_max.setCurrentIndex(scale_max_idx)
        style_idx = self.export_sentence_word_style.findData(self.sentence_builder_style.currentData())
        if style_idx >= 0:
            self.export_sentence_word_style.setCurrentIndex(style_idx)
        self.export_title.setText("Sentence Frequency Card")
        self.export_subtitle.setText("Words colored by absolute frequency in the active corpus scope")
        self.tabs.setCurrentWidget(self.export_studio_tab)
        self.preview_export_artifact()
        self.log("Sentence sent to Export Studio.")

    def schedule_sentence_builder_auto_analyze(self):
        if getattr(self, "sentence_builder_auto", None) and self.sentence_builder_auto.isChecked():
            self.sentence_builder_auto_timer.start()

    def update_sentence_builder_stats(self):
        try:
            sentence = self.sentence_builder_input.toPlainText().strip()
            if not sentence:
                self.sentence_builder_output.setHtml("<p>Type a sentence, then click <b>Analyze Sentence</b> or press <b>Enter</b>.</p>")
                return
            from .core.analysis_engine import raw_token_counter
            from .core.tokenizer import tokenize_surface_tokens
            source = self.sentence_builder_source.currentData()
            token_mode = self.sentence_builder_token_mode.currentData()
            scope = self.current_scope()
            filtered_result = global_word_count(self.corpus, scope, top_n=100000)
            if source == "current_filters":
                word_counter = filtered_result.raw_counter
            else:
                word_counter = raw_token_counter(self.corpus, scope, token_mode="word_only", lowercase=True)
            surface_counter = raw_token_counter(self.corpus, scope, token_mode="word_trailing_punctuation", lowercase=True)
            punctuation_counter = raw_token_counter(self.corpus, scope, token_mode="punctuation_only", lowercase=False)
            ranks = {word: idx for idx, (word, _count) in enumerate(word_counter.most_common(), start=1)}
            surface_ranks = {word: idx for idx, (word, _count) in enumerate(surface_counter.most_common(), start=1)}
            punct_ranks = {word: idx for idx, (word, _count) in enumerate(punctuation_counter.most_common(), start=1)}
            if token_mode == "preserve_punctuation":
                display_tokens = tokenize_surface_tokens(sentence, mode="word_trailing_punctuation", lowercase=False)
            elif token_mode == "split_punctuation":
                display_tokens = tokenize_surface_tokens(sentence, mode="exact_surface_token", lowercase=False)
            else:
                display_tokens = tokenize_surface_tokens(sentence, mode="exact_surface_token", lowercase=False)
            rows = [
                "<h2>Sentence word frequencies</h2>",
                f"<p><b>Frequency source:</b> {html.escape(self.sentence_builder_source.currentText())}<br>",
                f"<b>Token mode:</b> {html.escape(self.sentence_builder_token_mode.currentText())}</p>",
                "<table border='1' cellspacing='0' cellpadding='4'><tr><th>Display</th><th>Lookup token</th><th>Type</th><th>Count</th><th>Rank</th></tr>",
            ]
            any_tokens = False
            for token in display_tokens:
                if not token.strip():
                    continue
                is_word = bool(__import__('re').match(r"[A-Za-z0-9]", token))
                is_punct = not is_word and bool(__import__('re').match(r"[^\w\s]", token))
                if is_word:
                    if token_mode == "preserve_punctuation":
                        lookup = token.lower()
                        count = int(surface_counter.get(lookup, 0))
                        rank = surface_ranks.get(lookup, "")
                        typ = "surface word"
                    else:
                        lookup = __import__('re').sub(r"[^A-Za-z0-9_\-']+$", "", token).lower()
                        count = int(word_counter.get(lookup, 0))
                        rank = ranks.get(lookup, "")
                        typ = "word"
                elif token_mode == "split_punctuation" and is_punct:
                    lookup = token
                    count = int(punctuation_counter.get(lookup, 0))
                    rank = punct_ranks.get(lookup, "")
                    typ = "punctuation"
                else:
                    lookup = ""
                    count = ""
                    rank = ""
                    typ = "punctuation/display"
                any_tokens = True
                rows.append(f"<tr><td>{html.escape(token)}</td><td>{html.escape(str(lookup))}</td><td>{html.escape(typ)}</td><td>{count if count == '' else f'{count:,}'}</td><td>{rank}</td></tr>")
            rows.append("</table>")
            if source == "all_words":
                rows.append("<p><i>All-words mode includes common stop words such as so, to, all, of, and you.</i></p>")
            if not any_tokens:
                self.sentence_builder_output.setHtml("<p>No word-like tokens found.</p>")
                return
            self.sentence_builder_output.setHtml("\n".join(rows))
        except Exception as exc:
            self.sentence_builder_output.setHtml(f"<p>Sentence Builder error: {html.escape(str(exc))}</p>")

    # ---------- discovery ----------
    def pick_random_word(self):
        term = random_word(self.corpus, self.current_scope(), self.discovery_mode.currentText())
        report = discovery_report_for_term(self.corpus, term, self.current_scope()) if term else {"term": "", "count": 0, "snippets": []}
        self.discovery_output.setHtml(self._discovery_html(report))

    def pick_random_sentence(self):
        sentence = random_sentence(self.corpus, self.current_scope())
        report = sentence_discovery_report(self.corpus, sentence, self.current_scope()) if sentence else {"sentence": "", "count": 0, "locations": []}
        self.discovery_output.setHtml(self._sentence_discovery_html(report, title="Random Sentence"))

    def pick_random_repeated_sentence(self):
        report = random_repeated_sentence_report(self.corpus, self.current_scope())
        self.discovery_output.setHtml(self._sentence_discovery_html(report, title="Random Repeated Sentence"))

    def pick_random_set(self):
        words = random_words(self.corpus, self.current_scope(), self.discovery_set_size.value(), self.discovery_mode.currentText())
        self.discovery_output.setHtml("<h2>Random Word Set</h2><ul>" + "".join(f"<li>{html.escape(w)}</li>" for w in words) + "</ul>")
        for w in words:
            self.project.comparison_items.append(ComparisonItem(label=w, pattern=w, match_type="word"))
        self.refresh_comparison_items_table()

    def _discovery_html(self, report):
        term = html.escape(str(report.get("term", "")))
        parts = [
            f"<h2>Discovery Term: {term}</h2>",
            "<ul>",
            f"<li><b>Count:</b> {report.get('count', 0)}</li>",
            f"<li><b>Rank:</b> {report.get('rank', '—')}</li>",
            f"<li><b>Rarity:</b> {html.escape(str(report.get('rarity', '—')))}</li>",
            f"<li><b>Per 1,000 words:</b> {float(report.get('per_1000_words', 0.0)):.3f}</li>",
            f"<li><b>Documents:</b> {report.get('document_count', 0)}</li>",
            f"<li><b>Pages:</b> {report.get('page_count', 0)}</li>",
            f"<li><b>First location:</b> {html.escape(str(report.get('first_location', '')))}</li>",
            f"<li><b>Most concentrated page:</b> {html.escape(str(report.get('most_concentrated_page', '')))}</li>",
            "</ul>",
            "<h3>Context and locations</h3>",
        ]
        for snip in report.get("snippets", [])[:25]:
            location = snip.get("location") or f"{snip.get('document', '')}, page {snip.get('page', '?')}, line {snip.get('line', '?')}"
            parts.append(f"<p><b>{html.escape(str(location))}</b><br>{html.escape(str(snip.get('snippet', '')))}</p>")
        return "\n".join(parts)

    def _sentence_discovery_html(self, report, title="Random Sentence"):
        sentence = report.get("sentence", "") or "No sentence available."
        locations = report.get("locations", []) or []
        parts = [
            f"<h2>{html.escape(title)}</h2>",
            f"<blockquote>{html.escape(str(sentence))}</blockquote>",
            "<ul>",
            f"<li><b>Repeat count:</b> {report.get('count', 0)}</li>",
            f"<li><b>Documents:</b> {report.get('document_count', 0)}</li>",
            f"<li><b>Pages:</b> {report.get('page_count', 0)}</li>",
            f"<li><b>First location:</b> {html.escape(str(report.get('first_location', '')))}</li>",
            f"<li><b>Last location:</b> {html.escape(str(report.get('last_location', '')))}</li>",
            f"<li><b>Word count:</b> {report.get('word_count', '')}</li>",
            "</ul>",
        ]
        if locations:
            parts.append("<h3>All known locations</h3>")
            for loc in locations[:75]:
                line = loc.get("start_line", loc.get("line", "?"))
                end = loc.get("end_line", line)
                line_text = f"line {line}" if line == end else f"lines {line}-{end}"
                doc = loc.get('document', loc.get('document_id', 'document'))
                parts.append(f"<p><b>{html.escape(str(doc))}, page {loc.get('page', '?')}, {line_text}</b></p>")
        elif title.lower().startswith("random repeated"):
            parts.append("<p>No repeated sentences were found in the current scope. Try a larger live corpus or use phrase discovery instead.</p>")
        return "\n".join(parts)

    # ---------- phrase/sentence ----------
    def run_phrase_count(self):
        rows = phrase_counts(self.corpus, self.current_scope(), self.ngram_n.value(), self.ngram_top_n.value())
        self.phrase_table.setRowCount(0)
        for row in rows:
            r = self.phrase_table.rowCount()
            self.phrase_table.insertRow(r)
            vals = [row["rank"], row["phrase"], row["count"], f"{row['per_1000_phrases']:.3f}"]
            for c, val in enumerate(vals):
                self.phrase_table.setItem(r, c, QTableWidgetItem(str(val)))
        self.log("Phrase counts updated.")

    def run_sentence_stats(self):
        stats = sentence_statistics(self.corpus, self.current_scope())
        parts = [f"<h2>Sentence Statistics</h2>", f"<p>Count: {stats.get('count', 0)}</p>", f"<p>Average words: {stats.get('average_words', 0):.2f}</p>", f"<p>Questions: {stats.get('questions', 0)}</p>", f"<p>Exclamations: {stats.get('exclamations', 0)}</p>"]
        parts.append("<h3>Longest Sentences</h3>")
        for row in stats.get("longest", [])[:10]:
            parts.append(f"<p><b>{html.escape(row['document'])}, page {row['page']}, {row['word_count']} words:</b><br>{html.escape(row['sentence'])}</p>")
        self.sentence_output.setHtml("\n".join(parts))
        self.log("Sentence statistics updated.")

    # ---------- project ----------
    def save_project(self):
        if self.current_project_path is None:
            return self.save_project_as()
        self.project.corpus = self.corpus
        self.project.scope = self.current_scope()
        self.project.live_document_ids = self.live_document_ids()
        self.project.live_corpus_initialized = True
        self.project.save(self.current_project_path)
        self.log(f"Project saved: {self.current_project_path}")

    def save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Project", "pdf_corpus_project.json", "JSON files (*.json)")
        if not path:
            return
        self.current_project_path = Path(path)
        self.save_project()

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Project", "", "JSON files (*.json)")
        if not path:
            return
        try:
            self.project = Project.load(path)
            self.corpus = self.project.corpus
            self.current_project_path = Path(path)
            self.refresh_all()
            self.apply_scope_to_ui(self.project.scope)
            self.refresh_comparison_items_table()
            self.run_global_word_count()
            self.log(f"Project loaded: {path}")
        except Exception as exc:
            self.show_error("Open Project Error", exc)

    # ---------- exports ----------
    def export_global_word_count_dialog(self):
        if not self.current_result:
            self.run_global_word_count()
        folder = QFileDialog.getExistingDirectory(self, "Select Export Folder", "exports")
        if not folder:
            return
        paths = export_word_count(self.current_result, folder)
        self.log(f"Exported word count: {paths}")

    def export_chart_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Chart PNG", "exports/chart.png", "PNG files (*.png)")
        if not path:
            return
        try:
            self.chart_widget.save_png(path)
            self.log(f"Chart exported: {path}")
        except Exception as exc:
            self.show_error("Chart Export Error", exc)

    def export_combined_text_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Combined TXT", "exports/combined_text.txt", "Text files (*.txt)")
        if path:
            export_combined_text(self.corpus, path)
            self.log(f"Combined text exported: {path}")

    def export_per_document_text_dialog(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Per-Document TXT Export Folder", "exports/extracted_text")
        if folder:
            paths = export_per_document_text(self.corpus, folder)
            self.log(f"Exported {len(paths)} text files to {folder}")

    def export_comparison_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Comparison CSV", "exports/comparison_results.csv", "CSV files (*.csv)")
        if not path:
            return
        rows = []
        for r in range(self.comparison_results_table.rowCount()):
            rows.append({
                "label": self.comparison_results_table.item(r, 0).text(),
                "pattern": self.comparison_results_table.item(r, 1).text(),
                "match_type": self.comparison_results_table.item(r, 2).text(),
                "count": self.comparison_results_table.item(r, 3).text(),
                "per_1000_words": self.comparison_results_table.item(r, 4).text(),
                "document_count": self.comparison_results_table.item(r, 5).text(),
                "page_count": self.comparison_results_table.item(r, 6).text(),
            })
        write_csv(path, rows)
        self.log(f"Comparison CSV exported: {path}")

    def export_bundle_dialog(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Bundle Output Folder", "exports")
        if not folder:
            return
        if not self.current_result:
            self.run_global_word_count()
        target = Path(folder) / "analysis_bundle"
        zip_path = export_analysis_bundle(self.corpus, self.current_result, target)
        self.log(f"Analysis bundle exported: {zip_path}")

    def write_diagnostics(self):
        try:
            from .core.diagnostics import write_diagnostic_report
            path = write_diagnostic_report("diagnostics")
            self.log(f"Diagnostic report written: {path}")
            QMessageBox.information(self, "Diagnostics", f"Wrote:\n{path}")
        except Exception as exc:
            self.show_error("Diagnostic Error", exc)
