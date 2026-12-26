from __future__ import annotations

import logging
from typing import Any

from ..._typing import WorkerHost
from ...constants import (
    DEFAULT_PAGE_SIZE,
    PAGE_SIZES,
)
from ...optional_deps import fitz
from ...worker_runtime.args import (
    _as_dict,
    _as_float,
    _as_str,
)
from .._pdf_helpers import (
    apply_toc,
    copy_attachments,
    copy_doc_view_settings,
    copy_metadata,
    display_rect_to_page,
    flatten_overlays,
    insert_moved_links,
    mapped_toc,
    page_rect_to_display,
    page_rotation,
    place_page,
)
from ..cleanup_ops import _content_bbox

logger = logging.getLogger(__name__)


class WorkerTransformGeometryMixin(WorkerHost):
    def crop_pdf(self):
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        margins = _as_dict(
            self.kwargs.get("margins") or {"left": 0, "top": 0, "right": 0, "bottom": 0}
        )
        crop_mode = _as_str(
            self.kwargs.get("crop_mode"), "margins"
        )  # margins | content
        pad = _as_float(self.kwargs.get("content_pad"), 2.0)

        doc = self._open_pdf_document(file_path)
        try:
            total_pages = len(doc)
            for i in range(total_pages):
                page = doc[i]
                self._check_cancelled()
                rect = page.rect
                if crop_mode == "content":
                    # 회전된 페이지의 내용 영역은 회전 전 좌표로 나온다
                    rotation = page_rotation(page)
                    if rotation:
                        page.set_rotation(0)
                    bbox = _content_bbox(page, pad=float(pad or 0.0))
                    if rotation:
                        page.set_rotation(rotation)
                    if bbox is not None:
                        bbox = page_rect_to_display(page, bbox)
                    if (
                        bbox is None
                        or bbox.is_empty
                        or bbox.width < 5
                        or bbox.height < 5
                    ):
                        new_rect = rect
                    else:
                        new_rect = bbox
                else:
                    new_rect = fitz.Rect(
                        rect.x0 + float(margins.get("left") or 0),
                        rect.y0 + float(margins.get("top") or 0),
                        rect.x1 - float(margins.get("right") or 0),
                        rect.y1 - float(margins.get("bottom") or 0),
                    )
                if new_rect.width > 1 and new_rect.height > 1:
                    # 화면 기준 → 회전 전 좌표 → 기존 CropBox 원점을 더한 MediaBox 좌표
                    origin = page.cropbox_position
                    page.set_cropbox(
                        display_rect_to_page(page, new_rect)
                        + (origin.x, origin.y, origin.x, origin.y)
                    )
                self._emit_progress_if_due(int((i + 1) / total_pages * 100))

            self._atomic_pdf_save(doc, output_path)
            self.finished_signal.emit(self._get_msg("msg_crop_done"))
        finally:
            doc.close()

    def resize_pages(self):
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        target_size = _as_str(self.kwargs.get("target_size"), "A4")

        target_w, target_h = PAGE_SIZES.get(target_size, DEFAULT_PAGE_SIZE)
        doc = self._open_pdf_document(file_path)
        resized_doc = fitz.open()
        try:
            flatten_overlays(doc)
            moved_links: list[list[dict[str, Any]]] = []
            origins: list[Any] = []
            total_pages = len(doc)
            for i in range(total_pages):
                page = doc[i]
                self._check_cancelled()
                src_rect = page.rect
                scale = min(
                    target_w / max(src_rect.width, 1),
                    target_h / max(src_rect.height, 1),
                )
                render_w = src_rect.width * scale
                render_h = src_rect.height * scale
                offset_x = (target_w - render_w) / 2
                offset_y = (target_h - render_h) / 2

                new_page = resized_doc.new_page(width=target_w, height=target_h)
                target_rect = fitz.Rect(
                    offset_x,
                    offset_y,
                    offset_x + render_w,
                    offset_y + render_h,
                )
                moved_links.append(place_page(new_page, doc, i, target_rect))
                origins.append(target_rect.tl)
                self._emit_progress_if_due(int((i + 1) / total_pages * 100))

            for i, links in enumerate(moved_links):
                insert_moved_links(
                    resized_doc[i], links, lambda page: (page, origins[page])
                )
            copy_metadata(doc, resized_doc)
            apply_toc(resized_doc, mapped_toc(doc, lambda page: page))
            copy_attachments(doc, resized_doc)
            copy_doc_view_settings(doc, resized_doc)

            self._atomic_pdf_save(resized_doc, output_path)
            self.finished_signal.emit(
                self._get_msg("msg_resize_pages_done", total_pages, target_size)
            )
        finally:
            resized_doc.close()
            doc.close()
