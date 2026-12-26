from __future__ import annotations

import logging
import math
from typing import Any

from ..._typing import WorkerHost
from ...optional_deps import fitz
from ...worker_runtime.args import (
    _as_float,
    _as_int,
    _as_str,
)
from .._pdf_helpers import (
    display_point_to_page,
    display_rect_to_page,
    page_rotation,
    text_needs_cjk,
)

logger = logging.getLogger(__name__)


_CJK_NAMES = {"cjk", "cjk_safe", "ko", "korean"}


def _measure_font(fontname: str) -> Any:
    try:
        return fitz.Font(fontname or "helv")
    except Exception:
        return fitz.Font("helv")


def _watermark_layout(
    rect: Any,
    font: Any,
    text: str,
    fontsize: float,
    rotation: float,
    position: str,
    margin: float,
) -> tuple[float, list[Any]]:
    """화면 기준 글자 중심점 목록과 페이지에 들어가는 글자 크기를 구한다."""
    cos = abs(math.cos(math.radians(rotation)))
    sin = abs(math.sin(math.radians(rotation)))

    def extent(size: float) -> tuple[float, float]:
        width = font.text_length(text, fontsize=size)
        return (width * cos + size * sin, width * sin + size * cos)

    if position == "tile":
        span_x, span_y = extent(fontsize)
        step_x, step_y = max(300.0, span_x + 40.0), max(200.0, span_y + 40.0)
        centers = [
            fitz.Point(x * step_x + step_x / 2, y * step_y + step_y / 2)
            for y in range(max(1, math.ceil(rect.height / step_y)))
            for x in range(max(1, math.ceil(rect.width / step_x)))
        ]
        return fontsize, centers

    # 페이지보다 긴 글자는 잘리지 않게 줄인다
    span_x, span_y = extent(fontsize)
    fit = min(
        1.0,
        (rect.width - 20.0) / max(span_x, 1.0),
        (rect.height - 20.0) / max(span_y, 1.0),
    )
    size = max(4.0, fontsize * max(fit, 0.01))
    span_x, span_y = extent(size)
    x, y = rect.width / 2, rect.height / 2
    pad_x = min(margin, max(0.0, (rect.width - span_x) / 2))
    pad_y = min(margin, max(0.0, (rect.height - span_y) / 2))
    if position.endswith("left"):
        x = pad_x + span_x / 2
    elif position.endswith("right"):
        x = rect.width - pad_x - span_x / 2
    if position.startswith("top"):
        y = pad_y + span_y / 2
    elif position.startswith("bottom"):
        y = rect.height - pad_y - span_y / 2
    return size, [fitz.Point(x, y)]


def _image_with_opacity(image_path: str, opacity: float) -> bytes:
    """이미지 전체에 투명도를 적용한 PNG 바이트를 만든다."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
    from PySide6.QtGui import QImage, QPainter

    source = QImage.fromData(fitz.Pixmap(image_path).tobytes("png"))
    if source.isNull():
        raise ValueError(f"unsupported image: {image_path}")
    canvas = QImage(source.size(), QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    painter = QPainter(canvas)
    painter.setOpacity(opacity)
    painter.drawImage(0, 0, source)
    painter.end()

    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not canvas.save(buffer, "PNG"):  # type: ignore[call-overload]
        raise ValueError(f"image conversion failed: {image_path}")
    buffer.close()
    return data.data()


class WorkerAnnotationWatermarkMixin(WorkerHost):
    def watermark(self):
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        text = _as_str(self.kwargs.get("text"))
        opacity = _as_float(self.kwargs.get("opacity"), 0.3)
        color = tuple(self.kwargs.get("color", (0.5, 0.5, 0.5)))
        fontsize = _as_int(self.kwargs.get("fontsize"), 40)
        rotation = _as_int(self.kwargs.get("rotation"), 45)
        fontname = _as_str(self.kwargs.get("fontname"), "helv")
        position = _as_str(self.kwargs.get("position"), "center")
        layer = _as_str(self.kwargs.get("layer"), "foreground")
        scale_percent = _as_int(self.kwargs.get("scale_percent"), 100)

        # v4.5: 입력 검증 강화
        valid_positions = [
            "center",
            "tile",
            "top",
            "bottom",
            "top-left",
            "top-right",
            "bottom-left",
            "bottom-right",
        ]
        if position not in valid_positions:
            logger.warning(
                f"Invalid watermark position '{position}', defaulting to 'center'"
            )
            position = "center"

        # opacity 범위 제한
        opacity = max(0.0, min(1.0, opacity))

        actual_fontsize = int(fontsize * scale_percent / 100)

        doc = self._open_pdf_document(file_path)
        try:
            # 입력 검증
            if not text:
                self.error_signal.emit(self._get_msg("err_watermark_text_required"))
                return

            total_pages = max(1, len(doc))
            margin = 50  # 가장자리 여백
            use_cjk = text_needs_cjk(text) or fontname.strip().lower() in _CJK_NAMES
            font = _measure_font("cjk" if use_cjk else fontname)

            for i in range(len(doc)):
                page = doc[i]
                self._check_cancelled()
                # 글꼴은 페이지 리소스이므로 쓰는 페이지마다 등록한다
                resolved_font = self._resolve_textbox_fontname(
                    page, "cjk" if use_cjk else fontname, text
                )
                size, centers = _watermark_layout(
                    page.rect, font, text, actual_fontsize, rotation, position, margin
                )
                width = font.text_length(text, fontsize=size)
                angle = rotation + page_rotation(page)
                for center in centers:
                    pivot = display_point_to_page(page, center)
                    page.insert_text(
                        pivot + (-width / 2, size * 0.35),
                        text,
                        fontsize=size,
                        fontname=resolved_font,
                        color=color,
                        fill_opacity=opacity,
                        morph=(pivot, fitz.Matrix(angle)),
                        overlay=layer != "background",
                    )
                self._emit_progress_if_due(int((i + 1) / total_pages * 100))
            self._atomic_pdf_save(doc, output_path)
            layer_name = self._get_msg(
                "msg_layer_background"
                if layer == "background"
                else "msg_layer_foreground"
            )
            self.finished_signal.emit(
                self._get_msg("msg_watermark_applied", layer_name, int(opacity * 100))
            )
        finally:
            doc.close()

    def image_watermark(self):
        """이미지 워터마크"""
        self._normalize_mode_kwargs()
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        image_path = _as_str(self.kwargs.get("image_path"))
        position = _as_str(self.kwargs.get("position"), "center")
        # v4.5: 크기/투명도 파라미터 지원
        img_width = _as_int(self.kwargs.get("width"), 150)
        img_height = _as_int(self.kwargs.get("height"), 150)
        opacity = _as_float(self.kwargs.get("opacity"), 1.0)  # 0.0 ~ 1.0

        doc = self._open_pdf_document(file_path)
        try:
            total_pages = len(doc)
            image_stream = (
                _image_with_opacity(image_path, opacity)
                if 0 <= opacity < 1
                else None
            )
            image_xref = 0  # 두 번째 쪽부터는 같은 이미지를 다시 쓴다
            for i in range(total_pages):
                page = doc[i]
                self._check_cancelled()  # 취소 체크포인트
                rect = page.rect
                if position == "center":
                    x, y = (rect.width - img_width) / 2, (rect.height - img_height) / 2
                elif position == "top":
                    x, y = (rect.width - img_width) / 2, 20
                elif position == "bottom":
                    x, y = (rect.width - img_width) / 2, rect.height - img_height - 20
                elif position == "top-left":
                    x, y = 20, 20
                elif position == "top-right":
                    x, y = rect.width - img_width - 20, 20
                elif position == "bottom-left":
                    x, y = 20, rect.height - img_height - 20
                else:  # bottom-right
                    x, y = rect.width - img_width - 20, rect.height - img_height - 20

                img_rect = fitz.Rect(x, y, x + img_width, y + img_height)
                image_xref = page.insert_image(
                    display_rect_to_page(page, img_rect),
                    overlay=True,
                    rotate=page_rotation(page),
                    **(
                        {"xref": image_xref}
                        if image_xref
                        else {"stream": image_stream}
                        if image_stream is not None
                        else {"filename": image_path}
                    ),
                )
                self._emit_progress_if_due(int((i + 1) / total_pages * 100))

            self._atomic_pdf_save(doc, output_path)
            opacity_pct = int(opacity * 100) if 0 <= opacity <= 1 else 100
            self.finished_signal.emit(
                self._get_msg(
                    "msg_image_watermark_done", img_width, img_height, opacity_pct
                )
            )
        finally:
            doc.close()

    def add_background(self):
        """PDF 페이지에 배경색 추가"""
        file_path = _as_str(self.kwargs.get("file_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        color = self.kwargs.get("color", [1, 1, 0.9])  # 연한 노란색 기본

        # v4.5: 색상 값 범위 검증 (0.0-1.0)
        if isinstance(color, (list, tuple)):
            color = tuple(max(0.0, min(1.0, c)) for c in color)
        else:
            logger.warning("Invalid color format, using default")
            color = (1, 1, 0.9)

        doc = self._open_pdf_document(file_path)
        try:
            total_pages = len(doc)
            for page_num in range(total_pages):
                page = doc[page_num]
                self._check_cancelled()  # 취소 체크포인트
                rect = display_rect_to_page(page, page.rect)
                shape = page.new_shape()
                shape.draw_rect(rect)
                shape.finish(color=color, fill=color)
                shape.commit(overlay=False)  # 배경으로 삽입
                self._emit_progress_if_due(int((page_num + 1) / total_pages * 100))

            self._atomic_pdf_save(doc, output_path)
            self.finished_signal.emit(self._get_msg("msg_background_added", total_pages))
        finally:
            doc.close()
