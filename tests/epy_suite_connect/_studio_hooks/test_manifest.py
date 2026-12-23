from __future__ import annotations

import pytest
from epy_export import epy_suite_connect as owner

from epy_books import epy_suite_connect as door
from epy_books.epy_suite_connect import StudioManifest, manifest


def test_manifest_identity_and_dict():
    entry = manifest()
    assert entry.app_id == "epy_books"
    assert entry.register == "none"
    assert entry.entry_point == "epy_books._design._widgets.app"
    assert entry.as_dict() == {
        "id": "epy_books",
        "display": "ePy Books",
        "description": entry.description,
        "component": "books",
        "register": "none",
        "document_types": [],
        "icon": "_config/_media/epy_books.ico",
        "entry_point": "epy_books._design._widgets.app",
    }


@pytest.mark.parametrize(
    ("mode", "types", "message"),
    [
        ("bad", (), "unknown register mode"),
        ("none", ("md",), "register none claims types"),
    ],
)
def test_manifest_refuses_an_impossible_claim(mode, types, message):
    with pytest.raises(ValueError, match=message):
        StudioManifest("x", "X", "", "", mode, types)


@pytest.mark.parametrize("mode", ["default", "openwith"])
def test_manifest_accepts_a_declared_mode(mode):
    assert StudioManifest("x", "X", "", "", mode, ("md",)).register == mode


def test_the_bundled_icon_exists():
    from epy_books._core._loader import asset_path

    assert asset_path("_media", manifest().icon.rsplit("/", 1)[-1]).is_file()


@pytest.mark.parametrize(
    "name",
    [
        "kepy_content",
        "kepy_diff",
        "kepy_restore",
        "kepy_version_diff",
        "kepy_versions",
    ],
)
def test_the_app_door_publishes_the_owners_kepy_functions(name):
    assert getattr(door, name) is getattr(owner, name)
