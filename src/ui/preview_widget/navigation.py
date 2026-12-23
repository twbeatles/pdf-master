from __future__ import annotations

import logging

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QKeyEvent, QWheelEvent
from PySide6.QtPdfWidgets import QPdfView

from .._typing import PreviewWidgetHost

logger = logging.getLogger(__name__)

_WHEEL_STEP = 120


class PreviewNavigationMixin(PreviewWidgetHost):
    def go_to_page(self, page_index: int, emit_signal: bool = False):
        _ = emit_signal
        if self._doc is None or self._total_pages <= 0:
            return
        if 0 <= page_index < self._total_pages:
            zoom = (
                self.pdf_view.zoomFactor()
                if self.pdf_view.zoomMode() == QPdfView.ZoomMode.Custom
                else 0.0
            )
            navigator = self.pdf_view.pageNavigator()
            if navigator is not None:
                navigator.jump(page_index, QPointF(), zoom)

    def _update_navigation_buttons(self):
        enabled = self._navigation_enabled and self._total_pages > 0
        self.btn_prev.setEnabled(enabled and self._current_page > 0)
        self.btn_next.setEnabled(enabled and self._current_page < self._total_pages - 1)

        self._sync_page_input()

    def _prev_page(self):
        if self._current_page > 0:
            self.go_to_page(self._current_page - 1, emit_signal=True)

    def _next_page(self):
        if self._current_page < self._total_pages - 1:
            self.go_to_page(self._current_page + 1, emit_signal=True)

    def _on_page_changed(self, page: int):
        if self._total_pages <= 0:
            return
        self.set_page_state(page, self._total_pages)
        if self._text_placement_mode:
            self._refresh_text_placement_overlay()
        if self._queue_ghost_boxes:
            self._refresh_queue_ghost_overlay()
        self._sync_zoom_label()
        self.pageChanged.emit(page)

    def _interaction_mode_active(self) -> bool:
        """영역 선택·글자 배치 중에는 쪽이 바뀌면 위치를 잃으므로 넘기지 않는다."""
        return bool(self._region_select_mode or self._text_placement_mode)

    def _refresh_overlays(self) -> None:
        if self._text_placement_mode:
            self._refresh_text_placement_overlay()
        if self._queue_ghost_boxes:
            self._refresh_queue_ghost_overlay()

    def _turn_page(self, step: int) -> bool:
        target = self._current_page + step
        if not 0 <= target < self._total_pages:
            return False
        self.go_to_page(target, emit_signal=True)
        bar = self.pdf_view.verticalScrollBar()
        if bar is not None:
            bar.setValue(bar.maximum() if step < 0 else bar.minimum())
        return True

    def _on_wheel(self, event: QWheelEvent) -> bool:
        """Ctrl+휠은 확대/축소, 쪽의 끝에서 굴리면 앞뒤 쪽으로 넘어간다."""
        delta = event.angleDelta().y()
        if self._doc is None or self._total_pages <= 0 or delta == 0:
            return False
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            factor = 1.1 ** (delta / _WHEEL_STEP)
            self._set_custom_zoom(self._current_zoom_factor() * factor)
            event.accept()
            return True
        if self._interaction_mode_active():
            return False
        bar = self.pdf_view.verticalScrollBar()
        at_edge = bar is None or (
            bar.value() <= bar.minimum() if delta > 0 else bar.value() >= bar.maximum()
        )
        if not at_edge:
            self._wheel_accumulator = 0
            return False
        if (self._wheel_accumulator > 0) != (delta > 0):
            self._wheel_accumulator = 0
        self._wheel_accumulator += delta
        if abs(self._wheel_accumulator) >= _WHEEL_STEP:
            self._wheel_accumulator = 0
            self._turn_page(-1 if delta > 0 else 1)
        event.accept()
        return True

    def _on_page_key(self, event: QKeyEvent) -> bool:
        if (
            self._total_pages <= 0
            or self._interaction_mode_active()
            or event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        ):
            return False
        key = event.key()
        if key == Qt.Key.Key_PageDown:
            self._turn_page(1)
        elif key == Qt.Key.Key_PageUp:
            self._turn_page(-1)
        elif key == Qt.Key.Key_Home:
            self.go_to_page(0, emit_signal=True)
        elif key == Qt.Key.Key_End:
            self.go_to_page(self._total_pages - 1, emit_signal=True)
        else:
            return False
        event.accept()
        return True

    def _on_page_input(self) -> None:
        """쪽 번호 입력칸 확정. 범위를 벗어나면 가까운 쪽으로 맞춘다."""
        text = self.page_input.text().strip()
        if text.isdecimal() and self._total_pages > 0:
            page = max(1, min(int(text), self._total_pages))
            self.go_to_page(page - 1, emit_signal=True)
            self.pdf_view.setFocus(Qt.FocusReason.OtherFocusReason)
        self._sync_page_input()

    def _sync_page_input(self) -> None:
        has_pages = self._total_pages > 0
        self.page_input.setText(str(self._current_page + 1) if has_pages else "")
        self.page_total_label.setText(f"/ {self._total_pages}")
        self.page_input.setEnabled(self._navigation_enabled and has_pages)
