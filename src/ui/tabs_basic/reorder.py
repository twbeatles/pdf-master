import logging
import os

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import tm
from ...core.optional_deps import fitz
from ...core.path_utils import normalize_path_key
from ..fluent_widgets import PrimaryButton, PushButton
from ..tab_shell import add_tab
from ..widgets import FileSelectorWidget

logger = logging.getLogger(__name__)

THUMB_WIDTH = 54
THUMB_HEIGHT = 72
_THUMB_BATCH = 4
_THUMB_MAX_PAGES = 300


def setup_reorder_tab(self):
    tab = QWidget()
    layout = QVBoxLayout(tab)

    guide = QLabel(tm.get("guide_reorder"))
    guide.setObjectName("desc")
    layout.addWidget(guide)

    step1 = QLabel(tm.get("step_reorder_1"))
    step1.setObjectName("stepLabel")
    layout.addWidget(step1)

    self.sel_reorder = FileSelectorWidget()
    self.sel_reorder.pathChanged.connect(self._load_pages_for_reorder)
    layout.addWidget(self.sel_reorder)
    self.sel_reorder.pathChanged.connect(self._update_preview)

    step2 = QLabel(tm.get("step_reorder_2"))
    step2.setObjectName("stepLabel")
    layout.addWidget(step2)

    self.reorder_list = QListWidget()
    self.reorder_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
    self.reorder_list.setMinimumHeight(150)
    self.reorder_list.setToolTip(tm.get("tooltip_reorder_list"))
    self.reorder_list.setIconSize(QSize(THUMB_WIDTH, THUMB_HEIGHT))
    self.reorder_list.itemClicked.connect(self._show_reorder_page_in_preview)
    layout.addWidget(self.reorder_list, 1)

    btn_box = QHBoxLayout()
    for label_key, tip_key, step in (
        ("btn_move_up", "tooltip_move_up", -1),
        ("btn_move_down", "tooltip_move_down", 1),
    ):
        b_move = PushButton(tm.get(label_key))
        b_move.setObjectName("secondaryBtn")
        b_move.setToolTip(tm.get(tip_key))
        b_move.clicked.connect(
            lambda _checked=False, offset=step: self._move_reorder_page(offset)
        )
        btn_box.addWidget(b_move)
    b_reverse = PushButton(tm.get("btn_reverse_order"))
    b_reverse.setObjectName("secondaryBtn")
    b_reverse.clicked.connect(self._reverse_pages)
    btn_box.addWidget(b_reverse)
    btn_box.addStretch()
    layout.addLayout(btn_box)

    b_run = PrimaryButton(tm.get("btn_save_order"))
    b_run.setObjectName("actionBtn")
    b_run.clicked.connect(self.action_reorder)
    layout.addWidget(b_run)

    add_tab(self.tabs, tab, tm.get("tab_reorder"), icon="SCROLL")


def _load_pages_for_reorder(self, path):
    """페이지 목록 로드"""
    self._reorder_thumb_token = None
    self.reorder_list.clear()
    if not path or not os.path.exists(path):
        return
    doc = None
    try:
        doc = fitz.open(path)
        for i in range(len(doc)):
            item = QListWidgetItem(tm.get("msg_page_num", i + 1))
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.reorder_list.addItem(item)
        _start_reorder_thumbnails(self, path)
    except Exception as e:
        QMessageBox.warning(
            self, tm.get("error"), tm.get("msg_page_load_failed", str(e))
        )
    finally:
        if doc:
            doc.close()


def _start_reorder_thumbnails(self, path: str) -> None:
    """쪽 그림을 조금씩 그려 넣는다. 화면이 멈추지 않도록 몇 쪽씩 나눠 처리한다."""
    items = {
        self.reorder_list.item(row).data(
            Qt.ItemDataRole.UserRole
        ): self.reorder_list.item(row)
        for row in range(min(self.reorder_list.count(), _THUMB_MAX_PAGES))
    }
    token = object()
    self._reorder_thumb_token = token
    pending = sorted(items)

    def render_batch() -> None:
        # 파일이나 목록이 바뀌었으면 이전 작업은 버린다.
        if self._reorder_thumb_token is not token or not pending:
            return
        batch = pending[:_THUMB_BATCH]
        del pending[:_THUMB_BATCH]
        try:
            # 저장 작업을 막지 않도록 묶음마다 열고 바로 닫는다.
            doc = fitz.open(path)
            try:
                for index in batch:
                    items[index].setIcon(_page_icon(doc[index]))
            finally:
                doc.close()
        except Exception:
            logger.debug("Reorder thumbnail skipped for %s", path, exc_info=True)
            return
        QTimer.singleShot(0, render_batch)

    QTimer.singleShot(0, render_batch)


def _page_icon(page) -> QIcon:
    scale = min(THUMB_WIDTH / page.rect.width, THUMB_HEIGHT / page.rect.height) * 2
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    image = QImage(
        pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888
    )
    icon = QIcon()
    pixmap = QPixmap.fromImage(image.copy())
    # 흰 쪽이 흰 목록에 묻히지 않게 테두리를 그린다.
    painter = QPainter(pixmap)
    painter.setPen(QPen(QColor("#94a3b8"), 2))
    painter.drawRect(pixmap.rect().adjusted(1, 1, -1, -1))
    painter.end()
    # 고른 항목에서도 쪽 그림이 파랗게 물들지 않게 같은 그림을 쓴다.
    for mode in (QIcon.Mode.Normal, QIcon.Mode.Selected):
        icon.addPixmap(pixmap, mode)
    return icon


def _show_reorder_page_in_preview(self, item) -> None:
    """목록에서 누른 쪽을 미리보기에 크게 보여 준다."""
    path = normalize_path_key(self.sel_reorder.get_path() or "")
    if path and path == normalize_path_key(
        getattr(self, "_current_preview_path", "") or ""
    ):
        self.preview_image.go_to_page(
            int(item.data(Qt.ItemDataRole.UserRole)), emit_signal=True
        )


def _move_reorder_page(self, offset: int) -> None:
    row = self.reorder_list.currentRow()
    target = row + offset
    if row < 0 or not 0 <= target < self.reorder_list.count():
        return
    self.reorder_list.insertItem(target, self.reorder_list.takeItem(row))
    self.reorder_list.setCurrentRow(target)


def _reverse_pages(self):
    """페이지 역순 정렬"""
    items = []
    while self.reorder_list.count() > 0:
        items.append(self.reorder_list.takeItem(0))
    for item in reversed(items):
        self.reorder_list.addItem(item)


def action_reorder(self):
    path = self.sel_reorder.get_path()
    if not path or self.reorder_list.count() == 0:
        return QMessageBox.warning(
            self, tm.get("info"), tm.get("msg_select_pdf_and_check_pages")
        )
    page_order = [
        self.reorder_list.item(i).data(Qt.ItemDataRole.UserRole)
        for i in range(self.reorder_list.count())
    ]
    s, _ = self._choose_save_file(tm.get("save"), "reordered.pdf", "PDF (*.pdf)")
    if s:
        self.run_worker("reorder", file_path=path, output_path=s, page_order=page_order)
