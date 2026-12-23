import logging
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...core.constants import SUPPORTED_IMAGE_FORMATS
from ...core.i18n import tm
from ..fluent_widgets import (
    PrimaryButton,
    PushButton,
    QCheckBox,
    QComboBox,
    QSpinBox,
    set_fluent_icon,
)
from ..tab_shell import add_tab
from ..tool_sections import collapse_into_sections
from ..widgets import FileListWidget, ImageListWidget

logger = logging.getLogger(__name__)


def _preset_button(icon: str, label: str) -> QPushButton:
    """이름은 툴팁·접근성으로 알려 주는 아이콘 버튼."""
    button = QPushButton()
    button.setObjectName("toolbarIconBtn")
    button.setToolTip(label)
    button.setAccessibleName(label)
    set_fluent_icon(button, icon, fallback_text="...")
    return button


def setup_convert_tab(self):
    tab = QWidget()
    layout = QVBoxLayout(tab)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    content = QWidget()
    content_layout = QVBoxLayout(content)

    # PDF → 이미지
    grp_img = QGroupBox(tm.get("grp_pdf_to_img"))
    l_img = QVBoxLayout(grp_img)
    step = QLabel(tm.get("step_pdf_to_img"))
    step.setObjectName("stepLabel")
    l_img.addWidget(step)
    self.img_conv_list = FileListWidget()
    # FileListWidget의 최소 높이(140)보다 작은 최대 높이를 주면 목록이 아래 버튼을 덮는다.
    self.img_conv_list.setFixedHeight(140)
    l_img.addWidget(self.img_conv_list)
    self.img_conv_list.itemClicked.connect(self._on_list_item_clicked)
    self.img_conv_list.fileAdded.connect(self._update_preview)

    # 버튼 레이아웃
    btn_layout_img = QHBoxLayout()
    btn_add_pdf = PushButton(tm.get("btn_add_pdf"))
    btn_add_pdf.setObjectName("secondaryBtn")
    btn_add_pdf.clicked.connect(self._add_pdf_for_img)

    btn_clear_img = PushButton(tm.get("btn_clear_all"))
    btn_clear_img.setObjectName("secondaryBtn")
    btn_clear_img.setToolTip(tm.get("tooltip_clear_list"))
    btn_clear_img.clicked.connect(self.img_conv_list.clear)

    btn_layout_img.addWidget(btn_add_pdf)
    btn_layout_img.addWidget(btn_clear_img)
    btn_layout_img.addStretch()
    l_img.addLayout(btn_layout_img)

    opt = QHBoxLayout()
    opt.addWidget(QLabel(tm.get("lbl_format")))
    self.cmb_fmt = QComboBox()
    # 문서 정합 기준 포맷: png/jpg/webp/bmp/tiff
    preferred_output_formats = ["png", "jpg", "webp", "bmp", "tiff"]
    supported = set(SUPPORTED_IMAGE_FORMATS)
    self.cmb_fmt.addItems([fmt for fmt in preferred_output_formats if fmt in supported])
    opt.addWidget(self.cmb_fmt)
    # 프리셋 버튼
    btn_save_preset = _preset_button("SAVE", tm.get("tooltip_save_preset"))
    btn_save_preset.clicked.connect(self._save_convert_preset)
    opt.addWidget(btn_save_preset)

    btn_load_preset = _preset_button("FOLDER", tm.get("tooltip_load_preset"))
    btn_load_preset.clicked.connect(self._load_convert_preset)
    opt.addWidget(btn_load_preset)

    opt.addStretch()
    l_img.addLayout(opt)
    # 한 줄에 모두 두면 좁은 패널에서 옆으로 넘친다.
    opt_dpi = QHBoxLayout()
    opt_dpi.addWidget(QLabel(tm.get("lbl_dpi")))
    self.spn_dpi = QSpinBox()
    self.spn_dpi.setRange(72, 600)
    self.spn_dpi.setValue(150)
    self.spn_dpi.setToolTip(tm.get("tooltip_dpi"))
    opt_dpi.addWidget(self.spn_dpi)
    opt_dpi.addStretch()
    l_img.addLayout(opt_dpi)

    b_img = PrimaryButton(tm.get("btn_convert_to_img"))
    b_img.setObjectName("actionBtn")
    b_img.clicked.connect(self.action_img)
    l_img.addWidget(b_img)
    content_layout.addWidget(grp_img)

    # 이미지 → PDF
    grp_img2pdf = QGroupBox(tm.get("grp_img_to_pdf"))
    l_i2p = QVBoxLayout(grp_img2pdf)
    step2 = QLabel(tm.get("step_img_to_pdf"))
    step2.setObjectName("stepLabel")
    l_i2p.addWidget(step2)
    self.img_list = ImageListWidget()
    l_i2p.addWidget(self.img_list)

    btn_i2p = QHBoxLayout()
    b_add_img = PushButton(tm.get("btn_add_img"))
    b_add_img.setObjectName("secondaryBtn")
    b_add_img.clicked.connect(self._add_images)
    b_clr_img = PushButton(tm.get("btn_clear_img"))
    b_clr_img.setObjectName("secondaryBtn")
    b_clr_img.clicked.connect(self.img_list.clear)
    btn_i2p.addWidget(b_add_img)
    btn_i2p.addWidget(b_clr_img)
    btn_i2p.addStretch()
    l_i2p.addLayout(btn_i2p)

    b_i2p = PrimaryButton(tm.get("btn_convert_to_pdf"))
    b_i2p.setObjectName("actionBtn")
    b_i2p.clicked.connect(self.action_img_to_pdf)
    l_i2p.addWidget(b_i2p)
    content_layout.addWidget(grp_img2pdf)

    # 텍스트 → PDF
    grp_txt2pdf = QGroupBox(tm.get("grp_txt_to_pdf"))
    l_t2p = QVBoxLayout(grp_txt2pdf)
    step_t2p = QLabel(tm.get("step_txt_to_pdf"))
    step_t2p.setObjectName("stepLabel")
    l_t2p.addWidget(step_t2p)
    self.txt_pdf_list = FileListWidget(extensions=(".txt", ".md"))
    self.txt_pdf_list.setFixedHeight(140)
    l_t2p.addWidget(self.txt_pdf_list)

    btn_layout_t2p = QHBoxLayout()
    b_add_txt2pdf = PushButton(tm.get("btn_add_txt"))
    b_add_txt2pdf.setObjectName("secondaryBtn")
    b_add_txt2pdf.clicked.connect(self._add_txt_for_pdf)
    b_clr_txt2pdf = PushButton(tm.get("btn_clear_all"))
    b_clr_txt2pdf.setObjectName("secondaryBtn")
    b_clr_txt2pdf.setToolTip(tm.get("tooltip_clear_list"))
    b_clr_txt2pdf.clicked.connect(self.txt_pdf_list.clear)
    btn_layout_t2p.addWidget(b_add_txt2pdf)
    btn_layout_t2p.addWidget(b_clr_txt2pdf)
    btn_layout_t2p.addStretch()
    l_t2p.addLayout(btn_layout_t2p)

    b_t2p = PrimaryButton(tm.get("btn_convert_to_pdf"))
    b_t2p.setObjectName("actionBtn")
    b_t2p.clicked.connect(self.action_txt_to_pdf)
    l_t2p.addWidget(b_t2p)
    content_layout.addWidget(grp_txt2pdf)

    # 텍스트 추출
    grp_txt = QGroupBox(tm.get("grp_extract_text"))
    l_txt = QVBoxLayout(grp_txt)
    step_txt = QLabel(tm.get("lbl_extract_drag"))
    step_txt.setObjectName("stepLabel")
    l_txt.addWidget(step_txt)
    self.txt_conv_list = FileListWidget()
    # FileListWidget의 최소 높이(140)보다 작은 최대 높이를 주면 목록이 아래 버튼을 덮는다.
    self.txt_conv_list.setFixedHeight(140)
    l_txt.addWidget(self.txt_conv_list)
    self.txt_conv_list.itemClicked.connect(self._on_list_item_clicked)
    self.txt_conv_list.fileAdded.connect(self._update_preview)

    # 버튼 레이아웃
    btn_layout_txt = QHBoxLayout()
    btn_add_txt = PushButton(tm.get("btn_add_pdf"))
    btn_add_txt.setObjectName("secondaryBtn")
    btn_add_txt.clicked.connect(self._add_pdf_for_txt)

    btn_clear_txt = PushButton(tm.get("btn_clear_all"))
    btn_clear_txt.setObjectName("secondaryBtn")
    btn_clear_txt.setToolTip(tm.get("tooltip_clear_list"))
    btn_clear_txt.clicked.connect(self.txt_conv_list.clear)

    btn_layout_txt.addWidget(btn_add_txt)
    btn_layout_txt.addWidget(btn_clear_txt)
    btn_layout_txt.addStretch()
    l_txt.addLayout(btn_layout_txt)
    self.chk_extract_ocr = QCheckBox(tm.get("chk_extract_ocr"))
    self.chk_extract_ocr.setChecked(False)
    self.chk_extract_ocr.setToolTip(tm.get("tip_extract_ocr"))
    l_txt.addWidget(self.chk_extract_ocr)
    b_txt = PrimaryButton(tm.get("btn_save_text"))
    b_txt.setObjectName("actionBtn")
    b_txt.clicked.connect(self.action_txt)
    l_txt.addWidget(b_txt)
    content_layout.addWidget(grp_txt)

    # PDF → Word 변환 기능 제거됨 (v4.2)

    content.setObjectName("toolPage")
    collapse_into_sections(self, content_layout, open_first=True)
    content_layout.addStretch()
    scroll.setWidget(content)
    layout.addWidget(scroll)
    add_tab(self.tabs, tab, tm.get("tab_convert"), icon="PHOTO")


def _add_images(self):
    files, _ = QFileDialog.getOpenFileNames(
        self, tm.get("dlg_title_img"), "", tm.get("file_filter_images")
    )
    for f in files:
        item = QListWidgetItem(os.path.basename(f))
        item.setData(Qt.ItemDataRole.UserRole, f)
        item.setToolTip(f)
        self.img_list.addItem(item)


def _add_pdf_for_img(self):
    """이미지 변환용 PDF 추가"""
    files, _ = QFileDialog.getOpenFileNames(
        self, tm.get("dlg_title_pdf"), "", "PDF (*.pdf)"
    )
    for f in files:
        self.img_conv_list.add_file(f)


def _add_pdf_for_txt(self):
    """텍스트 추출용 PDF 추가"""
    files, _ = QFileDialog.getOpenFileNames(
        self, tm.get("dlg_title_pdf"), "", "PDF (*.pdf)"
    )
    for f in files:
        self.txt_conv_list.add_file(f)


def action_img(self):
    paths = self.img_conv_list.get_all_paths()
    if not paths:
        return QMessageBox.warning(self, tm.get("info"), tm.get("msg_add_pdf_files"))
    d = self._choose_output_directory(tm.get("dlg_select_output_dir"))
    if d:
        self.run_worker(
            "convert_to_img",
            file_paths=paths,
            output_dir=d,
            fmt=self.cmb_fmt.currentText(),
            dpi=self.spn_dpi.value(),
        )


def action_img_to_pdf(self):
    files = self.img_list.get_all_paths()
    if not files:
        return QMessageBox.warning(self, tm.get("info"), tm.get("msg_add_image_files"))
    save, _ = self._choose_save_file(tm.get("save"), "images.pdf", "PDF (*.pdf)")
    if save:
        self.run_worker("images_to_pdf", files=files, output_path=save)


def _add_txt_for_pdf(self):
    """텍스트 → PDF용 텍스트 파일 추가"""
    files, _ = QFileDialog.getOpenFileNames(
        self, tm.get("dlg_title_txt"), "", tm.get("file_filter_text")
    )
    for f in files:
        self.txt_pdf_list.add_file(f)


def action_txt_to_pdf(self):
    files = self.txt_pdf_list.get_all_paths()
    if not files:
        return QMessageBox.warning(self, tm.get("info"), tm.get("msg_add_text_files"))
    save, _ = self._choose_save_file(tm.get("save"), "text.pdf", "PDF (*.pdf)")
    if save:
        self.run_worker("text_to_pdf", files=files, output_path=save)


def action_txt(self):
    paths = self.txt_conv_list.get_all_paths()
    if not paths:
        return QMessageBox.warning(self, tm.get("info"), tm.get("msg_add_pdf_files"))
    d = self._choose_output_directory(tm.get("dlg_select_output_dir"))
    if d:
        use_ocr = bool(
            getattr(self, "chk_extract_ocr", None) and self.chk_extract_ocr.isChecked()
        )
        self.run_worker(
            "extract_text",
            file_paths=paths,
            output_dir=d,
            use_ocr=use_ocr,
            ocr_language="kor+eng",
        )
