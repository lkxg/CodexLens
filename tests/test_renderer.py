from pathlib import Path

from codexlens.renderer import render_code_images


def test_render_code_images_paginates_long_files(tmp_path: Path) -> None:
    source = tmp_path / "src" / "long.py"
    source.parent.mkdir()
    source.write_text("\n".join(f"print({line})" for line in range(60)), encoding="utf-8")

    rendered = render_code_images(
        source_path=source,
        repo_root=tmp_path,
        output_dir=tmp_path / ".codexlens" / "images",
        compression=2,
        width=320,
        height=160,
        font_size=12,
    )

    assert len(rendered) > 1
    assert [image.page for image in rendered] == list(range(1, len(rendered) + 1))
    assert all(image.image_path.exists() for image in rendered)
    assert all(image.image_path.name.startswith("src__long.py.page-") for image in rendered)


def test_render_code_images_uses_png_fallback_without_pillow(tmp_path: Path) -> None:
    source = tmp_path / "app.py"
    source.write_text("print('hello')", encoding="utf-8")

    rendered = render_code_images(
        source_path=source,
        repo_root=tmp_path,
        output_dir=tmp_path / ".codexlens" / "images",
        compression=4,
        width=400,
        height=400,
        font_size=12,
    )

    assert rendered[0].image_path.suffix == ".png"
    assert rendered[0].image_path.exists()
    assert rendered[0].image_path.read_bytes().startswith(b"\x89PNG")
