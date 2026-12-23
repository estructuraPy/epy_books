from __future__ import annotations

import pytest

import epy_books
from epy_books._core import themes

_NAMES = (
    "Book",
    "BookProfile",
    "DesignSpec",
    "PreflightResult",
    "Severity",
    "ValidationResult",
    "Warning",
    "available_profiles",
    "available_designs",
    "get_profile",
    "get_design",
    "get_theme",
    "themes",
)


@pytest.mark.parametrize("name", _NAMES)
def test_public_name_is_exported(name):
    assert name in epy_books.__all__
    assert getattr(epy_books, name) is not None


def test_version_is_published():
    assert epy_books.__version__


def test_theme_surface_resolves_lazily():
    assert epy_books.themes is themes
    theme = epy_books.get_theme("aec_engineering")
    assert theme["design_id"] == "aec_engineering"


def test_unknown_attribute_is_refused():
    with pytest.raises(AttributeError, match="no attribute 'nothing'"):
        epy_books.nothing  # noqa: B018 - the access itself is the call
