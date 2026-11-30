"""Modul dialog kustom untuk menambah atau mengubah data akun pengguna."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import get_asset_path
from core.user_backend import MIN_ACCESS_KEY_LENGTH
from ui.pengaturan_user import UserRecord
from util.customdialog import CustomDialog


@dataclass(frozen=True)
class UserFormPayload:
    """Data hasil validasi formulir tambah atau edit pengguna.

    Attributes:
        name: Nama tampilan atau nama akun pengguna.
        role: Peran pengguna terpilih (SUPERUSER, ADMIN, atau KASIR).
        access_key: Kunci akses plaintext untuk mode tambah, atau string kosong
            pada mode edit.
    """

    name: str
    role: str
    access_key: str = ""


def _create_password_field(
    parent: QWidget,
    placeholder: str,
) -> tuple[QWidget, QLineEdit]:
    """Membuat grup input kata sandi dilengkapi tombol pengalih visibilitas.

    Args:
        parent: Widget induk untuk kontainer input.
        placeholder: Teks petunjuk di dalam kolom input.

    Returns:
        Tuple berisi widget kontainer baris dan referensi objek QLineEdit.
    """
    wrapper = QWidget(parent)
    wrapper.setObjectName("passwordWrapper")
    row_layout = QHBoxLayout(wrapper)
    row_layout.setContentsMargins(0, 0, 0, 0)
    row_layout.setSpacing(6)

    line_edit = QLineEdit(wrapper)
    line_edit.setObjectName("formLineEdit")
    line_edit.setPlaceholderText(placeholder)
    line_edit.setEchoMode(QLineEdit.EchoMode.Password)
    line_edit.setMinimumHeight(38)

    toggle_btn = QPushButton(wrapper)
    toggle_btn.setObjectName("eyeToggleButton")
    toggle_btn.setCheckable(True)
    toggle_btn.setFixedSize(38, 38)
    toggle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)

    normal_path = get_asset_path("icons/eye_normal.svg")
    pressed_path = get_asset_path("icons/eye_pressed.svg")
    normal_icon = QIcon(str(normal_path)) if normal_path.exists() else QIcon()
    pressed_icon = QIcon(str(pressed_path)) if pressed_path.exists() else QIcon()
    has_icons = not normal_icon.isNull() and not pressed_icon.isNull()

    if has_icons:
        toggle_btn.setIcon(normal_icon)
        toggle_btn.setIconSize(QSize(18, 18))
    else:
        toggle_btn.setText("Lihat")

    def on_toggled(checked: bool) -> None:
        """Mengubah mode tampilan teks sandi dan ikon tombol pengalih.

        Args:
            checked: True untuk menampilkan teks polos, False untuk menyembunyikan.
        """
        line_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )
        if has_icons:
            toggle_btn.setIcon(pressed_icon if checked else normal_icon)
        else:
            toggle_btn.setText("Tutup" if checked else "Lihat")

    toggle_btn.toggled.connect(on_toggled)

    row_layout.addWidget(line_edit, 1)
    row_layout.addWidget(toggle_btn)
    return wrapper, line_edit


class DialogTambahEditUser(CustomDialog):
    """Dialog formulir untuk menambahkan akun baru atau mengubah profil user.

    Attributes:
        is_edit_mode: True jika dialog dibuka untuk mengubah pengguna eksisting.
    """

    def __init__(
        self,
        existing_user: UserRecord | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi DialogTambahEditUser sesuai mode tambah atau edit.

        Args:
            existing_user: Data UserRecord jika mode edit, atau None untuk mode tambah.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._existing_user = existing_user
        self.is_edit_mode = existing_user is not None
        self._payload: UserFormPayload | None = None

        self.setWindowTitle(
            "Edit Pengguna" if self.is_edit_mode else "Tambah Pengguna Baru"
        )
        self.setFixedWidth(440)

        self._name_input = QLineEdit(self.content_widget)
        self._role_combo = QComboBox(self.content_widget)
        self._key_input: QLineEdit | None = None
        self._confirm_key_input: QLineEdit | None = None
        self._error_label = QLabel("", self.content_widget)
        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._submit_button = QPushButton(
            "Simpan Perubahan" if self.is_edit_mode else "Tambah Pengguna",
            self.content_widget,
        )

        self._setup_ui()
        self._populate_initial_values()
        self._connect_signals()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun tata letak formulir input, pesan validasi, dan tombol aksi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(22, 18, 22, 20)
        main_layout.setSpacing(14)

        subtitle = QLabel(
            "Perbarui nama tampilan dan hak akses akun pengguna terpilih."
            if self.is_edit_mode
            else "Buat akun baru beserta kunci akses login yang unik.",
            self.content_widget,
        )
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)
        main_layout.addWidget(subtitle)

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(16, 16, 16, 16)
        form_layout.setSpacing(12)

        name_label = QLabel("Nama Pengguna", form_card)
        name_label.setObjectName("fieldLabel")
        self._name_input.setObjectName("formLineEdit")
        self._name_input.setPlaceholderText("Contoh: Kasir Shift Pagi")
        self._name_input.setMinimumHeight(38)

        role_label = QLabel("Peran / Hak Akses", form_card)
        role_label.setObjectName("fieldLabel")
        self._role_combo.setObjectName("formComboBox")
        self._role_combo.setMinimumHeight(38)
        self._role_combo.addItem("KASIR — Operasional Kasir", "KASIR")
        self._role_combo.addItem("ADMIN — Manajemen Operasional", "ADMIN")
        self._role_combo.addItem("SUPERUSER — Akses Penuh Sistem", "SUPERUSER")

        form_layout.addWidget(name_label)
        form_layout.addWidget(self._name_input)
        form_layout.addWidget(role_label)
        form_layout.addWidget(self._role_combo)

        if not self.is_edit_mode:
            key_label = QLabel(
                f"Kunci Akses Login (min. {MIN_ACCESS_KEY_LENGTH} karakter)",
                form_card,
            )
            key_label.setObjectName("fieldLabel")
            key_wrapper, key_edit = _create_password_field(
                form_card,
                "Masukkan kunci akses baru",
            )
            self._key_input = key_edit

            confirm_label = QLabel("Konfirmasi Kunci Akses", form_card)
            confirm_label.setObjectName("fieldLabel")
            confirm_wrapper, confirm_edit = _create_password_field(
                form_card,
                "Ketik ulang kunci akses",
            )
            self._confirm_key_input = confirm_edit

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

        self._submit_button.setObjectName("primaryButton")
        self._submit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._submit_button.setMinimumHeight(38)
        self._submit_button.setMinimumWidth(148)
        self._submit_button.setDefault(True)

        button_row.addWidget(self._cancel_button)
        button_row.addWidget(self._submit_button)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _populate_initial_values(self) -> None:
        """Mengisi nilai awal kolom input ketika dialog dibuka dalam mode edit."""
        if self._existing_user is None:
            return
        self._name_input.setText(self._existing_user.name)
        role_index = self._role_combo.findData(self._existing_user.role.upper())
        if role_index >= 0:
            self._role_combo.setCurrentIndex(role_index)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal tombol batal, simpan, serta pembersihan pesan eror."""
        self._cancel_button.clicked.connect(self.reject)
        self._submit_button.clicked.connect(self._handle_submit)
        self._name_input.textChanged.connect(self._clear_error)
        if self._key_input is not None:
            self._key_input.textChanged.connect(self._clear_error)
        if self._confirm_key_input is not None:
            self._confirm_key_input.textChanged.connect(self._clear_error)

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS konsisten pada seluruh komponen dialog."""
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
            QLabel#dialogSubtitle {
                color: #9399B2;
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
            QLineEdit#formLineEdit,
            QComboBox#formComboBox {
                background-color: #11111B;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 6px 12px;
            }
            QLineEdit#formLineEdit:focus,
            QComboBox#formComboBox:focus {
                border: 1px solid #89B4FA;
            }
            QComboBox#formComboBox QAbstractItemView {
                background-color: #1E1E2E;
                color: #CDD6F4;
                border: 1px solid #45475A;
                selection-background-color: #313244;
                selection-color: #89B4FA;
                outline: none;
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
            QPushButton#primaryButton:pressed {
                background-color: #1D4ED8;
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
            message: Teks penjelasan kesalahan input.
        """
        self._error_label.setText(message)
        self._error_label.show()

    def _clear_error(self) -> None:
        """Menyembunyikan label kesalahan ketika pengguna memperbaiki input."""
        if self._error_label.isVisible():
            self._error_label.clear()
            self._error_label.hide()

    def _handle_submit(self) -> None:
        """Memvalidasi seluruh kolom formulir sebelum menerima hasil dialog."""
        name = self._name_input.text().strip()
        role = str(self._role_combo.currentData() or "KASIR")

        if not name:
            self._show_error("Nama pengguna tidak boleh kosong.")
            self._name_input.setFocus()
            return

        access_key = ""
        if not self.is_edit_mode:
            key_val = (
                self._key_input.text().strip()
                if self._key_input is not None
                else ""
            )
            confirm_val = (
                self._confirm_key_input.text().strip()
                if self._confirm_key_input is not None
                else ""
            )
            if len(key_val) < MIN_ACCESS_KEY_LENGTH:
                self._show_error(
                    f"Kunci akses minimal {MIN_ACCESS_KEY_LENGTH} karakter."
                )
                if self._key_input is not None:
                    self._key_input.setFocus()
                return
            if key_val != confirm_val:
                self._show_error("Konfirmasi kunci akses tidak cocok.")
                if self._confirm_key_input is not None:
                    self._confirm_key_input.setFocus()
                return
            access_key = key_val

        self._payload = UserFormPayload(
            name=name,
            role=role,
            access_key=access_key,
        )
        self.accept()

    def get_payload(self) -> UserFormPayload | None:
        """Mengembalikan data hasil input setelah dialog disetujui.

        Returns:
            Objek UserFormPayload jika disetujui, atau None jika dibatalkan.
        """
        return self._payload