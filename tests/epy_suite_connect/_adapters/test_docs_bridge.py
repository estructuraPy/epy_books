from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from epy_books import get_design
from epy_books.epy_suite_connect._adapters import docs_bridge


class _Writer:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.generated = {}
        self.markdown = None

    def set_author(self, **kwargs):
        return self

    def set_project_info(self, **kwargs):
        return self

    def add_markdown_file(self, path, **kwargs):
        self.markdown = path
        return self

    def generate(self, **kwargs):
        self.generated = kwargs
        return {"pdf": "libro.pdf", "docx": "libro.docx"}


class _FakeDocs:
    DocumentWriter = _Writer
    BookDesign = SimpleNamespace(from_mapping=lambda data: data)


def test_docs_available_asks_the_shared_route(monkeypatch):
    seen = []
    monkeypatch.setattr(
        docs_bridge, "available", lambda engine: seen.append(engine) or True
    )
    assert docs_bridge.epy_docs_available() is True
    assert seen == ["docs"]


def test_docs_unavailable_is_the_family_error(monkeypatch):
    def refuse(module, *, why):
        raise docs_bridge.DocsUnavailableError(f"{why} needs {module}")

    monkeypatch.setattr(docs_bridge, "load_backend", refuse)
    with pytest.raises(docs_bridge.DocsUnavailableError, match="epy_docs"):
        docs_bridge._docs()


def test_identities_are_the_ones_epy_docs_publishes():
    ids = docs_bridge.list_identities()
    assert {
        "corporate",
        "professional",
        "handwritten",
        "creative",
        "classic",
    } <= set(ids)
    assert "quotation" not in ids


def test_page_formats_are_the_standard_page_plus_the_composed_formats():
    formats = docs_bridge.list_page_formats()
    assert formats[0] == docs_bridge.STANDARD_FORMAT
    assert set(formats[1:]) == {
        "comic",
        "letter",
        "magazine",
        "memo",
        "quotation",
    }


def test_identity_palette_and_fonts_come_from_the_owner():
    palette = docs_bridge.identity_palette("creative")
    assert set(palette) == {"page", "ink", "h1", "accent"}
    assert palette["page"] == (250, 243, 228)
    fonts = docs_bridge.identity_fonts("handwritten")
    assert set(fonts) == {"heading", "heading_bold", "body", "body_bold"}
    assert all(path.is_file() for path in fonts.values())


def test_render_book_delegates(project: Path, monkeypatch):
    monkeypatch.setattr(docs_bridge, "_docs", lambda: _FakeDocs)
    result = docs_bridge.render_book(
        "# Libro",
        project / "out",
        title="Libro",
        author="Autor",
        language="es",
        design=get_design("aec_ingenieria"),
        identity="classic",
        page_format="standard",
        formats=("pdf", "docx"),
    )
    pdf = result["pdf"]
    assert pdf is not None
    assert pdf.name == "libro.pdf"
    assert (project / "out" / "libro_completo.md").is_file()


def test_render_book_reports_missing_docs(project: Path, monkeypatch):
    def fail():
        raise docs_bridge.DocsUnavailableError("missing")

    monkeypatch.setattr(docs_bridge, "_docs", fail)
    with pytest.raises(docs_bridge.DocsUnavailableError):
        docs_bridge.render_book(
            "# Libro",
            project / "out",
            title="Libro",
            author="Autor",
            language="es",
            design=get_design("aec_ingenieria"),
            identity="classic",
            page_format="standard",
            formats=("pdf",),
        )


def _render(project, monkeypatch, identity, page_format):
    writers = []

    class _Recording(_Writer):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            writers.append(self)

    class _Docs:
        DocumentWriter = _Recording
        BookDesign = SimpleNamespace(
            from_mapping=lambda data: ("design", data)
        )

    monkeypatch.setattr(docs_bridge, "_docs", lambda: _Docs)
    docs_bridge.render_book(
        "# Libro",
        project / "out",
        title="Libro",
        author="Autor",
        language="es",
        design=get_design("aec_ingenieria"),
        identity=identity,
        page_format=page_format,
        formats=("pdf",),
    )
    return writers[0].kwargs


def test_standard_page_carries_the_design_and_the_identity(
    project, monkeypatch
):
    kwargs = _render(project, monkeypatch, "handwritten", "standard")
    assert kwargs["document_type"] == "book"
    assert kwargs["layout_style"] == "handwritten"
    kind, payload = kwargs["design"]
    assert kind == "design"
    assert payload["layout_style"] == "handwritten"
    assert payload["design_id"] == "aec_ingenieria"


def test_composed_format_owns_its_page_so_no_design_geometry(
    project, monkeypatch
):
    kwargs = _render(project, monkeypatch, "creative", "magazine")
    assert kwargs["document_type"] == "magazine"
    assert kwargs["layout_style"] == "creative"
    assert kwargs["design"] is None


@pytest.mark.parametrize(
    ("identity", "page_format", "kind"),
    [
        ("quotation", "standard", "identity"),
        ("classic", "poster", "page format"),
    ],
)
def test_unknown_ids_are_refused_by_name(
    project, monkeypatch, identity, page_format, kind
):
    with pytest.raises(ValueError, match=f"unknown {kind}"):
        _render(project, monkeypatch, identity, page_format)


def test_the_plain_gallery_tile_is_the_standard_book_page():
    assert docs_bridge.format_from_gallery("report") == "standard"
    assert docs_bridge.format_for_gallery("standard") == "report"
    assert docs_bridge.format_from_gallery("memo") == "memo"
    assert docs_bridge.format_for_gallery("memo") == "memo"


def test_every_gallery_format_is_a_book_page_format():
    from epy_export.epy_suite_connect import format_ids

    assert {
        docs_bridge.format_from_gallery(item) for item in format_ids()
    } == set(docs_bridge.list_page_formats())


def test_book_design_reads_the_owner_profile_in_inches():
    design = docs_bridge.book_design("aec_ingenieria")
    assert design["identity"] == "academic"
    assert design["page"] == {
        "width_in": 8.5,
        "height_in": 11.0,
        "bleed_in": 0.0,
    }
    assert design["margins"] == {
        "top_in": 1.1,
        "bottom_in": 1.1,
        "inside_in": 1.2,
        "outside_in": 1.0,
        "mirror": True,
    }
    assert design["components"]["chapter_opener"] == "rule"
    assert design["description"]


def test_every_book_profile_of_the_owner_has_a_design_here():
    from epy_books import available_designs

    owned = {
        item.removeprefix(docs_bridge.BOOK_PROFILE_PREFIX)
        for item in docs_bridge._door().list_document_profile_ids()
        if item.startswith(docs_bridge.BOOK_PROFILE_PREFIX)
    } - {"book"}
    assert owned == {item[0] for item in available_designs()}
