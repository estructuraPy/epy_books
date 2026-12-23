from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from epy_export.epy_suite_connect import BackendUnavailableError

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
        raise BackendUnavailableError(f"{why} needs {module}")

    monkeypatch.setattr(docs_bridge, "load_backend", refuse)
    with pytest.raises(BackendUnavailableError, match="epy_docs"):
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
        design=get_design("aec_engineering"),
        identity="classic",
        page_format="book",
        formats=("pdf", "docx"),
    )
    pdf = result["pdf"]
    assert pdf is not None
    assert pdf.name == "libro.pdf"
    assert (project / "out" / "libro_completo.md").is_file()


def test_render_book_reports_missing_docs(project: Path, monkeypatch):
    def fail():
        raise BackendUnavailableError("missing")

    monkeypatch.setattr(docs_bridge, "_docs", fail)
    with pytest.raises(BackendUnavailableError):
        docs_bridge.render_book(
            "# Libro",
            project / "out",
            title="Libro",
            author="Autor",
            language="es",
            design=get_design("aec_engineering"),
            identity="classic",
            page_format="book",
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
        design=get_design("aec_engineering"),
        identity=identity,
        page_format=page_format,
        formats=("pdf",),
    )
    return writers[0].kwargs


def test_standard_page_carries_the_design_and_the_identity(
    project, monkeypatch
):
    kwargs = _render(project, monkeypatch, "handwritten", "book")
    assert kwargs["document_type"] == "book"
    assert kwargs["layout_style"] == "handwritten"
    kind, payload = kwargs["design"]
    assert kind == "design"
    assert payload["layout_style"] == "handwritten"
    assert payload["design_id"] == "aec_engineering"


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
        ("quotation", "book", "identity"),
        ("classic", "poster", "page format"),
    ],
)
def test_unknown_ids_are_refused_by_name(
    project, monkeypatch, identity, page_format, kind
):
    with pytest.raises(ValueError, match=f"unknown {kind}"):
        _render(project, monkeypatch, identity, page_format)


def test_the_standard_page_is_the_book_entry_of_the_format_axis():
    from epy_export.epy_suite_connect import format_ids

    assert docs_bridge.STANDARD_FORMAT in format_ids()
    assert set(docs_bridge.list_page_formats()) <= set(format_ids())


def test_book_design_reads_the_owner_profile_in_inches():
    design = docs_bridge.book_design("aec_engineering")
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
    assert owned == {item[0] for item in available_designs("es")}

def test_docs_asset_resolves_the_owners_citation_style():
    path = docs_bridge.docs_asset("csl_apa")
    assert path.suffix == ".csl"
    assert "<style" in path.read_text(encoding="utf-8")


def test_docs_asset_refuses_when_the_owner_is_unreachable(monkeypatch):
    def refuse(module, *, why):
        raise BackendUnavailableError(f"{why} needs {module}")

    monkeypatch.setattr(docs_bridge, "load_backend", refuse)
    with pytest.raises(BackendUnavailableError, match="csl_apa"):
        docs_bridge.docs_asset("csl_apa")


def _writer(tinytex: bool, system_latex: bool):
    return SimpleNamespace(
        check_pdf_rendering_capability=lambda: {
            "tinytex": tinytex,
            "system_latex": system_latex,
        },
        diagnose_pdf_issues=lambda: "Install TinyTeX",
    )


def test_pdf_tools_problem_is_epy_docs_diagnosis_only_without_latex(
    monkeypatch,
):
    writer = _writer(False, False)
    monkeypatch.setattr(
        docs_bridge, "load_backend", lambda module, *, why: writer
    )
    assert docs_bridge.pdf_tools_problem() == "Install TinyTeX"
    writer = _writer(False, True)
    monkeypatch.setattr(
        docs_bridge, "load_backend", lambda module, *, why: writer
    )
    assert docs_bridge.pdf_tools_problem() is None
