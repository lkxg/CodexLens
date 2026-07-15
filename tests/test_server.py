from pathlib import Path

import pytest

from codexlens import server
from codexlens.server import build_context_payload


def test_build_context_payload_returns_manifest_shape_without_rendering(tmp_path: Path) -> None:
    active = tmp_path / "main.py"
    background = tmp_path / "utils.py"
    active.write_text("print('hello')", encoding="utf-8")
    background.write_text("def helper():\n    return 42\n", encoding="utf-8")

    payload = build_context_payload(
        repo_root=str(tmp_path),
        active_paths=["main.py"],
        compression=2,
        max_background_files=1,
        render_images=False,
    )

    assert payload["manifest_path"] is None
    assert payload["schema_version"] == "1.1"
    assert [item["path"] for item in payload["active_files"]] == ["main.py"]
    assert [item["path"] for item in payload["background_files"]] == ["utils.py"]
    assert payload["images"] == []
    assert not (tmp_path / ".codexlens" / "manifest.json").exists()


def test_create_mcp_server_reports_missing_optional_dependency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(server.importlib.util, "find_spec", lambda name: None)

    with pytest.raises(RuntimeError, match="mcp"):
        server.create_mcp_server()
