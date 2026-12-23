from __future__ import annotations

from pathlib import Path

import pytest

from epy_books import Book, get_design
from epy_books._core import _renderer
from epy_books._core._renderer import BookRenderer, RenderError, compose_book
from epy_books.epy_suite_connect._adapters.docs_bridge import (
    DocsUnavailableError,
)


def test_compose_book_order(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    text = compose_book(book.manifest)
    assert text.index("Prologo") < text.index("Capitulo uno")
    assert "Texto del capitulo" in text


def test_renderer_refuses_an_unsupported_format_and_a_missing_file(
    project: Path,
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    renderer = BookRenderer(
        book.manifest,
        get_design("aec_engineering"),
        identity="academic",
        page_format="book",
    )
    with pytest.raises(RenderError):
        renderer.render(project / "out", formats=("x",))
    with pytest.raises(RenderError):
        _renderer._read(project / "missing.md", None)


def test_renderer_notes_and_missing_chapter(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    renderer = _renderer.BookRenderer(
        book.manifest,
        get_design("et_manuscript"),
        identity="academic",
        page_format="book",
    )
    assert renderer.notes == []
    book.manifest.chapters[0].source.unlink()
    with pytest.raises(RenderError):
        compose_book(book.manifest)


def test_renderer_delegates(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    renderer = _renderer.BookRenderer(
        book.manifest,
        get_design("et_manuscript"),
        identity="academic",
        page_format="book",
    )

    def fake(*args, **kwargs):
        return {"pdf": Path("ok.pdf")}

    monkeypatch.setattr(_renderer, "render_book", fake)
    assert renderer.render(project / "out", formats=("pdf",)) == {
        "pdf": Path("ok.pdf")
    }


def test_stage_figures(project: Path):
    figures = project / "libro" / "figuras"
    figures.mkdir(parents=True)
    (figures / "x.png").write_bytes(b"image")
    book = Book.from_file(project / "coordinacion" / "libro.json")
    renderer = BookRenderer(
        book.manifest,
        get_design("aec_engineering"),
        identity="academic",
        page_format="book",
    )
    output = project / "out"
    staged = renderer._stage_figures("![x](../figuras/x.png)", output)
    assert staged == "![x](figuras/x.png)"
    assert (output / "figuras" / "x.png").is_file()


def test_renderer_bibliography_and_index(project: Path, monkeypatch):
    chapter = project / "libro" / "contenido" / "Cap01_Book01.md"
    chapter.write_text("# C\n\nCita [@k].\n", encoding="utf-8")
    (project / "libro" / "references.bib").write_text(
        "@book{k, author={A, B}, title={T}, year={2024}}",
        encoding="utf-8",
    )
    book = Book.from_file(project / "coordinacion" / "libro.json")
    captured = {}

    def fake(markdown, *args, **kwargs):
        captured["markdown"] = markdown
        return {"pdf": Path("x.pdf")}

    monkeypatch.setattr(_renderer, "render_book", fake)
    renderer = BookRenderer(
        book.manifest,
        get_design("aec_engineering"),
        identity="academic",
        page_format="book",
    )
    renderer.render(project / "out", formats=("pdf",))
    assert "Referencias" in captured["markdown"]
    assert "printindex" in captured["markdown"]


def test_renderer_docs_unavailable(project: Path, monkeypatch):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    renderer = BookRenderer(
        book.manifest,
        get_design("aec_engineering"),
        identity="academic",
        page_format="book",
    )

    def fail(*args, **kwargs):
        raise DocsUnavailableError("x")

    monkeypatch.setattr(_renderer, "render_book", fail)
    with pytest.raises(RenderError):
        renderer.render(project / "out", formats=("docx",))


def test_compose_back_matter_bodies(project: Path):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    body = project / "libro" / "contenido" / "Apendice_X.md"
    body.write_text("# Apendice\n", encoding="utf-8")
    book.manifest.back_matter.append(body)
    try:
        text = _renderer.compose_book(
            book.manifest, {str(body): "desde memoria"}
        )
        assert "desde memoria" in text
        text = _renderer.compose_book(book.manifest, {})
        assert "Apendice" in text
    finally:
        book.manifest.back_matter.remove(body)


def test_compose_without_front_matter_and_with_a_missing_back_matter_file(
    project: Path,
):
    book = Book.from_file(project / "coordinacion" / "libro.json")
    book.manifest.front_matter = None
    book.manifest.back_matter.append(project / "libro" / "Ausente.md")
    text = compose_book(book.manifest)
    assert "Prologo" not in text
    assert "Capitulo uno" in text
    assert "Ausente" not in text


class _Owner:
    """A stand-in diagram owner: one kind, writes a tiny file per block."""

    def diagram_kinds(self):
        return ("flowchart",)

    def diagram_validate(self, kind, source):
        if "bad" in source:
            raise ValueError("token 'bad' is not allowed")

    def diagram_write(self, kind, source, identity_id, language, path):
        path.write_bytes(f"{kind}|{identity_id}|{language}".encode())
        return path


def _render_with_chapter(project: Path, monkeypatch, text: str):
    chapter = project / "libro" / "contenido" / "Cap01_Book01.md"
    chapter.write_text(text, encoding="utf-8")
    book = Book.from_file(project / "coordinacion" / "libro.json")
    captured = {}

    def fake(markdown, *args, **kwargs):
        captured["markdown"] = markdown
        return {"pdf": Path("x.pdf")}

    monkeypatch.setattr(_renderer, "render_book", fake)
    monkeypatch.setattr(_renderer, "diagram_image_owner", lambda: _Owner())
    renderer = BookRenderer(
        book.manifest,
        get_design("et_manuscript"),
        identity="academic",
        page_format="book",
    )
    return renderer, captured


def test_a_diagram_block_reaches_the_backend_as_the_owners_picture(
    project: Path, monkeypatch
):
    renderer, captured = _render_with_chapter(
        project, monkeypatch, "# C\n\n```flowchart\na --> b\n```\n"
    )
    renderer.render(project / "out", formats=("pdf", "docx"))
    picture = project / "out" / "diagramas" / "diagram_1.png"
    assert picture.read_bytes() == b"flowchart|academic|es"
    assert f"![]({picture.as_posix()})" in captured["markdown"]
    assert "```flowchart" not in captured["markdown"]


def test_a_rejected_diagram_block_names_its_line(project: Path, monkeypatch):
    renderer, _ = _render_with_chapter(
        project, monkeypatch, "# C\n\n```flowchart\nbad\n```\n"
    )
    with pytest.raises(RenderError, match="flowchart diagram at line"):
        renderer.render(project / "out", formats=("pdf",))
