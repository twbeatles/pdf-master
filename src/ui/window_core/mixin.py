from .._typing import MainWindowHost
from .active_file import _carry_active_pdf_to_visible_tools
from .drop_open import _handle_window_drag_enter, _handle_window_drop
from .header import (
    _create_header,
    _focus_tool_finder,
    _open_found_tool,
    _sync_undo_buttons,
)
from .menu import (
    _change_language,
    _create_menu_bar,
    _set_notify_mode,
    _show_about,
    _show_help,
    _show_shortcuts,
    _toggle_clear_pending_on_cancel,
    _toggle_save_chat_histories,
    _update_recent_menu_bar,
)
from .shortcuts import (
    _install_wheel_filters,
    _relax_spinbox_min_widths,
    _setup_shortcuts,
    _shortcut_open_file,
)
from .state import (
    _choose_output_directory,
    _choose_save_file,
    _get_output_dialog_dir,
    _open_last_folder,
    _remember_output_location,
    _restore_window_geometry,
    _save_settings_on_exit,
    _save_splitter_state,
)
from .theme import _apply_theme, _on_system_theme_changed, _toggle_theme


class MainWindowCoreMixin(MainWindowHost):
    _carry_active_pdf_to_visible_tools = _carry_active_pdf_to_visible_tools
    _install_wheel_filters = _install_wheel_filters
    _relax_spinbox_min_widths = _relax_spinbox_min_widths
    _setup_shortcuts = _setup_shortcuts
    _shortcut_open_file = _shortcut_open_file
    _get_output_dialog_dir = _get_output_dialog_dir
    _remember_output_location = _remember_output_location
    _choose_save_file = _choose_save_file
    _choose_output_directory = _choose_output_directory
    _open_last_folder = _open_last_folder
    _save_splitter_state = _save_splitter_state
    _restore_window_geometry = _restore_window_geometry
    _create_menu_bar = _create_menu_bar
    _change_language = _change_language
    _set_notify_mode = _set_notify_mode
    _toggle_clear_pending_on_cancel = _toggle_clear_pending_on_cancel
    _toggle_save_chat_histories = _toggle_save_chat_histories
    _update_recent_menu_bar = _update_recent_menu_bar
    _show_shortcuts = _show_shortcuts
    _show_about = _show_about
    _create_header = _create_header
    _sync_undo_buttons = _sync_undo_buttons
    _open_found_tool = _open_found_tool
    _focus_tool_finder = _focus_tool_finder
    _handle_window_drag_enter = _handle_window_drag_enter
    _handle_window_drop = _handle_window_drop
    _toggle_theme = _toggle_theme
    _apply_theme = _apply_theme
    _on_system_theme_changed = _on_system_theme_changed
    _show_help = _show_help
    _save_settings_on_exit = _save_settings_on_exit
