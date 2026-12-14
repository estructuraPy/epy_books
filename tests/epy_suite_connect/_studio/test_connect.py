from __future__ import annotations

import pytest

from epy_books.epy_suite_connect import (
    Handoff,
    StudioConnectError,
    available,
    command,
    handoff,
    open_app,
)


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"path": "libro.kepy"}, Handoff("libro.kepy")),
        ({"path": "libro.kepy", "as_default": 1}, Handoff("libro.kepy", True)),
    ],
)
def test_handoff_builds_from_the_payload(payload, expected):
    assert handoff(payload) == expected


@pytest.mark.parametrize("payload", [None, {}, {"path": ""}])
def test_handoff_without_a_path_is_refused(payload):
    with pytest.raises(StudioConnectError, match="no path"):
        handoff(payload)


def test_command_names_the_entry_point():
    assert command() == ["epy_books", "--entry", "epy_books._design._ui.app"]
    assert command("x.y") == ["epy_books", "--entry", "x.y"]


def test_availability_and_no_implicit_handoff():
    assert available() is True
    assert open_app() is None
