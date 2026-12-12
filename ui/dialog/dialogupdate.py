"""Dialog pembaruan wajib (Force Update) untuk aplikasi POS Barokah.

Modul ini menampilkan antarmuka pemblokiran modal saat ditemukan versi baru
yang wajib dipasang, baik melalui pembaruan otomatis Velopack maupun tautan
unduhan manual jika versi terpasang tertinggal terlalu jauh.

Catatan tampilan:
    Seluruh ikon dirender dari SVG inline (tanpa file eksternal) melalui
    util.helper.svg_helper.render_svg_pixmap, sedangkan efek neon memakai
    QGraphicsDropShadowEffect dan gradasi memakai qlineargradient di QSS.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QDesktopServices,
    QKeyEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.system.backup_backend import AutoUpdateBackupManager
from core.system.updater_backend import (
    DownloadProgress,
    UpdateCheckResult,
    UpdateDownloadWorker,
    UpdateStatus,
    apply_update_and_restart,
    format_bytes,
    get_expected_download_size,
)
from util.customdialog import CustomDialog
from util.helper.svg_helper import render_svg_pixmap

logger = logging.getLogger(__name__)


_SVG_AUTO_HERO = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#22D3EE"/>
      <stop offset="0.55" stop-color="#3B82F6"/>
      <stop offset="1" stop-color="#A855F7"/>
    </linearGradient>
  </defs>
  <rect x="2" y="2" width="60" height="60" rx="18" fill="url(#g)"/>
  <rect x="2" y="2" width="60" height="60" rx="18" fill="none"
        stroke="#FFFFFF" stroke-opacity="0.25" stroke-width="1.5"/>
  <path d="M32 15 v22" stroke="#FFFFFF" stroke-width="4.5"
        stroke-linecap="round"/>
  <path d="M22 29 l10 10 l10 -10" fill="none" stroke="#FFFFFF"
        stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M18 45 h28" stroke="#FFFFFF" stroke-width="4.5"
        stroke-linecap="round" stroke-opacity="0.85"/>
</svg>
"""

_SVG_MANUAL_HERO = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FB7185"/>
      <stop offset="0.55" stop-color="#F43F5E"/>
      <stop offset="1" stop-color="#F59E0B"/>
    </linearGradient>
  </defs>
  <rect x="2" y="2" width="60" height="60" rx="18" fill="url(#g)"/>
  <rect x="2" y="2" width="60" height="60" rx="18" fill="none"
        stroke="#FFFFFF" stroke-opacity="0.25" stroke-width="1.5"/>
  <path d="M32 14 L50 46 H14 Z" fill="none" stroke="#FFFFFF"
        stroke-width="4" stroke-linejoin="round"/>
  <path d="M32 26 v9" stroke="#FFFFFF" stroke-width="4.5"
        stroke-linecap="round"/>
  <circle cx="32" cy="41" r="2.6" fill="#FFFFFF"/>
</svg>
"""

_SVG_ARROW = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -12 48 48">
  <defs>
    <linearGradient id="a" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#585B70"/>
      <stop offset="1" stop-color="{accent}"/>
    </linearGradient>
  </defs>
  <path d="M4 12 H40" stroke="url(#a)" stroke-width="3"
        stroke-linecap="round" stroke-dasharray="2 5"/>
  <path d="M34 5 L43 12 L34 19" fill="none" stroke="{accent}"
        stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_SVG_DOT = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12">
  <circle cx="6" cy="6" r="5" fill="{color}" fill-opacity="0.25"/>
  <circle cx="6" cy="6" r="3" fill="{color}"/>
</svg>
"""

_SVG_SHIELD = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M12 2.5 L20 5.5 V11.5 C20 16.3 16.6 20.2 12 21.5
           C7.4 20.2 4 16.3 4 11.5 V5.5 Z"
        fill="#A6E3A1" fill-opacity="0.18" stroke="#A6E3A1"
        stroke-width="1.8" stroke-linejoin="round"/>
  <path d="M8.5 12 l2.4 2.4 l4.6 -4.8" fill="none" stroke="#A6E3A1"
        stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


class DialogUpdateWajib(CustomDialog):
    """Dialog modal pembaruan wajib yang tidak dapat dilewati oleh pengguna.

    Menangani dua skenario utama:
        1. Auto-update wajib dengan unduhan langsung dan restart otomatis.
        2. Update manual wajib melalui GitHub Releases jika versi tertinggal jauh.
    """

    def __init__(
        self,
        result: UpdateCheckResult,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi dialog pembaruan wajib.

        Args:
            result: Objek UpdateCheckResult berisi informasi versi dan status.
            parent: Widget induk opsional.
        """
        super().__init__(parent=parent)
        self._result = result
        self._allow_close: bool = False
        self._download_worker: UpdateDownloadWorker | None = None
        self._is_manual_mode: bool = (
            result.status == UpdateStatus.MANUAL_UPDATE_REQUIRED
        )
        self._expected_download_bytes: int = get_expected_download_size(
            result.update_info
        )

        self._accent: str = "#F43F5E" if self._is_manual_mode else "#3B82F6"
        self._accent_glow: str = "#FB7185" if self._is_manual_mode else "#22D3EE"

        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setFixedWidth(500)
        self.setWindowTitle(
            "Pembaruan Manual Diperlukan"
            if self._is_manual_mode
            else "Pembaruan Wajib Tersedia"
        )

        self._status_badge: QLabel
        self._title_label: QLabel
        self._desc_label: QLabel
        self._version_box: QFrame
        self._progress_bar: QProgressBar
        self._progress_label: QLabel
        self._progress_size_label: QLabel
        self._primary_btn: QPushButton
        self._exit_btn: QPushButton

        self._setup_ui()
        self._apply_styles()
        self._apply_effects()
        self._connect_signals()

    def _svg_label(
        self,
        svg: str,
        width: int,
        height: int,
        parent: QWidget | None = None,
    ) -> QLabel:
        """Membuat QLabel berisi ikon SVG.

        Args:
            svg: Kode SVG mentah.
            width: Lebar ikon.
            height: Tinggi ikon.
            parent: Widget induk opsional.

        Returns:
            QLabel yang menampilkan ikon.
        """
        dpr = max(1.0, self.devicePixelRatioF())
        label = QLabel(parent or self.content_widget)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setPixmap(render_svg_pixmap(svg, size=max(width, height), dpr=dpr))
        label.setFixedSize(width, height)
        label.setStyleSheet("background: transparent;")
        return label

    @staticmethod
    def _glow(color: str, blur: int = 28, alpha: int = 150) -> QGraphicsDropShadowEffect:
        """Membuat efek glow neon.

        Args:
            color: Warna heksadesimal glow.
            blur: Radius blur.
            alpha: Transparansi glow (0-255).

        Returns:
            Objek QGraphicsDropShadowEffect yang siap dipasang.
        """
        effect = QGraphicsDropShadowEffect()
        qcolor = QColor(color)
        qcolor.setAlpha(alpha)
        effect.setColor(qcolor)
        effect.setBlurRadius(blur)
        effect.setOffset(0, 0)
        return effect

    def _setup_ui(self) -> None:
        """Menyusun tata letak dan komponen antarmuka dialog."""
        content = self.content_widget
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(26, 24, 26, 24)
        main_layout.setSpacing(16)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(16)

        self._hero_icon = self._svg_label(
            _SVG_MANUAL_HERO if self._is_manual_mode else _SVG_AUTO_HERO,
            60,
            60,
            content,
        )
        header_row.addWidget(self._hero_icon, 0, Qt.AlignmentFlag.AlignTop)

        header_text_col = QVBoxLayout()
        header_text_col.setContentsMargins(0, 0, 0, 0)
        header_text_col.setSpacing(8)

        badge_text = (
            "VERSI TERTINGGAL JAUH"
            if self._is_manual_mode
            else "PEMBARUAN WAJIB"
        )
        badge_container = QFrame(content)
        badge_container.setObjectName(
            "manualBadge" if self._is_manual_mode else "autoBadge"
        )
        badge_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        badge_container.setFixedHeight(26)
        badge_layout = QHBoxLayout(badge_container)
        badge_layout.setContentsMargins(10, 0, 12, 0)
        badge_layout.setSpacing(6)
        badge_layout.addWidget(
            self._svg_label(
                _SVG_DOT.format(color=self._accent_glow), 10, 10, badge_container
            )
        )
        self._status_badge = QLabel(badge_text, badge_container)
        self._status_badge.setObjectName("badgeText")
        self._status_badge.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        badge_layout.addWidget(self._status_badge)

        badge_row = QHBoxLayout()
        badge_row.setContentsMargins(0, 0, 0, 0)
        badge_row.addWidget(badge_container)
        badge_row.addStretch()

        title_text = (
            "Unduh Ulang Versi Terbaru Secara Manual"
            if self._is_manual_mode
            else "Versi Baru BarokahPOS Siap Dipasang"
        )
        self._title_label = QLabel(title_text, content)
        self._title_label.setObjectName("updateTitle")
        self._title_label.setWordWrap(True)
        self._title_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )

        header_text_col.addLayout(badge_row)
        header_text_col.addWidget(self._title_label)
        header_row.addLayout(header_text_col, 1)

        desc_text = (
            "Versi aplikasi yang terpasang saat ini sudah tertinggal terlalu jauh "
            "dari rilis terbaru. Demi keamanan data transaksi dan kompatibilitas "
            "database, silakan unduh dan pasang installer terbaru secara manual "
            "melalui halaman GitHub Releases."
            if self._is_manual_mode
            else "Pembaruan ini bersifat wajib agar aplikasi tetap sinkron dan "
            "mendapatkan perbaikan keamanan terbaru. Database serta data transaksi "
            "Anda akan tetap aman selama proses pembaruan berlangsung."
        )
        self._desc_label = QLabel(desc_text, content)
        self._desc_label.setObjectName("updateDescription")
        self._desc_label.setWordWrap(True)
        self._desc_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )

        self._version_box = QFrame(content)
        self._version_box.setObjectName("versionCard")
        self._version_box.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._version_box.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        version_layout = QHBoxLayout(self._version_box)
        version_layout.setContentsMargins(18, 14, 18, 14)
        version_layout.setSpacing(12)

        current_col = self._build_version_column(
            "VERSI TERPASANG",
            f"v{self._result.current_version}",
            "currentVersionValue",
        )
        arrow_label = self._svg_label(
            _SVG_ARROW.format(accent=self._accent_glow), 48, 24, self._version_box
        )
        arrow_label.setObjectName("versionArrow")

        target_col = self._build_version_column(
            "VERSI TERBARU",
            f"v{self._result.target_version}",
            "targetVersionValue",
        )

        version_layout.addLayout(current_col, 1)
        version_layout.addWidget(arrow_label, 0, Qt.AlignmentFlag.AlignCenter)
        version_layout.addLayout(target_col, 1)

        safety_row = QHBoxLayout()
        safety_row.setContentsMargins(2, 0, 0, 0)
        safety_row.setSpacing(8)
        safety_row.addWidget(self._svg_label(_SVG_SHIELD, 16, 16, content))
        safety_label = QLabel("Data transaksi & database tetap aman", content)
        safety_label.setObjectName("safetyLabel")
        safety_row.addWidget(safety_label)
        safety_row.addStretch()

        progress_header_row = QHBoxLayout()
        progress_header_row.setContentsMargins(0, 0, 0, 0)
        progress_header_row.setSpacing(8)

        self._progress_label = QLabel("", content)
        self._progress_label.setObjectName("progressStatusLabel")
        self._progress_label.setWordWrap(True)
        self._progress_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )
        self._progress_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self._progress_label.hide()

        self._progress_size_label = QLabel("", content)
        self._progress_size_label.setObjectName("progressSizeLabel")
        self._progress_size_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._progress_size_label.setSizePolicy(
            QSizePolicy.Policy.Minimum,
            QSizePolicy.Policy.Minimum,
        )
        self._progress_size_label.hide()

        progress_header_row.addWidget(self._progress_label, 1)
        progress_header_row.addWidget(self._progress_size_label, 0)

        self._progress_bar = QProgressBar(content)
        self._progress_bar.setObjectName("updateProgressBar")
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat("%p%")
        self._progress_bar.setFixedHeight(18)
        self._progress_bar.hide()

        divider = QFrame(content)
        divider.setObjectName("divider")
        divider.setFixedHeight(1)

        button_row = QHBoxLayout()
        button_row.setSpacing(12)

        self._exit_btn = QPushButton("Keluar Aplikasi", content)
        self._exit_btn.setObjectName("exitButton")
        self._exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._exit_btn.setFixedHeight(42)

        primary_text = (
            "Buka Halaman Unduhan"
            if self._is_manual_mode
            else "Unduh & Pasang Sekarang"
        )
        self._primary_btn = QPushButton(primary_text, content)
        self._primary_btn.setObjectName(
            "manualActionButton" if self._is_manual_mode else "primaryActionButton"
        )
        self._primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._primary_btn.setFixedHeight(42)

        button_row.addWidget(self._exit_btn, 1)
        button_row.addWidget(self._primary_btn, 2)

        main_layout.addLayout(header_row)
        main_layout.addWidget(self._desc_label)
        main_layout.addWidget(self._version_box)
        main_layout.addLayout(safety_row)
        main_layout.addLayout(progress_header_row)
        main_layout.addWidget(self._progress_bar)
        main_layout.addWidget(divider)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _build_version_column(
        self,
        caption: str,
        version_text: str,
        value_object_name: str,
    ) -> QVBoxLayout:
        """Membuat kolom tampilan label dan nomor versi.

        Args:
            caption: Keterangan di atas nomor versi.
            version_text: Teks nomor versi yang ditampilkan.
            value_object_name: Nama objek QSS untuk label nilai versi.

        Returns:
            Objek QVBoxLayout berisi label keterangan dan nilai versi.
        """
        col = QVBoxLayout()
        col.setSpacing(4)

        caption_label = QLabel(caption, self._version_box)
        caption_label.setObjectName("versionCaption")
        caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        value_label = QLabel(version_text, self._version_box)
        value_label.setObjectName(value_object_name)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        col.addWidget(caption_label)
        col.addWidget(value_label)
        return col

    def _apply_effects(self) -> None:
        """Memasang efek glow neon pada elemen utama."""
        self._hero_icon.setGraphicsEffect(self._glow(self._accent_glow, 36, 140))
        self._primary_btn.setGraphicsEffect(self._glow(self._accent_glow, 30, 120))
        self._version_box.setGraphicsEffect(self._glow(self._accent, 26, 60))

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS bertema gelap dengan aksen neon/gradasi."""
        self.content_widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.content_widget.setStyleSheet(
            """
            QWidget#CustomDialogContent {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1B1B2F, stop:0.6 #161625, stop:1 #12121C);
                color: #F5F7FF;
                font-family: "Segoe UI", "Inter", sans-serif;
            }
            QFrame#autoBadge {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(34, 211, 238, 51), stop:1 rgba(168, 85, 247, 51));
                border: 1px solid rgba(34, 211, 238, 140);
                border-radius: 13px;
            }
            QFrame#manualBadge {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(251, 113, 133, 56), stop:1 rgba(245, 158, 11, 46));
                border: 1px solid rgba(251, 113, 133, 153);
                border-radius: 13px;
            }
            QFrame#autoBadge QLabel#badgeText {
                color: #67E8F9;
            }
            QFrame#manualBadge QLabel#badgeText {
                color: #FDA4AF;
            }
            QLabel#badgeText {
                background: transparent;
                font-size: 10px;
                font-weight: 700;
            }
            QLabel#updateTitle {
                color: #F5F7FF;
                font-size: 18px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#updateDescription {
                color: #A6ADC8;
                font-size: 13px;
                background: transparent;
            }
            QLabel#safetyLabel {
                color: #94E2B4;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }
            QFrame#versionCard {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #14141F, stop:1 #1A1A2C);
                border: 1px solid #2E2F45;
                border-radius: 12px;
            }
            QLabel#versionCaption {
                color: #6C7086;
                font-size: 10px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#currentVersionValue {
                color: #9AA0BC;
                font-size: 18px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#targetVersionValue {
                color: #4ADE80;
                font-size: 20px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#progressStatusLabel {
                color: #B4BEFE;
                font-size: 12px;
                background: transparent;
            }
            QLabel#progressSizeLabel {
                color: #67E8F9;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QProgressBar#updateProgressBar {
                background-color: #10101A;
                border: 1px solid #2E2F45;
                border-radius: 7px;
                color: #FFFFFF;
                font-size: 10px;
                font-weight: 700;
                text-align: center;
            }
            QProgressBar#updateProgressBar::chunk {
                border-radius: 6px;
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #22D3EE, stop:0.5 #3B82F6, stop:1 #A855F7);
            }
            QFrame#divider {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(49, 50, 68, 0), stop:0.5 #3A3B55, stop:1 rgba(49, 50, 68, 0));
                border: none;
            }
            QPushButton#primaryActionButton {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #06B6D4, stop:0.5 #3B82F6, stop:1 #8B5CF6);
                color: #FFFFFF;
                border: 1px solid rgba(255, 255, 255, 46);
                border-radius: 10px;
                font-size: 13px;
                font-weight: 700;
                padding: 0px 18px;
            }
            QPushButton#primaryActionButton:hover {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #22D3EE, stop:0.5 #60A5FA, stop:1 #A78BFA);
            }
            QPushButton#primaryActionButton:pressed {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0891B2, stop:0.5 #1D4ED8, stop:1 #6D28D9);
            }
            QPushButton#primaryActionButton:disabled {
                background-color: #262738;
                color: #7F849C;
                border: 1px solid #313244;
            }
            QPushButton#manualActionButton {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #F43F5E, stop:0.6 #FB7185, stop:1 #F59E0B);
                color: #FFFFFF;
                border: 1px solid rgba(255, 255, 255, 46);
                border-radius: 10px;
                font-size: 13px;
                font-weight: 700;
                padding: 0px 18px;
            }
            QPushButton#manualActionButton:hover {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #FB7185, stop:0.6 #FDA4AF, stop:1 #FBBF24);
            }
            QPushButton#manualActionButton:pressed {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #BE123C, stop:0.6 #E11D48, stop:1 #D97706);
            }
            QPushButton#exitButton {
                background-color: rgba(255, 255, 255, 10);
                color: #CDD6F4;
                border: 1px solid #3A3B55;
                border-radius: 10px;
                font-size: 13px;
                font-weight: 600;
                padding: 0px 14px;
            }
            QPushButton#exitButton:hover {
                background-color: rgba(243, 139, 168, 31);
                border: 1px solid rgba(243, 139, 168, 140);
                color: #F5C2D0;
            }
            QPushButton#exitButton:pressed {
                background-color: rgba(243, 139, 168, 56);
            }
            QPushButton#exitButton:disabled {
                background-color: transparent;
                color: #585B70;
                border: 1px solid #262738;
            }
            """
        )
        style = self.content_widget.style()
        if style is not None:
            style.unpolish(self.content_widget)
            style.polish(self.content_widget)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal tombol ke slot aksi masing-masing."""
        self._exit_btn.clicked.connect(self._handle_exit_application)
        if self._is_manual_mode:
            self._primary_btn.clicked.connect(self._handle_open_manual_download)
        else:
            self._primary_btn.clicked.connect(self._handle_start_auto_update)

    def _sync_dialog_size(self) -> None:
        """Menyesuaikan tinggi dialog agar konten dan bar progres tidak terpotong."""
        content_layout = self.layout()
        if content_layout is not None:
            content_layout.activate()
        container_layout = self._container.layout()
        if container_layout is not None:
            container_layout.activate()
        outer_layout = super().layout()
        if outer_layout is not None:
            outer_layout.activate()
        self.adjustSize()
        self._recenter_after_layout()

    @staticmethod
    def _format_size_detail(progress: DownloadProgress) -> str:
        """Menyusun teks ringkasan ukuran data dan kecepatan unduhan.

        Args:
            progress: Snapshot progres unduhan dari UpdateDownloadWorker.

        Returns:
            Teks ukuran data seperti '12.40 MB / 48.20 MB • 3.20 MB/s'.
        """
        if progress.total_bytes > 0:
            size_text = (
                f"{format_bytes(progress.downloaded_bytes)} / "
                f"{format_bytes(progress.total_bytes)}"
            )
        elif progress.downloaded_bytes > 0:
            size_text = f"{format_bytes(progress.downloaded_bytes)} diunduh"
        else:
            size_text = ""

        if (
            progress.phase == "downloading"
            and progress.speed_bytes_per_sec >= 1024.0
            and size_text
        ):
            return f"{size_text} • {format_bytes(progress.speed_bytes_per_sec)}/s"
        return size_text

    def _handle_open_manual_download(self) -> None:
        """Membuka halaman GitHub Releases di browser bawaan sistem."""
        opened = QDesktopServices.openUrl(QUrl(self._result.manual_url))
        self._progress_size_label.hide()
        self._progress_label.show()
        if opened:
            self._progress_label.setText(
                "Halaman unduhan telah dibuka di browser. Tutup aplikasi ini "
                "lalu jalankan installer terbaru yang telah diunduh."
            )
        else:
            self._progress_label.setText(
                f"Gagal membuka browser otomatis. Buka tautan ini secara manual: "
                f"{self._result.manual_url}"
            )
        self._sync_dialog_size()

    def _handle_start_auto_update(self) -> None:
        """Memulai pengunduhan paket pembaruan Velopack di latar belakang."""
        if self._result.update_info is None:
            self._on_download_failed("Metadata pembaruan Velopack tidak tersedia.")
            return

        self._primary_btn.setEnabled(False)
        self._exit_btn.setEnabled(False)
        self._primary_btn.setText("Mengunduh Pembaruan...")
        self._progress_label.setText("Menghubungkan ke server rilis...")
        self._progress_label.show()

        if self._expected_download_bytes > 0:
            self._progress_size_label.setText(
                f"0 B / {format_bytes(self._expected_download_bytes)}"
            )
            self._progress_size_label.show()
        else:
            self._progress_size_label.hide()

        self._progress_bar.setRange(0, 0)
        self._progress_bar.show()
        self._sync_dialog_size()

        worker = UpdateDownloadWorker(
            update_info=self._result.update_info,
            parent=self,
        )
        worker.download_progress.connect(self._on_download_progress)
        worker.download_finished.connect(self._on_download_finished)
        worker.download_failed.connect(self._on_download_failed)
        worker.finished.connect(worker.deleteLater)
        self._download_worker = worker
        worker.start()

    def _on_download_progress(self, progress: object) -> None:
        """Memperbarui bar progres, status fase, dan ukuran byte selama pengunduhan.

        Args:
            progress: Objek DownloadProgress dari sinyal UpdateDownloadWorker.
        """
        if not isinstance(progress, DownloadProgress):
            return

        size_detail = self._format_size_detail(progress)
        if size_detail:
            self._progress_size_label.setText(size_detail)
            self._progress_size_label.show()
        else:
            self._progress_size_label.hide()

        if progress.phase == "connecting":
            self._progress_bar.setRange(0, 0)
            self._progress_label.setText("Menghubungkan ke server rilis...")
            return

        if self._progress_bar.maximum() == 0:
            self._progress_bar.setRange(0, 100)

        self._progress_bar.setValue(progress.percent)

        if progress.phase == "patching":
            self._progress_label.setText(
                f"Menerapkan patch pembaruan... {progress.percent}%"
            )
        elif progress.phase == "preparing":
            self._progress_label.setText(
                "Paket pembaruan sudah tersedia di perangkat. Memverifikasi..."
            )
        elif progress.phase == "verifying":
            self._progress_label.setText(
                "Memverifikasi & menyiapkan paket pembaruan..."
            )
        elif progress.phase == "finished":
            self._progress_label.setText(
                "Unduhan selesai. Menerapkan pembaruan dan memulai ulang aplikasi..."
            )
        else:
            self._progress_label.setText(
                f"Mengunduh paket pembaruan... {progress.percent}%"
            )

    def _on_download_finished(self) -> None:
        """Menerapkan pembaruan dan memulai ulang aplikasi setelah unduhan selesai."""
        if self._progress_bar.maximum() == 0:
            self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(100)
        self._progress_label.setText(
            "Unduhan selesai. Menerapkan pembaruan dan memulai ulang aplikasi..."
        )
        if self._result.update_info is None:
            self._on_download_failed("Objek pembaruan hilang setelah unduhan.")
            return

        auto_backup_manager = AutoUpdateBackupManager()
        if auto_backup_manager.is_enabled():
            self._progress_label.setText(
                "Membuat backup database tanpa enkripsi sebelum pembaruan..."
            )
            QApplication.processEvents()
            backup_result = auto_backup_manager.prepare_backup_before_update(
                current_version=self._result.current_version,
                target_version=self._result.target_version,
            )
            if not backup_result.is_success:
                self._allow_close = False
                self._on_download_failed(
                    f"Backup pra-pembaruan gagal: {backup_result.message}"
                )
                return

        self._progress_label.setText(
            "Menerapkan pembaruan dan memulai ulang aplikasi..."
        )
        QApplication.processEvents()

        try:
            self._allow_close = True
            apply_update_and_restart(self._result.update_info)
            self.accept()
            app = QApplication.instance()
            if app is not None:
                app.quit()
        except Exception as exc:
            self._allow_close = False
            auto_backup_manager.cancel_pending_backup()
            logger.exception("Gagal menerapkan pembaruan Velopack.")
            self._on_download_failed(f"Gagal memasang pembaruan: {exc}")

    def _on_download_failed(self, error_message: str) -> None:
        """Menampilkan pesan kesalahan unduhan dan mengizinkan percobaan ulang.

        Args:
            error_message: Detail kesalahan yang terjadi selama proses pembaruan.
        """
        self._download_worker = None
        if self._progress_bar.maximum() == 0:
            self._progress_bar.setRange(0, 100)
            self._progress_bar.setValue(0)
        self._progress_size_label.hide()
        self._progress_label.setText(
            f"Pembaruan gagal: {error_message}. Periksa koneksi internet lalu coba lagi."
        )
        self._progress_label.show()
        self._primary_btn.setText("Coba Unduh Lagi")
        self._primary_btn.setEnabled(True)
        self._exit_btn.setEnabled(True)
        self._sync_dialog_size()

    def _handle_exit_application(self) -> None:
        """Menutup dialog dan menghentikan seluruh aplikasi secara bersih."""
        self._allow_close = True
        self.accept()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def reject(self) -> None:
        """Mencegah penutupan dialog melalui tombol tutup title bar."""
        if self._allow_close:
            super().reject()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Mengabaikan tombol Escape agar dialog pembaruan wajib tidak tertutup.

        Args:
            event: Event penekanan tombol papan ketik.
        """
        if event.key() == Qt.Key.Key_Escape:
            event.ignore()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Memblokir event penutupan jendela kecuali diizinkan secara eksplisit.

        Args:
            event: Event penutupan jendela Qt.
        """
        if not self._allow_close:
            event.ignore()
            return
        super().closeEvent(event)
