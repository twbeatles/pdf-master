from __future__ import annotations

import logging
import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
)

from ..fluent_widgets import resolve_icon
from .elided_label import ElidedLabel

logger = logging.getLogger(__name__)

_ICON_SIZE = 16

_COLORS = {
    # (테두리, 배경, 안내 글자, 파일 이름)
    True: ("#3d4a5f", "#0f1318", "#94a3b8", "#f0f4f8"),
    False: ("#cbd5e1", "#ffffff", "#64748b", "#1e293b"),
}
_ACCENT = {True: "#4f8cff", False: "#2563eb"}


class DropZoneWidget(QFrame):
    """한 줄짜리 파일 칸. 비어 있으면 끌어다 놓기 안내, 고르면 파일 이름을 보여 준다."""

    fileDropped = Signal(str)
    clicked = Signal()

    def __init__(
        self, accept_extensions: list[str] | tuple[str, ...] | None = None, parent=None
    ):
        super().__init__(parent)
        self.accept_extensions = list(accept_extensions or [".pdf"])
        self.setAcceptDrops(True)
        self.setMinimumHeight(36)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._current_path = ""
        self._is_dragging = False
        self._is_dark_theme = True

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
        layout.setSpacing(8)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(_ICON_SIZE, _ICON_SIZE)

        from ...core.i18n import tm

        self.text_label = ElidedLabel(tm.get("drop_title"))
        self.path_label = ElidedLabel("")

        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label, 1)
        layout.addWidget(self.path_label, 1)

        self._apply_theme_style()
        self._sync_selection_state()

    def mouseReleaseEvent(self, a0):
        if (
            a0 is not None
            and a0.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(a0.pos())
        ):
            self.clicked.emit()
        super().mouseReleaseEvent(a0)

    def _sync_selection_state(self):
        """파일이 선택되면 안내 문구 대신 파일 이름만 보여 준다."""
        from ...core.i18n import tm

        has_path = bool(self._current_path)
        self.path_label.setText(os.path.basename(self._current_path))
        self.text_label.setVisible(not has_path)
        self.path_label.setVisible(has_path)
        self.setToolTip(self._current_path if has_path else tm.get("drop_hint"))
        self._apply_theme_style()

    def set_theme(self, is_dark: bool):
        self._is_dark_theme = is_dark
        self._apply_theme_style()

    def _apply_theme_style(self):
        border, background, hint, name = _COLORS[self._is_dark_theme]
        accent = _ACCENT[self._is_dark_theme]
        # 점선은 '여기에 놓을 수 있다'는 뜻이므로 비어 있을 때만 쓴다.
        line = "solid" if self._current_path or self._is_dragging else "dashed"
        edge = accent if self._is_dragging else border
        self.setStyleSheet(f"""
            DropZoneWidget {{
                border: 1px {line} {edge};
                border-radius: 6px;
                background: {background};
            }}
            DropZoneWidget:hover {{
                border-color: {accent};
            }}
        """)
        text_color = accent if self._is_dragging else hint
        self.text_label.setStyleSheet(
            f"color: {text_color}; font-size: 12px; font-weight: 400;"
        )
        self.path_label.setStyleSheet(
            f"color: {name}; font-size: 13px; font-weight: 600;"
        )
        icon = resolve_icon("DOCUMENT")
        if icon is not None:
            from PySide6.QtGui import QColor

            tint = name if self._current_path else hint
            self.icon_label.setPixmap(
                icon.icon(color=QColor(tint)).pixmap(_ICON_SIZE, _ICON_SIZE)
            )

    def _accepts(self, path: str) -> bool:
        return any(path.lower().endswith(ext) for ext in self.accept_extensions)

    def _set_dragging(self, dragging: bool) -> None:
        from ...core.i18n import tm

        self._is_dragging = dragging
        self.text_label.setText(tm.get("drop_success" if dragging else "drop_title"))
        self._apply_theme_style()

    def dragEnterEvent(self, a0: QDragEnterEvent | None):
        mime_data = a0.mimeData() if a0 is not None else None
        if mime_data is not None and mime_data.hasUrls():
            if any(self._accepts(url.toLocalFile()) for url in mime_data.urls()):
                self._set_dragging(True)
                if a0 is not None:
                    a0.acceptProposedAction()
                return
        if a0 is not None:
            a0.ignore()

    def dragLeaveEvent(self, a0: QDragLeaveEvent | None):
        self._set_dragging(False)
        if a0 is not None:
            super().dragLeaveEvent(a0)

    def dropEvent(self, a0: QDropEvent | None):
        self._set_dragging(False)
        mime_data = a0.mimeData() if a0 is not None else None
        if mime_data is not None and mime_data.hasUrls():
            for url in mime_data.urls():
                path = url.toLocalFile()
                if self._accepts(path):
                    self.set_path(path)
                    self.fileDropped.emit(path)
                    if a0 is not None:
                        a0.acceptProposedAction()
                    return
        if a0 is not None:
            a0.ignore()

    def get_path(self) -> str:
        return self._current_path

    def set_path(self, path: str):
        self._current_path = path
        self._sync_selection_state()
