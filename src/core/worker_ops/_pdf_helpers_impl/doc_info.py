"""새 문서로 재구성할 때 문서 단위 정보(목차·정보·첨부·링크)를 옮기는 헬퍼."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from ...optional_deps import fitz
from .page_coords import page_rotation

logger = logging.getLogger(__name__)


def copy_metadata(src: Any, dst: Any) -> None:
    try:
        metadata = src.metadata or {}
        if metadata:
            dst.set_metadata(dict(metadata))
    except Exception as exc:
        logger.debug("metadata copy skipped: %s", exc)


def copy_attachments(src: Any, dst: Any) -> None:
    """첨부 파일을 옮긴다. 이름이 겹치면 번호를 붙인다."""
    try:
        names = list(src.embfile_names() or [])
    except Exception as exc:
        logger.debug("attachment list skipped: %s", exc)
        return
    for name in names:
        try:
            info = src.embfile_info(name) or {}
            used = set(dst.embfile_names() or [])
            target = name
            suffix = 2
            while target in used:
                target = f"{name} ({suffix})"
                suffix += 1
            dst.embfile_add(
                target,
                src.embfile_get(name),
                filename=info.get("filename") or name,
                ufilename=info.get("ufilename") or info.get("filename") or name,
                desc=info.get("description") or info.get("desc") or "",
            )
        except Exception as exc:
            logger.warning("Attachment copy skipped (%s): %s", name, exc)


def mapped_toc(src: Any, map_page: Callable[[int], int]) -> list[list[Any]]:
    """목차를 새 쪽 번호(1-based)로 옮긴 목록을 만든다."""
    try:
        entries = src.get_toc(simple=True) or []
    except Exception as exc:
        logger.debug("toc read skipped: %s", exc)
        return []
    return [
        [int(level), str(title), map_page(int(page)) if int(page) >= 1 else -1]
        for level, title, page in entries
    ]


def apply_toc(dst: Any, entries: list[list[Any]]) -> None:
    if not entries:
        return
    try:
        dst.set_toc(entries)
    except Exception as exc:
        logger.warning("Bookmark copy skipped: %s", exc)


def flatten_overlays(doc: Any) -> None:
    """메모·양식의 모양을 본문에 굳혀 다시 그린 쪽에서도 보이게 한다 (메모리에서만)."""
    bake = getattr(doc, "bake", None)
    if not callable(bake):
        return
    try:
        bake(annots=True, widgets=True)
    except Exception as exc:
        logger.warning("Annotation flattening skipped: %s", exc)


def place_page(
    new_page: Any, doc: Any, page_index: int, target: Any
) -> list[dict[str, Any]]:
    """원본 쪽을 보이는 방향 그대로 target에 그리고, 옮길 링크 목록을 돌려준다.

    show_pdf_page는 원본의 회전을 무시하므로 회전을 풀고 같은 각도로 돌려 그린다.
    """
    page = doc[page_index]
    source_rect = page.rect
    links: list[dict[str, Any]] = []
    try:
        links = list(page.get_links() or [])
    except Exception as exc:
        logger.debug("link read skipped: %s", exc)
    rotation = page_rotation(page)
    if rotation:
        page.set_rotation(0)
    try:
        new_page.show_pdf_page(target, doc, page_index, rotate=-rotation)
    finally:
        if rotation:
            page.set_rotation(rotation)

    sx = target.width / max(source_rect.width, 1)
    sy = target.height / max(source_rect.height, 1)
    moved: list[dict[str, Any]] = []
    for link in links:
        box = fitz.Rect(link["from"])
        moved.append(
            {
                **link,
                "from": fitz.Rect(
                    target.x0 + box.x0 * sx,
                    target.y0 + box.y0 * sy,
                    target.x0 + box.x1 * sx,
                    target.y0 + box.y1 * sy,
                ),
            }
        )
    return moved


def insert_moved_links(
    page: Any,
    links: list[dict[str, Any]],
    destination: Callable[[int], tuple[int, Any]],
) -> None:
    """place_page가 돌려준 링크를 넣는다. destination은 원본 쪽 → (새 쪽, 위치)."""
    for link in links:
        try:
            item: dict[str, Any] = {"kind": link["kind"], "from": link["from"]}
            target_page = link.get("page", -1)
            if isinstance(target_page, int) and target_page >= 0 and not link.get("file"):
                item["kind"] = fitz.LINK_GOTO
                item["page"], item["to"] = destination(target_page)
            else:
                for key in ("uri", "file", "page", "to", "name"):
                    if key in link:
                        item[key] = link[key]
            page.insert_link(item)
        except Exception as exc:
            logger.debug("link copy skipped: %s", exc)


__all__ = [
    "apply_toc",
    "copy_attachments",
    "copy_metadata",
    "flatten_overlays",
    "insert_moved_links",
    "mapped_toc",
    "place_page",
]
