# PyMuPDF 의존성 점검 문서

- 조사일: 2026-12-10 (UTC)
- 대상 코드베이스: `pdf-master` (데스크톱 PDF 유틸, PySide6 + PyMuPDF)
- 설치 확인 버전: `1.28.2`
- 선언: `pyproject.toml` → `PyMuPDF>=1.28`
- 조사 범위: `src/` 전체, `main.py`, `pdf_master.spec`, `tests/test_worker_pymupdf_extras.py` 등

이 문서는 PyMuPDF를 어디까지 잘 쓰고 있는지, 무엇을 안 쓰고 있는지,
그리고 의존성 관리 관점에서 모자란 부분을 정리한다.

## 반영 현황 (2026-12-10, v4.6.0)

- 완료: `scrub()` 통합(`sanitize_pdf`), 서명 감지·경고(평탄화·교정·위생·PDF 정보),
  병합·N-up 보기 설정 보존, 주석 `rect`·`circle`·`line` 지원과 UI 연결,
  의존성 상한(`PyMuPDF>=1.28,<2`), Tesseract 요구사항 문서화,
  라이선스 확인 메모([라이선스 메모](pymupdf-license-note.md)).
- 추가 완료(보류 해소, v4.6.0): 증분 저장(`save_mode="incremental"`,
  같은 파일 대상만 `saveIncr`, 불가 시 전체 저장 폴백), 레이어 조회·표시 설정
  (`list_layers`·`set_layers`), 텍스트 선택형 PDF 생성(`text_to_pdf`,
  Story 기반, 변환 탭 UI 포함), 문서 메모리 전달
  (`document_to_pdf_bytes`, AI 텍스트 추출 `pdf_bytes` 경로,
  AI 임시 복호의 바이트 경유 저장).
- 남은 제한: Gemini 파일 업로드가 경로 기반이라 AI 임시 파일 자체는 유지한다.
  업로드 API가 바이트를 받게 되면 임시 파일도 제거할 수 있다.
  레이어 UI(뷰어 연동 on/off 컨트롤)는 후속 작업으로 남긴다.

## 1. 의존성 정의와 로딩 전략

### 1.1 선언 위치

- `pyproject.toml`의 `dependencies`에 `PyMuPDF>=1.28`로 선언되어 있다.
- `ocr` 엑스트라는 비어 있고, 주석으로
  "시스템 Tesseract 바이너리 + (선택) PyMuPDF OCR 경로"라고 적혀 있다.
- `secure` 엑스트라의 `keyring`은 PyMuPDF와 직접 관련은 없다.

### 1.2 임포트 전략: `pymupdf` 우선, `fitz` 폴백

- 모든 제품 코드는 `fitz`를 직접 `import`하지 않고
  `src/core/optional_deps.py`가 노출하는 `fitz` 객체를 쓴다.
- `_load_fitz_module()`은 `pymupdf`를 먼저 시도하고,
  실패하면 구별명 `fitz`로 폴백한다.
- 레거시 `import fitz`가 콘솔리스 frozen 빌드에서
  deprecation 경고를 표준오류로 내서 죽는 문제를 피하려는 조치로 보이며,
  방향이 옳다.
- PyMuPDF가 없으면 `_MissingFitzProxy`가
  `Document`, `Matrix`, `Rect`, `Point`, `Pixmap`, `FileDataError`,
  `open`, 상수 일부를 흉내 내고 호출 시 `ModuleNotFoundError`를 낸다.
- `main.py`는 시작 시점에 이 프록시 상태를 검사해서
  사용자 안내 다이얼로그를 띄우고 종료한다.

### 1.3 패키징

- `pdf_master.spec`는 `collect_submodules('fitz')`와 `'fitz'`를
  `hiddenimports`에 넣는다.
- `src.core.optional_deps`를 명시적 hiddenimport로 유지하고 있어서
  중앙집중 경계 의도가 스펙에도 반영되어 있다.
- `qfluentwidgets`, `keyring`, `google.genai`와 같은 구조로 정리되어 있어
  PyMuPDF 취급이 특별 케이스가 아니라 일관된 패턴이다.

## 2. 활용 현황: 영역별 요약

아래 표는 "이 프로젝트가 제품 기능으로 실제로 쓰는가" 기준이다.
테스트 헬퍼에서만 쓰는 호출은 제외했다.

| 영역 | 상태 | 대표 호출 |
|---|---|---|
| 문서 열기·인증 | 전면 활용 | `fitz.open`, `is_encrypted`, `needs_pass`, `authenticate` |
| 원자적 저장 | 전면 활용 | `doc.save`, `garbage`, `deflate`, `clean`, `linear` 폴백 |
| 텍스트 추출 | 전면 활용 | `get_text("text"/"blocks"/"dict")`, `clip`, `search_for` |
| 테이블 추출 | 부분 활용 | `find_tables` + `getattr` 폴백 |
| OCR 경로 | 조건부 활용 | `get_textpage_ocr(dpi, language, full)` |
| 이미지 추출·최적화 | 전면 활용 | `get_images`, `extract_image`, `Pixmap(doc, xref)`, `tobytes("jpeg")`, `replace_image`, `xref_stream` |
| 렌더·미리보기 | 전면 활용 | `get_pixmap(Matrix)`, `get_svg_image` |
| 페이지 조작 | 전면 활용 | `insert_pdf`, `new_page`, `show_pdf_page`, `delete_page`, `move_page`, `fullcopy_page`, `copy_page_between_docs` |
| 기하 보정 | 기본 활용 | `set_rotation`, `set_cropbox`, 메타데이터 보존 |
| 텍스트 삽입 | 전면 활용 | `insert_text`, `insert_textbox`, CJK 폴백 포함 |
| 벡터 그리기 | 기본 활용 | `draw_line`, `draw_rect`, `draw_circle`, `draw_oval`, `new_shape().finish` |
| 하이라이트·마크업 | 전면 활용 | `add_highlight_annot`, `add_underline/squiggly/strikeout_annot`, `set_colors`, `update` |
| 리댁션 | 전면 활용 | `add_redact_annot`, `apply_redactions(images=...)` |
| 스티키·프리텍스트 | 기본 활용 | `add_text_annot`, `add_freetext_annot`, `set_info` |
| 잉크 서명 | 기본 활용 | `add_ink_annot`, `insert_image` 서명 |
| 링크 | 기본 활용 | `insert_link`, `get_links`, `delete_link`, `LINK_URI`, `LINK_GOTO` |
| 폼 읽기·채우기·평탄화 | 전면 활용 | `page.widgets()`, `widget.update()`, `doc.bake(widgets=True)` |
| 암호화·복호화 | 전면 활용 | `encryption=AES_256`, `permissions`, `authenticate` |
| 메타데이터·목차 | 전면 활용 | `metadata`, `set_metadata`, `get_toc`, `set_toc` |
| 첨부파일 | 전면 활용 | `embfile_count/info/get/add/del/names` |
| 위생 처리 | 수동 구현 | `set_metadata("")`, `del_xml_metadata`, `delete_annot/link`, `set_open_action(None)` |
| 목차 기반 분할·N-up | 전면 활용 | `show_pdf_page`, `new_page`, TOC 범위 계산 |
| 비교 diff | 전면 활용 | `get_text("blocks")`, `get_pixmap`, 오버레이 `draw_rect/insert_text` |
| 압축 | 전면 활용 | `garbage/deflate/clean`, `subset_fonts`, 이미지 다운샘플 |
| 썸네일·미리보기 | 전면 활용 | 저배율 `get_pixmap`, 종횡비 스케일 |

### 2.1 열기·인증·저장: 가장 잘 다듬어진 부분

- `_open_pdf_document()`가 `src/core/worker_runtime/mixin_access.py`에
  한 곳으로 모여 있다.
- 암호 문서는 `password` 인자 → `passwords` 딕셔너리 순으로 후보를 시도하고,
  실패하면 문서를 닫고 `err_wrong_pass` 계열 메시지를 낸다.
- 썸네일(`src/ui/thumbnail/document.py`),
  미리보기(`src/ui/window_preview/navigation.py`),
  텍스트박스 배치(`src/ui/tabs_advanced/markup_actions/textbox_impl/placement.py`)도
  같은 `is_encrypted` → `authenticate` 순서를 따른다.
- 저장은 `src/core/worker_runtime/io.py`의 `atomic_pdf_save()`로 일원화되어 있다.
  같은 디렉터리 임시파일 → `doc.save(tmp)` → `os.replace()` 순서라
  취소·충돌 시 원본이 반쯤 덮이는 사고를 막는다.
- `save_profiles.py`의 `fast/compact/web` 프로파일이
  `garbage/deflate/deflate_images/deflate_fonts/clean` 조합을 표준화한다.
- PyMuPDF 1.28에서 `linear`가 제거된 것을 이미 코드가 알고 있다.
  `doc.save()` 실패 시 `linear` 키만 빼고 재시도하는 폴백이
  `atomic_pdf_save()`에 들어 있다.

### 2.2 텍스트·탐색·테이블·OCR

- `extract_text`는 `get_text()` 기본형,
  `include_details`일 때 `get_text("dict")`의 폰트·크기·색상 분해,
  `use_ocr`일 때 `get_textpage_ocr` + `get_text("text", textpage=tp)`를 쓴다.
- OCR 실패는 페이지 단위로 세어 네이티브 레이어로 폴백하고,
  성공 페이지가 0이면 하드 실패로 보고한다.
  Tesseract 미설치·언어팩 누락을 조용히 넘기지 않는 처리는 잘 되어 있다.
- `find_tables`는 직접 임포트하지 않고
  `getattr(page, "find_tables", None)`으로 확인한 뒤 호출한다.
  구빌드·기능 제외 빌드에서 죽지 않게 한 방어이다.
- 검색 기반 기능(`highlight_text`, `add_text_markup`, 표·텍스트 검색)은
  모두 `page.search_for(search_term)`에 의존한다.
- 텍스트 박스 추출은 `page.get_text("text", clip=clip)`을 쓴다.

### 2.3 이미지: 추출부터 재인코딩까지 깊게 씀

- `extract_images`는 `page.get_images()` → `doc.extract_image(xref)`를 쓰고
  xref 중복 제거를 한다.
- `optimize_pdf_images()`는 이 프로젝트에서 PyMuPDF를 가장 깊게 쓰는 곳이다.
  `get_images(full=True)` 스캔, `get_image_rects(xref)` 표시 크기 추정,
  `fitz.Pixmap(doc, xref)` 로드, `csRGB/csGRAY` 변환,
  `tobytes("jpeg")`, `replace_image(xref, stream=...)`,
  원본 스트림 크기(`xref_stream`)와 비교해 이득이 없으면 유지까지 한다.
- 스마스크(`smask`) 이미지를 교체 대상에서 제외하는 것도
  투명 깨짐을 막는 올바른 선택이다.
- SVG는 페이지 단위 `get_svg_image()`를 그대로 파일로 쓴다.
- PNG/JPG 변환은 `Matrix(dpi/72)` → `get_pixmap()` →
  `atomic_pixmap_save()` 흐름이다.

### 2.4 페이지 합성·분할·회전·N-up

- 병합·삽입·분할은 `fitz.open()` 빈 문서 +
  `insert_pdf(doc[, from_page, to_page])` 패턴으로 통일되어 있다.
- 역순·회전은 `move_page`, `set_rotation(page.rotation + angle)`을 쓴다.
- N-up(`impose_nup`)와 시각 diff PDF는
  `new_page` + `show_pdf_page(fit, doc, page_index)` 조합이다.
- 기하 보정은 `set_cropbox`, 회전은 `set_rotation`까지만 쓴다.

### 2.5 주석·링크·도형·워터마크

- 커버하는 주석 생성 API는 다음과 같다.
  `add_text_annot`, `add_freetext_annot`,
  `add_highlight_annot`, `add_underline/strikeout/squiggly_annot`,
  `add_redact_annot`, `add_ink_annot`.
- `annot.update()`, `set_colors(stroke=...)`,
  스티키 노트의 `set_info(title, content)`까지 빠짐없이 호출한다.
- 도형은 `draw_line/draw_rect/draw_circle/draw_oval` 직접 그리기와
  `new_shape().draw_rect().finish()` 배경 패널 방식을 병행한다.
- 링크는 `insert_link` 딕셔너리 방식(`LINK_URI`, `LINK_GOTO`)을 쓰고,
  URI 스킴 검사와 goto 0-based 범위 검사를 한다.
- 워터마크 텍스트는 `Shape.insert_text`와 `page.insert_text`를
  회전·반복 배치와 함께 쓴다.

### 2.6 폼·보안·메타데이터·첨부

- 폼은 `page.widgets()` 순회 → `field_value` 대입 → `widget.update()`가 표준이다.
- 평탄화는 `doc.bake(annots=..., widgets=True)`를 쓰고,
  `bake`가 없는 빌드면 지원 불가 메시지를 낸다.
- 암호화는 AES-256 고정, 권한 비트 매핑은
  `security/ops.py`의 `_resolve_permissions()`가 담당한다.
- 메타데이터는 `doc.metadata` 읽기 → `set_metadata` 쓰기,
  목차는 `get_toc`/`set_toc([] 포함)`을 쓴다.
- 첨부는 `embfile_count/info/get/add/del/names`를 전부 쓴다.
  저장 경로 traversal 방지까지 되어 있다.

### 2.7 비교·정리·썸네일

- 텍스트 diff는 `get_text("blocks")` 박스 비교,
  시각 diff는 저해상도 `get_pixmap` 픽셀 비교 후
  diff PDF에 반투명 오버레이를 그린다.
- 빈 페이지 판정은 텍스트 길이 + `get_images` +
  `get_drawings` + 저해상도 픽셀 밝기·분산을 함께 본다.
- 중복 판정은 텍스트 정규화 + 픽셀 해시(`sha1`)이다.
- 썸네일·미리보기는 `Matrix(scale)` 저배율 렌더 후
  `QImage`로 변환한다.

## 3. 잘 활용하고 있는 점

1. **중앙집중 경계가 분명하다.**
   `optional_deps.fitz` → `_open_pdf_document` →
   `atomic_*_save`로 열기·인증·저장이 모여 있어서
   호출처가 PyMuPDF 버전 차이를 직접 신경 쓰지 않는다.
2. **원자적 저장이 기본값이다.**
   임시파일 후 교체, 취소 체크, 동일 경로 덮기 시 문서 닫고 재시도까지
   한 곳에서 처리한다.
3. **핵심 편집 루프를 전부 PyMuPDF 네이티브로 한다.**
   텍스트·이미지·페이지·주석·폼·보안·목차·첨부를
   외부 후처리 없이 한 라이브러리로 끝낸다.
4. **이미지 최적화가 성숙하다.**
   표시 크기 기반 다운샘플, JPEG 재인코딩 이득 비교,
   스마스크 제외는 단순 `garbage/deflate`보다 한 단계 위다.
5. **OCR·테이블의 기능 탐지를 한다.**
   `getattr` 존재 확인과 페이지 단위 폴백·집계가 있어서
   빌드 차이가 크래시로 번지지 않는다.
6. **보안 기본값이 보수적이다.**
   권한 해석에 접근성을 항상 포함하고, 첨부 추출 경로를 고정하며,
   AI 임시 복호 파일 권한을 제한한다.

## 4. 모자라거나 안 쓰고 있는 부분

아래는 설치된 `1.28.2`의 `Document`·`Page` API 목록과
`src/` 전수 검색을 대조한 결과다.
"미사용"은 코드에 호출이 없다는 뜻이며, 전부 도입하라는 뜻은 아니다.
우선순위별로 나눴다.

### 4.1 높음: 지금 구조에서 바로 이득이 있는 것

#### (1) `doc.scrub()`·`rewrite_images()` 미사용

- 위생 처리(`sanitize_pdf`)는 현재 수동 조합이다.
  메타데이터 비우기, `del_xml_metadata`, 첨부 삭제,
  주석·링크 순회 삭제, `set_open_action(None)`.
- PyMuPDF에는 같은 목적의 전용 API가 있다.
  `scrub()`는 자바스크립트·내장파일·주석·링크·폼·XMP 등을
  플래그로 일괄 제거하고, `rewrite_images()`는 이미지 정규화에 쓴다.
- 현 방식도 동작하지만, 숨은 벡터(자바스크립트 액션 잔재,
  폼 잔재, 대체 XMP 경로)가 남을 여지가 있다.
- 권장: `sanitize_pdf`에 `scrub` 가능 여부를 `hasattr`로 탐지하는
  경로를 추가하고, 기존 수동 경로를 폴백으로 남긴다.

#### (2) 증분 저장·`can_save_incrementally` 미사용

- 모든 저장이 전체 재작성(full rewrite)이다.
- 대용량 문서에 도장·주석 하나 추가할 때 비용이 크다.
- `can_save_incrementally()`, `saveIncr()`, `update_stream()` 계열을
  전혀 쓰지 않는다.
- 권장: 주석·링크·폼 값 같은 소규모 변경에 증분 저장 옵션을
  실험 플래그로 둔다. 단 원자적 저장과 충돌하므로
  `atomic_pdf_save`와 별도 경로로 분리해야 한다.

#### (3) 페이지 라벨·보기 설정 미사용

- `get_page_labels`·`set_page_labels`,
  `set_pagelayout`·`set_pagemode`를 쓰지 않는다.
- 표지+로마자(서문 i, ii + 본문 1, 2) 문서, 가로보기 기본값 문서에서
  목차 분할·병합 결과가 어색해질 수 있다.
- 권장: 병합·분할·N-up 시 원본 라벨·레이아웃을 유지할지 정책을 정한다.
  당장 UI가 없어도 메타데이터 보존처럼 자동 유지부터가 낫다.

#### (4) 폼 서명·검증 공백

- `get_sigflags()`, `is_form_pdf`, `need_appearances`를 쓰지 않는다.
- 전자서명 필드 존재 여부를 사용자에게 알려주지 않고,
  서명된 문서를 편집·평탄화하면 서명이 깨질 수 있다.
- 권장: 편집·리댁션·평탄화 전에 서명 플래그를 검사해
  경고를 내는 것부터 넣는다. 서명 생성 자체는 범위 밖으로 둔다.

#### (5) 주석 커버리지의 구멍

사용 중:

- 텍스트, 프리텍스트, 하이라이트, 밑줄·취소선·물결선,
  리댁션, 잉크, 스티키 노트.

미사용:

- `add_caret_annot`, `add_circle_annot`, `add_line_annot`,
  `add_polygon/polyline/rect_annot`, `add_file_annot`,
  `add_stamp_annot`, `add_widget`.
- 특히 도형 그리기는 `draw_*` 벡터로만 남고 주석이 아니라서
  나중에 이동·삭제·색 변경이 안 된다.
- 파일 첨부 주석(`add_file_annot`)은 문서 첨부(`embfile_add`)와 다른 기능인데
  UI에 없다.
- 권장: 도형 주석(`rect/circle/line`)부터 주석 API로 옮길지 정한다.
  벡터가 필요하면 현행 유지하되 문서에 의도를 남긴다.

### 4.2 중간: 제품 확장 시 고려할 것

#### (6) 레이어(OCG) 미지원

- `add_ocg`, `get_ocgs`, `get_layers`, `set_layer`,
  `get_oc`, `set_oc`, UI 설정 계열을 쓰지 않는다.
- CAD·일러스트 PDF의 레이어 on/off를 못 한다.
- 권장: 당장 편집보다 뷰어 표시 여부 조회부터가 현실적이다.

#### (7) 텍스트 정밀 API 미사용

- `get_text_words`, `get_text_selection`,
  `get_texttrace`, `cluster_drawings`, `get_cdrawings`,
  `get_bboxlog`를 쓰지 않는다.
- 현재 검색 하이라이트는 `search_for` 박스 단위라
  단어 경계·선택 영역 정밀 작업에 한계가 있다.
- 권장: 텍스트박스 교체·검색 하이라이트 정밀도를 손보기 전에는
  도입하지 말고, 필요해질 때 `get_text_words`부터 쓴다.

#### (8) 리플로·EPUB·HTML 삽입 경로 미사용

- `layout`, `is_reflowable`, `set_language`, `apply_css`,
  `insert_htmlbox`, `Story` 계열을 쓰지 않는다.
- HTML→PDF가 `images_to_pdf`의 `convert_to_pdf()` 경로밖에 없어서
  텍스트 선택이 안 되는 이미지형 PDF가 될 수 있다.
- 권장: 보고서·AI 결과물을 PDF로 내보낼 때
  텍스트 선택 가능한 경로가 필요하면 우선순위를 올린다.

#### (9) 저수준 xref 직접 조작은 의도적 미사용 — 유지 권장

- `xref_get_key`, `xref_set_key`, `update_object`,
  `xref_copy`, `get_new_xref` 등을 쓰지 않는다.
- `xref_stream` 읽기(크기 비교용)와 `replace_image`만 쓴다.
- 이는 잘한 것이다. 저수준 조작은 손상 위험이 크다.
- 권장: 현 상태 유지. 새 최적화가 필요해도 고수준 API 우선.

#### (10) 문서 메모리 직렬화 미사용

- `Document.tobytes()`를 쓰지 않고 항상 파일로 저장한다.
- 미리보기·AI 전달·테스트에서 메모리 전달이 필요할 때
  불필요한 임시파일이 생긴다.
- `Pixmap.tobytes("jpeg")`는 이미 쓰므로 패턴은 익숙하다.
- 권장: AI 전달(`ai/prepare.py`의 임시 복호 파일) 같은 곳에
  메모리 전달을 검토한다. 단 민감파일 잔재 관리와 함께 봐야 한다.

### 4.3 낮음: 당장 손대지 않아도 되는 것

- `journal_*` 버전 관리: 프로젝트 자체 undo가 파일 백업 방식이라 중복이다.
- `repair`·`is_repaired`: 손상 PDF 복구 UI가 없으므로 노출만 고민하면 된다.
- `get_page_fonts/images/xobjects` 세분화:
  `get_images`·`get_fonts`로 충분한 용도가 대부분이다.
- `set_artbox/bleedbox/trimbox`, `clean_contents`, `wrap_contents`:
  인쇄용 박스·콘텐츠 정규화가 필요해질 때만 본다.
- `to_html`, `get_displaylist`, `run`:
  뷰어 렌더 최적화나 HTML 내보내기가 생기기 전에는 불필요하다.

## 5. 의존성 관리 리스크

### 5.1 하한만 있고 상한이 없다

- `PyMuPDF>=1.28`은 하한 고정, 상한 없음이다.
- `linear` 제거(1.28) 같은 파괴적 변경이 또 오면
  다음 메이저에서 저장·렌더가 깨질 수 있다.
- 현재 코드는 `linear` 폴백, `getattr` 방어, `bake`·`find_tables` 존재
  확인 같은 내성이 있어서 즉사 가능성은 낮다.
- 그래도 상한 없는 선언은 재현성을 해친다.
- 권장: `PyMuPDF>=1.28,<2` 같은 상한을 두고,
  메이저 업그레이드는 별도 검증 후 올린다.
  또는 `uv.lock`·`requirements` 고정 중 하나를 도입한다.

### 5.2 OCR 외부 의존이 암묵적이다

- `ocr` 엑스트라가 비어 있고 Tesseract는 시스템 바이너리 의존이다.
- `get_textpage_ocr`이 있어도 Tesseract·언어팩이 없으면
  페이지 단위 실패 후 네이티브 폴백이 된다.
- 실패 메시지는 `err_ocr_unavailable`로 잘 전달된다.
- 모자란 점은 설치 안내가 코드 메시지에만 있고
  문서·의존성 선언에 Tesseract 요구사항이 없다는 것이다.
- 권장: README·에러 메시지에 필요한 Tesseract 버전과
  `kor+eng` 언어팩 요구를 명시한다.

### 5.3 라이선스 확인이 없다

- PyMuPDF는 AGPL 또는 상용 이중 라이선스다.
- 이 저장소 어디에도 라이선스 선택 근거가 문서화되어 있지 않다.
- 사내·배포용 바이너리(`pdf_master.spec`, PyInstaller onefile)라면
  AGPL 의무와 충돌할 여지를 확인해야 한다.
- 권장: 법무 확인 전에는 배포물에 라이선스 고지와
  소스 제공 의무 대응을 문서로 남긴다.
- 이 항목은 코드 수정이 아니라 배포 전 확인 사항이다.

### 5.4 별칭·버전 내성은 잘 되어 있다

- `pymupdf` 우선 임포트, `fitz` 폴백, 프록시, 시작 차단,
  `hasattr` 방어는 모두 긍정적이다.
- `_MissingFitzProxy`가 상수 일부를 0으로 두는 것은
  권한 비트 해석에만 영향을 주고, 실제 경로는 fitz 존재 시이므로
  실용상 문제는 없다.
- PyInstaller가 `fitz` 서브모듈을 수집하는 것도
  현재 임포트 전략과 맞는다.

## 6. 권장 액션

### 단기 (코드 몇 줄 ~ 한 함수)

1. 저장 상한 또는 잠금 도입: `PyMuPDF>=1.28,<2` 검토.
2. 서명 문서 경고: 편집·평탄화·리댁션 전에
   `get_sigflags()`가 있으면 조회하고 경고한다.
3. Tesseract 요구사항 문서화: 버전·언어팩·확인 명령을 README와
   OCR 에러 메시지에 연결한다.
4. 라이선스 대응 메모: 배포 형태별 AGPL 의무를 확인하고 기록한다.

### 중기 (기능 단위)

5. `sanitize_pdf` 강화: `scrub()` 존재 확인 후
   자바스크립트·내장파일·폼 잔재 제거 경로를 추가한다.
6. 증분 저장 실험: 주석·폼 값 같은 소규모 변경에
   `can_save_incrementally`/`saveIncr` 경로를 옵션으로 둔다.
7. 페이지 라벨·레이아웃 유지: 병합·분할·N-up 결과물의
   라벨·보기 모드를 원본에서 이어받는다.
8. 주석 API 정리: 도형을 벡터로 남길지 주석으로 바꿀지 정하고,
   `rect/circle/line` 중 최소 하나를 주석으로 제공한다.

### 장기 (제품 방향과 함께)

9. 레이어 표시 지원: 편집보다 뷰어 on/off부터.
10. 텍스트 선택형 HTML→PDF: AI 보고서·마크다운 내보내기가
    이미지형이 아니라 선택 가능한 PDF가 되게 한다.
11. 메모리 전달: AI·미리보기 임시파일을 줄이는 데
    `Document.tobytes()`를 검토한다.

## 부록 A. API 커버리지 매트릭스 (발췌)

`1.28.2` 실측 `dir()` 기준, 제품 코드 사용 여부.

| Document API | 사용 |
|---|---|
| `open`, `close`, `save` | 예 |
| `authenticate`, `is_encrypted`, `needs_pass` | 예 |
| `metadata`, `set_metadata`, `del/set_xml_metadata` | 예 |
| `get_toc`, `set_toc` | 예 |
| `insert_pdf`, `new_page`, `delete_page`, `move_page`, `fullcopy_page`, `copy_page` | 예 |
| `convert_to_pdf` (이미지→PDF 경로) | 예 |
| `embfile_*` 전 계열 | 예 |
| `subset_fonts` | 예 |
| `bake` | 예 |
| `set_open_action` | 예 (위생 제거용) |
| `xref_stream`, `replace_image` | 예 |
| `scrub`, `rewrite_images` | 아니요 |
| `can_save_incrementally`, `saveIncr` | 아니요 |
| `get/set_page_labels`, `set_pagelayout/pagemode` | 아니요 |
| `add_ocg`, `get_ocgs`, `get_layers`, `set_layer` 계열 | 아니요 |
| `get_sigflags`, `is_form_pdf`, `need_appearances` | 아니요 |
| `journal_*` | 아니요 |
| `tobytes` (문서) | 아니요 |
| `layout`, `is_reflowable`, `apply_css`, `set_language` | 아니요 |
| `repair`, `is_repaired`, `is_dirty` | 아니요 |

| Page API | 사용 |
|---|---|
| `get_text`, `search_for`, `get_textbox` | 예 |
| `get_pixmap`, `get_svg_image` | 예 |
| `get_images`, `extract_image` (문서 경유), `get_image_rects` | 예 |
| `get_fonts`, `get_drawings` | 예 |
| `find_tables` | 예 (폴백 있음) |
| `get_textpage_ocr` | 예 (폴백 있음) |
| `insert_text`, `insert_textbox`, `insert_image`, `insert_font` | 예 |
| `insert_link`, `get_links`, `delete_link` | 예 |
| `widgets`, `set_rotation`, `set_cropbox` | 예 |
| `draw_line/rect/circle/oval`, `new_shape` | 예 |
| `add_text/freetext/highlight/underline/strikeout/squiggly/redact/ink_annot` | 예 |
| `apply_redactions`, `delete_annot`, `annots`, `first_annot` | 예 |
| `show_pdf_page` | 예 |
| `get_text_words/selection/trace`, `cluster_drawings`, `get_cdrawings` | 아니요 |
| `add_caret/circle/line/polygon/polyline/rect/file/stamp_annot`, `add_widget` | 아니요 |
| `insert_htmlbox`, `write_text` | 아니요 |
| `set_artbox/bleedbox/trimbox`, `clean_contents` | 아니요 |
| `delete_image`, `update_link` | 아니요 |

## 부록 B. 주요 호출 위치 인덱스

- 의존성 선언: [pyproject.toml](pyproject.toml)
- 중앙 임포트 경계: [optional_deps.py](src/core/optional_deps.py)
- 시작 차단: [main.py](main.py)
- 열기·인증: [mixin_access.py](src/core/worker_runtime/mixin_access.py)
- 원자적 저장: [io.py](src/core/worker_runtime/io.py)
- 저장 프로파일: [save_profiles.py](src/core/worker_runtime/save_profiles.py)
- 보안·권한: [security/ops.py](src/core/worker_ops/security/ops.py)
- 폼: [form/ops.py](src/core/worker_ops/form/ops.py)
- 텍스트·PDF 정보: [extract/text_info.py](src/core/worker_ops/extract/text_info.py)
- 테이블: [extract/search_tables.py](src/core/worker_ops/extract/search_tables.py)
- 첨부: [extract/attachments.py](src/core/worker_ops/extract/attachments.py)
- 이미지 최적화: [_pdf_helpers_impl/image_optimize.py](src/core/worker_ops/_pdf_helpers_impl/image_optimize.py)
- 위생·N-up: [cleanup/sanitize_nup.py](src/core/worker_ops/cleanup/sanitize_nup.py)
- 빈·중복 판정: [cleanup/helpers.py](src/core/worker_ops/cleanup/helpers.py)
- 합성: [compose/ops.py](src/core/worker_ops/compose/ops.py)
- 변환: [transform/convert.py](src/core/worker_ops/transform/convert.py)
- 압축·메타: [transform/compress_meta.py](src/core/worker_ops/transform/compress_meta.py)
- 비교 시각 diff: [compare/visual_diff.py](src/core/worker_ops/compare/visual_diff.py)
- 주석 CRUD: [annotation/annotations_crud.py](src/core/worker_ops/annotation/annotations_crud.py)
- 하이라이트·마크업: [annotation/highlight_markup.py](src/core/worker_ops/annotation/highlight_markup.py)
- 도형·링크: [annotation/shapes_links.py](src/core/worker_ops/annotation/shapes_links.py)
- 썸네일: [thumbnail/document.py](src/ui/thumbnail/document.py),
  [thumbnail/loader.py](src/ui/thumbnail/loader.py)
- 패키징: [pdf_master.spec](pdf_master.spec)
- 회귀 테스트: [test_worker_pymupdf_extras.py](tests/test_worker_pymupdf_extras.py)

