from __future__ import annotations

import pytest

from epy_books import available_profiles, get_profile
from epy_books._core._loader import read_epyson

_ROWS = read_epyson("profiles")["profiles"]


def test_header_names_the_file():
    assert read_epyson("profiles")["setting_id"] == "profiles"


def test_every_row_is_listed_by_the_catalog():
    assert [row["id"] for row in _ROWS] == [
        item[0] for item in available_profiles()
    ]


@pytest.mark.parametrize("row", _ROWS, ids=[row["id"] for row in _ROWS])
def test_each_profile_declares_its_outputs(row):
    profile = get_profile(row["id"])
    assert profile.name == row["name"]
    assert list(profile.output_formats) == row["output_formats"]
    assert profile.output_formats


@pytest.mark.parametrize("row", _ROWS, ids=[row["id"] for row in _ROWS])
def test_each_profile_declares_its_imprint(row):
    assert get_profile(row["id"]).imprint == row["imprint"]


def test_only_the_editorial_submission_profile_prints_an_imprint():
    assert {row["id"] for row in _ROWS if row["imprint"]} == {"et_submission"}
