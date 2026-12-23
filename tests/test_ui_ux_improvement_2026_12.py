"""2026-12-23 UI/UX 개선 회귀 (docs/ui-ux-improvement-plan-2026-12-23.md).

전체 창 검사는 Fluent 전역 객체가 다른 테스트에 섞이지 않도록 별도 프로세스에서 한다.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from _deps import require_pymupdf, require_pyside6

ROOT = Path(__file__).resolve().parents[1]
EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff\ufe0f]")


def _run(script: str, lang: str = "ko") -> None:
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        env={
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            # 글꼴이 없으면 대체 글꼴 폭으로 계산되어 배치 검사가 실제 화면과 달라진다.
            "QT_QPA_FONTDIR": str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"),
            "PYTHONIOENCODING": "utf-8",
            "UI_TEST_LANG": lang,
        },
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "ALL OK" in result.stdout


_SETUP = r"""
import os, sys, tempfile
import fitz
from PySide6.QtCore import QEvent, QEventLoop, QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QKeyEvent, QWheelEvent
from PySide6.QtWidgets import QApplication
tmp = tempfile.mkdtemp(prefix="uiux-")
tempfile.tempdir = tmp
def make(name, pages=5, color=None):
    path = os.path.join(tmp, name)
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page()
        if color:
            page.draw_rect(page.rect, color=color, fill=color)
        page.insert_text((60, 90), f"{name} {i + 1}")
    doc.save(path); doc.close()
    return path
def pump(ms=120):
    loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()
def wheel(target, dy, mods=Qt.KeyboardModifier.NoModifier):
    event = QWheelEvent(QPointF(20, 20), QPointF(20, 20), QPoint(), QPoint(0, dy),
        Qt.MouseButton.NoButton, mods, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(target, event)
def key(target, k):
    QApplication.sendEvent(target, QKeyEvent(QEvent.Type.KeyPress, k, Qt.KeyboardModifier.NoModifier))
app = QApplication([])
from PySide6.QtGui import QFont
app.setFont(QFont("Malgun Gothic", 9))
from src.core.i18n import tm
tm.active_lang_code = os.environ["UI_TEST_LANG"]
"""


@pytest.mark.parametrize("lang", ["ko", "en"])
def test_window_flows(lang):
    require_pyside6()
    require_pymupdf()
    _run(
        _SETUP
        + r"""
from src.core._settings_impl.defaults import default_settings
from src.ui import main_window as wm
from src.ui.fluent_theme import setup_app_theme
wm.load_settings = default_settings
wm.save_settings = lambda settings: None
wm.PDFMasterApp._initialize_updates = lambda self: None
setup_app_theme(app)
a, b = make("a.pdf"), make("b.pdf")
w = wm.PDFMasterApp(); w.resize(1200, 850); w.show(); pump()
norm = lambda p: os.path.normcase(os.path.abspath(p or ""))

# 문서가 없으면 안내, 검색 패널은 접힘
view = w.preview_image
assert view.empty_state.isVisible() and not view.pdf_view.isVisible()
assert not w.progress_bar.isVisible()

# 새 문서를 열면 자동으로 채운 칸이 따라간다
sections = {s.title(): s for s in w._tool_sections}
from src.core.i18n import tm
split = sections[tm.get("grp_split_page")]
from src.ui.tool_sections import reveal_widget
reveal_widget(split); w._update_preview(a); pump()
assert view.pdf_view.isVisible() and not view.side_tabs.isVisible()
from src.ui.widgets import FileSelectorWidget
sel = split.findChildren(FileSelectorWidget)[0]
assert norm(sel.get_path()) == norm(a)
w._update_preview(b); pump()
assert norm(sel.get_path()) == norm(b)

# 하나만 펼치기
rotate = sections[tm.get("grp_rotate_page")]
rotate.set_open(True); pump()
assert rotate.is_open() and not split.is_open()

# 비교: 둘째 파일을 골라도 첫째 칸은 그대로
reveal_widget(sections[tm.get("grp_compare")]); pump()
assert norm(w.sel_compare1.get_path()) == norm(b)
w.sel_compare2.set_path(a); w.sel_compare2.pathChanged.emit(a); w._update_preview(a); pump()
assert norm(w.sel_compare1.get_path()) == norm(b)
assert norm(w.sel_compare2.get_path()) == norm(a)

# 도구 찾기: 이름, 비슷한 말, 못 찾음
assert w.tool_finder.matches(tm.get("grp_redact"))[0] is sections[tm.get("grp_redact")]
assert sections[tm.get("grp_extract_text")] in w.tool_finder.matches("ocr")
assert w.tool_finder.matches("zzzz") == []
w._open_found_tool(sections[tm.get("grp_redact")]); pump()
assert sections[tm.get("grp_redact")].isVisible()

# 기본 창 크기에서 어떤 도구도 옆으로 넘치지 않는다
from PySide6.QtWidgets import QScrollArea
for section in w._tool_sections:
    reveal_widget(section); pump(20)
    area = section
    while not isinstance(area, QScrollArea): area = area.parentWidget()
    assert area.horizontalScrollBar().maximum() == 0, section.title()

# 입력칸 위에서 휠을 굴리면 값은 그대로, 화면만 움직인다
reveal_widget(sections[tm.get("grp_insert_textbox")]); pump()
area = w.spn_tb_page
while not isinstance(area, QScrollArea): area = area.parentWidget()
bar = area.verticalScrollBar(); bar.setValue(0)
assert bar.maximum() > 0
# 부모로 넘어가는 동작은 창을 거친 입력에서만 일어나므로 QTest를 쓴다
from PySide6.QtTest import QTest
value = w.spn_tb_page.value(); area.ensureWidgetVisible(w.spn_tb_page); pump(); before = bar.value()
spot = QPointF(w.spn_tb_page.mapTo(w, w.spn_tb_page.rect().center()))
QTest.wheelEvent(w.windowHandle(), spot, QPoint(0, -120)); pump(300)
assert bar.value() > before and w.spn_tb_page.value() == value

# Ctrl+O는 메뉴에만 등록
keys = [s.key().toString() for s in w._app_shortcuts]
assert "Ctrl+O" not in keys and "Ctrl+Q" not in keys and "Ctrl+K" in keys

# 텍스트 파일 추가
txt = os.path.join(tmp, "a.txt"); open(txt, "w").write("x")
w.txt_pdf_list.add_file(txt)
assert w.txt_pdf_list.count() == 1

# 되돌리기 버튼
assert not w.btn_undo.isEnabled()
w.undo_manager.push("rotate", "R", {}, {}, lambda s: None, lambda s: None)
assert w.btn_undo.isEnabled() and "R" in w.btn_undo.toolTip()
w.set_ui_busy(True); assert not w.btn_undo.isEnabled()
w.set_ui_busy(False); assert w.btn_undo.isEnabled() and not w.btn_redo.isEnabled()

# 양식 칸은 다른 문서로 바꾸면 비운다
w._on_form_pdf_changed(a); w._form_field_data = {"n": "v"}
w._on_form_pdf_changed(a); assert w._form_field_data
w._on_form_pdf_changed(b); assert not w._form_field_data

# 순서 바꾸기
w.tabs.setCurrentIndex(3); pump(500)
order = lambda: [w.reorder_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(w.reorder_list.count())]
assert order() == [0, 1, 2, 3, 4]
assert all(not w.reorder_list.item(i).icon().isNull() for i in range(5))
w.reorder_list.setCurrentRow(0); w._move_reorder_page(-1); assert order()[0] == 0
w._move_reorder_page(1); assert order() == [1, 0, 2, 3, 4]
w._show_reorder_page_in_preview(w.reorder_list.item(4)); pump()
assert view.page_label.text() == "5 / 5"
print("ALL OK"); sys.stdout.flush(); os._exit(0)
""",
        lang,
    )


def test_preview_navigation_and_page_geometry():
    require_pyside6()
    require_pymupdf()
    _run(
        _SETUP
        + r"""
from PySide6.QtPdf import QPdfDocument
from src.ui.zoomable_preview import ZoomablePreviewWidget
path = make("red.pdf", 4, (1, 0, 0))
v = ZoomablePreviewWidget(); v.resize(700, 700); v.show()
doc = QPdfDocument(v); doc.load(path); v.set_document(doc, path); pump(400)
vp = v.pdf_view.viewport()

# 계산한 쪽 위치가 실제로 그려진 위치와 같아야 드래그한 영역이 정확하다
def painted():
    img = v.pdf_view.grab().toImage(); xs, ys = [], []
    for y in range(0, img.height(), 2):
        for x in range(0, img.width(), 2):
            c = img.pixelColor(x, y)
            if c.red() > 220 and c.green() < 60: xs.append(x); ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)
for zoom in (None, 0.4):
    if zoom: v._set_custom_zoom(zoom)
    pump(400)
    r = v._page_display_rect_in_view()
    for got, want in zip(painted(), (r.left(), r.top(), r.right(), r.bottom())):
        assert abs(got - want) <= 4, (zoom, painted(), r)
v._on_fit_view(); pump()
assert v.pdf_view.verticalScrollBar().maximum() == 0

wheel(vp, -120); assert v.page_label.text() == "2 / 4"
wheel(vp, -60); assert v.page_label.text() == "2 / 4"
wheel(vp, -60); assert v.page_label.text() == "3 / 4"
wheel(vp, 120); assert v.page_label.text() == "2 / 4"
key(v.pdf_view, Qt.Key.Key_End); assert v.page_label.text() == "4 / 4"
key(v.pdf_view, Qt.Key.Key_PageUp); assert v.page_label.text() == "3 / 4"
key(v.pdf_view, Qt.Key.Key_Home); assert v.page_label.text() == "1 / 4"
v.page_input.setText("99"); v._on_page_input(); assert v.page_label.text() == "4 / 4"
v.page_input.setText("abc"); v._on_page_input(); assert v.page_input.text() == "4"
before = v._current_zoom_factor()
wheel(vp, 120, Qt.KeyboardModifier.ControlModifier)
assert before < v._current_zoom_factor() < before * 1.2 and v.page_label.text() == "4 / 4"
v._on_fit_view(); v.set_region_select_mode(True)
wheel(vp, 120); assert v.page_label.text() == "4 / 4"
print("ALL OK"); sys.stdout.flush(); os._exit(0)
"""
    )


def test_catalogs_have_no_emoji_icons():
    from src.core.i18n_catalogs import TRANSLATIONS

    found = [
        (lang, key)
        for lang, catalog in TRANSLATIONS.items()
        for key, value in catalog.items()
        if isinstance(value, str) and EMOJI.search(value)
    ]
    assert not found


def test_tool_search_aliases_point_to_real_names():
    from src.core.i18n_catalogs import TRANSLATIONS

    for catalog in TRANSLATIONS.values():
        for line in catalog["tool_search_aliases"].splitlines():
            assert line.partition(":")[0] in catalog
