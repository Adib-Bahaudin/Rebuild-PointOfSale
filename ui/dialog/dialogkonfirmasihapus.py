"""Modul dialog konfirmasi aksi destruktif seperti hapus user dan bersihkan log."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from util.customdialog import CustomDialog


class DialogKonfirmasiHapus(CustomDialog):
    """Dialog konfirmasi bergaya peringatan untuk tindakan yang tidak dapat dibatalkan."""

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
        self.setFixedWidth(430)

        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._confirm_button = QPushButton(confirm_button_text, self.content_widget)

        self._setup_ui()
        self._connect_signals()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun kartu peringatan destruktif dan pasangan tombol konfirmasi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(22, 18, 22, 20)
        main_layout.setSpacing(16)

        warning_card = QFrame(self.content_widget)
        warning_card.setObjectName("dangerCard")
        card_layout = QVBoxLayout(warning_card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(8)

        badge = QLabel("TINDAKAN PERMANEN", warning_card)
        badge.setObjectName("dangerBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        headline_label = QLabel(self._headline, warning_card)
        headline_label.setObjectName("headlineLabel")
        headline_label.setWordWrap(True)

        desc_label = QLabel(self._description, warning_card)
        desc_label.setObjectName("descriptionLabel")
        desc_label.setWordWrap(True)

        card_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignLeft)
        card_layout.addWidget(headline_label)
        card_layout.addWidget(desc_label)
        main_layout.addWidget(warning_card)

        button_row = QHBoxLayout()
        button_row.setSpacing(10)
        button_row.addStretch(1)

        self._cancel_button.setObjectName("secondaryButton")
        self._cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_button.setMinimumHeight(38)
        self._cancel_button.setMinimumWidth(96)
        self._cancel_button.setDefault(True)

        self._confirm_button.setObjectName("dangerSolidButton")
        self._confirm_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._confirm_button.setMinimumHeight(38)
        self._confirm_button.setMinimumWidth(130)

        button_row.addWidget(self._cancel_button)
        button_row.addWidget(self._confirm_button)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _connect_signals(self) -> None:
        """Menghubungkan tombol batal ke reject dan tombol hapus ke accept."""
        self._cancel_button.clicked.connect(self.reject)
        self._confirm_button.clicked.connect(self.accept)

    def _apply_styles(self) -> None:
        """Menerapkan gaya visual peringatan merah lembut konsisten dengan tema gelap."""
        self.content_widget.setStyleSheet(
            """
            QWidget#CustomDialogContent {
                background-color: #181825;
                color: #CDD6F4;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }
            QFrame#dangerCard {
                background-color: #1E1E2E;
                border: 1px solid rgba(243, 139, 168, 0.40);
                border-left: 4px solid #F38BA8;
                border-radius: 10px;
            }
            QLabel#dangerBadge {
                background-color: rgba(243, 139, 168, 0.16);
                color: #F38BA8;
                border: 1px solid rgba(243, 139, 168, 0.45);
                border-radius: 8px;
                padding: 3px 10px;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }
            QLabel#headlineLabel {
                color: #F5F7FF;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#descriptionLabel {
                color: #A6ADC8;
                font-size: 12px;
                line-height: 1.4;
            }
            QPushButton#secondaryButton {
                background-color: #313244;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 8px;
                padding: 0px 14px;
                font-weight: 600;
            }
            QPushButton#secondaryButton:hover {
                background-color: #45475A;
            }
            QPushButton#dangerSolidButton {
                background-color: #E11D48;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 0px 16px;
                font-weight: 700;
            }
            QPushButton#dangerSolidButton:hover {
                background-color: #F43F5E;
            }
            QPushButton#dangerSolidButton:pressed {
                background-color: #BE123C;
            }
            """
        )