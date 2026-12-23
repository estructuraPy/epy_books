from __future__ import annotations

import pytest

from epy_books import available_designs, get_design
from epy_books._core import _i18n
from epy_books._design._widgets import design_dialog
from epy_books._design._widgets.design_dialog import DesignDialog

_IDS = [item[0] for item in available_designs("es")]


@pytest.mark.parametrize("design_id", _IDS)
def test_dialog_mirrors_every_design(design_id):
    design = get_design(design_id).to_epy_docs()
    dialog = DesignDialog(design)
    result = dialog.payload(design)
    assert result["margins"]["top_in"] == pytest.approx(
        design["margins"]["top_in"]
    )
    assert (
        result["components"]["running_head"]
        is (design["components"]["running_head"])
    )
    assert result["components"]["index"] is design["components"]["index"]
    assert result["typography"]["body_size_pt"] == pytest.approx(
        round(design["typography"]["body_size_pt"])
    )


@pytest.mark.parametrize(
    ("size", "label"),
    [
        ((8.5, 11.0), "Carta 8.5 x 11"),
        ((8.27, 11.69), "A4 8.27 x 11.69"),
        ((7.0, 10.0), "7 x 10"),
        ((6.0, 9.0), "6 x 9"),
        ((5.5, 8.5), "5.5 x 8.5"),
    ],
)
def test_page_combo_selects_the_matching_size(size, label):
    design = get_design("aec_engineering").to_epy_docs()
    design["page"] = {
        **design["page"],
        "width_in": size[0],
        "height_in": size[1],
    }
    dialog = DesignDialog(design)
    assert dialog.page.currentText() == label
    payload = dialog.payload(design)["page"]
    assert (payload["width_in"], payload["height_in"]) == size


def test_a_page_size_outside_the_list_is_offered_as_its_own_entry():
    design = get_design("aec_engineering").to_epy_docs()
    design["page"] = {**design["page"], "width_in": 9.0, "height_in": 9.5}
    dialog = DesignDialog(design)
    assert dialog.page.count() == 6
    assert dialog.page.currentText() == "9 x 9.5"
    payload = dialog.payload(design)["page"]
    assert (payload["width_in"], payload["height_in"]) == (9.0, 9.5)


@pytest.mark.parametrize(
    ("language", "title", "first"),
    [
        ("es", "Diseño interior", "Carta 8.5 x 11"),
        ("en", "Interior design", "Letter 8.5 x 11"),
    ],
)
def test_labels_follow_the_language(language, title, first):
    _i18n.TRANSLATOR.set_language(language)
    dialog = DesignDialog(get_design("aec_engineering").to_epy_docs())
    assert dialog.windowTitle() == title
    assert dialog.page.itemText(0) == first


def test_edits_flow_into_the_payload():
    design = get_design("aec_engineering").to_epy_docs()
    dialog = DesignDialog(design)
    dialog.page.setCurrentIndex(3)
    dialog.top.setValue(1.5)
    dialog.bottom.setValue(1.6)
    dialog.inside.setValue(1.7)
    dialog.outside.setValue(1.8)
    dialog.body.setValue(10)
    dialog.running.setChecked(True)
    dialog.index.setChecked(True)
    result = dialog.payload(design)
    assert (result["page"]["width_in"], result["page"]["height_in"]) == (
        6.0,
        9.0,
    )
    assert [
        result["margins"][k]
        for k in ("top_in", "bottom_in", "inside_in", "outside_in")
    ] == pytest.approx([1.5, 1.6, 1.7, 1.8])
    assert result["typography"]["body_size_pt"] == 10.0
    assert result["components"]["running_head"] is True
    assert result["components"]["index"] is True
    assert design["page"]["width_in"] != 6.0


def test_margin_spin_is_bounded():
    spin = design_dialog._margin(1.25)
    assert (spin.minimum(), spin.maximum()) == (0.3, 3.0)
    assert spin.value() == pytest.approx(1.25)
