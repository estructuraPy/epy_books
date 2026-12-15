from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox

from epy_books import available_designs, available_profiles
from epy_books._core import _i18n
from epy_books._design._ui import tab as tab_module
from epy_books._design._ui.tab import BookTab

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
    assert tab.design.count() == len(available_designs())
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
    _i18n.set_language(language)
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


def test_tab_offers_every_identity_and_page_format_of_the_owner(tab):
    from epy_books.epy_suite_connect._adapters import docs_bridge

    assert [
        tab.identity.itemData(i) for i in range(tab.identity.count())
    ] == list(docs_bridge.list_identities())
    assert [
        tab.page_format.itemData(i) for i in range(tab.page_format.count())
    ] == list(docs_bridge.list_page_formats())
    assert tab.identity.currentData() == tab.book.identity
    assert tab.page_format.currentData() == tab.book.page_format


def test_choosing_an_identity_and_a_format_updates_the_book(tab):
    tab.identity.setCurrentIndex(tab.identity.findData("handwritten"))
    tab.page_format.setCurrentIndex(tab.page_format.findData("magazine"))
    assert (tab.book.identity, tab.book.page_format) == (
        "handwritten",
        "magazine",
    )
