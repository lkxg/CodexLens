"""High-level CodexLens context building pipeline."""

from dataclasses import dataclass
from pathlib import Path

from codexlens.budget import BudgetEstimate, estimate_token_budget
from codexlens.config import CodexLensConfig
from codexlens.manifest import Manifest, build_manifest
from codexlens.relevance import FileRelevance, classify_files
from codexlens.renderer import RenderedImage, render_code_images


@dataclass(frozen=True)
class LensResult:
    """Result of building a mixed text-and-image context bundle."""

    files: list[FileRelevance]
    rendered_images: list[RenderedImage]
    budget: BudgetEstimate
    manifest: Manifest


def build_lens_context(config: CodexLensConfig, *, render_images: bool = True) -> LensResult:
    """Classify repository files, optionally render background files, and estimate savings."""
    normalized = config.normalized()
    classified = classify_files(
        normalized.repo_root,
        normalized.active_paths,
        normalized.max_background_files,
    )
    rendered: list[RenderedImage] = []
    text_payloads: list[str] = []
    image_payloads: list[str] = []

    for item in classified:
        text = Path(item.path).read_text(encoding="utf-8", errors="replace")
        if item.treatment == "text":
            text_payloads.append(text)
        else:
            image_payloads.append(text)
            if render_images:
                rendered.extend(
                    render_code_images(
                        item.path,
                        normalized.repo_root,
                        normalized.output_dir,
                        normalized.compression,
                        normalized.image_width,
                        normalized.image_height,
                        normalized.font_size,
                    )
                )

    budget = estimate_token_budget(text_payloads, image_payloads, normalized.compression)
    manifest = build_manifest(
        normalized.repo_root,
        normalized.compression,
        classified,
        rendered,
        budget,
    )
    return LensResult(files=classified, rendered_images=rendered, budget=budget, manifest=manifest)
