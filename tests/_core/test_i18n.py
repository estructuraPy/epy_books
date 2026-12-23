from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import epy_books
from epy_books._core import _i18n


def test_language_switch_notifies_once_per_change():
    seen: list[str] = []
    translator = _i18n.TRANSLATOR
    translator.on_language_changed(
        lambda: seen.append(translator.current_language())
    )
    _i18n.TRANSLATOR.set_language("en")
    _i18n.TRANSLATOR.set_language("en")
    _i18n.TRANSLATOR.set_language("fr")
    assert seen == ["en"]
    _i18n.TRANSLATOR.set_language("es")
    assert seen == ["en", "es"]
    assert _i18n.TRANSLATOR.current_language() == "es"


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
    _i18n.TRANSLATOR.set_language(language)
    assert _i18n.TRANSLATOR.tr(key) == expected


@pytest.mark.parametrize(
    ("language", "expected"),
    [("es", "No se pudo abrir: x"), ("en", "Could not open: x")],
)
def test_tr_formats_the_values(language, expected):
    _i18n.TRANSLATOR.set_language(language)
    translated = _i18n.TRANSLATOR.tr("Could not open: {error}", {"error": "x"})
    assert translated == expected


def test_every_spanish_text_keeps_its_accents():
    broken = ("Diseno", "Pagina", "Indice", "analitico", "Validacion")
    for text in _i18n._ES.values():
        assert not any(word in text for word in broken), text


# Owner rule: no spelling mistakes in any UI string, accents included.
# These are unaccented spellings of Spanish words that need an accent.
_UNACCENTED_FORMS = frozenset(
    {
        "ademas", "analisis", "analitico", "angulo", "ano", "anos",
        "aplicacion", "aqui", "articulo", "atras", "basico",
        "calculo", "capitulo", "capitulos", "codigo", "composicion",
        "configuracion", "contrasena", "creacion", "decision",
        "declaracion", "descripcion", "dialogo", "dialogos", "dias",
        "disenar", "diseno", "disenos", "ecuacion", "edicion",
        "ejecucion", "espanol", "exportacion", "facil", "formula",
        "funcion", "grafico", "graficos", "guia", "indice",
        "informacion", "ingenieria", "margenes", "maximo", "metodo",
        "metrica", "metricas", "minimo", "numero", "opcion",
        "operacion", "paginas", "practico", "presentacion",
        "produccion", "publicacion", "raiz", "rapido", "relacion",
        "revision", "seccion", "seleccion", "simbolo", "solucion",
        "tamano", "tambien", "tecnica", "tecnico", "titulo",
        "titulos", "ultima", "ultimo", "util", "vacio", "validacion",
        "version",
    }
)  # fmt: skip
_PLACEHOLDER = re.compile(r"\{[^}]*\}")
_WORD = re.compile(r"[^\W\d_]+")
_LOST_ACCENT = re.compile(r"[A-Za-z]\?[A-Za-z]|\ufffd")


def _orthography_offenders(text: str) -> list[str]:
    """Return the unaccented forms (or lost-accent marks) found in ``text``."""
    found = sorted(
        {w.lower() for w in _WORD.findall(_PLACEHOLDER.sub(" ", text))}
        & _UNACCENTED_FORMS
    )
    if _LOST_ACCENT.search(text):
        found.append("?")
    return found


def test_spanish_catalogue_has_no_unaccented_forms() -> None:
    offenders = {
        key: bad
        for key, value in _i18n._ES.items()
        if isinstance(value, str) and (bad := _orthography_offenders(value))
    }
    assert offenders == {}


def _template_text(entry: Path) -> str:
    """Return the prose of a template; a manifest contributes values only."""
    raw = entry.read_text(encoding="utf-8")
    if not entry.name.endswith(".json"):
        return raw
    values: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, str):
            if not node.endswith(".md"):  # file names are identifiers
                values.append(node)
        elif isinstance(node, dict):
            for item in node.values():
                walk(item)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(json.loads(raw))
    return "\n".join(values)


def test_spanish_templates_have_no_unaccented_forms() -> None:
    folder = Path(epy_books.__file__).parent / "_config" / "_templates"
    offenders = {
        entry.name: bad
        for entry in folder.iterdir()
        if "_es" in entry.name and entry.name.endswith((".md", ".json"))
        if (bad := _orthography_offenders(_template_text(entry)))
    }
    assert offenders == {}
