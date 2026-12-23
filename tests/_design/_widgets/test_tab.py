from __future__ import annotations

from pathlib import Path

import pytest
from epy_export.epy_suite_connect import DiagramInsertDialog, diagram_owner
from PySide6.QtWidgets import QDialog, QFileDialog, QLabel, QMessageBox

from epy_books import Book, available_designs, available_profiles
from epy_books._core import _i18n
from epy_books._design._widgets import tab as tab_module
from epy_books._design._widgets.tab import BookTab

_ACCEPTED = QDialog.DialogCode.Accepted
_REJECTED = QDialog.DialogCode.Rejected


@pytest.fixture()
def tab(project: Path):
    widget = BookTab(project / "coordinacion" / "libro.json")
    yield widget
    widget.close()
    widget.deleteLater()


@pytest.fixture()
def boxes(monkeypatch):
    seen: list[tuple[str, str, str]] = []
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(
            QMessageBox,
            name,
            lambda parent, title, text, _n=name: seen.append(
                (_n, title, text)
            ),
        )
    return seen


def test_tab_lists_the_book(tab):
    assert tab.windowTitle() == "Libro de prueba"
    assert tab.chapters.rowCount() == 1
    assert tab.chapters.item(0, 0).text() == "1"
    assert tab.chapters.item(0, 1).text() == "Capitulo uno"
    assert tab.profile.count() == len(available_profiles())
    assert tab.design.count() == len(available_designs("es"))
    assert tab.profile.currentData() == tab.book.profile_id
    assert tab.design.currentData() == tab.book.design_id


def test_selecting_a_chapter_previews_its_text(tab):
    tab.chapters.selectRow(0)
    assert "Texto del capitulo" in tab.preview.toPlainText()


def test_a_missing_chapter_file_shows_the_empty_notice(tab):
    tab.book.manifest.chapters[0].source.unlink()
    tab.chapters.selectRow(0)
    assert tab.preview.toPlainText().strip() == "Sin contenido."


@pytest.mark.parametrize("row", [-1, 5])
def test_a_row_outside_the_list_changes_nothing(tab, row):
    tab.preview.setPlainText("keep")
    tab.chapters.setCurrentCell(row, 0)
    tab._show_chapter()
    assert tab.preview.toPlainText() == "keep"


@pytest.mark.parametrize(
    ("language", "validate", "header"),
    [("en", "Validate", "Chapter"), ("es", "Validar", "Capítulo")],
)
def test_retranslate_relabels_the_controls(tab, language, validate, header):
    _i18n.TRANSLATOR.set_language(language)
    tab.retranslate()
    assert tab.validate.text() == validate
    assert tab.chapters.horizontalHeaderItem(1).text() == header


def test_validate_reports_the_findings(tab, boxes):
    tab.profile.setCurrentIndex(tab.profile.findData("et_submission"))
    tab.validate.click()
    kind, title, text = boxes[0]
    assert (kind, title) == ("warning", "Validación")
    assert "AI" in text or text


def test_validate_confirms_a_passing_book(tab, boxes, monkeypatch):
    class Passing:
        ok = True

    monkeypatch.setattr(tab.book, "validate", lambda profile_id: Passing())
    tab.validate.click()
    assert boxes == [("information", "Validación", "El libro cumple.")]


def test_design_dialog_accepted_updates_the_book(tab, boxes, monkeypatch):
    monkeypatch.setattr(
        tab_module.DesignDialog,
        "exec",
        lambda self: _ACCEPTED,
    )
    monkeypatch.setattr(
        tab_module.DesignDialog,
        "payload",
        lambda self, base: {
            **base,
            "components": {**base["components"], "index": True},
        },
    )
    tab.design_button.click()
    assert tab.book.design(tab.book.design_id).components["index"] is True
    assert boxes[-1][2] == "Diseño actualizado."


def test_design_dialog_rejected_changes_nothing(tab, boxes, monkeypatch):
    monkeypatch.setattr(
        tab_module.DesignDialog,
        "exec",
        lambda self: _REJECTED,
    )
    before = tab.book.design(tab.book.design_id)
    tab.design_button.click()
    assert boxes == []
    assert tab.book.design(tab.book.design_id) == before


def test_export_without_a_target_does_nothing(tab, boxes, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: ("", ""))
    tab.export.click()
    assert boxes == []


@pytest.mark.parametrize("fails", [False, True])
def test_export_reports_the_outcome(tab, boxes, monkeypatch, tmp_path, fails):
    target = tmp_path / "libro.pdf"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *a: (str(target), "")
    )
    calls = []

    def fake(path, design):
        calls.append((path, design))
        if fails:
            raise RuntimeError("boom")

    monkeypatch.setattr(tab.book, "to_pdf", fake)
    tab.export.click()
    assert calls == [(str(target), tab.book.design_id)]
    kind, title, text = boxes[0]
    assert (kind, text) == (
        ("critical", "boom") if fails else ("information", "PDF generado.")
    )


def test_tab_shows_a_thumbnail_gallery_per_appearance_axis(tab):
    from epy_export.epy_suite_connect import format_ids, identity_ids

    assert tab.identity_gallery.ids() == identity_ids()
    assert tab.format_gallery.ids() == format_ids()
    assert tab.identity_gallery.current_id() == tab.book.identity
    assert tab.format_gallery.current_id() == tab.book.page_format
    assert not tab.identity_gallery.iconSize().isEmpty()
    assert not tab.identity_gallery.item(0).icon().isNull()


def test_choosing_an_identity_and_a_format_updates_the_book(tab):
    tab.identity_gallery.set_current_id("handwritten")
    tab.format_gallery.set_current_id("magazine")
    assert (tab.book.identity, tab.book.page_format) == (
        "handwritten",
        "magazine",
    )


def test_the_book_tile_is_the_standard_book_page(tab):
    tab.format_gallery.set_current_id("magazine")
    tab.format_gallery.set_current_id("book")
    assert tab.book.page_format == "book"


def test_a_tile_that_is_not_a_book_format_is_refused(tab, boxes):
    tab.format_gallery.set_current_id("magazine")
    tab.format_gallery.set_current_id("report")
    assert tab.book.page_format == "magazine"
    assert tab.format_gallery.current_id() == "magazine"
    assert boxes[-1][2] == "Informe no es un formato de página de libro."


def test_the_choice_is_persisted_with_the_book(tab, project: Path):
    store = project / "coordinacion" / "Libro_Prueba.kepy"
    tab.book.to_store(store)
    tab.identity_gallery.set_current_id("classic")
    tab.format_gallery.set_current_id("memo")
    tab.book.close()
    reopened = Book.from_file(store)
    try:
        assert (reopened.identity, reopened.page_format) == ("classic", "memo")
    finally:
        reopened.close()


@pytest.mark.parametrize(
    ("language", "identity_name", "format_name"),
    [("en", "Handwritten", "Magazine"), ("es", "Manuscrito", "Revista")],
)
def test_retranslate_renames_the_tiles_and_keeps_the_choice(
    tab, language, identity_name, format_name
):
    tab.identity_gallery.set_current_id("handwritten")
    tab.format_gallery.set_current_id("magazine")
    _i18n.TRANSLATOR.set_language(language)
    tab.retranslate()
    assert tab.identity_gallery.currentItem().text() == identity_name
    assert tab.format_gallery.currentItem().text() == format_name
    assert (tab.book.identity, tab.book.page_format) == (
        "handwritten",
        "magazine",
    )


class _TextPreview(QLabel):
    """A preview stand-in with the ``setHtml`` the dialog calls."""

    def setHtml(self, html: str) -> None:  # noqa: N802 - Qt's name
        self.setText(html)


@pytest.fixture()
def diagram_dialog(monkeypatch):
    """Open the shared diagram dialog with a text preview, accepted."""

    class _Dialog(DiagramInsertDialog):
        def __init__(self, owner, **options):
            super().__init__(owner, view_factory=_TextPreview, **options)

        def exec(self):
            return _ACCEPTED

    monkeypatch.setattr(tab_module, "DiagramInsertDialog", _Dialog)


def test_insert_diagram_appends_the_owners_block_to_the_chapter(
    tab, diagram_dialog
):
    tab.chapters.selectRow(0)
    tab.insert_diagram()
    chapter = tab.book.manifest.chapters[0].source
    first = diagram_owner().diagram_kinds()[0]
    assert f"```{first}" in chapter.read_text(encoding="utf-8")
    assert first in tab.preview.toPlainText()


def test_insert_diagram_without_a_chapter_says_so(tab, boxes):
    tab.chapters.clearSelection()
    tab.chapters.setCurrentCell(-1, -1)
    tab.insert_diagram()
    assert boxes == [
        (
            "information",
            "Insertar diagrama",
            "Seleccione el capítulo que recibe el diagrama.",
        )
    ]


def test_insert_diagram_cancelled_leaves_the_chapter(tab, monkeypatch):
    class _Cancelled:
        def __init__(self, *args, **options) -> None:
            pass

        def exec(self):
            return _REJECTED

    monkeypatch.setattr(tab_module, "DiagramInsertDialog", _Cancelled)
    chapter = tab.book.manifest.chapters[0].source
    before = chapter.read_text(encoding="utf-8")
    tab.chapters.selectRow(0)
    tab.insert_diagram()
    assert chapter.read_text(encoding="utf-8") == before
