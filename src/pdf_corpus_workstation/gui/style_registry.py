from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Iterable

from .style_tokens import SEMANTIC_COLORS


@dataclass(frozen=True)
class StyleRoleRecord:
    name: str
    role: str
    kind: str
    description: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULT_STYLE_REGISTRY: Dict[str, StyleRoleRecord] = {
    "Dashboard": StyleRoleRecord("Dashboard", "overview", "tab", "Summary and project status."),
    "Corpus / PDFs": StyleRoleRecord("Corpus / PDFs", "corpus", "dock", "Source document loading and status."),
    "Scope Builder / Live Corpus": StyleRoleRecord("Scope Builder / Live Corpus", "corpus", "dock", "Document/page/live subset selection."),
    "Filters": StyleRoleRecord("Filters", "filters", "dock", "Text cleaning and tokenization."),
    "Analysis Controls": StyleRoleRecord("Analysis Controls", "analysis", "dock", "Word count and chart controls."),
    "Global Word Count": StyleRoleRecord("Global Word Count", "analysis", "tab", "Ranked word-count explorer."),
    "Comparison Lab": StyleRoleRecord("Comparison Lab", "comparison", "tab", "Word/phrase/regex comparisons."),
    "Discovery Lab": StyleRoleRecord("Discovery Lab", "discovery", "tab", "Random and repeated text exploration."),
    "Phrase Explorer": StyleRoleRecord("Phrase Explorer", "analysis", "tab", "N-gram and phrase analysis."),
    "Sentence Explorer": StyleRoleRecord("Sentence Explorer", "analysis", "tab", "Sentence statistics and repeated sentences."),
    "Sentence Builder": StyleRoleRecord("Sentence Builder", "export", "tab", "Build social-card sentences colored by corpus word frequency."),
    "Chart Studio": StyleRoleRecord("Chart Studio", "analysis", "tab", "Interactive chart view."),
    "Export Studio": StyleRoleRecord("Export Studio", "export", "tab", "Social-media-ready artifact builder."),
    "Export Settings": StyleRoleRecord("Export Settings", "export", "dock", "Export shortcuts."),
    "Logs / Diagnostics": StyleRoleRecord("Logs / Diagnostics", "diagnostics", "dock", "Runtime messages and diagnostics."),
    "Context Snippets": StyleRoleRecord("Context Snippets", "analysis", "dock", "Source locations and context."),
}


def role_for(name: str, default: str = "neutral") -> str:
    rec = DEFAULT_STYLE_REGISTRY.get(name)
    return rec.role if rec else default


def validate_registry(required_names: Iterable[str] | None = None) -> list[str]:
    warnings: list[str] = []
    for rec in DEFAULT_STYLE_REGISTRY.values():
        if rec.role not in SEMANTIC_COLORS:
            warnings.append(f"Unknown semantic role '{rec.role}' for {rec.name}")
    for name in required_names or []:
        if name not in DEFAULT_STYLE_REGISTRY:
            warnings.append(f"Missing style role registration for {name}")
    return warnings
