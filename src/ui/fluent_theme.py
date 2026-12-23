"""PySide6-Fluent-Widgets optional bridge (srtgo ktrain/gui/theme.py 계승).

- 하드 의존성 없음: qfluentwidgets/darkdetect 미설치면 전 함수 no-op.
- PySide6 바인딩 유지(§1.1). PySide6 변형과 혼합 금지 — import명은 qfluentwidgets.
- Mica 강제 off, 라이트는 플랫폼 기본, 다크만 최소 보정.
"""

from __future__ import annotations

import logging
import sys

logger = logging.getLogger(__name__)

# 밝은 테마의 버튼은 흰 글자를 쓰므로 4.5:1을 넘는 더 진한 파랑이 필요하다.
ACCENT_DARK = "#4f8cff"
ACCENT_LIGHT = "#2563eb"

_THEME_WATCHER_STARTED = False
_LAST_SYSTEM_THEME: str | None = None
_SYSTEM_THEME_CALLBACKS: list = []


def register_system_theme_callback(callback) -> bool:
    """Register a no-arg callable run when the OS theme changes (auto follow).

    Bound methods are held weakly so closed windows never block collection.
    Returns True when the callback was accepted.
    """
    try:
        import weakref

        if getattr(callback, "__self__", None) is not None:
            ref = weakref.WeakMethod(callback)
        else:
            ref = weakref.ref(callback)
    except TypeError:
        _SYSTEM_THEME_CALLBACKS.append(lambda: callback())
        return True
    _SYSTEM_THEME_CALLBACKS.append(ref)
    return True


def _notify_system_theme_changed() -> None:
    for ref in list(_SYSTEM_THEME_CALLBACKS):
        try:
            callback = ref()
        except Exception:
            callback = None
        if callback is None:
            try:
                _SYSTEM_THEME_CALLBACKS.remove(ref)
            except ValueError:
                pass
            continue
        try:
            callback()
        except Exception:
            logger.debug("System theme callback failed", exc_info=True)


_SETTINGS_THEME_PROVIDER = None


def set_settings_theme_provider(provider) -> None:
    """Provide the user's theme choice ("dark"/"light"/"auto") to the watcher.

    Lets the OS watcher enforce an explicit choice at the Fluent layer
    instead of blindly following the OS. The provider runs on the app thread;
    keep it cheap — failures fall back to "auto".
    """
    global _SETTINGS_THEME_PROVIDER
    _SETTINGS_THEME_PROVIDER = provider


def _resolve_settings_mode() -> str:
    provider = _SETTINGS_THEME_PROVIDER
    if provider is None:
        return "auto"
    try:
        mode = provider()
    except Exception:
        return "auto"
    return mode if mode in ("dark", "light", "auto") else "auto"


def _poll_system_theme() -> None:
    """Watcher entry: track the OS theme; auto mode follows it, while an
    explicit user choice is re-enforced at the Fluent layer instead."""
    global _LAST_SYSTEM_THEME
    try:
        import darkdetect

        current = darkdetect.theme()
    except Exception:
        return
    if current == _LAST_SYSTEM_THEME:
        return
    _LAST_SYSTEM_THEME = current
    mode = _resolve_settings_mode()
    if mode == "auto":
        sync_system_theme()
        _notify_system_theme_changed()
    else:
        sync_fluent_theme(mode)


def _installed_dist_names() -> set:
    try:
        from importlib import metadata as _md

        return {str(d.metadata["Name"]) for d in _md.distributions()}
    except Exception:
        return set()


def is_fluent_available() -> bool:
    """qfluentwidgets import 가능 + PySide6 백엔드 확인 (§1.1 혼합 금지)."""
    try:
        # PyInstaller onefile does not expose all distribution metadata to
        # importlib.metadata. The build spec validates the installed variant;
        # at runtime the actual QWidget binding is the decisive check.
        if not getattr(sys, "frozen", False):
            dists = _installed_dist_names()
            if "PySide6-Fluent-Widgets" not in dists:
                return False
        # 혼합 설치 잔재 방어: 실제 위젯 베이스가 PySide6인지 확인
        from PySide6.QtWidgets import QWidget as _QtWidget
        from qfluentwidgets import NavigationInterface as _Nav
        from qfluentwidgets import Pivot as _Pivot
        from qfluentwidgets import PushButton as _Btn

        return all(issubclass(c, _QtWidget) for c in (_Nav, _Pivot, _Btn))
    except Exception:
        logger.warning("Fluent binding validation failed", exc_info=True)
        return False


def setup_app_theme(app: object) -> bool:
    """QApplication 생성 직후 호출. Fluent 없으면 False."""
    if not is_fluent_available():
        return False
    try:
        from qfluentwidgets import Theme, setTheme, setThemeColor

        setTheme(Theme.AUTO)
        try:
            setThemeColor(ACCENT_DARK)
        except Exception:
            logger.debug("Fluent setThemeColor skipped", exc_info=True)
        sync_system_theme()
        _install_theme_watcher(app)
        return True
    except Exception:
        logger.debug("Fluent setup_app_theme skipped", exc_info=True)
        return False


def sync_system_theme() -> None:
    try:
        from qfluentwidgets import Theme, setTheme
    except Exception:
        return
    try:
        import darkdetect

        system = darkdetect.theme()
    except Exception:
        return
    try:
        if system == "Dark":
            setTheme(Theme.DARK)
        elif system == "Light":
            setTheme(Theme.LIGHT)
    except Exception:
        logger.debug("Fluent sync_system_theme failed", exc_info=True)


def sync_fluent_theme(mode: str) -> bool:
    """settings theme('dark'/'light'/'auto') → Fluent 반영. 수동 전환 브리지."""
    if not is_fluent_available():
        return False
    try:
        from qfluentwidgets import Theme, setTheme, setThemeColor

        mapping = {"dark": Theme.DARK, "light": Theme.LIGHT, "auto": Theme.AUTO}
        setTheme(mapping.get(mode, Theme.AUTO))
        setThemeColor(ACCENT_DARK if resolve_is_dark(mode) else ACCENT_LIGHT)
        return True
    except Exception:
        logger.debug("Fluent sync_fluent_theme failed", exc_info=True)
        return False


def configure_fluent_window(window: object) -> None:
    if not is_fluent_available():
        return
    set_mica = getattr(window, "setMicaEffectEnabled", None)
    if callable(set_mica):
        try:
            set_mica(False)
        except Exception:
            logger.debug("Fluent Mica disable skipped", exc_info=True)


def apply_native_widget_style(root: object) -> None:
    """다크에서 네이티브 Qt 위젯 최소 보정. Fluent 없으면 no-op."""
    if not is_fluent_available():
        return
    try:
        from qfluentwidgets import isDarkTheme

        if not isDarkTheme():
            return
        set_ss = getattr(root, "setStyleSheet", None)
        cur = getattr(root, "styleSheet", lambda: "")()
        if callable(set_ss):
            set_ss(
                cur
                + """
                QCheckBox, QLabel, QSpinBox, QDoubleSpinBox, QListWidget, QListWidget::item {
                    color: #E8E8E8;
                    background-color: transparent;
                }
                QSpinBox, QDoubleSpinBox, QListWidget {
                    background-color: #2B2B2B;
                    border: 1px solid #3E3E3E;
                    border-radius: 4px;
                    padding: 2px 4px;
                }
                QListWidget::item:selected { background-color: #3A3A3A; }
                QTableWidget { color: #E8E8E8; background-color: #2B2B2B; gridline-color: #3E3E3E; }
                QHeaderView::section { color: #E8E8E8; background-color: #333333; }
                """
            )
    except Exception:
        logger.debug("Fluent apply_native_widget_style failed", exc_info=True)


def _install_theme_watcher(app: object) -> None:
    global _THEME_WATCHER_STARTED, _LAST_SYSTEM_THEME
    if _THEME_WATCHER_STARTED:
        return
    try:
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QGuiApplication

        try:
            import darkdetect

            _LAST_SYSTEM_THEME = darkdetect.theme()
        except Exception:
            _LAST_SYSTEM_THEME = None
        hints = QGuiApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(
                lambda _s: QTimer.singleShot(0, _poll_system_theme)
            )
        timer = QTimer(app)  # type: ignore[arg-type]
        timer.timeout.connect(_poll_system_theme)
        timer.start(3000)
        _THEME_WATCHER_STARTED = True
    except Exception:
        logger.debug("Fluent theme watcher install failed", exc_info=True)


def resolve_is_dark(theme: str) -> bool:
    """settings theme 값 → 실제 다크 여부. 'auto'는 OS 설정을 따른다."""
    if theme == "light":
        return False
    if theme == "dark":
        return True
    try:
        import darkdetect

        return darkdetect.theme() == "Dark"
    except Exception:
        logger.debug("darkdetect unavailable; defaulting to dark", exc_info=True)
        return True
