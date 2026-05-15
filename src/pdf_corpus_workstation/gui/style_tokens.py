from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

SEMANTIC_COLORS: Dict[str, str] = {
    "overview": "#64748B",
    "corpus": "#3B82F6",
    "filters": "#8B5CF6",
    "analysis": "#22C55E",
    "comparison": "#16A34A",
    "discovery": "#F59E0B",
    "export": "#14B8A6",
    "diagnostics": "#F97316",
    "warning": "#F97316",
    "error": "#EF4444",
    "success": "#22C55E",
    "neutral": "#6B7280",
}

SPACING = {"xs": 4, "sm": 8, "md": 12, "lg": 18, "xl": 24, "xxl": 36}
FONT_SIZES = {"caption": 10, "body": 12, "section": 14, "title": 18, "hero": 30}

THEME_BASE = {
    "dark": {
        "window": "#111827",
        "panel": "#1F2937",
        "panel_alt": "#273244",
        "text": "#F9FAFB",
        "muted": "#9CA3AF",
        "border": "#374151",
        "input": "#111827",
    },
    "light": {
        "window": "#F8FAFC",
        "panel": "#FFFFFF",
        "panel_alt": "#F1F5F9",
        "text": "#111827",
        "muted": "#64748B",
        "border": "#CBD5E1",
        "input": "#FFFFFF",
    },
}


def semantic_color(role: str) -> str:
    return SEMANTIC_COLORS.get(role, SEMANTIC_COLORS["neutral"])


def spacing(name: str) -> int:
    return SPACING.get(name, SPACING["md"])


def font_size(name: str) -> int:
    return FONT_SIZES.get(name, FONT_SIZES["body"])
