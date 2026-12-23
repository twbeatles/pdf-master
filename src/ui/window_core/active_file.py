"""미리보기 중인 PDF를 화면에 보이는 도구의 파일 선택칸에 이어 주는 흐름.

파일을 한 번 열면(메뉴·단축키·최근 파일·다른 도구에서 선택) 지금 보이는 화면의
각 도구가 같은 파일을 바로 쓸 수 있게 한다.

- 비어 있는 칸은 채운다.
- 앞서 '보고 있던 문서'를 담고 있던 칸은 새로 연 문서를 따라간다. 그러지 않으면
  미리보기는 새 문서인데 작업은 이전 문서에 적용된다.
- 보고 있던 문서와 무관하게 지정된 칸과, 한 도구 안의 두 번째 PDF 선택칸(비교 대상·
  가져올 PDF 등)은 건드리지 않는다.
"""

from __future__ import annotations

import logging
import os

from PySide6.QtWidgets import QGroupBox

from ...core.path_utils import normalize_path_key
from ..widgets import FileSelectorWidget

logger = logging.getLogger(__name__)


def _owning_group(selector: FileSelectorWidget) -> object:
    parent = selector.parentWidget()
    while parent is not None:
        if isinstance(parent, QGroupBox):
            return parent
        parent = parent.parentWidget()
    return None


def _primary_selectors(
    self,
) -> list[tuple[FileSelectorWidget, list[FileSelectorWidget]]]:
    """(도구별 첫 PDF 선택칸, 같은 도구의 나머지 선택칸들). 보이는 칸만 본다."""
    groups: dict[int, list[FileSelectorWidget]] = {}
    for selector in self.findChildren(FileSelectorWidget):
        if ".pdf" not in selector.extensions or not selector.isVisible():
            continue
        group = _owning_group(selector)
        key = id(group) if group is not None else id(selector)
        groups.setdefault(key, []).append(selector)
    return [(members[0], members[1:]) for members in groups.values()]


def _carry_active_pdf_to_visible_tools(self) -> int:
    """보이는 도구의 첫 PDF 선택칸을 현재 미리보기 파일에 맞춘다. 바꾼 개수 반환."""
    if getattr(self, "_carrying_active_pdf", False):
        return 0
    path = normalize_path_key(getattr(self, "_current_preview_path", "") or "")
    if not path or not os.path.exists(path):
        return 0

    filled = 0
    self._carrying_active_pdf = True
    try:
        for selector, others in _primary_selectors(self):
            current = normalize_path_key(selector.get_path() or "")
            if current == path:
                # 이 칸에서 직접 연 문서도 이제 '보고 있는 문서'다.
                selector.set_follows_active(True)
                continue
            if current and not selector.follows_active():
                continue
            # 두 번째 칸에서 고른 파일이 미리보기에 뜬 경우 첫 칸까지 바꾸지 않는다.
            if current and any(
                normalize_path_key(other.get_path() or "") == path for other in others
            ):
                continue
            selector.set_path(path)
            selector.set_follows_active(True)
            selector.pathChanged.emit(path)
            filled += 1
    except Exception:
        logger.debug("Active PDF carry-over failed", exc_info=True)
    finally:
        self._carrying_active_pdf = False
    return filled
