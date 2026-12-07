"""A push button that shortens its caption when its layout cannot fit the full one."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QPushButton, QStyle, QStyleOptionButton, QWidget


class FittingButton(QPushButton):
    """Request space for the full caption and switch to the shorter caption when space is limited."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._full_caption = ""
        self._short_caption = ""

    def set_captions(self, full: str, short: str) -> None:
        self._full_caption = full
        self._short_caption = short
        self.updateGeometry()
        # Lay out the parent now, so the caption suits the width the button actually gets.
        parent = self.parentWidget()
        if parent is not None and parent.layout() is not None:
            parent.layout().activate()
        self._show_fitting_caption()

    def sizeHint(self) -> QSize:
        return self._size_for(self._full_caption)

    def minimumSizeHint(self) -> QSize:
        return min(self._size_for(self._full_caption), self._size_for(self._short_caption), key=QSize.width)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._show_fitting_caption()

    def _show_fitting_caption(self) -> None:
        full_width = self._size_for(self._full_caption).width()
        short_width = self._size_for(self._short_caption).width()
        use_short = self.width() < full_width and short_width < full_width
        self.setText(self._short_caption if use_short else self._full_caption)

    def _size_for(self, caption: str) -> QSize:
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.text = caption
        text_size = self.fontMetrics().size(Qt.TextFlag.TextShowMnemonic, caption)
        return self.style().sizeFromContents(QStyle.ContentsType.CT_PushButton, option, text_size, self)
