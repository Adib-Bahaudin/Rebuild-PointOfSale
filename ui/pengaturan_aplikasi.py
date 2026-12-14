"""Modul antarmuka frontend halaman Pengaturan Aplikasi POS."""

from __future__ import annotations

import platform
from datetime import date
from typing import TYPE_CHECKING

from PySide6.QtCore import QSize, Qt, Signal, qVersion
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config import (
    APP_DATA_DIR,
    APP_NAME,
    APP_VERSION,
    GITHUB_REPO_OWNER,
    GITHUB_REPO_PROFILE,
    GITHUB_REPO_URL,
    IS_PRODUCTION,
    MANUAL_RELEASE_URL,
    ORGANIZATION_NAME,
    get_asset_path,
)
from core.system.printer.models import (
    PaperWidthMm,
    PrinterConfig,
    PrinterInfo,
    PrinterMode,
)
from core.system.system_config import SystemConfig
from util.customtooltip import TooltipPosition, TooltipStyle, attach_tooltip
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap

if TYPE_CHECKING:
    from util.core.pengaturan_aplikasi_helper import PengaturanAplikasiHelper

SVG_PRINTER = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="6 9 6 2 18 2 18 9"/>'
    '<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16'
    'a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/>'
    '<rect x="6" y="14" width="12" height="8"/>'
    "</svg>"
)

SVG_APP_SETTINGS = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="3"/>'
    '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06'
    "a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09"
    "A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83"
    "l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09"
    "A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83"
    "l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09"
    "a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83"
    "l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09"
    'a1.65 1.65 0 0 0-1.51 1Z"/>'
    "</svg>"
)

SVG_SYSTEM = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="4" y="4" width="16" height="16" rx="2"/>'
    '<rect x="9" y="9" width="6" height="6"/>'
    '<path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/>'
    '<path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/>'
    "</svg>"
)

SVG_INFO = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="10"/>'
    '<path d="M12 16v-4"/><path d="M12 8h.01"/>'
    "</svg>"
)

SVG_REFRESH = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="23 4 23 10 17 10"/>'
    '<path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>'
    "</svg>"
)

SVG_SAVE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/>'
    '<polyline points="17 21 17 13 7 13 7 21"/>'
    '<polyline points="7 3 7 8 15 8"/>'
    "</svg>"
)

SVG_DANGER_ALERT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.1" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94'
    'a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z"/>'
    '<line x1="12" y1="9" x2="12" y2="13"/>'
    '<line x1="12" y1="17" x2="12.01" y2="17"/>'
    "</svg>"
)

SVG_USER = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>'
    '<circle cx="12" cy="7" r="4"/>'
    "</svg>"
)

SVG_TAG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M20.59 13.41 12 22l-9-9V4h9l8.59 8.59a2 2 0 0 1 0 2.82Z"/>'
    '<line x1="7" y1="7" x2="7.01" y2="7"/>'
    "</svg>"
)

SVG_GITHUB = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61'
    "c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1"
    "S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1"
    "A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7"
    'A3.37 3.37 0 0 0 9 18.13V22"/>'
    "</svg>"
)

SVG_DOWNLOAD = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
    '<polyline points="7 10 12 15 17 10"/>'
    '<line x1="12" y1="15" x2="12" y2="3"/>'
    "</svg>"
)


class PengaturanAplikasiPage(QWidget):
    """Halaman pengaturan printer thermal, sistem, dan informasi aplikasi.

    Signals:
        save_config_requested: Dipancarkan membawa objek PrinterConfig saat tombol
            Simpan ditekan.
        save_system_config_requested: Dipancarkan membawa objek SystemConfig saat
            pengaturan sistem disimpan.
        test_print_requested: Dipancarkan membawa objek PrinterConfig saat tombol
            Test Cetak ditekan.
        refresh_printers_requested: Dipancarkan saat pengguna meminta pemindaian
            ulang printer.
        page_entered: Dipancarkan saat halaman dibuka melalui navigasi MainShell.
    """

    save_config_requested = Signal(object)
    save_system_config_requested = Signal(object)
    test_print_requested = Signal(object)
    refresh_printers_requested = Signal()
    page_entered = Signal()

    _pengaturan_aplikasi_helper: PengaturanAplikasiHelper

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi halaman PengaturanAplikasiPage.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("pengaturanAplikasiPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._detected_printers: list[PrinterInfo] = []
        self._extra_keywords: list[str] = []

        self._mode_combo = QComboBox(self)
        self._printer_combo = QComboBox(self)
        self._printer_meta_label = QLabel("Belum ada printer dipilih.", self)
        self._paper_width_combo = QComboBox(self)
        self._copies_spin = QSpinBox(self)
        self._auto_print_check = QCheckBox(
            "Cetak nota otomatis saat transaksi selesai",
            self,
        )
        self._default_print_receipt_check = QCheckBox(
            "Default cetak nota setiap transaksi (jika nonaktif: tanpa nota)",
            self,
        )
        self._default_print_receipt_tooltip = attach_tooltip(
            self._default_print_receipt_check,
            "Centang agar opsi 'Cetak Nota Transaksi' di kasir aktif secara bawaan "
            "setiap transaksi. Hilangkan centang untuk mode bawaan tanpa nota.",
            position=TooltipPosition.TOP_LEFT,
            style=TooltipStyle(max_width=1000),
        )
        self._auto_cut_check = QCheckBox(
            "Potong kertas otomatis (Auto-Cut ESC/POS)",
            self,
        )
        self._cash_drawer_check = QCheckBox(
            "Buka laci kasir saat mencetak (RJ11)",
            self,
        )

        self._store_name_input = QLineEdit(self)
        self._store_address_input = QLineEdit(self)
        self._store_phone_input = QLineEdit(self)
        self._footer_input = QLineEdit(self)
        self._preview_output = QPlainTextEdit(self)

        self._refresh_button = QPushButton("  Pindai Printer", self)
        self._test_print_button = QPushButton("  Test Cetak", self)
        self._save_button = QPushButton("  Simpan Pengaturan", self)

        self._auto_backup_restore_check = QCheckBox(
            "Auto Backup & Restore saat update",
            self,
        )
        self._auto_backup_restore_tooltip = attach_tooltip(
            self._auto_backup_restore_check,
            "KEPUTUSAN FATAL: Jika aktif, aplikasi membuat backup database tanpa "
            "enkripsi sebelum proses update, memulihkan & mengunci kembali database "
            "sebelum login, lalu menghapus file backup sementara setelah restore "
            "sukses. Jika dinonaktifkan, update berjalan tanpa pemulihan database "
            "otomatis.",
            position=TooltipPosition.TOP_LEFT,
            style=TooltipStyle(max_width=520),
        )
        self._save_system_button = QPushButton("  Simpan Pengaturan Sistem", self)

        self._tabs = QTabWidget(self)
        self._printer_tab = QWidget(self)
        self._printer_tab.setObjectName("tabPage")
        self._system_tab = QWidget(self)
        self._system_tab.setObjectName("tabPage")
        self._info_tab = QWidget(self)
        self._info_tab.setObjectName("tabPage")

        self._setup_ui()
        self._connect_signals()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun struktur header dan tab pengaturan (Printer, System, Informasi)."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(22, 18, 22, 18)
        root_layout.setSpacing(14)

        root_layout.addWidget(self._build_header_card())

        self._tabs.setObjectName("mainTabs")
        self._tabs.setIconSize(QSize(16, 16))
        self._tabs.addTab(
            self._build_printer_tab(),
            build_svg_icon(SVG_PRINTER, color="#38BDF8", size=16),
            "Printer",
        )
        self._tabs.addTab(
            self._build_system_tab(),
            build_svg_icon(SVG_SYSTEM, color="#A855F7", size=16),
            "System",
        )
        self._tabs.addTab(
            self._build_info_tab(),
            build_svg_icon(SVG_INFO, color="#10B981", size=16),
            "Informasi",
        )
        root_layout.addWidget(self._tabs, 1)

    def _build_printer_tab(self) -> QWidget:
        """Membangun isi tab Printer berisi kartu pengaturan printer dan kartu nota."""
        tab_layout = QVBoxLayout(self._printer_tab)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.setSpacing(0)

        content_row = QHBoxLayout()
        content_row.setSpacing(14)
        content_row.addWidget(self._build_printer_card(), 1)
        content_row.addWidget(self._build_receipt_card(), 1)
        tab_layout.addLayout(content_row, 1)
        return self._printer_tab

    def _build_header_card(self) -> QFrame:
        """Membangun header ringkas halaman Pengaturan Aplikasi.

        Returns:
            Widget QFrame berisi ikon dan judul halaman.
        """
        header = QFrame(self)
        header.setObjectName("headerCard")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(14)

        emblem = QLabel(header)
        emblem.setFixedSize(QSize(42, 42))
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem.setPixmap(
            render_svg_pixmap(SVG_APP_SETTINGS.replace("{color}", "#FFFFFF"), size=22)
        )
        emblem.setStyleSheet(
            """
            QLabel {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #06B6D4,
                    stop:1 #3B82F6
                );
                border: 1px solid rgba(186, 230, 253, 0.35);
                border-radius: 11px;
            }
            """
        )

        title_col = QVBoxLayout()
        title_col.setSpacing(3)

        title_label = QLabel("Pengaturan Aplikasi", header)
        title_label.setObjectName("pageTitle")

        subtitle_label = QLabel(
            "Kelola konfigurasi printer thermal kasir, sistem aplikasi, dan informasi "
            "versi.",
            header,
        )
        subtitle_label.setObjectName("pageSubtitle")

        title_col.addWidget(title_label)
        title_col.addWidget(subtitle_label)

        layout.addWidget(emblem)
        layout.addLayout(title_col, 1)
        return header

    def _build_printer_card(self) -> QFrame:
        """Membangun kartu konfigurasi perangkat printer thermal dan perilaku cetak.

        Returns:
            Widget QFrame berisi kontrol mode cetak, pilihan printer, kertas, dan
            opsi ESC/POS.
        """
        card = QFrame(self)
        card.setObjectName("surfaceCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 16)
        layout.setSpacing(10)

        section_title = QLabel("Perangkat Printer Thermal", card)
        section_title.setObjectName("sectionTitle")

        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(12)
        form_grid.setVerticalSpacing(8)

        self._mode_combo.setObjectName("formCombo")
        self._mode_combo.setFixedHeight(34)
        self._mode_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._mode_combo.addItem("Simulator (File Preview .txt / .bin)", "simulator")
        self._mode_combo.addItem("Printer Fisik (Windows Spooler)", "win32")

        self._printer_combo.setObjectName("formCombo")
        self._printer_combo.setFixedHeight(34)
        self._printer_combo.setCursor(Qt.CursorShape.PointingHandCursor)

        self._printer_meta_label.setObjectName("mutedMetaLabel")
        self._printer_meta_label.setWordWrap(True)

        self._paper_width_combo.setObjectName("formCombo")
        self._paper_width_combo.setFixedHeight(34)
        self._paper_width_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paper_width_combo.addItem("58 mm (32 karakter/baris)", 58)
        self._paper_width_combo.addItem("80 mm (48 karakter/baris)", 80)

        self._copies_spin.setObjectName("formSpinBox")
        self._copies_spin.setRange(1, 5)
        self._copies_spin.setValue(1)
        self._copies_spin.setSuffix(" salinan")
        self._copies_spin.setFixedHeight(34)

        form_grid.addWidget(self._create_field_label("Mode Cetak", card), 0, 0)
        form_grid.addWidget(self._mode_combo, 0, 1)
        form_grid.addWidget(self._create_field_label("Printer Target", card), 1, 0)
        form_grid.addWidget(self._printer_combo, 1, 1)
        form_grid.addWidget(self._printer_meta_label, 2, 0, 1, 2)
        form_grid.addWidget(self._create_field_label("Lebar Kertas", card), 3, 0)
        form_grid.addWidget(self._paper_width_combo, 3, 1)
        form_grid.addWidget(self._create_field_label("Jumlah Salinan", card), 4, 0)
        form_grid.addWidget(self._copies_spin, 4, 1)
        form_grid.setColumnStretch(1, 1)

        options_box = QFrame(card)
        options_box.setObjectName("innerBox")
        options_layout = QVBoxLayout(options_box)
        options_layout.setContentsMargins(14, 10, 14, 10)
        options_layout.setSpacing(8)

        for checkbox in (
            self._auto_print_check,
            self._default_print_receipt_check,
            self._auto_cut_check,
            self._cash_drawer_check,
        ):
            checkbox.setObjectName("formCheckBox")
            checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
            options_layout.addWidget(checkbox)

        self._refresh_button.setObjectName("secondaryButton")
        self._refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_button.setFixedHeight(36)
        self._refresh_button.setIcon(
            build_svg_icon(SVG_REFRESH, color="#38BDF8", size=15)
        )
        self._refresh_button.setIconSize(QSize(15, 15))

        layout.addWidget(section_title)
        layout.addLayout(form_grid)
        layout.addWidget(options_box)
        layout.addWidget(self._refresh_button)
        layout.addStretch(1)
        return card

    def _build_receipt_card(self) -> QFrame:
        """Membangun kartu identitas toko pada nota, pratinjau struk, dan tombol aksi.

        Returns:
            Widget QFrame berisi input header/footer nota, pratinjau, dan tombol aksi
            kanan.
        """
        card = QFrame(self)
        card.setObjectName("surfaceCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 16)
        layout.setSpacing(10)

        section_title = QLabel("Identitas Nota & Pratinjau", card)
        section_title.setObjectName("sectionTitle")

        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(12)
        form_grid.setVerticalSpacing(8)

        for field_input, placeholder in (
            (self._store_name_input, "Contoh: BAROKAH COPY & PRINTING"),
            (self._store_address_input, "Contoh: Muntilan, Magelang"),
            (self._store_phone_input, "Contoh: 0812-3456-7890"),
            (self._footer_input, "Contoh: Terima kasih atas kunjungan Anda!"),
        ):
            field_input.setObjectName("formInput")
            field_input.setPlaceholderText(placeholder)
            field_input.setFixedHeight(34)

        form_grid.addWidget(self._create_field_label("Nama Toko", card), 0, 0)
        form_grid.addWidget(self._store_name_input, 0, 1)
        form_grid.addWidget(self._create_field_label("Alamat Toko", card), 1, 0)
        form_grid.addWidget(self._store_address_input, 1, 1)
        form_grid.addWidget(self._create_field_label("Telp / WA", card), 2, 0)
        form_grid.addWidget(self._store_phone_input, 2, 1)
        form_grid.addWidget(self._create_field_label("Pesan Footer", card), 3, 0)
        form_grid.addWidget(self._footer_input, 3, 1)
        form_grid.setColumnStretch(1, 1)

        preview_label = QLabel("Pratinjau Hasil Test Cetak", card)
        preview_label.setObjectName("fieldLabel")

        self._preview_output.setObjectName("receiptPreview")
        self._preview_output.setReadOnly(True)
        self._preview_output.setMinimumHeight(80)
        self._preview_output.setPlaceholderText(
            "Tekan tombol 'Test Cetak' untuk melihat simulasi tampilan nota di sini."
        )
        mono_font = QFont("Consolas", 9)
        mono_font.setStyleHint(QFont.StyleHint.Monospace)
        self._preview_output.setFont(mono_font)

        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 2, 0, 0)
        action_row.setSpacing(10)

        self._test_print_button.setObjectName("secondaryButton")
        self._test_print_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._test_print_button.setFixedHeight(38)
        self._test_print_button.setIcon(
            build_svg_icon(SVG_PRINTER, color="#38BDF8", size=16)
        )
        self._test_print_button.setIconSize(QSize(16, 16))

        self._save_button.setObjectName("primaryButton")
        self._save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_button.setFixedHeight(38)
        self._save_button.setIcon(build_svg_icon(SVG_SAVE, color="#FFFFFF", size=16))
        self._save_button.setIconSize(QSize(16, 16))

        action_row.addStretch(1)
        action_row.addWidget(self._test_print_button)
        action_row.addWidget(self._save_button)

        layout.addWidget(section_title)
        layout.addLayout(form_grid)
        layout.addWidget(preview_label)
        layout.addWidget(self._preview_output, 1)
        layout.addLayout(action_row)
        return card

    def _build_system_tab(self) -> QWidget:
        """Membangun isi tab System berisi pengaturan pembaruan dan pemulihan database.

        Returns:
            Widget QWidget tab System.
        """
        tab_layout = QVBoxLayout(self._system_tab)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.setSpacing(14)

        card = QFrame(self._system_tab)
        card.setObjectName("surfaceCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 18)
        card_layout.setSpacing(14)

        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        section_title = QLabel("Pembaruan Aplikasi & Keamanan Database", card)
        section_title.setObjectName("sectionTitle")
        header_row.addWidget(section_title)
        header_row.addStretch(1)

        danger_box = QFrame(card)
        danger_box.setObjectName("dangerZoneBox")
        danger_layout = QVBoxLayout(danger_box)
        danger_layout.setContentsMargins(16, 14, 16, 14)
        danger_layout.setSpacing(10)

        danger_header = QHBoxLayout()
        danger_header.setSpacing(8)

        danger_icon = QLabel(danger_box)
        danger_icon.setFixedSize(QSize(18, 18))
        danger_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        danger_icon.setPixmap(
            render_svg_pixmap(SVG_DANGER_ALERT.replace("{color}", "#F87171"), size=17)
        )
        danger_icon.setStyleSheet("background: transparent; border: none;")

        danger_badge = QLabel("KEPUTUSAN FATAL  •  KENDALI SISTEM", danger_box)
        danger_badge.setObjectName("dangerBadge")

        danger_header.addWidget(danger_icon)
        danger_header.addWidget(danger_badge)
        danger_header.addStretch(1)

        self._auto_backup_restore_check.setObjectName("dangerCheckBox")
        self._auto_backup_restore_check.setCursor(Qt.CursorShape.PointingHandCursor)

        danger_desc = QLabel(
            "Mengaktifkan opsi ini akan membuat salinan backup database sementara "
            "TANPA ENKRIPSI tepat sebelum prosedur update berjalan, kemudian "
            "memulihkan, mengunci kembali database dengan enkripsi lokal sebelum "
            "halaman login ditampilkan, dan menghapus file backup sementara setelah "
            "restore berhasil.\n\n"
            "Perhatian: Mengubah pengaturan ini adalah keputusan fatal. Jika "
            "dinonaktifkan, pembaruan berjalan tanpa pemulihan database otomatis bila "
            "terjadi perubahan struktur atau kunci enkripsi; pastikan Anda selalu "
            "memiliki backup terenkripsi manual sebelum melakukan update.",
            danger_box,
        )
        danger_desc.setObjectName("dangerDescription")
        danger_desc.setWordWrap(True)

        danger_layout.addLayout(danger_header)
        danger_layout.addWidget(self._auto_backup_restore_check)
        danger_layout.addWidget(danger_desc)

        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 4, 0, 0)
        action_row.addStretch(1)

        self._save_system_button.setObjectName("dangerActionButton")
        self._save_system_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_system_button.setFixedHeight(38)
        self._save_system_button.setIcon(
            build_svg_icon(SVG_SAVE, color="#FFFFFF", size=16)
        )
        self._save_system_button.setIconSize(QSize(16, 16))
        action_row.addWidget(self._save_system_button)

        card_layout.addLayout(header_row)
        card_layout.addWidget(danger_box)
        card_layout.addStretch(1)
        card_layout.addLayout(action_row)

        tab_layout.addWidget(card, 1)
        return self._system_tab

    def _build_info_tab(self) -> QWidget:
        """Membangun isi tab Informasi berisi profil aplikasi dan detail teknis.

        Returns:
            Widget QWidget tab Informasi yang siap dipasang pada QTabWidget.
        """
        tab_layout = QVBoxLayout(self._info_tab)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.setSpacing(14)

        tab_layout.addWidget(self._build_about_card())
        tab_layout.addWidget(self._build_app_detail_card(), 1)
        return self._info_tab

    def _build_about_card(self) -> QFrame:
        """Membangun kartu profil aplikasi berisi logo, nama, versi, dan author.

        Returns:
            Widget QFrame berisi identitas utama aplikasi.
        """
        card = QFrame(self._info_tab)
        card.setObjectName("surfaceCard")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(18)

        logo_label = QLabel(card)
        logo_label.setObjectName("brandLogo")
        logo_label.setFixedSize(QSize(76, 76))
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_pixmap = QPixmap(str(get_asset_path("icons/B_Logo.svg")))
        if not logo_pixmap.isNull():
            logo_label.setPixmap(
                logo_pixmap.scaled(
                    58,
                    58,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

        info_col = QVBoxLayout()
        info_col.setSpacing(6)

        name_row = QHBoxLayout()
        name_row.setSpacing(10)

        app_name_label = QLabel(APP_NAME, card)
        app_name_label.setObjectName("appNameLabel")

        version_badge = QLabel(f"v{APP_VERSION}", card)
        version_badge.setObjectName("versionBadge")

        name_row.addWidget(app_name_label)
        name_row.addWidget(version_badge)
        name_row.addStretch(1)

        tagline_label = QLabel(
            "Aplikasi Point of Sale untuk kasir, stok, dan laporan penjualan.",
            card,
        )
        tagline_label.setObjectName("mutedMetaLabel")

        author_row = QHBoxLayout()
        author_row.setSpacing(4)

        author_prefix = QLabel("Dikembangkan oleh", card)
        author_prefix.setObjectName("mutedMetaLabel")

        author_link = self._create_info_link(
            GITHUB_REPO_PROFILE,
            self._get_author_display_name(),
            card,
        )

        author_row.addWidget(author_prefix)
        author_row.addWidget(author_link)
        author_row.addStretch(1)

        info_col.addLayout(name_row)
        info_col.addWidget(tagline_label)
        info_col.addSpacing(4)
        info_col.addLayout(author_row)

        layout.addWidget(logo_label)
        layout.addLayout(info_col, 1)
        return card

    def _build_app_detail_card(self) -> QFrame:
        """Membangun kartu tabel detail versi, tautan, lingkungan, dan runtime.

        Returns:
            Widget QFrame berisi rincian teknis aplikasi beserta hak cipta.
        """
        card = QFrame(self._info_tab)
        card.setObjectName("surfaceCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 18)
        layout.setSpacing(12)

        section_title = QLabel("Detail Aplikasi", card)
        section_title.setObjectName("sectionTitle")

        author_name = self._get_author_display_name()
        repo_display = GITHUB_REPO_URL.removeprefix("https://")
        environment = "Production" if IS_PRODUCTION else "Development"
        runtime = f"Python {platform.python_version()}  •  Qt {qVersion()}"

        rows: list[tuple[str, str, str, QWidget]] = [
            (
                SVG_TAG,
                "#38BDF8",
                "Versi Aplikasi",
                self._create_info_value(f"v{APP_VERSION}", card),
            ),
            (
                SVG_USER,
                "#A855F7",
                "Author",
                self._create_info_link(GITHUB_REPO_PROFILE, author_name, card),
            ),
            (
                SVG_GITHUB,
                "#E2E8F0",
                "Repositori GitHub",
                self._create_info_link(GITHUB_REPO_URL, repo_display, card),
            ),
            (
                SVG_DOWNLOAD,
                "#10B981",
                "Rilis Terbaru",
                self._create_info_link(
                    MANUAL_RELEASE_URL,
                    "Unduh versi terbaru",
                    card,
                ),
            ),
            (
                SVG_SYSTEM,
                "#F59E0B",
                "Lingkungan",
                self._create_info_value(environment, card),
            ),
            (
                SVG_APP_SETTINGS,
                "#38BDF8",
                "Runtime",
                self._create_info_value(runtime, card),
            ),
            (
                SVG_INFO,
                "#94A3B8",
                "Organisasi",
                self._create_info_value(ORGANIZATION_NAME, card),
            ),
            (
                SVG_INFO,
                "#94A3B8",
                "Lokasi Data",
                self._create_info_value(str(APP_DATA_DIR), card),
            ),
        ]

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(2, 1)

        for row_index, (svg_markup, color, title, value_widget) in enumerate(rows):
            icon_label = QLabel(card)
            icon_label.setFixedSize(QSize(18, 18))
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_label.setPixmap(
                render_svg_pixmap(svg_markup.replace("{color}", color), size=17)
            )
            icon_label.setStyleSheet("background: transparent; border: none;")
            grid.addWidget(icon_label, row_index, 0)
            grid.addWidget(self._create_field_label(title, card), row_index, 1)
            grid.addWidget(value_widget, row_index, 2)

        separator = QFrame(card)
        separator.setObjectName("infoSeparator")
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFixedHeight(1)

        copyright_label = QLabel(
            f"© {date.today().year} {ORGANIZATION_NAME} ({APP_NAME}). "
            "Seluruh hak cipta dilindungi.",
            card,
        )
        copyright_label.setObjectName("copyrightLabel")

        layout.addWidget(section_title)
        layout.addLayout(grid)
        layout.addStretch(1)
        layout.addWidget(separator)
        layout.addWidget(copyright_label)
        return card

    def _create_info_value(self, text: str, parent: QWidget) -> QLabel:
        """Membuat label nilai informasi yang dapat diseleksi dan dibungkus.

        Args:
            text: Teks nilai yang ditampilkan.
            parent: Widget induk label.

        Returns:
            Instance QLabel terformat untuk kolom nilai.
        """
        label = QLabel(text, parent)
        label.setObjectName("infoValue")
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return label

    def _create_info_link(self, url: str, text: str, parent: QWidget) -> QLabel:
        """Membuat label tautan eksternal yang membuka browser saat diklik.

        Args:
            url: Alamat tujuan tautan.
            text: Teks yang ditampilkan pada tautan.
            parent: Widget induk label.

        Returns:
            Instance QLabel berisi tautan HTML yang dapat diklik.
        """
        label = QLabel(parent)
        label.setObjectName("linkLabel")
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        label.setOpenExternalLinks(True)
        label.setCursor(Qt.CursorShape.PointingHandCursor)
        label.setText(
            f'<a href="{url}" style="color:#38BDF8; text-decoration:none;">{text}</a>'
        )
        return label

    def _get_author_display_name(self) -> str:
        """Menyusun nama author yang mudah dibaca dari identitas repositori.

        Returns:
            Nama author dengan tanda hubung diganti spasi.
        """
        parts = (part for part in GITHUB_REPO_OWNER.split("-") if part)
        return " ".join(parts) or GITHUB_REPO_OWNER

    def _create_field_label(self, text: str, parent: QWidget) -> QLabel:
        """Membuat label nama field dengan gaya seragam.

        Args:
            text: Teks label field.
            parent: Widget induk label.

        Returns:
            Instance QLabel terformat.
        """
        label = QLabel(text, parent)
        label.setObjectName("fieldLabel")
        return label

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal internal tombol dan dropdown ke handler halaman."""
        self._refresh_button.clicked.connect(self.refresh_printers_requested.emit)
        self._test_print_button.clicked.connect(self._emit_test_print)
        self._save_button.clicked.connect(self._emit_save_config)
        self._save_system_button.clicked.connect(self._emit_save_system_config)
        self._printer_combo.currentIndexChanged.connect(
            self._update_selected_printer_meta
        )

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS tema gelap selaras halaman lain."""
        down_icon_path = get_asset_path("icons/icon_down.svg").as_posix()
        self.setStyleSheet(
            f"""
            QWidget#pengaturanAplikasiPage {{
                background-color: #080E1D;
                color: #F1F5F9;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }}
            QTabWidget#mainTabs,
            QTabWidget#mainTabs QTabBar,
            QTabWidget#mainTabs QStackedWidget,
            QWidget#tabPage {{
                background-color: transparent;
                border: none;
            }}
            QTabWidget#mainTabs::pane {{
                border: none;
                background-color: transparent;
                margin-top: 8px;
            }}
            QTabWidget#mainTabs QTabBar::tab {{
                background-color: rgba(15, 23, 42, 0.85);
                color: #94A3B8;
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 10px;
                padding: 9px 18px;
                margin-right: 8px;
                font-weight: 600;
            }}
            QTabWidget#mainTabs QTabBar::tab:selected {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(6, 182, 212, 0.22),
                    stop:1 rgba(59, 130, 246, 0.22)
                );
                color: #FFFFFF;
                border: 1px solid rgba(56, 189, 248, 0.55);
            }}
            QTabWidget#mainTabs QTabBar::tab:hover:!selected {{
                color: #E2E8F0;
                background-color: rgba(30, 41, 59, 0.85);
                border: 1px solid rgba(56, 189, 248, 0.28);
            }}
            QFrame#headerCard,
            QFrame#surfaceCard {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0F172A,
                    stop:1 #111C33
                );
                border: 1px solid rgba(56, 189, 248, 0.16);
                border-radius: 14px;
            }}
            QFrame#innerBox {{
                background-color: #091020;
                border: 1px solid #1E293B;
                border-radius: 10px;
            }}
            QLabel#pageTitle {{
                color: #F8FAFC;
                font-size: 19px;
                font-weight: 800;
                background: transparent;
            }}
            QLabel#pageSubtitle,
            QLabel#mutedMetaLabel {{
                color: #94A3B8;
                font-size: 12px;
                background: transparent;
            }}
            QLabel#sectionTitle {{
                color: #F1F5F9;
                font-size: 15px;
                font-weight: 700;
                background: transparent;
            }}
            QLabel#appNameLabel {{
                color: #F8FAFC;
                font-size: 21px;
                font-weight: 800;
                background: transparent;
            }}
            QLabel#versionBadge {{
                color: #7DD3FC;
                background-color: rgba(56, 189, 248, 0.12);
                border: 1px solid rgba(56, 189, 248, 0.45);
                border-radius: 9px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 800;
            }}
            QLabel#brandLogo {{
                background-color: #0B1220;
                border: 1px solid rgba(56, 189, 248, 0.22);
                border-radius: 16px;
            }}
            QLabel#fieldLabel {{
                color: #CBD5E1;
                font-weight: 600;
                background: transparent;
            }}
            QLabel#infoValue {{
                color: #E2E8F0;
                font-weight: 600;
                background: transparent;
            }}
            QLabel#linkLabel {{
                color: #38BDF8;
                background: transparent;
            }}
            QLabel#copyrightLabel {{
                color: #64748B;
                font-size: 11px;
                background: transparent;
            }}
            QFrame#infoSeparator {{
                background-color: rgba(148, 163, 184, 0.14);
                border: none;
            }}
            QLineEdit#formInput,
            QComboBox#formCombo,
            QSpinBox#formSpinBox {{
                background-color: #091020;
                color: #F1F5F9;
                border: 1.5px solid #1E293B;
                border-radius: 9px;
                padding: 6px 11px;
                font-weight: 500;
            }}
            QLineEdit#formInput:focus,
            QComboBox#formCombo:focus,
            QSpinBox#formSpinBox:focus {{
                border: 1.5px solid #38BDF8;
                background-color: #0D172C;
            }}
            QComboBox#formCombo::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 28px;
                border: none;
                border-left: 1px solid rgba(148, 163, 184, 0.16);
                border-top-right-radius: 8px;
                border-bottom-right-radius: 8px;
                background-color: rgba(56, 189, 248, 0.08);
            }}
            QComboBox#formCombo::down-arrow {{
                image: url({down_icon_path});
                width: 12px;
                height: 12px;
            }}
            QComboBox#formCombo QAbstractItemView {{
                background-color: #0F172A;
                color: #F1F5F9;
                border: 1px solid rgba(56, 189, 248, 0.35);
                border-radius: 8px;
                padding: 4px;
                selection-background-color: rgba(56, 189, 248, 0.22);
                selection-color: #38BDF8;
                outline: none;
            }}
            QCheckBox#formCheckBox {{
                color: #E2E8F0;
                spacing: 8px;
                background: transparent;
            }}
            QCheckBox#formCheckBox::indicator {{
                width: 17px;
                height: 17px;
                border-radius: 5px;
                border: 1.5px solid #334155;
                background-color: #0F172A;
            }}
            QCheckBox#formCheckBox::indicator:checked {{
                border: 1.5px solid #38BDF8;
                background-color: #0284C7;
            }}
            QFrame#dangerZoneBox {{
                background-color: rgba(127, 29, 29, 0.24);
                border: 1.5px solid rgba(239, 68, 68, 0.65);
                border-radius: 12px;
            }}
            QLabel#dangerBadge {{
                color: #FCA5A5;
                background-color: rgba(239, 68, 68, 0.20);
                border: 1px solid rgba(248, 113, 113, 0.55);
                border-radius: 8px;
                padding: 3px 10px;
                font-size: 10px;
                font-weight: 800;
            }}
            QCheckBox#dangerCheckBox {{
                color: #F87171;
                font-size: 14px;
                font-weight: 700;
                spacing: 10px;
                background: transparent;
            }}
            QCheckBox#dangerCheckBox:hover {{
                color: #FCA5A5;
            }}
            QCheckBox#dangerCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border-radius: 5px;
                border: 2px solid #EF4444;
                background-color: #1F0B10;
            }}
            QCheckBox#dangerCheckBox::indicator:hover {{
                border: 2px solid #F87171;
                background-color: rgba(239, 68, 68, 0.22);
            }}
            QCheckBox#dangerCheckBox::indicator:checked {{
                border: 2px solid #FCA5A5;
                background-color: #DC2626;
            }}
            QLabel#dangerDescription {{
                color: #FECDD3;
                font-size: 12px;
                background: transparent;
            }}
            QPushButton#dangerActionButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #DC2626,
                    stop:1 #E11D48
                );
                color: #FFFFFF;
                border: 1px solid rgba(252, 165, 165, 0.45);
                border-radius: 10px;
                padding: 0px 18px;
                font-weight: 700;
            }}
            QPushButton#dangerActionButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #EF4444,
                    stop:1 #F43F5E
                );
            }}
            QPushButton#dangerActionButton:pressed {{
                background-color: #B91C1C;
            }}
            QPlainTextEdit#receiptPreview {{
                background-color: #070D19;
                color: #BAE6FD;
                border: 1px solid #1E293B;
                border-radius: 10px;
                padding: 10px;
            }}
            QPushButton#primaryButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4,
                    stop:1 #3B82F6
                );
                color: #FFFFFF;
                border: 1px solid rgba(125, 211, 252, 0.35);
                border-radius: 10px;
                padding: 0px 18px;
                font-weight: 700;
            }}
            QPushButton#primaryButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #22D3EE,
                    stop:1 #60A5FA
                );
            }}
            QPushButton#secondaryButton {{
                background-color: rgba(30, 41, 59, 0.72);
                color: #E2E8F0;
                border: 1px solid rgba(148, 163, 184, 0.24);
                border-radius: 10px;
                padding: 0px 14px;
                font-weight: 600;
            }}
            QPushButton#secondaryButton:hover {{
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.45);
                color: #BAE6FD;
            }}
            QPushButton:disabled {{
                background-color: rgba(15, 23, 42, 0.6);
                color: #475569;
                border: 1px solid #1E293B;
            }}
            """
        )

    def on_page_entered(self) -> None:
        """Hook yang dipanggil otomatis oleh MainShell saat halaman ini dibuka."""
        self.page_entered.emit()

    def set_printers(
        self,
        printers: list[PrinterInfo],
        selected_name: str = "",
    ) -> None:
        """Mengisi dropdown printer dengan prioritas printer thermal di atas.

        Args:
            printers: Daftar PrinterInfo hasil deteksi sistem.
            selected_name: Nama printer yang ingin dipilih secara aktif.
        """
        current_target = selected_name.strip() or self._get_selected_printer_name()
        self._detected_printers = list(printers)

        self._printer_combo.blockSignals(True)
        self._printer_combo.clear()
        self._printer_combo.addItem("-- Belum Dipilih --", "")

        found_names: set[str] = set()
        for info in self._detected_printers:
            tag = "[THERMAL]" if info.is_thermal else f"[{info.category.upper()}]"
            default_mark = " (Default)" if info.is_default else ""
            label = f"{tag} {info.name}{default_mark}"
            self._printer_combo.addItem(label, info.name)
            found_names.add(info.name.lower())

        if current_target and current_target.lower() not in found_names:
            self._printer_combo.addItem(
                f"[TERSIMPAN - OFFLINE] {current_target}",
                current_target,
            )

        selected_index = 0
        for idx in range(self._printer_combo.count()):
            data_val = str(self._printer_combo.itemData(idx) or "")
            if data_val.lower() == current_target.lower() and current_target:
                selected_index = idx
                break

        self._printer_combo.setCurrentIndex(selected_index)
        self._printer_combo.blockSignals(False)
        self._update_selected_printer_meta()

    def set_config(self, config: PrinterConfig) -> None:
        """Menerapkan nilai PrinterConfig ke seluruh komponen input formulir.

        Args:
            config: Objek PrinterConfig yang dimuat dari penyimpanan.
        """
        self._extra_keywords = list(config.extra_thermal_keywords)

        mode_index = self._mode_combo.findData(config.mode)
        if mode_index >= 0:
            self._mode_combo.setCurrentIndex(mode_index)

        width_index = self._paper_width_combo.findData(config.paper_width_mm)
        if width_index >= 0:
            self._paper_width_combo.setCurrentIndex(width_index)

        self._copies_spin.setValue(max(1, min(5, config.copies)))
        self._auto_print_check.setChecked(config.auto_print)
        self._default_print_receipt_check.setChecked(config.default_print_receipt)
        self._auto_cut_check.setChecked(config.auto_cut)
        self._cash_drawer_check.setChecked(config.open_cash_drawer)

        self._store_name_input.setText(config.store_name)
        self._store_address_input.setText(config.store_address)
        self._store_phone_input.setText(config.store_phone)
        self._footer_input.setText(config.footer_message)

        self.set_printers(self._detected_printers, selected_name=config.printer_name)

    def get_config(self) -> PrinterConfig:
        """Membaca seluruh input formulir saat ini dan membentuk objek PrinterConfig.

        Returns:
            Instance PrinterConfig sesuai isian antarmuka saat ini.
        """
        raw_mode = str(self._mode_combo.currentData() or "simulator")
        mode: PrinterMode = "win32" if raw_mode == "win32" else "simulator"

        raw_width = self._paper_width_combo.currentData()
        paper_width: PaperWidthMm = 80 if raw_width == 80 else 58

        return PrinterConfig(
            printer_name=self._get_selected_printer_name(),
            mode=mode,
            paper_width_mm=paper_width,
            auto_print=self._auto_print_check.isChecked(),
            default_print_receipt=self._default_print_receipt_check.isChecked(),
            auto_cut=self._auto_cut_check.isChecked(),
            open_cash_drawer=self._cash_drawer_check.isChecked(),
            copies=self._copies_spin.value(),
            store_name=self._store_name_input.text().strip()
            or "BAROKAH COPY & PRINTING",
            store_address=self._store_address_input.text().strip(),
            store_phone=self._store_phone_input.text().strip(),
            footer_message=self._footer_input.text().strip()
            or "Terima kasih atas kunjungan Anda!",
            extra_thermal_keywords=list(self._extra_keywords),
        )

    def set_preview_text(self, preview_text: str) -> None:
        """Menampilkan hasil pratinjau struk pada area teks monospace.

        Args:
            preview_text: Teks pratinjau nota hasil pemformatan.
        """
        self._preview_output.setPlainText(preview_text)

    def set_test_print_busy(self, is_busy: bool) -> None:
        """Menonaktifkan tombol Test Cetak selama proses cetak latar belakang berjalan.

        Args:
            is_busy: True ketika proses uji cetak sedang berlangsung.
        """
        self._test_print_button.setEnabled(not is_busy)
        self._test_print_button.setText("  Mencetak..." if is_busy else "  Test Cetak")

    def _get_selected_printer_name(self) -> str:
        """Mengambil nama printer yang sedang dipilih pada dropdown.

        Returns:
            String nama printer terpilih atau string kosong.
        """
        return str(self._printer_combo.currentData() or "").strip()

    def _update_selected_printer_meta(self) -> None:
        """Memperbarui keterangan driver, port, dan lebar kertas printer."""
        selected = self._get_selected_printer_name()
        if not selected:
            thermal_count = sum(
                1 for item in self._detected_printers if item.is_thermal
            )
            total_count = len(self._detected_printers)
            self._printer_meta_label.setText(
                f"Terdeteksi {total_count} printer fisik ({thermal_count} thermal)."
            )
            return

        for info in self._detected_printers:
            if info.name.lower() == selected.lower():
                width_text = (
                    f"{info.paper_width_mm:g} mm"
                    if info.paper_width_mm is not None
                    else "Tidak terbaca"
                )
                self._printer_meta_label.setText(
                    f"Kategori: {info.category} | Port: {info.port_name or '-'} | "
                    f"Lebar Kertas Driver: {width_text}"
                )
                return

        self._printer_meta_label.setText(
            "Printer tersimpan sedang tidak terdeteksi pada sistem Windows saat ini."
        )

    def _emit_save_config(self) -> None:
        """Memancarkan sinyal penyimpanan konfigurasi printer."""
        self.save_config_requested.emit(self.get_config())

    def _emit_save_system_config(self) -> None:
        """Memancarkan sinyal penyimpanan konfigurasi sistem."""
        self.save_system_config_requested.emit(self.get_system_config())

    def set_system_config(self, config: SystemConfig) -> None:
        """Menerapkan nilai SystemConfig ke komponen pengaturan sistem.

        Args:
            config: Objek SystemConfig yang dimuat dari penyimpanan.
        """
        self._auto_backup_restore_check.setChecked(config.auto_backup_restore_on_update)

    def get_system_config(self) -> SystemConfig:
        """Membaca input pengaturan sistem saat ini dan membentuk objek SystemConfig.

        Returns:
            Instance SystemConfig sesuai status antarmuka saat ini.
        """
        return SystemConfig(
            auto_backup_restore_on_update=self._auto_backup_restore_check.isChecked()
        )

    def _emit_test_print(self) -> None:
        """Memancarkan sinyal permintaan uji cetak dari konfigurasi form."""
        self.test_print_requested.emit(self.get_config())
