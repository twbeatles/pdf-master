"""창 맨 위 한 줄: 문서 열기 · 되돌리기/다시 실행 · 도구 찾기 · 테마."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton

from ...core.i18n import tm
from ..fluent_widgets import PushButton, resolve_icon
from ..tool_finder import ToolFinder
from ..tool_sections import reveal_widget
from .theme import _theme_button_text


def _create_header(self):
    header = QHBoxLayout()
    header.setSpacing(6)

    self.btn_open_pdf = PushButton(tm.get("btn_open_pdf"))
    self.btn_open_pdf.setToolTip(tm.get("tooltip_open_pdf"))
    icon = resolve_icon("FOLDER")
    if icon is not None:
        self.btn_open_pdf.setIcon(icon)
    self.btn_open_pdf.clicked.connect(lambda: self._shortcut_open_file())
    header.addWidget(self.btn_open_pdf)
    header.addSpacing(6)

    self.btn_undo = QPushButton(tm.get("btn_undo"))
    self.btn_undo.setObjectName("toolbarBtn")
    self.btn_undo.clicked.connect(lambda: self._undo_action())
    header.addWidget(self.btn_undo)
    self.btn_redo = QPushButton(tm.get("btn_redo"))
    self.btn_redo.setObjectName("toolbarBtn")
    self.btn_redo.clicked.connect(lambda: self._redo_action())
    header.addWidget(self.btn_redo)
    self.undo_manager.on_change = self._sync_undo_buttons
    self._sync_undo_buttons()
    header.addSpacing(6)

    self.tool_finder = ToolFinder()
    self.tool_finder.setMinimumWidth(180)
    self.tool_finder.setMaximumWidth(420)
    self.tool_finder.toolChosen.connect(self._open_found_tool)
    self.tool_finder.noMatch.connect(
        lambda query: self.status_label.setText(tm.get("tool_finder_no_match", query))
    )
    header.addWidget(self.tool_finder, 3)
    header.addStretch(1)

    # 버튼은 현재 적용 중인 테마를 보여 주고, 누르면 다음 테마로 넘어간다.
    self.btn_theme = PushButton(_theme_button_text(self.settings.get("theme")))
    self.btn_theme.setMinimumSize(70, 32)
    self.btn_theme.setToolTip(tm.get("tooltip_theme_toggle"))
    self.btn_theme.clicked.connect(self._toggle_theme)
    header.addWidget(self.btn_theme)
    return header


def _sync_undo_buttons(self) -> None:
    """되돌릴 작업이 있을 때만 버튼을 켜고, 무엇을 되돌리는지 툴팁으로 알린다."""
    manager = self.undo_manager
    self.btn_undo.setEnabled(manager.can_undo)
    self.btn_undo.setToolTip(
        tm.get("tooltip_undo_next", manager.undo_description)
        if manager.can_undo
        else tm.get("undo_empty")
    )
    self.btn_redo.setEnabled(manager.can_redo)
    self.btn_redo.setToolTip(
        tm.get("tooltip_redo_next", manager.redo_description)
        if manager.can_redo
        else tm.get("redo_empty")
    )


def _open_found_tool(self, target) -> None:
    """찾은 도구로 이동한다. 미리보기를 크게 보던 중이면 도구 화면을 다시 연다."""
    if self._is_preview_focus_mode():
        self._set_preview_focus_mode(False)
    reveal_widget(target)


def _focus_tool_finder(self) -> None:
    self.tool_finder.setFocus(Qt.FocusReason.ShortcutFocusReason)
