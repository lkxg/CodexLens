"""Manifest serialization for CodexLens context bundles."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from codexlens.budget import BudgetEstimate
from codexlens.relevance import FileRelevance
from codexlens.renderer import RenderedImage

MANIFEST_SCHEMA_VERSION = "1.1"


@dataclass(frozen=True)
class Manifest:
    """Serializable description of a CodexLens context bundle."""

    schema_version: str
    generated_at: str
    repo_root: Path
    compression: int
    files: list[FileRelevance]
    rendered_images: list[RenderedImage]
    budget: BudgetEstimate

    def to_dict(self) -> dict[str, Any]:
        """Convert the manifest into JSON-serializable primitives."""
        files = [self._file_to_dict(item) for item in self.files]
        return {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at,
            "repo_root": str(self.repo_root),
            "compression": self.compression,
            "files": files,
            "active_files": [item for item in files if item["treatment"] == "text"],
            "background_files": [item for item in files if item["treatment"] == "image"],
            "images": [
                {
                    "source_path": str(image.source_path.relative_to(self.repo_root)),
                    "image_path": str(image.image_path.relative_to(self.repo_root)),
                    "compression": image.compression,
                    "width": image.width,
                    "height": image.height,
                    "page": image.page,
                }
                for image in self.rendered_images
            ],
            "budget": {
                "text_tokens": self.budget.text_tokens,
                "image_tokens": self.budget.image_tokens,
                "saved_tokens": self.budget.saved_tokens,
                "savings_ratio": self.budget.savings_ratio,
            },
        }

    def _file_to_dict(self, item: FileRelevance) -> dict[str, Any]:
        return {
            "path": str(item.path.relative_to(self.repo_root)),
            "score": item.score,
            "treatment": item.treatment,
        }

    def write(self, path: Path) -> Path:
        """Write the manifest as pretty JSON and return the destination path."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8")
        return path


def build_manifest(
    repo_root: Path,
    compression: int,
    files: list[FileRelevance],
    rendered_images: list[RenderedImage],
    budget: BudgetEstimate,
) -> Manifest:
    """Create a manifest for the current context bundle."""
    return Manifest(
        schema_version=MANIFEST_SCHEMA_VERSION,
        generated_at=datetime.now(UTC).isoformat(),
        repo_root=repo_root,
        compression=compression,
        files=files,
        rendered_images=rendered_images,
        budget=budget,
    )
