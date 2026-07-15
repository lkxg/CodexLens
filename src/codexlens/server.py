"""MCP server adapter for CodexLens."""

import importlib.util
import json
from pathlib import Path
from typing import Any

from codexlens.config import CodexLensConfig
from codexlens.pipeline import build_lens_context


def build_context_payload(
    repo_root: str,
    active_paths: list[str] | None = None,
    compression: int = 4,
    max_background_files: int = 32,
    render_images: bool = True,
    manifest_path: str = ".codexlens/manifest.json",
) -> dict[str, Any]:
    """Build a CodexLens context bundle and return an MCP-friendly JSON payload."""
    root = Path(repo_root).expanduser().resolve()
    manifest_destination = Path(manifest_path)
    if not manifest_destination.is_absolute():
        manifest_destination = root / manifest_destination

    result = build_lens_context(
        CodexLensConfig(
            repo_root=root,
            active_paths=tuple(Path(path) for path in active_paths or []),
            compression=compression,
            max_background_files=max_background_files,
        ),
        render_images=render_images,
    )
    if render_images:
        result.manifest.write(manifest_destination)

    payload = result.manifest.to_dict()
    payload["manifest_path"] = None if not render_images else str(manifest_destination)
    return payload


def create_mcp_server() -> Any:
    """Create the CodexLens MCP server.

    The optional `mcp` dependency is only required when launching the server; the core CLI and tests
    can use `build_context_payload` without importing MCP runtime packages.
    """
    if importlib.util.find_spec("mcp") is None:
        raise RuntimeError("Install CodexLens with the 'mcp' extra to run the MCP server.")

    from mcp.server.fastmcp import FastMCP

    server = FastMCP("codexlens")

    @server.tool()
    def codexlens_build_context(
        repo_root: str,
        active_paths: list[str] | None = None,
        compression: int = 4,
        max_background_files: int = 32,
        render_images: bool = True,
        manifest_path: str = ".codexlens/manifest.json",
    ) -> str:
        """Build a compressed CodexLens context bundle for a repository."""
        payload = build_context_payload(
            repo_root=repo_root,
            active_paths=active_paths,
            compression=compression,
            max_background_files=max_background_files,
            render_images=render_images,
            manifest_path=manifest_path,
        )
        return json.dumps(payload, indent=2)

    return server


def main() -> None:
    """Launch the CodexLens MCP server."""
    create_mcp_server().run()


if __name__ == "__main__":
    main()
