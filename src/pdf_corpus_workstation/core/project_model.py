from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List

from .analysis_engine import ScopeSettings
from .comparison_engine import ComparisonItem
from .corpus_model import Corpus


@dataclass
class Project:
    package_id: str = "20260514_03_pdf-corpus-analysis-workstation_context-style-export-refinement"
    corpus: Corpus = field(default_factory=Corpus)
    scope: ScopeSettings = field(default_factory=ScopeSettings)
    comparison_items: List[ComparisonItem] = field(default_factory=list)
    live_document_ids: List[str] = field(default_factory=list)
    live_corpus_initialized: bool = False
    last_export_folder: str = "exports"
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "package_id": self.package_id,
            "corpus": self.corpus.to_dict(),
            "scope": self.scope.to_dict(),
            "comparison_items": [item.to_dict() for item in self.comparison_items],
            "live_document_ids": list(self.live_document_ids),
            "live_corpus_initialized": bool(self.live_corpus_initialized),
            "last_export_folder": self.last_export_folder,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Project":
        project = cls()
        project.package_id = data.get("package_id", project.package_id)
        project.corpus = Corpus.from_dict(data.get("corpus", {}))
        project.scope = ScopeSettings.from_dict(data.get("scope", {}))
        project.comparison_items = [ComparisonItem.from_dict(x) for x in data.get("comparison_items", [])]
        project.live_document_ids = list(data.get("live_document_ids", []))
        project.live_corpus_initialized = bool(data.get("live_corpus_initialized", False))
        project.last_export_folder = data.get("last_export_folder", "exports")
        project.notes = data.get("notes", "")
        return project

    def save(self, path: str | Path) -> Path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return p

    @classmethod
    def load(cls, path: str | Path) -> "Project":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)
