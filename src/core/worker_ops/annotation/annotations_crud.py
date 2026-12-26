from __future__ import annotations

import logging
from typing import cast

from ..._typing import WorkerHost
from ...optional_deps import fitz
from ...worker_runtime.args import (
    _as_int,
    _as_str,
)
from .._pdf_helpers import (
    display_point_to_page,
    display_rect_to_page,
    page_rotation,
)

logger = logging.getLogger(__name__)


class WorkerAnnotationCrudMixin(WorkerHost):
    def add_annotation(self):
        """PDF에 주석 추가"""
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        page_num = _as_int(self.kwargs.get("page_num"), 0)
        annot_type = _as_str(self.kwargs.get("annot_type"), "text")
        text = _as_str(self.kwargs.get("text"))
        point = cast(list[float], self.kwargs.get("point") or [100, 100])
        rect = cast(list[float], self.kwargs.get("rect") or [100, 100, 300, 150])
        doc = None
        try:
            doc = self._open_pdf_document(file_path)
            if page_num < 0 or page_num >= len(doc):
                self.error_signal.emit(
                    self._get_msg(
                        "err_page_out_of_range", str(page_num + 1), str(len(doc))
                    )
                )
                return

            page = doc[page_num]
            annot = None
            try:
                if annot_type in ("text", "sticky"):
                    annot = page.add_text_annot(
                        display_point_to_page(page, point[:2]), text
                    )
                elif annot_type == "freetext":
                    annot = page.add_freetext_annot(
                        display_rect_to_page(page, rect),
                        text,
                        fontsize=12,
                        rotate=page_rotation(page),
                    )
                elif annot_type in ("rect", "circle"):
                    box = display_rect_to_page(page, rect)
                    if box.is_empty:
                        raise ValueError(f"invalid rect: {rect}")
                    if annot_type == "rect":
                        annot = page.add_rect_annot(box)
                    else:
                        annot = page.add_circle_annot(box)
                    if text:
                        annot.set_info(content=text)
                elif annot_type == "line":
                    box = fitz.Rect(rect)
                    p1 = display_point_to_page(page, (box.x0, box.y0))
                    p2 = display_point_to_page(page, (box.x1, box.y1))
                    if p1 == p2:
                        raise ValueError(f"invalid line: {rect}")
                    annot = page.add_line_annot(p1, p2)
                    if text:
                        annot.set_info(content=text)
                else:
                    self.error_signal.emit(
                        self._get_msg(
                            "err_operation_failed",
                            f"unsupported annotation type: {annot_type}",
                        )
                    )
                    return
            except Exception as exc:
                self.error_signal.emit(
                    self._get_msg("err_operation_failed", str(exc))
                )
                return

            if annot:
                annot.update()

            self._atomic_pdf_save(doc, output_path)
        finally:
            if doc is not None:
                doc.close()
        self._emit_progress_if_due(100)
        self.finished_signal.emit(self._get_msg("msg_annotation_added", page_num + 1))

    def remove_annotations(self):
        """PDF에서 모든 주석 제거"""
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        count = 0
        doc = None
        try:
            doc = self._open_pdf_document(file_path)
            for page in doc:
                self._check_cancelled()
                annot = page.first_annot
                while annot:
                    next_annot = annot.next
                    page.delete_annot(annot)
                    count += 1
                    annot = next_annot

            self._atomic_pdf_save(doc, output_path, purge=True)
        finally:
            if doc is not None:
                doc.close()
        self._emit_progress_if_due(100)
        self.finished_signal.emit(self._get_msg("msg_annotations_removed", count))
