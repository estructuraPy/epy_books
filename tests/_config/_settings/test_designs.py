from __future__ import annotations

import pytest

from epy_books import available_designs, get_design
from epy_books._core._loader import read_epyson

_ROWS = read_epyson("designs")["designs"]


def test_header_names_the_file():
    assert read_epyson("designs")["config_id"] == "designs"


def test_every_row_is_listed_by_the_catalog():
    assert [row["id"] for row in _ROWS] == [
        item[0] for item in available_designs()
    ]


@pytest.mark.parametrize("row", _ROWS, ids=[row["id"] for row in _ROWS])
def test_each_design_is_complete(row):
    design = get_design(row["id"])
    assert design.name == row["name"]
    assert design.identity == row["identity"]
    assert design.page_size == (
        row["page"]["width_in"],
        row["page"]["height_in"],
    )
    assert set(row["margins"]) >= {
        "top_in",
        "bottom_in",
        "inside_in",
        "outside_in",
        "mirror",
    }
    assert {"running_head", "index"} <= set(row["components"])
    assert "palette" not in row
    assert not {k for k in row["typography"] if k.endswith("_family")}


def test_every_design_names_an_identity_the_owner_publishes():
    from epy_books.epy_suite_connect._adapters import docs_bridge

    known = set(docs_bridge.list_identities())
    assert {row["identity"] for row in _ROWS} <= known
