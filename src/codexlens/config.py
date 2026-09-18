"""Configuration objects for CodexLens."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class CodexLensConfig:
    """Runtime settings for selecting and rendering repository context."""

    repo_root: Path
    active_paths: tuple[Path, ...] = field(default_factory=tuple)
    compression: int = 4
    max_background_files: int = 32
    image_width: int = 2240
    image_height: int = 2240
    font_size: int = 24
    output_dir: Path = Path(".codexlens/images")

    def normalized(self) -> "CodexLensConfig":
        """Return a copy with paths made absolute and compression clamped to supported values."""
        repo_root = self.repo_root.expanduser().resolve()
        compression = min(max(self.compression, 1), 8)
        active_paths = tuple(
            (repo_root / path).resolve() if not path.is_absolute() else path.resolve()
            for path in self.active_paths
        )
        output_dir = (
            self.output_dir if self.output_dir.is_absolute() else repo_root / self.output_dir
        )
        return CodexLensConfig(
            repo_root=repo_root,
            active_paths=active_paths,
            compression=compression,
            max_background_files=self.max_background_files,
            image_width=self.image_width,
            image_height=self.image_height,
            font_size=self.font_size,
            output_dir=output_dir,
        )
