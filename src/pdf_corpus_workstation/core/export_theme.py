from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict


@dataclass(frozen=True)
class ChartTheme:
    key: str
    label: str
    background: str
    card_background: str
    foreground: str
    muted: str
    accent: str
    accent_2: str
    accent_3: str
    grid: str
    edge: str

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULT_THEMES: Dict[str, ChartTheme] = {
    "light_technical": ChartTheme(
        "light_technical", "Light Technical", "#f7f7f8", "#ffffff", "#1f2937", "#6b7280", "#2563eb", "#059669", "#d97706", "#d1d5db", "#e5e7eb"
    ),
    "dark_technical": ChartTheme(
        "dark_technical", "Dark Technical", "#111827", "#1f2937", "#f9fafb", "#9ca3af", "#60a5fa", "#34d399", "#fbbf24", "#374151", "#374151"
    ),
    "midnight": ChartTheme(
        "midnight", "Midnight", "#050816", "#0f172a", "#e5e7eb", "#94a3b8", "#38bdf8", "#a78bfa", "#f472b6", "#1e293b", "#334155"
    ),
    "paper_report": ChartTheme(
        "paper_report", "Paper Report", "#f5efe6", "#fffaf0", "#2f2a24", "#6d6256", "#8b5e34", "#3f7d58", "#7c3aed", "#d6c9b8", "#e8dccb"
    ),
    "social_card": ChartTheme(
        "social_card", "Social Card", "#eef2ff", "#ffffff", "#111827", "#4b5563", "#7c3aed", "#2563eb", "#db2777", "#c7d2fe", "#ddd6fe"
    ),
    "presentation": ChartTheme(
        "presentation", "Presentation", "#ffffff", "#ffffff", "#111827", "#6b7280", "#0f766e", "#1d4ed8", "#be123c", "#e5e7eb", "#e5e7eb"
    ),
    "high_contrast": ChartTheme(
        "high_contrast", "High Contrast", "#000000", "#000000", "#ffffff", "#d1d5db", "#ffff00", "#00ffff", "#ff00ff", "#666666", "#ffffff"
    ),
}


def theme_labels() -> list[str]:
    return [t.label for t in DEFAULT_THEMES.values()]


def theme_by_label(label: str) -> ChartTheme:
    for theme in DEFAULT_THEMES.values():
        if theme.label == label:
            return theme
    return DEFAULT_THEMES["social_card"]


def theme_by_key(key: str) -> ChartTheme:
    return DEFAULT_THEMES.get(key, DEFAULT_THEMES["social_card"])
