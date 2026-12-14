from __future__ import annotations

from pathlib import Path

import pytest

from epy_books._core._store import BookStore


def test_minigit_tag_without_head(tmp_path):
    store = BookStore(tmp_path / "s.kepy", create=True)
    with pytest.raises(ValueError):
        store.minigit.tag("x")
    store.close()


def test_minigit_commit_diff_and_restore(tmp_path: Path):
    store = BookStore(tmp_path / "book.kepy", create=True)
    store.upsert_document("c1.md", "Capitulo", "uno", message="import")
    first = store.minigit.commit("primera")
    store.upsert_document("c1.md", "Capitulo", "dos", message="edit")
    second = store.minigit.commit("segunda")
    assert first != second
    assert len(store.minigit.log()) == 2
    assert "uno" in store.minigit.diff("c1.md", 1, 2)
    store.minigit.restore(first)
    document = store.document("c1.md")
    assert document is not None
    assert document["body"] == "uno"
    store.close()
