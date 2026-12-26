"""2026-12-26 PROJECT_AUDIT 후속 회귀 테스트 (Worker 경로)."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, cast

import pytest
from _deps import require_pymupdf, require_pyside6

require_pyside6()
require_pymupdf()
import pymupdf as fitz  # noqa: E402

SECRET = "TOPSECRET"
AES_256 = cast(Any, fitz).PDF_ENCRYPT_AES_256


@pytest.fixture(autouse=True)
def _qapp():
    from PySide6.QtWidgets import QApplication

    yield QApplication.instance() or QApplication([])


def _run(mode: str, **kwargs):
    from src.core.worker import WorkerThread

    worker = WorkerThread(mode, **kwargs)
    events: list[tuple[str, str]] = []
    worker.finished_signal.connect(lambda m: events.append(("ok", m)))
    worker.error_signal.connect(lambda m: events.append(("error", m)))
    worker.run()
    return worker, events


def _ok(mode: str, **kwargs) -> str:
    _worker, events = _run(mode, **kwargs)
    assert [kind for kind, _ in events] == ["ok"], events
    return events[0][1]


def _pdf(path: Path, pages: int = 1, rotation: int = 0, **save) -> str:
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page(width=400, height=600)
        page.insert_text((50, 100), f"page{i + 1}", fontsize=14)
        page.insert_text((50, 300), SECRET, fontsize=14)
        page.insert_text((50, 500), "KEEPME", fontsize=14)
        if rotation:
            page.set_rotation(rotation)
    doc.save(str(path), **save)
    doc.close()
    return str(path)


def _rich_pdf(path: Path, pages: int = 3) -> str:
    """목차·정보·첨부·내부 링크가 있는 문서."""
    source = _pdf(path.with_name("plain_" + path.name), pages)
    doc = fitz.open(source)
    doc.set_toc([[1, f"T{i + 1}", i + 1] for i in range(pages)])
    doc.set_metadata({"title": "My title"})
    doc.embfile_add("a.txt", b"attached", filename="a.txt")
    doc[0].insert_link(
        {
            "kind": fitz.LINK_GOTO,
            "from": fitz.Rect(50, 80, 150, 110),
            "page": 1,
            "to": fitz.Point(0, 0),
        }
    )
    doc.save(str(path))
    doc.close()
    return str(path)


def _contains(path: str, word: str) -> bool:
    """연결이 끊긴 객체까지 모든 스트림에서 글자를 찾는다."""
    needles = [word.encode(), word.encode().hex().encode()]
    doc = fitz.open(path)
    try:
        for xref in range(1, doc.xref_length()):
            data = doc.xref_object(xref).encode()
            try:
                data += doc.xref_stream(xref) or b""
            except Exception:
                pass
            if any(n in data or n in data.lower() for n in needles):
                return True
        return False
    finally:
        doc.close()


def _find(path: str, word: str, page: int = 0):
    doc = fitz.open(path)
    try:
        hits = doc[page].search_for(word)
        return fitz.Rect(hits[0]) if hits else None
    finally:
        doc.close()


# --- 완전히 지우기 -------------------------------------------------------


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_redact_area_hits_visible_place_and_purges(tmp_path, rotation):
    src = _pdf(tmp_path / "s.pdf", rotation=rotation)
    doc = fitz.open(src)
    rect = doc[0].search_for(SECRET)[0] * doc[0].rotation_matrix
    rect.normalize()
    doc.close()
    out = str(tmp_path / "o.pdf")
    _ok("redact_area", file_path=src, output_path=out, rects=[{"page": 1, "rect": list(rect)}])
    assert not _contains(out, SECRET)
    text = fitz.open(out)[0].get_text()
    assert "KEEPME" in text and "page1" in text


def test_redact_text_and_deleted_page_leave_no_residue(tmp_path):
    src = _pdf(tmp_path / "s.pdf", pages=2)
    assert _contains(src, SECRET)
    out = str(tmp_path / "o.pdf")
    _ok("redact_text", file_path=src, output_path=out, search_term=SECRET)
    assert not _contains(out, SECRET)
    out2 = str(tmp_path / "o2.pdf")
    _ok("delete_pages", file_path=src, output_path=out2, page_range="1")
    assert not _contains(out2, "page1")
    # 같은 경로로 저장해도 증분 저장으로 남기지 않는다
    _ok("redact_text", file_path=src, output_path=src, search_term=SECRET)
    assert not _contains(src, SECRET)


# --- 회전된 페이지 -------------------------------------------------------


def _ink_box(path: str):
    """흰 바탕이 아닌 픽셀의 화면 좌표 범위."""
    from PySide6.QtGui import QImage

    doc = fitz.open(path)
    pix = doc[0].get_pixmap(alpha=False)
    doc.close()
    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
    points = [
        (x, y)
        for y in range(pix.height)
        for x in range(pix.width)
        if (img.pixel(x, y) & 0xFFFFFF) != 0xFFFFFF
    ]
    assert points
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _blank(path: Path, rotation: int) -> str:
    doc = fitz.open()
    doc.new_page(width=400, height=600).set_rotation(rotation)
    doc.save(str(path))
    doc.close()
    return str(path)


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("text", ["hello world", "안녕하세요 반갑습니다"])
def test_textbox_is_upright_where_user_placed_it(tmp_path, rotation, text):
    out = str(tmp_path / "o.pdf")
    _ok(
        "insert_textbox",
        file_path=_blank(tmp_path / "s.pdf", rotation),
        output_path=out,
        page_num=0,
        rect=[60, 80, 300, 140],
        text=text,
        fontsize=16,
        align=0,
    )
    x0, y0, x1, y1 = _ink_box(out)
    assert 58 <= x0 <= 70 and 78 <= y0 <= 105
    assert x1 - x0 > 2 * (y1 - y0)  # 가로로 읽힌다


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_crop_uses_displayed_coordinates(tmp_path, rotation):
    src = _blank(tmp_path / "s.pdf", rotation)
    out = str(tmp_path / "o.pdf")
    _ok(
        "crop_pdf",
        file_path=src,
        output_path=out,
        margins={"left": 10, "top": 20, "right": 30, "bottom": 40},
    )
    before, after = fitz.open(src)[0].rect, fitz.open(out)[0].rect
    assert after.width == pytest.approx(before.width - 40, abs=1)
    assert after.height == pytest.approx(before.height - 60, abs=1)


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_resize_and_nup_keep_displayed_orientation(tmp_path, rotation):
    doc = fitz.open()
    page = doc.new_page(width=400, height=600)
    page.set_rotation(rotation)
    # 화면 기준 왼쪽 위에 표식
    mark = fitz.Rect(10, 10, 60, 40) * page.derotation_matrix
    page.draw_rect(mark.normalize(), color=(0, 0, 0), fill=(0, 0, 0))
    src = str(tmp_path / "s.pdf")
    doc.save(src)
    doc.close()

    out = str(tmp_path / "o.pdf")
    _ok("resize_pages", file_path=src, output_path=out, target_size="A4")
    x0, y0, x1, y1 = _ink_box(out)
    with fitz.open(out) as res:
        width, height = res[0].rect.width, res[0].rect.height
    assert x1 < width / 2 and y1 < height / 2
    assert x1 - x0 > y1 - y0

    out2 = str(tmp_path / "n.pdf")
    _ok("impose_nup", file_path=src, output_path=out2, nup=2)
    x0, y0, x1, y1 = _ink_box(out2)
    assert x1 - x0 > y1 - y0


# --- 워터마크·서명 -------------------------------------------------------


@pytest.mark.parametrize("rotation", [0, 90])
@pytest.mark.parametrize("position", ["center", "tile"])
def test_text_watermark_any_angle(tmp_path, rotation, position):
    out = str(tmp_path / "o.pdf")
    _ok(
        "watermark",
        file_path=_blank(tmp_path / "s.pdf", rotation),
        output_path=out,
        text="대외비 DRAFT",
        rotation=45,
        opacity=0.3,
        position=position,
    )
    x0, y0, x1, y1 = _ink_box(out)
    assert x1 - x0 > 50 and y1 - y0 > 50


def test_image_watermark_keeps_opacity(tmp_path):
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 50, 50), False)
    pix.set_rect(pix.irect, (0, 0, 0))
    image = str(tmp_path / "i.png")
    pix.save(image)
    out = str(tmp_path / "o.pdf")
    _ok(
        "image_watermark",
        file_path=_blank(tmp_path / "s.pdf", 0),
        output_path=out,
        image_path=image,
        position="center",
        opacity=0.5,
        scale=1.0,
    )
    with fitz.open(out) as doc:
        color = doc[0].get_pixmap().pixel(200, 300)
    assert all(100 <= c <= 155 for c in color[:3]), color


def test_korean_page_number_and_stamp(tmp_path):
    src = _blank(tmp_path / "s.pdf", 0)
    out = str(tmp_path / "o.pdf")
    _ok("add_page_numbers", file_path=src, output_path=out, format="{n}쪽 / 총 {total}쪽")
    assert "쪽" in fitz.open(out)[0].get_text()
    out2 = str(tmp_path / "o2.pdf")
    _ok("add_stamp", file_path=src, output_path=out2, stamp_text="결재 완료")
    assert "결재" in fitz.open(out2)[0].get_text()


# --- 문서 정보 보존 ------------------------------------------------------


def _doc_state(path: str):
    with fitz.open(path) as doc:
        return (
            [title for _l, title, _p in doc.get_toc()],
            (doc.metadata or {})["title"],
            list(doc.embfile_names()),
        )


@pytest.mark.parametrize(
    ("mode", "extra"),
    [
        ("reorder", {"page_order": [2, 0, 1]}),
        ("reorder", {"page_order": [2, 1, 0]}),
        ("reverse_pages", {}),
        ("resize_pages", {"target_size": "A4"}),
        ("impose_nup", {"nup": 2}),
        ("remove_blank_pages", {}),
    ],
)
def test_document_information_survives(tmp_path, mode, extra):
    src = _rich_pdf(tmp_path / "s.pdf")
    out = str(tmp_path / "o.pdf")
    _ok(mode, file_path=src, output_path=out, **extra)
    titles, title, attachments = _doc_state(out)
    assert sorted(titles) == ["T1", "T2", "T3"]
    assert title == "My title"
    assert attachments == ["a.txt"]
    with fitz.open(out) as doc:
        assert any(p.get_links() for p in doc)


def test_reorder_order_and_subset(tmp_path):
    src = _rich_pdf(tmp_path / "s.pdf", 4)
    out = str(tmp_path / "o.pdf")
    for order in ([3, 1, 0, 2], [2, 0]):
        _ok("reorder", file_path=src, output_path=out, page_order=order)
        with fitz.open(out) as doc:
            matches = [re.search(r"page(\d)", str(p.get_text())) for p in doc]
            assert all(matches)
            seen = [int(match[1]) - 1 for match in matches if match is not None]
            assert doc.embfile_names() == ["a.txt"]
        assert seen == order


def test_merge_offsets_bookmarks(tmp_path):
    a, b = _rich_pdf(tmp_path / "a.pdf"), _rich_pdf(tmp_path / "b.pdf")
    out = str(tmp_path / "o.pdf")
    _ok("merge", files=[a, b], output_path=out)
    with fitz.open(out) as doc:
        assert [p for _l, _t, p in doc.get_toc()] == [1, 2, 3, 4, 5, 6]
        assert len(doc.embfile_names()) == 2
        assert (doc.metadata or {})["title"] == "My title"


def test_metadata_blank_clears_and_missing_keeps(tmp_path):
    src = _rich_pdf(tmp_path / "s.pdf")
    out = str(tmp_path / "o.pdf")
    _ok("metadata_update", file_path=src, output_path=out, metadata={"title": "", "author": "A"})
    with fitz.open(out) as doc:
        assert not (doc.metadata or {})["title"] and (doc.metadata or {})["author"] == "A"
    _ok("metadata_update", file_path=src, output_path=out, metadata={"author": "A"})
    assert _doc_state(out)[1] == "My title"


# --- 암호 유지 -----------------------------------------------------------


@pytest.mark.parametrize(
    ("mode", "extra"),
    [
        ("rotate", {"angle": 90}),
        ("redact_text", {"search_term": SECRET}),
        ("delete_pages", {"page_range": "1"}),
        ("reorder", {"page_order": [2, 1, 0]}),
        ("resize_pages", {"target_size": "A4"}),
        ("compress", {}),
    ],
)
@pytest.mark.parametrize("same_path", [False, True])
def test_password_is_kept(tmp_path, mode, extra, same_path):
    src = _pdf(
        tmp_path / "s.pdf",
        3,
        encryption=AES_256,
        user_pw="pw",
        owner_pw="pw",
    )
    out = src if same_path else str(tmp_path / "o.pdf")
    _ok(
        mode,
        file_path=src,
        output_path=out,
        passwords={os.path.normcase(os.path.abspath(src)): "pw"},
        password="pw",
        **extra,
    )
    with fitz.open(out) as doc:
        assert doc.needs_pass
        assert doc.authenticate("pw")
        assert "KEEPME" in doc[0].get_text()


def test_decrypt_still_removes_password(tmp_path):
    src = _pdf(
        tmp_path / "s.pdf", encryption=AES_256, user_pw="pw", owner_pw="pw"
    )
    out = str(tmp_path / "o.pdf")
    _ok("decrypt_pdf", file_path=src, output_path=out, password="pw")
    with fitz.open(out) as doc:
        assert not doc.needs_pass and "KEEPME" in doc[0].get_text()


# --- 저장·이름 충돌 ------------------------------------------------------


@pytest.mark.parametrize(
    ("mode", "extra"),
    [
        ("add_background", {"color": [1, 1, 0.8]}),
        ("resize_pages", {"target_size": "A4"}),
        ("impose_nup", {"nup": 2}),
        ("reorder", {"page_order": [1, 0]}),
    ],
)
def test_same_path_rebuild_reports_success(tmp_path, mode, extra):
    src = _pdf(tmp_path / "s.pdf", 2)
    _ok(mode, file_path=src, output_path=src, **extra)
    with fitz.open(src) as doc:
        assert "KEEPME" in "".join(str(p.get_text()) for p in doc)


@pytest.mark.parametrize("fmt", ["png", "jpg", "webp", "bmp", "tiff"])
def test_every_image_format_is_written(tmp_path, fmt):
    _ok("convert_to_img", file_paths=[_pdf(tmp_path / "s.pdf")], output_dir=str(tmp_path / "o"), fmt=fmt, dpi=72)
    files = list((tmp_path / "o").rglob("*.*"))
    assert len(files) == 1 and files[0].stat().st_size > 0
    from PySide6.QtGui import QImage

    assert not QImage(str(files[0])).isNull()


@pytest.mark.parametrize(
    ("mode", "extra"),
    [
        ("split", {"page_range": "1"}),
        ("split_by_pages", {"split_mode": "each"}),
        ("split_by_pages", {"split_mode": "range", "ranges": "1-2"}),
    ],
)
def test_split_does_not_overwrite_existing_files(tmp_path, mode, extra):
    src = _pdf(tmp_path / "s.pdf", 2)
    out = tmp_path / "o"
    out.mkdir()
    _ok(mode, file_path=src, output_dir=str(out), **extra)
    first = sorted(out.iterdir())
    for path in first:
        path.write_bytes(b"mine")
    _ok(mode, file_path=src, output_dir=str(out), **extra)
    assert all(path.read_bytes() == b"mine" for path in first)
    assert len(list(out.iterdir())) == 2 * len(first)


def test_split_reports_skipped_ranges_and_single_error(tmp_path):
    src = _pdf(tmp_path / "s.pdf", 2)
    message = _ok(
        "split_by_pages", file_path=src, output_dir=str(tmp_path / "o"), split_mode="range", ranges="1,50-60"
    )
    assert "50-60" in message
    _w, events = _run("split", file_path=src, output_dir=str(tmp_path / "o"), page_range="abc")
    assert [kind for kind, _ in events] == ["error"]


def test_bookmark_split_keeps_front_pages(tmp_path):
    src = _pdf(tmp_path / "p.pdf", 3)
    doc = fitz.open(src)
    doc.set_toc([[1, "Chapter", 3]])
    marked = str(tmp_path / "s.pdf")
    doc.save(marked)
    doc.close()
    out = tmp_path / "o"
    _ok("split_by_bookmarks", file_path=marked, output_dir=str(out))
    counts = []
    for path in sorted(out.iterdir()):
        with fitz.open(path) as part:
            counts.append(len(part))
    assert counts == [2, 1]


# --- 중복 판정·텍스트 변환 ----------------------------------------------


def test_dedupe_keeps_pages_with_small_difference(tmp_path):
    doc = fitz.open()
    for tag in ("same", "same", "other"):
        page = doc.new_page(width=400, height=600)
        page.draw_rect(fitz.Rect(50, 50, 350, 350), fill=(0.5, 0.5, 0.5))
        if tag == "other":
            page.draw_rect(fitz.Rect(300, 550, 302, 552), fill=(0, 0, 0))
    src = str(tmp_path / "s.pdf")
    doc.save(src)
    doc.close()
    out = str(tmp_path / "o.pdf")
    _ok("dedupe_pages", file_path=src, output_path=out)
    with fitz.open(out) as res:
        assert len(res) == 2


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp949"])
@pytest.mark.parametrize("key", ["files", "file_path"])
def test_text_to_pdf_reads_common_encodings(tmp_path, encoding, key):
    path = tmp_path / "memo.txt"
    path.write_bytes("안녕하세요 메모".encode(encoding))
    out = str(tmp_path / "o.pdf")
    value = [str(path)] if key == "files" else str(path)
    _ok("text_to_pdf", output_path=out, **{key: value})
    with fitz.open(out) as doc:
        assert "안녕하세요" in str(doc[0].get_text()).replace("\n", " ")


def test_huge_page_range_is_clamped_quickly(tmp_path):
    from src.core.worker import WorkerThread

    worker = WorkerThread("split")
    assert worker._parse_page_range("1-3000000000", total_pages=3) == [0, 1, 2]
    assert worker._parse_page_range("3000000000-2", total_pages=3) == [2, 1]
