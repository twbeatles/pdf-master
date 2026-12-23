"""도구 찾기 (Ctrl+K): 이름·버튼 문구·비슷한 말로 도구를 찾아 바로 연다."""

from __future__ import annotations

import logging

from PySide6.QtCore import QModelIndex, Qt, Signal
from PySide6.QtGui import QFocusEvent, QKeyEvent, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractButton,
    QCompleter,
    QLabel,
    QLineEdit,
    QWidget,
)

from ..core.i18n import tm
from .fluent_widgets import resolve_icon
from .tab_shell import TabShell
from .tool_sections import ToolSection
from .widgets import FileSelectorWidget

logger = logging.getLogger(__name__)

_MATCH_ROLE = int(Qt.ItemDataRole.UserRole) + 1
_TARGET_ROLE = int(Qt.ItemDataRole.UserRole) + 2


def _aliases() -> dict[str, str]:
    """`이름 키:비슷한 말 ...` 줄들을 {표시 이름: 비슷한 말}로 바꾼다."""
    result: dict[str, str] = {}
    for line in tm.get("tool_search_aliases").splitlines():
        key, _, words = line.partition(":")
        if key.strip() and words.strip():
            result[tm.get(key.strip())] = words.strip()
    return result


def _inner_text(section: ToolSection) -> str:
    """도구 안의 버튼·라벨 문구 (모든 도구에 똑같이 있는 파일 선택칸은 제외)."""
    selectors = section.findChildren(FileSelectorWidget)
    words: list[str] = []
    for child in section.body.findChildren(QWidget):
        if not isinstance(child, (QAbstractButton, QLabel)):
            continue
        if any(selector.isAncestorOf(child) for selector in selectors):
            continue
        words.append(child.text())
    return " ".join(words)


def _match_text(*parts: str) -> str:
    joined = " ".join(part for part in parts if part)
    # 띄어쓰기를 다르게 쳐도 찾도록 붙여 쓴 형태를 함께 둔다.
    return f"{joined} {joined.replace(' ', '')}"


class ToolFinder(QLineEdit):
    """검색어를 고르면 해당 화면(QWidget)을 `toolChosen`으로 알린다."""

    toolChosen = Signal(object)
    noMatch = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("toolFinder")
        self.setPlaceholderText(tm.get("tool_finder_placeholder"))
        self.setAccessibleName(tm.get("tool_finder_name"))
        self.setToolTip(tm.get("tool_finder_name"))
        self.setClearButtonEnabled(True)
        icon = resolve_icon("SEARCH")
        if icon is not None:
            self.addAction(icon.qicon(), QLineEdit.ActionPosition.LeadingPosition)

        self._model = QStandardItemModel(self)
        completer = QCompleter(self._model, self)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setCompletionRole(_MATCH_ROLE)
        completer.setMaxVisibleItems(10)
        # setCompleter()는 고른 항목의 검색용 문구를 입력칸에 써 넣으므로 직접 연결한다.
        completer.setWidget(self)
        completer.activated[QModelIndex].connect(self._on_activated)
        self._tool_completer = completer
        self.textEdited.connect(self._on_text_edited)

    def set_targets(self, tabs: TabShell, sections: list[ToolSection]) -> None:
        """레일 메뉴와 도구 칸을 검색 대상으로 등록한다."""
        self._model.clear()
        aliases = _aliases()
        for index in range(tabs.count()):
            page = tabs.widget(index)
            label = tabs.tabText(index)
            if page is None or not label:
                continue
            own = [section for section in sections if page.isAncestorOf(section)]
            self._add(label, _match_text(label, aliases.get(label, "")), page)
            for section in own:
                title = section.title()
                self._add(
                    tm.get("tool_finder_item", title, label),
                    _match_text(title, aliases.get(title, ""), _inner_text(section)),
                    section,
                )

    def _add(self, display: str, match: str, target: QWidget) -> None:
        item = QStandardItem(display)
        item.setEditable(False)
        item.setData(match, _MATCH_ROLE)
        item.setData(target, _TARGET_ROLE)
        self._model.appendRow(item)

    def matches(self, query: str) -> list[QWidget]:
        """검색어에 걸리는 대상. 이름에 바로 걸린 것을 앞에 둔다."""
        needle = query.strip().casefold()
        if not needle:
            return []
        named: list[QWidget] = []
        others: list[QWidget] = []
        for row in range(self._model.rowCount()):
            item = self._model.item(row)
            if needle not in str(item.data(_MATCH_ROLE)).casefold():
                continue
            bucket = named if needle in item.text().casefold() else others
            bucket.append(item.data(_TARGET_ROLE))
        return named + others

    def _on_text_edited(self, text: str) -> None:
        popup = self._tool_completer.popup()
        query = text.strip()
        if not query:
            popup.hide()
            return
        self._tool_completer.setCompletionPrefix(query)
        if self._tool_completer.completionCount() > 0:
            self._tool_completer.complete()
        else:
            popup.hide()

    def _on_activated(self, index: QModelIndex) -> None:
        self._choose(index.data(_TARGET_ROLE))

    def _choose(self, target: object) -> None:
        self._tool_completer.popup().hide()
        self.clear()
        if isinstance(target, QWidget):
            self.toolChosen.emit(target)

    def keyPressEvent(self, a0: QKeyEvent | None) -> None:
        if a0 is not None:
            key = a0.key()
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                found = self.matches(self.text())
                if found:
                    self._choose(found[0])
                elif self.text().strip():
                    self.noMatch.emit(self.text().strip())
                a0.accept()
                return
            if key == Qt.Key.Key_Escape:
                self.clear()
                self.clearFocus()
                a0.accept()
                return
        super().keyPressEvent(a0)

    def focusInEvent(self, a0: QFocusEvent | None) -> None:
        super().focusInEvent(a0)
        self.selectAll()


__all__ = ["ToolFinder"]
