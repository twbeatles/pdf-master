import logging
import os

from PySide6.QtCore import QTimer

from ...core.i18n import tm
from ...core.worker_runtime import get_operation_spec
from ..widgets import ToastWidget

logger = logging.getLogger(__name__)


def _collect_worker_input_paths(worker) -> set[str]:
    if worker is None:
        return set()

    kwargs = getattr(worker, "kwargs", {})
    if not isinstance(kwargs, dict):
        return set()

    input_paths: set[str] = set()
    path_keys = ("file_path", "file_path1", "file_path2", "source_path", "replace_path")
    list_keys = ("file_paths", "files")

    for key in path_keys:
        value = kwargs.get(key)
        if isinstance(value, str) and value:
            input_paths.add(os.path.abspath(value))

    for key in list_keys:
        value = kwargs.get(key)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, str) and item:
                    input_paths.add(os.path.abspath(item))

    return input_paths

def _on_progress_update(self, value: int):
    """진행률 업데이트 (오버레이 + 상태바)"""
    sender = self.sender()
    if sender is not None and sender is not self.worker:
        return  # stale signal
    self.progress_bar.setValue(value)
    self.progress_overlay.update_progress(value)

def _on_worker_cancelled(self):
    """작업 취소 처리"""
    if self.worker and self.worker.isRunning():
        self._cancel_pending = True
        if hasattr(self.worker, 'cancel'):
            self.worker.cancel()
        self.status_label.setText(tm.get("cancelling"))
        # AI/네트워크 작업은 즉시 끊기지 않을 수 있음 — 대기 안내
        mode = str(getattr(self.worker, "mode", "") or "")
        if mode.startswith("ai_"):
            desc = tm.get("progress_cancelling_network_desc")
        else:
            desc = tm.get("progress_cancelling_desc")
        overlay = getattr(self, "progress_overlay", None)
        if overlay is not None:
            set_cancelling = getattr(overlay, "set_cancelling", None)
            if callable(set_cancelling):
                set_cancelling(desc)
            else:
                update = getattr(overlay, "update_progress", None)
                if callable(update):
                    try:
                        update(self.progress_bar.value() if hasattr(self, "progress_bar") else 0, desc)
                    except Exception:
                        logger.debug("Failed to update overlay cancel state", exc_info=True)

def _cleanup_cancelled_worker(self):
    """취소된 작업 정리 (임시 파일 포함)"""
    if getattr(self, "_cancel_handled", False):
        return
    self.set_ui_busy(False)
    self.progress_overlay.hide_progress()
    self.status_label.setText(tm.get("cancelled"))
    self.progress_bar.setValue(0)
    self.btn_open_folder.setVisible(False)
    self._has_output = False
    self._cancel_pending = False
    self._cancel_handled = True
    # 설정: 취소 시 대기 큐 폐기 (기본 True — 감사 권고)
    clear_pending = True
    try:
        settings = getattr(self, "settings", None) or {}
        clear_pending = bool(settings.get("clear_pending_on_cancel", True))
    except Exception:
        clear_pending = True
    if clear_pending:
        pending = getattr(self, "_pending_workers", None)
        if isinstance(pending, list) and pending:
            pending.clear()
            logger.info("Cleared pending worker queue on cancel")
    worker = getattr(self, "worker", None)
    spec = get_operation_spec(getattr(worker, "mode", "")) if worker else None
    cleanup_policy = spec.cancel_cleanup if spec is not None else "created_outputs"
    created_paths = getattr(worker, "kwargs", {}).get("created_output_paths", []) if worker else []
    if not isinstance(created_paths, list):
        created_paths = []
    created_paths_abs = {os.path.abspath(str(path)) for path in created_paths if isinstance(path, str) and path}
    input_paths_abs = _collect_worker_input_paths(worker)

    # v4.4: 취소된 작업의 미완성 출력 파일 정리
    if cleanup_policy != "none" and hasattr(self, '_last_output_path') and self._last_output_path:
        output_path = self._last_output_path
        if os.path.isdir(output_path) and cleanup_policy == "created_outputs":
            output_dir_abs = os.path.abspath(output_path)
            for created_path_abs in created_paths_abs:
                try:
                    if not os.path.isfile(created_path_abs):
                        continue
                    if os.path.commonpath([output_dir_abs, created_path_abs]) != output_dir_abs:
                        continue
                    os.remove(created_path_abs)
                    logger.info("Removed cancelled output file: %s", created_path_abs)
                except Exception as e:
                    logger.debug(f"Could not remove cancelled output: {e}")
        elif os.path.isfile(output_path):
            output_path_abs = os.path.abspath(output_path)
            should_remove = False
            if output_path_abs in input_paths_abs or getattr(self, "_last_output_existed", False):
                logger.info("Keeping cancelled output path because it pre-existed or is an input: %s", output_path_abs)
            else:
                # created_output_paths에 기록된 파일만 삭제 (mtime 휴리스틱 제거)
                should_remove = output_path_abs in created_paths_abs
            try:
                if should_remove and os.path.isfile(output_path_abs):
                    os.remove(output_path_abs)
                    logger.info(f"Removed incomplete output file: {output_path_abs}")
            except Exception as e:
                logger.debug(f"Could not remove cancelled output: {e}")

    # AI 평문 temp 등 orphan 스윕 (취소 직후 잔존 완화)
    try:
        from ...core.temp_cleanup import cleanup_pdf_master_temp_files

        cleanup_pdf_master_temp_files()
    except Exception:
        logger.debug("Temp cleanup after cancel failed", exc_info=True)

    # 취소 경로에서도 민감 kwargs scrub
    try:
        from .helpers import scrub_sensitive_worker_kwargs

        scrub_sensitive_worker_kwargs(getattr(worker, "kwargs", None))
    except Exception:
        logger.debug("Failed to scrub worker kwargs on cancel cleanup", exc_info=True)

    toast = ToastWidget(tm.get("msg_worker_cancelled"), toast_type='warning', duration=3000)
    toast.show_toast(self)

def set_ui_busy(self, busy):
    self.tabs.setEnabled(not busy)
    self.btn_open_folder.setEnabled(not busy)

    for shortcut in getattr(self, "_app_shortcuts", []):
        shortcut.setEnabled(not busy)

    open_action = getattr(self, "_menu_open_action", None)
    if open_action is not None:
        open_action.setEnabled(not busy)

    # 텍스트 상자 / 포커스 바 / 전체화면 호스트 — busy 중 중복 run_worker 방지
    enabled = not busy
    for name in (
        "btn_focus_place_textbox",
        "btn_focus_insert_textbox",
        "b_tb_drag",
        "btn_preview_focus",
        "btn_open_pdf",
        "btn_undo",
        "btn_redo",
        "tool_finder",
    ):
        w = getattr(self, name, None)
        if w is not None and hasattr(w, "setEnabled"):
            w.setEnabled(enabled)
    host = getattr(self, "_preview_fullscreen_host", None)
    if host is not None and hasattr(host, "set_actions_enabled"):
        host.set_actions_enabled(enabled)
    if enabled and hasattr(self, "btn_undo"):
        self._sync_undo_buttons()

def _finalize_worker(self):
    """현재 worker의 시그널 연결을 해제하고 Qt 메모리 정리를 예약합니다."""
    if not self.worker:
        return
    try:
        self.worker.progress_signal.disconnect()
        self.worker.finished_signal.disconnect()
        self.worker.error_signal.disconnect()
        self.worker.cancelled_signal.disconnect()
    except (TypeError, RuntimeError):
        pass  # 이미 해제되었거나 연결이 없는 경우
    # 민감 kwargs 잔존 완화 (api_key / passwords 등)
    try:
        from .helpers import scrub_sensitive_worker_kwargs

        scrub_sensitive_worker_kwargs(getattr(self.worker, "kwargs", None))
    except Exception:
        logger.debug("Failed to scrub worker kwargs on finalize", exc_info=True)
    self.worker.deleteLater()
    self.worker = None

# 대기 큐 상한 — 과도한 연속 요청으로 메모리/UX 폭주 방지
_MAX_PENDING_WORKERS = 8

def _enqueue_pending_worker(self, mode, output_path=None, kwargs=None) -> bool:
    """대기 작업 FIFO 큐에 추가. 상한 초과 시 False."""
    from .helpers import copy_kwargs_for_pending

    pending_workers = getattr(self, "_pending_workers", None)
    if pending_workers is None:
        self._pending_workers = []
        pending_workers = self._pending_workers
    if len(pending_workers) >= _MAX_PENDING_WORKERS:
        toast = ToastWidget(tm.get("msg_worker_queue_full"), toast_type="warning", duration=3000)
        toast.show_toast(self)
        return False
    pending_workers.append(
        {
            "mode": mode,
            "output_path": output_path,
            # api_key/passwords 는 큐에 저장하지 않음 — 실행 직전 재주입
            "kwargs": copy_kwargs_for_pending(kwargs),
        }
    )
    return True

def _run_pending_worker(self):
    """대기 중인 작업이 있으면 자동 실행"""
    pending_workers = getattr(self, "_pending_workers", None)
    if not pending_workers:
        return
    if self.worker and self.worker.isRunning():
        QTimer.singleShot(200, self._run_pending_worker)
        return
    pending = pending_workers.pop(0)
    QTimer.singleShot(0, lambda: self.run_worker(
        pending["mode"],
        pending.get("output_path"),
        **pending.get("kwargs", {}),
    ))

def _reset_progress_if_idle(self):
    """작업이 없을 때만 진행률 초기화"""
    if self.worker and self.worker.isRunning():
        return
    self.progress_bar.setValue(0)
