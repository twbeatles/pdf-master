from __future__ import annotations

import logging

from PySide6.QtPdfWidgets import QPdfView

from .._typing import PreviewWidgetHost

logger = logging.getLogger(__name__)


class PreviewZoomMixin(PreviewWidgetHost):
    def _current_zoom_factor(self) -> float:
        # '맞춤' 보기에서는 zoomFactor()가 갱신되지 않아 실제 배율을 계산한다.
        zoom = self._page_scale() / self._screen_pixels_per_point()
        return max(0.1, min(5.0, zoom))

    def _set_custom_zoom(self, zoom: float):
        # 맞춤 → 직접 배율로 바뀔 때 zoomFactor가 같으면 신호가 오지 않으므로 직접 갱신한다.
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.Custom)
        self.pdf_view.setZoomFactor(max(0.1, min(5.0, zoom)))
        self._sync_zoom_label()
        self._refresh_overlays()

    def _sync_zoom_label(self) -> None:
        percent = round(self._current_zoom_factor() * 100)
        self.zoom_label.setText(f"{percent}%")

    def _on_zoom_in(self):
        self._set_custom_zoom(self._current_zoom_factor() + 0.1)

    def _on_zoom_out(self):
        self._set_custom_zoom(self._current_zoom_factor() - 0.1)

    def _on_fit_view(self):
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitInView)
        self._sync_zoom_label()

    def _on_reset_zoom(self):
        self._set_custom_zoom(1.0)

    def _on_zoom_changed(self, zoom: float):
        if self._text_placement_mode:
            self._refresh_text_placement_overlay()
        if self._queue_ghost_boxes:
            self._refresh_queue_ghost_overlay()
        self._sync_zoom_label()
        self.zoomChanged.emit(max(zoom, 0.1))
