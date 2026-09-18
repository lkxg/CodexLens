import json
import os
import subprocess
import sys
from pathlib import Path


def test_cli_dry_run_prints_summary_without_manifest(tmp_path: Path) -> None:
    active = tmp_path / "main.py"
    background = tmp_path / "utils.py"
    active.write_text("print('hello')", encoding="utf-8")
    background.write_text("def helper():\n    return 42\n", encoding="utf-8")

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "codexlens.cli",
            str(tmp_path),
            "--active",
            "main.py",
            "--max-background-files",
            "1",
            "--dry-run",
        ],
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(Path.cwd() / "src")},
    )

    payload = json.loads(completed.stdout)

    assert payload["dry_run"] is True
    assert payload["manifest"] is None
    assert payload["background_file_count"] == 1
    assert payload["image_count"] == 0
    assert not (tmp_path / ".codexlens" / "manifest.json").exists()
