from __future__ import annotations

import pytest

from epy_books import (
    BookProfile,
    DesignSpec,
    available_designs,
    available_profiles,
    get_design,
    get_profile,
)
from epy_books._core import (
    _catalog,
)


def test_profiles_are_available():
    profiles = available_profiles()
    assert ("et_submission", "Editorial Tecnologica del TEC") in profiles
    assert any(item[0] == "aec_ingenieria" for item in profiles)


def test_designs_are_available():
    designs = available_designs()
    assert any(item[0] == "aec_ingenieria" for item in designs)


def test_get_profile_returns_typed_object():
    profile = get_profile("et_submission")
    assert profile.manuscript["font_family"] == "Arial"
    assert profile.validation["require_ai_declaration"] is True


def test_get_design_returns_typed_object():
    design = get_design("aec_ingenieria")
    assert isinstance(design, DesignSpec)
    assert design.page_size == (8.5, 11.0)
    assert design.mirrored is True


def test_unknown_ids_name_the_failure():
    with pytest.raises(KeyError):
        get_profile("does-not-exist")
    with pytest.raises(KeyError):
        get_design("does-not-exist")


def test_catalog_validation_and_rows(monkeypatch):
    with pytest.raises(ValueError):
        BookProfile.from_row(
            {"id": "x", "name": " ", "output_formats": ["pdf"]}
        )
    profile = get_profile("et_submission")
    assert profile.get("missing", "d") == "d"
    with pytest.raises(ValueError):
        DesignSpec.from_row(
            {
                "id": "x",
                "name": " ",
                "identity": "academic",
                "page": {"width_in": 1, "height_in": 1},
                "typography": {"body_size_pt": 10},
            }
        )
    monkeypatch.setattr(_catalog, "read_epyson", lambda name: {"profiles": {}})
    with pytest.raises(ValueError):
        _catalog.list_profiles()


def test_profile_validation_errors():
    with pytest.raises(ValueError):
        BookProfile.from_row(
            {"id": "", "name": "x", "output_formats": ["pdf"]}
        )
    with pytest.raises(ValueError):
        BookProfile.from_row({"id": "x", "name": "x", "output_formats": []})
    with pytest.raises(ValueError):
        BookProfile.from_row(
            {
                "id": "x",
                "name": "x",
                "output_formats": ["docx"],
                "manuscript": {},
            }
        )


def test_design_validation_errors():
    with pytest.raises(ValueError):
        DesignSpec.from_row({"id": "", "name": "x", "identity": "academic"})
    with pytest.raises(ValueError):
        DesignSpec.from_row(
            {
                "id": "x",
                "name": "x",
                "identity": "academic",
                "page": {"width_in": 0, "height_in": 1},
            }
        )
    with pytest.raises(ValueError):
        DesignSpec.from_row(
            {
                "id": "x",
                "name": "x",
                "identity": "academic",
                "page": {"width_in": 1, "height_in": 1},
                "margins": {"top_in": -1},
                "typography": {"body_size_pt": 10},
            }
        )
    with pytest.raises(ValueError):
        DesignSpec.from_row(
            {
                "id": "x",
                "name": "x",
                "identity": "academic",
                "page": {"width_in": 1, "height_in": 1},
                "typography": {"body_size_pt": 0},
            }
        )
