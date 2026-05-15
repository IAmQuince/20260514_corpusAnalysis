from __future__ import annotations

from pathlib import Path

from .analysis_engine import AnalysisResult, ScopeSettings
from .artifact_models import ArtifactExportResult, ArtifactSpec
from .artifact_renderer import export_carousel_pack, export_visual_artifact, render_artifact
from .corpus_model import Corpus


def export_social_artifact(
    corpus: Corpus,
    spec: ArtifactSpec,
    output_folder: str | Path,
    *,
    result: AnalysisResult | None = None,
    scope: ScopeSettings | None = None,
    filters: dict | None = None,
    basename: str | None = None,
) -> ArtifactExportResult:
    """Stable public wrapper for social-media-ready artifact export."""

    return export_visual_artifact(corpus, spec, output_folder, result=result, scope=scope, filters=filters, basename=basename)


def export_social_carousel(
    corpus: Corpus,
    output_folder: str | Path,
    *,
    base_spec: ArtifactSpec | None = None,
    result: AnalysisResult | None = None,
    scope: ScopeSettings | None = None,
    filters: dict | None = None,
) -> ArtifactExportResult:
    return export_carousel_pack(corpus, output_folder, base_spec=base_spec, result=result, scope=scope, filters=filters)
