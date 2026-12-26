"""화면(회전 적용) 좌표 ↔ 페이지(회전 전) 좌표 변환.

미리보기와 사용자 입력은 회전이 적용된 화면 기준 좌표를 쓰고, PyMuPDF의 그리기·교정
함수는 회전 전 좌표를 받는다. 작업 핸들러는 그리기 직전에 이 헬퍼로 한 번만 변환한다.
"""

from __future__ import annotations

from typing import Any

from ...optional_deps import fitz


def page_rotation(page: Any) -> int:
    try:
        return int(getattr(page, "rotation", 0) or 0) % 360
    except (TypeError, ValueError):
        return 0


def display_rect_to_page(page: Any, rect: Any) -> Any:
    """화면 기준 사각형을 회전 전 페이지 좌표로 바꾼다."""
    result = fitz.Rect(rect)
    if page_rotation(page):
        result = result * page.derotation_matrix
        result.normalize()
    return result


def display_point_to_page(page: Any, point: Any) -> Any:
    """화면 기준 점을 회전 전 페이지 좌표로 바꾼다."""
    result = fitz.Point(point)
    if page_rotation(page):
        result = result * page.derotation_matrix
    return result


def page_rect_to_display(page: Any, rect: Any) -> Any:
    """회전 전 페이지 좌표의 사각형을 화면 기준으로 바꾼다."""
    result = fitz.Rect(rect)
    if page_rotation(page):
        result = result * page.rotation_matrix
        result.normalize()
    return result


__all__ = [
    "display_point_to_page",
    "display_rect_to_page",
    "page_rect_to_display",
    "page_rotation",
]
