from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    """Create a minimal book project with one chapter."""
    content = tmp_path / "libro" / "contenido"
    content.mkdir(parents=True)
    (content / "Frontmatter.md").write_text(
        "# Prologo\n\nTexto del prologo.\n", encoding="utf-8"
    )
    (content / "Cap01_Book01.md").write_text(
        "# Capitulo uno\n\nTexto del capitulo.\n", encoding="utf-8"
    )
    (content / "Referencias.md").write_text(
        "# Referencias\n\n- Referencia uno.\n", encoding="utf-8"
    )
    coordination = tmp_path / "coordinacion"
    coordination.mkdir()
    (coordination / "libro.json").write_text(
        json.dumps(
            {
                "libro": {
                    "codigo": "LIB01",
                    "titulo": "Libro de prueba",
                    "subtitulo": "Piloto",
                    "autor": "Autora de prueba",
                    "stem": "Libro_Prueba",
                    "idioma": "es",
                },
                "capitulos": [
                    {
                        "n": 1,
                        "titulo": "Capitulo uno",
                        "fuente": "libro/contenido/Cap01_Book01.md",
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return tmp_path


@pytest.fixture(scope="session", autouse=True)
def qapp():
    """Provide the one offscreen ``QApplication`` for the whole session."""
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()


@pytest.fixture(autouse=True)
def _drain_deferred_widgets(qapp):
    """Deliver ``deleteLater`` after each test while the application lives."""
    from PySide6.QtCore import QCoreApplication, QEvent

    yield
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    qapp.processEvents()


@pytest.fixture(autouse=True)
def _isolated_settings(tmp_path_factory):
    """Keep ``QSettings`` out of the registry; reset the language state."""
    from epy_export import ORGANIZATION
    from PySide6.QtCore import QSettings

    from epy_books._core import _i18n

    folder = tmp_path_factory.getbasetemp() / "qsettings"
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(folder)
    )
    stale = QSettings(ORGANIZATION, "epy_books")
    stale.clear()
    stale.sync()
    _i18n.TRANSLATOR.language = "es"
    _i18n.TRANSLATOR.observers.clear()
    yield
    _i18n.TRANSLATOR.language = "es"
    _i18n.TRANSLATOR.observers.clear()
