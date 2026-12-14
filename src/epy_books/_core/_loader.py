"""Read the ``.epyson`` catalogs and the declared assets of ``_config``."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_REQUIRED_KEYS = ("config_id", "version", "description", "audit_status")
_MANIFEST_KEYS = ("manifest_id", "version", "description", "audit_status")


def config_dir() -> Path:
    """Return the package directory that holds the ``.epyson`` catalogs."""
    return Path(__file__).resolve().parent.parent / "_config"


def _find(name: str, suffix: str) -> Path:
    matches = sorted(config_dir().glob(f"*/{name}{suffix}"))
    if not matches:
        raise FileNotFoundError(
            f"no {name}{suffix} under {config_dir()} (one level-2 folder "
            "must hold it)"
        )
    return matches[0]


def _read_json(path: Path, id_key: str, required: tuple[str, ...]) -> Any:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    for key in required:
        if key not in data:
            raise ValueError(f"{path.name} is missing {key!r}")
    if data[id_key] != path.stem:
        raise ValueError(
            f"{path.name} declares {id_key}={data[id_key]!r}; "
            f"expected {path.stem!r}"
        )
    return data


def read_epyson(name: str) -> dict[str, Any]:
    """Read one bundled catalog and validate its standard header."""
    return _read_json(_find(name, ".epyson"), "config_id", _REQUIRED_KEYS)


def read_manifest(name: str) -> dict[str, Any]:
    """Read one asset manifest and validate its standard header."""
    return _read_json(_find(name, ".epyson"), "manifest_id", _MANIFEST_KEYS)


def asset_path(theme: str, name: str) -> Path:
    """Return one declared asset, refusing a missing file by name."""
    path = config_dir() / theme / name
    if not path.is_file():
        raise FileNotFoundError(f"missing bundled asset {theme}/{name}")
    return path
