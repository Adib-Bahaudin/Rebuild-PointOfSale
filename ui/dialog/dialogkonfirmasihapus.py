"""Modul dialog kustom untuk menambah atau mengonfirmasi aksi destruktif seperti hapus user dan bersihkan log."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from util.customdialog import CustomDialog
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap


SVG_DANGER_EMBLEM = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="none">'
    '<defs>'
    '<linearGradient id="dangerGrad" x1="4" y1="4" x2="44" y2="44" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#F43F5E"/>'
    '<stop offset="55%" stop-color="#EC4899"/>'
    '<stop offset="100%" stop-color="#F59E0B"/>'
    '</linearGradient>'
    '</defs>'
    '<rect x="3" y="3" width="42" height="42" rx="13" fill="#180D1C" '
    'stroke="url(#dangerGrad)" stroke-width="2"/>'
    '<path d="M24 13L35 32.5H13L24 13Z" fill="url(#dangerGrad)" fill-opacity="0.18" '
    'stroke="url(#dangerGrad)" stroke-width="2" stroke-linejoin="round"/>'
    '<line x1="24" y1="20.5" x2="24" y2="26.5" stroke="#FB7185" stroke-width="2.3" stroke-linecap="round"/>'
    '<circle cx="24" cy="29.5" r="1.3" fill="#FBBF24"/>'
    "</svg>"
)

SVG_PULSE_DOT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
    '<circle cx="8" cy="8" r="6" fill="{color}" fill-opacity="0.28"/>'
    '<circle cx="8" cy="8" r="3" fill="{color}"/>'
    "</svg>"
)

SVG_CANCEL_X = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<line x1="18" y1="6" x2="6" y2="18"/>'
    '<line x1="6" y1="6" x2="18" y2="18"/>'
    "</svg>"
)

SVG_TRASH_CONFIRM = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.1" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="3 6 5 6 21 6"/>'
    '<path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
    '<line x1="10" y1="11" x2="10" y2="17"/>'
    '<line x1="14" y1="11" x2="14" y2="17"/>'
    "</svg>"
)


class DialogKonfirmasiHapus(CustomDialog):
    """Dialog konfirmasi bergaya neon-peringatan untuk tindakan yang tidak dapat dibatalkan."""

    def __init__(
        self,
        title: str,
        headline: str,
        description: str,
        confirm_button_text: str = "Ya, Hapus",
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi DialogKonfirmasiHapus.

        Args:
            title: Judul jendela pada title bar dialog.
            headline: Judul singkat tindakan yang akan dikonfirmasi.
            description: Penjelasan dampak tindakan secara rinci.
            confirm_button_text: Label teks pada tombol konfirmasi berwarna merah.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._headline = headline
        self._description = description
        self._confirm_text = confirm_button_text

        self.setWindowTitle(title)
        self.setFixedWidth(460)

        self._cancel_button = QPushButton("  Batal", self.content_widget)
        self._confirm_button = QPushButton(
            f"  {confirm_button_text}", self.content_widget
        )

        self._setup_ui()
        self._connect_signals()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun kartu peringatan destruktif bergaya neon dan pasangan tombol konfirmasi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(22, 18, 22, 20)
        main_layout.setSpacing(16)

        warning_card = QFrame(self.content_widget)
        warning_card.setObjectName("dangerCard")
        warning_card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        shadow = QGraphicsDropShadowEffect(warning_card)
        shadow.setBlurRadius(32)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(244, 63, 94, 42))
        warning_card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(warning_card)
        card_layout.setContentsMargins(18, 14, 18, 18)
        card_layout.setSpacing(12)

        accent_bar = QFrame(warning_card)
        accent_bar.setFixedHeight(3)
        accent_bar.setStyleSheet(
            """
            QFrame {
                border: none;
                border-radius: 1px;
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #F43F5E,
                    stop:0.55 #EC4899,
                    stop:1 #F59E0B
                );
            }
            """
        )

        body_row = QHBoxLayout()
        body_row.setContentsMargins(0, 2, 0, 0)
        body_row.setSpacing(14)

        emblem_label = QLabel(warning_card)
        emblem_label.setFixedSize(QSize(48, 48))
        emblem_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem_label.setPixmap(render_svg_pixmap(SVG_DANGER_EMBLEM, size=48))
        emblem_label.setStyleSheet("background: transparent; border: none;")

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(6)

        badge_pill = QFrame(warning_card)
        badge_pill.setObjectName("dangerBadgePill")
        badge_layout = QHBoxLayout(badge_pill)
        badge_layout.setContentsMargins(9, 3, 10, 3)
        badge_layout.setSpacing(5)

        pulse_dot = QLabel(badge_pill)
        pulse_dot.setFixedSize(QSize(10, 10))
        pulse_dot.setPixmap(
            render_svg_pixmap(SVG_PULSE_DOT.replace("{color}", "#FB7185"), size=10)
        )
        pulse_dot.setStyleSheet("background: transparent; border: none;")

        badge = QLabel("TINDAKAN PERMANEN", badge_pill)
        badge.setObjectName("dangerBadge")

        badge_layout.addWidget(pulse_dot)
        badge_layout.addWidget(badge)

        headline_label = QLabel(self._headline, warning_card)
        headline_label.setObjectName("headlineLabel")
        headline_label.setWordWrap(True)

        desc_label = QLabel(self._description, warning_card)
        desc_label.setObjectName("descriptionLabel")
        desc_label.setWordWrap(True)

        text_col.addWidget(badge_pill, 0, Qt.AlignmentFlag.AlignLeft)
        text_col.addWidget(headline_label)
        text_col.addWidget(desc_label)

        body_row.addWidget(emblem_label, 0, Qt.AlignmentFlag.AlignTop)
        body_row.addLayout(text_col, 1)

        card_layout.addWidget(accent_bar)
        card_layout.addLayout(body_row)
        main_layout.addWidget(warning_card)

        button_row = QHBoxLayout()
        button_row.setSpacing(10)
        button_row.addStretch(1)

        self._cancel_button.setObjectName("secondaryButton")
        self._cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_button.setMinimumHeight(40)
        self._cancel_button.setMinimumWidth(104)
        self._cancel_button.setIcon(
            build_svg_icon(SVG_CANCEL_X, color="#94A3B8", size=15)
        )
        self._cancel_button.setIconSize(QSize(15, 15))
        self._cancel_button.setDefault(True)

        self._confirm_button.setObjectName("dangerSolidButton")
        self._confirm_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._confirm_button.setMinimumHeight(40)
        self._confirm_button.setMinimumWidth(142)
        self._confirm_button.setIcon(
            build_svg_icon(SVG_TRASH_CONFIRM, color="#FFFFFF", size=15)
        )
        self._confirm_button.setIconSize(QSize(15, 15))

        button_row.addWidget(self._cancel_button)
        button_row.addWidget(self._confirm_button)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _connect_signals(self) -> None:
        """Menghubungkan tombol batal ke reject dan tombol hapus ke accept."""
        self._cancel_button.clicked.connect(self.reject)
        self._confirm_button.clicked.connect(self.accept)

    def _apply_styles(self) -> None:
        """Menerapkan gaya visual gelap neon-gradien untuk dialog konfirmasi destruktif."""
        self.content_widget.setStyleSheet(
            """
            QWidget#CustomDialogContent {
                background-color: #080E1D;
                color: #F1F5F9;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }
            QFrame#dangerCard {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0F172A,
                    stop:0.6 #14172B,
                    stop:1 #1B1325
                );
                border: 1px solid rgba(244, 63, 94, 0.36);
                border-radius: 14px;
            }
            QFrame#dangerBadgePill {
                background-color: rgba(244, 63, 94, 0.14);
                border: 1px solid rgba(251, 113, 133, 0.42);
                border-radius: 10px;
            }
            QLabel#dangerBadge {
                color: #FDA4AF;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.7px;
                background: transparent;
                border: none;
            }
            QLabel#headlineLabel {
                color: #F8FAFC;
                font-size: 15px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#descriptionLabel {
                color: #94A3B8;
                font-size: 12px;
                background: transparent;
            }
            QPushButton#secondaryButton {
                background-color: rgba(30, 41, 59, 0.78);
                color: #E2E8F0;
                border: 1px solid rgba(148, 163, 184, 0.25);
                border-radius: 10px;
                padding: 0px 16px;
                font-weight: 600;
            }
            QPushButton#secondaryButton:hover {
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.45);
                color: #BAE6FD;
            }
            QPushButton#secondaryButton:pressed {
                background-color: rgba(56, 189, 248, 0.24);
            }
            QPushButton#dangerSolidButton {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #F43F5E,
                    stop:0.55 #E11D48,
                    stop:1 #DB2777
                );
                color: #FFFFFF;
                border: 1px solid rgba(253, 164, 175, 0.40);
                border-radius: 10px;
                padding: 0px 18px;
                font-weight: 700;
            }
            QPushButton#dangerSolidButton:hover {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FB7185,
                    stop:0.55 #F43F5E,
                    stop:1 #EC4899
                );
                border: 1px solid rgba(254, 205, 211, 0.65);
            }
            QPushButton#dangerSolidButton:pressed {
                background-color: #BE123C;
            }
            """
        )
