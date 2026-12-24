from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest
from epy_docs.epy_suite_connect import RenderError

from epy_books import Book, get_design
from epy_books import book as book_module
from epy_books._core._renderer import BookRenderer, compose_book
from epy_books._core._store import BookStore, StoreError
from epy_books._core._validation import Warning
from epy_books.book import BookContentError, _default_design, _deliver


def _open_store(book: Book) -> BookStore:
    assert book.store is not None
    return book.store


def _fake_render(self, output_dir, *, formats=("pdf", "docx", "html")):
    result = {}
    for fmt in formats:
        path = Path(output_dir) / f"libro.{fmt}"
        path.parent.mkdir(parents=True, exist_ok=True)
        if fmt == "docx":
            from docx import Document

            Document().save(str(path))
        elif fmt == "pdf":
            import pymupdf

            document = pymupdf.open()
            document.new_page()
            document.save(str(path))
            document.close()
        else:
            path.write_text("x", encoding="utf-8")
        result[fmt] = path
    return result


def test_profile_and_design_helpers(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    assert book.profile("et_submission").id == "et_submission"
    assert book.design("aec_engineering").id == "aec_engineering"
    assert book.profile_id
    assert book.design_id
    assert book.render_notes("aec_engineering", "pdf") == []
    assert book.render_notes("aec_engineering", "epub") == []


def test_exports(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    monkeypatch.setattr(BookRenderer, "render", _fake_render)
    assert book.to_pdf(project / "out" / "libro.pdf").suffix == ".pdf"
    assert book.to_docx(project / "out" / "libro.docx").suffix == ".docx"
    assert book.to_html(project / "out" / "libro.html").suffix == ".html"
    assert book.to_epub(project / "out" / "libro.epub").suffix == ".epub"
    assert book.to_manuscript(project / "out" / "manuscrito.docx").exists()


def test_store_archive_history_and_restore(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    store = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(store)
    assert book.history()
    assert book.commit("segundo")
    archive = project / "coordinacion" / "Libro_Prueba.zepy"
    assert book.to_archive(archive).is_file()
    reopened = Book.from_file(store)
    assert reopened.history()
    head = reopened.history()[0]["id"]
    assert reopened.restore(head)
    with pytest.raises(StoreError):
        reopened.to_store(store)
    with pytest.raises(ValueError):
        Book.from_file(archive)


def test_book_without_store_raises(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    assert book.history() == []
    with pytest.raises(StoreError):
        book.commit("x")
    with pytest.raises(StoreError):
        book.to_archive(project / "x.zepy")
    with pytest.raises(StoreError):
        book.restore("x")


def test_design_notes_branch(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    design = get_design("aec_engineering")
    assert design.to_epy_docs()["design_id"] == "aec_engineering"
    book.apply_design(get_design("technology"))
    assert book.design_id == "technology"
    store = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(store)
    book.apply_design(get_design("health"))
    saved = _open_store(Book.from_file(store)).design()
    assert saved is not None
    assert saved["design_id"] == "health"


def test_pdf_check_rejects_replacement_glyph(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    import pymupdf

    class Page:
        def get_text(self):
            return "\u25a1"

    class Document:
        def __enter__(self):
            return self

        def pages(self):
            return [Page()]

        def __exit__(self, *args):
            return None

    monkeypatch.setattr(pymupdf, "open", lambda path: Document())
    with pytest.raises(BookContentError):
        book._check_pdf(project / "glyph.pdf")


def test_open_manifest(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    assert book.manifest.title == "Libro de prueba"
    assert len(book.manifest.chapters) == 1
    assert book.manifest.front_matter is not None


def test_validate_reports_missing_publication_fields(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    result = book.validate("et_submission")
    assert result.ok is False
    assert any(item.code == "publication.ai_declaration" for item in result)


def test_store_round_trip(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    store_path = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(store_path)
    assert store_path.is_file()
    reopened = Book.from_file(store_path)
    assert reopened.manifest.title == "Libro de prueba"
    assert len(_open_store(reopened).documents()) == 3
    assert _open_store(reopened).minigit.head


def test_book_bodies_relative_and_preflight(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    target = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(target)
    outside = project.parent / "outside.md"
    outside.write_text("# X\n", encoding="utf-8")

    class FakeManifest:
        project_root = book.manifest.project_root
        source_files = [outside]

    original = book.manifest
    book.manifest = FakeManifest()  # type: ignore[assignment]
    try:
        assert book._bodies() == {}
    finally:
        book.manifest = original  # type: ignore[assignment]
    pdf = project / "p.pdf"
    document = pymupdf.open()
    page = document.new_page(width=612, height=792)
    page.insert_text((72, 72), "x")
    document.save(pdf)
    document.close()
    assert book.preflight(pdf, design="et_manuscript").pages == 1
    book.close()


def test_book_helpers_and_errors(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    assert _default_design() == "aec_engineering"
    monkeypatch.setattr(book_module, "_settings", lambda: {})
    with pytest.raises(KeyError, match="default_design"):
        _default_design()
    target = project / "same.txt"
    target.write_text("x", encoding="utf-8")
    assert _deliver(target, target) == target

    empty = BookStore(project / "empty.kepy", create=True)
    empty.close()
    with pytest.raises(StoreError):
        Book.from_file(project / "empty.kepy")

    manifest = book.manifest
    outside = project / "outside.md"
    outside.write_text("# X\n", encoding="utf-8")
    monkeypatch.setattr(
        type(manifest), "source_files", property(lambda self: [outside])
    )
    with pytest.raises(FileNotFoundError):
        book.text_for(project / "missing.md")
    assert book._bodies() is None


def test_a_failed_render_reaches_the_caller_with_its_cause(
    project: Path, monkeypatch
):
    """epy_docs' named render error, with Quarto's status, is not masked."""
    failure = RenderError(
        format="pdf",
        returncode=3221225794,
        stderr_tail="No LaTeX distribution found",
        command=["quarto", "render"],
    )

    def fail(*_args, **_kwargs):
        raise failure

    book = Book.from_file(project / "coordinacion" / "libro.json")
    monkeypatch.setattr(book, "_render_to", fail)
    for method in (book.to_pdf, book.to_docx, book.to_html, book.to_epub):
        with pytest.raises(RenderError) as caught:
            method(project / "out.bin")
        assert caught.value is failure and "0xC0000142" in str(caught.value)
    with pytest.raises(RenderError):
        book.to_manuscript(project / "out.docx")

def test_book_figures_store_and_context(project: Path):
    figures = project / "libro" / "figuras"
    figures.mkdir(parents=True)
    (figures / "f.png").write_bytes(b"x")
    book = Book.from_file(project / "coordinacion" / "libro.json")
    target = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(target)
    assert book.store is not None
    book.close()
    with Book.from_file(target) as reopened:
        assert reopened.store is not None
    book.close()


def test_book_history_tag_and_missing_version(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    target = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(target)
    commit = book.commit("x")
    _open_store(book).minigit.tag("v1", commit)
    with pytest.raises(KeyError):
        _open_store(book).minigit.diff("missing.md", 1, 2)
    _open_store(book).connection.execute(
        "DELETE FROM book_document_versions WHERE version=1"
    )
    _open_store(book).connection.commit()
    with pytest.raises(KeyError):
        book.restore(commit)
    book.close()


def test_content_gate_and_pdf_glyph_check(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    book.validate = lambda *args, **kwargs: [  # type: ignore[method-assign]
        Warning("glyph.unsafe", "error", "x")
    ]
    with pytest.raises(BookContentError):
        book.to_pdf(project / "blocked.pdf")

    check = Book.from_file(project / "coordinacion" / "libro.json")
    pdf = project / "bad.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "??")
    document.save(pdf)
    document.close()
    with pytest.raises(BookContentError):
        check._check_pdf(pdf)
    check.close()


def test_render_to_delivers_every_requested_format(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")

    def render(_self, output_dir, *, formats):
        produced = Path(output_dir) / "libro.pdf"
        produced.write_bytes(b"%PDF-1.7")
        return {"pdf": produced}

    monkeypatch.setattr(book_module.BookRenderer, "render", render)
    target = project / "x.pdf"
    assert book._render_to(target, design_id=None, formats=("pdf",)) == {
        "pdf": target
    }
    assert target.read_bytes() == b"%PDF-1.7"


def test_text_for_disk_and_missing(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    chapter = book.manifest.chapters[0].source
    assert "Texto del capitulo" in book.text_for(chapter)
    with pytest.raises(FileNotFoundError):
        book.text_for(project / "missing.md")


def test_render_uses_store_bodies(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    store_path = project / "coordinacion" / "Libro_Prueba.kepy"
    book.to_store(store_path)
    reopened = Book.from_file(store_path)
    bodies = reopened._bodies()
    assert bodies is not None
    reopened.manifest.chapters[0].source.unlink()
    text = compose_book(reopened.manifest, bodies)
    assert "Texto del capitulo" in text
    assert "Texto del capitulo" in reopened.text_for(
        reopened.manifest.chapters[0].source
    )
    renderer = BookRenderer(
        reopened.manifest,
        get_design("et_manuscript"),
        bodies=bodies,
        identity="academic",
        page_format="book",
    )
    assert renderer.bodies is bodies


def test_to_store_attaches_figures_and_skips_nested_folders(project: Path):
    figures = project / "libro" / "figuras"
    (figures / "nested").mkdir(parents=True)
    (figures / "f.png").write_bytes(b"x")
    book = Book.from_file(project / "coordinacion" / "libro.json")
    book.to_store(project / "coordinacion" / "Libro_Prueba.kepy")
    assert [a["role"] for a in _open_store(book).attachments()] == ["figure"]
    book.close()


def test_drafted_files_reads_the_files_of_the_drafting_process(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    default = project / "coordinacion" / "draft"
    default.mkdir()
    (default / "b.md").write_text("B", encoding="utf-8")
    (default / "a.md").write_text("A", encoding="utf-8")
    (default / "x.txt").write_text("x", encoding="utf-8")
    assert [p.name for p in book.drafted_files()] == ["a.md", "b.md"]
    other = project / "borradores"
    other.mkdir()
    (other / "c.md").write_text("C", encoding="utf-8")
    assert [p.name for p in book.drafted_files(other)] == ["c.md"]


@pytest.mark.parametrize("create_folder", [False, True])
def test_drafted_files_names_the_missing_drafts(
    project: Path, create_folder: bool
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    target = project / "coordinacion" / "draft"
    if create_folder:
        target.mkdir()
    with pytest.raises(FileNotFoundError, match="no drafted Markdown"):
        book.drafted_files()


def test_appearance_defaults_to_the_design_identity_on_the_standard_page(
    project: Path,
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    assert book.identity == book.design(book.design_id).identity
    assert book.page_format == "book"


def test_appearance_without_a_store_changes_only_the_book(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    book.apply_appearance("handwritten", "comic")
    assert (book.identity, book.page_format) == ("handwritten", "comic")


def test_appearance_is_persisted_in_the_store_and_reopened(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    target = project / "coordinacion" / "apariencia.kepy"
    book.to_store(target)
    book.apply_appearance("creative", "magazine")
    book.close()
    reopened = Book.from_file(target)
    assert (reopened.identity, reopened.page_format) == (
        "creative",
        "magazine",
    )
    reopened.close()


@pytest.mark.parametrize(
    ("identity", "page_format", "kind"),
    [
        ("quotation", "book", "identity"),
        ("classic", "poster", "page format"),
    ],
)
def test_appearance_refuses_unknown_ids_by_name(
    project: Path, identity, page_format, kind
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    with pytest.raises(ValueError, match=f"unknown {kind}"):
        book.apply_appearance(identity, page_format)
    assert book.page_format == "book"


def test_the_manuscript_is_always_the_plain_standard_page(
    project: Path, monkeypatch
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    book.apply_appearance("creative", "comic")
    seen = {}

    def fake(
        self, target, *, design_id, formats, identity=None, page_format=None
    ):
        seen.update(identity=identity, page_format=page_format)
        docx = project / "m.docx"
        docx.write_bytes(b"x")
        return {"docx": docx}

    monkeypatch.setattr(Book, "_render_to", fake)
    monkeypatch.setattr("epy_books.book.format_manuscript", lambda path: path)
    book.to_manuscript(project / "m")
    assert seen == {"identity": "academic", "page_format": "book"}


def test_preflight_skips_the_design_trim_for_a_composed_format(
    project: Path, monkeypatch
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    book.apply_appearance("classic", "memo")
    seen = {}
    monkeypatch.setattr(
        "epy_books.book.preflight_pdf",
        lambda path, design, check_geometry: seen.update(check=check_geometry),
    )
    book.preflight(project / "x.pdf")
    assert seen == {"check": False}


def test_append_to_chapter_rewrites_the_file_of_a_book_on_disk(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    chapter = book.manifest.chapters[0].source
    book.append_to_chapter(chapter, "```flowchart\na --> b\n```")
    text = chapter.read_text(encoding="utf-8")
    assert text.startswith("# Capitulo uno")
    assert text.rstrip().endswith("```flowchart\na --> b\n```")


def test_append_to_chapter_of_a_stored_book_adds_a_version(
    project: Path, tmp_path: Path
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    kepy = book.to_store(tmp_path / "libro.kepy")
    stored = Book.from_file(kepy)
    chapter = stored.manifest.chapters[0].source
    stored.append_to_chapter(chapter, "BLOCK", message="diagram")
    assert stored.text_for(chapter).rstrip().endswith("BLOCK")
    assert chapter.read_text(encoding="utf-8").rstrip().endswith(
        "Texto del capitulo."
    )
    stored.close()


def test_append_to_a_chapter_outside_the_project_root_uses_its_file_name(
    project: Path, tmp_path: Path, monkeypatch
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    kepy = book.to_store(tmp_path / "libro.kepy")
    stored = Book.from_file(kepy)
    chapter = stored.manifest.chapters[0].source
    elsewhere = tmp_path / "elsewhere"
    monkeypatch.setattr(stored.manifest, "project_root", elsewhere)
    monkeypatch.setattr(stored, "text_for", lambda path: "Texto\n")
    seen: list[str] = []
    monkeypatch.setattr(
        stored.store,
        "upsert_document",
        lambda name, title, text, *, message: seen.append(name),
    )
    stored.append_to_chapter(chapter, "BLOCK")
    assert seen == [chapter.name]
    stored.close()


def test_append_to_a_missing_chapter_names_the_file(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    with pytest.raises(FileNotFoundError, match="nope.md"):
        book.append_to_chapter(project / "nope.md", "x")


