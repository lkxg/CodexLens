"""Render source files into syntax-highlighted code images."""

import importlib.util
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RenderedImage:
    """Metadata for one rendered code-image page."""

    source_path: Path
    image_path: Path
    compression: int
    width: int
    height: int
    page: int


TOKEN_COLORS: dict[Any, str] = {}


def _load_token_colors() -> dict[Any, str]:
    from pygments.token import Token

    return {
        Token.Comment: "#008000",
        Token.Keyword: "#0000ff",
        Token.Name.Function: "#795e26",
        Token.Name.Class: "#267f99",
        Token.Literal.String: "#a31515",
        Token.Literal.Number: "#098658",
    }


def _token_color(token_type: Any) -> str:
    from pygments.token import Token

    colors = TOKEN_COLORS or _load_token_colors()
    for candidate, color in colors.items():
        if token_type in candidate:
            return color
    return "#001080" if token_type in Token.Name else "#000000"


def _font(size: int) -> Any:
    from PIL import ImageFont

    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for font_path in font_paths:
        path = Path(font_path)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def _lexer_for(source_path: Path, text: str) -> Any:
    from pygments.lexers import TextLexer, get_lexer_for_filename, guess_lexer
    from pygments.util import ClassNotFound

    if source_path.suffix:
        try:
            return get_lexer_for_filename(source_path.name, text)
        except ClassNotFound:
            return TextLexer()
    try:
        return guess_lexer(text)
    except ClassNotFound:
        return TextLexer()


def _image_name(relative_path: Path, page: int, suffix: str) -> str:
    safe_name = relative_path.as_posix().replace("/", "__")
    return f"{safe_name}.page-{page:04d}.{suffix}"


def render_code_images(
    source_path: Path,
    repo_root: Path,
    output_dir: Path,
    compression: int = 4,
    width: int = 2240,
    height: int = 2240,
    font_size: int = 24,
) -> list[RenderedImage]:
    """Render one source file into one or more compressed image pages.

    Pillow is used for high-fidelity PNG output when available. In minimal environments,
    CodexLens falls back to a pure-Python PNG block preview so the CLI and MCP workflows
    still produce viewable PNG artifacts without optional raster dependencies.
    """
    if importlib.util.find_spec("PIL") is None:
        return _render_code_block_pngs(
            source_path=source_path,
            repo_root=repo_root,
            output_dir=output_dir,
            compression=compression,
            width=width,
            height=height,
            font_size=font_size,
        )
    return _render_code_pngs(
        source_path=source_path,
        repo_root=repo_root,
        output_dir=output_dir,
        compression=compression,
        width=width,
        height=height,
        font_size=font_size,
    )


def _render_code_pngs(
    source_path: Path,
    repo_root: Path,
    output_dir: Path,
    compression: int,
    width: int,
    height: int,
    font_size: int,
) -> list[RenderedImage]:
    from PIL import Image, ImageDraw
    from pygments import lex

    text = source_path.read_text(encoding="utf-8", errors="replace")
    relative_path = source_path.resolve().relative_to(repo_root.resolve())
    output_dir.mkdir(parents=True, exist_ok=True)
    font = _font(font_size)
    line_height = int(font_size * 1.35)
    max_y = height - line_height
    compressed_width = max(1, width // max(compression, 1))
    compressed_height = max(1, height // max(compression, 1))
    rendered: list[RenderedImage] = []

    image = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(image)
    x = 32
    y = 32
    page = 1

    def finish_page() -> None:
        nonlocal image, draw, x, y, page
        compressed = image.resize((compressed_width, compressed_height), Image.Resampling.BILINEAR)
        image_path = output_dir / _image_name(relative_path, page, "png")
        compressed.save(image_path)
        rendered.append(
            RenderedImage(
                source_path=source_path,
                image_path=image_path,
                compression=compression,
                width=compressed_width,
                height=compressed_height,
                page=page,
            )
        )
        page += 1
        image = Image.new("RGB", (width, height), "#ffffff")
        draw = ImageDraw.Draw(image)
        x = 32
        y = 32

    lexer = _lexer_for(source_path, text)
    wrote_content = False
    for token_type, value in lex(text, lexer):
        color = _token_color(token_type)
        for chunk in value.splitlines(keepends=True):
            if y > max_y:
                finish_page()
            if chunk.endswith("\n"):
                visible = chunk[:-1]
                draw.text((x, y), visible, fill=color, font=font)
                wrote_content = wrote_content or bool(visible)
                x = 32
                y += line_height
            else:
                draw.text((x, y), chunk, fill=color, font=font)
                wrote_content = wrote_content or bool(chunk)
                bbox = draw.textbbox((x, y), chunk, font=font)
                x = bbox[2]

    if wrote_content or not rendered:
        finish_page()
    return rendered


def _render_code_block_pngs(
    source_path: Path,
    repo_root: Path,
    output_dir: Path,
    compression: int,
    width: int,
    height: int,
    font_size: int,
) -> list[RenderedImage]:
    """Render a dependency-free PNG preview using colored code-token blocks."""
    from pygments import lex

    text = source_path.read_text(encoding="utf-8", errors="replace")
    relative_path = source_path.resolve().relative_to(repo_root.resolve())
    output_dir.mkdir(parents=True, exist_ok=True)
    line_height = max(8, int(font_size * 1.35))
    block_height = max(3, line_height // 3)
    max_lines = max(1, (height - 64) // line_height)
    compressed_width = max(1, width // max(compression, 1))
    compressed_height = max(1, height // max(compression, 1))
    pages: list[list[list[tuple[int, str, str]]]] = [[]]
    current_line: list[tuple[int, str, str]] = []
    cursor = 0

    def push_line() -> None:
        nonlocal current_line, cursor
        if len(pages[-1]) >= max_lines:
            pages.append([])
        pages[-1].append(current_line)
        current_line = []
        cursor = 0

    lexer = _lexer_for(source_path, text)
    for token_type, value in lex(text, lexer):
        color = _token_color(token_type)
        for chunk in value.splitlines(keepends=True):
            visible = chunk[:-1] if chunk.endswith("\n") else chunk
            if visible:
                current_line.append((cursor, visible, color))
                cursor += len(visible)
            if chunk.endswith("\n"):
                push_line()
    if current_line or pages == [[]]:
        push_line()

    rendered: list[RenderedImage] = []
    for page_number, lines in enumerate(pages, start=1):
        image_path = output_dir / _image_name(relative_path, page_number, "png")
        pixels = _code_block_pixels(
            lines, compressed_width, compressed_height, font_size, line_height, block_height
        )
        _write_png(image_path, compressed_width, compressed_height, pixels)
        rendered.append(
            RenderedImage(
                source_path=source_path,
                image_path=image_path,
                compression=compression,
                width=compressed_width,
                height=compressed_height,
                page=page_number,
            )
        )
    return rendered


def _code_block_pixels(
    lines: list[list[tuple[int, str, str]]],
    width: int,
    height: int,
    font_size: int,
    line_height: int,
    block_height: int,
) -> bytearray:
    pixels = bytearray([255, 255, 255] * width * height)
    scale = width / 2240
    x_margin = max(4, int(32 * scale))
    y_margin = max(4, int(32 * scale))
    char_width = max(1, int(font_size * 0.6 * scale))
    row_step = max(1, int(line_height * scale))
    bar_height = max(1, int(block_height * scale))

    for line_number, segments in enumerate(lines):
        y = y_margin + line_number * row_step
        if y >= height:
            break
        for column, text, color in segments:
            x = x_margin + column * char_width
            segment_width = max(1, len(text) * char_width)
            _fill_rect(pixels, width, height, x, y, segment_width, bar_height, _hex_to_rgb(color))
    return pixels


def _fill_rect(
    pixels: bytearray,
    width: int,
    height: int,
    x: int,
    y: int,
    rect_width: int,
    rect_height: int,
    color: tuple[int, int, int],
) -> None:
    red, green, blue = color
    for row in range(max(0, y), min(height, y + rect_height)):
        for column in range(max(0, x), min(width, x + rect_width)):
            offset = (row * width + column) * 3
            pixels[offset : offset + 3] = bytes((red, green, blue))


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.removeprefix("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def _write_png(path: Path, width: int, height: int, pixels: bytearray) -> None:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack("!I", len(payload)) + kind + payload + struct.pack("!I", checksum)

    scanlines = bytearray()
    row_bytes = width * 3
    for row in range(height):
        scanlines.append(0)
        start = row * row_bytes
        scanlines.extend(pixels[start : start + row_bytes])

    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(scanlines)))
        + chunk(b"IEND", b"")
    )
