from .._typing import MainWindowHost
from .actions_edit import (
    action_add_freehand_signature,
    action_auto_bookmarks,
    action_blank_page,
    action_crop,
    action_dedupe_pages,
    action_duplicate_page,
    action_impose_nup,
    action_insert_signature,
    action_pdf_info,
    action_remove_blank_pages,
    action_resize_pages,
    action_reverse_pages,
    action_sanitize_pdf,
    action_split_adv,
    action_stamp,
)
from .actions_extract import (
    action_convert_to_svg,
    action_extract_images,
    action_extract_links,
    action_extract_markdown,
    action_extract_tables,
    action_get_bookmarks,
    action_search_text,
)
from .actions_markup import (
    _clear_textbox_post_flags,
    _on_extract_text_in_rect_success,
    _on_preview_region_selected_for_redact,
    _on_preview_region_selected_for_textbox,
    _on_redact_region_mode_changed,
    _on_text_placement_moved,
    _on_text_placement_text_edited,
    _on_textbox_placement_mode_changed,
    _on_textbox_region_mode_changed,
    _on_textbox_worker_success,
    _sync_textbox_placement_overlay,
    _textbox_content_text,
    action_add_annotation_basic,
    action_add_background,
    action_add_hyperlink,
    action_add_ink_annotation,
    action_add_sticky_note,
    action_add_text_markup,
    action_apply_textbox_preset,
    action_draw_shape,
    action_highlight_text,
    action_insert_textbox,
    action_list_annotations,
    action_redact_area,
    action_redact_text,
    action_remove_annotations,
    action_replace_text_in_rect,
    action_start_redact_region_select,
    action_start_textbox_region_select,
    action_start_textbox_replace_region,
    action_textbox_queue_add,
    action_textbox_queue_clear,
    action_textbox_queue_commit,
)
from .actions_misc import (
    _edit_form_field,
    _on_form_pdf_changed,
    action_add_attachment,
    action_compare_pdfs,
    action_copy_pages,
    action_decrypt_pdf,
    action_detect_fields,
    action_extract_attachments,
    action_fill_form,
    action_flatten_form,
    action_image_watermark,
    action_list_attachments,
    action_replace_page,
    action_set_bookmarks,
)
from .builders import (
    _create_edit_subtab,
    _create_extract_subtab,
    _create_markup_subtab,
    _create_misc_subtab,
    setup_advanced_tab,
)
from .helpers import (
    _normalize_page_input,
    _parse_bookmark_lines,
    _parse_freehand_strokes,
)


class MainWindowTabsAdvancedMixin(MainWindowHost):
    _normalize_page_input = _normalize_page_input
    _on_form_pdf_changed = _on_form_pdf_changed
    _parse_freehand_strokes = _parse_freehand_strokes
    _parse_bookmark_lines = _parse_bookmark_lines
    setup_advanced_tab = setup_advanced_tab
    _create_edit_subtab = _create_edit_subtab
    _create_extract_subtab = _create_extract_subtab
    _create_markup_subtab = _create_markup_subtab
    _create_misc_subtab = _create_misc_subtab
    action_split_adv = action_split_adv
    action_stamp = action_stamp
    action_crop = action_crop
    action_blank_page = action_blank_page
    action_pdf_info = action_pdf_info
    action_duplicate_page = action_duplicate_page
    action_reverse_pages = action_reverse_pages
    action_resize_pages = action_resize_pages
    action_insert_signature = action_insert_signature
    action_add_freehand_signature = action_add_freehand_signature
    action_remove_blank_pages = action_remove_blank_pages
    action_dedupe_pages = action_dedupe_pages
    action_auto_bookmarks = action_auto_bookmarks
    action_sanitize_pdf = action_sanitize_pdf
    action_impose_nup = action_impose_nup
    action_extract_links = action_extract_links
    action_extract_images = action_extract_images
    action_convert_to_svg = action_convert_to_svg
    action_get_bookmarks = action_get_bookmarks
    action_search_text = action_search_text
    action_extract_tables = action_extract_tables
    action_extract_markdown = action_extract_markdown
    action_highlight_text = action_highlight_text
    action_list_annotations = action_list_annotations
    action_remove_annotations = action_remove_annotations
    action_redact_text = action_redact_text
    action_redact_area = action_redact_area
    action_start_redact_region_select = action_start_redact_region_select
    _on_preview_region_selected_for_redact = _on_preview_region_selected_for_redact
    _on_redact_region_mode_changed = _on_redact_region_mode_changed
    action_add_text_markup = action_add_text_markup
    action_add_background = action_add_background
    action_add_sticky_note = action_add_sticky_note
    action_add_ink_annotation = action_add_ink_annotation
    action_draw_shape = action_draw_shape
    action_add_hyperlink = action_add_hyperlink
    action_start_textbox_region_select = action_start_textbox_region_select
    action_apply_textbox_preset = action_apply_textbox_preset
    _on_preview_region_selected_for_textbox = _on_preview_region_selected_for_textbox
    _on_textbox_region_mode_changed = _on_textbox_region_mode_changed
    _on_text_placement_moved = _on_text_placement_moved
    _on_textbox_placement_mode_changed = _on_textbox_placement_mode_changed
    _on_text_placement_text_edited = _on_text_placement_text_edited
    _sync_textbox_placement_overlay = _sync_textbox_placement_overlay
    _textbox_content_text = _textbox_content_text
    action_insert_textbox = action_insert_textbox
    action_textbox_queue_add = action_textbox_queue_add
    action_textbox_queue_clear = action_textbox_queue_clear
    action_textbox_queue_commit = action_textbox_queue_commit
    action_start_textbox_replace_region = action_start_textbox_replace_region
    action_replace_text_in_rect = action_replace_text_in_rect
    _on_textbox_worker_success = _on_textbox_worker_success
    _on_extract_text_in_rect_success = _on_extract_text_in_rect_success
    _clear_textbox_post_flags = _clear_textbox_post_flags
    action_add_annotation_basic = action_add_annotation_basic
    action_detect_fields = action_detect_fields
    _edit_form_field = _edit_form_field
    action_fill_form = action_fill_form
    action_flatten_form = action_flatten_form
    action_compare_pdfs = action_compare_pdfs
    action_decrypt_pdf = action_decrypt_pdf
    action_list_attachments = action_list_attachments
    action_add_attachment = action_add_attachment
    action_extract_attachments = action_extract_attachments
    action_copy_pages = action_copy_pages
    action_replace_page = action_replace_page
    action_set_bookmarks = action_set_bookmarks
    action_image_watermark = action_image_watermark
