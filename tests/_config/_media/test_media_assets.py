from __future__ import annotations

import pytest

from epy_books._core._loader import asset_path, read_manifest

_BRANDING = read_manifest("media_assets")["branding"]


def test_header_names_the_file():
    assert read_manifest("media_assets")["manifest_id"] == "media_assets"


@pytest.mark.parametrize("name", _BRANDING)
def test_each_declared_mark_ships(name):
    assert asset_path("_media", name).stat().st_size > 0
