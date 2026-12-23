from __future__ import annotations

import json
from pathlib import Path

import pytest

from epy_books._core import _loader


def _write(root: Path, name: str, payload: object) -> None:
    folder = root / "_themes"
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.epyson").write_text(
        json.dumps(payload), encoding="utf-8"
    )


def _header(value: str, id_key: str = "theme_id") -> dict[str, str]:
    return {
        id_key: value,
        "version": "1",
        "description": "x",
        "audit_status": "n_a",
    }


@pytest.fixture
def config(tmp_path, monkeypatch) -> Path:
    shipped = tmp_path / "shipped"
    shipped.mkdir()
    monkeypatch.setattr(_loader, "config_dir", lambda: shipped)
    monkeypatch.setenv("EPY_BOOKS_CONFIG_HOME", str(tmp_path / "home"))
    return shipped


def test_config_dir_names_the_bundled_folder():
    assert _loader.config_dir().name == "_config"
    assert _loader.config_dir().is_dir()


def test_reads_a_valid_file(config):
    _write(config, "good", _header("good"))
    assert _loader.read_epyson("good")["theme_id"] == "good"


def test_every_bundled_file_opens_with_the_id_key_of_its_folder(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("EPY_BOOKS_CONFIG_HOME", str(tmp_path))
    names = sorted(p.stem for p in _loader.config_dir().glob("*/*.epyson"))

    assert names
    for name in names:
        assert _loader.read_epyson(name)


def test_rejects_a_non_object(config):
    _write(config, "bad", [])
    with pytest.raises(LookupError, match="JSON object"):
        _loader.read_epyson("bad")


def test_rejects_a_file_without_the_id_key_of_its_folder(config):
    _write(config, "bad", _header("bad", id_key="config_id"))
    with pytest.raises(LookupError, match="must start with theme_id='bad'"):
        _loader.read_epyson("bad")


def test_rejects_an_id_that_differs_from_the_file_name(config):
    _write(config, "bad", _header("other"))
    with pytest.raises(LookupError, match="must start with theme_id='bad'"):
        _loader.read_epyson("bad")


def test_rejects_a_missing_header_key(config):
    _write(config, "bad", {"theme_id": "bad"})
    with pytest.raises(ValueError, match="is missing 'version'"):
        _loader.read_epyson("bad")


def test_missing_file_is_named(tmp_path, monkeypatch):
    monkeypatch.setattr(_loader, "config_dir", lambda: tmp_path)
    with pytest.raises(FileNotFoundError, match="nothing.epyson"):
        _loader.read_epyson("nothing")


def test_asset_path_resolves_a_bundled_file_and_names_a_missing_one():
    assert _loader.asset_path("_templates", "demo_en_Frontmatter.md").is_file()
    with pytest.raises(FileNotFoundError, match="_templates/none.md"):
        _loader.asset_path("_templates", "none.md")
