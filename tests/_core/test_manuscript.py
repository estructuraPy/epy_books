from __future__ import annotations

from typing import cast

from docx import Document
from docx.styles.style import ParagraphStyle

from epy_books._core._manuscript import format_manuscript


def _normal_font(path):
    normal = cast("ParagraphStyle", Document(str(path)).styles["Normal"])
    return normal.font.name


def test_manuscript_paragraph_without_a_font(tmp_path):
    path = tmp_path / "m.docx"
    document = Document()
    run = document.add_paragraph().add_run("x")
    run.font.name = None
    document.save(path)
    format_manuscript(path)
    assert _normal_font(path) == "Arial"


def test_manuscript_table(tmp_path):
    path = tmp_path / "m.docx"
    document = Document()
    table = document.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    run = cell.paragraphs[0].add_run("x")
    run.font.name = "Times New Roman"
    document.save(path)
    format_manuscript(path)
    assert _normal_font(path) == "Arial"


def _runs(document):
    return [run for paragraph in document.paragraphs for run in paragraph.runs]


def test_foreign_fonts_are_kept_and_template_fonts_are_replaced(tmp_path):
    path = tmp_path / "m.docx"
    document = Document()
    keep = document.add_paragraph().add_run("a")
    keep.font.name = "Verdana"
    swap = document.add_paragraph().add_run("b")
    swap.font.name = "Calibri"
    cell = document.add_table(rows=1, cols=2).rows[0].cells
    cell[0].paragraphs[0].add_run("c").font.name = "Verdana"
    cell[1].paragraphs[0].add_run("d").font.name = "Times New Roman"
    document.save(path)
    format_manuscript(path)
    saved = Document(str(path))
    assert [r.font.name for r in _runs(saved)] == ["Verdana", "Arial"]
    row = saved.tables[0].rows[0].cells
    assert row[0].paragraphs[0].runs[0].font.name == "Verdana"
    assert row[1].paragraphs[0].runs[0].font.name == "Arial"


def test_a_missing_style_is_skipped_and_a_second_pass_is_stable(tmp_path):
    path = tmp_path / "m.docx"
    document = Document()
    subtitle = document.styles["Subtitle"].element
    subtitle.getparent().remove(subtitle)
    document.save(path)
    format_manuscript(path)
    format_manuscript(path)
    assert "Subtitle" not in [s.name for s in Document(str(path)).styles]
