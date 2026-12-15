from __future__ import annotations

import pytest
from epy_export import epy_suite_connect as owner

from epy_books import epy_suite_connect as door

_NAMES = (
    "kepy_content",
    "kepy_diff",
    "kepy_restore",
    "kepy_version_diff",
    "kepy_versions",
)


@pytest.mark.parametrize("name", _NAMES)
def test_the_app_door_publishes_the_owners_kepy_functions(name):
    assert getattr(door, name) is getattr(owner, name)
