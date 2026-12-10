"""PDF helpers: view_settings."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def copy_doc_view_settings(src: Any, dst: Any) -> None:
    """보기 설정(레이아웃·모드·페이지 라벨)을 원본에서 대상 문서로 옮긴다.

    페이지 수가 다르면 라벨은 건너뛴다(범위가 어긋나는 라벨 방지).
    실패해도 저장을 막지 않는다.
    """
    try:
        layout = getattr(src, "pagelayout", None)
        set_layout = getattr(dst, "set_pagelayout", None)
        if isinstance(layout, str) and layout and callable(set_layout):
            set_layout(layout)
    except Exception as exc:
        logger.debug("pagelayout copy skipped: %s", exc)
    try:
        mode = getattr(src, "pagemode", None)
        set_mode = getattr(dst, "set_pagemode", None)
        if isinstance(mode, str) and mode and callable(set_mode):
            set_mode(mode)
    except Exception as exc:
        logger.debug("pagemode copy skipped: %s", exc)
    try:
        if len(dst) != len(src):
            return
        get_labels = getattr(src, "get_page_labels", None)
        set_labels = getattr(dst, "set_page_labels", None)
        if not callable(get_labels) or not callable(set_labels):
            return
        labels = get_labels()
        if labels:
            set_labels(labels)
    except Exception as exc:
        logger.debug("page labels copy skipped: %s", exc)


__all__ = ["copy_doc_view_settings"]
