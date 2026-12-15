"""Render a composed book through the public epy_docs API."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from epy_export import BackendUnavailableError, available, load_backend

from epy_books._core._catalog import DesignSpec

ENGINE_ID = "docs"
"""The engine this bridge speaks for, as the shared catalogue names it."""

DOCS_MODULE = "epy_docs"
"""The package that writes the book."""

IDENTITY_DOOR = "epy_docs.epy_suite_connect"
"""The door through which epy_docs publishes identities and page formats."""

STANDARD_FORMAT = "standard"
"""The ordinary book page: the trim and margins of the chosen design."""

GALLERY_STANDARD = "report"
"""The format the shared gallery draws for the plain, uncomposed page.

``epy_export`` lists the profiles on the report base (comic, letter,
magazine, memo, quotation and the plain ``report``); a book's ordinary
page is the plain one, so its thumbnail stands for ``standard``.
"""

#: One condition, one name: the engine or its door cannot be reached.
DocsUnavailableError = BackendUnavailableError


def epy_docs_available() -> bool:
    """Return whether this machine can render through epy_docs."""
    return available(ENGINE_ID)


def _docs() -> Any:
    return load_backend(
        DOCS_MODULE,
        why="rendering a book (authoring works without it)",
    )


def _door() -> Any:
    return load_backend(
        IDENTITY_DOOR, why="reading the identities and page formats"
    )


def list_identities() -> tuple[str, ...]:
    """Return the identity ids epy_docs publishes, in its own order."""
    return tuple(_door().list_layout_ids())


def list_page_formats() -> tuple[str, ...]:
    """Return the page formats: the standard page plus every composed format.

    A composed format is a document profile that declares a composition
    (flow, panels or form): comic, letter, magazine, memo, quotation.
    """
    door = _door()
    composed = tuple(
        profile_id
        for profile_id in door.list_document_profile_ids()
        if "composition" in door.load_document_profile(profile_id)
    )
    return (STANDARD_FORMAT, *composed)


def format_from_gallery(gallery_id: str) -> str:
    """Return the book page format a gallery tile stands for."""
    return STANDARD_FORMAT if gallery_id == GALLERY_STANDARD else gallery_id


def format_for_gallery(page_format: str) -> str:
    """Return the gallery tile that draws a book page format."""
    return GALLERY_STANDARD if page_format == STANDARD_FORMAT else page_format


def identity_palette(identity: str) -> dict[str, tuple[int, int, int]]:
    """Return the page, ink, heading and accent colours of one identity."""
    door = _door()
    layout = door.load_layout(identity)
    return {
        role: door.role_rgb(layout, role)
        for role in ("page", "ink", "h1", "accent")
    }


def identity_fonts(identity: str) -> dict[str, Path]:
    """Return the heading and body font files of one identity.

    Keys are ``heading``, ``heading_bold``, ``body`` and ``body_bold``;
    the files are the ones epy_docs verified, so no font is copied here.
    """
    door = _door()
    roles = door.resolve_fonts(door.load_layout(identity)).roles
    return {
        "heading": Path(roles["heading"].faces["regular"]),
        "heading_bold": Path(roles["heading"].faces["bold"]),
        "body": Path(roles["body"].faces["regular"]),
        "body_bold": Path(roles["body"].faces["bold"]),
    }


def render_book(
    markdown: str,
    output_dir: str | Path,
    *,
    title: str,
    author: str,
    language: str,
    design: DesignSpec,
    identity: str,
    page_format: str,
    formats: tuple[str, ...],
    bibliography: Path | None = None,
    csl: Path | None = None,
) -> dict[str, Path | None]:
    """Render composed Markdown to the requested book formats.

    The identity decides how the book LOOKS (openers, headings, tables,
    fonts, decorations); the page format decides its composition. The
    standard page also carries the design's trim and margins; a composed
    format owns its own page, so the design geometry is not applied.

    Raises:
        ValueError: Naming the known ids, when the identity or the page
            format is not one epy_docs publishes.
    """
    for kind, wanted, known in (
        ("identity", identity, list_identities()),
        ("page format", page_format, list_page_formats()),
    ):
        if wanted not in known:
            raise ValueError(
                f"unknown {kind} {wanted!r}; known: {', '.join(known)}"
            )
    docs = _docs()
    standard = page_format == STANDARD_FORMAT
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    source = target / "libro_completo.md"
    source.write_text(markdown, encoding="utf-8")
    writer = docs.DocumentWriter(
        document_type="book" if standard else page_format,
        layout_style=identity,
        language=language,
        table_mode="native",
        output_dir=str(target),
        design=(
            docs.BookDesign.from_mapping(
                {**design.to_epy_docs(), "layout_style": identity}
            )
            if standard
            else None
        ),
    )
    writer.set_author(name=author)
    writer.set_project_info(name=title, project_type="Libro")
    writer.add_markdown_file(
        str(source), convert_tables=False, fix_image_paths=False
    )
    produced = writer.generate(
        pdf="pdf" in formats,
        html="html" in formats,
        docx="docx" in formats,
        epub="epub" in formats,
        qmd=False,
        output_filename=_safe_stem(title),
        bibliography_path=str(bibliography) if bibliography else None,
        csl_path=str(csl) if csl else None,
    )
    return {
        key: Path(value) if value else None
        for key, value in produced.items()
        if key in formats
    }


def _safe_stem(title: str) -> str:
    stem = re.sub(r'[<>:"/\\|?*]+', "", title).strip()
    stem = re.sub(r"\s+", "_", stem)
    return stem or "libro"
