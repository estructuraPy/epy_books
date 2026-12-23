from __future__ import annotations

from epy_books import get_design, get_profile
from epy_books._core._loader import read_epyson


def test_header_names_the_file():
    assert read_epyson("settings")["setting_id"] == "settings"


def test_defaults_name_existing_catalog_entries():
    data = read_epyson("settings")
    assert get_profile(data["default_profile"]).id == data["default_profile"]
    assert get_design(data["default_design"]).id == data["default_design"]


def test_suffixes_and_formats():
    data = read_epyson("settings")
    assert data["store_suffix"] == ".kepy"
    assert data["archive_suffix"] == ".zepy"
    assert set(data["output_formats"]) == {"pdf", "docx", "html", "epub"}
    assert data["language"] in {"es", "en"}
