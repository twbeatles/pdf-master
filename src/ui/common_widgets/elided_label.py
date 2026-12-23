from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtWidgets import QLabel, QStyle, QStyleOption


class ElidedLabel(QLabel):
    """한 줄 라벨. 폭이 모자라면 가운데를 줄이고 `text()`는 전체 문구를 유지한다.

    파일 이름은 앞(제목)과 뒤(확장자·버전)가 모두 중요해서 가운데를 줄인다.
    """

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        return QSize(24, hint.height())

    def paintEvent(self, a0: QPaintEvent | None) -> None:
        painter = QPainter(self)
        option = QStyleOption()
        option.initFrom(self)
        style = self.style()
        style.drawPrimitive(QStyle.PrimitiveElement.PE_Widget, option, painter, self)
        rect = self.contentsRect()
        text = self.fontMetrics().elidedText(
            self.text().replace("\n", " "),
            Qt.TextElideMode.ElideMiddle,
            rect.width(),
        )
        style.drawItemText(
            painter,
            rect,
            int(self.alignment().value),
            option.palette,
            self.isEnabled(),
            text,
            self.foregroundRole(),
        )


__all__ = ["ElidedLabel"]
