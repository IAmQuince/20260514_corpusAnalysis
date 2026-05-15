from __future__ import annotations

try:
    from PySide6.QtWidgets import QLabel, QFrame, QVBoxLayout, QTableWidget
except Exception:  # Allows diagnostics/imports without PySide6 installed.
    QLabel = object  # type: ignore
    QFrame = object  # type: ignore
    QVBoxLayout = object  # type: ignore
    QTableWidget = object  # type: ignore

from ..style_tokens import semantic_color


class SemanticPanel(QFrame):
    def __init__(self, title: str = "", role: str = "neutral", parent=None):
        super().__init__(parent)
        self.role = role
        self.title = title
        self.setObjectName(f"semantic_{role}_panel")
        self.setStyleSheet(f"QFrame#semantic_{role}_panel {{ border-left: 5px solid {semantic_color(role)}; }}")


class MetricCard(QFrame):
    def __init__(self, label: str = "", value: str = "", role: str = "analysis", parent=None):
        super().__init__(parent)
        self.role = role
        layout = QVBoxLayout(self)
        self.label_widget = QLabel(label)
        self.value_widget = QLabel(value)
        self.value_widget.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {semantic_color(role)};")
        layout.addWidget(self.label_widget)
        layout.addWidget(self.value_widget)


class StatusBadge(QLabel):
    def __init__(self, text: str = "", role: str = "neutral", parent=None):
        super().__init__(text, parent)
        self.role = role
        self.setStyleSheet(f"background: {semantic_color(role)}; color: white; border-radius: 8px; padding: 2px 7px; font-weight: bold;")


class SectionHeader(QLabel):
    def __init__(self, text: str = "", role: str = "neutral", parent=None):
        super().__init__(text, parent)
        self.role = role
        self.setStyleSheet(f"font-size: 15px; font-weight: bold; border-bottom: 2px solid {semantic_color(role)}; padding-bottom: 3px;")


class EmptyState(QLabel):
    def __init__(self, text: str = "No data available.", role: str = "neutral", parent=None):
        super().__init__(text, parent)
        self.role = role
        self.setStyleSheet(f"color: {semantic_color(role)}; padding: 18px; font-style: italic;")


class ThemedTable(QTableWidget):
    def __init__(self, rows: int = 0, columns: int = 0, role: str = "analysis", parent=None):
        super().__init__(rows, columns, parent)
        self.role = role
