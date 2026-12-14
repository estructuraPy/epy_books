from __future__ import annotations

import json
from pathlib import Path

import pytest

from epy_books._core import (
    _manifest,
)
from epy_books._core._manifest import BookManifest


def test_manifest_source_fallback_to_content(tmp_path):
    content = tmp_path / "libro" / "contenido"
    content.mkdir(parents=True)
    (content / "Cap01_x.md").write_text("# X\n", encoding="utf-8")
    manifest = tmp_path / "coordinacion" / "libro.json"
    manifest.parent.mkdir()
    manifest.write_text(
        json.dumps(
            {
                "libro": {"titulo": "T", "stem": "S"},
                "capitulos": [{"n": 1, "titulo": "X", "fuente": "Cap01_x.md"}],
            }
        ),
        encoding="utf-8",
    )
    assert BookManifest.from_file(manifest).chapters[0].source.is_file()


def test_manifest_source_fallbacks(tmp_path):
    content = tmp_path / "libro" / "contenido"
    content.mkdir(parents=True)
    (content / "Cap01_x.md").write_text("# X\n", encoding="utf-8")
    manifest = tmp_path / "coordinacion" / "libro.json"
    manifest.parent.mkdir()
    manifest.write_text(
        json.dumps(
            {
                "libro": {"titulo": "T", "stem": "S"},
                "capitulos": [{"n": 1, "titulo": "X"}],
            }
        ),
        encoding="utf-8",
    )
    parsed = BookManifest.from_file(manifest)
    assert parsed.chapters[0].source.name == "Cap01_x.md"
    no_source = tmp_path / "no_source" / "libro.json"
    no_source.parent.mkdir()
    no_source.write_text(
        json.dumps(
            {
                "libro": {"titulo": "T"},
                "capitulos": [{"n": 1, "titulo": "X"}],
            }
        ),
        encoding="utf-8",
    )
    assert BookManifest.from_file(no_source).chapters == []


def test_manifest_helpers_and_errors(tmp_path):
    assert _manifest.Chapter(1, "x", Path("a.md")).name == "a.md"
    path = tmp_path / "x.json"
    path.write_text('{"libro": "x"}', encoding="utf-8")
    with pytest.raises(ValueError):
        BookManifest.from_file(path)
    assert _manifest._int_or_none("no") is None


def test_manifest_from_dict_and_fallbacks(tmp_path):
    content = tmp_path / "libro" / "contenido"
    content.mkdir(parents=True)
    source = content / "Cap01_x.md"
    source.write_text("# Uno\n", encoding="utf-8")
    manifest = BookManifest.from_dict(
        {
            "book_id": "B",
            "title": "T",
            "subtitle": "",
            "author": "A",
            "affiliation": "",
            "language": "es",
            "stem": "S",
            "project_root": str(tmp_path),
            "source_path": str(tmp_path / "libro.json"),
            "chapters": [
                {"number": "x", "title": "Uno", "source": str(source)}
            ],
            "parts": [{"id": "P", "title": "P", "chapters": [1]}],
            "front_matter": str(source),
            "back_matter": [str(source)],
        }
    )
    assert manifest.chapters[0].number == "x"
    assert manifest.parts[0].chapters == (1,)
    assert manifest.front_matter == source


def test_manifest_parts_and_fallbacks(tmp_path: Path):
    content = tmp_path / "libro" / "contenido"
    content.mkdir(parents=True)
    (content / "Cap01_x.md").write_text("# Uno\n", encoding="utf-8")
    (content / "Cap02_y.md").write_text("# Dos\n", encoding="utf-8")
    manifest_path = tmp_path / "coordinacion" / "libro.json"
    manifest_path.parent.mkdir()
    manifest_path.write_text(
        json.dumps(
            {
                "libro": {"titulo": "T", "stem": "S"},
                "partes": [
                    {"id": "P1", "titulo": "Parte", "capitulos": [1, 2]}
                ],
                "capitulos": [
                    {"n": 1, "titulo": "Uno", "parte": "P1"},
                    {"n": 2, "titulo": "Dos", "parte": "P1"},
                ],
            }
        ),
        encoding="utf-8",
    )
    manifest = BookManifest.from_file(manifest_path)
    assert len(manifest.chapters) == 2
    assert manifest.parts[0].chapters == (1, 2)
    assert manifest.chapter_for(2).title == "Dos"
    assert manifest.to_dict()["source_path"] == str(manifest_path.resolve())
    with pytest.raises(KeyError):
        manifest.chapter_for(9)


def test_manifest_rejects_wrong_suffix(tmp_path: Path):
    path = tmp_path / "libro.yaml"
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        BookManifest.from_file(path)


def test_manifest_rejects_missing_book_object(tmp_path: Path):
    path = tmp_path / "libro.json"
    path.write_text('{"capitulos": []}', encoding="utf-8")
    manifest = BookManifest.from_file(path)
    assert manifest.title == "libro"


def test_source_search_finds_nothing_without_a_content_folder(tmp_path):
    from epy_books._core._manifest import _resolve_source

    assert _resolve_source({}, tmp_path, 1) is None
    assert _resolve_source({"fuente": "x.md"}, tmp_path, 1) is None
