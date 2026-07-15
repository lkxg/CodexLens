"""Command-line entry point for CodexLens."""

import argparse
import json
from pathlib import Path

from codexlens.config import CodexLensConfig
from codexlens.pipeline import LensResult, build_lens_context


def build_parser() -> argparse.ArgumentParser:
    """Create the CodexLens CLI parser."""
    parser = argparse.ArgumentParser(description="Build a compressed Codex context bundle.")
    parser.add_argument("repo", type=Path, help="Repository root to scan")
    parser.add_argument("--active", action="append", default=[], help="Path to keep as plain text")
    parser.add_argument(
        "--compression", type=int, default=4, help="Image compression ratio from 1 to 8"
    )
    parser.add_argument(
        "--max-background-files",
        type=int,
        default=32,
        help="Maximum number of background files to render or include in dry-run output",
    )
    parser.add_argument("--output-dir", type=Path, default=Path(".codexlens/images"))
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(".codexlens/manifest.json"),
        help="Manifest path to write, relative to the repository root by default",
    )
    parser.add_argument(
        "--json", action="store_true", help="Print the full manifest JSON to stdout"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Classify files and estimate budget without rendering images or writing a manifest",
    )
    return parser


def main() -> None:
    """Run the CLI and print a JSON summary."""
    args = build_parser().parse_args()
    repo_root = args.repo.expanduser().resolve()
    manifest_path = args.manifest if args.manifest.is_absolute() else repo_root / args.manifest
    config = CodexLensConfig(
        repo_root=repo_root,
        active_paths=tuple(Path(path) for path in args.active),
        compression=args.compression,
        max_background_files=args.max_background_files,
        output_dir=args.output_dir,
    )
    result = build_lens_context(config, render_images=not args.dry_run)
    if not args.dry_run:
        result.manifest.write(manifest_path)

    payload = (
        result.manifest.to_dict() if args.json else _summary(result, manifest_path, args.dry_run)
    )
    print(json.dumps(payload, indent=2))


def _summary(result: LensResult, manifest_path: Path, dry_run: bool) -> dict[str, object]:
    manifest = result.manifest
    return {
        "manifest": None if dry_run else str(manifest_path),
        "dry_run": dry_run,
        "file_count": len(manifest.files),
        "active_file_count": len([item for item in manifest.files if item.treatment == "text"]),
        "background_file_count": len(
            [item for item in manifest.files if item.treatment == "image"]
        ),
        "image_count": len(manifest.rendered_images),
        "budget": manifest.to_dict()["budget"],
    }


if __name__ == "__main__":
    main()
