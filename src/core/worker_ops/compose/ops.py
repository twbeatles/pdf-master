from __future__ import annotations

import logging
import os
import tempfile
from typing import Any

from ..._typing import WorkerHost
from ...optional_deps import fitz
from ...worker_runtime.args import (
    _as_list,
    _as_str,
)
from .._pdf_helpers import (
    apply_toc,
    copy_attachments,
    copy_doc_view_settings,
    copy_metadata,
    mapped_toc,
)

logger = logging.getLogger(__name__)

_PAGE_RECT = (0.0, 0.0, 595.0, 842.0)
_CONTENT_MARGIN = 72.0


def _escape_html(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )


def _markdown_to_html(text: str) -> str:
    """경량 마크다운→HTML. 제목·글머리 목록·문단만 변환하고 나머지는 원문 유지."""
    parts: list[str] = []
    list_open = False

    def close_list() -> None:
        nonlocal list_open
        if list_open:
            parts.append("</ul>")
            list_open = False

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            close_list()
            continue
        if line.startswith("### "):
            close_list()
            parts.append(f"<h3>{_escape_html(line[4:].strip())}</h3>")
        elif line.startswith("## "):
            close_list()
            parts.append(f"<h2>{_escape_html(line[3:].strip())}</h2>")
        elif line.startswith("# "):
            close_list()
            parts.append(f"<h1>{_escape_html(line[2:].strip())}</h1>")
        elif line.startswith(("- ", "* ")):
            if not list_open:
                parts.append("<ul>")
                list_open = True
            parts.append(f"<li>{_escape_html(line[2:].strip())}</li>")
        else:
            close_list()
            parts.append(f"<p>{_escape_html(raw_line.strip())}</p>")
    close_list()
    return "".join(parts) or "<p></p>"


def _read_text_file(path: str) -> str:
    """UTF-8, UTF-16(BOM), CP949 순으로 읽는다. 모두 실패하면 UnicodeError."""
    with open(path, "rb") as handle:
        data = handle.read()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16")
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp949")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _render_story_pages(
    tmp_path: str,
    html_parts: list[str],
    mediabox: Any,
    content_rect: Any,
    writer_cls: Any,
    story_cls: Any,
    host: Any,
) -> int:
    """Story→DocumentWriter 렌더를 별도 함수에서 수행한다.

    반환되면 writer·device·story 참조가 모두 해제되어
    Windows에서 임시 파일을 바로 교체할 수 있다.
    """
    page_count = 0
    writer = writer_cls(tmp_path)
    try:
        for html in html_parts:
            story = story_cls(html)
            while True:
                host._check_cancelled()
                dev = writer.begin_page(mediabox)
                try:
                    more, _filled = story.place(content_rect)
                    story.draw(dev)
                finally:
                    writer.end_page()
                page_count += 1
                host._emit_progress_if_due(min(99, page_count * 10))
                if not more:
                    break
    finally:
        writer.close()
    return page_count


class WorkerComposeOpsMixin(WorkerHost):
    def merge(self):
        files = [
            path for path in _as_list(self.kwargs.get("files")) if isinstance(path, str)
        ]
        output_path = _as_str(self.kwargs.get("output_path"))
        if not files:
            self.error_signal.emit(self._get_msg("err_no_files_selected"))
            return
        if not output_path:
            self.error_signal.emit(self._get_msg("err_output_path_missing"))
            return

        # 유효한 파일만 필터링
        valid_files = [f for f in files if f and os.path.exists(f)]
        if not valid_files:
            self.error_signal.emit(self._get_msg("err_no_valid_pdf"))
            return

        skipped_count = 0
        doc_merged = fitz.open()
        first_labels: Any = None
        first_page_count = 0
        merged_toc: list[list[Any]] = []
        try:
            for idx, path in enumerate(valid_files):
                self._check_cancelled()  # 취소 체크포인트
                try:
                    doc = self._open_pdf_document(path)
                    # v4.4: 암호화 PDF 감지
                    if doc.is_encrypted:
                        logger.warning(f"Encrypted PDF skipped: {path}")
                        skipped_count += 1
                        doc.close()
                        continue
                    if first_page_count == 0:
                        # 첫 유효 원본의 보기 설정을 이어받는다.
                        # 라벨은 페이지 수가 어긋나면 어색해지므로 단일 파일일 때만.
                        copy_doc_view_settings(doc, doc_merged)
                        copy_metadata(doc, doc_merged)
                        first_page_count = len(doc)
                        get_labels = getattr(doc, "get_page_labels", None)
                        if callable(get_labels):
                            try:
                                first_labels = get_labels() or None
                            except Exception:
                                logger.debug(
                                    "page labels read skipped", exc_info=True
                                )
                    offset = len(doc_merged)
                    doc_merged.insert_pdf(doc)
                    merged_toc.extend(
                        mapped_toc(doc, lambda page, base=offset: page + base)
                    )
                    copy_attachments(doc, doc_merged)
                    doc.close()
                except Exception as e:
                    logger.warning(f"Skipping {path}: {e}")
                    skipped_count += 1
                self._emit_progress_if_due(int((idx + 1) / len(valid_files) * 100))

            # 유효 페이지가 하나도 없으면 빈 PDF를 성공으로 저장하지 않는다
            merged_pages = len(doc_merged)
            if merged_pages == 0:
                self.error_signal.emit(self._get_msg("err_merge_no_pages"))
                return

            if (
                first_labels
                and first_page_count > 0
                and merged_pages == first_page_count
            ):
                try:
                    doc_merged.set_page_labels(first_labels)
                except Exception as exc:
                    logger.debug("page labels copy skipped: %s", exc)

            apply_toc(doc_merged, merged_toc)
            self._atomic_pdf_save(doc_merged, output_path)

            result_msg = self._get_msg(
                "msg_merge_done", len(valid_files) - skipped_count
            )
            if skipped_count > 0:
                result_msg += self._get_msg("msg_merge_skipped", skipped_count)
            self.finished_signal.emit(result_msg)
        finally:
            doc_merged.close()

    def images_to_pdf(self):
        files = [
            path for path in _as_list(self.kwargs.get("files")) if isinstance(path, str)
        ]
        output_path = _as_str(self.kwargs.get("output_path"))
        if not files:
            self.error_signal.emit(self._get_msg("err_no_input_files"))
            return
        if not output_path:
            self.error_signal.emit(self._get_msg("err_output_path_missing"))
            return
        doc = None
        try:
            doc = fitz.open()
            for idx, img_path in enumerate(files):
                self._check_cancelled()  # 취소 체크포인트
                img = fitz.open(img_path)
                try:
                    pdf_bytes = img.convert_to_pdf()
                finally:
                    img.close()
                img_pdf = fitz.open("pdf", pdf_bytes)
                try:
                    doc.insert_pdf(img_pdf)
                finally:
                    img_pdf.close()
                self._emit_progress_if_due(int((idx + 1) / len(files) * 100))
            self._atomic_pdf_save(doc, output_path)
            self.finished_signal.emit(
                self._get_msg("msg_images_to_pdf_done", len(files))
            )
        finally:
            if doc is not None:
                doc.close()

    def text_to_pdf(self):
        """텍스트(.txt/.md)나 원문 문자열을 글자 선택 가능한 PDF로 변환.

        Story 레이아웃 엔진을 쓰므로 네이티브 텍스트로 들어가
        이미지 스캔본처럼 깨지지 않고 선택·복사가 된다.
        """
        files = [
            path
            for path in _as_list(self.kwargs.get("files"))
            if isinstance(path, str) and path
        ]
        file_path = _as_str(self.kwargs.get("file_path"))
        if file_path:
            files.append(file_path)
        raw_text = _as_str(self.kwargs.get("text"))
        output_path = _as_str(self.kwargs.get("output_path"))
        if not output_path:
            self.error_signal.emit(self._get_msg("err_output_path_missing"))
            return
        story_cls = getattr(fitz, "Story", None)
        writer_cls = getattr(fitz, "DocumentWriter", None)
        if not callable(story_cls) or not callable(writer_cls):
            self.error_signal.emit(
                self._get_msg(
                    "err_operation_failed",
                    "Story is not available in this PyMuPDF build",
                )
            )
            return

        html_parts: list[str] = []
        if raw_text.strip():
            html_parts.append(_markdown_to_html(raw_text))
        skipped_count = 0
        for path in files:
            self._check_cancelled()
            try:
                content = _read_text_file(path)
            except (OSError, UnicodeError):
                logger.warning("Skipping unreadable text file: %s", path)
                skipped_count += 1
                continue
            if not content.strip():
                skipped_count += 1
                continue
            if len(files) > 1 or (files and raw_text.strip()):
                stem = os.path.splitext(os.path.basename(path))[0]
                html_parts.append(f"<h2>{_escape_html(stem)}</h2>")
            html_parts.append(_markdown_to_html(content))
        if not html_parts:
            if not files and not raw_text.strip():
                self.error_signal.emit(self._get_msg("err_no_input_files"))
            else:
                self.error_signal.emit(
                    self._get_msg("err_operation_failed", "no readable text input")
                )
            return

        out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
        os.makedirs(out_dir, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            prefix=".pdf_master_", suffix=".tmp.pdf", dir=out_dir
        )
        os.close(fd)
        mediabox = fitz.Rect(*_PAGE_RECT)
        content_rect = fitz.Rect(
            mediabox.x0 + _CONTENT_MARGIN,
            mediabox.y0 + _CONTENT_MARGIN,
            mediabox.x1 - _CONTENT_MARGIN,
            mediabox.y1 - _CONTENT_MARGIN,
        )
        page_count = 0
        try:
            self._check_cancelled()
            page_count = _render_story_pages(
                tmp_path,
                html_parts,
                mediabox,
                content_rect,
                writer_cls,
                story_cls,
                self,
            )
            self._check_cancelled()
            rendered = fitz.open(tmp_path)
            try:
                self._atomic_pdf_save(rendered, output_path)
            finally:
                rendered.close()
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    logger.debug("Failed to remove temporary PDF file", exc_info=True)
        self._emit_progress_if_due(100)
        result_msg = self._get_msg("msg_text_to_pdf_done", page_count)
        if skipped_count > 0:
            result_msg += self._get_msg("msg_merge_skipped", skipped_count)
        self.finished_signal.emit(result_msg)

    def copy_page_between_docs(self):
        """다른 PDF에서 페이지 복사"""
        self._normalize_mode_kwargs()
        source_path = _as_str(self.kwargs.get("source_path"))
        target_path = _as_str(self.kwargs.get("target_path"))
        output_path = _as_str(self.kwargs.get("output_path"))
        source_pages = self.kwargs.get(
            "source_pages"
        )  # 복사할 페이지 번호들 (0-indexed)
        page_range = self.kwargs.get("page_range", "")
        insert_at = self.kwargs.get("insert_at", -1)  # 삽입 위치 (-1 = 끝)

        source_doc = self._open_pdf_document(source_path)
        target_doc = self._open_pdf_document(target_path)

        try:
            if source_pages is None:
                if isinstance(page_range, str) and page_range.strip():
                    source_pages = self._parse_page_range(page_range, len(source_doc))
                else:
                    self.error_signal.emit(self._get_msg("err_copy_pages_required"))
                    return
            elif isinstance(source_pages, int):
                source_pages = [source_pages]
            elif isinstance(source_pages, str):
                source_pages = self._parse_page_range(source_pages, len(source_doc))
            elif not isinstance(source_pages, list):
                self.error_signal.emit(
                    self._get_msg("err_invalid_page_range", str(source_pages))
                )
                return

            if not source_pages:
                input_text = (
                    page_range
                    if isinstance(page_range, str) and page_range.strip()
                    else str(source_pages)
                )
                self.error_signal.emit(
                    self._get_msg("err_invalid_page_range", input_text)
                )
                return

            normalized_source_pages = []
            for raw_page in source_pages:
                try:
                    page_num = int(raw_page)
                except TypeError, ValueError:
                    self.error_signal.emit(
                        self._get_msg("err_page_number_numeric", str(raw_page))
                    )
                    return
                if page_num < 0 or page_num >= len(source_doc):
                    self.error_signal.emit(
                        self._get_msg(
                            "err_page_out_of_range", str(page_num), str(len(source_doc))
                        )
                    )
                    return
                normalized_source_pages.append(page_num)
            source_pages = normalized_source_pages

            try:
                insert_pos = int(insert_at)
            except TypeError, ValueError:
                insert_pos = -1
            if insert_pos < 0:
                insert_pos = len(target_doc)
            insert_pos = min(insert_pos, len(target_doc))

            inserted_count = 0
            total_to_copy = max(1, len(source_pages))

            for i, page_num in enumerate(source_pages):
                self._check_cancelled()  # v4.5: 취소 체크포인트 추가
                target_doc.insert_pdf(
                    source_doc,
                    from_page=page_num,
                    to_page=page_num,
                    start_at=insert_pos + inserted_count,
                )
                inserted_count += 1
                self._emit_progress_if_due(int((i + 1) / total_to_copy * 100))

            self._atomic_pdf_save(target_doc, output_path)
            self.finished_signal.emit(self._get_msg("msg_pages_copied", inserted_count))
        finally:
            source_doc.close()
            target_doc.close()
