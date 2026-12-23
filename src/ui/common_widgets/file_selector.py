from __future__ import annotations

import logging
import os
from typing import Any

from PySide6.QtCore import QObject, QSize, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMenu,
    QPushButton,
    QWidget,
)

from ...core.settings import load_settings
from ..fluent_widgets import set_fluent_icon
from .drop_zone import DropZoneWidget

logger = logging.getLogger(__name__)


class FileSelectorWidget(QWidget):
    """파일 선택 위젯 (드롭존 + 버튼)"""

    pathChanged = Signal(str)

    def __init__(
        self,
        placeholder: str | None = None,
        extensions: list[str] | tuple[str, ...] | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.extensions = list(extensions or [".pdf"])
        self._follows_active = False
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.drop_zone = DropZoneWidget(self.extensions, self)
        self.drop_zone.fileDropped.connect(self._on_file_dropped)
        self.drop_zone.clicked.connect(self.browse_file)
        layout.addWidget(self.drop_zone, 1)

        from ...core.i18n import tm

        self.btn_browse = QPushButton(tm.get("btn_browse"))
        self.btn_browse.setObjectName("secondaryBtn")
        self.btn_browse.setToolTip(tm.get("tooltip_browse_file"))
        self.btn_browse.clicked.connect(self.browse_file)

        # 최근 파일 버튼
        self.btn_recent = self._icon_button(
            "HISTORY", tm.get("recent_files"), tm.get("btn_recent_short")
        )
        self.recent_menu = QMenu(self)
        self.btn_recent.setMenu(self.recent_menu)
        self.recent_menu.aboutToShow.connect(self._update_recent_menu)
        # 최근 파일 목록은 PDF만 담으므로 이미지 등 다른 형식 선택칸에서는 숨긴다.
        self.btn_recent.setVisible(".pdf" in self.extensions)

        self.btn_clear = self._icon_button(
            "CLOSE", tm.get("tooltip_clear_file"), tm.get("btn_clear")
        )
        self.btn_clear.setEnabled(False)
        self.btn_clear.clicked.connect(self.clear_path)

        layout.addWidget(self.btn_browse)
        layout.addWidget(self.btn_recent)
        layout.addWidget(self.btn_clear)

    def _icon_button(self, icon: str, tooltip: str, name: str) -> QPushButton:
        button = QPushButton()
        button.setObjectName("secondaryBtn")
        button.setToolTip(tooltip)
        button.setAccessibleName(name)
        button.setIconSize(QSize(14, 14))
        if set_fluent_icon(button, icon, fallback_text=name):
            button.setFixedWidth(36)
        return button

    def _update_recent_menu(self):
        """최근 파일 메뉴 업데이트"""
        self.recent_menu.clear()
        settings = self._get_settings_snapshot()
        recent_value = settings.get("recent_files", [])
        recent = recent_value if isinstance(recent_value, list) else []
        if not recent:
            from ...core.i18n import tm

            action = self.recent_menu.addAction(tm.get("no_recent_files"))
            if action is not None:
                action.setEnabled(False)
        else:
            for path in recent[:10]:
                if isinstance(path, str) and os.path.exists(path):
                    action = self.recent_menu.addAction(os.path.basename(path))
                    if action is not None:
                        action.setToolTip(path)
                        action.triggered.connect(
                            lambda checked=False, p=path: self._load_recent(p)
                        )

    def _get_settings_snapshot(self) -> dict[str, Any]:
        """Prefer shared in-memory settings to avoid repeated disk reads."""
        current: QObject | None = self.parent()
        while current is not None:
            settings = getattr(current, "settings", None)
            if isinstance(settings, dict):
                return settings
            current = current.parent()
        return load_settings()

    def _load_recent(self, path: str):
        """최근 파일 로드"""
        self.set_path(path)
        self.pathChanged.emit(path)

    def browse_file(self):
        ext_filter = " ".join([f"*{e}" for e in self.extensions])
        from ...core.i18n import tm

        f, _ = QFileDialog.getOpenFileName(
            self, tm.get("file"), "", f"{tm.get('file')} ({ext_filter})"
        )
        if f:
            self.set_path(f)
            self.pathChanged.emit(f)

    def _on_file_dropped(self, path: str):
        self._follows_active = False
        self.btn_clear.setEnabled(bool(path))
        self.pathChanged.emit(path)

    def follows_active(self) -> bool:
        """이 칸의 파일이 '보고 있던 문서'라서 새 문서를 따라가야 하는지."""
        return self._follows_active

    def set_follows_active(self, follows: bool) -> None:
        self._follows_active = bool(follows)

    def get_path(self) -> str:
        return self.drop_zone.get_path()

    def set_path(self, path: str):
        self._follows_active = False
        self.drop_zone.set_path(path)
        self.btn_clear.setEnabled(bool(path))

    def clear_path(self):
        self.set_path("")
        self.pathChanged.emit("")

    def set_theme(self, is_dark: bool):
        """테마 변경 시 위젯 스타일 동기화"""
        self.drop_zone.set_theme(is_dark)
