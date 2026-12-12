"""Modul dialog kustom untuk proses backup dan restore database terenkripsi."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.dialog.dialogtambahedituser import _create_password_field
from util.customdialog import CustomDialog
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap

_SVG_BACKUP_HERO = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
    "<defs>"
    '<linearGradient id="bkGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
    '<stop offset="0%" stop-color="#00F5A0"/>'
    '<stop offset="100%" stop-color="#00D9F5"/>'
    "</linearGradient>"
    "</defs>"
    '<path d="M12 2L4 5.5V11.2C4 16.3 7.4 20.9 12 22C16.6 20.9 20 16.3 20 '
    '11.2V5.5L12 2Z" fill="url(#bkGrad)" fill-opacity="0.18" '
    'stroke="url(#bkGrad)" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M12 15.2V8.4M12 8.4L9.2 11.2M12 8.4L14.8 11.2" '
    'stroke="url(#bkGrad)" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round"/>'
    '<path d="M9 17H15" stroke="#00F5A0" stroke-width="1.8" '
    'stroke-linecap="round"/>'
    "</svg>"
)

_SVG_RESTORE_HERO = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
    "<defs>"
    '<linearGradient id="rsGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
    '<stop offset="0%" stop-color="#FFB800"/>'
    '<stop offset="100%" stop-color="#FF5E62"/>'
    "</linearGradient>"
    "</defs>"
    '<path d="M12 2L4 5.5V11.2C4 16.3 7.4 20.9 12 22C16.6 20.9 20 16.3 20 '
    '11.2V5.5L12 2Z" fill="url(#rsGrad)" fill-opacity="0.18" '
    'stroke="url(#rsGrad)" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M8.8 12.4A3.6 3.6 0 1 0 10.1 9.2L8.6 10.3" '
    'stroke="url(#rsGrad)" stroke-width="1.9" stroke-linecap="round" '
    'stroke-linejoin="round"/>'
    '<path d="M8.6 7.5V10.3H11.4" stroke="#FFB800" stroke-width="1.9" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

_SVG_INFO_CHECK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
    '<circle cx="12" cy="12" r="9.5" fill="#00F5A0" fill-opacity="0.16" '
    'stroke="#00F5A0" stroke-width="1.8"/>'
    '<path d="M8.6 12.2L10.9 14.5L15.6 9.6" stroke="#00F5A0" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

_SVG_WARNING_TRIANGLE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
    '<path d="M12 3.2L21 19.2H3L12 3.2Z" fill="#FFB800" fill-opacity="0.16" '
    'stroke="#FFB800" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M12 9.4V13.8" stroke="#FFB800" stroke-width="2" '
    'stroke-linecap="round"/>'
    '<circle cx="12" cy="16.7" r="1.05" fill="#FFB800"/>'
    "</svg>"
)

_SVG_ERROR_ALERT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
    '<circle cx="12" cy="12" r="9.5" fill="#FF5C8A" fill-opacity="0.18" '
    'stroke="#FF5C8A" stroke-width="1.8"/>'
    '<path d="M12 7.8V12.8" stroke="#FF5C8A" stroke-width="2" '
    'stroke-linecap="round"/>'
    '<circle cx="12" cy="16.2" r="1.1" fill="#FF5C8A"/>'
    "</svg>"
)

_SVG_ACTION_BACKUP = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
    '<path d="M12 16V4M12 4L7.5 8.5M12 4L16.5 8.5" stroke="#061311" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M4 16.5V18.5C4 19.6 4.9 20.5 6 20.5H18C19.1 20.5 20 19.6 '
    '20 18.5V16.5" stroke="#061311" stroke-width="2.2" '
    'stroke-linecap="round"/>'
    "</svg>"
)

_SVG_ACTION_RESTORE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">'
    '<path d="M3.5 12A8.5 8.5 0 1 0 6.2 5.8L3.8 8" stroke="#1A0B08" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M3.8 3.6V8H8.2" stroke="#1A0B08" stroke-width="2.2" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)


def _build_folder_svg(color: str) -> str:
    """Membuat markup SVG ikon folder dengan warna garis kustom.

    Args:
        color: Kode warna heksadesimal untuk garis ikon.

    Returns:
        String markup SVG ikon folder.
    """
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        'fill="none">'
        '<path d="M3 6.5C3 5.4 3.9 4.5 5 4.5H9.4L11.4 6.8H19C20.1 6.8 21 '
        '7.7 21 8.8V17.5C21 18.6 20.1 19.5 19 19.5H5C3.9 19.5 3 18.6 3 '
        f'17.5V6.5Z" stroke="{color}" stroke-width="1.9" '
        'stroke-linejoin="round"/>'
        "</svg>"
    )


def _build_key_svg(color: str) -> str:
    """Membuat markup SVG ikon kunci keamanan dengan warna garis kustom.

    Args:
        color: Kode warna heksadesimal untuk garis ikon.

    Returns:
        String markup SVG ikon kunci.
    """
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        'fill="none">'
        f'<circle cx="8.2" cy="12" r="4.2" stroke="{color}" '
        'stroke-width="1.9"/>'
        f'<path d="M12.4 12H20.8M17.6 12V15.2M20.4 12V14.4" stroke="{color}" '
        'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg>"
    )


def _apply_glow_effect(
    widget: QWidget,
    color_hex: str,
    blur_radius: float = 22.0,
    alpha: int = 110,
    y_offset: float = 4.0,
) -> None:
    """Menerapkan efek bayangan berpendar lembut pada sebuah widget.

    Args:
        widget: Widget target yang diberi efek pendar.
        color_hex: Warna dasar efek dalam format heksadesimal.
        blur_radius: Radius keburaman pendar dalam piksel.
        alpha: Tingkat opasitas warna antara 0 hingga 255.
        y_offset: Pergeseran vertikal bayangan dalam piksel.
    """
    effect = QGraphicsDropShadowEffect(widget)
    glow_color = QColor(color_hex)
    glow_color.setAlpha(alpha)
    effect.setColor(glow_color)
    effect.setBlurRadius(blur_radius)
    effect.setOffset(0.0, y_offset)
    widget.setGraphicsEffect(effect)


def _set_placeholder_color(line_edit: QLineEdit, color_hex: str) -> None:
    """Mengatur warna teks placeholder agar harmonis dengan latar gelap.

    Args:
        line_edit: Widget QLineEdit yang akan disesuaikan paletnya.
        color_hex: Kode warna heksadesimal untuk teks placeholder.
    """
    palette = line_edit.palette()
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(color_hex))
    line_edit.setPalette(palette)


def _create_field_header(
    parent: QWidget,
    icon_svg: str,
    title: str,
    badge_text: str,
) -> QHBoxLayout:
    """Membuat baris header label input dengan ikon SVG dan lencana status.

    Args:
        parent: Widget induk untuk komponen label.
        icon_svg: Markup SVG ikon untuk bidang input.
        title: Teks judul bidang input.
        badge_text: Teks singkat lencana di sisi kanan.

    Returns:
        Tata letak QHBoxLayout berisi ikon, label judul, dan lencana.
    """
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(7)

    icon_label = QLabel(parent)
    icon_label.setPixmap(render_svg_pixmap(icon_svg, 15))
    icon_label.setFixedSize(16, 16)
    icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    title_label = QLabel(title, parent)
    title_label.setObjectName("fieldLabel")

    badge_label = QLabel(badge_text, parent)
    badge_label.setObjectName("fieldBadge")

    row.addWidget(icon_label)
    row.addWidget(title_label)
    row.addStretch(1)
    row.addWidget(badge_label)
    return row


@dataclass(frozen=True)
class BackupRestorePayload:
    """Data lokasi file dan kredensial untuk proses backup atau restore.

    Attributes:
        file_path: Lokasi file .bak tujuan backup atau sumber restore.
        password: Password akun SUPERUSER untuk enkripsi atau dekripsi.
    """

    file_path: Path
    password: str


class DialogBackupRestore(CustomDialog):
    """Dialog pemilih berkas dan otorisasi password Super User untuk backup/restore."""

    def __init__(
        self,
        mode: Literal["backup", "restore"],
        default_directory: Path | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi DialogBackupRestore sesuai operasi yang dipilih.

        Args:
            mode: Mode dialog, yaitu 'backup' atau 'restore'.
            default_directory: Direktori awal untuk pemilih berkas QFileDialog.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._mode: Literal["backup", "restore"] = mode
        self._default_dir: Path = (
            default_directory
            if default_directory is not None
            else Path.home() / "Documents"
        )
        self._payload: BackupRestorePayload | None = None

        is_backup = mode == "backup"
        self.setWindowTitle(
            "Backup Database Terenkripsi"
            if is_backup
            else "Restore Database Terenkripsi"
        )
        self.setFixedWidth(540)

        self._path_input = QLineEdit(self.content_widget)
        self._password_wrapper, self._password_input = _create_password_field(
            self.content_widget,
            "Masukkan password Super User",
        )
        self._browse_button = QPushButton(
            "Pilih Lokasi" if is_backup else "Pilih File",
            self.content_widget,
        )
        self._error_container = QFrame(self.content_widget)
        self._error_label = QLabel("", self._error_container)
        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._execute_button = QPushButton(
            "Mulai Backup" if is_backup else "Mulai Restore",
            self.content_widget,
        )

        self._setup_ui()
        self._connect_signals()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun kartu hero, banner keamanan, form input, dan baris aksi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(22, 18, 22, 22)
        main_layout.setSpacing(14)

        main_layout.addWidget(self._build_hero_card())
        main_layout.addWidget(self._build_notice_banner())
        main_layout.addWidget(self._build_form_card())
        main_layout.addWidget(self._build_error_banner())

        footer_divider = QFrame(self.content_widget)
        footer_divider.setObjectName("footerDivider")
        footer_divider.setFixedHeight(1)
        main_layout.addWidget(footer_divider)

        main_layout.addLayout(self._build_action_row())
        self.setLayout(main_layout)

    def _build_hero_card(self) -> QFrame:
        """Membangun kartu header hero dengan aksen neon dan ikon SVG.

        Returns:
            Widget QFrame kartu hero bagian atas dialog.
        """
        is_backup = self._mode == "backup"
        hero_card = QFrame(self.content_widget)
        hero_card.setObjectName("heroCardBackup" if is_backup else "heroCardRestore")

        outer_layout = QVBoxLayout(hero_card)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        accent_bar = QFrame(hero_card)
        accent_bar.setObjectName("topAccentBar")
        accent_bar.setFixedHeight(3)
        outer_layout.addWidget(accent_bar)

        body_row = QHBoxLayout()
        body_row.setContentsMargins(16, 14, 16, 14)
        body_row.setSpacing(14)

        icon_badge = QLabel(hero_card)
        icon_badge.setObjectName("heroIconBadge")
        icon_badge.setFixedSize(50, 50)
        icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_badge.setPixmap(
            render_svg_pixmap(
                _SVG_BACKUP_HERO if is_backup else _SVG_RESTORE_HERO,
                size=30,
            )
        )
        _apply_glow_effect(
            icon_badge,
            "#00F5A0" if is_backup else "#FFB800",
            blur_radius=20.0,
            alpha=95,
            y_offset=2.0,
        )

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(4)

        pill_row = QHBoxLayout()
        pill_row.setContentsMargins(0, 0, 0, 0)
        pill_label = QLabel(
            "MODE BACKUP  •  TERENKRIPSI"
            if is_backup
            else "MODE RESTORE  •  PEMULIHAN",
            hero_card,
        )
        pill_label.setObjectName("modePill")
        pill_row.addWidget(pill_label)
        pill_row.addStretch(1)

        title_label = QLabel(
            "Backup Database Terenkripsi"
            if is_backup
            else "Restore Database Terenkripsi",
            hero_card,
        )
        title_label.setObjectName("heroTitle")

        subtitle_label = QLabel(
            "Amankan salinan data ke berkas .bak portabel berproteksi sandi."
            if is_backup
            else "Pulihkan database lokal dari arsip .bak yang telah diverifikasi.",
            hero_card,
        )
        subtitle_label.setObjectName("heroSubtitle")
        subtitle_label.setWordWrap(True)

        text_col.addLayout(pill_row)
        text_col.addWidget(title_label)
        text_col.addWidget(subtitle_label)

        body_row.addWidget(icon_badge, 0, Qt.AlignmentFlag.AlignTop)
        body_row.addLayout(text_col, 1)
        outer_layout.addLayout(body_row)

        return hero_card

    def _build_notice_banner(self) -> QFrame:
        """Membangun panel informasi keamanan atau peringatan pemulihan.

        Returns:
            Widget QFrame banner informasi dengan ikon vektor.
        """
        is_backup = self._mode == "backup"
        notice_card = QFrame(self.content_widget)
        notice_card.setObjectName("infoBanner" if is_backup else "warningBanner")

        notice_row = QHBoxLayout(notice_card)
        notice_row.setContentsMargins(14, 12, 14, 12)
        notice_row.setSpacing(12)

        icon_label = QLabel(notice_card)
        icon_label.setObjectName("bannerIcon")
        icon_label.setFixedSize(28, 28)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setPixmap(
            render_svg_pixmap(
                _SVG_INFO_CHECK if is_backup else _SVG_WARNING_TRIANGLE,
                size=22,
            )
        )

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)

        notice_title = QLabel(
            "Backup Portabel Terenkripsi Password Super User"
            if is_backup
            else "Peringatan Pemulihan Database Lokal",
            notice_card,
        )
        notice_title.setObjectName("bannerTitle")

        notice_body = QLabel(
            (
                "File cadangan akan dienkripsi menggunakan password akun SUPERUSER "
                "saat ini sehingga dapat dipulihkan dengan aman di komputer lain."
            )
            if is_backup
            else (
                "Database aktif akan digantikan dengan isi file cadangan dan "
                "dienkripsi ulang memakai Random DEK unik komputer ini. Pastikan "
                "tidak ada transaksi yang sedang berlangsung."
            ),
            notice_card,
        )
        notice_body.setObjectName("bannerBody")
        notice_body.setWordWrap(True)

        text_layout.addWidget(notice_title)
        text_layout.addWidget(notice_body)

        notice_row.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        notice_row.addLayout(text_layout, 1)
        return notice_card

    def _build_form_card(self) -> QFrame:
        """Membangun kartu formulir pemilihan file backup dan otorisasi sandi.

        Returns:
            Widget QFrame yang memuat kontrol input file dan password.
        """
        is_backup = self._mode == "backup"
        accent_hex = "#00D9F5" if is_backup else "#FFB800"

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        _apply_glow_effect(
            form_card,
            "#000000",
            blur_radius=24.0,
            alpha=95,
            y_offset=6.0,
        )

        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(16, 16, 16, 16)
        form_layout.setSpacing(10)

        path_header = _create_field_header(
            form_card,
            _build_folder_svg(accent_hex),
            (
                "Lokasi File Backup (.bak)"
                if is_backup
                else "File Backup Sumber (.bak)"
            ),
            "ARSIP .BAK",
        )

        path_row = QHBoxLayout()
        path_row.setContentsMargins(0, 0, 0, 0)
        path_row.setSpacing(8)

        self._path_input.setObjectName("formLineEdit")
        self._path_input.setPlaceholderText(
            "Pilih lokasi penyimpanan file backup..."
            if is_backup
            else "Pilih file backup (.bak) yang akan dipulihkan..."
        )
        self._path_input.setMinimumHeight(38)
        _set_placeholder_color(self._path_input, "#6C7293")

        self._browse_button.setObjectName("browseButton")
        self._browse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._browse_button.setIcon(build_svg_icon(_build_folder_svg("#E2E8F0"), size=15))
        self._browse_button.setIconSize(QSize(15, 15))
        self._browse_button.setMinimumHeight(38)
        self._browse_button.setMinimumWidth(122)

        path_row.addWidget(self._path_input, 1)
        path_row.addWidget(self._browse_button)

        section_divider = QFrame(form_card)
        section_divider.setObjectName("formDivider")
        section_divider.setFixedHeight(1)

        password_header = _create_field_header(
            form_card,
            _build_key_svg(accent_hex),
            (
                "Password Akun Super User (Verifikasi & Kunci Backup)"
                if is_backup
                else "Password Super User File Backup"
            ),
            "SUPERUSER",
        )

        _set_placeholder_color(self._password_input, "#6C7293")

        form_layout.addLayout(path_header)
        form_layout.addLayout(path_row)
        form_layout.addSpacing(4)
        form_layout.addWidget(section_divider)
        form_layout.addSpacing(4)
        form_layout.addLayout(password_header)
        form_layout.addWidget(self._password_wrapper)
        return form_card

    def _build_error_banner(self) -> QFrame:
        """Membangun kontainer notifikasi eror validasi berikon SVG.

        Returns:
            Widget QFrame pesan eror dalam kondisi tersembunyi awal.
        """
        self._error_container.setObjectName("errorBanner")
        error_row = QHBoxLayout(self._error_container)
        error_row.setContentsMargins(12, 9, 12, 9)
        error_row.setSpacing(10)

        error_icon = QLabel(self._error_container)
        error_icon.setFixedSize(18, 18)
        error_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        error_icon.setPixmap(render_svg_pixmap(_SVG_ERROR_ALERT, 17))

        self._error_label.setObjectName("errorLabel")
        self._error_label.setWordWrap(True)

        error_row.addWidget(error_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        error_row.addWidget(self._error_label, 1)
        self._error_container.hide()
        return self._error_container

    def _build_action_row(self) -> QHBoxLayout:
        """Membangun baris tombol aksi Batal dan eksekusi utama.

        Returns:
            Tata letak QHBoxLayout berisi tombol aksi dialog.
        """
        is_backup = self._mode == "backup"
        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 2, 0, 0)
        button_row.setSpacing(10)
        button_row.addStretch(1)

        self._cancel_button.setObjectName("secondaryButton")
        self._cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_button.setMinimumHeight(40)
        self._cancel_button.setMinimumWidth(100)

        self._execute_button.setObjectName(
            "backupSolidButton" if is_backup else "warningSolidButton"
        )
        self._execute_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._execute_button.setIcon(
            build_svg_icon(
                _SVG_ACTION_BACKUP if is_backup else _SVG_ACTION_RESTORE,
                size=16,
            )
        )
        self._execute_button.setIconSize(QSize(16, 16))
        self._execute_button.setMinimumHeight(40)
        self._execute_button.setMinimumWidth(156)
        self._execute_button.setDefault(True)
        _apply_glow_effect(
            self._execute_button,
            "#00E5B0" if is_backup else "#FF8533",
            blur_radius=20.0,
            alpha=105,
            y_offset=3.0,
        )

        button_row.addWidget(self._cancel_button)
        button_row.addWidget(self._execute_button)
        return button_row

    def _connect_signals(self) -> None:
        """Menghubungkan aksi pemilih file, validasi input, dan tombol dialog."""
        self._browse_button.clicked.connect(self._handle_browse)
        self._cancel_button.clicked.connect(self.reject)
        self._execute_button.clicked.connect(self._handle_execute)
        self._path_input.textChanged.connect(self._clear_error)
        self._password_input.textChanged.connect(self._clear_error)

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS neon gradien untuk seluruh elemen dialog."""
        is_backup = self._mode == "backup"
        accent_start = "#00F5A0" if is_backup else "#FFB800"
        accent_end = "#00D9F5" if is_backup else "#FF5E62"
        accent_focus = "#00D9F5" if is_backup else "#FFB800"
        pill_bg = (
            "rgba(0, 245, 160, 0.14)"
            if is_backup
            else "rgba(255, 184, 0, 0.15)"
        )
        pill_border = (
            "rgba(0, 245, 160, 0.42)"
            if is_backup
            else "rgba(255, 184, 0, 0.45)"
        )
        badge_bg = (
            "rgba(0, 217, 245, 0.12)"
            if is_backup
            else "rgba(255, 184, 0, 0.12)"
        )
        badge_border = (
            "rgba(0, 217, 245, 0.30)"
            if is_backup
            else "rgba(255, 184, 0, 0.32)"
        )

        self.content_widget.setStyleSheet(
            f"""
            QWidget#CustomDialogContent {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #141522,
                    stop:0.55 #181928,
                    stop:1 #12131F
                );
                color: #E2E8F0;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }}
            QFrame#heroCardBackup {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(0, 245, 160, 0.16),
                    stop:0.55 rgba(0, 217, 245, 0.10),
                    stop:1 rgba(26, 28, 44, 0.96)
                );
                border: 1px solid rgba(0, 217, 245, 0.30);
                border-radius: 12px;
            }}
            QFrame#heroCardRestore {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 184, 0, 0.17),
                    stop:0.55 rgba(255, 94, 98, 0.11),
                    stop:1 rgba(26, 28, 44, 0.96)
                );
                border: 1px solid rgba(255, 184, 0, 0.32);
                border-radius: 12px;
            }}
            QFrame#topAccentBar {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {accent_start},
                    stop:1 {accent_end}
                );
                border: none;
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
            }}
            QLabel#heroIconBadge {{
                background-color: rgba(15, 17, 29, 0.85);
                border: 1.5px solid {pill_border};
                border-radius: 14px;
            }}
            QLabel#modePill {{
                background-color: {pill_bg};
                color: {accent_start};
                border: 1px solid {pill_border};
                border-radius: 9px;
                padding: 2px 9px;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.6px;
            }}
            QLabel#heroTitle {{
                color: #F8FAFC;
                font-size: 16px;
                font-weight: 700;
            }}
            QLabel#heroSubtitle {{
                color: #A6B0CF;
                font-size: 12px;
            }}
            QFrame#infoBanner {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(0, 245, 160, 0.11),
                    stop:1 rgba(0, 217, 245, 0.05)
                );
                border: 1px solid rgba(0, 245, 160, 0.28);
                border-left: 4px solid #00F5A0;
                border-radius: 10px;
            }}
            QFrame#warningBanner {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(255, 184, 0, 0.12),
                    stop:1 rgba(255, 94, 98, 0.06)
                );
                border: 1px solid rgba(255, 184, 0, 0.32);
                border-left: 4px solid #FFB800;
                border-radius: 10px;
            }}
            QLabel#bannerTitle {{
                color: #F8FAFC;
                font-size: 12.5px;
                font-weight: 700;
            }}
            QLabel#bannerBody {{
                color: #B8C2E0;
                font-size: 11.5px;
            }}
            QFrame#formCard {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1F2134,
                    stop:1 #191B2A
                );
                border: 1px solid #2E324B;
                border-radius: 12px;
            }}
            QFrame#formDivider {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(46, 50, 75, 0.15),
                    stop:0.5 rgba(120, 130, 175, 0.40),
                    stop:1 rgba(46, 50, 75, 0.15)
                );
                border: none;
            }}
            QFrame#footerDivider {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(46, 50, 75, 0.0),
                    stop:0.5 rgba(90, 98, 138, 0.45),
                    stop:1 rgba(46, 50, 75, 0.0)
                );
                border: none;
            }}
            QLabel#fieldLabel {{
                color: #DCE3F7;
                font-weight: 600;
                font-size: 12px;
            }}
            QLabel#fieldBadge {{
                background-color: {badge_bg};
                color: {accent_focus};
                border: 1px solid {badge_border};
                border-radius: 6px;
                padding: 1px 7px;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.4px;
            }}
            QLineEdit#formLineEdit {{
                background-color: #0F101B;
                color: #F1F5F9;
                selection-background-color: {accent_focus};
                selection-color: #091016;
                border: 1.5px solid #2D3149;
                border-radius: 10px;
                padding: 6px 13px;
                font-size: 12.5px;
            }}
            QLineEdit#formLineEdit:hover {{
                border: 1.5px solid #454B6E;
                background-color: #131524;
            }}
            QLineEdit#formLineEdit:focus {{
                border: 1.5px solid {accent_focus};
                background-color: #141729;
            }}
            QPushButton#eyeToggleButton {{
                background-color: #141626;
                color: #9AA5C7;
                border: 1.5px solid #2D3149;
                border-radius: 10px;
            }}
            QPushButton#eyeToggleButton:hover {{
                border: 1.5px solid {accent_focus};
                background-color: #1D2138;
                color: #F8FAFC;
            }}
            QPushButton#eyeToggleButton:pressed {{
                background-color: #252A46;
            }}
            QPushButton#browseButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #282C44,
                    stop:1 #1E2134
                );
                color: #E2E8F0;
                border: 1.5px solid #3D4263;
                border-radius: 10px;
                padding: 0px 14px;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton#browseButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #313756,
                    stop:1 #252942
                );
                border: 1.5px solid {accent_focus};
                color: #FFFFFF;
            }}
            QPushButton#browseButton:pressed {{
                background-color: #1B1E30;
            }}
            QFrame#errorBanner {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(255, 92, 138, 0.16),
                    stop:1 rgba(255, 92, 138, 0.08)
                );
                border: 1px solid rgba(255, 92, 138, 0.48);
                border-left: 4px solid #FF5C8A;
                border-radius: 10px;
            }}
            QLabel#errorLabel {{
                color: #FF87AA;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#backupSolidButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00F5A0,
                    stop:1 #00D9F5
                );
                color: #061311;
                border: none;
                border-radius: 10px;
                padding: 0px 20px;
                font-size: 13px;
                font-weight: 700;
            }}
            QPushButton#backupSolidButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #38FFB8,
                    stop:1 #4CE4FF
                );
            }}
            QPushButton#backupSolidButton:pressed {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00CC84,
                    stop:1 #00B5D1
                );
            }}
            QPushButton#warningSolidButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FFB800,
                    stop:1 #FF5E62
                );
                color: #1A0B08;
                border: none;
                border-radius: 10px;
                padding: 0px 20px;
                font-size: 13px;
                font-weight: 700;
            }}
            QPushButton#warningSolidButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FFCC3D,
                    stop:1 #FF7B7F
                );
            }}
            QPushButton#warningSolidButton:pressed {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #E0A100,
                    stop:1 #E04A4E
                );
            }}
            QPushButton#secondaryButton {{
                background-color: rgba(45, 49, 73, 0.55);
                color: #CBD5E1;
                border: 1.5px solid #3A3F5E;
                border-radius: 10px;
                padding: 0px 18px;
                font-weight: 600;
            }}
            QPushButton#secondaryButton:hover {{
                background-color: rgba(62, 68, 99, 0.85);
                border-color: #64748B;
                color: #FFFFFF;
            }}
            QPushButton#secondaryButton:pressed {{
                background-color: #25283D;
            }}
            """
        )

    def _show_error(self, message: str) -> None:
        """Menampilkan pesan kesalahan validasi pada banner eror dialog.

        Args:
            message: Pesan alasan validasi gagal.
        """
        self._error_label.setText(message)
        self._error_container.show()

    def _clear_error(self) -> None:
        """Menyembunyikan banner kesalahan saat pengguna mengubah input."""
        if self._error_container.isVisible():
            self._error_label.clear()
            self._error_container.hide()

    def _handle_browse(self) -> None:
        """Membuka jendela pemilih berkas sistem sesuai mode backup atau restore."""
        file_filter = "File Backup Terenkripsi (*.bak);;Semua File (*.*)"
        start_dir = self._default_dir if self._default_dir.exists() else Path.home()

        if self._mode == "backup":
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            suggested_file = start_dir / f"barokah_pos_backup_{timestamp}.bak"
            selected_path, _ = QFileDialog.getSaveFileName(
                self,
                "Simpan Backup Database Terenkripsi",
                str(suggested_file),
                file_filter,
            )
        else:
            selected_path, _ = QFileDialog.getOpenFileName(
                self,
                "Pilih File Backup Database Terenkripsi",
                str(start_dir),
                file_filter,
            )

        if selected_path:
            self._path_input.setText(selected_path)

    def _handle_execute(self) -> None:
        """Memvalidasi lokasi file dan password sebelum menerima hasil dialog."""
        raw_path = self._path_input.text().strip()
        password = self._password_input.text().strip()

        if not raw_path:
            self._show_error("Lokasi file backup wajib dipilih terlebih dahulu.")
            self._path_input.setFocus()
            return

        target_path = Path(raw_path)
        if self._mode == "backup" and target_path.suffix == "":
            target_path = target_path.with_suffix(".bak")

        if self._mode == "restore" and (
            not target_path.exists() or not target_path.is_file()
        ):
            self._show_error("File backup yang dipilih tidak ditemukan.")
            self._path_input.setFocus()
            return

        if not password:
            self._show_error("Password Super User tidak boleh kosong.")
            self._password_input.setFocus()
            return

        self._payload = BackupRestorePayload(
            file_path=target_path,
            password=password,
        )
        self.accept()

    def get_payload(self) -> BackupRestorePayload | None:
        """Mengembalikan path file dan password setelah dialog disetujui.

        Returns:
            Objek BackupRestorePayload jika disetujui, atau None jika dibatalkan.
        """
        return self._payload
