"""미리보기 드래그 영역 선택 — 뷰포트 좌표 ↔ PDF 포인트 변환 + 오버레이."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QWidget


def compute_page_display_rect(
    *,
    viewport: QRectF,
    page_width_pts: float,
    page_height_pts: float,
    zoom_factor: float,
    margin_left: float = 0.0,
    margin_top: float = 0.0,
    margin_right: float = 0.0,
    margin_bottom: float = 0.0,
    scroll_x: float = 0.0,
    scroll_y: float = 0.0,
) -> QRectF:
    """SinglePage 모드의 QPdfView가 페이지를 그리는 뷰포트 사각형.

    `zoom_factor`는 PDF 1pt가 차지하는 화면 픽셀 수다(compute_page_scale 참고).
    QPdfView는 페이지를 가로로는 가운데, 세로로는 위 여백부터 배치한다.
    """
    scale = max(0.01, float(zoom_factor))
    width = max(1.0, float(int(page_width_pts * scale + 0.5)))
    height = max(1.0, float(int(page_height_pts * scale + 0.5)))
    total_width = max(viewport.width(), width + margin_left + margin_right)
    return QRectF(
        viewport.x() + float(int((total_width - width) / 2.0)) - scroll_x,
        viewport.y() + margin_top - scroll_y,
        width,
        height,
    )


def compute_page_scale(
    *,
    zoom_mode: str,
    zoom_factor: float,
    pixels_per_point: float,
    page_width_pts: float,
    page_height_pts: float,
    available_width: float,
    available_height: float,
) -> float:
    """화면에 실제로 적용된 배율(픽셀/pt).

    QPdfView.zoomFactor()는 '맞춤' 보기에서 갱신되지 않으므로 직접 계산해야 한다.
    zoom_mode: "custom" | "fit_width" | "fit_view"
    """
    if zoom_mode == "custom":
        return max(0.01, zoom_factor * pixels_per_point)
    by_width = available_width / max(1.0, page_width_pts)
    if zoom_mode == "fit_width":
        return max(0.01, by_width)
    return max(0.01, min(by_width, available_height / max(1.0, page_height_pts)))


def map_viewport_rect_to_page_points(
    selection: QRectF,
    page_display: QRectF,
    page_width_pts: float,
    page_height_pts: float,
    *,
    min_size_pts: float = 1.0,
) -> tuple[float, float, float, float] | None:
    """뷰포트 선택 사각형을 PDF 페이지 포인트(x0,y0,x1,y1)로 변환. 실패 시 None."""
    if page_display.width() <= 0 or page_display.height() <= 0:
        return None
    if page_width_pts <= 0 or page_height_pts <= 0:
        return None

    # 페이지 영역과 교집합
    inter = selection.intersected(page_display)
    if inter.isEmpty() or inter.width() < 1 or inter.height() < 1:
        return None

    sx = page_width_pts / page_display.width()
    sy = page_height_pts / page_display.height()
    x0 = (inter.left() - page_display.left()) * sx
    y0 = (inter.top() - page_display.top()) * sy
    x1 = (inter.right() - page_display.left()) * sx
    y1 = (inter.bottom() - page_display.top()) * sy

    # 정규화 + 클램프
    left, right = sorted((x0, x1))
    top, bottom = sorted((y0, y1))
    left = max(0.0, min(page_width_pts, left))
    right = max(0.0, min(page_width_pts, right))
    top = max(0.0, min(page_height_pts, top))
    bottom = max(0.0, min(page_height_pts, bottom))

    if right - left < min_size_pts or bottom - top < min_size_pts:
        return None
    return (left, top, right, bottom)


def map_page_points_to_viewport_rect(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    page_display: QRectF,
    page_width_pts: float,
    page_height_pts: float,
) -> QRectF | None:
    """PDF 페이지 포인트 사각형을 뷰포트(페이지 표시 좌표계) 사각형으로 변환."""
    if page_display.width() <= 0 or page_display.height() <= 0:
        return None
    if page_width_pts <= 0 or page_height_pts <= 0:
        return None
    left, right = sorted((float(x0), float(x1)))
    top, bottom = sorted((float(y0), float(y1)))
    sx = page_display.width() / page_width_pts
    sy = page_display.height() / page_height_pts
    return QRectF(
        page_display.left() + left * sx,
        page_display.top() + top * sy,
        max(1.0, (right - left) * sx),
        max(1.0, (bottom - top) * sy),
    )


def format_rect_coords(
    coords: tuple[float, float, float, float], *, decimals: int = 1
) -> str:
    return ",".join(f"{v:.{decimals}f}" for v in coords)


class RegionSelectOverlay(QWidget):
    """QPdfView 위에 올려 드래그 고무줄 선택을 받는 투명 오버레이."""

    selectionFinished = Signal(QRect)  # 오버레이(로컬) 좌표
    selectionCancelled = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.hide()
        self._origin: QPoint | None = None
        self._current: QPoint | None = None
        self._dragging = False

    def set_active(self, active: bool) -> None:
        if active:
            self._origin = None
            self._current = None
            self._dragging = False
            self.show()
            self.raise_()
            self.setFocus(Qt.FocusReason.OtherFocusReason)
        else:
            self._origin = None
            self._current = None
            self._dragging = False
            self.hide()
        self.update()

    def is_active(self) -> bool:
        return self.isVisible()

    def mousePressEvent(self, a0: QMouseEvent | None) -> None:
        if a0 is None or a0.button() != Qt.MouseButton.LeftButton:
            return
        self._origin = a0.position().toPoint()
        self._current = self._origin
        self._dragging = True
        self.update()

    def mouseMoveEvent(self, a0: QMouseEvent | None) -> None:
        if a0 is None or not self._dragging or self._origin is None:
            return
        self._current = a0.position().toPoint()
        self.update()

    def mouseReleaseEvent(self, a0: QMouseEvent | None) -> None:
        if a0 is None or a0.button() != Qt.MouseButton.LeftButton or not self._dragging:
            return
        self._dragging = False
        self._current = a0.position().toPoint()
        rect = self._selection_rect()
        self._origin = None
        self._current = None
        self.update()
        if rect is not None and rect.width() >= 3 and rect.height() >= 3:
            self.selectionFinished.emit(rect)

    def keyPressEvent(self, a0) -> None:  # type: ignore[no-untyped-def]
        if a0 is not None and a0.key() == Qt.Key.Key_Escape:
            self._origin = None
            self._current = None
            self._dragging = False
            self.update()
            self.selectionCancelled.emit()
            return
        super().keyPressEvent(a0)

    def paintEvent(self, a0: QPaintEvent | None) -> None:
        _ = a0
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # 모드 활성 표시 (살짝 어둡게)
        painter.fillRect(self.rect(), QColor(15, 23, 42, 40))
        rect = self._selection_rect()
        if rect is not None:
            painter.fillRect(rect, QColor(239, 68, 68, 55))
            pen = QPen(QColor(239, 68, 68, 220))
            pen.setWidth(2)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRect(rect.adjusted(0, 0, -1, -1))
        painter.end()

    def resizeEvent(self, a0: QResizeEvent | None) -> None:
        super().resizeEvent(a0)
        self.update()

    def _selection_rect(self) -> QRect | None:
        if self._origin is None or self._current is None:
            return None
        return QRect(self._origin, self._current).normalized()


__all__ = [
    "RegionSelectOverlay",
    "compute_page_display_rect",
    "compute_page_scale",
    "map_viewport_rect_to_page_points",
    "map_page_points_to_viewport_rect",
    "format_rect_coords",
]
