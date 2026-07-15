"""Heuristics for deciding which files stay as text and which become images."""

from dataclasses import dataclass
from pathlib import Path

SUPPORTED_SUFFIXES = {
    ".c",
    ".cpp",
    ".cs",
    ".go",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".md",
    ".py",
    ".rs",
    ".ts",
    ".tsx",
}


@dataclass(frozen=True)
class FileRelevance:
    """A scored file with the chosen context treatment."""

    path: Path
    score: float
    treatment: str


def discover_source_files(repo_root: Path) -> list[Path]:
    """Find source-like files while skipping common generated and dependency directories."""
    ignored_dirs = {
        ".codexlens",
        ".git",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
    }
    files: list[Path] = []
    for path in repo_root.rglob("*"):
        if any(part in ignored_dirs for part in path.parts):
            continue
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            files.append(path)
    return sorted(files)


def classify_files(
    repo_root: Path,
    active_paths: tuple[Path, ...],
    max_background_files: int = 32,
) -> list[FileRelevance]:
    """Classify files as active text or compressed background reference."""
    active = {path.resolve() for path in active_paths}
    candidates = discover_source_files(repo_root)
    scored: list[FileRelevance] = []

    for path in candidates:
        resolved = path.resolve()
        if resolved in active:
            scored.append(FileRelevance(path=path, score=1.0, treatment="text"))
            continue

        name_bonus = 0.2 if path.name in {"README.md", "pyproject.toml"} else 0.0
        depth_penalty = min(len(path.relative_to(repo_root).parts) * 0.03, 0.3)
        score = max(0.1, 0.6 + name_bonus - depth_penalty)
        scored.append(FileRelevance(path=path, score=score, treatment="image"))

    active_items = [item for item in scored if item.treatment == "text"]
    background_items = sorted(
        (item for item in scored if item.treatment == "image"),
        key=lambda item: (-item.score, str(item.path)),
    )[:max_background_files]
    return sorted(active_items + background_items, key=lambda item: str(item.path))
