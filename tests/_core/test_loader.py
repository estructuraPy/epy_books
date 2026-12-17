from __future__ import annotations

import json
from pathlib import Path

import pytest

from epy_books._core import _loader

_HEADERS = {
    "config_id": ("config_id", _loader.read_epyson),
    "manifest_id": ("manifest_id", _loader.read_manifest),
}


def _write(root: Path, name: str, payload: object) -> None:
    folder = root / "_theme"
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.epyson").write_text(
        json.dumps(payload), encoding="utf-8"
    )


def _header(id_key: str, value: str) -> dict[str, str]:
    return {
        id_key: value,
        "version": "1",
        "description": "x",
        "audit_status": "n_a",
    }


def test_config_dir_names_the_bundled_folder():
    assert _loader.config_dir().name == "_config"
    assert _loader.config_dir().is_dir()


@pytest.mark.parametrize("id_key", sorted(_HEADERS))
def test_reads_a_valid_file(tmp_path, monkeypatch, id_key):
    reader = _HEADERS[id_key][1]
    monkeypatch.setattr(_loader, "config_dir", lambda: tmp_path)
    _write(tmp_path, "good", _header(id_key, "good"))
    assert reader("good")[id_key] == "good"


@pytest.mark.parametrize("id_key", sorted(_HEADERS))
def test_rejects_a_non_object(tmp_path, monkeypatch, id_key):
    reader = _HEADERS[id_key][1]
    monkeypatch.setattr(_loader, "config_dir", lambda: tmp_path)
    _write(tmp_path, "bad", [])
    with pytest.raises(ValueError, match="JSON object"):
        reader("bad")


@pytest.mark.parametrize("id_key", sorted(_HEADERS))
def test_rejects_a_missing_header_key(tmp_path, monkeypatch, id_key):
    reader = _HEADERS[id_key][1]
    monkeypatch.setattr(_loader, "config_dir", lambda: tmp_path)
    _write(tmp_path, "bad", {})
    with pytest.raises(ValueError, match="is missing"):
        reader("bad")


@pytest.mark.parametrize("id_key", sorted(_HEADERS))
def test_rejects_an_id_that_differs_from_the_file_name(
    tmp_path, monkeypatch, id_key
):
    reader = _HEADERS[id_key][1]
    monkeypatch.setattr(_loader, "config_dir", lambda: tmp_path)
    _write(tmp_path, "bad", _header(id_key, "other"))
    with pytest.raises(ValueError, match="expected 'bad'"):
        reader("bad")


def test_missing_file_is_named(tmp_path, monkeypatch):
    monkeypatch.setattr(_loader, "config_dir", lambda: tmp_path)
    with pytest.raises(FileNotFoundError, match="nothing.epyson"):
        _loader.read_epyson("nothing")


def test_asset_path_resolves_a_bundled_file_and_names_a_missing_one():
    assert _loader.asset_path("_templates", "demo_en_Frontmatter.md").is_file()
    with pytest.raises(FileNotFoundError, match="_templates/none.md"):
        _loader.asset_path("_templates", "none.md")
