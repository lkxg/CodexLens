# CodexLens demo preview

Binary assets are not committed to this repository. Generate a local PNG preview from the repository root with:

```bash
PYTHONPATH=src python -m codexlens.cli . --active README.md --max-background-files 1 --compression 1
```

Then open the generated PNG under `.codexlens/images/`.

The fallback preview is generated without Pillow and uses colored token blocks rather than full text glyphs. Installing the `raster` extra enables the high-fidelity Pillow text-rendering path.
