"""Generate a clean editorial cover from the book metadata."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from epy_books._core._catalog import DesignSpec
from epy_books._core._manifest import BookManifest
from epy_books.epy_suite_connect._adapters import docs_bridge

_DPI = 300


def _font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def _hex(color: list[int] | tuple[int, ...]) -> str:
    values = tuple(int(value) for value in color[:3])
    return "#" + "".join(f"{value:02x}" for value in values)


def _wrap(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    width: int,
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def render_cover(
    manifest: BookManifest,
    design: DesignSpec,
    target: str | Path,
    identity: str,
    imprint: str,
) -> Path:
    """Draw a front cover at the design's page size and save it.

    Colours and fonts come from the epy_docs identity, never from a
    local copy: the same book wears the same colours and letters on its
    cover and on its pages. The ``imprint`` is the publisher line the
    profile declares; an empty one prints none, and so does an empty
    author.
    """
    colors = docs_bridge.identity_palette(identity)
    fonts = docs_bridge.identity_fonts(identity)
    width = int(design.page_size[0] * _DPI)
    height = int(design.page_size[1] * _DPI)
    paper = _hex(colors["page"])
    image = Image.new("RGB", (width, height), paper)
    draw = ImageDraw.Draw(image)
    accent = _hex(colors["h1"])
    secondary = _hex(colors["accent"])
    ink = _hex(colors["ink"])
    margin = int(width * 0.11)

    draw.rectangle((0, 0, width, int(height * 0.035)), fill=accent)
    draw.rectangle(
        (
            margin,
            int(height * 0.12),
            margin + int(width * 0.16),
            int(height * 0.128),
        ),
        fill=secondary,
    )

    title_font = _font(fonts["heading_bold"], int(width * 0.075))
    subtitle_font = _font(fonts["body"], int(width * 0.035))
    author_font = _font(fonts["body"], int(width * 0.028))
    imprint_font = _font(fonts["body"], int(width * 0.018))

    y = int(height * 0.18)
    for line in _wrap(draw, manifest.title, title_font, width - 2 * margin):
        draw.text((margin, y), line, font=title_font, fill=accent)
        y += int(width * 0.09)
    y += int(height * 0.02)
    if manifest.subtitle:
        for line in _wrap(
            draw, manifest.subtitle, subtitle_font, width - 2 * margin
        ):
            draw.text((margin, y), line, font=subtitle_font, fill=ink)
            y += int(width * 0.045)
    y += int(height * 0.05)
    if manifest.author:
        draw.text((margin, y), manifest.author, font=author_font, fill=ink)

    if imprint:
        draw.text(
            (margin, height - int(height * 0.09)),
            imprint,
            font=imprint_font,
            fill=secondary,
        )
    target_path = Path(target)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.suffix.lower() == ".pdf":
        image.save(target_path, "PDF", resolution=_DPI)
    else:
        image.save(target_path)
    return target_path
