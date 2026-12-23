"""창 어디에나 PDF를 끌어다 놓아 여는 흐름.

파일 선택칸·목록처럼 직접 받는 위젯이 있으면 그 위젯이 먼저 처리하고,
나머지 자리에 놓인 파일만 여기로 온다.
"""

from __future__ import annotations

import os

from ...core.i18n import tm
from ..widgets import is_valid_pdf


def _dropped_files(event) -> list[str]:
    mime = event.mimeData() if event is not None else None
    if mime is None or not mime.hasUrls():
        return []
    return [url.toLocalFile() for url in mime.urls() if url.isLocalFile()]


def _handle_window_drag_enter(self, event) -> None:
    busy = self.worker is not None and self.worker.isRunning()
    if _dropped_files(event) and not busy:
        event.acceptProposedAction()


def _handle_window_drop(self, event) -> None:
    files = _dropped_files(event)
    if not files:
        return
    event.acceptProposedAction()
    path = next((item for item in files if is_valid_pdf(item)), None)
    if path is None:
        self.status_label.setText(tm.get("msg_drop_pdf_only"))
        return
    self._update_preview(path)
    self.status_label.setText(tm.get("status_file_opened", os.path.basename(path)))
