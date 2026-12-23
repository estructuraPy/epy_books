from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from epy_books import __version__
from epy_books._core import _i18n
from epy_books._design._widgets import app as app_module
from epy_books._design._widgets.app import BookWindow, demo_project_path, main


@pytest.fixture()
def window():
    widget = BookWindow()
    yield widget
    for index in range(widget.tabs.count() - 1, -1, -1):
        widget._close_tab(index)
    widget.close()
    widget.deleteLater()


@pytest.fixture()
def boxes(monkeypatch):
    seen: list[tuple[str, str]] = []
    for name in ("information", "warning", "critical", "about"):
        monkeypatch.setattr(
            QMessageBox,
            name,
            lambda parent, title, text="", _n=name: seen.append((_n, title)),
        )
    return seen


@pytest.fixture()
def manifest(project: Path) -> Path:
    return project / "coordinacion" / "libro.json"


@pytest.mark.parametrize(
    ("language", "code", "title"),
    [
        ("es", "es", "El puente de la quebrada"),
        ("en", "en", None),
        ("en-US", "en", None),
        ("fr", "es", "El puente de la quebrada"),
    ],
)
def test_demo_is_materialized_per_language(
    tmp_path, monkeypatch, language, code, title
):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = demo_project_path(language)
    assert (
        path
        == tmp_path / "ePy Suite" / "demo" / "epy_books" / code / "libro.json"
    )
    assert path.is_file()
    assert len(list((path.parent / "libro" / "contenido").glob("*.md"))) == 3
    if title:
        assert title in path.read_text(encoding="utf-8")
    path.write_text("kept", encoding="utf-8")
    assert demo_project_path(language) == path
    assert path.read_text(encoding="utf-8") == "kept"


def test_demo_without_localappdata_uses_the_home_folder(tmp_path, monkeypatch):
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    path = demo_project_path()
    assert path.is_relative_to(tmp_path / "AppData" / "Local")


def test_window_starts_with_no_tab_and_a_guide(window):
    assert window.tabs.count() == 0
    assert window.windowTitle() == "ePy Books"
    assert window.statusBar().currentMessage() == "Listo"
    assert window.guide_dock.isVisibleTo(window)


@pytest.mark.parametrize(("code", "menu"), [("en", "File"), ("es", "Archivo")])
def test_language_menu_switches_and_relabels(window, code, menu):
    _i18n.TRANSLATOR.set_language("fr")
    window._language_actions[code].trigger()
    assert _i18n.TRANSLATOR.current_language() == code
    assert window.file_menu.title() == menu
    assert window._language_actions[code].isChecked()


def test_saved_language_is_restored(monkeypatch):
    first = BookWindow()
    first._language_actions["en"].trigger()
    first.deleteLater()
    _i18n.TRANSLATOR.language = "es"
    second = BookWindow()
    assert _i18n.TRANSLATOR.current_language() == "en"
    second.deleteLater()


def test_an_unknown_saved_language_falls_back_to_spanish(monkeypatch):
    first = BookWindow()
    first._settings.setValue("language", "zz")
    first.deleteLater()
    second = BookWindow()
    assert _i18n.TRANSLATOR.current_language() == "es"
    second.deleteLater()


def test_open_path_adds_a_tab(window, manifest):
    window.open_path(manifest)
    assert window.tabs.count() == 1
    assert window.tabs.tabText(0) == "Libro de prueba"
    assert window.statusBar().currentMessage() == str(manifest)


def test_open_path_reports_a_failure(window, boxes, tmp_path):
    window.open_path(tmp_path / "missing.json")
    assert window.tabs.count() == 0
    assert boxes[0][0] == "critical"


@pytest.mark.parametrize("chosen", [False, True])
def test_open_dialog(window, monkeypatch, manifest, chosen):
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        lambda *a: (str(manifest) if chosen else "", ""),
    )
    window.open_dialog()
    assert window.tabs.count() == int(chosen)


def test_open_demo_opens_the_copy(window, monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    window.open_demo()
    assert window.tabs.tabText(0) == "El puente de la quebrada"


def test_validate_current_needs_a_tab(window, manifest, boxes):
    window._validate_current()
    assert boxes == []
    window.open_path(manifest)
    window._validate_current()
    assert boxes[0][0] == "warning"


def test_close_tab_removes_it_and_ignores_a_missing_index(window, manifest):
    window.open_path(manifest)
    window._close_tab(5)
    assert window.tabs.count() == 1
    window._close_tab(0)
    assert window.tabs.count() == 0


def test_retranslate_reaches_the_open_tabs(window, manifest):
    window.open_path(manifest)
    _i18n.TRANSLATOR.set_language("en")
    assert window.tabs.currentWidget().validate.text() == "Validate"
    window._retranslate()
    assert window.statusBar().currentMessage() != ""
    window._close_tab(0)
    window._retranslate()
    assert window.statusBar().currentMessage() == "Ready"


def test_about_dialog(window, boxes):
    window._about()
    assert boxes == [("about", "Acerca de ePy Books")]


@pytest.mark.parametrize("index", [0, 1, 2, 3, 4])
def test_guide_steps_without_a_tab(window, monkeypatch, index):
    opened = []
    monkeypatch.setattr(window, "open_dialog", lambda: opened.append(1))
    window._go(index)
    assert opened == ([1] if index == 0 else [])


@pytest.mark.parametrize("index", [1, 2, 3, 4])
def test_guide_steps_drive_the_tab_controls(
    window, manifest, boxes, monkeypatch, index
):
    window.open_path(manifest)
    tab = window.tabs.currentWidget()
    clicked = []
    monkeypatch.setattr(
        type(tab.validate), "click", lambda self: clicked.append(self)
    )
    window._go(index)
    expected = {3: tab.validate, 4: tab.export}
    assert clicked == ([expected[index]] if index in expected else [])


def test_guide_step_zero_with_a_tab_opens_the_dialog(
    window, manifest, monkeypatch
):
    window.open_path(manifest)
    opened = []
    monkeypatch.setattr(window, "open_dialog", lambda: opened.append(1))
    window._go(0)
    assert opened == [1]


@pytest.mark.parametrize(
    ("flag", "expected"),
    [
        ("--version", f"epy_books {__version__}"),
        ("--unregister", "no document type registration"),
        ("--register", "claims no document type"),
    ],
)
def test_main_commands(capsys, flag, expected):
    assert main([flag]) == 0
    assert expected in capsys.readouterr().out


def test_main_runs_the_event_loop_and_opens_files(monkeypatch, manifest):
    opened = []
    monkeypatch.setattr(app_module, "apply_chrome", lambda app: None)
    monkeypatch.setattr(
        BookWindow, "open_path", lambda self, p: opened.append(p)
    )
    monkeypatch.setattr(QApplication, "exec", lambda *a: 7)
    assert main([str(manifest)]) == 7
    assert opened == [str(manifest)]


def test_main_creates_the_application_when_none_exists(monkeypatch):
    class FakeApp:
        created: list = []

        @staticmethod
        def instance():
            return None

        def __init__(self, argv):
            FakeApp.created.append(argv)

        def exec(self):
            return 3

    monkeypatch.setattr(app_module, "QApplication", FakeApp)
    monkeypatch.setattr(app_module, "apply_chrome", lambda app: None)
    assert main([]) == 3
    assert len(FakeApp.created) == 1


def test_guide_step_outside_the_guide_is_refused(window, manifest):
    window.open_path(manifest)
    with pytest.raises(IndexError):
        window._go(9)


def test_insert_diagram_action_needs_a_tab_and_forwards_to_it(
    window, manifest, monkeypatch
):
    window.insert_diagram_action.trigger()
    window.open_path(manifest)
    calls: list[str] = []
    monkeypatch.setattr(
        window._current_tab(), "insert_diagram", lambda: calls.append("hit")
    )
    window.insert_diagram_action.trigger()
    assert calls == ["hit"]
    assert window.insert_diagram_action.text() == "Insertar diagrama..."
