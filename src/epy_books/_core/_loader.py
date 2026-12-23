"""Read the ``.epyson`` catalogs and the declared assets of ``_config``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from epy_kepygit.epy_suite_connect import ConfigStore

_HEADER_KEYS = ("version", "description", "audit_status")


def config_dir() -> Path:
    """Return the package directory that holds the ``.epyson`` catalogs."""
    return Path(__file__).resolve().parent.parent / "_config"


def _store() -> ConfigStore:
    """Return the overlaid view of the ``_config`` folder."""
    return ConfigStore("epy_books", config_dir())


def read_epyson(name: str) -> dict[str, Any]:
    """Read one bundled catalog or asset manifest and validate its header.

    The file is read through epy_kepygit's store, which applies the user
    overlay and refuses, by name, a file whose first key is not
    ``<singular of its folder>_id`` equal to its stem. The standard header
    keys are checked here.
    """
    matches = sorted(config_dir().glob(f"*/{name}.epyson"))
    if not matches:
        raise FileNotFoundError(
            f"no {name}.epyson under {config_dir()} (one level-2 folder "
            "must hold it)"
        )
    data = _store().read_config(matches[0].parent.name, name)
    for key in _HEADER_KEYS:
        if key not in data:
            raise ValueError(f"{name}.epyson is missing {key!r}")
    return data


def asset_path(theme: str, name: str) -> Path:
    """Return one declared asset, refusing a missing file by name."""
    path = config_dir() / theme / name
    if not path.is_file():
        raise FileNotFoundError(f"missing bundled asset {theme}/{name}")
    return path
