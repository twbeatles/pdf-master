import logging
import os
import tempfile

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..core.constants import UNDO_BACKUP_MAX_AGE_HOURS, UNDO_BACKUP_MAX_SIZE_MB
from ..core.i18n import tm
from ..core.settings import load_settings, save_settings
from ..core.undo_manager import UndoManager
from .fluent_widgets import CaptionLabel
from .main_window_config import APP_NAME, VERSION
from .main_window_core import MainWindowCoreMixin
from .main_window_preview import MainWindowPreviewMixin
from .main_window_tabs_advanced import MainWindowTabsAdvancedMixin
from .main_window_tabs_ai import MainWindowTabsAiMixin
from .main_window_tabs_basic import MainWindowTabsBasicMixin
from .main_window_undo import MainWindowUndoMixin
from .main_window_worker import MainWindowWorkerMixin
from .progress_overlay import ProgressOverlayWidget
from .tab_shell import add_action_item
from .update_mixin import UpdateMixin
from .widgets import WheelEventFilter
from .wrap_rows import wrap_wide_rows

logger = logging.getLogger(__name__)

# 기본 배치가 바뀌면 올린다 (저장된 분할 비율·패널 상태를 한 번 초기화)
UI_LAYOUT_VERSION = 2
# 기본 배치의 도구 칸 안쪽 폭. 이보다 넓은 옵션 줄은 줄바꿈 배치로 바꾼다.
MAX_TOOL_ROW_WIDTH = 340


def _shutdown_worker_for_close(parent, worker) -> bool:
    if not worker or not worker.isRunning():
        return True

    logger.info("Stopping running worker...")
    if hasattr(worker, "cancel"):
        worker.cancel()
    if worker.wait(3000):
        return True

    logger.warning("Worker did not stop in time")
    result = QMessageBox.warning(
        parent,
        tm.get("close_running_task_title"),
        tm.get("close_running_task_message"),
        QMessageBox.StandardButton.Close | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Cancel,
    )
    if result != QMessageBox.StandardButton.Close:
        return False

    mode = str(getattr(worker, "mode", "") or "?")
    logger.warning(
        "User requested forced termination during close (mode=%s). "
        "Output integrity is not guaranteed if a save was in progress.",
        mode,
    )
    # QThread.terminate 는 네이티브 강제 종료 — 파일 원자 저장 이후라면 원본은 대체로 안전하나
    # 진행 중 네이티브/파이썬 상태는 불명. 사용자 확인 문구에 위험 고지(i18n) 포함.
    worker.terminate()
    worker.wait(1000)
    # 강제 종료 후 orphan temp 스윕 (진행 중 파일 포함)
    try:
        from ..core.temp_cleanup import cleanup_pdf_master_temp_files

        removed = cleanup_pdf_master_temp_files(
            include_in_progress=True, max_age_seconds=None
        )
        logger.warning(
            "Force-terminate temp sweep finished (mode=%s, removed=%s)",
            mode,
            removed,
        )
    except Exception:
        logger.warning("Temp cleanup after force terminate failed", exc_info=True)
    return True


class PDFMasterApp(
    QMainWindow,
    MainWindowCoreMixin,
    MainWindowPreviewMixin,
    MainWindowWorkerMixin,
    MainWindowUndoMixin,
    MainWindowTabsBasicMixin,
    MainWindowTabsAdvancedMixin,
    MainWindowTabsAiMixin,
    UpdateMixin,
):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self._settings_save_timer = QTimer(self)
        self._settings_save_timer.setSingleShot(True)
        self._settings_save_timer.timeout.connect(self._flush_settings_save)
        self.worker = None
        self._pending_workers = []
        self._app_shortcuts = []
        self._menu_open_action = None
        self._last_output_path = None  # 마지막 저장 경로 추적
        self._last_output_existed = False
        self._current_preview_page = 0
        self._current_preview_doc = None
        self._current_preview_password = None
        self._preview_password_hint = None
        self._preview_file_watcher = None
        self._preview_dir_watcher = None
        self._preview_reload_timer = None
        self._preview_reload_attempts = 0
        self._preview_reload_target_path = ""
        self._preview_reload_restore_state = None
        self._preview_printer = None
        self._same_path_preview_restore = None
        self._chat_histories = self._load_chat_histories()
        self._chat_pending_path = None
        self._carrying_active_pdf = False
        self._tool_sections = []
        self._migrate_layout_settings()

        # v4.0: Undo/Redo 매니저
        self.undo_manager = UndoManager(max_history=50)

        # v4.3: Undo 백업 디렉토리 (임시 폴더 사용)
        self._undo_backup_dir = os.path.join(tempfile.gettempdir(), "pdf_master_undo")
        os.makedirs(self._undo_backup_dir, exist_ok=True)
        # S2-ISSUE-002: 전체 사본 보관 디렉터리를 현재 사용자 전용으로 제한
        try:
            from ..core.temp_cleanup import restrict_temp_file_permissions

            if not restrict_temp_file_permissions(self._undo_backup_dir):
                logger.warning(
                    "Undo backup dir ACL restriction incomplete: %s",
                    self._undo_backup_dir,
                )
        except Exception:
            logger.debug("Undo backup dir ACL restrict failed", exc_info=True)

        # v4.4: 시작 시 오래된 백업 정리
        self._cleanup_old_undo_backups(
            max_age_hours=UNDO_BACKUP_MAX_AGE_HOURS
        )  # v4.5: 상수 사용
        # v4.5: 시작 시 용량 기반 백업 정리
        self._cleanup_undo_backups_by_size(
            max_size_mb=UNDO_BACKUP_MAX_SIZE_MB
        )  # v4.5: 상수 사용
        # AI 평문 temp / atomic orphan 정리 (이전 비정상 종료 잔존)
        try:
            from ..core.temp_cleanup import cleanup_pdf_master_temp_files

            cleanup_pdf_master_temp_files()
        except Exception:
            logger.debug("Startup temp cleanup failed", exc_info=True)
        # ISSUE-003: 출력 디렉터리 원자 저장 orphan 정리
        # (io.py의 .pdf_master_* 임시 파일은 시스템 temp 스윕 대상이 아님)
        try:
            from ..core.temp_cleanup import sweep_output_dir_orphans

            last_output = self.settings.get("last_output_dir", "")
            if last_output:
                removed = sweep_output_dir_orphans(last_output)
                if removed:
                    logger.info(
                        "Removed %s orphan temp file(s) from output dir", removed
                    )
        except Exception:
            logger.debug("Startup output-dir orphan sweep failed", exc_info=True)

        # 휠 이벤트 필터 설치 (스크롤로 값 변경 방지)
        self._wheel_filter = WheelEventFilter(self)

        self.setWindowTitle(f"{APP_NAME} v{VERSION}")
        self.setObjectName("appWindow")
        self.resize(1200, 850)  # design_tokens.preferred_window_size 폴백값
        try:  # 작은 화면·고배율에서 가용 영역 클램프 (design_tokens §20)
            from PySide6.QtGui import QGuiApplication as _QGA

            from .design_tokens import clamp_minimum_size as _clamp_min
            from .design_tokens import preferred_window_size as _pref_size

            _scr = _QGA.primaryScreen()
            _av = _scr.availableGeometry() if _scr is not None else None
            _w, _h = _pref_size(
                _av.width() if _av is not None else None,
                _av.height() if _av is not None else None,
            )
            self.resize(_w, _h)
            _mw, _mh = _clamp_min(_w, _h)
            self.setMinimumSize(_mw, _mh)
        except Exception:
            logger.debug("Window size clamp skipped, using defaults", exc_info=True)
        central = QWidget()
        central.setObjectName("appCentral")
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(15, 10, 15, 10)  # 더 컴팩트한 여백
        main_layout.setSpacing(8)

        # Header - 컴팩트하게
        header = self._create_header()
        main_layout.addLayout(header)

        self._initialize_updates()

        # Menu bar
        self._create_menu_bar()

        # Content area with splitter - 더 큰 비율
        self.content_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.content_splitter.setHandleWidth(5)  # 드래그 핸들 더 넘게
        self.content_splitter.setChildrenCollapsible(False)  # 패널 접기 방지

        # Tabs (left side)
        tabs_widget = QWidget()
        tabs_widget.setObjectName("appSide")
        self._content_left_widget = tabs_widget
        self._preview_focus_mode = False
        self._splitter_sizes_before_focus = None
        self._preview_fullscreen_host = None
        from .tabs_advanced.textbox_session import TextboxEditorSession

        self._textbox_session = TextboxEditorSession()
        self._textbox_queue = self._textbox_session.queue
        self._textbox_reopen_placement_after_success = False
        self._textbox_clear_queue_after_success = False
        tabs_layout = QVBoxLayout(tabs_widget)
        tabs_layout.setContentsMargins(0, 0, 0, 0)
        from .tab_shell import TabShell

        self.tabs = TabShell(mode="nav")
        self.tabs.configure_rail()
        tabs_layout.addWidget(self.tabs)
        self.content_splitter.addWidget(tabs_widget)

        # Preview panel (right side)
        preview_widget = self._create_preview_panel()
        self.content_splitter.addWidget(preview_widget)
        # 창이 커지면 늘어난 폭은 문서 쪽에 더 준다.
        self.content_splitter.setStretchFactor(0, 0)
        self.content_splitter.setStretchFactor(1, 1)
        self.content_splitter.setSizes([570, 600])

        # 사용자 설정 복원
        saved_sizes = self.settings.get("splitter_sizes")
        if saved_sizes:
            self.content_splitter.setSizes(saved_sizes)
        self.content_splitter.splitterMoved.connect(self._save_splitter_state)

        main_layout.addWidget(self.content_splitter, 1)  # stretch factor 1로 최대 확장

        # Setup tabs
        self.setup_merge_tab()
        self.setup_convert_tab()
        self.setup_page_tab()
        self.setup_reorder_tab()  # 페이지 순서 변경
        self.setup_edit_sec_tab()
        self.setup_batch_tab()  # 일괄 처리
        self.setup_advanced_tab()  # 고급 기능
        self.setup_ai_tab()  # v4.0: AI 요약
        from .tabs_settings import setup_settings_tab

        setup_settings_tab(self)  # 설정 (Pivot + HeaderCard)

        # 탭을 옮기면 보고 있던 PDF를 새 화면의 빈 파일 선택칸에 이어 준다.
        self.tabs.currentChanged.connect(
            lambda _index: QTimer.singleShot(0, self._carry_active_pdf_to_visible_tools)
        )

        self.tool_finder.set_targets(self.tabs, self._tool_sections)
        self.setAcceptDrops(True)

        # 레일 하단 액션 (도움말/정보) — 폴백 QTabWidget에서는 no-op
        add_action_item(self.tabs, tm.get("help"), "HELP", self._show_help)
        add_action_item(self.tabs, tm.get("about"), "INFO", self._show_about)

        # 컴팩트한 상태 바
        status_frame = QFrame()
        status_frame.setObjectName("statusFrame")
        status_frame.setMaximumHeight(36)  # 높이 제한
        status_layout = QHBoxLayout(status_frame)
        status_layout.setContentsMargins(8, 4, 8, 4)
        status_layout.setSpacing(10)

        self.status_label = CaptionLabel(tm.get("ready"))
        # (CaptionLabel self-styles; removed inline gray override)
        status_layout.addWidget(self.status_label)

        status_layout.addStretch()

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(12)
        self.progress_bar.setFixedWidth(200)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        # 진행 중(1~100%)에만 보인다. 0으로 되돌리면 숨는다.
        self.progress_bar.setVisible(False)
        self.progress_bar.valueChanged.connect(
            lambda value: self.progress_bar.setVisible(value > 0)
        )
        status_layout.addWidget(self.progress_bar)

        self.btn_open_folder = QPushButton(tm.get("folder"))
        self.btn_open_folder.setObjectName("toolbarSecondaryBtn")
        self.btn_open_folder.setVisible(False)
        self.btn_open_folder.clicked.connect(self._open_last_folder)
        status_layout.addWidget(self.btn_open_folder)

        main_layout.addWidget(status_frame)

        self._apply_theme()
        self._setup_shortcuts()

        # 모든 QSpinBox, QComboBox에 휠 필터 설치
        self._install_wheel_filters()
        self._relax_spinbox_min_widths()
        for section in self._tool_sections:
            wrap_wide_rows(section.body.layout(), MAX_TOOL_ROW_WIDTH)
        try:  # Fluent ComboBox는 QComboBox 서브클래스가 아니라 별도 설치
            from .fluent_widgets import QComboBox as _FluentComboBox
            from .fluent_widgets import is_fluent_widgets_available

            if is_fluent_widgets_available():
                for _w in self.findChildren(_FluentComboBox):
                    _w.installEventFilter(self._wheel_filter)
        except Exception:
            logger.debug("Fluent wheel filter install skipped", exc_info=True)

        # v2.7: 윈도우 위치 복원
        self._restore_window_geometry()

        # v4.3: 진행 오버레이 위젯 초기화 (개선된 UX)
        self.progress_overlay = ProgressOverlayWidget(central)
        self.progress_overlay.cancelled.connect(self._on_worker_cancelled)
        self.progress_overlay.hide()

        # 메뉴 이름이 보이도록 레일을 펼친다 (창 크기 확정 후)
        QTimer.singleShot(0, self.tabs.expand_rail)

        # 포커스 모드 설정 복원 (레이아웃 확정 후)
        QTimer.singleShot(0, self._restore_preview_focus_on_startup)

    def _migrate_layout_settings(self) -> None:
        """새 화면 배치를 한 번만 기본값으로 적용한다. 이후 사용자가 바꾼 값은 유지한다."""
        if self.settings.get("ui_layout_version") == UI_LAYOUT_VERSION:
            return
        self.settings["ui_layout_version"] = UI_LAYOUT_VERSION
        self.settings["splitter_sizes"] = None
        self.settings["splitter_sizes_before_focus"] = None
        self.settings["preview_search_expanded"] = False

    def dragEnterEvent(self, a0):
        self._handle_window_drag_enter(a0)

    def dropEvent(self, a0):
        self._handle_window_drop(a0)

    def closeEvent(self, a0):
        """앱 종료 시 리소스 정리 및 설정 저장"""
        logger.info("Application closing...")

        # 0. 전체화면 호스트에서 미리보기 회수
        if hasattr(self, "_is_preview_fullscreen") and self._is_preview_fullscreen():
            try:
                self._exit_preview_fullscreen(restore_focus=False)
            except Exception:
                logger.debug(
                    "Failed to exit preview fullscreen on close", exc_info=True
                )

        # 1. 실행 중인 Worker 정리
        if not _shutdown_worker_for_close(self, self.worker):
            a0.ignore()
            return
        # 종료 시 대기 큐 폐기 (실행되지 않은 요청은 무효)
        self._pending_workers = []

        # 2. 미리보기 문서 리소스 정리
        if hasattr(self, "_unwatch_preview_file"):
            self._unwatch_preview_file()
        if hasattr(self, "_current_preview_doc") and self._current_preview_doc:
            try:
                self._current_preview_doc.close()
                self._current_preview_doc = None
                logger.debug("Preview document closed")
            except Exception as e:
                logger.warning(f"Failed to close preview document: {e}")

        # 3. 미사용 undo 백업 정리 (v4.4)
        self._cleanup_unused_undo_backups()

        # 4. orphan temp 스윕 (AI 평문 복호 파일 등)
        try:
            from ..core.temp_cleanup import cleanup_pdf_master_temp_files

            cleanup_pdf_master_temp_files(
                include_in_progress=True, max_age_seconds=None
            )
        except Exception:
            logger.debug("Shutdown temp cleanup failed", exc_info=True)

        # 5. AI 캐시·원격 업로드·텍스트 캐시 정리 (atexit 와 이중 호출 안전)
        try:
            from ..core.ai_service import AIService

            AIService.shutdown_executor()
        except Exception:
            logger.debug("AIService.shutdown_executor on close failed", exc_info=True)

        # 6. 채팅 히스토리 저장
        self._save_chat_histories()

        # 7. 설정 저장
        self._flush_settings_save()
        self._save_settings_on_exit()

        logger.info("Application cleanup complete")
        super().closeEvent(a0)

    def _schedule_settings_save(self, delay_ms: int = 400):
        """Debounced settings save for high-frequency UI updates."""
        delay_ms = max(delay_ms, 0)
        self._settings_save_timer.start(delay_ms)

    def _flush_settings_save(self):
        """Flush pending debounced settings save immediately."""
        if self._settings_save_timer.isActive():
            self._settings_save_timer.stop()
        save_settings(self.settings)
