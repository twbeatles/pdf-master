"""PDF 접근·메시지·AI·검증·preflight 믹스인."""

from __future__ import annotations

import logging
from typing import Any

from .._typing import WorkerHost
from ..optional_deps import fitz
from ..path_utils import normalize_path_key
from .messages import get_message
from .normalize import normalize_mode_kwargs
from .preflight import (
    is_pdf_encrypted,
    preflight_inputs,
    validate_file_size,
    validate_non_pdf_size,
)

logger = logging.getLogger(__name__)


class WorkerRuntimeAccessMixin(WorkerHost):
    def _password_for_pdf_path(self, file_path: str) -> str:
        passwords = self.kwargs.get("passwords")
        if not isinstance(passwords, dict):
            return ""
        path_key = normalize_path_key(file_path)
        for key in (path_key, file_path):
            value = passwords.get(key)
            if isinstance(value, str) and value:
                return value
        return ""

    def _open_pdf_document(self, file_path: str, password: str | None = None):
        doc = fitz.open(file_path)
        if not getattr(doc, "is_encrypted", False):
            self._track_opened_document(doc, "")
            return doc

        candidates: list[str] = []
        if isinstance(password, str) and password:
            candidates.append(password)
        mapped_password = self._password_for_pdf_path(file_path)
        if mapped_password and mapped_password not in candidates:
            candidates.append(mapped_password)

        for candidate in candidates:
            try:
                if doc.authenticate(candidate):
                    self._track_opened_document(doc, candidate)
                    return doc
            except Exception:
                logger.debug("PDF authentication attempt failed", exc_info=True)

        doc.close()
        raise ValueError(self._get_msg("err_wrong_password"))

    def _track_opened_document(self, doc: Any, password: str) -> None:
        """저장 단계에서 필요한 원본 정보(핸들·암호·서명 여부)를 기록한다."""
        self._opened_pdf_documents = [
            item
            for item in getattr(self, "_opened_pdf_documents", [])
            if not getattr(item, "is_closed", False)
        ]
        self._opened_pdf_documents.append(doc)
        if self._doc_has_digital_signatures(doc):
            self._opened_signed_document = True
        metadata = getattr(doc, "metadata", None)
        if isinstance(metadata, dict) and metadata.get("encryption"):
            sources = getattr(self, "_opened_encrypted_sources", [])
            self._opened_encrypted_sources = [
                *sources,
                (password, int(getattr(doc, "permissions", 0) or 0)),
            ]

    def _get_msg(self, key: str, *args: object) -> str:
        return get_message(key, *args)

    def _validate_file_size(self, file_path: str, emit_error: bool = True) -> bool:
        return validate_file_size(self, file_path, emit_error=emit_error)

    def _validate_non_pdf_size(self, file_path: str, emit_error: bool = True) -> bool:
        return validate_non_pdf_size(self, file_path, emit_error=emit_error)

    def _normalize_mode_kwargs(self) -> None:
        normalize_mode_kwargs(self.mode, self.kwargs, self._parse_page_range)

    def _preflight_inputs(self) -> bool:
        return preflight_inputs(self)

    def _is_pdf_encrypted(self, file_path: str) -> bool | None:
        """암호화 여부 삼상 반환: True/False, 판별 실패 시 None.

        None 을 False 로 붕괴하지 않는다 — AI 임시 복호 등에서 손상 PDF 오인을 막기 위함.
        """
        return is_pdf_encrypted(file_path)

    def _doc_has_digital_signatures(self, doc: Any) -> bool:
        """열린 문서에 전자서명이 있으면 True.

        get_sigflags 가 없는 구빌드에서는 False 를 반환한다.
        서명되지 않은 문서는 -1 을 돌려주므로 0 초과일 때만 서명 있음으로 본다.
        """
        get_sigflags: Any = getattr(doc, "get_sigflags", None)
        if not callable(get_sigflags):
            return False
        try:
            flags: Any = get_sigflags()
            return int(flags) > 0
        except Exception:
            logger.debug("get_sigflags probe failed", exc_info=True)
            return False

    def _append_signature_warning(self, message: str, doc: Any) -> str:
        """서명 문서면 결과 메시지에 서명 무효화 경고를 덧붙인다."""
        # 같은 경로 저장 뒤에는 문서가 닫혀 있으므로 열 때 기록한 값을 우선한다
        if getattr(
            self, "_opened_signed_document", False
        ) or self._doc_has_digital_signatures(doc):
            return f"{message}\n{self._get_msg('warn_signed_doc_modified')}"
        return message


__all__ = ["WorkerRuntimeAccessMixin"]
