from __future__ import annotations

from PySide6.QtWidgets import (
    QGroupBox,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ....core.i18n import tm
from ...fluent_widgets import PrimaryButton, PushButton, QCheckBox, QComboBox
from ...tool_sections import collapse_into_sections
from ...widgets import FileSelectorWidget


def _create_extract_subtab(self):
    """추출 서브탭: 링크, 이미지, 테이블, 북마크, 정보, Markdown"""
    widget = QWidget()
    widget.setObjectName("advancedPage")
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    content = QWidget()
    content.setObjectName("advancedContent")
    layout = QVBoxLayout(content)
    layout.setSpacing(12)

    # 링크 추출
    grp_links = QGroupBox(tm.get("grp_extract_link"))
    l_links = QVBoxLayout(grp_links)
    self.sel_links = FileSelectorWidget()
    self.sel_links.pathChanged.connect(self._update_preview)
    l_links.addWidget(self.sel_links)
    b_links = PrimaryButton(tm.get("btn_extract_link"))
    b_links.setObjectName("actionBtn")
    b_links.setToolTip(tm.get("tooltip_extract_links"))
    b_links.clicked.connect(self.action_extract_links)
    l_links.addWidget(b_links)
    layout.addWidget(grp_links)

    # 이미지 추출
    grp_extract = QGroupBox(tm.get("grp_extract_img"))
    l_extract = QVBoxLayout(grp_extract)
    self.sel_extract = FileSelectorWidget()
    self.sel_extract.pathChanged.connect(self._update_preview)
    l_extract.addWidget(self.sel_extract)
    b_extract = PrimaryButton(tm.get("btn_extract_img_adv"))
    b_extract.setObjectName("actionBtn")
    b_extract.setToolTip(tm.get("tooltip_extract_images"))
    b_extract.clicked.connect(self.action_extract_images)
    l_extract.addWidget(b_extract)
    b_svg = PushButton(tm.get("btn_convert_to_svg"))
    b_svg.clicked.connect(self.action_convert_to_svg)
    l_extract.addWidget(b_svg)
    layout.addWidget(grp_extract)

    # 테이블 추출
    grp_table = QGroupBox(tm.get("grp_extract_table"))
    l_table = QVBoxLayout(grp_table)
    self.sel_table = FileSelectorWidget()
    self.sel_table.pathChanged.connect(self._update_preview)
    l_table.addWidget(self.sel_table)
    b_table = PrimaryButton(tm.get("btn_extract_table"))
    b_table.setObjectName("actionBtn")
    b_table.setToolTip(tm.get("tooltip_extract_tables"))
    b_table.clicked.connect(self.action_extract_tables)
    l_table.addWidget(b_table)
    layout.addWidget(grp_table)

    # 북마크 추출
    grp_bm = QGroupBox(tm.get("grp_extract_bookmark"))
    l_bm = QVBoxLayout(grp_bm)
    self.sel_bm = FileSelectorWidget()
    self.sel_bm.pathChanged.connect(self._update_preview)
    l_bm.addWidget(self.sel_bm)
    b_bm = PrimaryButton(tm.get("btn_extract_bookmark"))
    b_bm.setObjectName("actionBtn")
    b_bm.setToolTip(tm.get("tooltip_extract_bookmarks"))
    b_bm.clicked.connect(self.action_get_bookmarks)
    l_bm.addWidget(b_bm)
    layout.addWidget(grp_bm)

    # PDF 정보
    grp_info = QGroupBox(tm.get("grp_pdf_info"))
    l_info = QVBoxLayout(grp_info)
    self.sel_info = FileSelectorWidget()
    self.sel_info.pathChanged.connect(self._update_preview)
    l_info.addWidget(self.sel_info)
    b_info = PrimaryButton(tm.get("btn_extract_info"))
    b_info.setObjectName("actionBtn")
    b_info.setToolTip(tm.get("tooltip_pdf_info"))
    b_info.clicked.connect(self.action_pdf_info)
    l_info.addWidget(b_info)
    layout.addWidget(grp_info)

    # Markdown 추출
    grp_md = QGroupBox(tm.get("grp_extract_md"))
    l_md = QVBoxLayout(grp_md)
    self.sel_md = FileSelectorWidget()
    self.sel_md.pathChanged.connect(self._update_preview)
    l_md.addWidget(self.sel_md)
    # 좁은 도구 칸에서 옆으로 넘치지 않도록 라벨과 콤보를 세로로 쌓는다.
    # QHBoxLayout + WrapLayout 조합은 라벨+콤보를 한 묶음으로 묶어
    # 대체 폰트처럼 글자 폭이 넓어지면 최소 폭이 뷰포트를 넘긴다.
    md_mode_label = QLabel(tm.get("lbl_markdown_mode"))
    md_mode_label.setWordWrap(True)
    l_md.addWidget(md_mode_label)
    self.cmb_md_mode = QComboBox()
    markdown_modes = [
        (tm.get("markdown_mode_auto"), "auto"),
        (tm.get("markdown_mode_native"), "native"),
        (tm.get("markdown_mode_text"), "text"),
    ]
    for label, value in markdown_modes:
        self.cmb_md_mode.addItem(label, userData=value)
    l_md.addWidget(self.cmb_md_mode)
    self.chk_md_front_matter = QCheckBox(tm.get("chk_markdown_front_matter"))
    self.chk_md_front_matter.setChecked(False)
    l_md.addWidget(self.chk_md_front_matter)
    self.chk_md_page_markers = QCheckBox(tm.get("chk_markdown_page_markers"))
    self.chk_md_page_markers.setChecked(True)
    l_md.addWidget(self.chk_md_page_markers)
    self.chk_md_asset_placeholders = QCheckBox(
        tm.get("chk_markdown_asset_placeholders")
    )
    self.chk_md_asset_placeholders.setChecked(False)
    l_md.addWidget(self.chk_md_asset_placeholders)
    b_md = PrimaryButton(tm.get("btn_extract_md"))
    b_md.setObjectName("actionBtn")
    b_md.setToolTip(tm.get("tooltip_extract_markdown"))
    b_md.clicked.connect(self.action_extract_markdown)
    l_md.addWidget(b_md)
    layout.addWidget(grp_md)

    collapse_into_sections(self, layout)
    layout.addStretch()
    scroll.setWidget(content)
    main_layout = QVBoxLayout(widget)
    main_layout.setContentsMargins(0, 0, 0, 0)
    main_layout.addWidget(scroll)
    return widget
