import logging
import os

from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QMessageBox,
)

from ...core.i18n import tm
from ...core.settings import save_settings
from ..main_window_config import APP_NAME, VERSION

logger = logging.getLogger(__name__)


def _create_menu_bar(self):
    """메뉴 바 생성"""
    menubar = self.menuBar()

    # 파일 메뉴
    file_menu = menubar.addMenu(tm.get("menu_file"))

    open_action = QAction(tm.get("menu_open"), self)
    open_action.setShortcut("Ctrl+O")
    open_action.triggered.connect(self._shortcut_open_file)
    file_menu.addAction(open_action)
    self._menu_open_action = open_action

    # 최근 파일 서브메뉴
    self.recent_menu_bar = file_menu.addMenu(tm.get("menu_recent"))
    self._update_recent_menu_bar()

    file_menu.addSeparator()

    exit_action = QAction(tm.get("menu_exit"), self)
    exit_action.setShortcut("Ctrl+Q")
    exit_action.triggered.connect(self.close)
    file_menu.addAction(exit_action)

    # 언어 메뉴 추가
    self.lang_menu = menubar.addMenu(tm.get("menu_language"))

    # Auto
    auto_action = QAction(tm.get("lang_auto"), self)
    auto_action.setCheckable(True)
    auto_action.setData("auto")
    auto_action.setChecked(self.settings.get("language") == "auto")
    auto_action.triggered.connect(lambda: self._change_language("auto"))
    self.lang_menu.addAction(auto_action)

    self.lang_menu.addSeparator()

    # Korean
    ko_action = QAction(tm.get("lang_ko"), self)
    ko_action.setCheckable(True)
    ko_action.setData("ko")
    ko_action.setChecked(self.settings.get("language") == "ko")
    ko_action.triggered.connect(lambda: self._change_language("ko"))
    self.lang_menu.addAction(ko_action)

    # English
    en_action = QAction(tm.get("lang_en"), self)
    en_action.setCheckable(True)
    en_action.setData("en")
    en_action.setChecked(self.settings.get("language") == "en")
    en_action.triggered.connect(lambda: self._change_language("en"))
    self.lang_menu.addAction(en_action)

    # 환경설정 메뉴
    pref_menu = menubar.addMenu(tm.get("menu_preferences"))

    self._act_notify_dialog = QAction(tm.get("pref_notify_dialog"), self)
    self._act_notify_dialog.setCheckable(True)
    self._act_notify_dialog.setChecked(
        self.settings.get("notify_mode", "dialog") != "toast"
    )
    self._act_notify_dialog.triggered.connect(lambda: self._set_notify_mode("dialog"))
    pref_menu.addAction(self._act_notify_dialog)

    self._act_notify_toast = QAction(tm.get("pref_notify_toast"), self)
    self._act_notify_toast.setCheckable(True)
    self._act_notify_toast.setChecked(
        self.settings.get("notify_mode", "dialog") == "toast"
    )
    self._act_notify_toast.triggered.connect(lambda: self._set_notify_mode("toast"))
    pref_menu.addAction(self._act_notify_toast)

    pref_menu.addSeparator()

    self._act_clear_pending = QAction(tm.get("pref_clear_pending_on_cancel"), self)
    self._act_clear_pending.setCheckable(True)
    self._act_clear_pending.setChecked(
        bool(self.settings.get("clear_pending_on_cancel", True))
    )
    self._act_clear_pending.triggered.connect(self._toggle_clear_pending_on_cancel)
    pref_menu.addAction(self._act_clear_pending)

    self._act_save_chat = QAction(tm.get("chk_save_chat_histories"), self)
    self._act_save_chat.setCheckable(True)
    self._act_save_chat.setChecked(bool(self.settings.get("save_chat_histories", True)))
    self._act_save_chat.setToolTip(tm.get("tip_save_chat_histories"))
    self._act_save_chat.triggered.connect(self._toggle_save_chat_histories)
    pref_menu.addAction(self._act_save_chat)

    # 도움말 메뉴
    help_menu = menubar.addMenu(tm.get("menu_help"))

    shortcuts_action = QAction(tm.get("menu_shortcuts"), self)
    shortcuts_action.triggered.connect(self._show_shortcuts)
    help_menu.addAction(shortcuts_action)

    help_menu.addSeparator()

    update_action = QAction(tm.get("menu_check_updates"), self)
    update_action.triggered.connect(self.check_for_updates)
    help_menu.addAction(update_action)

    releases_action = QAction(tm.get("menu_release_page"), self)
    releases_action.triggered.connect(self.open_release_page)
    help_menu.addAction(releases_action)

    help_menu.addSeparator()

    about_action = QAction(tm.get("menu_about"), self)
    about_action.triggered.connect(self._show_about)
    help_menu.addAction(about_action)


def _set_notify_mode(self, mode: str):
    mode = mode if mode in {"dialog", "toast"} else "dialog"
    self.settings["notify_mode"] = mode
    save_settings(self.settings)
    if getattr(self, "_act_notify_dialog", None) is not None:
        self._act_notify_dialog.setChecked(mode != "toast")
    if getattr(self, "_act_notify_toast", None) is not None:
        self._act_notify_toast.setChecked(mode == "toast")
    from ..tabs_settings.page import sync_settings_combo

    sync_settings_combo(self, "_settings_notify_combo", mode)


def _toggle_clear_pending_on_cancel(self, checked: bool = False):
    enabled = (
        bool(checked)
        if isinstance(checked, bool)
        else bool(
            getattr(self, "_act_clear_pending", None)
            and self._act_clear_pending.isChecked()
        )
    )
    self.settings["clear_pending_on_cancel"] = enabled
    save_settings(self.settings)


def _toggle_save_chat_histories(self, checked: bool = False):
    enabled = (
        bool(checked)
        if isinstance(checked, bool)
        else bool(
            getattr(self, "_act_save_chat", None) and self._act_save_chat.isChecked()
        )
    )
    self.settings["save_chat_histories"] = enabled
    if not enabled:
        self.settings["chat_histories"] = {}
    save_settings(self.settings)
    # 디스크 저장 ON 시 프라이버시 안내 (설정 파일 평문)
    if enabled:
        try:
            from ..widgets import ToastWidget

            ToastWidget(
                tm.get("msg_chat_history_disk_warning"),
                toast_type="warning",
                duration=4500,
            ).show_toast(self)
        except Exception:
            pass


def _change_language(self, lang_code):
    """언어 변경 및 재시작 안내"""
    current = self.settings.get("language", "auto")
    if current == lang_code:
        return

    self.settings["language"] = lang_code
    save_settings(self.settings)

    # 메뉴 상태 업데이트 (체크 표시)
    # 메뉴 상태 업데이트 (체크 표시)
    for action in self.lang_menu.actions():
        if action.isSeparator():
            continue
        action.setChecked(action.data() == lang_code)
    from ..tabs_settings.page import sync_settings_combo

    sync_settings_combo(self, "_settings_language_combo", lang_code)

    # 재시작 안내
    QMessageBox.information(
        self, tm.get("restart_required"), tm.get("restart_required_msg")
    )


def _update_recent_menu_bar(self):
    """최근 파일 메뉴 업데이트"""
    self.recent_menu_bar.clear()
    recent = self.settings.get("recent_files", [])
    if not recent:
        action = self.recent_menu_bar.addAction(tm.get("no_recent_files"))
        action.setEnabled(False)
    else:
        for path in recent[:10]:
            if os.path.exists(path):
                action = self.recent_menu_bar.addAction(os.path.basename(path))
                action.triggered.connect(
                    lambda checked, p=path: self._update_preview(p)
                )


def _show_shortcuts(self):
    """단축키 안내 대화상자"""
    shortcuts_text = f"""{APP_NAME} v{VERSION} - {tm.get("shortcuts")}

{tm.get("shortcut_open")}
{tm.get("shortcut_tool_finder")}
{tm.get("shortcut_undo_redo")}
{tm.get("shortcut_exit")}
{tm.get("shortcut_theme")}
{tm.get("shortcut_preview_search")}
{tm.get("shortcut_page_keys")}
{tm.get("shortcut_zoom")}
{tm.get("shortcut_focus")}
{tm.get("shortcut_tabs")}
{tm.get("shortcut_help")}"""
    QMessageBox.information(self, tm.get("shortcuts"), shortcuts_text)


def _show_about(self):
    """정보 대화상자"""
    about_text = f"""{APP_NAME} v{VERSION}

{tm.get("about_desc")}

© 2025-2026"""
    QMessageBox.about(self, f"{APP_NAME} {tm.get('about')}", about_text)


def _show_help(self):
    QMessageBox.information(
        self,
        tm.get("help_title"),
        f"""{APP_NAME} v{VERSION}

{tm.get("help_intro")}

{tm.get("help_features")}""",
    )
