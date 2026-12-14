from __future__ import annotations

import pytest

from epy_books._core import _i18n


def test_language_switch_notifies_once_per_change():
    seen: list[str] = []
    _i18n.on_language_changed(lambda: seen.append(_i18n.current_language()))
    _i18n.set_language("en")
    _i18n.set_language("en")
    _i18n.set_language("fr")
    assert seen == ["en"]
    _i18n.set_language("es")
    assert seen == ["en", "es"]
    assert _i18n.current_language() == "es"


@pytest.mark.parametrize(
    ("language", "key", "expected"),
    [
        ("en", "app", "ePy Books"),
        ("en", "open", "Open book"),
        ("en", "Validate", "Validate"),
        ("es", "open", "Abrir libro"),
        ("es", "validate", "Validar"),
        ("es", "Validate", "Validar"),
        ("es", "Design updated.", "Diseño actualizado."),
        ("es", "not in the catalog", "not in the catalog"),
    ],
)
def test_tr_returns_the_catalog_text(language, key, expected):
    _i18n.set_language(language)
    assert _i18n.tr(key) == expected


@pytest.mark.parametrize(
    ("language", "expected"),
    [("es", "No se pudo abrir: x"), ("en", "Could not open: x")],
)
def test_tr_formats_the_values(language, expected):
    _i18n.set_language(language)
    assert _i18n.tr("Could not open: {error}", {"error": "x"}) == expected


def test_every_spanish_text_keeps_its_accents():
    broken = ("Diseno", "Pagina", "Indice", "analitico", "Validacion")
    for text in _i18n._ES.values():
        assert not any(word in text for word in broken), text
