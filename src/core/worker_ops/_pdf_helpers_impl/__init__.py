"""_pdf_helpers 구현 패키지."""

from __future__ import annotations

from .diff_sample import (
    _sample_diff_text,
)
from .doc_info import (
    apply_toc,
    copy_attachments,
    copy_metadata,
    flatten_overlays,
    insert_moved_links,
    mapped_toc,
    place_page,
)
from .image_optimize import (
    _image_display_size_pt,
    _pixmap_for_reencode,
    _target_scale,
    optimize_pdf_images,
    subset_document_fonts,
)
from .markdown import (
    _extract_native_markdown,
    _extract_page_markdown,
    _fallback_markdown_from_text,
    _markdown_front_matter,
    _page_asset_placeholders,
)
from .page_coords import (
    display_point_to_page,
    display_rect_to_page,
    page_rect_to_display,
    page_rotation,
)
from .strokes import (
    _normalize_stroke_points,
)
from .text_cjk import (
    text_needs_cjk,
)
from .view_settings import (
    copy_doc_view_settings,
)

__all__ = [
    "text_needs_cjk",
    "_normalize_stroke_points",
    "_fallback_markdown_from_text",
    "_extract_native_markdown",
    "_extract_page_markdown",
    "_page_asset_placeholders",
    "_markdown_front_matter",
    "_sample_diff_text",
    "_pixmap_for_reencode",
    "_image_display_size_pt",
    "_target_scale",
    "optimize_pdf_images",
    "subset_document_fonts",
    "copy_doc_view_settings",
    "apply_toc",
    "copy_attachments",
    "copy_metadata",
    "display_point_to_page",
    "display_rect_to_page",
    "flatten_overlays",
    "insert_moved_links",
    "mapped_toc",
    "page_rect_to_display",
    "page_rotation",
    "place_page",
]
