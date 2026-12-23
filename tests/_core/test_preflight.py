from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest

from epy_books import get_design
from epy_books._core._preflight import preflight_pdf


def test_preflight_accepts_expected_page_size(tmp_path: Path):
    pdf = tmp_path / "ok.pdf"
    document = pymupdf.open()
    page = document.new_page(width=612, height=792)
    page.insert_text((72, 72), "Contenido")
    document.save(pdf)
    document.close()
    result = preflight_pdf(pdf, get_design("aec_engineering"))
    assert result.ok
    assert result.pages == 1


def test_preflight_rejects_wrong_size_and_blank(tmp_path: Path):
    pdf = tmp_path / "bad.pdf"
    document = pymupdf.open()
    document.new_page(width=504, height=720)
    document.new_page(width=504, height=720)
    document.save(pdf)
    document.close()
    result = preflight_pdf(pdf, get_design("aec_engineering"))
    assert not result.ok
    assert any("ancho" in item for item in result.failures)


def test_preflight_branches(tmp_path):
    empty = tmp_path / "empty.pdf"

    class FakeDoc:
        page_count = 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(pymupdf, "open", lambda p: FakeDoc())
        result = preflight_pdf(empty, get_design("aec_engineering"))
    assert not result.ok
    blank = tmp_path / "blank.pdf"
    doc = pymupdf.open()
    doc.new_page(width=612, height=700)
    doc.save(blank)
    doc.close()
    result = preflight_pdf(blank, get_design("aec_engineering"))
    assert any("alto" in item for item in result.failures)
    doc = pymupdf.open()
    doc.new_page(width=612, height=792)
    doc.save(blank)
    doc.close()
    result = preflight_pdf(blank, get_design("aec_engineering"))
    assert any("blanco" in item for item in result.failures)
    assert result.warnings


def test_a_composed_format_skips_the_design_geometry(tmp_path: Path):
    pdf = tmp_path / "format.pdf"
    document = pymupdf.open()
    page = document.new_page(width=504, height=720)
    page.insert_text((72, 72), "Contenido")
    document.save(pdf)
    document.close()
    design = get_design("aec_engineering")
    assert not preflight_pdf(pdf, design).ok
    assert preflight_pdf(pdf, design, check_geometry=False).ok
