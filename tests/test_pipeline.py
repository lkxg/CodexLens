from pathlib import Path

from codexlens.config import CodexLensConfig
from codexlens.pipeline import build_lens_context


def test_build_lens_context_dry_run_skips_rendering(tmp_path: Path) -> None:
    active = tmp_path / "main.py"
    background = tmp_path / "utils.py"
    active.write_text("print('hello')", encoding="utf-8")
    background.write_text("def helper():\n    return 42\n", encoding="utf-8")

    result = build_lens_context(
        CodexLensConfig(repo_root=tmp_path, active_paths=(active,), compression=2),
        render_images=False,
    )

    assert result.rendered_images == []
    assert result.manifest.to_dict()["files"][0]["path"] == "main.py"
    assert result.budget.saved_tokens > 0


def test_build_lens_context_renders_background_image(tmp_path: Path) -> None:
    active = tmp_path / "main.py"
    background = tmp_path / "utils.py"
    active.write_text("print('hello')", encoding="utf-8")
    background.write_text("def helper():\n    return 42\n", encoding="utf-8")

    result = build_lens_context(
        CodexLensConfig(
            repo_root=tmp_path,
            active_paths=(active,),
            compression=2,
            image_width=320,
            image_height=320,
            font_size=12,
        )
    )

    assert len(result.rendered_images) == 1
    assert result.rendered_images[0].image_path.exists()
    assert result.rendered_images[0].page == 1
    assert result.budget.saved_tokens > 0
