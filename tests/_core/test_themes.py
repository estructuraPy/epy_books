from __future__ import annotations

import pytest

from epy_books._core import themes


def test_names_list_every_design():
    assert "aec_ingenieria" in themes.names()


def test_get_returns_the_design_mapping():
    assert themes.get("aec_ingenieria")["design_id"] == "aec_ingenieria"
    assert themes.get()["design_id"] == "aec_ingenieria"


def test_unknown_theme_is_refused():
    with pytest.raises(KeyError, match="unknown theme 'missing'"):
        themes.get("missing")
