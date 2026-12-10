"""의존성 없는 PyMuPDF 확장 기능 회귀 테스트."""

from pathlib import Path
from threading import Lock
from unittest import mock

import pytest
from _deps import require_pymupdf, require_pyside6_and_pymupdf

from src.core.optional_deps import fitz
from src.core.worker_runtime.dispatch import get_operation_spec


def _text_pdf(
    path: Path, pages: list[str], *, title_sizes: list[float] | None = None
) -> None:
    doc = fitz.open()
    for i, text in enumerate(pages):
        page = doc.new_page(width=300, height=400)
        size = 11.0
        if title_sizes and i < len(title_sizes):
            size = title_sizes[i]
        page.insert_text((40, 60), text, fontsize=size)
    doc.save(str(path))
    doc.close()


def _blank_and_content_pdf(path: Path) -> None:
    doc = fitz.open()
    doc.new_page(width=200, height=200)
    page = doc.new_page(width=200, height=200)
    page.insert_text((20, 40), "KEEP")
    doc.new_page(width=200, height=200)
    doc.save(str(path))
    doc.close()


def test_new_operation_specs_registered():
    for mode in (
        "split_by_bookmarks",
        "remove_blank_pages",
        "dedupe_pages",
        "auto_bookmarks",
        "sanitize_pdf",
        "impose_nup",
        "convert_to_svg",
        "flatten_form",
        "redact_area",
        "list_layers",
        "set_layers",
        "text_to_pdf",
    ):
        spec = get_operation_spec(mode)
        assert spec is not None, mode
        assert spec.handler == mode


def test_remove_blank_pages(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _blank_and_content_pdf(src)

    worker = WorkerThread(
        "remove_blank_pages", file_path=str(src), output_path=str(out)
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.remove_blank_pages()

    assert not errors
    doc = fitz.open(str(out))
    try:
        assert len(doc) == 1
        assert "KEEP" in doc[0].get_text()
    finally:
        doc.close()


def test_dedupe_pages(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["A", "A", "B"])

    worker = WorkerThread("dedupe_pages", file_path=str(src), output_path=str(out))
    worker.dedupe_pages()

    doc = fitz.open(str(out))
    try:
        texts = [doc[i].get_text().strip() for i in range(len(doc))]
        assert texts == ["A", "B"] or (
            len(texts) == 2 and "A" in texts[0] and "B" in texts[1]
        )
    finally:
        doc.close()


def test_split_by_bookmarks(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out_dir = tmp_path / "parts"
    out_dir.mkdir()
    doc = fitz.open()
    for text in ["Ch1", "more1", "Ch2", "more2"]:
        page = doc.new_page(width=300, height=400)
        page.insert_text((40, 60), text)
    doc.set_toc([[1, "Chapter 1", 1], [1, "Chapter 2", 3]])
    doc.save(str(src))
    doc.close()

    worker = WorkerThread(
        "split_by_bookmarks",
        file_path=str(src),
        output_dir=str(out_dir),
        max_level=1,
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.split_by_bookmarks()

    assert not errors
    parts = list(out_dir.glob("*.pdf"))
    assert len(parts) == 2


def test_auto_bookmarks(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    doc = fitz.open()
    for title, body in (("Title One", "body text here"), ("Title Two", "more body")):
        page = doc.new_page(width=400, height=500)
        page.insert_text((40, 50), title, fontsize=18)
        page.insert_text((40, 90), body, fontsize=11)
    doc.save(str(src))
    doc.close()

    worker = WorkerThread("auto_bookmarks", file_path=str(src), output_path=str(out))
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.auto_bookmarks()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        toc = doc.get_toc()
        assert len(toc) >= 1
    finally:
        doc.close()


def test_sanitize_clears_metadata(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((40, 40), "hello")
    doc.set_metadata({"title": "Secret", "author": "Someone"})
    doc.save(str(src))
    doc.close()

    worker = WorkerThread("sanitize_pdf", file_path=str(src), output_path=str(out))
    worker.sanitize_pdf()

    doc = fitz.open(str(out))
    try:
        meta = doc.metadata or {}
        assert not (meta.get("title") or "").strip()
        assert not (meta.get("author") or "").strip()
    finally:
        doc.close()


def test_impose_nup_2(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["P1", "P2", "P3"])

    worker = WorkerThread("impose_nup", file_path=str(src), output_path=str(out), nup=2)
    worker.impose_nup()

    doc = fitz.open(str(out))
    try:
        assert len(doc) == 2  # 3 pages -> 2 sheets of 2-up
    finally:
        doc.close()


def test_crop_content_mode(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    doc = fitz.open()
    page = doc.new_page(width=500, height=700)
    page.insert_text((100, 120), "CONTENT", fontsize=20)
    doc.save(str(src))
    doc.close()

    worker = WorkerThread(
        "crop_pdf",
        file_path=str(src),
        output_path=str(out),
        crop_mode="content",
        content_pad=2,
    )
    worker.crop_pdf()

    doc = fitz.open(str(out))
    try:
        crop = doc[0].cropbox
        assert crop.width < 500
        assert crop.height < 700
    finally:
        doc.close()


def test_redact_area(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["SECRET DATA"])

    worker = WorkerThread(
        "redact_area",
        file_path=str(src),
        output_path=str(out),
        rects=[{"page": 1, "rect": [30, 40, 200, 80]}],
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.redact_area()
    assert not errors
    assert out.exists()


def test_protect_permissions_kwargs(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["x"])

    worker = WorkerThread(
        "protect",
        file_path=str(src),
        output_path=str(out),
        password="secret",
        permissions=["print", "accessibility"],
    )
    worker.protect()
    assert out.exists()
    assert out.read_bytes().startswith(b"%PDF-")


def test_flatten_form(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    doc = fitz.open()
    page = doc.new_page(width=300, height=300)
    widget = fitz.Widget()
    widget.field_name = "name"
    widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
    widget.rect = fitz.Rect(50, 50, 200, 80)
    widget.field_value = "Alice"
    page.add_widget(widget)
    doc.save(str(src))
    doc.close()

    worker = WorkerThread("flatten_form", file_path=str(src), output_path=str(out))
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.flatten_form()
    assert not errors, errors

    doc = fitz.open(str(out))
    try:
        widgets = list(doc[0].widgets() or [])
        assert widgets == []
    finally:
        doc.close()


def test_convert_to_svg(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out_dir = tmp_path / "svg"
    out_dir.mkdir()
    _text_pdf(src, ["SVG"])

    worker = WorkerThread("convert_to_svg", file_path=str(src), output_dir=str(out_dir))
    worker.convert_to_svg()
    svgs = list(out_dir.glob("*.svg"))
    assert len(svgs) == 1
    assert "<svg" in svgs[0].read_text(encoding="utf-8", errors="ignore").lower()


def test_visual_compare_detects_image_only_diff(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    left = tmp_path / "left.pdf"
    right = tmp_path / "right.pdf"
    report = tmp_path / "cmp.txt"

    def make(path: Path, color: int):
        doc = fitz.open()
        page = doc.new_page(width=200, height=200)
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 80, 40), 0)
        pix.clear_with(color)
        page.insert_image(page.rect, pixmap=pix)
        doc.save(str(path))
        doc.close()

    make(left, 40)
    make(right, 220)

    worker = WorkerThread(
        "compare_pdfs",
        file_path1=str(left),
        file_path2=str(right),
        output_path=str(report),
        compare_mode="visual",
        generate_visual_diff=False,
        visual_threshold=0.01,
    )
    worker.compare_pdfs()
    assert worker.result_payload.get("diff_count", 0) >= 1


@pytest.mark.parametrize("annot_type", ["rect", "circle", "line"])
def test_add_annotation_shape_types(tmp_path, annot_type):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["hello"])

    worker = WorkerThread(
        "add_annotation",
        file_path=str(src),
        output_path=str(out),
        page_num=0,
        annot_type=annot_type,
        text="shape note",
        point=[10, 10],
        rect=[10, 10, 100, 60],
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.add_annotation()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        annots = list(doc[0].annots() or [])
        assert len(annots) == 1
    finally:
        doc.close()


def test_add_annotation_invalid_rect_errors(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["hello"])

    worker = WorkerThread(
        "add_annotation",
        file_path=str(src),
        output_path=str(out),
        page_num=0,
        annot_type="rect",
        text="",
        point=[10, 10],
        rect=[10, 10, 10, 10],
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.add_annotation()

    assert errors
    assert not out.exists()


def test_sanitize_calls_scrub_with_options(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((40, 40), "hello")
    doc.set_metadata({"title": "Secret"})
    doc.embfile_add("note.txt", b"data")
    doc.save(str(src))
    doc.close()

    worker = WorkerThread("sanitize_pdf", file_path=str(src), output_path=str(out))
    with mock.patch.object(fitz.Document, "scrub", autospec=True) as scrub_mock:
        worker.sanitize_pdf()

    assert scrub_mock.call_count == 1
    scrub_kwargs = scrub_mock.call_args.kwargs
    assert scrub_kwargs.get("javascript") is True
    assert scrub_kwargs.get("attached_files") is True
    assert scrub_kwargs.get("reset_fields") is False

    doc = fitz.open(str(out))
    try:
        meta = doc.metadata or {}
        assert not (meta.get("title") or "").strip()
        assert doc.embfile_count() == 0
    finally:
        doc.close()


def test_sanitize_keeps_attachments_when_opt_out(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((40, 40), "hello")
    doc.embfile_add("note.txt", b"data")
    doc.save(str(src))
    doc.close()

    worker = WorkerThread(
        "sanitize_pdf",
        file_path=str(src),
        output_path=str(out),
        remove_attachments=False,
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.sanitize_pdf()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        assert doc.embfile_count() == 1
    finally:
        doc.close()


def test_scrub_helper_without_scrub_support():
    from src.core.worker_ops.cleanup.sanitize_nup import _scrub_with_pymupdf

    class OldDoc:
        pass

    assert (
        _scrub_with_pymupdf(OldDoc(), remove_attachments=True, remove_links=False)
        is False
    )


def test_merge_preserves_view_settings(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["P1", "P2"])
    staged = tmp_path / "staged.pdf"
    doc = fitz.open(str(src))
    doc.set_pagelayout("TwoColumnLeft")
    doc.set_pagemode("UseOutlines")
    doc.set_page_labels([{"startpage": 0, "prefix": "A-", "style": "D"}])
    doc.save(str(staged), garbage=4)
    doc.close()
    staged.replace(src)

    worker = WorkerThread("merge", files=[str(src)], output_path=str(out))
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.merge()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        assert doc.pagelayout == "TwoColumnLeft"
        assert doc.pagemode == "UseOutlines"
        labels = doc.get_page_labels()
        assert len(labels) == 1
        assert labels[0].get("prefix") == "A-"
    finally:
        doc.close()


def test_impose_nup_preserves_layout(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["P1", "P2"])
    staged = tmp_path / "staged.pdf"
    doc = fitz.open(str(src))
    doc.set_pagelayout("TwoColumnLeft")
    doc.set_page_labels([{"startpage": 0, "prefix": "A-", "style": "D"}])
    doc.save(str(staged), garbage=4)
    doc.close()
    staged.replace(src)

    worker = WorkerThread(
        "impose_nup", file_path=str(src), output_path=str(out), nup=2
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.impose_nup()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        assert doc.pagelayout == "TwoColumnLeft"
        assert doc.get_page_labels() == []
    finally:
        doc.close()


def test_pdf_info_reports_signature_status(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "info.txt"
    _text_pdf(src, ["hello"])

    worker = WorkerThread(
        "get_pdf_info", file_path=str(src), output_path=str(out)
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.get_pdf_info()

    assert not errors, errors
    text = out.read_text(encoding="utf-8")
    assert "없음" in text or "none" in text.lower()


def test_signature_helpers(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    worker = WorkerThread(
        "get_pdf_info",
        file_path=str(tmp_path / "x.pdf"),
        output_path=str(tmp_path / "y.txt"),
    )

    class StubSigned:
        def get_sigflags(self):
            return 3

    class StubOld:
        pass

    plain = fitz.open()
    plain.new_page()
    try:
        assert worker._doc_has_digital_signatures(plain) is False
    finally:
        plain.close()
    assert worker._doc_has_digital_signatures(StubSigned()) is True
    assert worker._doc_has_digital_signatures(StubOld()) is False

    warned = worker._append_signature_warning("done", StubSigned())
    assert warned.startswith("done")
    assert len(warned) > len("done")
    assert worker._append_signature_warning("done", StubOld()) == "done"


def test_flatten_unsigned_has_no_signature_warning(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    doc = fitz.open()
    page = doc.new_page(width=300, height=300)
    widget = fitz.Widget()
    widget.field_name = "name"
    widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
    widget.rect = fitz.Rect(50, 50, 200, 80)
    widget.field_value = "Alice"
    page.add_widget(widget)
    doc.save(str(src))
    doc.close()

    worker = WorkerThread("flatten_form", file_path=str(src), output_path=str(out))
    errors: list[str] = []
    finished: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.finished_signal.connect(lambda m: finished.append(m))
    worker.flatten_form()

    assert not errors, errors
    assert finished
    assert "서명" not in finished[0]
    assert "signature" not in finished[0].lower()


def test_incremental_save_same_path_uses_save_incr(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    _text_pdf(src, ["hello"])

    real_save_incr = fitz.Document.saveIncr
    with mock.patch.object(
        fitz.Document,
        "saveIncr",
        autospec=True,
        side_effect=lambda self: real_save_incr(self),
    ) as save_incr_mock:
        worker = WorkerThread(
            "add_annotation",
            file_path=str(src),
            output_path=str(src),
            save_mode="incremental",
            page_num=0,
            annot_type="text",
            text="same-path note",
            point=[10, 10],
        )
        worker.add_annotation()

    assert save_incr_mock.call_count == 1
    doc = fitz.open(str(src))
    try:
        assert len(list(doc[0].annots() or [])) == 1
    finally:
        doc.close()


def test_incremental_save_different_path_falls_back(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _text_pdf(src, ["hello"])

    real_save_incr = fitz.Document.saveIncr
    with mock.patch.object(
        fitz.Document,
        "saveIncr",
        autospec=True,
        side_effect=lambda self: real_save_incr(self),
    ) as save_incr_mock:
        worker = WorkerThread(
            "add_annotation",
            file_path=str(src),
            output_path=str(out),
            save_mode="incremental",
            page_num=0,
            annot_type="text",
            text="other-path note",
            point=[10, 10],
        )
        errors: list[str] = []
        worker.error_signal.connect(lambda m: errors.append(m))
        worker.add_annotation()

    assert not errors, errors
    assert save_incr_mock.call_count == 0
    doc = fitz.open(str(out))
    try:
        assert len(list(doc[0].annots() or [])) == 1
    finally:
        doc.close()


def _layered_pdf(path: Path) -> None:
    doc = fitz.open()
    doc.new_page()
    doc.add_ocg("L1")
    doc.add_ocg("L2")
    doc.save(str(path))
    doc.close()


def test_list_layers(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    _layered_pdf(src)

    worker = WorkerThread("list_layers", file_path=str(src))
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.list_layers()

    assert not errors, errors
    layers = worker.kwargs.get("result_layers") or []
    assert len(layers) == 2
    assert {layer["name"] for layer in layers} == {"L1", "L2"}
    assert all(layer["visible"] for layer in layers)


def test_list_layers_empty(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    _text_pdf(src, ["hello"])

    worker = WorkerThread("list_layers", file_path=str(src))
    worker.list_layers()

    assert worker.kwargs.get("result_layers") == []


def test_set_layers_toggle_off(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _layered_pdf(src)

    worker = WorkerThread(
        "set_layers", file_path=str(src), output_path=str(out), off=["L1"]
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.set_layers()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        ocgs = doc.get_ocgs() or {}
        xref_by_name = {info.get("name"): xref for xref, info in ocgs.items()}
        config = doc.get_layer() or {}
        off = list(config.get("off") or [])
        on = list(config.get("on") or [])
        assert xref_by_name["L1"] in off
        assert xref_by_name["L1"] not in on
        assert xref_by_name["L2"] in on
    finally:
        doc.close()


def test_set_layers_unknown_name_errors(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    src = tmp_path / "src.pdf"
    out = tmp_path / "out.pdf"
    _layered_pdf(src)

    worker = WorkerThread(
        "set_layers", file_path=str(src), output_path=str(out), off=["NOPE"]
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.set_layers()

    assert errors


def test_text_to_pdf_from_text(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    out = tmp_path / "out.pdf"
    worker = WorkerThread(
        "text_to_pdf",
        text="# 제목\n본문 안녕\n- 항목1\n- 항목2\n",
        output_path=str(out),
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.text_to_pdf()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        body = "\n".join(page.get_text() for page in doc)
        assert "제목" in body
        assert "안녕" in body
        assert "항목1" in body
    finally:
        doc.close()


def test_text_to_pdf_from_files(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    md = tmp_path / "in.md"
    md.write_text("## 머리말\n" + "긴 본문. " * 200, encoding="utf-8")
    out = tmp_path / "out.pdf"
    worker = WorkerThread(
        "text_to_pdf", files=[str(md)], output_path=str(out)
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.text_to_pdf()

    assert not errors, errors
    doc = fitz.open(str(out))
    try:
        assert len(doc) >= 1
        assert "머리말" in doc[0].get_text()
    finally:
        doc.close()


def test_text_to_pdf_empty_errors(tmp_path):
    require_pyside6_and_pymupdf()
    from src.core.worker import WorkerThread

    worker = WorkerThread(
        "text_to_pdf", output_path=str(tmp_path / "out.pdf")
    )
    errors: list[str] = []
    worker.error_signal.connect(lambda m: errors.append(m))
    worker.text_to_pdf()

    assert errors


def test_document_to_pdf_bytes_roundtrip(tmp_path):
    require_pymupdf()
    from src.core.worker_runtime.io import document_to_pdf_bytes

    src = tmp_path / "src.pdf"
    _text_pdf(src, ["memory hello"])

    doc = fitz.open(str(src))
    try:
        data = document_to_pdf_bytes(doc)
    finally:
        doc.close()
    assert len(data) > 100
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        assert "memory hello" in doc[0].get_text()
    finally:
        doc.close()


def test_extract_text_with_meta_pdf_bytes(tmp_path):
    require_pymupdf()

    from src.core.ai.cache import AICacheMixin
    from src.core.ai.extraction import AIExtractionMixin
    from src.core.ai.schemas import AISchemaMixin

    class FakeAI(AIExtractionMixin, AICacheMixin, AISchemaMixin):
        MAX_TEXT_LENGTH = 200000
        _text_cache: dict = {}
        _text_cache_lock = Lock()
        _TEXT_CACHE_MAX_BYTES = 8 << 20
        _text_cache_bytes = 0

    src = tmp_path / "src.pdf"
    _text_pdf(src, ["ai bytes target"])
    raw = src.read_bytes()

    ai = FakeAI()
    text_path, _meta_path = ai._extract_text_with_meta(str(src))
    text_bytes, _meta_bytes = ai._extract_text_with_meta("", pdf_bytes=raw)
    assert text_bytes == text_path
    assert "ai bytes target" in text_bytes
