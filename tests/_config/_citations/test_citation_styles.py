from __future__ import annotations

import pytest

from epy_books._core._loader import asset_path, read_manifest

_STYLES = read_manifest("citation_styles")["styles"]


def test_header_names_the_file():
    assert read_manifest("citation_styles")["manifest_id"] == (
        "citation_styles"
    )


@pytest.mark.parametrize("style", sorted(_STYLES))
def test_each_declared_style_sheet_ships(style):
    path = asset_path("_citations", _STYLES[style])
    assert "<style" in path.read_text(encoding="utf-8")
