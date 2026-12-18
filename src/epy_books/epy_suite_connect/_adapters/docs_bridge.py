"""Render a composed book through the public epy_docs API."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from epy_export import BackendUnavailableError, available, load_backend
from epy_export.epy_suite_connect import docs_asset as _shared_docs_asset

if TYPE_CHECKING:
    from epy_books._core._catalog import DesignSpec

ENGINE_ID = "docs"
"""The engine this bridge speaks for, as the shared catalogue names it."""

DOCS_MODULE = "epy_docs"
"""The package that writes the book."""

IDENTITY_DOOR = "epy_docs.epy_suite_connect"
"""The door through which epy_docs publishes identities and page formats."""

BOOK_PROFILE_PREFIX = "book_"
"""epy_docs names the profile of one book design ``book_<design id>``."""

MM_PER_INCH = 25.4
"""Millimetres in an inch: the profiles declare mm, the book designs inches."""

INCH_DECIMALS = 3
"""Decimals kept turning mm into inches; mm are declared to 0.01."""

STANDARD_FORMAT = "book"
"""The ordinary book page: the trim and margins of the chosen design.

It is the ``book`` entry of the shared format axis, so the gallery tile
and the stored choice use the same id."""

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


QUARTO_WRITER = "epy_docs._writers._quarto"
"""The epy_docs module that knows which PDF tools this machine has."""


def pdf_tools_problem() -> str | None:
    """Return epy_docs's own diagnosis when no LaTeX engine is installed.

    The text names what is missing and the install step, as epy_docs
    documents it; ``None`` when a LaTeX engine is present.
    """
    writer = load_backend(
        QUARTO_WRITER, why="telling which PDF tool is missing"
    )
    capabilities = writer.check_pdf_rendering_capability()
    if capabilities["tinytex"] or capabilities["system_latex"]:
        return None
    return str(writer.diagnose_pdf_issues())


def docs_asset(asset_id: str) -> Path:
    """Return one bundled asset of epy_docs, resolved by id and hash-verified.

    epy_docs owns the citation styles (``csl_*``); this package carries none.

    Args:
        asset_id: An id of the owner's asset catalogue, e.g. ``csl_apa``.

    Returns:
        The absolute path of the file.

    Raises:
        DocsUnavailableError: Naming what is missing, when epy_docs cannot
            be reached.
    """
    door = load_backend(IDENTITY_DOOR, why=f"resolve the asset {asset_id!r}")
    return _shared_docs_asset(door, asset_id)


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


def _inches(millimetres: float) -> float:
    return round(float(millimetres) / MM_PER_INCH, INCH_DECIMALS)


def design_display_name(design_id: str, language: str) -> str:
    """Return epy_docs's display name of one book design in ``language``."""
    return str(
        _door().document_profile_display_name(
            f"{BOOK_PROFILE_PREFIX}{design_id}", language
        )
    )


def book_design(design_id: str) -> dict[str, Any]:
    """Return what epy_docs declares for one book design, in inches.

    Reads the ``book_<design_id>`` document profile: its ``identity``,
    ``description``, ``page`` (width, height, bleed), ``margins`` (top,
    bottom, inside, outside, mirror) and ``components``. The type sizes
    are not in the profile yet, so they are not here.

    Raises:
        KeyError: Naming the known design ids, when epy_docs has no
            ``book_<design_id>`` profile.
    """
    door = _door()
    profile_id = f"{BOOK_PROFILE_PREFIX}{design_id}"
    known = tuple(
        item.removeprefix(BOOK_PROFILE_PREFIX)
        for item in door.list_document_profile_ids()
        if item.startswith(BOOK_PROFILE_PREFIX)
    )
    if design_id not in known:
        raise KeyError(
            f"epy_docs has no book profile {profile_id!r}; "
            f"known designs: {', '.join(known)}"
        )
    profile = door.load_document_profile(profile_id)
    page = profile["page"]
    margins = page["margins_mm"]
    return {
        "identity": str(profile["layout_id"]),
        "description": str(profile["description"]),
        "page": {
            "width_in": _inches(page["size_mm"]["width_mm"]),
            "height_in": _inches(page["size_mm"]["height_mm"]),
            "bleed_in": _inches(page["bleed_mm"]),
        },
        "margins": {
            "top_in": _inches(margins["top"]),
            "bottom_in": _inches(margins["bottom"]),
            "inside_in": _inches(margins["inner"]),
            "outside_in": _inches(margins["outer"]),
            "mirror": bool(page["two_sided"]),
        },
        "components": dict(profile["components"]),
    }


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
