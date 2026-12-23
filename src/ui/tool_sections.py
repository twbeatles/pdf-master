"""도구 화면의 '한 번에 하나만 펼치는' 목록.

도구를 모두 펼쳐 세로로 쌓으면 화면의 몇 배를 스크롤해야 하고 어떤 도구가 있는지
보이지 않는다. 각 QGroupBox를 제목 줄 + 본문으로 감싸 제목 목록이 먼저 보이게 한다.
QGroupBox와 그 안의 위젯은 그대로 재사용하므로 속성 이름·시그널 계약은 바뀌지 않는다.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGroupBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .fluent_widgets import set_fluent_icon
from .tab_shell import TabShell

logger = logging.getLogger(__name__)

SECTION_SPACING = 6


class ToolSection(QFrame):
    """제목 줄을 누르면 본문이 펼쳐지는 도구 한 칸."""

    toggled = Signal(bool)

    def __init__(self, body: QGroupBox, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("toolSection")
        self.body = body
        self._title = body.title()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # "&"는 버튼에서 단축키 표시로 쓰여 사라지므로 두 번 적는다.
        self.header = QPushButton(self._title.replace("&", "&&"))
        self.header.setAccessibleName(self._title)
        self.header.setObjectName("toolSectionHeader")
        self.header.setCheckable(True)
        self.header.setIconSize(QSize(12, 12))
        self.header.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header.toggled.connect(self._on_header_toggled)
        layout.addWidget(self.header)

        body.setTitle("")
        body.setObjectName("toolSectionBody")
        body.setAccessibleName(self._title)
        layout.addWidget(body)
        body.setVisible(False)
        self._sync_chevron(False)

    def title(self) -> str:
        return self._title

    def is_open(self) -> bool:
        return self.header.isChecked()

    def set_open(self, opened: bool) -> None:
        self.header.setChecked(bool(opened))

    def _on_header_toggled(self, opened: bool) -> None:
        self.body.setVisible(opened)
        self._sync_chevron(opened)
        self.toggled.emit(opened)

    def _sync_chevron(self, opened: bool) -> None:
        set_fluent_icon(self.header, "CHEVRON_DOWN_MED" if opened else "CHEVRON_RIGHT_MED")


def collapse_into_sections(
    host, layout: QVBoxLayout, *, open_first: bool = False
) -> list[ToolSection]:
    """layout 안의 QGroupBox들을 ToolSection으로 감싸고 host에 등록한다."""
    sections: list[ToolSection] = []
    for index in range(layout.count()):
        item = layout.itemAt(index)
        body = item.widget() if item is not None else None
        if not isinstance(body, QGroupBox):
            continue
        layout.removeWidget(body)
        section = ToolSection(body)
        layout.insertWidget(index, section)
        sections.append(section)
    layout.setSpacing(SECTION_SPACING)
    # 칸 자체에 여백이 있으므로 바깥 여백은 줄여 입력란에 폭을 준다.
    layout.setContentsMargins(0, 2, 4, 2)

    for section in sections:
        section.toggled.connect(
            lambda opened, current=section: _on_section_toggled(
                host, sections, current, opened
            )
        )
    registry = getattr(host, "_tool_sections", None)
    if registry is None:
        registry = []
        host._tool_sections = registry
    registry.extend(sections)

    if open_first and sections:
        sections[0].set_open(True)
    return sections


def _on_section_toggled(
    host, siblings: list[ToolSection], current: ToolSection, opened: bool
) -> None:
    if not opened:
        return
    for sibling in siblings:
        if sibling is not current and sibling.is_open():
            sibling.set_open(False)
    # 숨어 있던 파일 선택칸에도 지금 보고 있는 PDF를 이어 준다 (배치가 끝난 뒤).
    carry: Callable[[], object] | None = getattr(
        host, "_carry_active_pdf_to_visible_tools", None
    )

    def settle() -> None:
        try:
            if callable(carry):
                carry()
            _scroll_to_top(current)
        except RuntimeError:
            logger.debug("Tool section closed before settling", exc_info=True)

    QTimer.singleShot(0, current, settle)


def _scroll_to_top(section: ToolSection) -> None:
    """펼친 도구가 화면 밖에 있으면 제목 줄이 맨 위에 오도록 옮긴다."""
    parent = section.parentWidget()
    while parent is not None and not isinstance(parent, QScrollArea):
        parent = parent.parentWidget()
    if parent is None or parent.widget() is None:
        return
    content = parent.widget()
    layout = content.layout()
    if layout is not None:
        layout.activate()
    top = section.mapTo(content, section.rect().topLeft()).y()
    bar = parent.verticalScrollBar()
    visible_top = bar.value()
    visible_bottom = visible_top + parent.viewport().height()
    if top < visible_top or top + section.sizeHint().height() > visible_bottom:
        bar.setValue(max(0, top - SECTION_SPACING))


def reveal_widget(widget: QWidget) -> None:
    """widget이 들어 있는 메뉴·하위 탭으로 이동하고, 도구 칸이면 펼친다."""
    chain: list[QWidget] = []
    current: QWidget | None = widget
    while current is not None:
        if isinstance(current, TabShell):
            for child in chain:
                index = current.indexOf(child)
                if index >= 0:
                    current.setCurrentIndex(index)
                    break
        chain.append(current)
        current = current.parentWidget()
    if isinstance(widget, ToolSection):
        widget.set_open(True)
        widget.header.setFocus(Qt.FocusReason.ShortcutFocusReason)


__all__ = ["ToolSection", "collapse_into_sections", "reveal_widget"]
