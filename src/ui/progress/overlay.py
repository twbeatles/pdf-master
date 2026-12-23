from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...core.i18n import tm
from ..fluent_theme import ACCENT_DARK, ACCENT_LIGHT


class ProgressOverlayWidget(QFrame):
    """
    풀스크린 오버레이 진행 다이얼로그

    Features:
        - 반투명 배경
        - 중앙 정렬된 카드 UI
        - 진행바 + 취소 버튼
        - 작업 설명 표시
    """

    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_dark_theme = True
        self._setup_ui()
        self.hide()

    def _setup_ui(self):
        # 전체 오버레이 배경
        self.setStyleSheet("background: rgba(0, 0, 0, 0.7);")

        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 중앙 카드
        self.card = QFrame()
        self.card.setFixedSize(420, 200)
        self.card.setObjectName("progressCard")

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(30, 25, 30, 25)
        card_layout.setSpacing(16)

        self.title_label = QLabel(tm.get("progress_title"))
        card_layout.addWidget(self.title_label)

        # 설명
        self.desc_label = QLabel(tm.get("progress_desc"))
        self.desc_label.setWordWrap(True)
        card_layout.addWidget(self.desc_label)

        # 진행바
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(10)
        self.progress_bar.setTextVisible(False)
        card_layout.addWidget(self.progress_bar)

        # 진행률 텍스트
        self.progress_text = QLabel("0%")
        self.progress_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.progress_text)

        # 취소 버튼
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.cancel_btn = QPushButton(tm.get("progress_cancel"))
        self.cancel_btn.setMinimumHeight(32)
        self.cancel_btn.setMinimumWidth(88)
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        # 전역 QPushButton padding(12/24)을 덮어 텍스트 잘림 방지
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #dc2626;
                color: #ef4444;
                border-radius: 6px;
                font-weight: 600;
                font-size: 13px;
                padding: 4px 12px;
            }
            QPushButton:hover {
                background: rgba(239, 68, 68, 0.15);
            }
            QPushButton:pressed {
                background: rgba(239, 68, 68, 0.25);
            }
        """)
        self.cancel_btn.clicked.connect(self._on_cancel)
        btn_layout.addWidget(self.cancel_btn)

        btn_layout.addStretch()
        card_layout.addLayout(btn_layout)

        main_layout.addWidget(self.card)
        self._apply_card_style()

    def _apply_card_style(self):
        dark = self._is_dark_theme
        surface, border = ("#141922", "#2d3748") if dark else ("#ffffff", "#e2e8f0")
        text, muted = ("#f0f4f8", "#94a3b8") if dark else ("#1e293b", "#64748b")
        accent = ACCENT_DARK if dark else ACCENT_LIGHT
        self.card.setStyleSheet(f"""
            #progressCard {{
                background: {surface};
                border: 1px solid {border};
                border-radius: 8px;
            }}
        """)
        self.title_label.setStyleSheet(
            f"font-size: 16px; font-weight: 600; color: {text};"
            " background: transparent;"
        )
        for label in (self.desc_label, self.progress_text):
            label.setStyleSheet(
                f"font-size: 13px; color: {muted}; background: transparent;"
            )
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: none;
                border-radius: 5px;
                background: {border};
            }}
            QProgressBar::chunk {{
                background: {accent};
                border-radius: 5px;
            }}
        """)

    def set_theme(self, is_dark: bool):
        """테마 설정"""
        self._is_dark_theme = is_dark
        if is_dark:
            self.setStyleSheet("background: rgba(0, 0, 0, 0.7);")
        else:
            self.setStyleSheet("background: rgba(0, 0, 0, 0.5);")
        self._apply_card_style()

    def _sync_to_parent_geometry(self):
        parent = self.parent()
        if isinstance(parent, QWidget):
            self.setGeometry(parent.rect())

    def show_progress(self, title: str | None = None, description: str = ""):
        """오버레이 표시"""
        self.title_label.setText(title or tm.get("progress_title"))
        self.desc_label.setText(description or tm.get("progress_desc"))
        self.progress_bar.setValue(0)
        self.progress_text.setText("0%")
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.setText(tm.get("progress_cancel"))

        # 부모 크기에 맞게 조절
        self._sync_to_parent_geometry()

        self.show()
        self.raise_()

    def update_progress(self, value: int, description: str | None = None):
        """진행률 업데이트"""
        self.progress_bar.setValue(value)
        self.progress_text.setText(f"{value}%")
        if description:
            self.desc_label.setText(description)

        if value >= 100:
            self.title_label.setText(tm.get("progress_complete"))

    def hide_progress(self):
        """오버레이 숨기기"""
        self.hide()

    def set_cancelling(self, description: str | None = None):
        """취소 요청 후 대기 UI (네트워크 블로킹 구간 포함)."""
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setText(tm.get("progress_cancelling"))
        self.title_label.setText(tm.get("progress_cancelling"))
        self.desc_label.setText(description or tm.get("progress_cancelling_desc"))

    def _on_cancel(self):
        """취소 버튼 클릭"""
        self.set_cancelling(tm.get("progress_cancelling_desc"))
        self.cancelled.emit()

    def resizeEvent(self, a0: QResizeEvent | None):
        """부모 크기 변경 시 오버레이도 조절"""
        super().resizeEvent(a0)
        self._sync_to_parent_geometry()
