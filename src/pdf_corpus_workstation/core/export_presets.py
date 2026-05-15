from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Iterable


@dataclass(frozen=True)
class ExportPreset:
    """Pixel-exact export canvas preset for shareable visual artifacts."""

    key: str
    label: str
    width_px: int
    height_px: int
    dpi: int = 144
    description: str = ""

    @property
    def aspect_ratio(self) -> float:
        return self.width_px / self.height_px if self.height_px else 1.0

    @property
    def figure_size_inches(self) -> tuple[float, float]:
        return (self.width_px / self.dpi, self.height_px / self.dpi)

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULT_EXPORT_PRESETS: Dict[str, ExportPreset] = {
    "square_social": ExportPreset(
        "square_social", "Square Social Post", 1080, 1080, 144, "General square social image."
    ),
    "portrait_social": ExportPreset(
        "portrait_social", "Portrait Social Post", 1080, 1350, 144, "Tall mobile-feed image."
    ),
    "story_vertical": ExportPreset(
        "story_vertical", "Story / Reel Vertical", 1080, 1920, 144, "Full-height vertical story/reel image."
    ),
    "widescreen": ExportPreset(
        "widescreen", "Widescreen / Slide", 1920, 1080, 144, "16:9 presentation or thumbnail."
    ),
    "linkedin_card": ExportPreset(
        "linkedin_card", "LinkedIn / Link Card", 1200, 627, 144, "Wide link-card style image."
    ),
    "x_wide": ExportPreset(
        "x_wide", "X / Wide Post", 1600, 900, 144, "16:9 wide social post."
    ),
}


def preset_labels() -> list[str]:
    return [p.label for p in DEFAULT_EXPORT_PRESETS.values()]


def preset_by_label(label: str) -> ExportPreset:
    for preset in DEFAULT_EXPORT_PRESETS.values():
        if preset.label == label:
            return preset
    return DEFAULT_EXPORT_PRESETS["square_social"]


def preset_by_key(key: str) -> ExportPreset:
    return DEFAULT_EXPORT_PRESETS.get(key, DEFAULT_EXPORT_PRESETS["square_social"])


def validate_pixel_dimensions(path: str, expected_width: int, expected_height: int) -> tuple[bool, str]:
    """Validate output dimensions using Pillow if available; otherwise report skipped."""
    try:
        from PIL import Image  # type: ignore
    except Exception:
        return True, "Pillow not installed; pixel validation skipped."
    try:
        with Image.open(path) as img:
            width, height = img.size
        ok = width == expected_width and height == expected_height
        return ok, f"actual={width}x{height} expected={expected_width}x{expected_height}"
    except Exception as exc:
        return False, f"Could not validate image dimensions: {exc}"
