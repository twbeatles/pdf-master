"""폭이 모자라면 다음 줄로 넘어가는 가로 배치.

도구 화면은 문서에 자리를 내주려고 좁다. 한 줄에 다 들어가지 않는 옵션 줄이
가로 스크롤을 만들지 않도록, 라벨과 바로 뒤 입력칸을 한 묶음으로 두고 줄을 바꾼다.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLayoutItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

_GAP = 6


class WrapLayout(QLayout):
    """왼쪽부터 채우고 넘치면 줄을 바꾸는 배치. 남는 폭은 늘어날 수 있는 칸에 준다."""

    def __init__(self) -> None:
        super().__init__()
        self._items: list[QLayoutItem] = []
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(_GAP)

    def addItem(self, a0: QLayoutItem) -> None:
        self._items.append(a0)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QLayoutItem | None:
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self) -> Qt.Orientation:
        return Qt.Orientation.Horizontal

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, a0: int) -> int:
        return self._arrange(QRect(0, 0, a0, 0), apply=False)

    def setGeometry(self, a0: QRect) -> None:
        super().setGeometry(a0)
        self._arrange(a0, apply=True)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        groups = self._groups()
        return QSize(
            max((self._group_width(group) for group in groups), default=0),
            max((item.minimumSize().height() for item in self._items), default=0),
        )

    def _groups(self) -> list[list[QLayoutItem]]:
        """라벨은 바로 뒤 입력칸과 떨어지지 않게 한 묶음으로 만든다."""
        groups: list[list[QLayoutItem]] = []
        after_label = False
        for item in self._items:
            if item.isEmpty():
                continue
            if after_label:
                groups[-1].append(item)
            else:
                groups.append([item])
            after_label = isinstance(item.widget(), QLabel)
        return groups

    def _group_width(self, group: list[QLayoutItem]) -> int:
        return sum(self._item_width(item) for item in group) + self.spacing() * (
            len(group) - 1
        )

    @staticmethod
    def _item_width(item: QLayoutItem) -> int:
        widget = item.widget()
        if widget is not None and _can_grow(widget):
            return item.minimumSize().width()
        return max(item.minimumSize().width(), item.sizeHint().width())

    def _arrange(self, rect: QRect, *, apply: bool) -> int:
        gap = self.spacing()
        rows: list[list[QLayoutItem]] = []
        used = 0
        for group in self._groups():
            width = self._group_width(group)
            if rows and used + gap + width <= rect.width():
                rows[-1].extend(group)
                used += gap + width
            else:
                rows.append(list(group))
                used = width
        y = rect.y()
        for row in rows:
            height = max(item.sizeHint().height() for item in row)
            if apply:
                self._place(row, QRect(rect.x(), y, rect.width(), height))
            y += height + gap
        return max(0, y - gap - rect.y())

    def _place(self, row: list[QLayoutItem], rect: QRect) -> None:
        gap = self.spacing()
        widths = [self._item_width(item) for item in row]
        growable = [
            index
            for index, item in enumerate(row)
            if (widget := item.widget()) is not None and _can_grow(widget)
        ]
        spare = max(0, rect.width() - sum(widths) - gap * (len(row) - 1))
        for index in growable:
            widths[index] += spare // len(growable)
        x = rect.x()
        for item, width in zip(row, widths, strict=True):
            height = min(rect.height(), item.sizeHint().height())
            top = rect.y() + (rect.height() - height) // 2
            item.setGeometry(QRect(QPoint(x, top), QSize(width, height)))
            x += width + gap


def _can_grow(widget: QWidget) -> bool:
    flags = widget.sizePolicy().horizontalPolicy().value
    return bool(flags & QSizePolicy.PolicyFlag.ExpandFlag.value) and not isinstance(
        widget, QLabel
    )


def wrap_wide_rows(layout: Any, limit: int) -> int:
    """세로 배치 안에서 최소 폭이 limit보다 넓은 가로 줄을 WrapLayout으로 바꾼다."""
    if not isinstance(layout, QVBoxLayout):
        return 0
    changed = 0
    for index in range(layout.count()):
        item = layout.itemAt(index)
        row: Any = item.layout() if item is not None else None
        if isinstance(row, QVBoxLayout):
            changed += wrap_wide_rows(row, limit)
        elif (
            isinstance(row, (QHBoxLayout, QGridLayout))
            and row.minimumSize().width() > limit
        ):
            widgets = _row_widgets(row)
            if widgets is None:
                continue
            layout.takeAt(index)
            wrapped = WrapLayout()
            for widget in widgets:
                row.removeWidget(widget)
                wrapped.addWidget(widget)
            layout.insertLayout(index, wrapped)
            row.deleteLater()
            changed += 1
    return changed


def _row_widgets(row: Any) -> list[QWidget] | None:
    """줄 안의 위젯을 읽는 순서대로. 안에 다른 배치가 있으면 건드리지 않는다(None)."""
    placed: list[tuple[tuple[int, int], QWidget]] = []
    for index in range(row.count()):
        item = row.itemAt(index)
        if item is None or item.layout() is not None:
            return None
        widget = item.widget()
        if widget is None:
            continue
        if isinstance(row, QGridLayout):
            position = row.getItemPosition(index)
            placed.append(((position[0], position[1]), widget))
        else:
            placed.append(((0, index), widget))
    return [widget for _key, widget in sorted(placed, key=lambda entry: entry[0])]


__all__ = ["WrapLayout", "wrap_wide_rows"]
