from __future__ import annotations

import pytest

from epy_books import available_designs, get_design
from epy_books._core._loader import read_epyson
from epy_books.epy_suite_connect._adapters import docs_bridge

_ROWS = read_epyson("designs")["designs"]


def test_header_names_the_file():
    assert read_epyson("designs")["setting_id"] == "designs"


def test_every_row_is_listed_by_the_catalog():
    assert [row["id"] for row in _ROWS] == [
        item[0] for item in available_designs("es")
    ]


@pytest.mark.parametrize("row", _ROWS, ids=[row["id"] for row in _ROWS])
def test_a_row_holds_only_what_the_owner_does_not_publish(row):
    assert set(row) == {"id", "typography"}
    assert not {k for k in row["typography"] if k.endswith("_family")}


@pytest.mark.parametrize("row", _ROWS, ids=[row["id"] for row in _ROWS])
def test_each_design_is_completed_from_the_owner_profile(row):
    design = get_design(row["id"])
    owner = docs_bridge.book_design(row["id"])
    assert design.typography == row["typography"]
    assert design.identity == owner["identity"]
    assert design.description == owner["description"]
    assert design.page == owner["page"]
    assert design.margins == owner["margins"]
    assert design.components == owner["components"]
    assert set(design.margins) == {
        "top_in",
        "bottom_in",
        "inside_in",
        "outside_in",
        "mirror",
    }
    assert {"running_head", "index"} <= set(design.components)


def test_every_design_names_an_identity_the_owner_publishes():
    known = set(docs_bridge.list_identities())
    assert {get_design(row["id"]).identity for row in _ROWS} <= known


def test_design_names_are_the_owners_in_both_languages():
    assert dict(available_designs("es"))["law"] == "Derecho"
    assert dict(available_designs("en"))["law"] == "Law"
    english = dict(available_designs("en"))
    assert english["aec_engineering"] == "AEC Engineering"


def test_a_design_the_owner_has_no_profile_for_is_refused(monkeypatch):
    from epy_books._core import _catalog

    monkeypatch.setattr(
        _catalog,
        "_rows",
        lambda name, key: [{"id": "ghost", "typography": {}}],
    )
    with pytest.raises(KeyError, match="no book profile 'book_ghost'"):
        _catalog.list_designs()
