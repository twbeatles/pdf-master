from __future__ import annotations

import logging

from PySide6.QtCore import QMargins, Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtPdf import QPdfBookmarkModel, QPdfDocument, QPdfSearchModel
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QTabWidget,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import tm
from ..fluent_widgets import PrimaryButton, set_fluent_icon
from .document_api import PreviewDocumentApiMixin
from .interaction_overlays import PreviewInteractionMixin
from .navigation import PreviewNavigationMixin
from .queue_overlay import QueueGhostOverlay
from .region_select import (
    RegionSelectOverlay,
)
from .search import PreviewSearchLineEdit
from .search_panel import PreviewSearchPanelMixin
from .text_placement import TextPlacementOverlay
from .theme_api import PreviewThemeMixin
from .zoom import PreviewZoomMixin

logger = logging.getLogger(__name__)


class ZoomablePreviewWidget(
    PreviewDocumentApiMixin,
    PreviewNavigationMixin,
    PreviewZoomMixin,
    PreviewSearchPanelMixin,
    PreviewThemeMixin,
    PreviewInteractionMixin,
    QWidget,
):
    zoomChanged = Signal(float)
    pageChanged = Signal(int)
    printRequested = Signal()
    pageSetupRequested = Signal()
    openRequested = Signal()
    searchVisibilityChanged = Signal(bool)
    # 1-based page, x0,y0,x1,y1 in PDF points
    regionSelected = Signal(int, float, float, float, float)
    regionSelectModeChanged = Signal(bool)
    # 이동 가능한 텍스트 배치 박스 (1-based page + PDF points)
    textPlacementMoved = Signal(int, float, float, float, float)
    textPlacementModeChanged = Signal(bool)
    textPlacementTextEdited = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._doc: QPdfDocument | None = None
        self._current_page = 0
        self._total_pages = 0
        self._navigation_enabled = False
        self._wheel_accumulator = 0
        self._search_panel_visible = True
        self._active_search_query = ""
        self._pending_restore_search_row: int | None = None
        self._region_select_mode = False
        self._region_overlay: RegionSelectOverlay | None = None
        self._text_placement_mode = False
        self._text_placement_overlay: TextPlacementOverlay | None = None
        self._queue_ghost_overlay: QueueGhostOverlay | None = None
        # PDF 포인트 기준 큐 고스트 (page_num 0-based, rect x0y0x1y1, text)
        self._queue_ghost_boxes: list[dict] = []
        # PDF 포인트 기준 현재 배치 사각형 (x0,y0,x1,y1)
        self._text_placement_pts: tuple[float, float, float, float] | None = None
        self._text_placement_text = ""
        self._text_placement_color = QColor(0, 0, 0)
        self._text_placement_fontsize = 14.0
        self._text_placement_align = 0
        self._text_placement_opacity = 1.0

        self._search_refresh_timer = QTimer(self)
        self._search_refresh_timer.setSingleShot(True)
        self._search_refresh_timer.timeout.connect(self._refresh_search_results)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.toolbar_widget = QWidget()
        toolbar = QHBoxLayout(self.toolbar_widget)
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(2)

        # 전역 QPushButton padding(12/24)과 fixed size 충돌을 피하기 위해
        # toolbarIconBtn / toolbarBtn / toolbarSecondaryBtn 을 사용한다.
        self.btn_zoom_out = QPushButton()
        self._set_icon_label(
            self.btn_zoom_out, "REMOVE", tm.get("tooltip_zoom_out"), fallback="-"
        )
        self.btn_zoom_out.setObjectName("toolbarIconBtn")
        self.btn_zoom_out.setToolTip(tm.get("tooltip_zoom_out"))
        self.btn_zoom_out.clicked.connect(self._on_zoom_out)
        toolbar.addWidget(self.btn_zoom_out)

        self.zoom_label = QLabel("100%")
        self.zoom_label.setMinimumWidth(40)
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        toolbar.addWidget(self.zoom_label)

        self.btn_zoom_in = QPushButton()
        self._set_icon_label(
            self.btn_zoom_in, "ADD", tm.get("tooltip_zoom_in"), fallback="+"
        )
        self.btn_zoom_in.setObjectName("toolbarIconBtn")
        self.btn_zoom_in.setToolTip(tm.get("tooltip_zoom_in"))
        self.btn_zoom_in.clicked.connect(self._on_zoom_in)
        toolbar.addWidget(self.btn_zoom_in)

        self.btn_fit = QPushButton(tm.get("btn_fit_view"))
        self.btn_fit.setObjectName("toolbarBtn")
        self.btn_fit.setToolTip(tm.get("tooltip_fit_view"))
        self.btn_fit.clicked.connect(self._on_fit_view)
        toolbar.addWidget(self.btn_fit)

        self.btn_actual = QPushButton("1:1")
        self.btn_actual.setObjectName("toolbarBtn")
        self.btn_actual.setToolTip(tm.get("tooltip_actual_size"))
        self.btn_actual.clicked.connect(self._on_reset_zoom)
        toolbar.addWidget(self.btn_actual)

        toolbar.addStretch()

        self.btn_toggle_search = QPushButton()
        self.btn_toggle_search.setObjectName("toolbarSecondaryBtn")
        self._set_icon_label(
            self.btn_toggle_search, "SEARCH", tm.get("btn_preview_search_show")
        )
        self.btn_toggle_search.clicked.connect(
            lambda: self.set_search_panel_visible(not self._search_panel_visible)
        )
        toolbar.addWidget(self.btn_toggle_search)

        self.btn_page_setup = QPushButton()
        self._set_icon_label(self.btn_page_setup, "SETTING", tm.get("page_setup"))
        self.btn_page_setup.setToolTip(tm.get("page_setup"))
        self.btn_page_setup.setObjectName("toolbarSecondaryBtn")
        self.btn_page_setup.clicked.connect(self.pageSetupRequested.emit)
        toolbar.addWidget(self.btn_page_setup)

        self.btn_print = QPushButton()
        self._set_icon_label(self.btn_print, "PRINT", tm.get("btn_print_preview"))
        self.btn_print.setObjectName("toolbarSecondaryBtn")
        self.btn_print.setToolTip(tm.get("tooltip_print_preview"))
        self.btn_print.clicked.connect(self.printRequested.emit)
        toolbar.addWidget(self.btn_print)

        layout.addWidget(self.toolbar_widget)

        content = QHBoxLayout()
        content.setSpacing(8)

        self.side_tabs = QTabWidget()
        self.side_tabs.setMinimumWidth(240)
        self.side_tabs.setMaximumWidth(320)

        search_tab = QWidget()
        search_layout = QVBoxLayout(search_tab)
        search_bar = QHBoxLayout()
        self.search_input = PreviewSearchLineEdit()
        self.search_input.setObjectName("previewSearchEdit")
        self.search_input.setPlaceholderText(tm.get("preview_search_placeholder"))
        self.search_input.submitRequested.connect(self._on_search_submit)
        self.search_input.previousRequested.connect(
            lambda: self._select_relative_search_result(-1)
        )
        self.search_input.escapePressed.connect(self._on_search_escape)
        search_bar.addWidget(self.search_input, 1)
        self.btn_search = QPushButton(tm.get("preview_search"))
        self.btn_search.setObjectName("toolbarBtn")
        self.btn_search.clicked.connect(self._on_search_requested)
        search_bar.addWidget(self.btn_search)
        search_layout.addLayout(search_bar)
        self.search_results = QListWidget()
        self.search_results.currentRowChanged.connect(self._on_search_result_selected)
        search_layout.addWidget(self.search_results, 1)
        self.side_tabs.addTab(search_tab, tm.get("preview_search_tab"))

        bookmark_tab = QWidget()
        bookmark_layout = QVBoxLayout(bookmark_tab)
        self.bookmark_tree = QTreeView()
        self.bookmark_tree.setHeaderHidden(True)
        self.bookmark_tree.clicked.connect(self._on_bookmark_selected)
        bookmark_layout.addWidget(self.bookmark_tree, 1)
        self.side_tabs.addTab(bookmark_tab, tm.get("preview_bookmarks_tab"))

        content.addWidget(self.side_tabs)

        self.pdf_view = QPdfView(self)
        self.pdf_view.setPageMode(QPdfView.PageMode.SinglePage)
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitInView)
        # 맞춤 보기는 위아래 여백을 빼지 않고 높이를 맞춰 스크롤바가 생긴다. 여백을 없앤다.
        self.pdf_view.setDocumentMargins(QMargins(6, 0, 6, 0))
        self.pdf_view.zoomFactorChanged.connect(self._on_zoom_changed)
        navigator = self.pdf_view.pageNavigator()
        if navigator is not None:
            navigator.currentPageChanged.connect(self._on_page_changed)
        content.addWidget(self.pdf_view, 1)

        # 열린 문서가 없을 때 문서 자리에 보이는 안내
        self.empty_state = QWidget()
        empty = QVBoxLayout(self.empty_state)
        empty.setSpacing(10)
        empty.addStretch()
        title = QLabel(tm.get("preview_empty_title"))
        title.setObjectName("emptyTitle")
        description = QLabel(tm.get("preview_empty_desc"))
        description.setObjectName("desc")
        for label in (title, description):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            empty.addWidget(label)
        self.btn_empty_open = PrimaryButton(tm.get("btn_open_pdf"))
        self.btn_empty_open.setObjectName("actionBtn")
        self.btn_empty_open.clicked.connect(lambda: self.openRequested.emit())
        empty.addSpacing(6)
        empty.addWidget(self.btn_empty_open, 0, Qt.AlignmentFlag.AlignHCenter)
        empty.addStretch()
        content.addWidget(self.empty_state, 1)

        # 드래그 영역 선택 오버레이 (pdf_view 자식)
        self._region_overlay = RegionSelectOverlay(self.pdf_view)
        self._region_overlay.selectionFinished.connect(
            self._on_region_selection_finished
        )
        self._region_overlay.selectionCancelled.connect(
            self._on_region_selection_cancelled
        )
        # 이동 가능 텍스트 배치 오버레이
        self._text_placement_overlay = TextPlacementOverlay(self.pdf_view)
        self._text_placement_overlay.boxMoved.connect(self._on_text_placement_box_moved)
        self._text_placement_overlay.placementCancelled.connect(
            self._on_text_placement_cancelled
        )
        self._text_placement_overlay.textEdited.connect(
            self._on_text_placement_text_edited
        )
        self._queue_ghost_overlay = QueueGhostOverlay(self.pdf_view)
        self.pdf_view.installEventFilter(self)
        if self.pdf_view.viewport() is not None:
            self.pdf_view.viewport().installEventFilter(self)
        for bar in (
            self.pdf_view.horizontalScrollBar(),
            self.pdf_view.verticalScrollBar(),
        ):
            bar.valueChanged.connect(lambda _value: self._refresh_overlays())
        self._sync_region_overlay_geometry()

        layout.addLayout(content, 1)

        self.nav_widget = QWidget()
        nav_bar = QHBoxLayout(self.nav_widget)
        nav_bar.setContentsMargins(0, 0, 0, 0)
        nav_bar.setSpacing(8)
        nav_bar.addStretch()

        self.btn_prev = QPushButton(tm.get("prev_page"))
        self.btn_prev.setObjectName("toolbarBtn")
        self.btn_prev.clicked.connect(self._prev_page)
        nav_bar.addWidget(self.btn_prev)

        self.page_input = QLineEdit()
        self.page_input.setObjectName("pageInput")
        self.page_input.setFixedWidth(52)
        self.page_input.setMaxLength(6)
        self.page_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_input.setToolTip(tm.get("preview_page_input"))
        self.page_input.setAccessibleName(tm.get("preview_page_input"))
        self.page_input.returnPressed.connect(self._on_page_input)
        self.page_input.editingFinished.connect(self._sync_page_input)
        nav_bar.addWidget(self.page_input)
        self.page_total_label = QLabel("/ 0")
        nav_bar.addWidget(self.page_total_label)

        # 화면에는 입력칸으로 보이고, "현재 / 전체" 문구는 기존 page_counter 계약으로 유지한다.
        self.page_label = QLabel("0 / 0", self)
        self.page_label.hide()

        self.btn_next = QPushButton(tm.get("next_page"))
        self.btn_next.setObjectName("toolbarBtn")
        self.btn_next.clicked.connect(self._next_page)
        nav_bar.addWidget(self.btn_next)
        nav_bar.addStretch()

        layout.addWidget(self.nav_widget)

        self.search_model = QPdfSearchModel(self)
        self.search_model.rowsInserted.connect(self._schedule_search_refresh)
        self.search_model.rowsRemoved.connect(self._schedule_search_refresh)
        self.search_model.modelReset.connect(self._schedule_search_refresh)

        self.bookmark_model = QPdfBookmarkModel(self)
        self.bookmark_tree.setModel(self.bookmark_model)
        self.pdf_view.setSearchModel(self.search_model)
        self.set_navigation_enabled(False)
        self.set_search_panel_visible(True)
        self._on_zoom_changed(self.pdf_view.zoomFactor())
        self._sync_empty_state()

    @staticmethod
    def _set_icon_label(
        button: QPushButton, icon: str, label: str, *, fallback: str = ""
    ) -> None:
        """아이콘 버튼으로 만들되 이름은 접근성 정보로 남긴다."""
        set_fluent_icon(button, icon, fallback_text=fallback or label)
        button.setAccessibleName(label)
        button.setProperty("iconOnly", not button.text())

    def _sync_empty_state(self) -> None:
        """문서가 없으면 안내만, 있으면 문서와 도구 막대만 보여 준다."""
        has_doc = self._doc is not None and self._total_pages > 0
        self.empty_state.setVisible(not has_doc)
        for widget in (self.toolbar_widget, self.pdf_view, self.nav_widget):
            widget.setVisible(has_doc)
        self.side_tabs.setVisible(has_doc and self._search_panel_visible)
