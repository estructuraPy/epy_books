from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from epy_books import Book
from epy_books._core import (
    _archive,
)
from epy_books._core._archive import (
    ArchiveError,
    Manifest,
    _members,
    _rebase_manifest,
    _stored_attachments,
    pack,
    read_manifest,
    unpack,
    verify,
)
from epy_books._core._store import BookStore


def test_archive_detects_missing_and_extra_members(tmp_path: Path):
    project = tmp_path / "p"
    project.mkdir()
    store = BookStore(project / "s.kepy", create=True)
    store.upsert_document("a.md", "A", "texto")
    store.close()
    archive = tmp_path / "s.zepy"
    pack(project / "s.kepy", archive)
    with zipfile.ZipFile(archive, "a") as handle:
        handle.writestr("extra.txt", "x")
    assert verify(archive)


def test_archive_refuses_missing_store(tmp_path: Path):
    bad = tmp_path / "bad.zepy"
    bad.write_text("no", encoding="utf-8")
    import pytest

    with pytest.raises(ArchiveError):
        pack(tmp_path / "missing.kepy", bad)


def test_unpack_refuses_existing_destination(tmp_path: Path):
    project = tmp_path / "p"
    project.mkdir()
    store = BookStore(project / "s.kepy", create=True)
    store.upsert_document("a.md", "A", "texto")
    store.close()
    archive = tmp_path / "s.zepy"
    pack(project / "s.kepy", archive)
    import pytest

    with pytest.raises(ArchiveError):
        unpack(archive, tmp_path)


def test_unpack_rebases_manifest(project: Path, tmp_path: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    store = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(store)
    archive = tmp_path / "Libro_Prueba.zepy"
    pack(store, archive)
    unpacked = unpack(archive, tmp_path / "restored")
    reopened = Book.from_file(unpacked)
    assert reopened.manifest.project_root == unpacked.parent
    assert "Texto del capitulo" in str(reopened._bodies())


def test_archive_round_trip(tmp_path: Path):
    project = tmp_path / "proyecto"
    project.mkdir()
    store = BookStore(project / "libro.kepy", create=True)
    store.upsert_document("c1.md", "Capitulo", "texto", message="import")
    attachment = project / "figura.txt"
    attachment.write_text("figura", encoding="utf-8")
    store.attach(str(attachment), role="figure")
    store.close()
    archive = tmp_path / "libro.zepy"
    manifest = pack(project / "libro.kepy", archive)
    assert manifest.store == "libro.kepy"
    assert archive.is_file()
    assert read_manifest(archive).project == "proyecto"
    assert verify(archive) == []
    restored = unpack(archive, tmp_path / "salida")
    assert restored.is_file()
    assert BookStore(restored).documents()[0]["body"] == "texto"


def test_archive_digest_and_corrupt_unpack(tmp_path):
    project = tmp_path / "p"
    project.mkdir()
    store = BookStore(project / "s.kepy", create=True)
    store.upsert_document("a.md", "A", "uno")
    attachment = project / "x.txt"
    attachment.write_text("x", encoding="utf-8")
    store.attach(str(attachment), role="figure")
    store.close()
    archive = tmp_path / "s.zepy"
    pack(project / "s.kepy", archive)
    with zipfile.ZipFile(archive) as handle:
        entries = {name: handle.read(name) for name in handle.namelist()}
    corrupt = tmp_path / "corrupt.zepy"
    with zipfile.ZipFile(corrupt, "w") as handle:
        for name, data in entries.items():
            if name == "x.txt":
                data = b"y" + data[1:]
            handle.writestr(name, data)
    assert verify(corrupt)
    with pytest.raises(_archive.ArchiveError):
        unpack(corrupt, tmp_path / "restored")


def test_rebase_empty_root(tmp_path):
    store = BookStore(tmp_path / "s.kepy", create=True)
    store.set_meta("manifest_json", json.dumps({"project_root": ""}))
    store.close()
    _archive._rebase_manifest(tmp_path / "s.kepy", tmp_path)


def test_archive_manifest_and_member_branches(tmp_path):
    manifest = Manifest("P", "s.kepy", "now", {"a": {"bytes": 2}})
    assert manifest.total_bytes == 2
    root = tmp_path / "root"
    root.mkdir()
    store = root / "s.kepy"
    store.write_text("x", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("x", encoding="utf-8")
    hidden = root / ".git" / "x"
    hidden.parent.mkdir()
    hidden.write_text("x", encoding="utf-8")
    found = _members(root, store, [store, outside, hidden])
    assert found == [(outside, "outside.txt")]
    bad = tmp_path / "bad.db"
    bad.write_bytes(b"not sqlite")
    assert _stored_attachments(bad) == []


def test_archive_pack_cleanup_and_verify_branches(tmp_path, monkeypatch):
    project = tmp_path / "p"
    project.mkdir()
    store = BookStore(project / "s.kepy", create=True)
    store.upsert_document("a.md", "A", "uno")
    store.close()
    archive = tmp_path / "s.zepy"
    pack(project / "s.kepy", archive)
    manifest = read_manifest(archive)
    assert manifest.total_bytes > 0

    original = _archive._members

    def explode(*args):
        raise RuntimeError("x")

    monkeypatch.setattr(_archive, "_members", explode)
    with pytest.raises(RuntimeError):
        pack(project / "s.kepy", tmp_path / "bad.zepy")
    assert not (tmp_path / "bad.zepy.part").exists()
    monkeypatch.setattr(_archive, "_members", original)

    with zipfile.ZipFile(archive) as handle:
        entries = {name: handle.read(name) for name in handle.namelist()}
    extra = tmp_path / "extra.zepy"
    with zipfile.ZipFile(extra, "w") as handle:
        for name, data in entries.items():
            handle.writestr(name, data)
        handle.writestr("extra.txt", "x")
    assert verify(extra)
    missing = tmp_path / "missing.zepy"
    with zipfile.ZipFile(missing, "w") as handle:
        for name, data in entries.items():
            if name != "s.kepy":
                handle.writestr(name, data)
    assert verify(missing)
    corrupted = tmp_path / "corrupt.zepy"
    with zipfile.ZipFile(corrupted, "w") as handle:
        for name, data in entries.items():
            handle.writestr(name, b"x" if name == "s.kepy" else data)
    assert verify(corrupted)


def test_archive_unpack_errors_and_rebase(tmp_path):
    archive = tmp_path / "bad.zepy"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr(
            "zepy.json",
            json.dumps(
                {
                    "project": "P",
                    "store": "missing.kepy",
                    "written_at": "now",
                    "files": {},
                }
            ),
        )
    with pytest.raises(ArchiveError):
        unpack(archive, tmp_path)
    store = BookStore(tmp_path / "s.kepy", create=True)
    store.set_meta("manifest_json", "{}")
    store.close()
    _rebase_manifest(tmp_path / "s.kepy", tmp_path)
    store = BookStore(tmp_path / "s.kepy")
    store.set_meta(
        "manifest_json",
        json.dumps({"project_root": str(tmp_path / "old"), "chapters": []}),
    )
    store.close()
    _rebase_manifest(tmp_path / "s.kepy", tmp_path)


def test_archive_errors(tmp_path: Path):
    bad = tmp_path / "bad.zepy"
    bad.write_text("not a zip", encoding="utf-8")
    with pytest.raises(ArchiveError):
        read_manifest(bad)
    with pytest.raises(ArchiveError):
        unpack(bad, tmp_path)
