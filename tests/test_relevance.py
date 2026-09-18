from pathlib import Path

from codexlens.relevance import classify_files, discover_source_files


def test_classify_files_keeps_active_file_as_text(tmp_path: Path) -> None:
    active = tmp_path / "app.py"
    background = tmp_path / "helpers.py"
    active.write_text("print('active')", encoding="utf-8")
    background.write_text("print('background')", encoding="utf-8")

    results = classify_files(tmp_path, (active,), max_background_files=5)
    treatments = {item.path.name: item.treatment for item in results}

    assert treatments == {"app.py": "text", "helpers.py": "image"}


def test_discover_source_files_skips_tool_caches(tmp_path: Path) -> None:
    source = tmp_path / "app.py"
    cached = tmp_path / ".pytest_cache" / "README.md"
    rendered = tmp_path / ".codexlens" / "manifest.json"
    source.write_text("print('active')", encoding="utf-8")
    cached.parent.mkdir()
    cached.write_text("cache docs", encoding="utf-8")
    rendered.parent.mkdir()
    rendered.write_text("{}", encoding="utf-8")

    assert discover_source_files(tmp_path) == [source]
