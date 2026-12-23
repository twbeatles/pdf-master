# PDF Master - Claude AI 가이드

> 이 문서는 PDF Master 프로젝트를 Claude AI가 이해하고 효과적으로 지원할 수 있도록 작성된 가이드입니다.

---

## Current Behavior Notes

- SOLID split Round 3 (2026-09-20): `annotation/textbox.py` → `textbox_impl/` (single/batch/replace/extract + args/base), `compare/ops.py` → text/visual/report 단계 믹스인 + 오케스트레이션 facade, `worker_runtime/mixin.py` → mixin_payload/progress/files/access/run + 합성 facade; public import·mode·kwargs 불변, `WorkerHost`에 `_preflight_inputs` 선언 추가.
- PyMuPDF deep-util pass (v4.5.6): `compress` can downsample/re-encode images and subset fonts (`compact`/`web`); cleanup package (`cleanup_ops` facade) covers blank/dedupe pages, bookmark split, auto TOC, sanitize, and N-up; crop supports `content` mode; `redact_area`, `flatten_form`, encrypt `permissions`, compare `visual`/`both`, and `convert_to_svg` are registered Worker modes with Advanced/Security UI.
- SOLID split (2026-07-21): large worker domains live under `worker_ops/{annotation,extract,cleanup,page,transform,compare}/` with thin `*_ops.py` facades; settings/constants/undo use `_*-impl` packages; progress UI under `ui/progress/`.
- SOLID split (2026-08-03): `tabs_advanced/markup_actions/` (annotations/redact/shapes_links/textbox + `deps`); Worker `annotation/highlight_markup.py` + `annotation/textbox.py` under `markup.py` facade; `preview_widget` mixins (`document_api`/`navigation`/`zoom`/`search_panel`/`theme_api`/`interaction_overlays`) composed in thin `widget.py`. Public imports `actions_markup`, `WorkerAnnotationMarkupMixin`, `ZoomablePreviewWidget` unchanged.
- SOLID split Round 2 (2026-08-05): UI `markup_actions/textbox_impl/`; Worker `textbox_helpers` + `compare/helpers`; thumbnail `grid_*` mixins; `text_placement_geometry`; tab_builders `edit_sections/`·`markup_sections/`; Worker `ai|batch|compose|form|security` packages + `_pdf_helpers_impl/` facades. Public import paths and mode/kwargs contracts unchanged.
- SOLID Round 2 cleanup: `PreviewWidgetHost`/`ThumbnailGridHost`; `interaction_{region,placement,queue}`; `window_worker/success|fail`; `file_selection`→drop_zone/file_selector; `tabs_basic/security_impl`; `misc_sections`. `tabs_ai/actions.py` remains single-file (monkeypatch/`__module__` contract). ToastWidget/WorkerThread surface stays on `main_window_worker.py`.
- 2026-07-22 PROJECT_AUDIT follow-up: `src/core/temp_cleanup.py` sweeps `pdf_master_ai_*` / `.pdf_master_*` orphans on startup/shutdown/cancel/force-terminate; thumbnail loader signals use sender guard; AI `retry_with_backoff` sleeps in slices and does not retry cancel; blank/dedupe/sanitize UI confirm dialogs; cancel cleanup uses only `created_output_paths` (no mtime heuristic); `list_annotations` OperationSpec is `output_kind=text`; batch encrypt tip documents default permissions; chat session create is single-flight per cache key.
- 2026-07-27 PROJECT_AUDIT follow-up: functional audit SSOT is `PROJECT_AUDIT.md` (validation tests no longer require legacy FUNCTIONAL audit files); AI tab unlocks encrypted PDFs via preview password then Worker temp decrypt; `merge` fails when zero pages survive; AI chat `_get_or_create_chat` propagates `cancel_check` to upload; batch encrypt exposes permission checkboxes; blank/dedupe confirm dialogs show dry-run removal estimates; preview **drag region select** for `redact_area` (`src/ui/preview_widget/region_select.py` + `ZoomablePreviewWidget.set_region_select_mode`).
- 2026-07-31 positioned text insert: Advanced Edit `insert_textbox` supports preview drag placement (shared region-select overlay), W/H, CJK (`insert_font` embed) / Base-14 fonts, opacity, 90°-step rotation, align, layer; `_region_select_target` isolates redact vs textbox consumers.
- 2026-08-03 preview focus + textbox editor UX: `F11` cycles normal→focus→fullscreen (`window_preview/focus.py` + `fullscreen_host.py`, `Ctrl+F11` direct fullscreen); Esc steps placement→region→fullscreen→focus; overlay move/resize/nudge/click-place + double-click/F2 inline edit; multiline content; same-path apply (confirm) + keep placing; multi-box queue with pinned `file_path` (`insert_textboxes`) and **queue ghost overlay** on preview; experimental region replace (`replace_text_in_rect` redact hard-fail) with **`extract_text_in_rect` Worker** fill; session state in `TextboxEditorSession`. Audit follow-up: post-flag clear on fail/cancel, busy disables focus-bar/fullscreen actions, partial queue failure message.
- 2026-08-04 PROJECT_AUDIT follow-up: batch watermark CJK via `_write_textbox_content`/`text_needs_cjk` + fontsize/opacity UI; strict `parse_page_range` invalid-token hard-fail; `insert_textbox` outside-page hard-fail; AI chat `html.escape`; settings `save_chat_histories` / `notify_mode` / `clear_pending_on_cancel` (Preferences menu); compare scroll report (`window_worker/compare_report.py`); `extract_text(use_ocr=…)` OCR path; AI temp ACL (chmod+icacls) + stream cancel `stream.close`; `is_pdf_encrypted` → `bool|None`. Regression: `tests/test_audit_2026_08_04_followup.py`.
- 2026-08-05 PROJECT_AUDIT residual follow-up: chat **partial** HTML escape + cancel 중 partial 차단; `WorkerRuntimeMixin._is_pdf_encrypted` 삼상(`bool|None`) 복구; OCR 0성공 hard-fail + 부분 폴백 메시지; AI 요약/채팅 공용 `_consume_stream_chunks` (cancel 시 close); 강제 종료 스윕 로그; 채팅 디스크 저장 프라이버시 안내; AI temp ACL 실패 가시화; 첨부 `MAX_ATTACHMENT_SIZE`(100MB); 썸네일 로더 wait 1s; OCR 체크박스 tip. Regression: `tests/test_audit_2026_08_05_followup.py`.
- 2026-08-05 PROJECT_AUDIT **Quality Track B** follow-up: `AIService.shutdown_executor` clears text cache + `closeEvent` call; scrub `api_key`/passwords on finalize/cancel/pending queue (AI rehydrate via `get_api_key`); `get_pdf_info` i18n; FITZ missing startup dialog; undo skip when source > `UNDO_BACKUP_MAX_SOURCE_BYTES` (200MB); FALLBACK⊆catalog smoke; structure budget for body modules. SSOT: `PROJECT_AUDIT_QUALITY.md`. Regression: `tests/test_audit_2026_08_05_quality_followup.py`.
- 2026-08-05 Quality Track B **Phase 3**: AI ops split (`temp_acl`/`prepare`/`handlers` + thin facade); compare `pixel_diff_ratio` helper; thumbnail `ThumbnailPixmapLru` (path+mtime+page); monkeypatch SSOT `src/ui/contracts/monkeypatch_surfaces.py`. Regression: `tests/test_monkeypatch_contracts.py`, `tests/test_thumbnail_pixmap_lru.py`.

- The main right-side preview is wired through `src/ui/zoomable_preview.py`, not a plain `QLabel`, so zoom/pan/page navigation and preview print are part of the real runtime path.
- Preview print now renders through the Qt print pipeline; it no longer delegates to `os.startfile(..., "print")` or `lpr`.
- Thumbnail entry points in the AI and rotate flows are preview-synchronized: if they target a different PDF, preview is switched first and encrypted PDFs reuse the preview password session.
- Preview rerendering is resize-aware: splitter moves and panel resizes request a fresh render instead of leaving a stale scaled pixmap.
- `resize_pages` preserves aspect ratio and fit-centers the original page content on the destination paper size.
- Auto-generated outputs for `convert_to_img` and `extract_text` use collision-safe stems (`name`, `name__2`, `name__3`, ...).
- `compare_pdfs` uses sequence-based line diffing and the Advanced tab can optionally generate a visual diff PDF.
- Page-targeted worker modes share a strict page resolver; `-1` last-page sentinel is reserved for signature insertion flows.
- Directory-output cancellations roll back only files tracked in `kwargs["created_output_paths"]`, not the whole output folder; single-file cancel also removes only tracked created outputs (mtime-based delete removed).
- Single-input/single-output mutation modes can save back onto the original path; preview closes that document before the worker starts and restores it after success/fail/cancel.
- The preview search/bookmark side panel is collapsible, `Ctrl+F` opens the search tab and focuses the query field, and same-path restore reuses captured preview view state.
- Preview file watching now tracks both the active PDF and its parent directory so external atomic replace flows can auto-reload after a bounded retry window.
- Preview page setup and print preview are intentionally split: page setup persists layout state, while each print preview dialog uses a fresh `QPrinter`.
- Compression now routes through central save profiles (`fast`, `compact`, `web`) instead of ad-hoc quality flags.
- Markdown extraction now supports `auto/native/text` mode plus front matter, page marker, and asset placeholder toggles.
- AI chat clearing is scoped to the currently selected PDF path and also clears the in-memory SDK chat session for that PDF.
- Output save/folder dialogs reuse `settings["last_output_dir"]` and update it after a successful selection.
- Undo/Redo is snapshot-based: restore `before_backup_path` on undo and `after_backup_path` on redo instead of re-running the worker.
- Updated worker completion/error messages in the AI/batch/annotation/extract flows are keyed through the i18n catalogs.
- Worker preflight now enforces one-of output contracts through `required_any_kwargs` and rejects non-PDF headers through shared validation.
- Frozen/package verification uses `main.py --smoke` and `scripts/package_smoke.ps1`; Gemini File API live testing remains opt-in through environment variables.
- Compatibility facades remain stable after the 2026-05-13 split: `ai_service.py`, `_pdf_impl.py`, `widgets.py`, `thumbnail_grid.py`, `zoomable_preview.py`, `styles.py`, and `tabs_advanced/builders.py` re-export implementations from smaller packages.
- Batch mode rejects unsupported `operation` values and missing `watermark`/`encrypt` options at preflight and handler boundaries instead of silently copying source PDFs.
- `remove_annotations` checks cancellation at each page loop; `search_text` rejects blank `search_term` at preflight and handler boundaries.
- `set_ui_busy` disables tabs, output-folder button, app shortcuts (`_app_shortcuts`), and the File > Open menu action while a worker is running.
- Pending worker requests are stored in `_pending_workers` FIFO queue; `run_worker` waits up to 3s before finalize and defers when the previous thread is still running.
- `global_exception_handler` in `main.py` uses i18n catalog keys for uncaught exception dialogs.

---

## 📌 프로젝트 개요

**PDF Master v4.7.0**는 PySide6 기반의 올인원 PDF 편집 데스크톱 애플리케이션입니다.

| 항목 | 내용 |
|------|------|
| **언어** | Python 3.15+ |
| **UI 프레임워크** | PySide6 |
| **PDF 처리** | PyMuPDF (fitz) |
| **AI 기능** | Google Gemini API (google-genai) |
| **빌드 도구** | PyInstaller |

---

## 📂 프로젝트 구조

```
pdf-master/
├── main.py
├── .editorconfig
├── pdf_master.spec
├── pyproject.toml
├── pyrightconfig.json
├── requirements-dev.txt
├── scripts/
│   └── package_smoke.ps1
├── typings/
├── README.md
├── README_EN.md
├── CLAUDE.md
├── GEMINI.md
└── src/
    ├── core/
    │   ├── ai/                    # Gemini service client/cache/schema/session/prompt modules
    │   ├── ai_service.py          # compatibility facade
    │   ├── optional_deps.py        # fitz/keyring optional dependency boundary
    │   ├── _typing.py              # worker mixin host contracts
    │   ├── constants.py            # facade → _constants_impl/
    │   ├── _constants_impl/        # 상수 values 패키지
    │   ├── i18n.py                 # TranslationManager facade
    │   ├── i18n_catalogs/          # KO/EN base catalog + facade
    │   ├── pdf_validation.py       # shared PDF size/header validation
    │   ├── settings.py             # facade → _settings_impl/
    │   ├── _settings_impl/         # defaults/normalize/persistence/api_key
    │   ├── undo_manager.py         # facade → _undo_impl/
    │   ├── _undo_impl/             # ActionRecord + UndoManager
    │   ├── worker.py               # QThread facade
    │   ├── worker_runtime/         # 공통 runtime (mixin_payload/progress/files/access/run + mixin 합성 facade)
    │   └── worker_ops/             # 실제 Worker 기능 구현 (도메인 패키지 + facade)
    │       ├── _pdf_impl.py        # compatibility shim
    │       ├── annotation/         # watermark/markup/redaction/signatures …
    │       │   └── textbox_impl/   # single/batch/replace/extract + args/base (textbox.py facade)
    │       ├── annotation_ops.py   # thin facade
    │       ├── extract/            # text/bookmarks/attachments/markdown …
    │       ├── extract_ops.py
    │       ├── cleanup/            # blank/dedupe/sanitize/n-up/bookmarks
    │       ├── cleanup_ops.py
    │       ├── page/ + page_ops.py
    │       ├── transform/ + transform_ops.py
    │       ├── compare/ + compare_ops.py  # text_diff/visual_diff/report + ops.py facade
    │       ├── form/ + form_ops.py      # Round 2 package + facade
    │       ├── compose/ + compose_ops.py
    │       ├── security/ + security_ops.py
    │       ├── batch/ + batch_ops.py
    │       ├── ai/ + ai_ops.py          # temp_acl/prepare/handlers + thin facade
    │       ├── _pdf_helpers_impl/ + _pdf_helpers.py
    │       └── pdf_ops.py               # compatibility shim
    └── ui/
        ├── _typing.py                   # MainWindowHost + PreviewWidgetHost + ThumbnailGridHost
        ├── contracts/                   # monkeypatch SSOT (Track B)
        ├── main_window.py
        ├── main_window_config.py
        ├── main_window_tabs_basic.py     # 호환 shim
        ├── main_window_tabs_advanced.py  # 호환 shim
        ├── main_window_tabs_ai.py        # 호환 shim
        ├── main_window_core.py           # 호환 shim
        ├── main_window_preview.py        # 호환 shim
        ├── main_window_worker.py         # run_worker/on_success 등 (Toast monkeypatch 계약)
        ├── main_window_undo.py           # 호환 shim
        ├── tabs_basic/                  # security_impl/ + security.py facade 등
        ├── tabs_advanced/
        │   ├── markup_actions/          # annotations/redact/shapes_links/textbox + textbox_impl/
        │   ├── actions_markup.py        # public facade
        │   ├── textbox_session.py       # 큐·후처리 세션 상태
        │   └── tab_builders/            # edit_sections/ markup_sections/ misc_sections/
        ├── tabs_ai/                     # actions.py 단일 유지 (monkeypatch 계약)
        ├── common_widgets/              # drop_zone + file_selector + file_selection facade
        ├── preview_widget/              # shell + mixins + interaction_{region,placement,queue}
        │   ├── text_placement.py + text_placement_geometry.py
        │   ├── queue_overlay.py
        │   └── region_select.py
        ├── thumbnail/                   # grid shell + grid_* + pixmap_lru
        ├── theme/
        ├── window_core/
        ├── window_preview/              # focus.py, fullscreen_host.py, panel, document…
        ├── window_worker/               # lifecycle + success.py + fail.py
        ├── window_undo/
        ├── progress/                    # overlay + spinner 구현
        ├── progress_overlay.py          # thin facade
        ├── styles.py
        ├── thumbnail_grid.py
        ├── widgets.py
        └── zoomable_preview.py
```

---

## 🔧 핵심 모듈 설명

### 1. `main.py` - 애플리케이션 진입점

```python
# 주요 기능
- setup_logging()        # 로깅 설정 (~/.pdf_master.log)
- global_exception_handler()  # 전역 예외 처리
- main()                 # QApplication 실행
```

- **HiDPI 지원**: `QT_ENABLE_HIGHDPI_SCALING` 환경변수 설정
- **PyInstaller 호환**: `sys._MEIPASS` 경로 처리

---

### 2. `src/core/worker.py` + `src/core/worker_ops/*` - PDF 작업 스레드

`WorkerThread` 클래스는 모든 PDF 작업을 백그라운드에서 처리합니다.
현재 구조는 `worker.py`가 QThread facade를 유지하고, 공통 실행 로직은 `worker_runtime/*`, 실제 작업 구현은 `worker_ops/*`로 분리됩니다.

#### 주요 시그널
```python
progress_signal = pyqtSignal(int)      # 진행률 (0-100)
finished_signal = pyqtSignal(str)      # 완료 메시지
error_signal = pyqtSignal(str)         # 에러 메시지
```

#### 지원 작업 모드 (mode)
| 모드 | 설명 | 메서드 |
|------|------|--------|
| `merge` | PDF 병합 | `merge()` |
| `convert_to_img` | PDF → 이미지 | `convert_to_img()` |
| `extract_text` | 텍스트 추출 | `extract_text()` |
| `split` | PDF 분할 | `split()` |
| `delete_pages` | 페이지 삭제 | `delete_pages()` |
| `rotate` | 페이지 회전 | `rotate()` |
| `watermark` | 텍스트 워터마크 | `watermark()` |
| `protect` | PDF 암호화 | `protect()` |
| `compress` | PDF 압축 | `compress()` |
| `images_to_pdf` | 이미지 → PDF | `images_to_pdf()` |
| `add_page_numbers` | 페이지 번호 삽입 | `add_page_numbers()` |
| `add_stamp` | 스탬프 추가 | `add_stamp()` |
| `ai_summarize` | AI 요약 | `ai_summarize()` |
| `ai_ask_question` | AI PDF 채팅 (v4.5) | `ai_ask_question()` |
| `ai_extract_keywords` | AI 키워드 추출 (v4.5) | `ai_extract_keywords()` |
| `draw_shapes` | 도형 그리기 (v4.5) | `draw_shapes()` |
| `add_link` | 하이퍼링크 추가 (v4.5) | `add_link()` |
| `insert_textbox` | 텍스트 상자 삽입 (v4.5+) | `insert_textbox()` |
| `insert_textboxes` | 텍스트 상자 일괄 삽입 (큐) | `insert_textboxes()` |
| `replace_text_in_rect` | 영역 텍스트 교체 (redact+insert) | `replace_text_in_rect()` |
| `extract_text_in_rect` | 영역 클립 텍스트 추출 (memory) | `extract_text_in_rect()` |
| `copy_page_between_docs` | 페이지 복사 (v4.5) | `copy_page_between_docs()` |
| `replace_page` | 페이지 교체 (v4.5.3 UI 노출) | `replace_page()` |
| `set_bookmarks` | 북마크 설정 (v4.5.3 UI 노출) | `set_bookmarks()` |
| `add_annotation` | 주석 추가 (v4.5.3 UI 노출) | `add_annotation()` |
| `get_form_fields` | 양식 필드 감지 | `get_form_fields()` |
| `list_attachments` | 첨부 파일 목록 조회 | `list_attachments()` |
| `extract_attachments` | 첨부 파일 추출 | `extract_attachments()` |
| `add_freehand_signature` | 프리핸드 서명 삽입 | `add_freehand_signature()` |
| `split_by_bookmarks` | 북마크 기준 분할 (v4.5.6) | `split_by_bookmarks()` |
| `remove_blank_pages` | 빈 페이지 제거 (v4.5.6) | `remove_blank_pages()` |
| `dedupe_pages` | 중복 페이지 제거 (v4.5.6) | `dedupe_pages()` |
| `auto_bookmarks` | 자동 목차 (v4.5.6) | `auto_bookmarks()` |
| `sanitize_pdf` | 문서 위생 (v4.5.6) | `sanitize_pdf()` |
| `impose_nup` | N-up 임포지션 (v4.5.6) | `impose_nup()` |
| `redact_area` | 영역 교정 (v4.5.6) | `redact_area()` |
| `flatten_form` | 양식 flatten (v4.5.6) | `flatten_form()` |
| `convert_to_svg` | SVG 내보내기 (v4.5.6) | `convert_to_svg()` |

#### v4.5.1 안정화 핵심 (2026-02-19)
- `run()` 시작 시 `_preflight_inputs()`를 통해 입력 파일 존재/크기를 선검증합니다.
- `_normalize_mode_kwargs()`를 통해 UI/Worker 간 kwargs 계약 차이를 런타임에서 정규화합니다.
- 다음 모드는 구/신 kwargs를 양방향으로 수용합니다:
  - `draw_shapes`
  - `add_link`
  - `insert_textbox`
  - `copy_page_between_docs`
  - `image_watermark`

#### v4.5.3 정책 업데이트 (2026-02-26)
- `batch(operation=watermark)`는 `insert_textbox` 기반으로 동작하며 파일별 실패 원인을 완료 메시지에 요약합니다.
- `copy_page_between_docs`는 무효/누락 `page_range`를 더 이상 묵시 폴백하지 않고 `error_signal`로 종료합니다.
- `add_link(link_type=goto)`는 Worker 경계에서 0-based 페이지 인덱스만 허용합니다.
- `extract_attachments`는 첨부 파일명을 정규화하고 출력 경로를 `output_dir` 하위로 강제합니다.
- `get_pdf_info/get_bookmarks/set_bookmarks/search_text/extract_tables/decrypt_pdf/list_annotations/add_annotation/remove_annotations/add_attachment/extract_attachments`는 `fitz.open()` 자원 정리를 `try/finally` 패턴으로 통일합니다.

#### v4.5.5 감사 후속 업데이트 (2026-05-13)
- `OperationSpec.required_any_kwargs`는 `output_path` 또는 `output_dir`처럼 one-of 필수값을 표현합니다.
- PDF/text/directory 출력 mode는 handler 진입 전 출력 계약을 검사하고, `ai_summarize`는 UI 메모리 결과가 가능하므로 `output_path` optional로 유지합니다.
- `src/core/pdf_validation.py`가 PDF 존재/크기/header 검증을 담당하며 UI file widget과 Worker preflight가 같은 함수를 사용합니다.
- `_pdf_impl.py`는 compatibility shim이며 Worker handler는 page/compare/form/extract/annotation/compose/transform domain module에 있습니다. public Worker mode 이름과 import facade는 유지됩니다.

#### 취소 처리
```python
def cancel(self):
    self._cancel_requested = True

def _check_cancelled(self):
    if self._cancel_requested:
        raise CancelledError()
```

---

### 3. `src/core/ai_service.py` + `src/core/ai/*` - Gemini AI 서비스

`src/core/ai_service.py`는 기존 import 경로를 위한 facade입니다. 실제 구현은 `src/core/ai/` 아래의 `client`, `config`, `cache`, `schemas`, `prompts`, `session`, `generation`, `service`, `errors` 모듈로 분리되어 있습니다.

#### 주요 클래스
```python
class AIService:
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash", timeout: int = 30)
    def summarize_pdf(self, pdf_path: str, language: str = "ko", style: str = "concise")
    def ask_about_pdf(self, pdf_path: str, question: str)
    def extract_keywords(self, pdf_path: str, max_keywords: int = 10, language: str = "ko")  # v4.5
    def validate_api_key(self) -> tuple[bool, str]
```

#### SDK 호환성
```python
# SDK: google-genai only
# File API upload + structured output + streaming partial callbacks
# no legacy fallback
```

#### 예외 클래스
- `AIServiceError` - 기본 예외
- `APIKeyError` - API 키 오류
- `APITimeoutError` - 타임아웃
- `APIRateLimitError` - Rate limit 초과

---

### 4. `src/core/settings.py` - 설정 관리

`settings.py`는 public import 호환 facade입니다. 구현은 `src/core/_settings_impl/`
(`config` / `defaults` / `normalize` / `persistence` / `api_key`)에 있습니다.

#### 저장 위치
- 설정 파일: `~/.pdf_master_settings.json`
- API 키: keyring (또는 설정 파일 폴백)

#### 주요 함수
```python
load_settings() -> dict          # 설정 로드
save_settings(settings) -> bool  # 설정 저장
get_api_key() -> str             # API 키 조회 (keyring 우선)
set_api_key(api_key: str) -> bool  # API 키 저장
reset_settings() -> bool         # 설정 초기화
```

#### 기본 설정
```python
DEFAULT_SETTINGS = {
    "theme": "dark",
    "language": "auto",
    "recent_files": [],
    "last_output_dir": "",
    "splitter_sizes": None,
    "window_geometry": None,
}
```

- `load_settings()` now normalizes `recent_files`, `chat_histories`, `splitter_sizes`, `theme`, `language`, `window_geometry`, `last_output_dir` on load.
- Stored UI chat history keys use `v2:{mtime_ns}:{normalized_path}` so a replaced PDF at the same path gets a separate conversation history.

### 타입 계약 파일 (v4.5.4)

- `src/core/_typing.py`
  - Worker 믹스인이 기대하는 signal/helper surface를 정의합니다.
  - v4.5.4 validation follow-up: `_resolve_page_index()` / `_record_created_output_path()` 계약이 포함됩니다.
  - v4.5.5 2026-04-27 follow-up: `_atomic_binary_save()` / `_open_pdf_document()` 계약이 포함됩니다.
- `src/core/optional_deps.py`
  - `fitz`, `keyring` optional import를 중앙화하고, 미설치 환경에서는 proxy/fallback으로 import-time 실패를 막습니다.
- `src/ui/_typing.py`
  - UI 믹스인이 접근하는 공통 위젯/헬퍼 surface를 정의합니다.
- 규칙
  - 믹스인에서 새 속성 접근을 추가하면 대응 `_typing.py`도 함께 갱신합니다.
  - 변경 후 `python -m pyright`를 기본 검증으로 실행합니다.
  - `fitz`/`keyring`는 직접 import하지 말고 `src/core/optional_deps.py` 경계를 우선 사용합니다.

---

### 5. `src/core/constants.py` - 상수 정의

```python
# 페이지 크기
PAGE_SIZES = {'A4': (595, 842), 'A3': (842, 1191), ...}

# 이미지 설정
DEFAULT_DPI = 200
THUMBNAIL_SIZE = 150
MAX_RENDER_DIMENSION = 8000

# 워터마크 기본값
WATERMARK_DEFAULTS = {
    'opacity': 0.3,
    'fontsize': 40,
    'rotation': 45,
    ...
}

# AI 서비스
AI_DEFAULT_TIMEOUT = 30
AI_MAX_TEXT_LENGTH = 30000
AI_MAX_RETRIES = 3
```

---

### 6. `src/core/undo_manager.py` - Undo/Redo 관리

```python
class ActionRecord:
    action_type: str      # 작업 유형
    description: str      # 설명
    before_state: dict    # 이전 상태
    after_state: dict     # 이후 상태
    undo_callback: Callable
    redo_callback: Callable

class UndoManager:
    def push(action_type, description, before, after, undo_fn, redo_fn)
    def undo() -> ActionRecord
    def redo() -> ActionRecord
    @property can_undo -> bool
    @property can_redo -> bool
```

- Current UI integration stores `before_backup_path` / `after_backup_path` / `target_path`.
- Undo coverage includes the single-input/single-output mutation set used by `main_window_worker.py`, including `resize_pages`, `insert_signature`, `highlight_text`, `add_sticky_note`, `add_ink_annotation`, `copy_page_between_docs`.

---

### 7. `src/core/i18n.py` - 다국어 지원

- **TranslationManager**: 싱글톤 번역 관리자
- **기능**:
  - `tm.get(key)`: 키 기반 번역 문자열 반환
  - `locale` 자동 감지 (KO/EN, v4.5.1: `getlocale + env fallback`)
  - 언어 설정 관리 (`language` setting)
- **리소스**: `TRANSLATIONS` 딕셔너리는 `i18n_catalogs/*`에서 로드됩니다.

---

### 8. `src/ui/main_window.py` - 메인 윈도우 조립

`PDFMasterApp`는 여러 믹스인으로 분리된 UI/기능 모듈을 조립합니다.

- `main_window.py`: QMainWindow 구성, `__init__`, `closeEvent`
- `main_window_config.py`: `APP_NAME`, `VERSION`, `AI_AVAILABLE` 등 상수
- `main_window_*.py`: 기존 import 경로 호환을 위한 shim
- `tabs_basic`, `tabs_advanced`, `tabs_ai`: 탭별 실제 구현 모듈
- `window_core`, `window_preview`, `window_worker`, `window_undo`: UI 공통/수명주기 실제 구현 모듈

---

### 9. `src/ui/styles.py` - 테마 스타일시트

#### 색상 팔레트
```python
class ThemeColors:
    PRIMARY = "#4f8cff"        # 메인 블루
    SUCCESS = "#10b981"        # 그린
    WARNING = "#f59e0b"        # 옐로우
    DANGER = "#ef4444"         # 레드

    DARK_BG = "#0a0e14"        # 다크 배경
    DARK_CARD = "#141922"      # 다크 카드
    LIGHT_BG = "#f8fafc"       # 라이트 배경
```

#### 스타일시트 변수
- `DARK_STYLESHEET` - 다크 테마 (프리미엄 글래스모피즘)
- `LIGHT_STYLESHEET` - 라이트 테마

#### 버튼 스타일 ID
| ID | 용도 |
|----|------|
| `actionBtn` | 주요 액션 (그린 그라데이션) |
| `secondaryBtn` | 보조 버튼 (아웃라인) |
| `dangerBtn` | 위험 작업 (레드) |
| `iconBtn` | 아이콘 전용 (36x36) |
| `ghostBtn` | 텍스트 전용 (투명) |
| `successBtn` | 성공 (그린) |
| `warningBtn` | 경고 (옐로우) |

---

### 10. `src/ui/widgets.py` - 커스텀 위젯

#### 주요 위젯
```python
class EmptyStateWidget(QWidget):
    """빈 상태 안내 UI"""
    actionClicked = pyqtSignal()

class DropZoneWidget(QWidget):
    """드래그 앤 드롭 영역"""
    fileDropped = pyqtSignal(str)

class FileSelectorWidget(QWidget):
    """파일 선택기 (드롭존 + 버튼 + 최근 파일)"""
    pathChanged = pyqtSignal(str)

class DraggableListWidget(QListWidget):
    """드래그 가능한 리스트"""
    itemsReordered = pyqtSignal(list)

class WheelEventFilter(QObject):
    """스핀박스/콤보박스 휠 스크롤 방지"""
```

#### 유틸 함수
```python
def is_valid_pdf(file_path: str) -> bool:
    """PDF 헤더 검증 (%PDF-)"""
```

---

### 11. `src/ui/progress_overlay.py` - 진행 오버레이

`progress_overlay.py`는 facade이며 구현은 `src/ui/progress/`
(`overlay.py`, `spinner.py`)에 있습니다.

```python
class ProgressOverlayWidget(QWidget):
    cancelled = pyqtSignal()

    def show_progress(title: str, description: str)
    def update_progress(value: int, description: str)
    def hide_progress()
    def set_theme(is_dark: bool)

class LoadingSpinner(QLabel):
    """이모지 기반 로딩 스피너"""
    def start()
    def stop()
```

---

### 12. `src/ui/thumbnail_grid.py` - 썸네일 그리드

```python
class ThumbnailLoaderThread(QThread):
    """백그라운드 썸네일 로딩"""
    thumbnail_ready = pyqtSignal(int, QPixmap)
    loading_complete = pyqtSignal()

class ThumbnailLabel(QFrame):
    """클릭 가능한 썸네일"""
    clicked = pyqtSignal(int)
    clickedWithModifiers = pyqtSignal(int, object)

class ThumbnailGridWidget(QWidget):
    """PDF 페이지 그리드 표시"""
    pageSelected = pyqtSignal(int)
    selectedPagesChanged = pyqtSignal(list)

    def load_pdf(pdf_path: str, password: str | None = None)
    def select_page(index: int)
    def set_active_page(index: int, emit_signal: bool = False)
    def get_selected_pages() -> list[int]
```

- 암호화 PDF 썸네일 로드는 grid 내부에서 별도 프롬프트를 띄우지 않습니다. preview가 먼저 인증한 뒤 `password`를 넘겨 같은 세션 상태를 재사용합니다.
- User-facing strings in `thumbnail_grid.py` are expected to come from `tm.get(...)`; runtime UI hardcoded-string smoke tests scan `src/ui` broadly with a small allowlist.

---

### 13. `src/ui/zoomable_preview.py` - 줌/패닝 미리보기

```python
class ZoomablePreviewWidget(QWidget):
    zoomChanged = pyqtSignal(float)
    pageChanged = pyqtSignal(int)
    printRequested = pyqtSignal()
    pageSetupRequested = pyqtSignal()

    def set_document(document: QPdfDocument | None, path: str = "")
    def capture_view_state() -> dict[str, object]
    def restore_view_state(state: dict[str, object] | None)
    def go_to_page(page_index: int)
```

- `QPdfDocument + QPdfView + QPdfSearchModel + QPdfBookmarkModel + QPdfPageNavigator` wrapper입니다.
- search/bookmark sidebar, print preview, page setup, page/zoom state restore를 위젯이 직접 담당합니다.
- same-path overwrite 복원, 암호 세션 재사용, external rewrite auto-reload는 이 preview 경로와 `window_preview/*` helper들이 함께 책임집니다.
- 예전 pixmap/control-mode 및 `renderRequested` 계약은 제거되었습니다.

---

## 🔐 보안 고려사항

1. **API 키 저장**: `keyring` 라이브러리 우선 사용, 불가 시 설정 파일 폴백
2. **PDF 검증**: `src/core/pdf_validation.py`에서 파일 크기와 헤더(`%PDF-`)를 공용 검증
3. **파일 크기 제한**: `MAX_FILE_SIZE = 2GB` (Worker preflight와 UI file widget이 같은 기준 사용)
4. **입력 검증**: 페이지 범위 문자열 길이 제한 (`MAX_PAGE_RANGE_LENGTH = 1000`)
5. **첨부 추출 경로 보호**: 파일명 정규화 + `output_dir` 하위 경로 강제
6. **링크 인덱스 정책**: Worker `goto` 타겟은 0-based 단일 정책

---

## 🧪 테스트 업데이트 (v4.5.5)

- canonical manifest: `pyproject.toml`
- 검증 환경 준비: `pip install -e .[dev]`
- 호환 shim: `requirements-dev.txt` -> `-e .[dev]`
- `python -m pyright` -> `0 errors`
- `python -m pytest -q` -> repo-local `.pytest_tmp` 사용 (opt-in Gemini smoke 1건 skip 가능). 기능 감사 SSOT: `PROJECT_AUDIT.md`
- `python -m build`
- `python -m PyInstaller pdf_master.spec --clean`
- `powershell -ExecutionPolicy Bypass -File scripts/package_smoke.ps1` -> clean `PYTHONPATH` PyInstaller + EXE `--smoke`
- `PDF_MASTER_GEMINI_FILE_API_SMOKE=1` + `GEMINI_API_KEY` -> Gemini File API 실연동 smoke opt-in
- `.gitignore`는 `build/`, `dist/`, `.pytest_tmp/`, `*.egg-info/`, `*.whl` 같은 검증/패키징 산출물을 기본적으로 제외합니다.
- UTF-8/BOM/U+FFFD/mojibake marker 회귀는 `tests/test_encoding_audit.py`가 검사
- `PyMuPDF` 미설치 환경에서는 PDF 엔진 의존 테스트만 skip되고, 나머지 회귀 테스트는 계속 실행

- `tests/test_ai_thumbnail_grid_flow.py`
  - AI 썸네일 grid의 preview 동기화/암호 세션 재사용 검증
- `tests/test_thumbnail_grid_runtime.py`
  - 암호화 PDF grid 로딩/완료 시그널/loader 정리 검증
- `tests/test_preview_print.py`
  - Qt 인쇄 페이지 범위 해석 및 렌더 경로 검증
- `tests/test_ai_service_cache.py`
  - File API fallback 제한, upload cache/chat session reuse, structured JSON parsing, fake SDK 계약, 텍스트 캐시 재사용 검증
- `tests/test_worker_preflight.py`
  - required kwargs/one-of output contract/PDF header 기반 preflight 검증
- `tests/test_i18n_runtime_widgets.py`
  - progress overlay/file widgets English runtime 문자열 검증
- `tests/test_ai_service_gemini_smoke.py`
  - Gemini File API summary/chat/keyword opt-in smoke 검증
- `tests/test_main_smoke.py`
  - `main.py --smoke` 초기화 종료 검증
- `tests/test_worker_structure_budget.py`
  - legacy facade line budget, public import path, Worker legacy alias 회귀 검증
  - SOLID 분할 후 도메인 패키지 심볼 surface 보존 검증
- `tests/test_worker_regression_modes.py`
  - Markdown 옵션 및 batch compress save profile 회귀 검증
- `tests/test_worker_cancel_regression.py`
  - `split`/양식/프리핸드 서명/추출·검색 page loop 취소 체크와 취소 시 출력 파일 미생성 회귀 검증
- `tests/test_worker_undo_modes.py`
  - Undo 대상 모드 확장과 비대상 모드 제외 검증
- `tests/test_output_dialog_state.py`
  - `last_output_dir` 기반 출력 다이얼로그 시작 경로/갱신 검증
- `tests/test_same_path_preview_restore.py`
  - same-path 저장 전 preview 해제 + 저장 후 preview 복원 검증
- `tests/test_undo_backup_flow.py`
  - Undo/Redo 스냅샷 복원 및 backup cleanup 검증
- `tests/test_worker_regression_modes.py`
  - `metadata_update`/`protect`/`decrypt_pdf`/`reorder`/`split_by_pages`/`extract_markdown` 검증
- `tests/test_ai_worker_ui_flow.py`
  - AI 요약/채팅/키워드 성공/실패 UI 흐름 검증
- `tests/test_close_shutdown_flow.py`
  - 종료 시 cooperative cancel/강제 종료 확인 흐름 검증
- `tests/test_worker_param_compat.py`
  - 고급 기능 kwargs 호환성 검증 (도형/링크/텍스트박스/페이지복사/이미지워터마크)
- `tests/test_worker_preflight.py`
  - 실행 전 입력 검증(fail-fast) 검증
- `tests/test_i18n.py`
  - 비권장 `locale.getdefaultlocale()` 미사용 경로 검증

### v4.5.2 추가 테스트 (2026-02-25)
- `tests/test_worker_markup_validation.py`
  - `add_text_markup` 유효/무효 입력 처리 검증
- `tests/test_worker_form_attachment_modes.py`
  - `get_form_fields`/`list_attachments` payload 및 UI 소비 경로 검증
- `tests/test_convert_format_options.py`
  - PDF→이미지 포맷 노출(`png/jpg/webp/bmp/tiff`) 및 프리셋 fallback 검증
- `tests/test_freehand_signature_ui_flow.py`
  - 프리핸드 서명 stroke 파싱/Worker 연결 검증
- `tests/test_ai_key_storage_path.py`
  - keyring 우선/파일 폴백 저장 경로 정책 검증
- `tests/test_page_index_policy.py`
  - UI 1-based 입력 정규화 검증
- `tests/test_i18n_ui_hardcoded_smoke.py`
  - runtime UI 전체 대상 allowlist 기반 하드코딩 문자열 및 i18n 키 누락 스모크 검증

### v4.5.3 추가 테스트 (2026-02-26)
- `tests/test_worker_batch_watermark.py`
  - 배치 워터마크 출력 생성 및 실패 파일 원인 요약 검증
- `tests/test_worker_copy_page_range_strict.py`
  - 페이지 복사 무효 범위 hard-fail 및 정상 범위 회귀 검증
- `tests/test_worker_attachment_extract_security.py`
  - 첨부 추출 파일명 정규화/중복 처리/출력 경로 고정 검증
- `tests/test_worker_resource_management_structure.py`
  - 대상 Worker 메서드의 `try/finally` 구조 검증
- `tests/test_link_index_policy.py`
  - 하이퍼링크 UI 1-based→Worker 0-based 변환 및 Worker strict 검증
- `tests/test_advanced_new_modes_ui_flow.py`
  - `replace_page`/`set_bookmarks`/`add_annotation` UI 액션 흐름 검증
- `tests/test_worker_rotate_selection.py`
  - 선택 페이지 회전과 전체 회전 회귀 검증
- `tests/test_rotate_selection_ui_flow.py`
  - 회전 탭 action payload/경고/미리보기 동기화 검증
- `tests/test_thumbnail_grid_selection.py`
  - 썸네일 `active page` / `selected pages` 분리 및 미리보기 연동 검증
- `tests/test_worker_ink_signature_runtime.py`
  - 잉크/프리핸드 서명 실제 annot 저장 및 마지막 페이지 sentinel 유지 검증
- `tests/test_worker_page_validation.py`
  - sticky note / blank page / duplicate strict page validation 검증
- `tests/test_worker_cancel_cleanup.py`
  - 디렉터리 출력 rollback + same-path/preexisting output 보호 검증
- `tests/test_validation_docs_config.py`
  - README/가이드/spec/감사 문서/검증 설정 정합성 검증
- `tests/_deps.py`
  - PyQt6/PyMuPDF 의존성 체크를 공용 helper로 통합
- 현재 워크트리 기준 `python -m pytest -q` (opt-in Gemini smoke skip 가능). 상세: `PROJECT_AUDIT.md`

### v4.5.6 PyMuPDF deep-util tests (2026-07-14)
- `tests/test_worker_deep_compress.py`
  - 이미지 다운샘플 압축 / 프로필 옵션 / 배치 compress 검증
- `tests/test_worker_pymupdf_extras.py`
  - blank/dedupe/bookmark split/auto TOC/sanitize/n-up/crop content/redact area/flatten/SVG/visual compare 검증

### v4.5.6 PROJECT_AUDIT follow-up tests (2026-07-15)
- `tests/test_ai_ops_cancel_and_encrypted.py`
  - AI cancel 재전파, 암호화 PDF passwords unlock, stream cancel_check
- `tests/test_audit_followup_stability.py`
  - blank-page 렌더 실패 유지, visual_error, set_bookmarks 검증, pending queue 상한

### v4.5.6 PROJECT_AUDIT follow-up tests (2026-07-22)
- `tests/test_audit_2026_07_22_followup.py`
  - temp_cleanup age/include_in_progress, retry interruptible cancel, list_annotations text spec,
    cancel cleanup without mtime delete, thumbnail stale-sender guard, chat create locks, i18n confirm keys

### v4.5.6 PROJECT_AUDIT follow-up tests (2026-07-27)
- `tests/test_region_select_mapping.py` / `tests/test_redact_drag_ui_flow.py`
  - 미리보기 드래그 영역 좌표 매핑 및 UI 모드 토글
- `tests/test_merge_all_skipped.py` — merge 0페이지 error
- `tests/test_ai_encrypted_ui_access.py` — 암호 PDF AI preview 인증 후 run_worker
- `tests/test_chat_session_cancel_check.py` — chat upload cancel_check 전파
- `tests/test_cleanup_dry_run_estimate.py` — blank/dedupe dry-run 카운트
- `tests/test_validation_docs_config.py` — `PROJECT_AUDIT.md` SSOT

### v4.5.6 positioned text insert tests (2026-07-31)
- `tests/test_textbox_drag_ui_flow.py`
  - 텍스트 상자 미리보기 드래그 시작/토글, 좌표 필드 반영, redact 타겟 교차 오염 방지
- `tests/test_worker_param_compat.py` (`insert_textbox` 확장)
  - rect/폰트 별칭(`couri`/`times`), CJK 한글 임베드, 기존 x/y 호환 회귀

### v4.5.5 audit follow-up tests (2026-06-24)
- `tests/test_worker_batch_unknown_operation.py`
  - 배치 미지원 operation silent copy 방지 및 preflight fail-fast 검증
- `tests/test_worker_batch_missing_option.py`
  - 배치 watermark/encrypt option 누락 fail-fast 검증
- `tests/test_worker_remove_annotations_cancel.py`
  - 주석 삭제 page loop 취소 시 출력 미생성 검증
- `tests/test_run_worker_pending_queue.py`
  - `_pending_workers` FIFO 큐 보존 검증
- `tests/test_set_ui_busy_shortcuts.py`
  - busy 중 단축키/파일 열기 메뉴 비활성화 검증
- `tests/test_worker_search_text_empty_term.py`
  - 빈 검색어 Worker/preflight reject 검증
- `tests/test_compare_scanned_pdf_limitation.py`
  - 텍스트-only compare 한계 스냅샷 검증

---

## 🚀 빌드 가이드

```bash
# 빌드 의존성
pip install PyInstaller

# 빌드 실행
python -m PyInstaller pdf_master.spec --clean

# clean env 패키지 smoke
powershell -ExecutionPolicy Bypass -File scripts/package_smoke.ps1

# 결과물
dist/PDF_Master_v4.5.8.exe (~30-40MB)
```

### 경량화 최적화
- 불필요한 PyQt6 모듈 제외 (WebEngine, Multimedia, 3D 등)
- UPX 압축 적용
- PDF to Word 기능 제거 (pdf2docx 의존성 삭제)

---

## 📋 코드 작성 가이드라인

### 1. 스레드 안전성
```python
# 올바른 예: 시그널 사용
self.worker.finished_signal.connect(self.on_success)

# 잘못된 예: 직접 UI 조작
# self.label.setText("완료")  # ❌ 메인 스레드에서만!
```

### 2. 리소스 관리
```python
# PDF 문서는 반드시 닫기
doc = fitz.open(path)
try:
    # 작업 수행
finally:
    doc.close()
```

### 3. 테마 동기화
```python
# 모든 커스텀 위젯에 set_theme() 구현
def set_theme(self, is_dark: bool):
    self._is_dark = is_dark
    self._apply_theme_style()
```

### 4. 진행률 표시
```python
for i, page in enumerate(pages):
    self._check_cancelled()  # 취소 확인
    # 작업 수행
    self.progress_signal.emit(int((i + 1) / len(pages) * 100))
```

---

## ⚠️ 알려진 제한사항

1. **AI 요약**: 최대 30,000자 텍스트 제한
2. **렌더링**: 최대 8000px 해상도 제한
3. **암호화된 PDF**: 일부 작업에서 복호화 필요
4. **대용량 파일**: 2GB 이상 처리 불가

---

## 🔧 디버깅 팁

1. **로그 파일**: `~/.pdf_master.log`
2. **테마 확인**: `self.settings['theme']` 값 확인
3. **작업 상태**: `self.worker.isRunning()` 체크
4. **메모리 누수**: PDF 문서 핸들 닫힘 확인

---

*이 문서는 PDF Master v4.7.0 기준으로 작성되었습니다. (2026-12-23)*

---

## 2026-09-20 SOLID 코드 분할 Round 3 Addendum

- `annotation/textbox.py`(382줄) → `textbox_impl/` 패키지: `single`/`batch`/`replace`/`extract` 믹스인 + `args`(rect·스타일
  3중복 파싱 통합)/`base`(공용 프리머티브) + 28줄 합성 facade. 배치 `w`/`h` 별칭 미지원·extract 기본값(0/0/100/50) 등
  기존 기본값 차이는 그대로 보존.
- `compare/ops.py`(339줄) → `text_diff`(라인 diff+블록 수집)/`visual_diff`(픽셀 측정+visual PDF)/`report`(리포트+payload)
  단계 믹스인 + 191줄 오케스트레이션 facade. `_legacy_compare_pdfs`·`compare_pdfs` surface 유지.
- `worker_runtime/mixin.py`(303줄) → `mixin_payload`/`mixin_progress`/`mixin_files`/`mixin_access`/`mixin_run` +
  30줄 합성 facade. `WorkerHost` 계약에 `_preflight_inputs` 선언 추가(믹스인 접근 규칙 준수).
- `tabs_ai/actions.py`·`main_window_worker.py`는 monkeypatch 계약상 단일 유지(분할 제외).
- public import 경로·Worker mode·kwargs 계약 불변. structure budget: `tests/test_worker_structure_budget.py`에
  신규 16개 예산 등록 + 얇아진 facade 상한 하향(textbox 450→60, compare/ops 420→240).
- 검증: `python -m pyright src/core src/ui` 0 errors; `python -m pytest -q` 330 collected / exit 0 / 1 skip
  (opt-in Gemini smoke).

## 2026-08-05 SOLID Round 2 코드 분할 Addendum

- 설계: `docs/superpowers/specs/2026-08-05-code-split-solid-round2-design.md` (이전 `2026-07-21` 설계 후속).
- Worker: `ai`/`batch`/`compose`/`form`/`security` 패키지 + thin `*_ops.py`; `_pdf_helpers_impl/`; `annotation/textbox_helpers.py`; `compare/helpers.py`.
- UI: `markup_actions/textbox_impl/`; tab_builders `edit|markup|misc_sections/`; thumbnail `grid_*` mixins; `text_placement_geometry`; `interaction_{region,placement,queue}`; `common_widgets` drop_zone/file_selector; `window_worker/success|fail`.
- pyright: `PreviewWidgetHost` / `ThumbnailGridHost` (cooperative `__init__`). `src/core`+`src/ui` 0 errors.
- 의도적 유지: `main_window_worker.py` ToastWidget/WorkerThread 모듈 monkeypatch; `tabs_ai/actions.py` 단일 파일 (`AI_AVAILABLE`/`__module__` 계약). 계약 SSOT: `src/ui/contracts/monkeypatch_surfaces.py`.
- public import·Worker mode·kwargs 불변. structure budget: `tests/test_worker_structure_budget.py`.
- 검증: `python -m pyright src/core src/ui`; `python -m pytest -q` (opt-in Gemini smoke skip 가능).

## 2026-08-05 Quality Track B Addendum

- 품질 감사 SSOT: `PROJECT_AUDIT_QUALITY.md` (기능 감사는 `PROJECT_AUDIT.md`).
- AI: text cache shutdown, stream `_consume_stream_chunks`, ops 분할 (`temp_acl`/`prepare`/`handlers`).
- Worker/UI: kwargs scrub, pending 큐 민감키 미저장, `get_pdf_info` i18n, FITZ 기동 가드, Undo 200MB 소스 스킵.
- Thumbnail: `pixmap_lru.ThumbnailPixmapLru` (path+mtime+page).
- 회귀: `tests/test_audit_2026_08_05_followup.py`, `tests/test_audit_2026_08_05_quality_followup.py`, `tests/test_monkeypatch_contracts.py`, `tests/test_thumbnail_pixmap_lru.py`.

## 2026-07-31 Positioned Text Insert Addendum

- 고급 탭 **편집 → 텍스트 상자 삽입**: 미리보기 드래그로 page/X/Y/W/H 자동 입력; 폰트(CJK/helv/cour/tiro)·투명도·회전(0/90/180/270)·정렬·레이어.
- Worker `insert_textbox`: CJK는 `fitz.Font("cjk")` 버퍼 임베드; Base-14 별칭 해석; `rotate` 90° 배수 정규화; empty text reject.
- 드래그 소비자 격리: `_region_select_target` (`redact` | `textbox`) — 공용 `regionSelected` 교차 오염 방지.
- 회귀: `tests/test_textbox_drag_ui_flow.py`, `tests/test_worker_param_compat.py` insert_textbox 확장.
- 검증: 변경 파일 pyright 0 errors; `python -m pytest -q` (opt-in Gemini smoke skip 가능).

## 2026-07-27 PROJECT_AUDIT Follow-up Addendum

- 기능 감사 SSOT: `PROJECT_AUDIT.md` (`tests/test_validation_docs_config.py`가 이를 강제).
- AI UI: 암호 PDF는 미리보기 인증 후 Worker `_prepare_ai_pdf_path` 경로 사용 (탭 하드 차단 제거).
- `merge`: 유효 페이지 0이면 `err_merge_no_pages`로 실패(빈 PDF 미저장).
- AI chat: `_get_or_create_chat(..., cancel_check=)` → upload 전파; 취소 시 네트워크 대기 오버레이 문구.
- 배치 encrypt: 권한 체크박스 UI → `permissions` kwargs.
- blank/dedupe: dry-run 예상 제거 페이지 수 확인 다이얼로그.
- **미리보기 드래그 영역 교정**: `RegionSelectOverlay` + 뷰포트↔PDF 포인트 매핑; 고급 탭「미리보기에서 영역 선택」→ `spn_redact_page`/`inp_redact_rect` 자동 입력.
- 회귀: `tests/test_region_select_mapping.py`, `tests/test_redact_drag_ui_flow.py`, `tests/test_merge_all_skipped.py`, `tests/test_ai_encrypted_ui_access.py`, `tests/test_chat_session_cancel_check.py`, `tests/test_cleanup_dry_run_estimate.py`.
- 검증: `python -m pyright` 0 errors; `python -m pytest -q` (opt-in Gemini smoke skip 가능).
- 잔여 로드맵: OCR optional extra, compare 인터랙티브 리포트 UI 고도화, SDK-level AI HTTP abort.

## 2026-07-22 PROJECT_AUDIT Follow-up Addendum

- `src/core/temp_cleanup.py`: `pdf_master_ai_*` / `.pdf_master_*` orphan 스윕 (기동·종료·취소·강제 terminate).
- 썸네일: `_is_active_loader_sender`로 ready/progress/complete 잔여 시그널 차단.
- AI: `retry_with_backoff` 분할 sleep + cancel 비재시도; chat session per-key single-flight create lock.
- UI: blank/dedupe/sanitize 확인 다이얼로그; 배치 암호 기본 권한 안내 문구.
- Worker: 취소 롤백 mtime 휴리스틱 제거; `list_annotations` → `output_kind=text`.
- 회귀: `tests/test_audit_2026_07_22_followup.py`.
- 검증: `python -m pyright` 0 errors; `python -m pytest -q` (opt-in Gemini smoke skip 가능).
- 후속: 2026-07-27 Addendum (드래그 교정 등).

## 2026-07-21 SOLID 코드 분할 Addendum

- Worker 대형 도메인: `annotation` / `extract` / `cleanup` / `page` / `transform` / `compare` 패키지 + thin `*_ops.py` facade.
- Core: `settings` → `_settings_impl/`, `constants` → `_constants_impl/`, `undo_manager` → `_undo_impl/`.
- UI: `progress_overlay` → `ui/progress/` facade. (preview/thumbnail 본체 단일 파일 유지는 당시 결정 — **2026-08-05 Round 2** 에서 grid/preview interaction 믹스인·Host 타입으로 추가 분할.)
- `main_window_worker.py`의 `run_worker`/`on_success` 등은 ToastWidget·WorkerThread 모듈 monkeypatch 계약 때문에 유지 (Round 2에서도 facade 메서드 유지, 본문은 `window_worker/success|fail`).
- public import 경로·mode 이름·kwargs 계약 불변. 설계: `docs/superpowers/specs/2026-07-21-code-split-solid-design.md` → Round 2: `2026-08-05-code-split-solid-round2-design.md`.
- 검증(당시 SOLID 분할 직후): 222 collected / 221 passed / 1 skip. 이후 기준선은 2026-07-22 이후 addendum·2026-08-05 Round 2.

## 2026-07-15 PROJECT_AUDIT Follow-up Addendum

- AI Worker: `cancel_check` 전 경로 전파, 취소 시 `CancelledError` 재전파로 `finished_signal` 차단.
- 암호화 PDF AI: preview `passwords` 인증 후 임시 비암호화 PDF로 File API/텍스트 추출, 완료 시 임시 파일 삭제.
- `remove_blank_pages`: pixmap 렌더 실패 시 빈 페이지로 간주하지 않음(페이지 유지).
- `compare_pdfs` visual 예외 → `visual_error` status + `visual_error_count` payload/요약 UI.
- `redact_area` UI 확인 다이얼로그; batch watermark/rotate 페이지 cancel; auto_bookmarks 스캔 cancel.
- batch encrypt: `_resolve_permissions` + optional owner/user kwargs; extract 리포트 i18n; pending queue 상한 8.
- 회귀: `tests/test_ai_ops_cancel_and_encrypted.py`, `tests/test_audit_followup_stability.py`.
- 검증 기준선(당시): `python -m pytest -q` → 219 collected / 218 passed / 1 opt-in Gemini smoke skipped.
- 현재 기준선은 2026-07-22 PROJECT_AUDIT Follow-up Addendum 참고.

## 2026-07-14 PyMuPDF Deep-Util Addendum

- `compress` deep path: profile-driven image optimize (`max_dpi`/`jpeg_quality`/`subset_fonts`) plus kwargs override; batch compress reuses the same path.
- `save` with `linear=True` falls back when the installed PyMuPDF build no longer supports linearisation.
- Domain cleanup surface lives under `src/core/worker_ops/cleanup/` with `cleanup_ops.py` facade mixed into `WorkerPdfOpsMixin`.
- Compare supports `compare_mode=text|visual|both` with pixel sampling for scanned/image-only pages.
- OCR remains intentionally out of scope until an optional-extra packaging design is approved.

## 2026-04-21 Stability Addendum

- AI result payloads now include `meta` fields for `source`, `truncated`, `page_focus_limit`, `fallback_pages_total`, `fallback_pages_used`, and `max_text_chars`.
- The AI tab UI now renders warning-capable meta labels for summary/chat/keyword results so fallback text extraction and truncation are visible to the operator.
- `AIService.clear_chat_session()` now clears both the chat session and the cached uploaded Gemini file for the currently selected PDF; LRU eviction and app shutdown also attempt best-effort remote delete.
- Worker-side text outputs now use atomic saves, batch outputs avoid case-insensitive filename collisions, and compare visual diff PDFs now show bidirectional block overlays with a legend.
- Undo snapshot failures are surfaced as "undo unavailable" warnings instead of silent degradation, and API key saves now require explicit consent before plaintext settings-file fallback.
- `pdf_master.spec`, `README.md`, `README_EN.md`, `CLAUDE.md`, and `GEMINI.md` are aligned around `pyproject.toml`, `requirements-dev.txt`, `python -m pyright`, `python -m pytest -q`, `python -m build`, and `python -m PyInstaller pdf_master.spec --clean`.

## 2026-04-27 Worker/AI/Compare Stabilization Addendum

- `split_by_pages` preflight is now aligned to the UI contract and no longer requires unsupported page-count chunking options.
- Stored AI chat histories use `path + mtime_ns` versioned keys; legacy path-only histories migrate once on load.
- AI tab actions are consolidated in `src.ui.tabs_ai.actions`; `actions_meta.py` remains only for compatibility.
- Worker PDF opening supports explicit password args plus `passwords={normalized_path: password}` mapping for preview password reuse.
- `compare_pdfs` now returns structured payload data and the UI presents a summary dialog after completion.
- Worker-side binary outputs now use atomic saves for image/attachment extraction and rollback tracking on cancellation.
- Packaging/docs and `.gitignore` are synced to cover `.pdf_master_*.tmp*` atomic-save temporary files.

## 2026-05-13 Functional Audit Follow-up

- `required_any_kwargs` makes output path/directory requirements explicit at dispatch/preflight time while leaving `ai_summarize` output-file optional.
- `src/core/pdf_validation.py` is the single source for PDF size/header validation used by Worker preflight and UI file widgets.
- Progress overlay and common file widget labels/tooltips are now i18n catalog keys and covered by runtime hardcoded-string smoke tests.
- `main.py --smoke` provides app initialization smoke coverage, and `scripts/package_smoke.ps1` performs clean `PYTHONPATH` PyInstaller build plus EXE smoke.
- `tests/test_ai_service_gemini_smoke.py` is opt-in and exercises Gemini File API summary, chat, and keyword payloads when `GEMINI_API_KEY` is provided.
- Worker handlers now live in domain modules, `AIService` lives under `src/core/ai/*`, and long UI/style/catalog files are split behind compatibility facades; public Worker mode names and import paths are unchanged.

## 2026-05-22 Audit Follow-up Hardening

- `PROJECT_AUDIT.md` is the current repo-local functional audit SSOT; docs tests require it and reject maintained docs that reference missing legacy `FUNCTIONAL_IMPLEMENTATION_AUDIT_*.md` files.
- `get_pdf_info`, `search_text`, `extract_tables`, and `list_annotations` check `_check_cancelled()` at each page-loop start before writing output files.
- `tests/test_worker_cancel_regression.py` covers those four modes and asserts cancelled runs do not leave result files behind.
- `tests/test_ai_service_cache.py` uses fake `google-genai` objects to validate upload cache reuse, generate/stream calls, chat creation/reuse, structured JSON parsing, and upload fallback without credentials.
- `pdf_master.spec`, README/README_EN/CLAUDE/GEMINI/roadmap, and `.gitignore` coverage were rechecked against the current codebase; no `.gitignore` rule change was required.
- Compare visual pixel mode shipped in v4.5.6; richer compare/report UI expansion and OCR engine support remain future product tasks.

## 2026-09-23 PROJECT_AUDIT Follow-up Addendum

- 기능 감사 SSOT `PROJECT_AUDIT.md`(2026-09-23)의 제안 전수 반영 (코드 수정).
- ISSUE-001: `.github/workflows/release.yml` 매니페스트 게시 단계에 `pull --rebase + push` 최대 3회·지수 백오프(5s·10s) 재시도.
- ISSUE-002: 조용한 자동 확인 실패를 상태바 1회성 힌트(`update_check_failed_hint`)로 표면화 + 마지막 실패 원인 저장(`_last_update_check_error`) — 수동 확인의 "최신 버전" 안내에 함께 표시; 조용한 실패 후 5분 뒤 1회 자동 재시도(`_schedule_silent_check_retry`).
- ISSUE-003: `stage_update`에 일시 네트워크 오류 재시도 2–3회(기본 3회·지수 백오프) + 실패 정리 유지; 서명/HTTPS 정책 오류는 재시도 제외.
- ISSUE-004: 실행 중 `run_worker` 요청의 모달 확인 제거 → FIFO 대기열 자동 추가 + 비모달 토스트/상태 표시(`msg_worker_queued_auto`).
- Gap: 만료 정책 표면화 — `days_until_expiry`/`manifest_expiry_status`(30일 임박 기준) + 제안 대화상자 만료 경고(`update_expires_soon`) + `docs/release-checklist.md`(365일 재발행 절차) + README/README_EN 업데이트 절; `build_update_manifest.py --expires-days`(기본 365).
- Gap: 업데이트 E2E — stage→교체→smoke→재기동/롤백 시뮬레이션 회귀 테스트 추가 (실제 EXE 없이 `apply_update` 경로 검증).
- Phase 3: `src/core/update_service.py` thin service로 `UpdateMixin`에서 네트워크·설치 로직 분리; 비-Windows 수동 확인은 `update_not_supported` 안내.
- 문서: `pdf_master.spec` 주석의 고정 버전(`v4.5.6`)을 `APP_VERSION` 단일 소스 기준으로 정정; CLAUDE/GEMINI Spec Kit 블록의 `.specify`·`specs/001-...` 포인터를 현재 트리(미초기화)에 맞게 정정.
- 회귀: `tests/test_audit_2026_09_23_followup.py`.
- 검증: `python -m pyright src/core src/ui` 0 errors; `python -m pytest -q` (opt-in Gemini smoke skip 가능).

<!-- SPECKIT-AGENT-GUIDE:START -->

## Spec Kit / Spec-Driven Development (AI 에이전트 필독)

> 이 블록은 GitHub Spec Kit 활성화 및 기능 명세 작업 결과를 AI 에이전트가 바로 쓰도록 정리한 안내입니다.
> 수정 시 마커 주석을 유지하세요. 스크립트/후속 세션이 이 구간을 갱신합니다.

### 이 저장소 상태

- **프로젝트**: `pdf-master`
- **Spec Kit 초기화**: 미초기화 (현재 트리에 `.specify/`·`specs/` 디렉터리가 없음 — 아래 포인터는 템플릿 예시)
- **에이전트 스킬**: Grok=True, Claude=True, Codex/Agy(.agents)=True
- **활성 기능 디렉터리**: 없음 (`specify init` 또는 `/speckit-specify` 실행 후 `.specify/feature.json` 포인터로 갱신)
- **기능 제목**: (활성 기능 없음 — 새 작업 시 specify→plan→tasks 순으로 생성)
- **산출물**: spec=`False`, plan=`False`, research/data-model/quickstart=`False`, tasks=`False`, converge=`False`

### 에이전트가 먼저 읽을 파일

1. `specs/<id>/spec.md` — 무엇을/왜 (사용자 스토리, FR, 성공 기준; 활성 기능이 생기면 경로로 교체)
2. `specs/<id>/plan.md` — 기술 컨텍스트·구조 결정
3. `specs/<id>/tasks.md` — 실행 가능 작업 목록 (`[x]`=이미 있음, `[ ]`=잔여)
4. `specs/<id>/research.md`, `data-model.md`, `quickstart.md`, `contracts/` — 설계 보조
5. `.specify/feature.json` — 현재 활성 feature path (초기화 전에는 존재하지 않음)
6. `.specify/memory/constitution.md` — 원칙(템플릿이면 advisory)

### 권장 워크플로 (스킬 / 슬래시 커맨드)

| 단계 | 커맨드 (Grok/Claude 등) | 산출 |
|------|-------------------------|------|
| 원칙 | `/speckit-constitution` | `.specify/memory/constitution.md` |
| 명세 | `/speckit-specify` | `specs/<id>/spec.md` |
| 계획 | `/speckit-plan` | `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md` |
| 작업 | `/speckit-tasks` | `tasks.md` |
| 구현 | `/speckit-implement` | 코드 (tasks 순서) |
| 갭점검 | `/speckit-converge` | `tasks.md` 에 Phase Convergence **append-only** |

- Codex skills 모드: `$speckit-specify` 형태일 수 있음
- 스킬 파일: `.grok/skills/speckit-*/SKILL.md`, `.claude/skills/speckit-*/SKILL.md`

### 작업 규칙 (에이전트)

1. **새 기능/큰 변경 전** 활성 `spec.md`·`tasks.md` 를 읽고, 없으면 specify→plan→tasks 순으로 만든다.
2. **구현은 tasks.md 체크리스트**를 따른다. 완료 시 `- [ ]` → `- [x]`.
3. **`/speckit-converge` 는 tasks.md 를 rewrite 하지 않는다** — 잔여 갭만 하단 Phase 로 append.
4. brownfield 프로젝트는 상당 기능이 이미 있을 수 있다. 중복 구현 전에 코드·`[x]` 태스크를 확인한다.
5. 웹/데스크톱 패리티 등 **out-of-scope Assumptions** 는 새 feature 로 분리하는 것을 선호한다.
6. 기본 integration 은 **grok** 이며, 동일 레포에 claude / codex / agy 스킬도 multi-install 되어 있을 수 있다.

### 빠른 경로 예시

```text
# 현재 기능 파악
read specs/001-pdf-master-release-ux/spec.md
read specs/001-pdf-master-release-ux/tasks.md
# 잔여 구현
/speckit-implement   # 또는 tasks.md 의 [ ] 항목만 수행
# 구현 후 갭 재점검
/speckit-converge
```

### 관련 링크

- Spec Kit: https://github.com/github/spec-kit
- 로컬 CLI: `specify` (uv tool, 버전은 `specify version`)

<!-- SPECKIT-AGENT-GUIDE:END -->

## 2026-09-27 Fluent Redesign Addendum

- SSOT `DESKTOP_UI_DESIGN_RULES.md` 준수, 설계안 `docs/fluent-redesign-design.md` (PyQt6 유지·기능 무손실).
- 토대: `src/ui/design_tokens.py` (spacing/typography/semantic color/창 클램프) + `src/ui/fluent_theme.py`
  (qfluentwidgets optional 브리지: Theme.AUTO·darkdetect·watcher·Mica off). 미설치면 no-op.
- 선택 의존성 `pyproject [fluent]` (`PyQt6-Fluent-Widgets>=1.6`, `darkdetect>=1.8`) + `pdf_master.spec` 가드 collect.
- 배선: `main.py` PassThrough rounding + Fluent setup, `main_window.py` availableGeometry 클램프,
  `window_core/theme.py` settings→Fluent 동기화. 시각 변화 없음이 P1 정상.
- 회귀: `tests/test_fluent_design_foundation.py`. 검증: `python -m pyright`, `python -m pytest -q`.

## 2026-09-27 Fluent Redesign P2–P4 Addendum

- 셸: `src/ui/tab_shell.py` `TabShell` (nav=NavigationInterface 레일/pivot=Pivot + QStackedWidget,
  미설치면 QTabWidget 폴백) + `add_tab()` 공용 헬퍼 (테스트 스텁의 순수 QTabWidget과 `icon=` 충돌 방지).
  MSFluentWindow는 splitter/미리보기/포커스 구조와 충돌하므로 미사용 — 설계안 §2 참조.
- 컴포넌트: `src/ui/fluent_widgets.py` 별칭 (Q-철자 섀도잉; Primary/Danger/Warning/EditableComboBox 역할 분리).
  `typings/`의 `__getattr__` 전용 PyQt6 스텁은 별명(`as`) import를 해석하지 못하므로 동명 import + 대입 사용.
- 테마 분리: Fluent 활성 시 레거시 전역 QSS 미적용 → `src/ui/theme/native.py` 스코프드 시트만 적용
  (타입 셀렉터가 Fluent 서브클래스/내부 Qt 자식을 관통해 외관을 깨고 누적 시 크래시 유발).
  DARK/LIGHT 문자열은 폴백·계약 테스트용으로 유지.
- 경계: `FileSelectorWidget` 버튼은 Qt 유지 (Fluent 버튼 + deleteLater + 전역 재폴리시 누적 시
  access violation 실측) — `tests/test_fluent_shell_boundary.py`가 클래스 계약으로 고정.
- 회귀: `tests/test_fluent_shell_boundary.py` (TabShell 표면·폴백·라이프사이클).
  검증: `python -m pyright src/core src/ui` 0 errors, `python -m pytest -q` exit 0.

## 2026-09-27 Fluent 바인딩 가드·레일·스위트 안정화 Addendum

- 셸이 레일로 변경: `TabShell(mode="nav")` = `NavigationInterface` + `QStackedWidget`
  (좌측 레일, 하단 도움말/정보는 `add_action_item`), `mode="pivot"` = `Pivot` +
  `QStackedWidget` (Advanced 서브탭). `NavigationItemPosition.BOTTOM` 하단 배치.
- 바인딩 가드(§1.1 실행 강제): `is_fluent_available()`이 dist(PySide6 변형 부재·
  PyQt6 변형 존재) + 위젯 베이스(PyQt6 `QWidget` 서브클래스)까지 확인. 불충족 시
  전체 Qt 폴백. 두 Fluent 변형은 `qfluentwidgets/` 경로를 공유하므로 동시 설치·
  편면 uninstall이 파일 삭제/고스트 dist를 남김 — 정화는 `--force-reinstall
  --no-cache-dir`로 양쪽(Fluent + Frameless) 함께.
- 좀비 방지: `NavigationInterface`를 부모 없이 생성 → `panel` 검증 → `setParent`
  (생성자 중도 실패 시 부모 달린 C++ 좀비가 resize에서 panel-less AttributeError 유발).
- 스위트: `tests/conftest.py` 세션 전역 `QApplication` 1개 + 테스트마다 전역
  stylesheet 리셋 (재생성 시 Fluent C++ 싱글톤 Router 삭제 → 이후 생성 실패).
- 회귀 3종 추가(`test_fluent_design_foundation.py`): pyside 변형 거부·별칭 PyQt6
  베이스·좀비 없는 생성. `main_window.py` 레일 하단 액션 + 상태바 `CaptionLabel`.
- 검증: `python -m pyright src/core src/ui` 0 errors, `python -m pytest -q` exit 0
  (363 collected), `python main.py --smoke` OK. ruff 잔여 BLE001은 기존 관례와 동일.

## 2026-09-27 Fluent Wave-2 Addendum (컴포넌트·설정탭)

- 별칭: `PasswordLineEdit`·`SearchLineEdit`(`connect_search` 헬퍼)·`HeaderCardWidget`
  (`wrap_page` 헬퍼)·`TitleLabel`/`BodyLabel` + `notify()`(InfoBar/QMessageBox 폴백) +
  `set_button_role()`. 폴백은 Qt 서브클래스로 동일 API.
- 교체: 비밀번호 3곳·AI 질문·하이라이트 검색. 미리보기 검색은 커스텀 키 유지로 제외.
  콤보 36곳 `userData=` 키워드 전환(Fluent icon 슬롯 오기입 실측 버그 수정).
- CI 릴리즈 빌드에 `[fluent]` 포함 (`.[build,fluent]`) — EXE에 Fluent 동봉.
  NATIVE 시트 버튼 셀렉터는 ID 한정(베어 타입 0) — `actionBtn`은 폴백 전용 후크.
- 설정 탭(9번째): Pivot 2섹션 + HeaderCard, 메뉴 핸들러 위임(계약 불변), i18n 13키.
- 환경 주의: 시스템 파이썬을 srtgo 등과 공유하면 `PySide6-Fluent-Widgets`
  고스트 dist가 재발생 → 가드가 Qt 폴백으로 전환(정상). 정화 절차는 설계안 §9.
- `pyproject [fluent]`의 `darkdetect>=1.8`은 존재하지 않는 버전 → `>=0.7`로 정정.
- 회귀: `tests/test_fluent_settings_tab.py`. 스크린샷: dark/light·125%/150% 무파손
  (offscreen 무폰트 — 실폰트 육안 확인은 디스플레이 환경에서 필요).
- 검증: pyright 0 errors, `pytest -q` exit 0, smoke OK.

## 2026-10-05 UI/UX 다듬기 Addendum (쉬운 말·흐름 정리)

- 문구: KO/EN 카탈로그의 전문용어를 쉬운 말로 교체 (복호화→암호 풀기, 교정→완전히 지우기, 큐→목록, N-up→여러 쪽 모아 찍기,
  메타데이터→문서 정보, fallback/File API/평문 등). 키·자리표시자 개수는 불변. 탭 이름: PDF 합치기 / 변환 / 페이지 편집 /
  순서 바꾸기 / 워터마크·보안 / 일괄 처리 / 도구 모음 / AI 도우미 / 설정.
- "페이지:" 입력 라벨은 `lbl_page` 전용 키 사용 (`tab_page` 재사용 금지 — 탭 이름 변경 시 라벨이 깨짐).
- 테마: `window_core/theme.py::build_theme_palette` — `_apply_theme`이 QApplication 팔레트를 앱 테마에 맞춘다.
  OS가 다크·앱이 라이트일 때 스크롤 영역이 검게 나오고 라벨이 사라지던 문제의 근본 수정.
- 열린 PDF 이어 주기: `window_core/active_file.py::_carry_active_pdf_to_visible_tools` — 미리보기 중인 PDF를
  지금 보이는 화면의 빈 "그룹별 첫 PDF 선택칸"에 채운다 (탭 전환·미리보기 갱신 시). 이미 채워진 칸·두 번째 칸
  (비교 대상/가져올 PDF)·이미지 선택칸·숨은 화면은 제외. 채우는 동안 `_update_preview`는 같은 파일이면 보던 쪽을 유지.
- 레일: `TabShell.configure_rail()/expand_rail()` — 창 너비 1000px 이상이면 메뉴 이름을 펼쳐 보여 준다. 탭 아이콘 중복 제거.
- 파일 선택칸: 드롭존 클릭=파일 선택, 선택 후 파일 이름만 표시, 「선택 해제」는 파일이 있을 때만 활성,
  「최근」은 PDF 선택칸에만 표시.
- 일괄 처리: 선택한 작업의 옵션만 표시 (`_sync_batch_option_rows`), 비밀번호는 가려서 입력, 작업 전환 시 입력란 비움.
- 워터마크·보안: 암호 걸기·풀기 / 용량 줄이기를 두 구역으로 분리. 설정 탭: 한 화면 2카드, 헤더 버튼·메뉴와 값 동기화
  (`sync_settings_combo`), `_on_settings_theme`이 호스트의 `_apply_theme`을 직접 호출.
- 폭: `src/ui/form_rows.py::pair_grid`로 라벨+입력 묶음을 2열 격자 배치, `_relax_spinbox_min_widths` — 도구 모음 가로 스크롤 제거.
- 각 도구의 주 실행 버튼은 `PrimaryButton`(+`actionBtn`), 목록 비우기는 보조 버튼. 단축키 Ctrl+1~9.
- 회귀: `tests/test_ui_ux_refactor.py`. 검증: pyright `src/core src/ui` 0 errors, `python -m pytest -q` exit 0, `main.py --smoke` OK.
- 변환 탭: `FileListWidget`(최소 높이 140)에 `setMaximumHeight(100)`을 걸어 목록이 아래 버튼을 14px 덮던 문제 →
  `setFixedHeight(140)`. 목록에 최소 높이보다 작은 최대 높이를 주지 말 것.
- 기동 시 터미널 창: 패키징 EXE에서 `platform` 모듈이 `_wmi` 부재로 `cmd /c ver` 폴백을 실행해 콘솔 창이 번쩍였다.
  `pdf_master.spec` hiddenimports에 `_wmi` 추가 + `src/core/win_console.py::suppress_child_console_windows`
  (`main.py`에서 PyQt import 전에 호출, Popen 기본 creationflags에 CREATE_NO_WINDOW). 새 `subprocess` 호출도 자동 적용된다.
  회귀: `tests/test_win_console.py`. 릴리스 v4.5.15.

## 2026-12-23 UI/UX 전면 개선 Addendum (문서 우선 화면)

- 계획·결과: `docs/ui-ux-improvement-plan-2026-12-23.md`. 회귀: `tests/test_ui_ux_improvement_2026_12.py` (창 검사는 별도 프로세스).
- 좌표: `region_select.py::compute_page_display_rect`/`compute_page_scale`이 QPdfView 실제 배치(가로 가운데·위쪽 정렬,
  `documentMargins`)를 따른다. `zoomFactor()`는 맞춤 모드에서 갱신되지 않으므로 배율은 `compute_page_scale`로 구할 것.
  여백·페이지 모드를 바꾸면 영역 교정/글자 넣기 좌표를 반드시 재확인한다.
- 파일 칸: 자동으로 채운 칸은 새로 연 문서를 따라가고 직접 고른 칸은 유지 (`window_core/active_file.py`).
- 도구: `src/ui/tool_sections.py`가 구역을 하나만 펼치는 목록으로 바꾼다. 검색은 `tool_finder.py`(Ctrl+K,
  비슷한 말은 i18n `tool_search_aliases`). 넓은 입력 줄은 `wrap_rows.py`가 폭에 맞춰 줄바꿈한다.
- 머리줄 `window_core/header.py`, 창 전체 PDF 끌어다 놓기 `window_core/drop_open.py`.
- 단축키: 메뉴 항목에 있는 단축키를 QShortcut으로 또 등록하지 말 것(둘 다 동작하지 않음).
- UI 문구에 이모지를 아이콘으로 쓰지 않는다. 휠 전달 테스트는 `QTest.wheelEvent` 사용(`sendEvent`는 부모로 전달되지 않음).
- 배치 기본값을 바꾸면 `main_window.py`의 `UI_LAYOUT_VERSION`을 올린다(저장된 분할 비율 1회 초기화).
- 릴리스 v4.7.0.
