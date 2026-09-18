import json
from pathlib import Path

from codexlens.budget import BudgetEstimate
from codexlens.manifest import build_manifest
from codexlens.relevance import FileRelevance
from codexlens.renderer import RenderedImage


def test_manifest_uses_repo_relative_paths(tmp_path: Path) -> None:
    source = tmp_path / "src" / "app.py"
    image = tmp_path / ".codexlens" / "images" / "src__app.py.page-0001.png"
    source.parent.mkdir()
    image.parent.mkdir(parents=True)
    source.write_text("print('hello')", encoding="utf-8")
    image.write_bytes(b"png")

    manifest = build_manifest(
        repo_root=tmp_path,
        compression=4,
        files=[FileRelevance(path=source, score=1.0, treatment="image")],
        rendered_images=[
            RenderedImage(
                source_path=source,
                image_path=image,
                compression=4,
                width=560,
                height=560,
                page=1,
            )
        ],
        budget=BudgetEstimate(text_tokens=10, image_tokens=2, saved_tokens=8),
    )

    payload = manifest.to_dict()

    assert payload["schema_version"] == "1.1"
    assert payload["active_files"] == []
    assert payload["background_files"][0]["path"] == "src/app.py"
    assert payload["files"][0]["path"] == "src/app.py"
    assert payload["images"][0]["image_path"] == ".codexlens/images/src__app.py.page-0001.png"
    assert payload["images"][0]["page"] == 1


def test_manifest_write_creates_json_file(tmp_path: Path) -> None:
    manifest = build_manifest(
        repo_root=tmp_path,
        compression=2,
        files=[],
        rendered_images=[],
        budget=BudgetEstimate(text_tokens=0, image_tokens=0, saved_tokens=0),
    )
    destination = tmp_path / ".codexlens" / "manifest.json"

    manifest.write(destination)

    assert json.loads(destination.read_text(encoding="utf-8"))["compression"] == 2
