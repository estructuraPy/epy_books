"""Small interior-design dialog for the book tab."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QSpinBox,
)

from epy_books._core import _i18n as i18n

_PAGES = {
    "Letter 8.5 x 11": (8.5, 11.0),
    "A4 8.27 x 11.69": (8.27, 11.69),
    "7 x 10": (7.0, 10.0),
    "6 x 9": (6.0, 9.0),
    "5.5 x 8.5": (5.5, 8.5),
}


class DesignDialog(QDialog):
    """Choose page size, margins and the main book toggles."""

    def __init__(self, design: dict[str, Any]) -> None:
        """Build the dialog from the current design mapping."""
        super().__init__()
        self.setWindowTitle(i18n.TRANSLATOR.tr("Interior design"))
        page = design["page"]
        margins = design["margins"]
        typography = design["typography"]
        components = design["components"]

        size = (float(page["width_in"]), float(page["height_in"]))
        self._sizes = dict(_PAGES)
        if size not in self._sizes.values():
            self._sizes[f"{size[0]:g} x {size[1]:g}"] = size
        self.page = QComboBox()
        for label in self._sizes:
            self.page.addItem(i18n.TRANSLATOR.tr(label))
        self.page.setCurrentIndex(list(self._sizes.values()).index(size))

        self.top = _margin(margins["top_in"])
        self.bottom = _margin(margins["bottom_in"])
        self.inside = _margin(margins["inside_in"])
        self.outside = _margin(margins["outside_in"])
        self.body = QSpinBox()
        self.body.setRange(9, 14)
        self.body.setValue(round(float(typography["body_size_pt"])))
        self.running = QCheckBox(i18n.TRANSLATOR.tr("Running heads"))
        self.running.setChecked(bool(components["running_head"]))
        self.index = QCheckBox(i18n.TRANSLATOR.tr("Analytic index"))
        self.index.setChecked(bool(components["index"]))

        form = QFormLayout(self)
        form.addRow(i18n.TRANSLATOR.tr("Page"), self.page)
        form.addRow(i18n.TRANSLATOR.tr("Top margin"), self.top)
        form.addRow(i18n.TRANSLATOR.tr("Bottom margin"), self.bottom)
        form.addRow(i18n.TRANSLATOR.tr("Inside margin"), self.inside)
        form.addRow(i18n.TRANSLATOR.tr("Outside margin"), self.outside)
        form.addRow(i18n.TRANSLATOR.tr("Body (pt)"), self.body)
        form.addRow("", self.running)
        form.addRow("", self.index)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def payload(self, base: dict[str, Any]) -> dict[str, Any]:
        """Return the design mapping with the dialog values applied."""
        width, height = list(self._sizes.values())[self.page.currentIndex()]
        data = dict(base)
        data["page"] = {
            **base["page"],
            "width_in": width,
            "height_in": height,
        }
        data["margins"] = {
            **base["margins"],
            "top_in": self.top.value(),
            "bottom_in": self.bottom.value(),
            "inside_in": self.inside.value(),
            "outside_in": self.outside.value(),
        }
        data["typography"] = {
            **base["typography"],
            "body_size_pt": float(self.body.value()),
        }
        data["components"] = {
            **base["components"],
            "running_head": self.running.isChecked(),
            "index": self.index.isChecked(),
        }
        return data


def _margin(value: float) -> QDoubleSpinBox:
    spin = QDoubleSpinBox()
    spin.setRange(0.3, 3.0)
    spin.setSingleStep(0.05)
    spin.setDecimals(2)
    spin.setValue(float(value))
    return spin
