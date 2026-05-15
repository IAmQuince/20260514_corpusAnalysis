from __future__ import annotations

from .style_tokens import THEME_BASE, semantic_color, spacing, font_size


class StyleManager:
    """Centralized Qt stylesheet builder for semantic roles and shared sizing."""

    def __init__(self, mode: str = "dark") -> None:
        self.mode = mode if mode in THEME_BASE else "dark"

    @property
    def base(self) -> dict:
        return THEME_BASE[self.mode]

    def color(self, role: str) -> str:
        return semantic_color(role)

    def spacing(self, name: str) -> int:
        return spacing(name)

    def font_size(self, name: str) -> int:
        return font_size(name)

    def application_stylesheet(self) -> str:
        b = self.base
        return f"""
        QMainWindow, QWidget {{ background: {b['window']}; color: {b['text']}; font-size: {font_size('body')}px; }}
        QMenuBar, QMenu {{ background: {b['panel']}; color: {b['text']}; }}
        QMenuBar::item:selected, QMenu::item:selected {{ background: {b['panel_alt']}; }}
        QTabWidget::pane {{ border: 1px solid {b['border']}; }}
        QTabBar::tab {{ background: {b['panel']}; color: {b['text']}; padding: 7px 12px; border: 1px solid {b['border']}; }}
        QTabBar::tab:selected {{ background: {b['panel_alt']}; border-bottom: 3px solid {semantic_color('analysis')}; }}
        QDockWidget {{ titlebar-close-icon: none; titlebar-normal-icon: none; }}
        QGroupBox {{ border: 1px solid {b['border']}; border-radius: 6px; margin-top: 10px; padding: 8px; font-weight: bold; }}
        QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}
        QPushButton {{ background: {b['panel_alt']}; color: {b['text']}; border: 1px solid {b['border']}; border-radius: 5px; padding: 6px 10px; }}
        QPushButton:hover {{ border-color: {semantic_color('export')}; }}
        QLineEdit, QTextEdit, QSpinBox, QComboBox, QTableWidget, QListWidget {{ background: {b['input']}; color: {b['text']}; border: 1px solid {b['border']}; border-radius: 4px; selection-background-color: {semantic_color('analysis')}; }}
        QHeaderView::section {{ background: {b['panel_alt']}; color: {b['text']}; border: 1px solid {b['border']}; padding: 5px; }}
        QCheckBox::indicator:checked {{ background: {semantic_color('success')}; border: 1px solid {semantic_color('success')}; }}
        """

    def groupbox_role_stylesheet(self, role: str) -> str:
        c = semantic_color(role)
        b = self.base
        return f"QGroupBox {{ border-left: 5px solid {c}; background: {b['panel']}; }}"
