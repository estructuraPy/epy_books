"""Book editor tab: structure, profile and design controls."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from epy_export.epy_suite_connect import (
    AppearanceGallery,
    DiagramInsertDialog,
    appearance_label,
    diagram_owner,
)
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from epy_books import Book, DesignSpec, available_designs, available_profiles
from epy_books._core import _i18n as i18n
from epy_books._design._widgets.design_dialog import DesignDialog
from epy_books.epy_suite_connect._adapters import docs_bridge

IDENTITY = "identity"
FORMAT = "format"
_GALLERY_HEIGHT = 400
_THUMBNAIL = QSize(112, 146)


class BookTab(QWidget):
    """One open book project."""

    def __init__(self, path: str | Path) -> None:
        """Open a book and build its controls."""
        super().__init__()
        self.path = Path(path)
        self.book = Book.from_file(self.path)
        self.setWindowTitle(self.book.manifest.title)
        self._texts: list[tuple[Callable[[str], None], str]] = []
        self._galleries: dict[str, AppearanceGallery] = {}

        title = QLabel(f"<h2>{self.book.manifest.title}</h2>")
        subtitle = QLabel(self.book.manifest.subtitle)
        subtitle.setWordWrap(True)

        self.profile = QComboBox()
        for profile_id, name in available_profiles():
            self.profile.addItem(name, profile_id)
        self.profile.setCurrentIndex(
            max(0, self.profile.findData(self.book.profile_id))
        )

        self.design = QComboBox()
        language = i18n.TRANSLATOR.current_language()
        for design_id, name in available_designs(language):
            self.design.addItem(name, design_id)
        self.design.setCurrentIndex(
            max(0, self.design.findData(self.book.design_id))
        )

        controls = QHBoxLayout()
        controls.addWidget(self._lbl("Profile"))
        controls.addWidget(self.profile)
        controls.addWidget(self._lbl("Design"))
        controls.addWidget(self.design)
        controls.addStretch(1)

        self._gallery_boxes: dict[str, QVBoxLayout] = {}
        appearance = QHBoxLayout()
        for axis, key, stretch in (
            (IDENTITY, "Identity", 3),
            (FORMAT, "Page format", 2),
        ):
            box = QVBoxLayout()
            box.addWidget(self._lbl(key))
            self._gallery_boxes[axis] = box
            appearance.addLayout(box, stretch)
        self._build_galleries()

        self.chapters = QTableWidget(0, 3)
        self.chapters.setHorizontalHeaderLabels(
            ["#", i18n.TRANSLATOR.tr("Chapter"), i18n.TRANSLATOR.tr("File")]
        )
        self.chapters.horizontalHeader().setStretchLastSection(True)
        self.chapters.itemSelectionChanged.connect(self._show_chapter)
        for row, chapter in enumerate(self.book.manifest.chapters):
            self.chapters.insertRow(row)
            values = (
                str(chapter.number or ""),
                chapter.title,
                chapter.name,
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.chapters.setItem(row, column, item)

        self.validate = self._btn("Validate")
        self.validate.clicked.connect(self._validate)
        self.export = self._btn("Export PDF")
        self.export.clicked.connect(self._export_pdf)
        self.design_button = self._btn("Design...")
        self.design_button.clicked.connect(self._edit_design)
        actions = QHBoxLayout()
        actions.addWidget(self.validate)
        actions.addWidget(self.design_button)
        actions.addWidget(self.export)
        actions.addStretch(1)

        self.preview = QTextBrowser()
        self.preview.setOpenExternalLinks(False)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.chapters)
        split.addWidget(self.preview)
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 3)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(controls)
        layout.addLayout(appearance)
        layout.addWidget(split, 1)
        layout.addLayout(actions)

    def _lbl(self, key: str) -> QLabel:
        label = QLabel(i18n.TRANSLATOR.tr(key))
        self._texts.append((label.setText, key))
        return label

    def _btn(self, key: str) -> QPushButton:
        button = QPushButton(i18n.TRANSLATOR.tr(key))
        self._texts.append((button.setText, key))
        return button

    def retranslate(self) -> None:
        """Relabel the controls after a language change."""
        for setter, key in self._texts:
            setter(i18n.TRANSLATOR.tr(key))
        self.chapters.setHorizontalHeaderLabels(
            ["#", i18n.TRANSLATOR.tr("Chapter"), i18n.TRANSLATOR.tr("File")]
        )
        self._build_galleries()

    def _build_galleries(self) -> None:
        """Draw the identity and page-format galleries in the UI language.

        The galleries carry their names from construction, so a language
        change builds them again at the book's current choice.
        """
        selected = {
            IDENTITY: self.book.identity,
            FORMAT: self.book.page_format,
        }
        for axis, box in self._gallery_boxes.items():
            gallery = AppearanceGallery(
                axis,
                language=i18n.TRANSLATOR.current_language(),
                size=_THUMBNAIL,
                current_id=selected[axis],
            )
            gallery.setFixedHeight(_GALLERY_HEIGHT)
            gallery.chosen.connect(self._apply_appearance)
            previous = self._galleries.get(axis)
            if previous is not None:
                box.removeWidget(previous)
                previous.deleteLater()
            box.addWidget(gallery)
            self._galleries[axis] = gallery

    @property
    def identity_gallery(self) -> AppearanceGallery:
        """Return the gallery that chooses the identity."""
        return self._galleries[IDENTITY]

    @property
    def format_gallery(self) -> AppearanceGallery:
        """Return the gallery that chooses the page format."""
        return self._galleries[FORMAT]

    def _apply_appearance(self) -> None:
        page_format = self.format_gallery.current_id()
        if page_format not in docs_bridge.list_page_formats():
            QMessageBox.information(
                self,
                i18n.TRANSLATOR.tr("Page format"),
                i18n.TRANSLATOR.tr("{name} is not a book page format.").format(
                    name=appearance_label(
                        FORMAT, page_format, i18n.TRANSLATOR.current_language()
                    )
                ),
            )
            self.format_gallery.set_current_id(self.book.page_format)
            return
        self.book.apply_appearance(
            self.identity_gallery.current_id(), page_format
        )

    def insert_diagram(self) -> None:
        """Add a diagram, chosen in the shared dialog, to the selected chapter.

        The block is appended to the chapter's text (in the store when the
        book has one) and the preview shows it.
        """
        row = self.chapters.currentRow()
        if row < 0 or row >= len(self.book.manifest.chapters):
            QMessageBox.information(
                self,
                i18n.TRANSLATOR.tr("Insert diagram"),
                i18n.TRANSLATOR.tr(
                    "Select the chapter that receives the diagram."
                ),
            )
            return
        dialog = DiagramInsertDialog(
            diagram_owner(),
            language=i18n.TRANSLATOR.current_language(),
            identity_id=self.book.identity,
            parent=self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        chapter = self.book.manifest.chapters[row]
        self.book.append_to_chapter(
            chapter.source, dialog.markdown(), message="diagram"
        )
        self._show_chapter()

    def _show_chapter(self) -> None:
        row = self.chapters.currentRow()
        if row < 0 or row >= len(self.book.manifest.chapters):
            return
        chapter = self.book.manifest.chapters[row]
        try:
            text = self.book.text_for(chapter.source)
        except FileNotFoundError:
            text = ""
        self.preview.setMarkdown(text or i18n.TRANSLATOR.tr("No content."))

    def close(self) -> bool:
        """Close the book store, then the tab."""
        self.book.close()
        return super().close()

    def _validate(self) -> None:
        profile_id = str(self.profile.currentData())
        result = self.book.validate(profile_id)
        if result.ok:
            QMessageBox.information(
                self,
                i18n.TRANSLATOR.tr("Validation"),
                i18n.TRANSLATOR.tr("The book passes."),
            )
            return
        QMessageBox.warning(
            self,
            i18n.TRANSLATOR.tr("Validation"),
            "\n".join(item.message for item in result),
        )

    def _edit_design(self) -> None:
        current = self.book.design(str(self.design.currentData()))
        dialog = DesignDialog(current.to_epy_docs())
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.payload(current.to_epy_docs())
        updated = DesignSpec.from_row(
            {
                **payload,
                "id": current.id,
                "description": current.description,
                "identity": current.identity,
            }
        )
        self.book.apply_design(updated)
        QMessageBox.information(
            self,
            i18n.TRANSLATOR.tr("Design"),
            i18n.TRANSLATOR.tr("Design updated."),
        )

    def _export_pdf(self) -> None:
        target, _ = QFileDialog.getSaveFileName(
            self,
            i18n.TRANSLATOR.tr("Export PDF"),
            f"{self.book.manifest.stem}.pdf",
            "PDF (*.pdf)",
        )
        if not target:
            return
        try:
            self.book.to_pdf(target, design=str(self.design.currentData()))
        except Exception as exc:
            QMessageBox.critical(
                self, i18n.TRANSLATOR.tr("Export PDF"), str(exc)
            )
            return
        QMessageBox.information(
            self,
            i18n.TRANSLATOR.tr("Export PDF"),
            i18n.TRANSLATOR.tr("PDF generated."),
        )
