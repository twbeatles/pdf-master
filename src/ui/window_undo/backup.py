import logging
import os
import shutil
import tempfile

from PySide6.QtWidgets import QMessageBox

from ...core.i18n import tm
from ...core.undo_manager import UndoRestoreError
from ..widgets import ToastWidget

logger = logging.getLogger(__name__)


def _replace_from_backup(host, backup_path: str, target_path: str) -> None:
    fd, temp_path = tempfile.mkstemp(
        prefix=".pdf_master_", suffix=".tmp.pdf", dir=os.path.dirname(os.path.abspath(target_path))
    )
    os.close(fd)
    try:
        shutil.copy2(backup_path, temp_path)
        if getattr(host, "_current_preview_path", None) and (
            os.path.normcase(os.path.abspath(host._current_preview_path))
            == os.path.normcase(os.path.abspath(target_path))
        ):
            host._close_preview_document()
        try:
            os.replace(temp_path, target_path)
        except OSError:
            host._update_preview(target_path)
            raise
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def _create_backup_for_undo(self, source_path: str) -> str:
    """작업 전 원본 파일 백업 생성"""
    if not source_path or not os.path.exists(source_path):
        return ""
    try:
        from ...core.constants import UNDO_BACKUP_MAX_SOURCE_BYTES

        try:
            source_size = os.path.getsize(source_path)
        except OSError:
            source_size = 0
        if source_size > int(UNDO_BACKUP_MAX_SOURCE_BYTES):
            # 대용량 전체 복사 비용 회피 — 호출측에서 undo unavailable 안내
            logger.info(
                "Skip undo backup for large source (%s bytes > %s): %s",
                source_size,
                UNDO_BACKUP_MAX_SOURCE_BYTES,
                source_path,
            )
            return ""

        import uuid

        backup_name = f"undo_{uuid.uuid4().hex[:8]}_{os.path.basename(source_path)}"
        backup_path = os.path.join(self._undo_backup_dir, backup_name)
        shutil.copy2(source_path, backup_path)
        try:
            from ...core.temp_cleanup import restrict_temp_file_permissions

            if not restrict_temp_file_permissions(backup_path):
                logger.warning(
                    "Undo backup ACL restriction incomplete: %s", backup_path
                )
        except Exception:
            logger.debug("Undo backup ACL restrict failed", exc_info=True)
        logger.debug(f"Created undo backup: {backup_path}")
        return backup_path
    except Exception as e:
        logger.warning(f"Failed to create backup: {e}")
        return ""


def _restore_from_backup(self, state: dict):
    """백업에서 파일 복원 (undo 콜백).

    실패 시 다이얼로그를 띄운 뒤 UndoRestoreError를 raise한다.
    UndoManager가 스택을 원복하므로 실패가 성공으로 기록되지 않는다.
    """
    backup_path = state.get("before_backup_path", "") or state.get("backup_path", "")
    target_path = state.get("target_path", "")
    if not backup_path or not target_path:
        logger.warning("Undo: Missing paths")
        raise UndoRestoreError("Undo: Missing paths")
    if not os.path.exists(backup_path):
        logger.warning(f"Undo: Backup not found: {backup_path}")
        QMessageBox.warning(
            self, tm.get("undo_failed_title"), tm.get("undo_backup_not_found")
        )
        raise UndoRestoreError(f"Undo: Backup not found: {backup_path}")
    try:
        _replace_from_backup(self, backup_path, target_path)
        logger.info(f"Restored from backup: {target_path}")
        # 미리보기 갱신
        self._update_preview(target_path)
        toast = ToastWidget(
            tm.get("restore_success"), toast_type="success", duration=2000
        )
        toast.show_toast(self)
    except Exception as e:
        logger.error(f"Restore failed: {e}")
        QMessageBox.warning(
            self, tm.get("restore_failed_title"), tm.get("restore_failed_msg", str(e))
        )
        raise UndoRestoreError(f"Restore failed: {e}") from e


def _redo_from_output(self, state: dict):
    """출력 파일로 다시 적용 (redo 콜백).

    실패 시 다이얼로그를 띄운 뒤 UndoRestoreError를 raise한다.
    UndoManager가 스택을 원복하므로 실패가 성공으로 기록되지 않는다.
    """
    output_path = state.get("after_backup_path", "") or state.get("output_path", "")
    target_path = state.get("target_path", "")
    if not output_path or not target_path:
        logger.warning("Redo: Missing paths")
        raise UndoRestoreError("Redo: Missing paths")
    if not os.path.exists(output_path):
        logger.warning("Redo: Backup not found: %s", output_path)
        QMessageBox.warning(
            self, tm.get("restore_failed_title"), tm.get("undo_backup_not_found")
        )
        raise UndoRestoreError(f"Redo: Backup not found: {output_path}")
    try:
        if output_path != target_path:
            _replace_from_backup(self, output_path, target_path)
        logger.info("Redo applied: %s", target_path)
        self._update_preview(target_path)
        toast = ToastWidget(
            tm.get("restore_success"), toast_type="success", duration=2000
        )
        toast.show_toast(self)
    except Exception as e:
        logger.error("Redo failed: %s", e)
        QMessageBox.warning(
            self, tm.get("restore_failed_title"), tm.get("restore_failed_msg", str(e))
        )
        raise UndoRestoreError(f"Redo failed: {e}") from e
