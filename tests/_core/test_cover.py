from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from epy_books import Book, available_designs, get_design
from epy_books._core import _cover
from epy_books._core._cover import render_cover
from epy_books.epy_suite_connect._adapters import docs_bridge


def _book(project: Path, subtitle: str | None = None) -> Book:
    book = Book.from_file(project / "coordinacion" / "libro.json")
    if subtitle is not None:
        book.manifest.subtitle = subtitle
    return book


def test_cover_png(project: Path):
    target = project / "out" / "portada.png"
    result = _book(project).to_cover(target)
    assert result.is_file()
    with Image.open(result) as image:
        assert image.size == (2550, 3300)


@pytest.mark.parametrize("suffix", [".png", ".pdf"])
@pytest.mark.parametrize(
    "design_id", [item[0] for item in available_designs("es")]
)
def test_cover_follows_the_design_page_and_the_suffix(
    project: Path, design_id: str, suffix: str
):
    design = get_design(design_id)
    result = render_cover(
        _book(project).manifest,
        design,
        project / "out" / f"c{suffix}",
        design.identity,
        "",
    )
    assert result.suffix == suffix
    assert result.stat().st_size > 0
    if suffix == ".png":
        with Image.open(result) as image:
            assert image.size == (
                int(design.page_size[0] * 300),
                int(design.page_size[1] * 300),
            )


@pytest.mark.parametrize("subtitle", ["", "Piloto"])
def test_cover_with_and_without_a_subtitle(project: Path, subtitle: str):
    result = render_cover(
        _book(project, subtitle).manifest,
        get_design("et_manuscript"),
        project / "out" / "portada.png",
        "academic",
        "",
    )
    assert result.is_file()


@pytest.mark.parametrize(
    ("text", "width", "lines"),
    [
        ("uno dos tres", 10, ["uno", "dos", "tres"]),
        ("palabra", 1, ["palabra"]),
        ("uno dos", 10_000, ["uno dos"]),
        ("", 10, []),
    ],
)
def test_wrap_breaks_on_the_width(text, width, lines):
    draw = ImageDraw.Draw(Image.new("RGB", (100, 100)))
    font = _cover._font(docs_bridge.identity_fonts("academic")["body"], 10)
    assert _cover._wrap(draw, text, font, width) == lines


@pytest.mark.parametrize("identity", ["handwritten", "creative", "corporate"])
def test_cover_wears_the_identity_colours(project: Path, identity: str):
    result = render_cover(
        _book(project).manifest,
        get_design("et_manuscript"),
        project / "out" / f"{identity}.png",
        identity,
        "",
    )
    page = docs_bridge.identity_palette(identity)["page"]
    with Image.open(result) as image:
        assert image.getpixel((image.width - 1, image.height // 2)) == page


def _ink_pixels(image: Image.Image, top: int, bottom: int) -> int:
    page = image.getpixel((image.width - 1, image.height // 2))
    return sum(
        1
        for y in range(top, bottom)
        for x in range(0, image.width, 4)
        if image.getpixel((x, y)) != page
    )


def test_the_imprint_is_the_one_the_profile_declares(project: Path):
    book = Book.from_file(
        project / "coordinacion" / "libro.json", profile_id="et_submission"
    )
    assert book._profile.imprint == "Editorial Tecnologica del TEC"
    declared = render_cover(
        book.manifest,
        get_design("et_manuscript"),
        project / "out" / "with.png",
        "academic",
        book._profile.imprint,
    )
    plain = render_cover(
        book.manifest,
        get_design("et_manuscript"),
        project / "out" / "without.png",
        "academic",
        "",
    )
    with Image.open(declared) as a, Image.open(plain) as b:
        band = (int(a.height * 0.9), int(a.height * 0.94))
        assert _ink_pixels(a, *band) > 0
        assert _ink_pixels(b, *band) == 0


def test_a_cover_without_an_author_prints_none(project: Path):
    book = _book(project)
    book.manifest.author = ""
    result = render_cover(
        book.manifest,
        get_design("et_manuscript"),
        project / "out" / "anon.png",
        "academic",
        "",
    )
    assert result.is_file()
