from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class OperationSpec:
    mode: str
    handler: str
    undo_eligible: bool
    same_path_safe: bool
    output_kind: str
    result_kind: str
    title_key: str
    required_kwargs: tuple[str, ...]
    required_any_kwargs: tuple[tuple[str, ...], ...]
    result_payload_keys: tuple[str, ...]
    refresh_preview: bool
    cancel_cleanup: str
    output_extensions: tuple[str, ...]
    #: files / file_path 입력의 종류. "pdf"가 아니면 PDF 헤더를 검사하지 않는다.
    input_kind: str = "pdf"


_DEFAULT_OUTPUT_EXTENSIONS = {
    "none": (),
    "memory": (),
    "pdf": (".pdf",),
    "text": (".txt",),
    "directory": (),
}


def _default_cancel_cleanup(output_kind: str, same_path_safe: bool) -> str:
    if output_kind in {"none", "memory"}:
        return "none"
    if same_path_safe and output_kind == "pdf":
        return "same_path_restore"
    return "created_outputs"


def _spec(
    mode: str,
    *,
    handler: str | None = None,
    undo_eligible: bool = False,
    same_path_safe: bool = False,
    output_kind: str = "none",
    result_kind: str = "message",
    title_key: str | None = None,
    required_kwargs: tuple[str, ...] = (),
    required_any_kwargs: tuple[tuple[str, ...], ...] | None = None,
    result_payload_keys: tuple[str, ...] = (),
    refresh_preview: bool | None = None,
    cancel_cleanup: str | None = None,
    output_extensions: tuple[str, ...] | None = None,
    input_kind: str = "pdf",
) -> OperationSpec:
    resolved_refresh_preview = (
        output_kind == "pdf" if refresh_preview is None else refresh_preview
    )
    resolved_cancel_cleanup = cancel_cleanup or _default_cancel_cleanup(
        output_kind, same_path_safe
    )
    if resolved_cancel_cleanup not in {"none", "created_outputs", "same_path_restore"}:
        raise ValueError(f"Invalid cancel_cleanup policy: {resolved_cancel_cleanup}")
    if required_any_kwargs is None:
        if output_kind in {"pdf", "text"}:
            resolved_required_any_kwargs = (("output_path",),)
        elif output_kind == "directory":
            resolved_required_any_kwargs = (("output_dir",),)
        else:
            resolved_required_any_kwargs = ()
    else:
        resolved_required_any_kwargs = required_any_kwargs
    return OperationSpec(
        mode=mode,
        handler=handler or mode,
        undo_eligible=undo_eligible,
        same_path_safe=same_path_safe,
        output_kind=output_kind,
        result_kind=result_kind,
        title_key=title_key or mode,
        required_kwargs=required_kwargs,
        required_any_kwargs=resolved_required_any_kwargs,
        result_payload_keys=result_payload_keys,
        refresh_preview=resolved_refresh_preview,
        cancel_cleanup=resolved_cancel_cleanup,
        output_extensions=output_extensions
        if output_extensions is not None
        else _DEFAULT_OUTPUT_EXTENSIONS.get(output_kind, ()),
        input_kind=input_kind,
    )


OPERATION_SPECS: dict[str, OperationSpec] = {
    "add_annotation": _spec(
        "add_annotation",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_annotation",
    ),
    "add_attachment": _spec(
        "add_attachment",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_attachment",
        required_kwargs=("attach_path",),
    ),
    "add_background": _spec(
        "add_background",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_background",
    ),
    "add_freehand_signature": _spec(
        "add_freehand_signature",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_freehand_signature",
    ),
    "add_ink_annotation": _spec(
        "add_ink_annotation",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_ink",
    ),
    "add_link": _spec(
        "add_link",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_link",
    ),
    "add_page_numbers": _spec(
        "add_page_numbers",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="action_add_page_numbers",
    ),
    "add_stamp": _spec(
        "add_stamp",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_stamp",
    ),
    "add_sticky_note": _spec(
        "add_sticky_note",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_sticky_note",
    ),
    "add_text_markup": _spec(
        "add_text_markup",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_add_text_markup",
        required_kwargs=("search_term",),
    ),
    "ai_ask_question": _spec(
        "ai_ask_question",
        output_kind="memory",
        result_kind="answer",
        title_key="mode_ai_ask",
        required_kwargs=("api_key", "question"),
        result_payload_keys=("answer", "meta"),
        refresh_preview=False,
    ),
    "ai_extract_keywords": _spec(
        "ai_extract_keywords",
        output_kind="memory",
        result_kind="keywords",
        title_key="mode_ai_keywords",
        required_kwargs=("api_key",),
        result_payload_keys=("keywords", "meta"),
        refresh_preview=False,
    ),
    "ai_summarize": _spec(
        "ai_summarize",
        output_kind="text",
        result_kind="summary",
        title_key="mode_ai_summarize",
        required_kwargs=("api_key",),
        required_any_kwargs=(),
        result_payload_keys=("title", "summary", "key_points", "meta"),
        refresh_preview=False,
    ),
    "batch": _spec(
        "batch",
        output_kind="directory",
        title_key="mode_batch",
        required_kwargs=("output_dir", "operation"),
    ),
    "compare_pdfs": _spec(
        "compare_pdfs",
        output_kind="text",
        result_kind="report",
        title_key="mode_compare_pdfs",
        result_payload_keys=(
            "diff_count",
            "visual_error_count",
            "text_error_count",
            "results",
            "report_path",
            "visual_diff_path",
        ),
    ),
    "auto_bookmarks": _spec(
        "auto_bookmarks",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_auto_bookmarks",
    ),
    "compress": _spec(
        "compress",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="action_compress",
    ),
    "convert_to_img": _spec(
        "convert_to_img", output_kind="directory", title_key="action_convert_to_img"
    ),
    "convert_to_svg": _spec(
        "convert_to_svg", output_kind="directory", title_key="mode_convert_to_svg"
    ),
    "copy_page_between_docs": _spec(
        "copy_page_between_docs",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_copy_pages",
    ),
    "crop_pdf": _spec(
        "crop_pdf",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_crop_pdf",
    ),
    "decrypt_pdf": _spec(
        "decrypt_pdf",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_decrypt_pdf",
        required_kwargs=("password",),
    ),
    "dedupe_pages": _spec(
        "dedupe_pages",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_dedupe_pages",
    ),
    "delete_pages": _spec(
        "delete_pages",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="action_delete_pages",
        required_kwargs=("page_range",),
    ),
    "draw_shapes": _spec(
        "draw_shapes",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_draw_shapes",
    ),
    "duplicate_page": _spec(
        "duplicate_page",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="btn_duplicate",
    ),
    "extract_attachments": _spec(
        "extract_attachments",
        output_kind="directory",
        title_key="mode_extract_attachments",
    ),
    "extract_images": _spec(
        "extract_images", output_kind="directory", title_key="mode_extract_images"
    ),
    "extract_links": _spec(
        "extract_links", output_kind="text", title_key="mode_extract_links"
    ),
    "extract_markdown": _spec(
        "extract_markdown",
        output_kind="text",
        title_key="mode_extract_markdown",
        output_extensions=(".md",),
    ),
    "extract_tables": _spec(
        "extract_tables", output_kind="text", title_key="mode_extract_tables"
    ),
    "extract_text": _spec(
        "extract_text",
        output_kind="text",
        title_key="action_extract_text",
        required_any_kwargs=(("output_path", "output_dir"),),
    ),
    "fill_form": _spec(
        "fill_form",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_fill_form",
    ),
    "flatten_form": _spec(
        "flatten_form",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_flatten_form",
    ),
    "get_bookmarks": _spec(
        "get_bookmarks", output_kind="text", title_key="mode_get_bookmarks"
    ),
    "get_form_fields": _spec(
        "get_form_fields",
        output_kind="memory",
        result_kind="form_fields",
        title_key="mode_get_form_fields",
        result_payload_keys=("fields",),
        refresh_preview=False,
    ),
    "get_pdf_info": _spec(
        "get_pdf_info", output_kind="text", title_key="mode_get_pdf_info"
    ),
    "highlight_text": _spec(
        "highlight_text",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_highlight_text",
        required_kwargs=("search_term",),
    ),
    "image_watermark": _spec(
        "image_watermark",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_image_watermark",
        required_kwargs=("image_path",),
    ),
    "images_to_pdf": _spec(
        "images_to_pdf",
        output_kind="pdf",
        title_key="action_images_to_pdf",
        input_kind="image",
    ),
    "impose_nup": _spec(
        "impose_nup",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_impose_nup",
    ),
    "insert_blank_page": _spec(
        "insert_blank_page",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="btn_insert_blank",
    ),
    "insert_signature": _spec(
        "insert_signature",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_insert_signature",
        required_kwargs=("signature_path",),
    ),
    "insert_textbox": _spec(
        "insert_textbox",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_insert_textbox",
    ),
    "insert_textboxes": _spec(
        "insert_textboxes",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_insert_textboxes",
        required_kwargs=("boxes",),
    ),
    "replace_text_in_rect": _spec(
        "replace_text_in_rect",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_replace_text_in_rect",
    ),
    "extract_text_in_rect": _spec(
        "extract_text_in_rect",
        output_kind="memory",
        result_kind="text_clip",
        title_key="mode_extract_text_in_rect",
        result_payload_keys=("text", "page_num", "rect"),
        refresh_preview=False,
    ),
    "list_annotations": _spec(
        "list_annotations",
        # 텍스트 리포트 파일 + result payload 병행 (UI는 output_path 필수)
        output_kind="text",
        result_kind="annotations",
        title_key="mode_list_annotations",
        result_payload_keys=("annotations",),
        refresh_preview=False,
    ),
    "list_attachments": _spec(
        "list_attachments",
        output_kind="memory",
        result_kind="attachments",
        title_key="mode_list_attachments",
        result_payload_keys=("attachments",),
        refresh_preview=False,
    ),
    "list_layers": _spec(
        "list_layers",
        output_kind="memory",
        result_kind="layers",
        title_key="mode_list_layers",
        result_payload_keys=("layers",),
        refresh_preview=False,
    ),
    "merge": _spec("merge", output_kind="pdf", title_key="action_merge"),
    "metadata_update": _spec(
        "metadata_update",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_metadata_update",
    ),
    "protect": _spec(
        "protect",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="action_encrypt",
        required_kwargs=("password",),
    ),
    "redact_area": _spec(
        "redact_area",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_redact_area",
        required_kwargs=("rects",),
    ),
    "redact_text": _spec(
        "redact_text",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="btn_redact",
        required_kwargs=("search_term",),
    ),
    "remove_annotations": _spec(
        "remove_annotations",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_remove_annotations",
    ),
    "remove_blank_pages": _spec(
        "remove_blank_pages",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_remove_blank_pages",
    ),
    "reorder": _spec(
        "reorder",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_reorder",
    ),
    "replace_page": _spec(
        "replace_page",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_replace_page",
    ),
    "resize_pages": _spec(
        "resize_pages",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_resize_pages",
    ),
    "reverse_pages": _spec(
        "reverse_pages",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="btn_reverse_page",
    ),
    "rotate": _spec(
        "rotate",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="action_rotate",
    ),
    "sanitize_pdf": _spec(
        "sanitize_pdf",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_sanitize_pdf",
    ),
    "search_text": _spec(
        "search_text",
        output_kind="text",
        title_key="mode_search_text",
        required_kwargs=("search_term",),
    ),
    "set_bookmarks": _spec(
        "set_bookmarks",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_set_bookmarks",
    ),
    "set_layers": _spec(
        "set_layers",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="mode_set_layers",
    ),
    "split": _spec(
        "split",
        output_kind="directory",
        title_key="action_split",
        required_kwargs=("output_dir", "page_range"),
    ),
    "split_by_bookmarks": _spec(
        "split_by_bookmarks",
        output_kind="directory",
        title_key="mode_split_by_bookmarks",
        required_kwargs=("output_dir",),
    ),
    "split_by_pages": _spec(
        "split_by_pages",
        output_kind="directory",
        title_key="mode_split_by_pages",
        required_kwargs=("output_dir",),
    ),
    "text_to_pdf": _spec(
        "text_to_pdf",
        output_kind="pdf",
        title_key="mode_text_to_pdf",
        required_any_kwargs=(("output_path",), ("files", "file_path", "text")),
        input_kind="text",
    ),
    "watermark": _spec(
        "watermark",
        undo_eligible=True,
        same_path_safe=True,
        output_kind="pdf",
        title_key="action_watermark",
        required_kwargs=("text",),
    ),
}

MODE_TO_HANDLER = {mode: spec.handler for mode, spec in OPERATION_SPECS.items()}


def get_operation_spec(mode: str) -> OperationSpec | None:
    return OPERATION_SPECS.get(mode)


def get_handler_method_name(mode: str) -> str | None:
    spec = get_operation_spec(mode)
    return spec.handler if spec is not None else None
