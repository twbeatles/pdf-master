"""Scoped native-widget stylesheets for Fluent-active mode (P4a).

전역 레거시 QSS(DARK/LIGHT_STYLESHEET)는 타입 셀렉터가 Fluent 위젯
(Qt 서브클래스 + 내부 Qt 자식)까지 관통해 외관을 깨고, 누적 시
`app.setStyleSheet`에서 네이티브 크래시를 유발한다.
Fluent 활성 시에는 이 스코프드 시트만 적용한다:

- 허용: ID 셀렉터(#objectName), Fluent가 서브클래싱하지 않는 네이티브
  컨테이너(QTabWidget/QGroupBox/QListWidget/QSplitter/QProgressBar/
  QMenuBar/QMenu/QToolTip/QScrollBar/QSlider/QScrollArea/QDialog),
  QComboBox 계열(Fluent ComboBox는 QComboBox 서브클래스가 아님).
- 금지: QWidget/QMainWindow/QPushButton/QLineEdit/QSpinBox/QCheckBox/
  QTextEdit/QLabel 베이스 및 QSpinBox 서브컨트롤 (Fluent와 충돌).

DARK/LIGHT_STYLESHEET 문자열은 폴백 경로·계약 테스트용으로 유지한다.
"""

from __future__ import annotations

from string import Template

# 색은 의미가 있을 때만 쓴다: accent=실행·현재 위치, danger=되돌리기 어려운 작업.
# 본문/보조 글자는 놓이는 배경에서 4.5:1 이상이 되도록 고른 값이다.
_DARK_TOKENS = {
    "window": "#0a0e14",
    "surface": "#141922",
    "field": "#0f1318",
    "raised": "#1c2432",
    "border": "#2d3748",
    "text": "#f0f4f8",
    "muted": "#94a3b8",
    "disabled": "#5b6b7f",
    "accent": "#4f8cff",
    "accent_text": "#7fb3ff",
    "selected": "#24406f",
    "selected_text": "#ffffff",
    "scroll": "#3d4a5f",
    "scroll_hover": "#566580",
    "danger_text": "#ff8a8a",
}
_LIGHT_TOKENS = {
    "window": "#f8fafc",
    "surface": "#ffffff",
    "field": "#ffffff",
    "raised": "#f1f5f9",
    "border": "#e2e8f0",
    "text": "#1e293b",
    "muted": "#64748b",
    "disabled": "#94a3b8",
    "accent": "#2563eb",
    "accent_text": "#2563eb",
    "selected": "#dbe7ff",
    "selected_text": "#1e293b",
    "scroll": "#cbd5e1",
    "scroll_hover": "#94a3b8",
    "danger_text": "#b91c1c",
}

_SHEET = Template("""
/* Scroll contents auto-fill from the OS palette unless explicitly scoped. */
QWidget#advancedPage, QWidget#advancedContent, QWidget#toolPage {
    background-color: $window;
    color: $text;
}
QMainWindow#appWindow, QWidget#appCentral, QWidget#appSide {
    background-color: $window;
    color: $text;
}
QDialog {
    background-color: $surface;
    color: $text;
}
QTabWidget::pane {
    border: none;
    border-top: 1px solid $border;
    background: transparent;
}
QTabBar::tab {
    background: transparent;
    color: $muted;
    padding: 8px 14px;
    font-weight: 600;
    border: none;
    border-bottom: 2px solid transparent;
}
QTabBar::tab:selected {
    color: $text;
    border-bottom: 2px solid $accent;
}
QTabBar::tab:hover:!selected {
    color: $text;
    background: $raised;
}
QGroupBox {
    border: 1px solid $border;
    border-radius: 8px;
    margin-top: 0px;
    padding: 30px 12px 12px 12px;
    font-weight: 600;
    font-size: 13px;
    color: $text;
    background: $surface;
}
QGroupBox::title {
    subcontrol-origin: border;
    subcontrol-position: top left;
    padding: 10px 12px 0px 12px;
    background: transparent;
    color: $text;
}
/* Preview panel: no title, the document starts right away. */
QGroupBox#previewPanel {
    padding: 0px;
}
/* One-open-at-a-time tool list (tool_sections.py). */
QFrame#toolSection {
    background: $surface;
    border: 1px solid $border;
    border-radius: 8px;
}
QPushButton#toolSectionHeader {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    color: $text;
    font-size: 13px;
    font-weight: 600;
    text-align: left;
    padding: 10px 12px;
}
QPushButton#toolSectionHeader:hover {
    background: $raised;
}
QPushButton#toolSectionHeader:focus {
    border-color: $accent;
}
QGroupBox#toolSectionBody {
    border: none;
    background: transparent;
    padding: 0px 4px 4px 4px;
    font-weight: 400;
}
QListWidget {
    background-color: $field;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 4px;
    color: $text;
    outline: none;
}
QListWidget:focus {
    border-color: $accent;
}
QListWidget::item {
    padding: 6px 8px;
    border-radius: 6px;
    margin: 1px;
}
QListWidget::item:selected {
    background: $selected;
    color: $selected_text;
}
QListWidget::item:hover:!selected {
    background: $raised;
}
QComboBox {
    background-color: $field;
    border: 1px solid $border;
    border-radius: 6px;
    padding: 6px 10px;
    color: $text;
    selection-background-color: $accent;
}
QComboBox:focus {
    border: 1px solid $accent;
}
QComboBox::drop-down {
    border: none;
    width: 28px;
    background: transparent;
}
QComboBox QAbstractItemView {
    background-color: $surface;
    border: 1px solid $border;
    selection-background-color: $selected;
    selection-color: $selected_text;
    border-radius: 6px;
    padding: 4px;
}
QSplitter::handle {
    background: transparent;
    width: 6px;
}
QSplitter::handle:hover {
    background: $accent;
}
QProgressBar {
    border: none;
    border-radius: 6px;
    text-align: center;
    background: $border;
    color: $text;
    font-weight: 600;
    font-size: 11px;
}
QProgressBar::chunk {
    background: $accent;
    border-radius: 6px;
}
QMenuBar {
    background: $window;
    color: $text;
    padding: 2px 8px;
}
QMenuBar::item {
    padding: 6px 12px;
    background: transparent;
    color: $text;
    border-radius: 6px;
}
QMenuBar::item:selected {
    background: $raised;
    color: $text;
}
QMenu {
    background: $surface;
    color: $text;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 4px;
}
QMenu::item {
    padding: 8px 24px;
    color: $text;
    border-radius: 6px;
    margin: 1px 2px;
}
QMenu::item:selected {
    background: $selected;
    color: $selected_text;
}
QMenu::item:disabled {
    background: transparent;
    color: $muted;
}
QMenu::separator {
    height: 1px;
    background: $border;
    margin: 4px 12px;
}
QToolTip {
    background: $raised;
    color: $text;
    border: 1px solid $border;
    padding: 6px 10px;
    font-size: 12px;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: $scroll;
    border-radius: 3px;
    min-height: 40px;
}
QScrollBar::handle:vertical:hover {
    background: $scroll_hover;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: $scroll;
    border-radius: 3px;
    min-width: 40px;
}
QScrollBar::handle:horizontal:hover {
    background: $scroll_hover;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}
QSlider::groove:horizontal {
    border: none;
    height: 6px;
    background: $border;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: $accent;
    border: none;
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
}
QSlider::sub-page:horizontal {
    background: $accent;
    border-radius: 3px;
}
QFrame#statusFrame {
    background: transparent;
    border: none;
    border-top: 1px solid $border;
}
/* Inputs that remain plain Qt QLineEdit. */
QLineEdit#previewSearchEdit, QLineEdit#toolFinder, QLineEdit#pageInput {
    background-color: $field;
    border: 1px solid $border;
    border-radius: 6px;
    padding: 5px 8px;
    color: $text;
    selection-background-color: $accent;
}
QLineEdit#pageInput {
    padding: 4px 4px;
}
QLineEdit#previewSearchEdit:focus, QLineEdit#toolFinder:focus, QLineEdit#pageInput:focus {
    border: 1px solid $accent;
}
QLineEdit#pageInput:disabled {
    color: $disabled;
}
/* Role buttons that remain Qt (Destructive + toolbars) */
QPushButton#dangerBtn {
    background: #dc2626;
    color: white;
    border: 1px solid #dc2626;
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: 600;
}
QPushButton#dangerBtn:hover {
    background: #b91c1c;
}
QPushButton#dangerBtn:focus {
    border-color: $text;
}
QPushButton#warningBtn {
    background: #d97706;
    color: #1a1a2e;
    border: 1px solid #d97706;
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: 600;
}
QPushButton#warningBtn:hover {
    background: #f59e0b;
}
QPushButton#warningBtn:focus {
    border-color: $text;
}
QPushButton#toolbarBtn, QPushButton#toolbarIconBtn, QPushButton#toolbarSecondaryBtn {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    color: $text;
    min-height: 28px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#toolbarBtn {
    padding: 1px 10px;
}
QPushButton#toolbarIconBtn {
    padding: 0px;
    min-width: 32px;
    max-width: 32px;
    max-height: 32px;
}
QPushButton#toolbarSecondaryBtn {
    border-color: $border;
    padding: 1px 10px;
}
QPushButton#toolbarSecondaryBtn[iconOnly="true"] {
    border-color: transparent;
    padding: 1px 6px;
}
QPushButton#toolbarBtn:hover, QPushButton#toolbarIconBtn:hover, QPushButton#toolbarSecondaryBtn:hover {
    background: $raised;
}
QPushButton#toolbarIconBtn:checked {
    background: $selected;
    color: $selected_text;
}
QPushButton#toolbarBtn:focus, QPushButton#toolbarIconBtn:focus, QPushButton#toolbarSecondaryBtn:focus {
    border-color: $accent;
}
QPushButton#toolbarBtn:disabled, QPushButton#toolbarIconBtn:disabled, QPushButton#toolbarSecondaryBtn:disabled {
    color: $disabled;
    background: transparent;
}
QPushButton#accentBtn {
    background: $accent;
    color: white;
    border: 1px solid $accent;
    border-radius: 6px;
    font-weight: 600;
    padding: 7px 16px;
}
QPushButton#accentBtn:focus {
    border-color: $text;
}
QPushButton#secondaryBtn {
    background: $surface;
    border: 1px solid $border;
    color: $text;
    border-radius: 6px;
    min-height: 22px;
    padding: 6px 12px;
    font-weight: 600;
}
QPushButton#secondaryBtn:hover {
    background: $raised;
}
QPushButton#secondaryBtn:focus {
    border-color: $accent;
}
QPushButton#secondaryBtn:disabled {
    color: $disabled;
}
QPushButton#secondaryBtn::menu-indicator {
    image: none;
    width: 0px;
}
QLabel#desc {
    color: $muted;
    font-size: 12px;
    font-weight: 400;
}
QLabel#stepLabel {
    color: $text;
    font-size: 13px;
    font-weight: 600;
}
QLabel#previewFileName {
    color: $text;
    font-size: 13px;
    font-weight: 600;
}
QLabel#emptyTitle {
    color: $text;
    font-size: 15px;
    font-weight: 600;
}
""")

NATIVE_DARK_STYLESHEET = _SHEET.substitute(_DARK_TOKENS)
NATIVE_LIGHT_STYLESHEET = _SHEET.substitute(_LIGHT_TOKENS)

__all__ = ["NATIVE_DARK_STYLESHEET", "NATIVE_LIGHT_STYLESHEET"]
