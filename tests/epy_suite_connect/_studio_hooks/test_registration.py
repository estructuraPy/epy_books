from __future__ import annotations

import pytest

from epy_books.epy_suite_connect._studio_hooks import _registration
from epy_books.epy_suite_connect._studio_hooks._manifest import StudioManifest


def _use(monkeypatch, mode: str) -> None:
    types = () if mode == "none" else ("md",)
    entry = StudioManifest("x", "X", "", "", mode, types, entry_point="e")
    monkeypatch.setattr(_registration, "manifest", lambda: entry)


def test_the_bundled_application_claims_no_type():
    assert _registration.register([]) == [
        "epy_books: claims no document type; registered in Studio as an "
        "application."
    ]
    assert _registration.unregister() == [
        "epy_books: no document type registration to remove."
    ]
    assert _registration.launch_hint() == {
        "app_id": "epy_books",
        "entry_point": "epy_books._design._widgets.app",
    }


@pytest.mark.parametrize(
    ("argv", "mode"),
    [(None, "openwith"), ([], "openwith"), (["--as-default"], "default")],
)
def test_register_names_the_mode(monkeypatch, argv, mode):
    _use(monkeypatch, "openwith")
    assert _registration.register(argv) == [f"x: registers md as {mode}."]


def test_unregister_removes_a_claimed_registration(monkeypatch):
    _use(monkeypatch, "openwith")
    assert _registration.unregister() == ["x: registration removed."]
