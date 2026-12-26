from __future__ import annotations

import logging
import os
import re
import tempfile
from typing import Any, cast

from ..optional_deps import fitz
from .save_profiles import resolve_save_kwargs

logger = logging.getLogger(__name__)

#: 내용을 영구 제거하는 작업의 최소 garbage 수준
PURGE_GARBAGE_LEVEL = 3

#: Qt로 저장하는 이미지 형식 (PyMuPDF Pixmap.save 미지원)
_QT_IMAGE_FORMATS = {".webp": "WEBP", ".bmp": "BMP", ".tif": "TIFF", ".tiff": "TIFF"}


def _mark_document_closed(doc: Any) -> None:
    try:
        doc._pdf_master_closed_by_atomic_save = True
        doc.close = lambda: None
    except Exception:
        logger.debug("Failed to mark document as already closed", exc_info=True)


def sanitize_attachment_filename(raw_name: str, fallback: str) -> str:
    """첨부 파일명을 파일시스템 안전한 형태로 정규화."""
    base_name = os.path.basename(str(raw_name or "").strip())
    if not base_name or base_name in {".", ".."}:
        base_name = fallback

    safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", base_name)
    safe_name = safe_name.strip(" .")
    if not safe_name:
        safe_name = fallback
    return safe_name


def build_safe_attachment_output_path(
    host: Any,
    output_dir: str,
    raw_name: str,
    index: int,
    used_names: set[str],
) -> tuple[str, str]:
    """첨부 추출 경로를 output_dir 하위로 강제하고 중복명을 자동 회피."""
    output_dir_abs = os.path.abspath(output_dir or ".")
    fallback = f"attachment_{index + 1}"
    safe_name = sanitize_attachment_filename(raw_name, fallback)
    root, ext = os.path.splitext(safe_name)

    candidate = safe_name
    suffix = 1
    lowered = candidate.lower()
    # 같은 실행에서 쓴 이름뿐 아니라 폴더에 이미 있는 파일도 덮어쓰지 않는다
    while lowered in used_names or os.path.exists(
        os.path.join(output_dir_abs, candidate)
    ):
        candidate = f"{root}_{suffix}{ext}"
        lowered = candidate.lower()
        suffix += 1

    out_path = os.path.abspath(os.path.join(output_dir_abs, candidate))
    try:
        common = os.path.commonpath([output_dir_abs, out_path])
    except ValueError as exc:
        raise ValueError(
            host._get_msg("err_attachment_path_invalid", raw_name)
        ) from exc
    if common != output_dir_abs:
        raise ValueError(host._get_msg("err_attachment_path_invalid", raw_name))

    used_names.add(lowered)
    return out_path, candidate


def build_unique_output_stem(
    output_dir: str,
    preferred_stem: str,
    reserved_suffix: str,
    used_stems: set[str],
) -> str:
    """자동 생성 출력 파일용 stem을 충돌 없이 만든다."""
    output_dir_abs = os.path.abspath(output_dir or ".")
    # preferred_stem은 이미 확장자를 뗀 이름이다 ("보고서.v3"의 ".v3"를 잘라내지 않는다)
    safe_stem = sanitize_attachment_filename(preferred_stem, "output")

    candidate = safe_stem
    suffix = 2
    lowered = candidate.lower()
    while lowered in used_stems or os.path.exists(
        os.path.join(output_dir_abs, f"{candidate}{reserved_suffix}")
    ):
        candidate = f"{safe_stem}__{suffix}"
        lowered = candidate.lower()
        suffix += 1

    used_stems.add(lowered)
    return candidate


def unique_output_path(output_dir: str, filename: str) -> str:
    """폴더에 같은 이름이 있으면 name__2.ext 형태로 비켜 간 경로를 돌려준다."""
    root, ext = os.path.splitext(filename)
    candidate = os.path.join(output_dir, filename)
    suffix = 2
    while os.path.exists(candidate):
        candidate = os.path.join(output_dir, f"{root}__{suffix}{ext}")
        suffix += 1
    return candidate


def _save_pixmap(pixmap: Any, path: str) -> None:
    """Pixmap을 확장자에 맞는 형식으로 저장한다."""
    image_format = _QT_IMAGE_FORMATS.get(os.path.splitext(path)[1].lower())
    if image_format is None:
        pixmap.save(path)
        return

    from PySide6.QtGui import QImage, QImageWriter

    if pixmap.alpha or pixmap.n != 3:
        pixmap = fitz.Pixmap(fitz.csRGB, pixmap)
        if pixmap.alpha:
            pixmap = fitz.Pixmap(pixmap, 0)
    samples = bytes(pixmap.samples)
    image = QImage(
        samples,
        pixmap.width,
        pixmap.height,
        pixmap.stride,
        QImage.Format.Format_RGB888,
    )
    dots_per_meter = round((pixmap.xres or 96) / 0.0254)
    image.setDotsPerMeterX(dots_per_meter)
    image.setDotsPerMeterY(dots_per_meter)
    writer = QImageWriter(path, image_format.encode("ascii"))
    if image_format == "WEBP":
        writer.setQuality(90)
    if not writer.write(image):
        raise ValueError(f"{image_format}: {writer.errorString()}")


def record_created_output_path(host: Any, path: str) -> None:
    """취소 rollback 대상이 되는 이번 실행 생성 파일을 추적한다."""
    if not path:
        return

    abs_path = os.path.abspath(path)
    created_paths = host.kwargs.get("created_output_paths")
    if not isinstance(created_paths, list):
        created_paths = []
        host.kwargs["created_output_paths"] = created_paths

    if abs_path not in created_paths:
        created_paths.append(abs_path)


def atomic_text_write(
    output_path: str,
    text: str,
    *,
    encoding: str = "utf-8",
    newline: str | None = None,
) -> bool:
    """Write text atomically and return whether the target file was newly created."""
    if not output_path:
        raise ValueError("output_path is required")

    out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(out_dir, exist_ok=True)
    output_existed = os.path.exists(output_path)

    suffix = os.path.splitext(output_path)[1] or ".tmp"
    fd, tmp_path = tempfile.mkstemp(
        prefix=".pdf_master_", suffix=f".tmp{suffix}", dir=out_dir
    )
    os.close(fd)

    try:
        with open(tmp_path, "w", encoding=encoding, newline=newline) as handle:
            handle.write(text)
        os.replace(tmp_path, output_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                logger.debug("Failed to remove temporary text file", exc_info=True)

    return not output_existed


def atomic_text_save(
    host: Any,
    output_path: str,
    text: str,
    *,
    encoding: str = "utf-8",
    newline: str | None = None,
) -> None:
    """Host-aware atomic text save with cancel checks and created-output tracking."""
    host._check_cancelled()
    created = atomic_text_write(output_path, text, encoding=encoding, newline=newline)
    if created:
        record_created_output_path(host, output_path)
    host._check_cancelled()


def atomic_binary_write(output_path: str, data: bytes) -> bool:
    """Write bytes atomically and return whether the target file was newly created."""
    if not output_path:
        raise ValueError("output_path is required")

    out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(out_dir, exist_ok=True)
    output_existed = os.path.exists(output_path)

    suffix = os.path.splitext(output_path)[1] or ".bin"
    fd, tmp_path = tempfile.mkstemp(
        prefix=".pdf_master_", suffix=f".tmp{suffix}", dir=out_dir
    )
    os.close(fd)

    try:
        with open(tmp_path, "wb") as handle:
            handle.write(data)
        os.replace(tmp_path, output_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                logger.debug("Failed to remove temporary binary file", exc_info=True)

    return not output_existed


def atomic_binary_save(host: Any, output_path: str, data: bytes) -> None:
    """Host-aware atomic binary save with cancel checks and created-output tracking."""
    host._check_cancelled()
    created = atomic_binary_write(output_path, data)
    if created:
        record_created_output_path(host, output_path)
    host._check_cancelled()


def atomic_pixmap_save(host: Any, pixmap: Any, output_path: str) -> None:
    """Host-aware atomic pixmap save using a same-directory temp file."""
    if not output_path:
        raise ValueError("output_path is required")

    out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(out_dir, exist_ok=True)
    output_existed = os.path.exists(output_path)
    ext = os.path.splitext(output_path)[1] or ".png"

    fd, tmp_path = tempfile.mkstemp(
        prefix=".pdf_master_", suffix=f".tmp{ext}", dir=out_dir
    )
    os.close(fd)

    try:
        host._check_cancelled()
        _save_pixmap(pixmap, tmp_path)
        host._check_cancelled()
        os.replace(tmp_path, output_path)
        if not output_existed:
            record_created_output_path(host, output_path)
        host._check_cancelled()
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                logger.debug("Failed to remove temporary pixmap file", exc_info=True)


def document_to_pdf_bytes(doc: Any, **save_kwargs: Any) -> bytes:
    """열린 문서를 메모리에서 PDF 바이트로 직렬화한다.

    파일 라운드트립 없이 바이트 전달이 필요할 때 쓴다.
    저장 프로파일(garbage/deflate 등)은 파일 저장과 같은 규칙으로 해석한다.
    """
    resolved_save_kwargs = resolve_save_kwargs(
        doc,
        "",
        save_profile=save_kwargs.pop("save_profile", None),
        **save_kwargs,
    )
    data = doc.tobytes(**resolved_save_kwargs)
    return bytes(data)


def try_incremental_pdf_save(host: Any, doc: Any, output_path: str) -> bool:
    """같은 파일 대상이면 증분 저장(saveIncr)을 시도한다. 성공하면 True.

    전체 재작성이 아니라 변경분만 덧붙이므로 대용량 문서의 소규모 편집에
    유리하다. 제자리 쓰기라 원자적이지 않다: 실패하면 False 를 돌려주고
    호출자는 전체 저장으로 폴백해야 한다.
    """
    if not output_path:
        raise ValueError("output_path is required")
    try:
        doc_name = getattr(doc, "name", "") or ""
        if not doc_name:
            return False
        if os.path.abspath(doc_name) != os.path.abspath(output_path):
            return False
        can_save = getattr(doc, "can_save_incrementally", None)
        if not callable(can_save) or not can_save():
            return False
        save_incr = getattr(doc, "saveIncr", None)
        if not callable(save_incr):
            return False
    except Exception:
        logger.debug("Incremental save eligibility probe failed", exc_info=True)
        return False
    try:
        host._check_cancelled()
        save_incr()
        host._check_cancelled()
    except Exception as exc:
        logger.warning(
            "Incremental save failed; falling back to full save (%s)", exc
        )
        return False
    return True


def _same_file_path(left: str, right: str) -> bool:
    return os.path.normcase(os.path.abspath(left)) == os.path.normcase(
        os.path.abspath(right)
    )


def _document_encryption(doc: Any) -> str:
    try:
        metadata = doc.metadata
        value = metadata.get("encryption") if isinstance(metadata, dict) else ""
        return value if isinstance(value, str) else ""
    except Exception:
        return ""


def _add_save_notice(host: Any, key: str) -> None:
    """저장 과정에서 사용자에게 알려야 할 내용을 결과 payload에 남긴다."""
    try:
        text = host._get_msg(key)
        payload = getattr(host, "result_payload", None)
        existing = payload.get("save_notices") if isinstance(payload, dict) else None
        notices = list(existing) if isinstance(existing, list) else []
        if text not in notices:
            notices.append(text)
        host._update_result_payload(save_notices=notices)
    except Exception:
        logger.debug("Failed to record save notice", exc_info=True)


def _preserve_encryption(host: Any, doc: Any, save_kwargs: dict[str, Any]) -> Any:
    """원본의 암호를 결과에도 유지하도록 저장 옵션을 정한다. 저장할 문서를 돌려준다.

    - 원본 문서를 그대로 고친 경우: 기존 암호화를 유지한다.
    - 암호가 있는 원본으로 새 문서를 만든 경우: 연 암호로 다시 암호화한다.
    """
    if "encryption" in save_kwargs:
        return doc
    if _document_encryption(doc):
        save_kwargs["encryption"] = int(getattr(fitz, "PDF_ENCRYPT_KEEP", 0))
        return doc

    sources = getattr(host, "_opened_encrypted_sources", None)
    if not isinstance(sources, list) or not sources:
        return doc
    if getattr(host, "mode", "") == "batch":
        return doc  # 파일마다 독립적으로 처리된다

    password, permissions = next((item for item in sources if item[0]), ("", 0))
    if getattr(doc, "name", "") or not password:
        _add_save_notice(host, "notice_encryption_not_kept")
        return doc

    # 메모리에서 만든 문서를 곧바로 암호화 저장하면 스트림이 깨질 수 있어 한 번 직렬화한다
    reopened = fitz.open("pdf", doc.tobytes(garbage=1))
    save_kwargs.update(
        encryption=int(fitz.PDF_ENCRYPT_AES_256),
        user_pw=password,
        owner_pw=password,
        permissions=permissions,
    )
    _add_save_notice(host, "notice_encryption_reapplied")
    return reopened


def _release_documents(host: Any, doc: Any, output_path: str) -> bool:
    """output_path를 열고 있는 문서를 닫는다. 하나라도 닫았으면 True."""
    opened = getattr(host, "_opened_pdf_documents", None)
    candidates = [doc, *(opened if isinstance(opened, list) else [])]
    # show_pdf_page/insert_pdf의 내부 캐시가 원본 파일을 계속 붙잡고 있으므로 먼저 비운다
    for cache in ("Graftmaps", "ShownPages"):
        if isinstance(getattr(doc, cache, None), dict):
            getattr(doc, cache).clear()
    released = False
    for candidate in candidates:
        try:
            name = getattr(candidate, "name", "") or ""
            if (
                not name
                or getattr(candidate, "is_closed", False)
                or not _same_file_path(name, output_path)
            ):
                continue
            candidate.close()
            _mark_document_closed(candidate)
            released = True
        except Exception:
            logger.debug("Failed to close document before replace", exc_info=True)
    return released


def atomic_pdf_save(host: Any, doc: Any, output_path: str, **save_kwargs: Any) -> None:
    """
    원자적 PDF 저장.

    - 같은 디렉터리에 임시 파일로 먼저 저장한 뒤 os.replace로 교체합니다.
    - 저장/교체 사이에 취소가 들어오면 최종 파일을 만들지 않고 취소 처리합니다.
    - purge=True면 제거한 내용이 파일에 남지 않도록 미사용 객체를 반드시 정리합니다.
    - 암호가 있는 원본이면 encryption을 따로 지정하지 않는 한 암호를 유지합니다.
    - 같은 경로 저장이면 교체 직전에 문서를 닫을 수 있으므로, 호출자는 저장 뒤에
      문서를 다시 읽지 않아야 합니다.
    """
    if not output_path:
        raise ValueError("output_path is required")

    out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(out_dir, exist_ok=True)
    output_existed = os.path.exists(output_path)

    fd, tmp_path = tempfile.mkstemp(
        prefix=".pdf_master_", suffix=".tmp.pdf", dir=out_dir
    )
    os.close(fd)

    purge = bool(save_kwargs.pop("purge", False))
    resolved_save_kwargs = resolve_save_kwargs(
        doc,
        output_path,
        save_profile=save_kwargs.pop("save_profile", None),
        **save_kwargs,
    )
    if purge:
        resolved_save_kwargs["garbage"] = max(
            PURGE_GARBAGE_LEVEL, int(resolved_save_kwargs.get("garbage") or 0)
        )

    save_doc = doc
    try:
        host._check_cancelled()
        save_doc = _preserve_encryption(host, doc, resolved_save_kwargs)
        try:
            save_doc.save(tmp_path, **cast(Any, resolved_save_kwargs))
        except Exception as exc:
            # PyMuPDF 1.28+ 는 linearisation을 제거했다. web 프로필 호환을 위해 재시도.
            if resolved_save_kwargs.get("linear"):
                logger.warning(
                    "PDF linearisation unsupported; retrying save without linear (%s)",
                    exc,
                )
                fallback_kwargs = dict(resolved_save_kwargs)
                fallback_kwargs.pop("linear", None)
                save_doc.save(tmp_path, **cast(Any, fallback_kwargs))
            else:
                raise
        host._check_cancelled()
        try:
            os.replace(tmp_path, output_path)
        except PermissionError as exc:
            # Windows: 결과 경로를 열고 있는 원본(재구성 작업의 원본 포함)을 닫고 재시도
            if not _release_documents(host, doc, output_path):
                raise PermissionError(exc.errno, exc.strerror, output_path) from exc
            try:
                os.replace(tmp_path, output_path)
            except PermissionError as retry_exc:
                raise PermissionError(
                    retry_exc.errno, retry_exc.strerror, output_path
                ) from retry_exc
        host._output_committed = True
        if not output_existed:
            record_created_output_path(host, output_path)
    finally:
        if save_doc is not doc:
            save_doc.close()
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                logger.debug("Failed to remove temporary PDF file", exc_info=True)
