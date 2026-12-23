from __future__ import annotations

import ast
import re
from dataclasses import replace
from pathlib import Path
from typing import cast

from epy_books import DesignSpec, get_design, get_profile
from epy_books._core import _validation
from epy_books._core._validation import (
    Severity,
    ValidationResult,
    validate_book,
)


def _validate(tmp_path: Path, **overrides):
    chapter = tmp_path / "c.md"
    body = overrides.pop("body", "# C\n\nTexto\n")
    chapter.write_text(body, encoding="utf-8")
    profile = get_profile("et_submission")
    return validate_book(
        profile=profile,
        design=get_design("aec_engineering"),
        root=tmp_path,
        title=overrides.pop("title", "Libro"),
        author=overrides.pop("author", "Autor"),
        chapters=overrides.pop("chapters", [chapter]),
        front_matter=overrides.pop("front_matter", None),
        back_matter=overrides.pop("back_matter", []),
        publication=overrides.pop("publication", {}),
    )


def test_validate_reports_missing_fields(tmp_path: Path):
    result = _validate(tmp_path, title="", author="", chapters=[])
    codes = {item.code for item in result}
    assert "title.missing" in codes
    assert "author.missing" in codes
    assert "chapters.missing" in codes
    assert result.ok is False
    assert len(result) > 0
    assert result.messages()
    assert bool(result) is True


def test_validate_errors_and_warnings(tmp_path: Path):
    result = _validate(
        tmp_path,
        chapters=[tmp_path / "missing.md"],
        body="# C\n\nTODO\n",
        front_matter=tmp_path / "missing-front.md",
        back_matter=[tmp_path / "missing-back.md"],
        publication={},
    )
    codes = {item.code for item in result}
    assert "chapter.missing" in codes
    assert "front_matter.missing" in codes
    assert "back_matter.missing" in codes
    assert "publication.ai_declaration" in codes
    assert "publication.permissions" in codes


def test_validate_empty_chapter_and_mirror_warning(tmp_path: Path):
    chapter = tmp_path / "empty.md"
    chapter.write_text("", encoding="utf-8")
    result = validate_book(
        profile=get_profile("et_submission"),
        design=get_design("aec_architecture"),
        root=tmp_path,
        title="Libro",
        author="Autor",
        chapters=[chapter],
        front_matter=None,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "chapter.empty" for item in result)


def test_validation_result_helpers():
    result = ValidationResult("p", "P")
    result.add("x", Severity.INFO, "mensaje")
    assert str(result.warnings[0]) == "[info] mensaje"
    assert result.ok is True
    assert len(result) == 1


def test_validation_extra_branches(tmp_path):
    profile = get_profile("et_submission")
    design = get_design("aec_engineering")
    chapter = tmp_path / "c.md"
    chapter.write_text("TODO", encoding="utf-8")
    result = validate_book(
        profile=profile,
        design=design,
        root=tmp_path,
        title="T",
        author="A",
        chapters=[chapter],
        front_matter=tmp_path,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "chapter.placeholder" for item in result)
    assert any(item.code == "front_matter.missing" for item in result)
    fake_design = type(
        "D",
        (),
        {"mirrored": True, "margins": {}, "components": {"index": False}},
    )()
    result = validate_book(
        profile=profile,
        design=cast("DesignSpec", fake_design),
        root=tmp_path / "missing",
        title="T",
        author="A",
        chapters=[],
        front_matter=None,
        back_matter=[],
        publication={},
    )
    assert any(item.code == "design.mirror" for item in result)
    assert any(item.code == "project.root" for item in result)
    require = replace(
        profile,
        validation={"require_isbn": True, "require_index": True},
    )
    result = validate_book(
        profile=require,
        design=get_design("et_manuscript"),
        root=tmp_path,
        title="T",
        author="A",
        chapters=[chapter],
        front_matter=None,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "publication.isbn" for item in result)
    assert any(item.code == "publication.index" for item in result)
    bad = tmp_path / "bad.md"
    bad.write_text("Fuente: elaboración propia", encoding="utf-8")
    result = validate_book(
        profile=profile,
        design=design,
        root=tmp_path,
        title="T",
        author="A",
        chapters=[bad],
        front_matter=None,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "caption.forbidden_source" for item in result)
    glyphs = tmp_path / "glyphs.md"
    glyphs.write_text("Estado: ✓", encoding="utf-8")
    result = validate_book(
        profile=profile,
        design=design,
        root=tmp_path,
        title="T",
        author="A",
        chapters=[glyphs],
        front_matter=None,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "glyph.unsafe" for item in result)
    heading = tmp_path / "heading.md"
    heading.write_text("## Vacío\n\n## Lleno\n\nTexto.\n", encoding="utf-8")
    result = validate_book(
        profile=profile,
        design=design,
        root=tmp_path,
        title="T",
        author="A",
        chapters=[heading],
        front_matter=None,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "heading.empty" for item in result)
    numbered = tmp_path / "numbered.md"
    numbered.write_text("## 1.1 Manual\n\nTexto.\n", encoding="utf-8")
    result = validate_book(
        profile=profile,
        design=design,
        root=tmp_path,
        title="T",
        author="A",
        chapters=[numbered],
        front_matter=None,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "heading.manual_number" for item in result)
    numbered.write_text(
        "### §17.1.1 Planteamiento\n\nTexto.\n",
        encoding="utf-8",
    )
    result = validate_book(
        profile=profile,
        design=design,
        root=tmp_path,
        title="T",
        author="A",
        chapters=[numbered],
        front_matter=None,
        back_matter=[],
        publication={"ai_declaration": "x", "permissions": ["x"]},
    )
    assert any(item.code == "heading.manual_number" for item in result)


def test_text_of_a_directory_is_empty(tmp_path):
    assert _validation._text(tmp_path) == ""


def test_validation_messages_have_no_unaccented_spanish() -> None:
    """Owner rule: the validator messages carry their accents."""
    forms = {
        "titulo", "capitulo", "capitulos", "diseno", "margenes", "declaracion",
        "vacio", "indice", "analitico", "raiz",
    }  # fmt: skip
    tree = ast.parse(Path(_validation.__file__).read_text(encoding="utf-8"))
    offenders = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and forms & {w.lower() for w in re.findall(r"[^\W\d_]+", node.value)}
    ]
    assert offenders == []
