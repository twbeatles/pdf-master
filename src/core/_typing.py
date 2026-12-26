from __future__ import annotations

from typing import Any


class SignalLike:
    def connect(self, slot: object) -> object: ...

    def emit(self, *args: object) -> object: ...


class WorkerHost:
    mode: str
    kwargs: dict[str, Any]
    result_payload: dict[str, Any]
    _cancel_requested: bool
    _last_progress_value: int | None
    _last_progress_emit_ts_ms: float
    progress_signal: Any
    partial_result_signal: Any
    _opened_pdf_documents: list[Any]
    _opened_encrypted_sources: list[tuple[str, int]]

    finished_signal: Any
    error_signal: Any
    cancelled_signal: Any

    def isInterruptionRequested(self) -> bool: ...

    def _atomic_pdf_save(
        self, doc: Any, output_path: str, **save_kwargs: Any
    ) -> None: ...

    def _atomic_text_save(
        self,
        output_path: str,
        text: str,
        *,
        encoding: str = "utf-8",
        newline: str | None = None,
    ) -> None: ...

    def _atomic_binary_save(self, output_path: str, data: bytes) -> None: ...

    def _atomic_pixmap_save(self, pixmap: Any, output_path: str) -> None: ...

    def _open_pdf_document(
        self, file_path: str, password: str | None = None
    ) -> Any: ...

    def _build_safe_attachment_output_path(
        self,
        output_dir: str,
        raw_name: str,
        index: int,
        used_names: set[str],
    ) -> tuple[str, str]: ...

    def _build_unique_output_stem(
        self,
        output_dir: str,
        preferred_stem: str,
        reserved_suffix: str,
        used_stems: set[str],
    ) -> str: ...

    def _unique_output_path(self, output_dir: str, filename: str) -> str: ...

    def _track_opened_document(self, doc: Any, password: str) -> None: ...

    def _check_cancelled(self) -> None: ...

    # annotation textbox helpers (batch watermark 등 교차 호출)
    def _resolve_textbox_fontname(
        self, page: Any, fontname: str, text: str = ""
    ) -> str: ...

    def _write_textbox_content(
        self,
        page: Any,
        fitz_rect: Any,
        text: str,
        *,
        fontsize: int,
        fontname: str,
        color: tuple[float, ...],
        align: int,
        rotation: int,
        opacity: float,
        overlay: bool,
    ) -> bool: ...

    def _resolve_page_index(
        self,
        raw_page_index: object,
        total_pages: int,
        allow_last_page_sentinel: bool = False,
    ) -> int | None: ...

    def _emit_progress_if_due(
        self,
        value: int | float | str,
        min_step: int = 1,
        min_interval_ms: int = 50,
    ) -> None: ...

    def _get_msg(self, key: str, *args: object) -> str: ...

    def _pdf_document_bytes(self, doc: Any, **save_kwargs: Any) -> bytes: ...

    def _record_created_output_path(self, path: str) -> None: ...

    def _is_pdf_encrypted(self, file_path: str) -> bool | None: ...

    def _doc_has_digital_signatures(self, doc: Any) -> bool: ...

    def _append_signature_warning(self, message: str, doc: Any) -> str: ...

    def _normalize_mode_kwargs(self) -> None: ...

    def _preflight_inputs(self) -> bool: ...

    def _set_result_payload(
        self, payload: dict[str, Any] | None = None, **extra: Any
    ) -> None: ...

    def _update_result_payload(self, **payload: Any) -> None: ...

    def _emit_partial_result(self, **payload: Any) -> None: ...

    def _parse_page_range(self, page_range_str: str, total_pages: int) -> list[int]: ...
