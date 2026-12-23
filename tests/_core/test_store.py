from __future__ import annotations

from pathlib import Path

import pytest

from epy_books._core._store import BookStore, StoreError, is_store


def test_store_rejects_foreign_file(tmp_path: Path):
    foreign = tmp_path / "foreign.kepy"
    foreign.write_bytes(b"not a database")
    assert is_store(foreign) is False
    with pytest.raises(StoreError):
        BookStore(foreign)


def test_attachment_and_design_round_trip(tmp_path: Path):
    store = BookStore(tmp_path / "book.kepy", create=True)
    figure = tmp_path / "fig.png"
    figure.write_bytes(b"image")
    store.attach(str(figure), role="figure")
    assert store.attachments()[0]["role"] == "figure"
    store.set_design("aec_engineering", {"page": {}})
    design = store.design()
    assert design is not None
    assert design["design_id"] == "aec_engineering"
    store.set_publication({"isbn_print": None})
    assert store.publication()["isbn_print"] is None
    store.close()


def test_store_schema_and_attachment_errors(tmp_path):
    path = tmp_path / "s.kepy"
    store = BookStore(path, create=True)
    store.set_meta("kind", "other")
    store.close()
    with pytest.raises(StoreError):
        BookStore(path)
    path2 = tmp_path / "s2.kepy"
    store = BookStore(path2, create=True)
    store.set_meta("schema_version", "99")
    store.close()
    with pytest.raises(StoreError):
        BookStore(path2)
    store = BookStore(tmp_path / "s3.kepy", create=True)
    with pytest.raises(StoreError):
        store.attach(tmp_path / "missing.txt")
    with store:
        assert store is not None
    store.close()


def test_store_requires_existing(tmp_path: Path):
    with pytest.raises(StoreError):
        BookStore(tmp_path / "missing.kepy")


def test_store_version_helpers(tmp_path: Path):
    store = BookStore(tmp_path / "b.kepy", create=True)
    assert store.document("missing") is None
    assert store.versions("missing") == []
    assert store.version("missing", 1) is None
    store.upsert_document("a.md", "A", "uno")
    store.upsert_document("a.md", "A", "uno")
    assert len(store.versions("a.md")) == 1
    assert store.version("a.md", 2) is None
    assert store.design() is None
    assert store.publication() == {}
    store.close()
