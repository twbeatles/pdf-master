import logging

from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ....core.i18n import tm
from ....core.worker_runtime.save_profiles import (
    DEFAULT_COMPRESSION_SAVE_PROFILE,
    SAVE_PROFILE_CHOICES,
)
from ...fluent_widgets import (
    PasswordLineEdit,
    PrimaryButton,
    PushButton,
    QCheckBox,
    QComboBox,
    QLineEdit,
    QSpinBox,
)
from ...tab_shell import add_tab
from ...tool_sections import collapse_into_sections
from ...widgets import FileSelectorWidget

logger = logging.getLogger(__name__)


def setup_edit_sec_tab(self):
    tab = QWidget()
    layout = QVBoxLayout(tab)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    content = QWidget()
    content_layout = QVBoxLayout(content)

    # 메타데이터
    # 메타데이터
    grp_meta = QGroupBox(tm.get("grp_metadata"))
    l_m = QVBoxLayout(grp_meta)
    self.sel_meta = FileSelectorWidget()
    self.sel_meta.pathChanged.connect(self._load_metadata)
    l_m.addWidget(self.sel_meta)
    self.sel_meta.pathChanged.connect(self._update_preview)
    form = QFormLayout()
    self.inp_title = QLineEdit()
    self.inp_author = QLineEdit()
    self.inp_subj = QLineEdit()
    form.addRow(tm.get("lbl_title"), self.inp_title)
    form.addRow(tm.get("lbl_author"), self.inp_author)
    form.addRow(tm.get("lbl_subject"), self.inp_subj)
    l_m.addLayout(form)
    b_m = PrimaryButton(tm.get("btn_save_metadata"))
    b_m.setObjectName("actionBtn")
    b_m.clicked.connect(self.action_metadata)
    l_m.addWidget(b_m)
    content_layout.addWidget(grp_meta)

    # 워터마크
    grp_wm = QGroupBox(tm.get("grp_watermark"))
    l_w = QVBoxLayout(grp_wm)
    self.sel_wm = FileSelectorWidget()
    l_w.addWidget(self.sel_wm)
    self.sel_wm.pathChanged.connect(self._update_preview)
    h_w = QHBoxLayout()
    self.inp_wm = QLineEdit()
    self.inp_wm.setPlaceholderText(tm.get("ph_watermark_text"))
    h_w.addWidget(self.inp_wm)
    self.cmb_wm_color = QComboBox()
    wm_colors = [
        (tm.get("color_gray"), (0.5, 0.5, 0.5)),
        (tm.get("color_black"), (0, 0, 0)),
        (tm.get("color_red"), (1, 0, 0)),
        (tm.get("color_blue"), (0, 0, 1)),
    ]
    for label, value in wm_colors:
        self.cmb_wm_color.addItem(label, userData=value)
    h_w.addWidget(self.cmb_wm_color)
    l_w.addLayout(h_w)
    wm_form = QFormLayout()
    self.spn_wm_fontsize = QSpinBox()
    self.spn_wm_fontsize.setRange(8, 144)
    self.spn_wm_fontsize.setValue(40)
    wm_form.addRow(tm.get("lbl_wm_fontsize"), self.spn_wm_fontsize)
    self.spn_wm_rotation = QSpinBox()
    self.spn_wm_rotation.setRange(-180, 180)
    self.spn_wm_rotation.setValue(45)
    self.spn_wm_rotation.setSuffix("?")
    wm_form.addRow(tm.get("lbl_wm_rotation"), self.spn_wm_rotation)
    self.spn_wm_opacity = QSpinBox()
    self.spn_wm_opacity.setRange(1, 100)
    self.spn_wm_opacity.setValue(30)
    self.spn_wm_opacity.setSuffix("%")
    wm_form.addRow(tm.get("lbl_wm_opacity"), self.spn_wm_opacity)
    self.cmb_wm_position = QComboBox()
    for key, position in (
        ("pos_center", "center"),
        ("pos_top_center", "top"),
        ("pos_bottom_center", "bottom"),
        ("pos_top_left", "top-left"),
        ("pos_top_right", "top-right"),
        ("pos_bottom_left", "bottom-left"),
        ("pos_bottom_right", "bottom-right"),
        ("pos_tile", "tile"),
    ):
        self.cmb_wm_position.addItem(tm.get(key), userData=position)
    wm_form.addRow(tm.get("lbl_wm_position"), self.cmb_wm_position)
    l_w.addLayout(wm_form)
    b_w = PrimaryButton(tm.get("btn_apply_watermark"))
    b_w.setObjectName("actionBtn")
    b_w.clicked.connect(self.action_watermark)
    l_w.addWidget(b_w)
    content_layout.addWidget(grp_wm)

    # v4.5: 이미지 워터마크
    grp_img_wm = QGroupBox(tm.get("grp_img_watermark"))
    l_img_wm = QVBoxLayout(grp_img_wm)
    l_img_wm.addWidget(QLabel(tm.get("lbl_target_pdf")))
    self.sel_img_wm_pdf = FileSelectorWidget()
    self.sel_img_wm_pdf.pathChanged.connect(self._update_preview)
    l_img_wm.addWidget(self.sel_img_wm_pdf)
    l_img_wm.addWidget(QLabel(tm.get("lbl_wm_image")))
    self.sel_img_wm_img = FileSelectorWidget("", [".png", ".jpg", ".jpeg"])
    l_img_wm.addWidget(self.sel_img_wm_img)
    wm_opts1 = QHBoxLayout()
    wm_opts1.addWidget(QLabel(tm.get("lbl_wm_position")))
    self.cmb_img_wm_pos = QComboBox()
    img_wm_positions = [
        (tm.get("pos_center"), "center"),
        (tm.get("pos_top_center"), "top-center"),
        (tm.get("pos_bottom_center"), "bottom-center"),
        (tm.get("pos_top_left"), "top-left"),
        (tm.get("pos_top_right"), "top-right"),
        (tm.get("pos_bottom_left"), "bottom-left"),
        (tm.get("pos_bottom_right"), "bottom-right"),
    ]
    for label, value in img_wm_positions:
        self.cmb_img_wm_pos.addItem(label, userData=value)
    wm_opts1.addWidget(self.cmb_img_wm_pos)
    wm_opts1.addStretch()
    l_img_wm.addLayout(wm_opts1)
    wm_opts2 = QHBoxLayout()
    wm_opts2.addWidget(QLabel(tm.get("lbl_wm_scale")))
    self.spn_img_wm_scale = QSpinBox()
    self.spn_img_wm_scale.setRange(10, 200)
    self.spn_img_wm_scale.setValue(100)
    self.spn_img_wm_scale.setSuffix("%")
    wm_opts2.addWidget(self.spn_img_wm_scale)
    wm_opts2.addWidget(QLabel(tm.get("lbl_wm_opacity")))
    self.spn_img_wm_opacity = QSpinBox()
    self.spn_img_wm_opacity.setRange(10, 100)
    self.spn_img_wm_opacity.setValue(50)
    self.spn_img_wm_opacity.setSuffix("%")
    wm_opts2.addWidget(self.spn_img_wm_opacity)
    wm_opts2.addStretch()
    l_img_wm.addLayout(wm_opts2)
    b_img_wm = PrimaryButton(tm.get("btn_apply_img_watermark"))
    b_img_wm.setObjectName("actionBtn")
    b_img_wm.clicked.connect(self.action_image_watermark)
    l_img_wm.addWidget(b_img_wm)
    content_layout.addWidget(grp_img_wm)

    # 보안
    grp_sec = QGroupBox(tm.get("grp_security"))
    l_sec = QVBoxLayout(grp_sec)
    self.sel_sec = FileSelectorWidget()
    l_sec.addWidget(self.sel_sec)
    self.sel_sec.pathChanged.connect(self._update_preview)

    # 암호 걸기 / 풀기
    step_pw = QLabel(tm.get("lbl_sec_password_section"))
    step_pw.setObjectName("stepLabel")
    l_sec.addWidget(step_pw)
    self.inp_pw = PasswordLineEdit()
    self.inp_pw.setPlaceholderText(tm.get("ph_password"))
    # (PasswordLineEdit presets Password echo + view button)
    l_sec.addWidget(self.inp_pw)

    perm_label = QLabel(tm.get("lbl_perm_allowed"))
    perm_label.setObjectName("desc")
    l_sec.addWidget(perm_label)
    perm_row = QHBoxLayout()
    perm_row2 = QHBoxLayout()
    self.chk_perm_print = QCheckBox(tm.get("chk_perm_print"))
    self.chk_perm_print.setChecked(True)
    self.chk_perm_copy = QCheckBox(tm.get("chk_perm_copy"))
    self.chk_perm_copy.setChecked(True)
    self.chk_perm_modify = QCheckBox(tm.get("chk_perm_modify"))
    self.chk_perm_modify.setChecked(False)
    self.chk_perm_annotate = QCheckBox(tm.get("chk_perm_annotate"))
    self.chk_perm_annotate.setChecked(False)
    self.chk_perm_form = QCheckBox(tm.get("chk_perm_form"))
    self.chk_perm_form.setChecked(False)
    self.chk_perm_assemble = QCheckBox(tm.get("chk_perm_assemble"))
    self.chk_perm_assemble.setChecked(False)
    for index, chk in enumerate(
        (
            self.chk_perm_print,
            self.chk_perm_copy,
            self.chk_perm_modify,
            self.chk_perm_annotate,
            self.chk_perm_form,
            self.chk_perm_assemble,
        )
    ):
        (perm_row if index < 3 else perm_row2).addWidget(chk)
    perm_row.addStretch()
    perm_row2.addStretch()
    l_sec.addLayout(perm_row)
    l_sec.addLayout(perm_row2)

    h_sec = QHBoxLayout()
    b_enc = PrimaryButton(tm.get("btn_encrypt"))
    b_enc.setObjectName("actionBtn")
    b_enc.clicked.connect(self.action_protect)
    h_sec.addWidget(b_enc, 1)
    b_dec = PushButton(tm.get("btn_decrypt"))
    b_dec.setObjectName("secondaryBtn")
    b_dec.setToolTip(tm.get("tooltip_decrypt"))
    b_dec.clicked.connect(self.action_unlock)
    h_sec.addWidget(b_dec, 1)
    l_sec.addLayout(h_sec)

    # 용량 줄이기
    step_comp = QLabel(tm.get("lbl_sec_compress_section"))
    step_comp.setObjectName("stepLabel")
    l_sec.addWidget(step_comp)
    h_comp = QHBoxLayout()
    h_comp.addWidget(QLabel(tm.get("lbl_compress_profile")))
    self.cmb_compress_profile = QComboBox()
    for profile_name in SAVE_PROFILE_CHOICES:
        self.cmb_compress_profile.addItem(
            tm.get(f"save_profile_{profile_name}"), userData=profile_name
        )
    default_index = self.cmb_compress_profile.findData(DEFAULT_COMPRESSION_SAVE_PROFILE)
    if default_index >= 0:
        self.cmb_compress_profile.setCurrentIndex(default_index)
    self.cmb_compress_profile.setToolTip(tm.get("tooltip_compress_profile"))
    h_comp.addWidget(self.cmb_compress_profile, 1)
    l_sec.addLayout(h_comp)
    b_comp = PrimaryButton(tm.get("btn_compress"))
    b_comp.setObjectName("actionBtn")
    b_comp.clicked.connect(self.action_compress)
    l_sec.addWidget(b_comp)
    content_layout.addWidget(grp_sec)

    content.setObjectName("toolPage")
    collapse_into_sections(self, content_layout, open_first=True)
    content_layout.addStretch()
    scroll.setWidget(content)
    layout.addWidget(scroll)
    add_tab(self.tabs, tab, tm.get("tab_edit"), icon="VPN")
