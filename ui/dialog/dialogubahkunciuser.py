"""Modul dialog kustom untuk ubah kunci akses pengguna dan verifikasi Super User."""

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

from core.user_backend import MIN_ACCESS_KEY_LENGTH
from ui.dialog.dialogtambahedituser import _create_password_field
from util.customdialog import CustomDialog


_KEY_DIALOG_STYLESHEET: str = """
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
QLabel#dialogSubtitle {
    color: #9399B2;
    font-size: 12px;
}
QLabel#targetUserBanner {
    background-color: rgba(250, 179, 135, 0.12);
    color: #FAB387;
    border: 1px solid rgba(250, 179, 135, 0.38);
    border-radius: 8px;
    padding: 8px 12px;
    font-weight: 600;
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
QPushButton#primaryButton {
    background-color: #3B82F6;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 0px 16px;
    font-weight: 600;
}
QPushButton#primaryButton:hover {
    background-color: #2563EB;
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


class DialogUbahKunciUser(CustomDialog):
    """Dialog untuk mengganti kunci akses login milik pengguna terpilih."""

    def __init__(
        self,
        user_name: str,
        user_role: str = "",
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi DialogUbahKunciUser.

        Args:
            user_name: Nama akun pengguna yang akan diubah kunci aksesnya.
            user_role: Peran pengguna untuk ditampilkan sebagai konteks keamanan.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._user_name = user_name
        self._user_role = user_role.strip().upper()
        self._new_key: str = ""

        self.setWindowTitle("Ubah Kunci Akses Pengguna")
        self.setFixedWidth(430)

        self._error_label = QLabel("", self.content_widget)
        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._save_button = QPushButton("Simpan Kunci Baru", self.content_widget)

        self._setup_ui()
        self._connect_signals()
        self.content_widget.setStyleSheet(_KEY_DIALOG_STYLESHEET)

    def _setup_ui(self) -> None:
        """Menyusun banner target akun, kolom kunci baru, dan tombol aksi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(22, 18, 22, 20)
        main_layout.setSpacing(14)

        role_suffix = f" ({self._user_role})" if self._user_role else ""
        target_banner = QLabel(
            f"Target Akun: {self._user_name}{role_suffix}",
            self.content_widget,
        )
        target_banner.setObjectName("targetUserBanner")
        target_banner.setWordWrap(True)
        main_layout.addWidget(target_banner)

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(16, 16, 16, 16)
        form_layout.setSpacing(12)

        key_label = QLabel(
            f"Kunci Akses Baru (min. {MIN_ACCESS_KEY_LENGTH} karakter)",
            form_card,
        )
        key_label.setObjectName("fieldLabel")
        key_wrapper, self._new_key_input = _create_password_field(
            form_card,
            "Masukkan kunci akses baru",
        )

        confirm_label = QLabel("Konfirmasi Kunci Akses Baru", form_card)
        confirm_label.setObjectName("fieldLabel")
        confirm_wrapper, self._confirm_key_input = _create_password_field(
            form_card,
            "Ketik ulang kunci akses baru",
        )

        form_layout.addWidget(key_label)
        form_layout.addWidget(key_wrapper)
        form_layout.addWidget(confirm_label)
        form_layout.addWidget(confirm_wrapper)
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

        self._save_button.setObjectName("warningSolidButton")
        self._save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_button.setMinimumHeight(38)
        self._save_button.setMinimumWidth(156)
        self._save_button.setDefault(True)

        button_row.addWidget(self._cancel_button)
        button_row.addWidget(self._save_button)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _connect_signals(self) -> None:
        """Menghubungkan aksi tombol dan reset pesan kesalahan saat mengetik."""
        self._cancel_button.clicked.connect(self.reject)
        self._save_button.clicked.connect(self._handle_save)
        self._new_key_input.textChanged.connect(self._clear_error)
        self._confirm_key_input.textChanged.connect(self._clear_error)

    def _show_error(self, message: str) -> None:
        """Menampilkan pesan kesalahan validasi pada label eror.

        Args:
            message: Teks pesan kesalahan.
        """
        self._error_label.setText(message)
        self._error_label.show()

    def _clear_error(self) -> None:
        """Menyembunyikan label kesalahan saat pengguna mengubah teks."""
        if self._error_label.isVisible():
            self._error_label.clear()
            self._error_label.hide()

    def _handle_save(self) -> None:
        """Memvalidasi panjang dan kecocokan kunci akses baru sebelum accept."""
        new_key = self._new_key_input.text().strip()
        confirm_key = self._confirm_key_input.text().strip()

        if len(new_key) < MIN_ACCESS_KEY_LENGTH:
            self._show_error(
                f"Kunci akses minimal {MIN_ACCESS_KEY_LENGTH} karakter."
            )
            self._new_key_input.setFocus()
            return

        if new_key != confirm_key:
            self._show_error("Konfirmasi kunci akses baru tidak cocok.")
            self._confirm_key_input.setFocus()
            return

        self._new_key = new_key
        self.accept()

    def get_new_key(self) -> str:
        """Mengembalikan kunci akses baru hasil validasi dialog.

        Returns:
            String kunci akses baru yang telah tervalidasi.
        """
        return self._new_key


class DialogVerifikasiSuperUser(CustomDialog):
    """Dialog verifikasi kunci akses SUPERUSER untuk membuka halaman terkunci."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi DialogVerifikasiSuperUser.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._access_key: str = ""

        self.setWindowTitle("Verifikasi Akses Super User")
        self.setFixedWidth(410)

        self._error_label = QLabel("", self.content_widget)
        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._verify_button = QPushButton("Verifikasi", self.content_widget)

        self._setup_ui()
        self._connect_signals()
        self.content_widget.setStyleSheet(_KEY_DIALOG_STYLESHEET)

    def _setup_ui(self) -> None:
        """Menyusun instruksi otorisasi, kolom kunci Super User, dan tombol aksi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(22, 18, 22, 20)
        main_layout.setSpacing(14)

        subtitle = QLabel(
            "Masukkan kunci akses akun SUPERUSER aktif untuk membuka halaman "
            "Pengaturan Pengguna dan Backup Database.",
            self.content_widget,
        )
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)
        main_layout.addWidget(subtitle)

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(16, 16, 16, 16)
        form_layout.setSpacing(10)

        key_label = QLabel("Kunci Akses Super User", form_card)
        key_label.setObjectName("fieldLabel")
        key_wrapper, self._key_input = _create_password_field(
            form_card,
            "Masukkan kunci akses Super User",
        )

        form_layout.addWidget(key_label)
        form_layout.addWidget(key_wrapper)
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

        self._verify_button.setObjectName("primaryButton")
        self._verify_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._verify_button.setMinimumHeight(38)
        self._verify_button.setMinimumWidth(120)
        self._verify_button.setDefault(True)

        button_row.addWidget(self._cancel_button)
        button_row.addWidget(self._verify_button)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _connect_signals(self) -> None:
        """Menghubungkan aksi tombol batal, verifikasi, dan perubahan teks."""
        self._cancel_button.clicked.connect(self.reject)
        self._verify_button.clicked.connect(self._handle_verify)
        self._key_input.textChanged.connect(self._clear_error)

    def _clear_error(self) -> None:
        """Menyembunyikan label kesalahan validasi."""
        if self._error_label.isVisible():
            self._error_label.clear()
            self._error_label.hide()

    def _handle_verify(self) -> None:
        """Memastikan kunci akses terisi sebelum mengirimkan hasil dialog."""
        key_val = self._key_input.text().strip()
        if not key_val:
            self._error_label.setText("Kunci akses Super User tidak boleh kosong.")
            self._error_label.show()
            self._key_input.setFocus()
            return
        self._access_key = key_val
        self.accept()

    def get_access_key(self) -> str:
        """Mengembalikan kunci akses yang dimasukkan pengguna.

        Returns:
            String kunci akses Super User.
        """
        return self._access_key