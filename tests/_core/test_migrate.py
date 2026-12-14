from __future__ import annotations

from pathlib import Path

import pytest

from epy_books import Book
from epy_books._core._migrate import main, migrate_project


def test_migration_dry_run_and_apply(project: Path):
    dry = migrate_project(project, dry_run=True)
    assert dry.dry_run is True
    assert dry.store.exists() is False

    result = migrate_project(project)
    assert result.dry_run is False
    assert result.store.is_file()
    assert result.backup is not None and result.backup.is_file()
    assert result.documents >= 1
    reopened = Book.from_file(result.store)
    assert reopened.manifest.title == "Libro de prueba"


def test_migration_from_direct_manifest(tmp_path: Path):
    content = tmp_path / "libro" / "contenido"
    content.mkdir(parents=True)
    (content / "Cap01_x.md").write_text("# C\n\nTexto\n", encoding="utf-8")
    (tmp_path / "libro.json").write_text(
        '{"libro": {"titulo": "T", "autor": "A", "stem": "T"}, '
        '"capitulos": [{"n": 1, "fuente": "libro/contenido/Cap01_x.md"}]}',
        encoding="utf-8",
    )
    result = migrate_project(tmp_path, dry_run=True)
    assert result.documents == 1
    assert main([str(tmp_path), "--dry-run"]) == 0


def test_migrate_errors_and_existing_store(project: Path):
    from epy_books._core._migrate import _manifest_path, migrate_project

    with pytest.raises(FileNotFoundError):
        _manifest_path(project / "missing")
    store = project / "coordinacion" / "Libro_Prueba.kepy"
    store.write_text("x", encoding="utf-8")
    with pytest.raises(RuntimeError):
        migrate_project(project)
    store.unlink()
    first = migrate_project(project, dry_run=True)
    assert first.backup is None
    migrate_project(project)
    with pytest.raises(RuntimeError):
        migrate_project(project)


def test_migrate_main(project: Path, monkeypatch, capsys):
    from epy_books._core import _migrate as migrate

    monkeypatch.setattr(
        migrate,
        "migrate_project",
        lambda *a, **k: migrate.MigrationResult(
            project, project, None, 1, True
        ),
    )
    assert migrate.main([str(project), "--dry-run"]) == 0
    assert "dry run" in capsys.readouterr().out


def test_dry_run_over_an_existing_store_plans_a_backup_without_writing(
    project: Path,
):
    first = migrate_project(project)
    assert first.backup is not None
    folder = first.backup.parent
    before = sorted(folder.iterdir())
    again = migrate_project(project, dry_run=True)
    assert again.dry_run is True
    assert again.backup is not None
    assert sorted(folder.iterdir()) == before
