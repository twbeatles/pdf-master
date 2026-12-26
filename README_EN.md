# PDF Master v4.7.1

📑 **All-in-One PDF Editor** — PySide6 Desktop Application

![Python](https://img.shields.io/badge/Python-3.15+-blue)
![PySide6](https://img.shields.io/badge/PySide6-6.12+-green)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-fitz-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

[🇰🇷 한국어 README](README.md) | [🇺🇸 English](#)

---

## 📋 Table of Contents

- [Key Features](#-key-features)
- [Installation & Run](#-installation--run)
- [Usage](#-usage)
- [Shortcuts](#️-shortcuts)
- [Known Limitations](#️-known-limitations)
- [Build](#-build-pyinstaller)
- [Changelog](#-changelog)

---

## ✨ Key Features

### 📄 PDF Merge & Convert
| Feature | Description | Formats |
|---------|-------------|---------|
| **PDF Merge** | Merge multiple PDFs into one | Drag & Drop supported |
| **PDF → Image** | Convert pages to images | PNG, JPG, WEBP, BMP, TIFF |
| **Image → PDF** | Combine images into PDF | PNG, JPG, BMP, GIF, WEBP |
| **Text → PDF** | Convert text files (.txt/.md) into selectable-text PDF | Save as PDF |
| **Extract Text** | Extract text from PDF (optional **OCR** for scans; system Tesseract required) | Save as TXT |

### ✂️ Page Editing
| Feature | Description |
|---------|-------------|
| **Extract Pages** | Pull out specific pages (e.g., `1-3, 5, 7-10`) |
| **Delete Pages** | Remove selected pages |
| **Rotate Pages** | 90°, 180°, 270° — full doc or selected pages only |
| **Reorder Pages** | Drag & drop to rearrange |
| **Page Numbers** | Custom position, format, and font (`Page 1 of N`, `1/N`, etc.) |
| **Insert Blank Page** | Add a blank page anywhere |
| **Duplicate Page** | Copy selected page |
| **Reverse Order** | Flip the entire page order |
| **Resize Pages** | Convert to A4, A3, Letter, Legal, etc. (aspect ratio preserved) |
| **Replace Page** | Swap a page with one from another PDF |
| **Remove Blank Pages** | Drop empty pages without text/images |
| **Remove Duplicate Pages** | Signature-based duplicate cleanup |
| **N-up Impose** | 2-up / 4-up print layouts |
| **Auto Bookmarks** | Build outline from heading-size heuristics |

### 🔒 Security & Protection
| Feature | Description |
|---------|-------------|
| **Encrypt PDF** | AES-256 password plus print/copy/modify permission flags |
| **Decrypt PDF** | Remove password |
| **Sanitize PDF** | Scrub metadata, attachments, annotations before sharing |
| **Text Watermark** | Custom opacity, rotation, and position |
| **Image Watermark** | 9 positions, custom scale and opacity |
| **Add Stamp** | Confidential, Approved, Draft, Copy, etc. |

### 🔧 Advanced Editing
| Feature | Description |
|---------|-------------|
| **Split PDF** | Split by page, range, or **bookmarks** |
| **Compress PDF** | `fast` / `compact` / `web` with image downsample + font subsetting |
| **Crop PDF** | Margin crop or **content-aware auto crop** |
| **Edit Metadata** | Modify title, author, subject, keywords |
| **Compare PDFs** | Text / **visual (pixel)** / both + optional visual diff PDF |
| **Set Bookmarks** | Define outline structure manually |
| **Flatten Form** | Bake filled form fields into permanent content |

### 📝 Annotation & Markup
| Feature | Description |
|---------|-------------|
| **Highlight Text** | Highlighter effect |
| **Sticky Note** | Add memo notes |
| **Add Annotation** | Text or freetext annotation |
| **Underline / Strikethrough** | Text markup |
| **Draw Shapes** | Add rectangles, circles, lines |
| **Add Hyperlinks** | URL or page navigation links |
| **Insert Textbox** | Coordinates, presets, or preview **move/resize/inline edit**. Supports **apply to original**, **batch queue insert**, and experimental **region text replace** (redact+insert) |
| **Redact Text** | Permanently remove sensitive text matches |
| **Redact Area** | Permanently remove by coordinates **or by dragging a region on the preview** |
| **Add Background** | Change page background color |
| **Freehand Signature** | Draw and embed a handwritten signature |

### 📊 Data Extraction
| Feature | Description | Output |
|---------|-------------|--------|
| **Extract Links** | List all URLs in the document | TXT |
| **Extract Images** | Pull out embedded images | PNG / JPG |
| **Export SVG** | Vector page export | SVG |
| **Extract Tables** | Export table data | CSV |
| **Extract Bookmarks** | Export outline structure | TXT |
| **Markdown Convert** | `auto/native/text` mode | MD |
| **Attachment Manager** | Add / extract file attachments | Various |

### 🤖 AI Features (Google Gemini)
| Feature | Description |
|---------|-------------|
| **PDF Summary** | AI-generated summary in Korean or English |
| **PDF Chat** | Ask questions about the PDF content |
| **Keyword Extraction** | Automatically identify key terms |
| **Summary Style** | Concise / Detailed / Bullet points |

> AI features require a **Gemini API key** from [Google AI Studio](https://aistudio.google.com/) and the `google-genai` package. The AI service implementation lives under `src/core/ai/`.

### 🎨 UI/UX
- **Dark / Light / Auto Theme** — Glassmorphism design, Auto follows the OS setting live
- **Preview** — Turn pages with the wheel or `PageUp`/`PageDown`, jump by page number, zoom with `Ctrl`+wheel, print
- **Find a tool** — Search tools by name or a similar word (`Ctrl+K`)
- **Preview drag redaction** — In More Tools area redact, drag a rectangle on the preview to fill coordinates
- **Preview drag text insert** — In More Tools Insert Textbox, drag to set position/size and apply font/opacity options
- **Preview focus / fullscreen** — Collapse the left panel for a large viewer (`F11` cycle) or OS fullscreen (`Ctrl+F11`)
- **Preview Search / Bookmarks** — Collapsible side panel (`Ctrl+F`)
- **Thumbnail Grid** — View all pages at a glance
- **Drag & Drop** — Add files, reorder pages
- **Undo / Redo** — Undo and redo major editing operations
- **Progress Overlay** — Full-screen cancellable progress dialog
- **External File Watching** — Detects changes via `QFileSystemWatcher`; preview auto-reloads when the PDF is replaced externally
- **Batch Processing** — Apply one operation to many files (watermark CJK, font size/opacity)
- **Preferences** — Completion alerts (toast/dialog), clear pending queue on cancel, chat history disk save on/off
- **Multilingual** — Korean / English (auto-detect + manual switch)

---

## 🚀 Installation & Run

### Use the Prebuilt Executable (Windows)

Run `dist/PDF_Master_v4.7.1.exe` directly — no installation required.

### Run from Source

**Requires:** Python 3.15 or higher

```bash
# 1. Install dependencies (pyproject.toml)
pip install -e .[dev]
# or compatibility shim: pip install -r requirements-dev.txt

# For AI features
pip install -e .[ai]

# OCR (scanned-page text extraction) needs a system Tesseract install.
# Install Korean + English language packs, then enable `use_ocr` (default: kor+eng).
# Without Tesseract, OCR pages fall back to native text; if every page fails, the task stops.

# Fluent widgets are installed by default. Do not mix in PySide6-Fluent-Widgets.
# Use a fresh virtual environment if the PySide6 variant is already installed.

# 2. Launch
python main.py
```

---

## 📖 Usage

### Getting started
1. Click **Open PDF** (`Ctrl+O`) or drop a PDF anywhere on the window.
2. Pick a tool from the left menu. Click a tool's name to open just that one. If you don't know where it is, type its name in **Find a tool** (`Ctrl+K`).
3. Tools fill in the PDF you have open and follow along when you open another one. A file you picked yourself stays as is.

### 1. Merge PDFs
1. In **Merge PDFs**, drop files or click **Add Files**
2. Drag to reorder the list
3. Click **Merge PDFs** → choose a save location

### 2. PDF to images
1. In **Convert** → **PDF to Images**, click **Add PDF**
2. Choose a format (PNG, JPG, WEBP, etc.) and DPI (default 150 / 200–300 for high quality)
3. Click **Save as Images** → choose an output folder

### 3. Extract / delete / rotate pages
1. Pick a tool in **Edit Pages**
2. Extract / Delete: enter a page range (e.g., `1-3, 5, 7-10`) · up to 10,000 pages per operation
3. Rotate: pick an angle and choose the scope:
   - **All pages** — rotate the entire document
   - **Selected pages** — `Ctrl` / `Shift`-click page thumbnails to choose specific pages
4. Click the tool's run button → choose a save location

### 4. Reorder pages
1. In **Reorder**, drag page thumbnails or use **Move up** / **Move down** (click a page to see it in the preview)
2. Click **Save Order**

### 5. Watermark and password
- **Mark & Protect** → **Add Watermark**: set text, opacity, size, rotation, and position, then click **Apply Watermark**
- **Mark & Protect** → **Password · File Size**: enter a password and click **Add Password**
- To remove a password, find **Remove PDF Password** with `Ctrl+K` and enter the current password

### 6. AI summary and chat (Gemini API)
1. In **AI Assistant** → **AI Connection**, enter your Gemini API key and click **Save** (first time only)
2. Pick an AI model (default **Auto** uses the latest recommended model; you can also type a newer model ID)
3. Choose a tool:
   - **AI PDF Summary**: pick a language and style → **Run AI Summary**
   - **PDF Chat**: type a question → **Ask**
   - **Keyword Extraction**: click **Extract Keywords**

> **Clear Current PDF Chat** resets only the conversation for the currently selected PDF.

### 7. Save as Markdown
1. Go to **More Tools** → **Extract** → **Extract Markdown**
2. Choose a conversion style (Automatic / Keep formatting / Clean text only) and any options
3. Click **Extract Markdown**

### 8. Batch
1. Add several PDFs in **Batch**
2. Choose an operation (compress, watermark, password, etc.) and its options, then click **Start Batch**

### Change Language
Menu bar → **Language** (🌐) → **Korean** or **English** → restart the app to apply

---

## ⌨️ Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open file |
| `Ctrl+Q` | Quit |
| `Ctrl+K` | Find a tool |
| `Ctrl+T` | Toggle dark / light theme |
| `Ctrl+F` | Open preview search |
| `PageUp` / `PageDown` | Previous / next page (preview) |
| `Home` / `End` | First / last page (preview) |
| `Ctrl`+wheel | Zoom the preview |
| `F11` | Preview focus ↔ fullscreen ↔ normal cycle |
| `Ctrl+F11` | Preview fullscreen (enter / exit) |
| `Esc` | Cancel text placement / region select, then step out of fullscreen and focus |
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |
| `Ctrl+1` | Merge PDFs |
| `Ctrl+2` | Convert |
| `Ctrl+3` | Edit Pages |
| `Ctrl+4` | Reorder |
| `Ctrl+5` | Mark & Protect |
| `Ctrl+6` | Batch |
| `Ctrl+7` | More Tools |
| `Ctrl+8` | AI Assistant |
| `Ctrl+9` | Settings |

---

## ⚠️ Known Limitations

| Item | Limit |
|------|-------|
| AI summary text | 30,000 characters max |
| Image rendering | 8,000 px max |
| File size | 2 GB max |
| Encrypted PDFs | Some operations require decryption first |

---

## 🔄 Updates

Windows builds check for signed GitHub Release updates after startup. Use **Help → Check for Updates** to check manually. The app verifies the release manifest signature and the downloaded file hash before replacing the executable; if its smoke check fails, it restores the prior executable. Replacement uses a rename swap (v4.5.18+): the installed EXE is moved to a backup name, then the new EXE is moved into place; if the first move fails the installation is left untouched and a stale backup from a previous attempt is overwritten. Automatic-check failures show only a one-line status-bar hint with one automatic retry after 5 minutes, while manual checks report the failure cause in a dialog. Downloads retry up to 3 times on transient network errors. Automatic updates are Windows-only; on other platforms download from the release page directly. If automatic update failed because the executable is on a different drive than the staging drive (WinError 17 on v4.5.16 or earlier), download the new version from the releases page and install it manually once.

For maintainers, update releases use a `vX.Y.Z` tag (or the Release workflow's `version` input). Keep `VERSION` current; package metadata and the EXE name are derived from it. GitHub Actions requires `PM_UPDATE_PRIVATE_KEY_B64` and `PM_UPDATE_PUBLIC_KEY_B64`; never commit the private key. The signed manifest (`updates/latest.json`) is valid for **365 days after publishing**, with an expiry warning shown from 30 days before. Re-publish before expiry — otherwise even healthy apps fail update checks after a year without releases. See `docs/release-checklist.md` for the full procedure.

## 📦 Build (PyInstaller)

To build the Windows executable from source:

```bash
# Install build tools
pip install -e .[build]

# Static analysis
python -m pyright

# Run tests
python -m pytest -q

# Package build
python -m build

# Executable build
python -m PyInstaller pdf_master.spec --clean

# App initialization smoke check
python main.py --smoke

# Package smoke (clean PYTHONPATH)
powershell -ExecutionPolicy Bypass -File scripts/package_smoke.ps1
```

Output: `dist/PDF_Master_v4.7.1.exe`

Type stubs live in the `typings/` directory and are referenced by `pyrightconfig.json`.

Validation baseline: `python -m pytest -q` (one opt-in Gemini smoke may be skipped). See `PROJECT_AUDIT.md` for the functional audit SSOT and `PROJECT_AUDIT_QUALITY.md` for the quality/architecture track.

---

## 📝 Changelog

### v4.7.1

- Redaction saves now remove unreferenced content. If you shared a PDF redacted with an older version, redact it again from the original and export a fresh copy.
- Fixed edit placement on rotated pages, password protection during saves, same-file saves, and undo after overwriting a file.
- Added text watermark size, angle, opacity, and position controls. Fixed TXT/Markdown to PDF and WEBP/BMP/TIFF export.
- Split outputs avoid filename collisions and report skipped ranges. Cancelled AI questions are removed from chat history.
- See the [project audit](PROJECT_AUDIT.md) for details.

### v4.7.0
- **Region selection fixed (important)**: an area dragged on the preview could be applied to a different place in the document. If you used dragging with area redaction or Insert Textbox in an earlier version, please check the resulting files
- **File fields follow the open document**: tools no longer keep the previous file after you open another PDF. Files you picked yourself stay as they are
- **Larger preview**: pages are shown about three times wider, and you can move with the wheel, `PageUp`/`PageDown`, or a page number
- **Tool list and tool search**: only the tool you pick is open, and `Ctrl+K` searches by name or a similar word
- **Reorder**: page thumbnails and move up/down buttons
- **Open and undo**: Open PDF, Undo, and Redo buttons at the top, and a PDF can be dropped anywhere on the window
- **Other fixes**: `Ctrl+O` and `Ctrl+Q` not working, wheel scrolling stopping over number fields, form fields left over from the previous PDF, dropping `.txt` files on the text list, input rows running off the side, and button contrast in the light theme
- The layout has changed, so the saved panel split is reset once on first launch. Updated to PySide6 6.12.1
### v4.6.1
- **Text-to-PDF unblocked**: corrected the operation spec file key to the UI and worker convention (`files`). In the previous version, running text-to-PDF from the Convert tab failed with a missing-parameter error
### v4.6.0
- **Full PyMuPDF utilization**: built-in `scrub()` in sanitize, digital-signature detection and warnings (flatten/redact/sanitize/PDF info), view-setting preservation across merge and N-up (layout/mode/page labels), `rect`/`circle`/`line` annotations, incremental save (`save_mode="incremental"`), layer listing and visibility (`list_layers`/`set_layers`), Story-based text-to-PDF (selectable text, Convert tab UI), in-memory byte transfer (`tobytes`, AI text-extraction and temp-decrypt paths) + regression tests, dependency cap (`PyMuPDF>=1.28,<2`)
### v4.5.20
- **Gemini model update**: default model `gemini-4-hydrogen`, retired 2.5 ID auto-mapping + fallback (`google-genai>=3.6.1`), AI tab model picker (auto/custom entry/list refresh)
- **Audit follow-up fixes**: background model-list refresh, chat history cap + no-retry on 400s, undo-restore failure propagation, output-dir orphan sweep, CI full gates (ruff + pyright + full pytest), `tm.get` KeyError unification, dead-code removal + 14 regression tests
### v4.5.19
- **Functional audit follow-up fixes**: Qt fallback startup when Fluent is unavailable, per-page `text_error` isolation for compare text extraction, explicit validation for range caps/empty inputs/duplicate counts, undo backup permission restriction, expiry-script day-boundary fix, dead-code removal + 10 regression tests
### v4.5.18
- **Auto-update rename swap**: the installed EXE is moved to a backup name before the new EXE is moved into place, so a locked running executable no longer fails with WinError 5; a failed first move leaves the installation untouched, stale backups are overwritten, an interrupted swap is recovered from backup on the next run, and helper/relaunch/smoke children run with a clean environment stripped of bootloader variables
### v4.5.17
- **Cross-drive auto-update fix**: replacing the executable no longer fails with `WinError 17` when the staging folder (C:) and the executable (e.g. D:) are on different drives — it falls back to copy; the update helper is now copied from the staged new-version EXE
- **Note**: if you already hit this error on v4.5.16 or earlier, download this version once from the releases page; automatic updates work normally afterwards
### v4.5.16
- **PySide6 unification**: Qt binding unified on PySide6 6.12.0 with Python 3.15 support, frozen-build `fitz` warning crash fix, and `python3t.dll` bundled
### v4.5.15
- **Plain wording**: jargon removed across the UI (e.g. Decrypt → Remove Password, N-up → Multiple Pages per Sheet, Sanitize → Remove Hidden Info). Menus: Merge PDFs / Convert / Edit Pages / Reorder / Watermark & Security / Batch / More Tools / AI Assistant / Settings
- **Opened PDF carries over**: a PDF you open once is filled into the empty file pickers of the screen you are on (pickers you already set and "second file" pickers are left alone; the page you were viewing is kept)
- **Polish**: menu names shown on the left rail, a highlighted action button per tool, simpler file picker (click to choose, deselect), Batch shows only the options of the chosen task (password masked), Watermark & Security split into password / file-size areas, single-page Settings, `Ctrl+9`
- **Fixes**: black backgrounds and vanishing labels when using the light theme on a dark-mode Windows, theme not applying from the Settings tab, horizontal overflow in More Tools, the PDF list overlapping the buttons below it in Convert
- **No console window at startup**: the executable no longer flashes a `cmd` window while starting (`_wmi` bundled + child-process console suppression in `src/core/win_console.py`)
### v4.5.10
- **Fluent Wave-2**: left `NavigationInterface` rail + bottom help/about, 9th Settings tab (Pivot sections + `HeaderCard`), `PasswordLineEdit`·`SearchLineEdit`·`TitleLabel`/`BodyLabel`·`InfoBar` helper, button objectName rules + `set_button_role()`. `[fluent]` darkdetect pin fixed (`>=0.7`)
- **Binding guard**: safe Qt fallback on `PySide6-Fluent-Widgets` co-install + zombie-proof construction + session-global `QApplication` test rule. Design: `docs/fluent-redesign-design.md` §9–§10
### v4.5.9
- **Fluent UI redesign (P2-P4)**: `TabShell` navigation (rail `NavigationInterface`/sub `Pivot` + QStackedWidget, QTabWidget fallback), Fluent component aliases (Primary/Danger/Warning/Editable roles), scoped native theme when Fluent is active. Emoji tab labels replaced with `FluentIcon`; density/font/HiDPI tokens (`src/ui/design_tokens.py`). Worker modes/kwargs and public imports unchanged. Design: `docs/fluent-redesign-design.md`
- Required `PySide6-Fluent-Widgets` and `darkdetect` dependencies with a build binding check
### v4.5.8
- Update operations reliability: manifest publish `pull --rebase + push` retried up to 3 times, downloads retried up to 3 times on transient errors
- Silent auto-check failures now show a status-bar hint plus the last failure cause, with one automatic retry after 5 minutes
- Removed the modal prompt for requests made while busy — they auto-queue with a non-modal notice
- Surfaced the manifest expiry policy: 365-day validity, 30-day warning, `docs/release-checklist.md`, expiry-watch CI, and a manual E2E gate
### v4.5.7
- Hardened signed GitHub Release updates: single-flight state, background download, result reporting, rollback recovery, and helper cleanup.
- Release workflow now fetches complete history, accepts a manual version input, and derives package/EXE metadata from `VERSION`.

### v4.5.6
- **Deep compress**: image downsample, JPEG re-encode, and font subsetting for `compact`/`web`
- Split by bookmarks, remove blank/duplicate pages, auto bookmarks, N-up (2/4), sanitize
- Content-aware crop, area redaction, form flatten
- Encrypt permission checkboxes (print/copy/modify/annotate/form/assemble)
- PDF compare modes: `text` / `visual` / `both` (pixel diffs for scans)
- SVG page export; graceful fallback when linearization is unavailable
- New `cleanup_ops` worker domain and extended regression tests
- **2026-07-15 audit follow-up**: AI cooperative cancel + encrypted-PDF password unlock, conservative blank-page keep, visual compare `visual_error` status, area-redact confirmation, batch/extract cancel and i18n hardening
- **2026-07-21 SOLID code split**: Worker domain packages (`annotation`/`extract`/`cleanup`/`page`/`transform`/`compare`) plus settings/constants/undo impl packages and progress UI split; public imports and behavior contracts unchanged
- **2026-07-22 audit follow-up**: thumbnail loader sender guard, AI temp/atomic orphan sweep (`temp_cleanup`), interruptible AI retry sleep + no retry on cancel, confirm dialogs for blank/dedupe/sanitize, cancel rollback without mtime heuristic, `list_annotations` text contract, batch encrypt permission note, chat session single-flight
- **2026-07-27 audit follow-up**: functional audit SSOT is `PROJECT_AUDIT.md`; encrypted-PDF AI UI reuses preview password; merge empty-page fail-fast; AI chat `cancel_check` propagation; batch encrypt permission checkboxes; blank/dedupe dry-run counts; **preview drag area redaction**
- **2026-07-31**: **Preview drag text insert** — `insert_textbox` gains drag placement, W/H, CJK/Base-14 fonts, opacity, 90° rotation steps, align/layer, and isolated redact/textbox drag targets
- **2026-08-03**: **Preview focus/fullscreen** (`F11` cycle, `Ctrl+F11`), textbox resize/inline edit/apply-to-original/queue batch/experimental region replace; audit follow-up (post-flag reset, busy guards, redact hard-fail, queue path pin)
- **2026-08-04 audit follow-up**: batch watermark CJK + options, strict page-range validation, outside-page textbox hard-fail, AI chat HTML escape, prefs for chat disk save / notify mode / clear pending on cancel, scrollable compare report, optional OCR extract (`use_ocr`), AI temp ACL + stream cancel hardening; `PROJECT_AUDIT.md` updated
- **2026-08-05 SOLID Round 2**: package remaining Worker domains (`ai`/`batch`/`compose`/`form`/`security`/`_pdf_helpers_impl`); UI textbox_impl, tab section builders, thumbnail grid mixins, preview interaction split; `PreviewWidgetHost`/`ThumbnailGridHost`; public imports and mode/kwargs contracts unchanged. Design: `docs/superpowers/specs/2026-08-05-code-split-solid-round2-design.md`
- **2026-08-05 functional audit residual follow-up**: chat partial HTML escape, tri-state `_is_pdf_encrypted`, OCR zero-success hard-fail, shared AI stream cancel+close, 100MB attachment cap, etc. See `PROJECT_AUDIT.md` and `tests/test_audit_2026_08_05_followup.py`
- **2026-08-05 quality audit Track B**: AI text-cache shutdown, sensitive kwargs scrub, `get_pdf_info` i18n, FITZ missing startup guard, large undo-source skip, AI ops package split, thumbnail pixmap LRU, monkeypatch contract SSOT. See `PROJECT_AUDIT_QUALITY.md`, `tests/test_audit_2026_08_05_quality_followup.py`, `tests/test_monkeypatch_contracts.py`, `tests/test_thumbnail_pixmap_lru.py`

### v4.5.5
- Preview zoom, pan, and print stability (Qt print pipeline)
- Encrypted PDF thumbnails reuse the preview password session
- Expanded Undo/Redo coverage (signature, highlight, sticky note, page copy, etc.)
- PDF comparison — detect line-order and duplicate-count changes; bidirectional visual diff PDF
- AI summary results now show source info and whether text was truncated
- Output dialogs remember and reuse the last output folder
- Batch output filenames auto-avoid collisions (`__2`, `__3` suffixes)
- Preview auto-reloads when an external app replaces the open PDF
- `Resize Pages` preserves aspect ratio and centers the source content
- Markdown extraction modes (`auto / native / text`, front matter, page markers)
- **Clear Chat** now resets only the current PDF's history
- Batch fail-fast for unsupported operations and missing watermark/encrypt options (no silent copy)
- Worker pending FIFO queue (`_pending_workers`), shortcut/menu disabling while busy
- `remove_annotations` cancellation checks, blank `search_term` reject, i18n uncaught-exception dialog

### v4.5.4
- Dedicated thumbnail list inside the rotate section
- Partial rotation — rotate only `Ctrl` / `Shift`-selected pages
- Rotate thumbnail clicks sync the right-side preview instantly

### v4.5.3
- Added UI for `Replace Page`, `Set Bookmarks`, `Add Annotation`
- Fixed batch watermark failure; added per-file error summaries
- Hardened attachment extraction (filename sanitization, path traversal guard)

### v4.5.2
- Freehand signature UI
- Expanded PDF → Image output formats (WEBP, BMP, TIFF)
- Stricter annotation input validation

### v4.5
- Draw shapes (rectangle, circle, line)
- Add hyperlinks (URL / page navigation)
- Insert textbox
- Copy pages from another PDF
- AI PDF chat and keyword extraction

### v4.4
- Korean / English multilingual support (auto-detect system language)
- Manual language switching

### v4.3
- Undo / Redo
- Cancellable progress overlay

### v4.2
- Switched to Google Gemini API (google-genai)
- Lightweight build (~30–40 MB)

---

## 📄 License

MIT License — Copyright (c) 2026 PDF Master
