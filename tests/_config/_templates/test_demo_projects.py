from __future__ import annotations

import json

import pytest

from epy_books._core._loader import asset_path, read_manifest

_DEMOS = read_manifest("demo_projects")["demos"]


def test_header_names_the_file():
    assert read_manifest("demo_projects")["manifest_id"] == "demo_projects"


def test_one_demo_per_language():
    assert sorted(_DEMOS) == ["en", "es"]


@pytest.mark.parametrize("language", sorted(_DEMOS))
def test_each_demo_declares_a_manifest_and_ships_every_file(language):
    files = _DEMOS[language]
    entry = read_manifest("demo_projects")["manifest_file"]
    assert entry in files.values()
    for name in files:
        assert asset_path("_templates", name).is_file()


@pytest.mark.parametrize("language", sorted(_DEMOS))
def test_each_chapter_source_is_a_declared_target(language):
    files = _DEMOS[language]
    entry = read_manifest("demo_projects")["manifest_file"]
    source = next(name for name, target in files.items() if target == entry)
    book = json.loads(
        asset_path("_templates", source).read_text(encoding="utf-8")
    )
    targets = set(files.values())
    for chapter in book["capitulos"]:
        assert chapter["fuente"] in targets
