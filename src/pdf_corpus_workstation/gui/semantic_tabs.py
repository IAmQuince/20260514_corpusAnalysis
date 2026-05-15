from __future__ import annotations

try:
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QColor, QPainter
    from PySide6.QtWidgets import QTabBar
except Exception:  # pragma: no cover - importable without Qt for non-GUI tooling
    QTabBar = object  # type: ignore
    QColor = object  # type: ignore
    QPainter = object  # type: ignore
    QRect = object  # type: ignore

from .style_tokens import semantic_color


class SemanticTabBar(QTabBar):
    """QTabBar with subtle per-tab semantic accent stripes.

    The normal Qt stylesheet controls the base dark/light theme.  This class
    overlays a thin colored cue so each workspace communicates its role without
    turning the interface into a saturated color block.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._roles: dict[int, str] = {}

    def set_tab_role(self, index: int, role: str) -> None:
        self._roles[index] = role
        self.update()

    def tab_role(self, index: int) -> str:
        return self._roles.get(index, "neutral")

    def paintEvent(self, event):  # noqa: N802 Qt API
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            for idx in range(self.count()):
                rect = self.tabRect(idx)
                if not rect.isValid():
                    continue
                role = self.tab_role(idx)
                color = QColor(semantic_color(role))
                selected = idx == self.currentIndex()
                color.setAlpha(235 if selected else 120)
                stripe_h = 4 if selected else 2
                top_rect = QRect(rect.left() + 5, rect.top() + 1, max(0, rect.width() - 10), stripe_h)
                painter.fillRect(top_rect, color)

                # A very faint left cue helps distinguish adjacent inactive tabs.
                faint = QColor(semantic_color(role))
                faint.setAlpha(42 if selected else 24)
                side_rect = QRect(rect.left() + 1, rect.top() + 4, 2, max(0, rect.height() - 8))
                painter.fillRect(side_rect, faint)
        finally:
            painter.end()
