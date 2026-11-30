"""Modul dialog kustom untuk proses backup dan restore database terenkripsi."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.dialog.dialogtambahedituser import _create_password_field
from util.customdialog import CustomDialog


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
        self.setFixedWidth(500)

        self._path_input = QLineEdit(self.content_widget)
        self._browse_button = QPushButton(
            "Pilih Lokasi..." if is_backup else "Pilih File...",
            self.content_widget,
        )
        self._error_label = QLabel("", self.content_widget)
        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._execute_button = QPushButton(
            "Mulai Backup" if is_backup else "Mulai Restore",
            self.content_widget,
        )

        self._setup_ui()
        self._connect_signals()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun panel informasi keamanan, pemilih file, dan input password."""
        is_backup = self._mode == "backup"
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(22, 18, 22, 20)
        main_layout.setSpacing(14)

        notice_card = QFrame(self.content_widget)
        notice_card.setObjectName("infoBanner" if is_backup else "warningBanner")
        notice_layout = QVBoxLayout(notice_card)
        notice_layout.setContentsMargins(14, 12, 14, 12)
        notice_layout.setSpacing(4)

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
                "Database aktif akan digantikan dengan isi file cadangan dan dienkripsi "
                "ulang memakai Random DEK unik komputer ini. Pastikan tidak ada "
                "transaksi yang sedang berlangsung."
            ),
            notice_card,
        )
        notice_body.setObjectName("bannerBody")
        notice_body.setWordWrap(True)

        notice_layout.addWidget(notice_title)
        notice_layout.addWidget(notice_body)
        main_layout.addWidget(notice_card)

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(16, 16, 16, 16)
        form_layout.setSpacing(12)

        path_label = QLabel(
            "Lokasi File Backup (.bak)"
            if is_backup
            else "File Backup Sumber (.bak)",
            form_card,
        )
        path_label.setObjectName("fieldLabel")

        path_row = QHBoxLayout()
        path_row.setSpacing(8)

        self._path_input.setObjectName("formLineEdit")
        self._path_input.setPlaceholderText(
            "Pilih lokasi penyimpanan file backup..."
            if is_backup
            else "Pilih file backup (.bak) yang akan dipulihkan..."
        )
        self._path_input.setMinimumHeight(38)

        self._browse_button.setObjectName("secondaryButton")
        self._browse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._browse_button.setMinimumHeight(38)
        self._browse_button.setMinimumWidth(112)

        path_row.addWidget(self._path_input, 1)
        path_row.addWidget(self._browse_button)

        password_label = QLabel(
            "Password Akun Super User (Verifikasi & Kunci Backup)"
            if is_backup
            else "Password Super User File Backup",
            form_card,
        )
        password_label.setObjectName("fieldLabel")
        password_wrapper, self._password_input = _create_password_field(
            form_card,
            "Masukkan password Super User",
        )

        form_layout.addWidget(path_label)
        form_layout.addLayout(path_row)
        form_layout.addWidget(password_label)
        form_layout.addWidget(password_wrapper)
        main_layout.addWidget(form_card)

        self._error_label.setObjectName("errorLabel")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        main_layout.addWidget(self._error_label)

        button_row = QHBoxLayout()
        button_row.setSpacing(10)
        button_row.addStretch(1)

        self._cancel_button.setObjectName("secondaryButton")
        self._cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_button.setMinimumHeight(38)
        self._cancel_button.setMinimumWidth(96)

        self._execute_button.setObjectName(
            "backupSolidButton" if is_backup else "warningSolidButton"
        )
        self._execute_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._execute_button.setMinimumHeight(38)
        self._execute_button.setMinimumWidth(140)
        self._execute_button.setDefault(True)

        button_row.addWidget(self._cancel_button)
        button_row.addWidget(self._execute_button)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _connect_signals(self) -> None:
        """Menghubungkan aksi pemilih file, validasi input, dan tombol dialog."""
        self._browse_button.clicked.connect(self._handle_browse)
        self._cancel_button.clicked.connect(self.reject)
        self._execute_button.clicked.connect(self._handle_execute)
        self._path_input.textChanged.connect(self._clear_error)
        self._password_input.textChanged.connect(self._clear_error)

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS untuk kartu informasi, form, dan tombol aksi."""
        self.content_widget.setStyleSheet(
            """
            QWidget#CustomDialogContent {
                background-color: #181825;
                color: #CDD6F4;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }
            QFrame#formCard {
                background-color: #1E1E2E;
                border: 1px solid #313244;
                border-radius: 10px;
            }
            QFrame#infoBanner {
                background-color: rgba(16, 185, 129, 0.10);
                border: 1px solid rgba(16, 185, 129, 0.35);
                border-left: 4px solid #10B981;
                border-radius: 10px;
            }
            QFrame#warningBanner {
                background-color: rgba(250, 179, 135, 0.12);
                border: 1px solid rgba(250, 179, 135, 0.40);
                border-left: 4px solid #FAB387;
                border-radius: 10px;
            }
            QLabel#bannerTitle {
                color: #F5F7FF;
                font-size: 13px;
                font-weight: 700;
            }
            QLabel#bannerBody {
                color: #BAC2DE;
                font-size: 12px;
            }
            QLabel#fieldLabel {
                color: #BAC2DE;
                font-weight: 600;
                font-size: 12px;
            }
            QLabel#errorLabel {
                background-color: rgba(243, 139, 168, 0.14);
                color: #F38BA8;
                border: 1px solid rgba(243, 139, 168, 0.45);
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 12px;
                font-weight: 600;
            }
            QLineEdit#formLineEdit {
                background-color: #11111B;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 6px 12px;
            }
            QLineEdit#formLineEdit:focus {
                border: 1px solid #89B4FA;
            }
            QPushButton#eyeToggleButton {
                background-color: #11111B;
                color: #A6ADC8;
                border: 1px solid #313244;
                border-radius: 8px;
            }
            QPushButton#eyeToggleButton:hover {
                border-color: #89B4FA;
                background-color: #242436;
            }
            QPushButton#backupSolidButton {
                background-color: #10B981;
                color: #0B1410;
                border: none;
                border-radius: 8px;
                padding: 0px 16px;
                font-weight: 700;
            }
            QPushButton#backupSolidButton:hover {
                background-color: #34D399;
            }
            QPushButton#warningSolidButton {
                background-color: #F59E0B;
                color: #11111B;
                border: none;
                border-radius: 8px;
                padding: 0px 16px;
                font-weight: 700;
            }
            QPushButton#warningSolidButton:hover {
                background-color: #FBBF24;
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
            """
        )

    def _show_error(self, message: str) -> None:
        """Menampilkan pesan kesalahan validasi pada label eror dialog.

        Args:
            message: Pesan alasan validasi gagal.
        """
        self._error_label.setText(message)
        self._error_label.show()

    def _clear_error(self) -> None:
        """Menyembunyikan label kesalahan saat pengguna mengubah input."""
        if self._error_label.isVisible():
            self._error_label.clear()
            self._error_label.hide()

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