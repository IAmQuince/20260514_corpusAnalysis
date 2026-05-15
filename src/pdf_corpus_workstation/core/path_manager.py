from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


@dataclass(frozen=True)
class AppPaths:
    root: Path
    exports: Path
    social_artifacts: Path
    reports: Path
    charts: Path
    data: Path
    bundles: Path
    sidecars: Path
    diagnostics: Path
    logs: Path

    def all_dirs(self) -> list[Path]:
        return [
            self.exports,
            self.social_artifacts,
            self.reports,
            self.charts,
            self.data,
            self.bundles,
            self.sidecars,
            self.diagnostics,
            self.logs,
        ]


def package_root(start: str | Path | None = None) -> Path:
    """Return the repository/package root without requiring installation metadata."""
    if start is None:
        start_path = Path(__file__).resolve()
    else:
        start_path = Path(start).resolve()
    for candidate in [start_path, *start_path.parents]:
        if (candidate / "src" / "pdf_corpus_workstation").exists() and (candidate / "RUN_ME.bat").exists():
            return candidate
    # Fallback from src/pdf_corpus_workstation/core/path_manager.py -> repo root.
    return Path(__file__).resolve().parents[3]


def app_paths(root: str | Path | None = None) -> AppPaths:
    base = package_root(root)
    exports = base / "exports"
    return AppPaths(
        root=base,
        exports=exports,
        social_artifacts=exports / "social_artifacts",
        reports=exports / "reports",
        charts=exports / "charts",
        data=exports / "data",
        bundles=exports / "bundles",
        sidecars=exports / "sidecars",
        diagnostics=base / "diagnostics",
        logs=base / "logs",
    )


def ensure_directory(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def ensure_app_dirs(root: str | Path | None = None) -> AppPaths:
    paths = app_paths(root)
    for p in paths.all_dirs():
        p.mkdir(parents=True, exist_ok=True)
    return paths


def default_export_dir(kind: str = "social_artifacts", root: str | Path | None = None) -> Path:
    paths = ensure_app_dirs(root)
    mapping = {
        "social": paths.social_artifacts,
        "social_artifacts": paths.social_artifacts,
        "reports": paths.reports,
        "charts": paths.charts,
        "data": paths.data,
        "bundles": paths.bundles,
        "sidecars": paths.sidecars,
        "exports": paths.exports,
        "diagnostics": paths.diagnostics,
        "logs": paths.logs,
    }
    return mapping.get(kind, paths.social_artifacts)


def safe_filename(text: str, fallback: str = "artifact", max_len: int = 80) -> str:
    name = SAFE_NAME_RE.sub("_", (text or fallback).strip()).strip("._")
    if not name:
        name = fallback
    return name[:max_len]


def timestamped_basename(prefix: str = "artifact") -> str:
    return f"{safe_filename(prefix)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def next_available_path(path: str | Path) -> Path:
    p = Path(path)
    if not p.exists():
        return p
    stem = p.stem
    suffix = p.suffix
    parent = p.parent
    for idx in range(1, 10000):
        candidate = parent / f"{stem}_{idx:03d}{suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not find available filename for {p}")


def write_permission_check(path: str | Path) -> tuple[bool, str]:
    folder = ensure_directory(path)
    test_path = folder / ".pcw_write_test.tmp"
    try:
        test_path.write_text("ok", encoding="utf-8")
        test_path.unlink(missing_ok=True)
        return True, f"write permission confirmed: {folder}"
    except Exception as exc:  # pragma: no cover - platform/permission dependent
        return False, f"write permission failed for {folder}: {exc}"
