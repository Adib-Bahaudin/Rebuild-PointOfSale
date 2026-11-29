"""Modul antarmuka frontend pengaturan pengguna, keamanan, dan backup database.

Modul ini menyediakan halaman manajemen pengguna (CRUD), konfigurasi keamanan
sistem, pemantauan status penguncian, riwayat login, serta pemicu backup dan
restore database berbasis PySide6. Seluruh aksi dipancarkan melalui Signal
agar terpisah penuh dari lapisan backend maupun dialog.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import sys

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ui.customwindowtitlebar import (
    FramelessMainWindow,
    ICON_PATHS,
    TitleBarIconConfig,
)


@dataclass(frozen=True)
class UserRecord:
    """Representasi data pengguna sesuai skema tabel users.

    Attributes:
        user_id: Identitas unik pengguna dari kolom id.
        name: Nama tampilan atau akun pengguna.
        role: Peran pengguna seperti SUPERUSER, ADMIN, atau KASIR.
        is_active: Status aktif pengguna dari kolom is_active.
        created_at: Stempel waktu pembuatan akun.
        updated_at: Stempel waktu pembaruan terakhir akun.
    """

    user_id: int
    name: str
    role: str
    is_active: bool
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SecuritySettingsRecord:
    """Representasi konfigurasi keamanan sesuai skema tabel settings.

    Attributes:
        max_failed_attempts: Batas percobaan login gagal sebelum penguncian.
        base_lockout_seconds: Durasi dasar penguncian sistem dalam satuan detik.
    """

    max_failed_attempts: int
    base_lockout_seconds: int


@dataclass(frozen=True)
class LockoutStatusRecord:
    """Representasi status penguncian global sesuai skema tabel system_lockout.

    Attributes:
        failed_attempts: Jumlah kegagalan login beruntun saat ini.
        lock_count: Total eskalasi penguncian yang telah terjadi.
        locked_until: Stempel waktu epoch UNIX berakhirnya masa penguncian.
        last_failed_at: Stempel waktu epoch UNIX kegagalan login terakhir.
    """

    failed_attempts: int
    lock_count: int
    locked_until: int
    last_failed_at: int


@dataclass(frozen=True)
class LoginLogRecord:
    """Representasi baris log autentikasi sesuai skema tabel login_logs.

    Attributes:
        log_id: Identitas unik catatan log.
        user_id: Identitas pengguna terkait atau None jika gagal tak dikenal.
        user_name: Nama pengguna untuk tampilan antarmuka.
        status: Status percobaan autentikasi (SUCCESS atau FAILED).
        created_at: Stempel waktu epoch UNIX saat percobaan login terjadi.
    """

    log_id: int
    user_id: int | None
    user_name: str
    status: str
    created_at: int


def _format_unix_timestamp(epoch_seconds: int) -> str:
    """Mengonversi nilai epoch UNIX menjadi teks tanggal dan waktu lokal.

    Args:
        epoch_seconds: Nilai detik sejak epoch UNIX.

    Returns:
        String waktu terformat DD/MM/YYYY HH:MM:SS atau tanda hubung jika nol.
    """
    if epoch_seconds <= 0:
        return "-"
    return datetime.fromtimestamp(epoch_seconds).strftime("%d/%m/%Y %H:%M:%S")


def _create_badge_cell(text: str, badge_variant: str) -> QWidget:
    """Membuat widget sel tabel berisi lencana status atau peran terpusat.

    Args:
        text: Teks label yang ditampilkan pada lencana.
        badge_variant: Nilai properti QSS untuk menentukan warna lencana.

    Returns:
        Widget pembungkus yang meratakan lencana di tengah sel tabel.
    """
    container = QWidget()
    container.setObjectName("tableBadgeContainer")
    layout = QHBoxLayout(container)
    layout.setContentsMargins(6, 4, 6, 4)
    layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

    badge = QLabel(text, container)
    badge.setObjectName("statusBadge")
    badge.setProperty("variant", badge_variant)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(badge)
    return container


def _resolve_role_variant(role: str) -> str:
    """Menentukan varian warna QSS berdasarkan nama peran pengguna.

    Args:
        role: Nama peran pengguna.

    Returns:
        Nama varian properti QSS untuk pewarnaan lencana peran.
    """
    normalized = role.strip().upper()
    if normalized == "SUPERUSER":
        return "superuser"
    if normalized == "ADMIN":
        return "admin"
    return "kasir"


class StatCardWidget(QFrame):
    """Kartu ringkasan statistik untuk menampilkan metrik kunci di bagian atas."""

    def __init__(
        self,
        title: str,
        initial_value: str,
        subtitle: str,
        accent_variant: str,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi instance StatCardWidget.

        Args:
            title: Judul metrik singkat.
            initial_value: Nilai awal yang ditampilkan dengan huruf besar.
            subtitle: Keterangan tambahan di bawah nilai utama.
            accent_variant: Varian warna aksen tepi kartu.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setProperty("accent", accent_variant)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self._title_label = QLabel(title, self)
        self._value_label = QLabel(initial_value, self)
        self._subtitle_label = QLabel(subtitle, self)
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Menyusun tata letak vertikal elemen teks di dalam kartu statistik."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        self._title_label.setObjectName("statCardTitle")
        self._value_label.setObjectName("statCardValue")
        self._subtitle_label.setObjectName("statCardSubtitle")

        layout.addWidget(self._title_label)
        layout.addWidget(self._value_label)
        layout.addWidget(self._subtitle_label)

    def set_metric(self, value: str, subtitle: str | None = None) -> None:
        """Memperbarui nilai utama dan subjudul opsional pada kartu statistik.

        Args:
            value: Teks nilai utama terbaru.
            subtitle: Teks keterangan baru jika ingin diperbarui.
        """
        self._value_label.setText(value)
        if subtitle is not None:
            self._subtitle_label.setText(subtitle)


class AccessLockedView(QFrame):
    """Tampilan penghalang akses ketika halaman dibuka oleh akun non-Super User.

    Attributes:
        unlock_requested: Sinyal yang dipancarkan saat pengguna meminta verifikasi
            ulang akun Super User.
    """

    unlock_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi instance AccessLockedView.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("accessLockedView")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._reason_label = QLabel(
            "Halaman Pengaturan Pengguna dan Backup Database hanya dapat diakses "
            "oleh akun dengan hak akses SUPERUSER.",
            self,
        )
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Menyusun kartu informasi akses terkunci di tengah area halaman."""
        outer_layout = QVBoxLayout(self)
        outer_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer_layout.setContentsMargins(24, 24, 24, 24)

        card = QFrame(self)
        card.setObjectName("lockedCard")
        card.setMaximumWidth(480)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 32, 32, 32)
        card_layout.setSpacing(14)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        badge = QLabel("SUPERUSER ONLY", card)
        badge.setObjectName("statusBadge")
        badge.setProperty("variant", "superuser")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Akses Halaman Terkunci", card)
        title.setObjectName("lockedTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._reason_label.setObjectName("lockedDescription")
        self._reason_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._reason_label.setWordWrap(True)

        unlock_button = QPushButton("Verifikasi Akses Super User", card)
        unlock_button.setObjectName("primaryButton")
        unlock_button.setCursor(Qt.CursorShape.PointingHandCursor)
        unlock_button.setMinimumHeight(40)
        unlock_button.clicked.connect(self._emit_unlock_request)

        card_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(title)
        card_layout.addWidget(self._reason_label)
        card_layout.addSpacing(6)
        card_layout.addWidget(unlock_button)

        outer_layout.addWidget(card)

    def _emit_unlock_request(self) -> None:
        """Memancarkan sinyal permintaan verifikasi ulang Super User."""
        self.unlock_requested.emit()

    def set_reason(self, reason: str) -> None:
        """Memperbarui pesan alasan pembatasan akses pada layar terkunci.

        Args:
            reason: Pesan penjelasan yang ditampilkan kepada pengguna.
        """
        self._reason_label.setText(reason)


class UserManagementPanel(QWidget):
    """Panel utama untuk operasi CRUD pengguna aplikasi berbasis tabel.

    Attributes:
        add_user_requested: Dipancarkan saat tombol Tambah User ditekan.
        edit_user_requested: Dipancarkan membawa ID user saat Edit dipilih.
        reset_user_key_requested: Dipancarkan membawa ID user saat Reset Kunci dipilih.
        toggle_user_status_requested: Dipancarkan membawa (user_id, target_active).
        delete_user_requested: Dipancarkan membawa ID user saat Hapus dipilih.
        refresh_users_requested: Dipancarkan saat tombol Muat Ulang ditekan.
        user_selected: Dipancarkan membawa ID user aktif atau -1 jika batal pilih.
    """

    add_user_requested = Signal()
    edit_user_requested = Signal(int)
    reset_user_key_requested = Signal(int)
    toggle_user_status_requested = Signal(int, bool)
    delete_user_requested = Signal(int)
    refresh_users_requested = Signal()
    user_selected = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi instance UserManagementPanel.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._all_users: list[UserRecord] = []
        self._filtered_users: list[UserRecord] = []

        self._search_input = QLineEdit(self)
        self._role_filter = QComboBox(self)
        self._status_filter = QComboBox(self)
        self._count_label = QLabel("Menampilkan 0 pengguna", self)
        self._table = QTableWidget(0, 6, self)

        self._add_button = QPushButton("+ Tambah User", self)
        self._edit_button = QPushButton("Edit User", self)
        self._reset_key_button = QPushButton("Ubah Kunci", self)
        self._toggle_status_button = QPushButton("Nonaktifkan", self)
        self._delete_button = QPushButton("Hapus User", self)
        self._refresh_button = QPushButton("Muat Ulang", self)

        self._setup_ui()
        self._connect_signals()
        self._update_action_buttons_state()

    def _setup_ui(self) -> None:
        """Menyusun toolbar filter, bilah aksi CRUD, dan tabel daftar pengguna."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        toolbar_card = QFrame(self)
        toolbar_card.setObjectName("surfaceCard")
        toolbar_layout = QHBoxLayout(toolbar_card)
        toolbar_layout.setContentsMargins(14, 12, 14, 12)
        toolbar_layout.setSpacing(10)

        self._search_input.setObjectName("searchInput")
        self._search_input.setPlaceholderText("Cari nama pengguna atau ID...")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.setMinimumHeight(36)

        self._role_filter.setObjectName("filterCombo")
        self._role_filter.setMinimumHeight(36)
        self._role_filter.setMinimumWidth(150)
        self._role_filter.addItem("Semua Peran", "ALL")
        self._role_filter.addItem("SUPERUSER", "SUPERUSER")
        self._role_filter.addItem("ADMIN", "ADMIN")
        self._role_filter.addItem("KASIR", "KASIR")

        self._status_filter.setObjectName("filterCombo")
        self._status_filter.setMinimumHeight(36)
        self._status_filter.setMinimumWidth(145)
        self._status_filter.addItem("Semua Status", "ALL")
        self._status_filter.addItem("Aktif", "ACTIVE")
        self._status_filter.addItem("Nonaktif", "INACTIVE")

        self._refresh_button.setObjectName("secondaryButton")
        self._refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_button.setMinimumHeight(36)

        toolbar_layout.addWidget(self._search_input, 1)
        toolbar_layout.addWidget(self._role_filter)
        toolbar_layout.addWidget(self._status_filter)
        toolbar_layout.addWidget(self._refresh_button)

        action_bar = QFrame(self)
        action_bar.setObjectName("surfaceCard")
        action_layout = QHBoxLayout(action_bar)
        action_layout.setContentsMargins(14, 10, 14, 10)
        action_layout.setSpacing(8)

        self._add_button.setObjectName("primaryButton")
        self._edit_button.setObjectName("secondaryButton")
        self._reset_key_button.setObjectName("warningButton")
        self._toggle_status_button.setObjectName("secondaryButton")
        self._delete_button.setObjectName("dangerButton")

        for button in (
            self._add_button,
            self._edit_button,
            self._reset_key_button,
            self._toggle_status_button,
            self._delete_button,
        ):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(36)

        self._count_label.setObjectName("mutedMetaLabel")

        action_layout.addWidget(self._add_button)
        action_layout.addWidget(self._edit_button)
        action_layout.addWidget(self._reset_key_button)
        action_layout.addWidget(self._toggle_status_button)
        action_layout.addWidget(self._delete_button)
        action_layout.addStretch(1)
        action_layout.addWidget(self._count_label)

        self._configure_table()

        layout.addWidget(toolbar_card)
        layout.addWidget(action_bar)
        layout.addWidget(self._table, 1)

    def _configure_table(self) -> None:
        """Mengatur kolom, perilaku seleksi, dan proporsi lebar tabel pengguna."""
        self._table.setObjectName("dataTable")
        self._table.setHorizontalHeaderLabels(
            [
                "ID",
                "Nama Pengguna",
                "Peran",
                "Status",
                "Dibuat Pada",
                "Diperbarui Pada",
            ]
        )
        self._table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self._table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self._table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self._table.setAlternatingRowColors(True)
        self._table.setShowGrid(False)
        self._table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        vertical_header = self._table.verticalHeader()
        if vertical_header is not None:
            vertical_header.setVisible(False)
            vertical_header.setDefaultSectionSize(44)

        header = self._table.horizontalHeader()
        if header is not None:
            header.setHighlightSections(False)
            header.setStretchLastSection(False)
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
            header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
            header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
            header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
            header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
            self._table.setColumnWidth(2, 130)
            self._table.setColumnWidth(3, 120)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal internal kontrol filter, tabel, dan tombol CRUD."""
        self._search_input.textChanged.connect(self._apply_filters)
        self._role_filter.currentIndexChanged.connect(self._apply_filters)
        self._status_filter.currentIndexChanged.connect(self._apply_filters)

        self._table.itemSelectionChanged.connect(self._on_selection_changed)
        self._table.cellDoubleClicked.connect(self._on_table_double_clicked)

        self._add_button.clicked.connect(self._on_add_clicked)
        self._edit_button.clicked.connect(self._on_edit_clicked)
        self._reset_key_button.clicked.connect(self._on_reset_key_clicked)
        self._toggle_status_button.clicked.connect(self._on_toggle_status_clicked)
        self._delete_button.clicked.connect(self._on_delete_clicked)
        self._refresh_button.clicked.connect(self._on_refresh_clicked)

    def set_users(self, users: list[UserRecord]) -> None:
        """Mengisi ulang daftar pengguna yang ditampilkan pada tabel.

        Args:
            users: Daftar objek UserRecord dari backend.
        """
        self._all_users = list(users)
        self._apply_filters()

    def get_selected_user(self) -> UserRecord | None:
        """Mengambil objek UserRecord dari baris tabel yang sedang dipilih.

        Returns:
            UserRecord terpilih atau None jika tidak ada baris yang dipilih.
        """
        current_row = self._table.currentRow()
        if current_row < 0 or current_row >= len(self._filtered_users):
            return None
        return self._filtered_users[current_row]

    def clear_selection(self) -> None:
        """Menghapus status pilihan baris pada tabel pengguna."""
        self._table.clearSelection()
        self._table.setCurrentCell(-1, -1)
        self._update_action_buttons_state()

    def _apply_filters(self) -> None:
        """Menyaring daftar pengguna lokal berdasarkan kata kunci, peran, dan status."""
        query = self._search_input.text().strip().lower()
        selected_role = str(self._role_filter.currentData() or "ALL")
        selected_status = str(self._status_filter.currentData() or "ALL")

        filtered: list[UserRecord] = []
        for user in self._all_users:
            if query:
                matches_name = query in user.name.lower()
                matches_id = query in str(user.user_id)
                if not (matches_name or matches_id):
                    continue
            if selected_role != "ALL" and user.role.upper() != selected_role:
                continue
            if selected_status == "ACTIVE" and not user.is_active:
                continue
            if selected_status == "INACTIVE" and user.is_active:
                continue
            filtered.append(user)

        self._filtered_users = filtered
        self._render_table()

    def _render_table(self) -> None:
        """Merender ulang seluruh baris tabel dari hasil penyaringan terkini."""
        self._table.setRowCount(len(self._filtered_users))
        for row_index, user in enumerate(self._filtered_users):
            id_item = QTableWidgetItem(f"#{user.user_id}")
            id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            id_item.setData(Qt.ItemDataRole.UserRole, user.user_id)

            name_item = QTableWidgetItem(user.name)
            name_item.setTextAlignment(
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            )

            created_item = QTableWidgetItem(user.created_at or "-")
            created_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            updated_item = QTableWidgetItem(user.updated_at or "-")
            updated_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self._table.setItem(row_index, 0, id_item)
            self._table.setItem(row_index, 1, name_item)
            self._table.setCellWidget(
                row_index,
                2,
                _create_badge_cell(
                    user.role.upper(),
                    _resolve_role_variant(user.role),
                ),
            )
            self._table.setCellWidget(
                row_index,
                3,
                _create_badge_cell(
                    "AKTIF" if user.is_active else "NONAKTIF",
                    "active" if user.is_active else "inactive",
                ),
            )
            self._table.setItem(row_index, 4, created_item)
            self._table.setItem(row_index, 5, updated_item)

        self._count_label.setText(
            f"Menampilkan {len(self._filtered_users)} dari {len(self._all_users)} pengguna"
        )
        self._update_action_buttons_state()

    def _update_action_buttons_state(self) -> None:
        """Menyesuaikan status aktif dan label tombol aksi sesuai baris terpilih."""
        selected = self.get_selected_user()
        has_selection = selected is not None
        self._edit_button.setEnabled(has_selection)
        self._reset_key_button.setEnabled(has_selection)
        self._toggle_status_button.setEnabled(has_selection)
        self._delete_button.setEnabled(has_selection)

        if selected is not None:
            self._toggle_status_button.setText(
                "Nonaktifkan" if selected.is_active else "Aktifkan"
            )
        else:
            self._toggle_status_button.setText("Nonaktifkan")

    def _on_selection_changed(self) -> None:
        """Menangani perubahan baris terpilih dan memancarkan sinyal user_selected."""
        self._update_action_buttons_state()
        selected = self.get_selected_user()
        self.user_selected.emit(selected.user_id if selected is not None else -1)

    def _on_table_double_clicked(self, row: int, _column: int) -> None:
        """Memancarkan permintaan edit saat baris pengguna diklik ganda.

        Args:
            row: Indeks baris yang diklik ganda.
            _column: Indeks kolom yang diklik ganda.
        """
        if 0 <= row < len(self._filtered_users):
            self.edit_user_requested.emit(self._filtered_users[row].user_id)

    def _on_add_clicked(self) -> None:
        """Memancarkan sinyal permintaan penambahan pengguna baru."""
        self.add_user_requested.emit()

    def _on_edit_clicked(self) -> None:
        """Memancarkan sinyal permintaan pengubahan data pengguna terpilih."""
        selected = self.get_selected_user()
        if selected is not None:
            self.edit_user_requested.emit(selected.user_id)

    def _on_reset_key_clicked(self) -> None:
        """Memancarkan sinyal permintaan perubahan kunci akses pengguna terpilih."""
        selected = self.get_selected_user()
        if selected is not None:
            self.reset_user_key_requested.emit(selected.user_id)

    def _on_toggle_status_clicked(self) -> None:
        """Memancarkan sinyal pengubahan status aktif pengguna terpilih."""
        selected = self.get_selected_user()
        if selected is not None:
            self.toggle_user_status_requested.emit(
                selected.user_id,
                not selected.is_active,
            )

    def _on_delete_clicked(self) -> None:
        """Memancarkan sinyal permintaan penghapusan pengguna terpilih."""
        selected = self.get_selected_user()
        if selected is not None:
            self.delete_user_requested.emit(selected.user_id)

    def _on_refresh_clicked(self) -> None:
        """Memancarkan sinyal muat ulang daftar pengguna."""
        self.refresh_users_requested.emit()


class SecuritySettingsPanel(QWidget):
    """Panel konfigurasi tabel settings dan pemantauan tabel system_lockout.

    Attributes:
        save_security_settings_requested: Dipancarkan membawa
            (max_failed_attempts, base_lockout_seconds).
        reset_lockout_requested: Dipancarkan saat tombol Reset Penguncian ditekan.
    """

    save_security_settings_requested = Signal(int, int)
    reset_lockout_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi instance SecuritySettingsPanel.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._max_attempts_spin = QSpinBox(self)
        self._base_lockout_spin = QSpinBox(self)
        self._save_settings_button = QPushButton("Simpan Kebijakan Keamanan", self)

        self._lock_state_badge = QLabel("AMAN", self)
        self._failed_attempts_value = QLabel("0", self)
        self._lock_count_value = QLabel("0", self)
        self._locked_until_value = QLabel("-", self)
        self._last_failed_value = QLabel("-", self)
        self._reset_lockout_button = QPushButton("Reset Penguncian Sistem", self)

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Menyusun dua kartu berdampingan: kebijakan login dan status lockout."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(14)

        policy_card = QFrame(self)
        policy_card.setObjectName("surfaceCard")
        policy_layout = QVBoxLayout(policy_card)
        policy_layout.setContentsMargins(20, 18, 20, 18)
        policy_layout.setSpacing(14)

        policy_title = QLabel("Kebijakan Penguncian Login", policy_card)
        policy_title.setObjectName("sectionTitle")

        policy_desc = QLabel(
            "Mengatur parameter batas kesalahan kunci login dan durasi penguncian "
            "eksponensial pada tabel settings.",
            policy_card,
        )
        policy_desc.setObjectName("mutedMetaLabel")
        policy_desc.setWordWrap(True)

        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(14)
        form_grid.setVerticalSpacing(12)

        attempts_label = QLabel("Maks. Percobaan Gagal", policy_card)
        attempts_label.setObjectName("fieldLabel")
        self._max_attempts_spin.setObjectName("formSpinBox")
        self._max_attempts_spin.setRange(1, 20)
        self._max_attempts_spin.setValue(3)
        self._max_attempts_spin.setSuffix(" kali")
        self._max_attempts_spin.setMinimumHeight(38)

        lockout_label = QLabel("Durasi Lockout Dasar", policy_card)
        lockout_label.setObjectName("fieldLabel")
        self._base_lockout_spin.setObjectName("formSpinBox")
        self._base_lockout_spin.setRange(10, 3600)
        self._base_lockout_spin.setSingleStep(10)
        self._base_lockout_spin.setValue(60)
        self._base_lockout_spin.setSuffix(" detik")
        self._base_lockout_spin.setMinimumHeight(38)

        form_grid.addWidget(attempts_label, 0, 0)
        form_grid.addWidget(self._max_attempts_spin, 0, 1)
        form_grid.addWidget(lockout_label, 1, 0)
        form_grid.addWidget(self._base_lockout_spin, 1, 1)

        self._save_settings_button.setObjectName("primaryButton")
        self._save_settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_settings_button.setMinimumHeight(38)

        policy_layout.addWidget(policy_title)
        policy_layout.addWidget(policy_desc)
        policy_layout.addLayout(form_grid)
        policy_layout.addStretch(1)
        policy_layout.addWidget(self._save_settings_button)

        lockout_card = QFrame(self)
        lockout_card.setObjectName("surfaceCard")
        lockout_layout = QVBoxLayout(lockout_card)
        lockout_layout.setContentsMargins(20, 18, 20, 18)
        lockout_layout.setSpacing(14)

        lockout_header = QHBoxLayout()
        lockout_title = QLabel("Status Penguncian Global", lockout_card)
        lockout_title.setObjectName("sectionTitle")
        self._lock_state_badge.setObjectName("statusBadge")
        self._lock_state_badge.setProperty("variant", "active")
        lockout_header.addWidget(lockout_title)
        lockout_header.addStretch(1)
        lockout_header.addWidget(self._lock_state_badge)

        lockout_desc = QLabel(
            "Menampilkan kondisi terkini dari tabel system_lockout dan tombol "
            "pemulihan manual oleh Super User.",
            lockout_card,
        )
        lockout_desc.setObjectName("mutedMetaLabel")
        lockout_desc.setWordWrap(True)

        info_grid = QGridLayout()
        info_grid.setHorizontalSpacing(14)
        info_grid.setVerticalSpacing(10)

        rows: list[tuple[str, QLabel]] = [
            ("Kegagalan Saat Ini", self._failed_attempts_value),
            ("Total Eskalasi Kunci", self._lock_count_value),
            ("Terkunci Hingga", self._locked_until_value),
            ("Kegagalan Terakhir", self._last_failed_value),
        ]
        for idx, (label_text, value_widget) in enumerate(rows):
            key_label = QLabel(label_text, lockout_card)
            key_label.setObjectName("fieldLabel")
            value_widget.setObjectName("metricInlineValue")
            value_widget.setAlignment(Qt.AlignmentFlag.AlignRight)
            info_grid.addWidget(key_label, idx, 0)
            info_grid.addWidget(value_widget, idx, 1)

        self._reset_lockout_button.setObjectName("warningButton")
        self._reset_lockout_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_lockout_button.setMinimumHeight(38)

        lockout_layout.addLayout(lockout_header)
        lockout_layout.addWidget(lockout_desc)
        lockout_layout.addLayout(info_grid)
        lockout_layout.addStretch(1)
        lockout_layout.addWidget(self._reset_lockout_button)

        layout.addWidget(policy_card, 1)
        layout.addWidget(lockout_card, 1)

    def _connect_signals(self) -> None:
        """Menghubungkan tombol simpan kebijakan dan reset lockout."""
        self._save_settings_button.clicked.connect(self._on_save_clicked)
        self._reset_lockout_button.clicked.connect(self._on_reset_lockout_clicked)

    def set_security_settings(self, settings: SecuritySettingsRecord) -> None:
        """Memuat nilai kebijakan keamanan terbaru ke komponen input.

        Args:
            settings: Objek SecuritySettingsRecord dari backend.
        """
        self._max_attempts_spin.setValue(settings.max_failed_attempts)
        self._base_lockout_spin.setValue(settings.base_lockout_seconds)

    def set_lockout_status(self, status: LockoutStatusRecord) -> None:
        """Memperbarui tampilan status penguncian global pada kartu lockout.

        Args:
            status: Objek LockoutStatusRecord dari tabel system_lockout.
        """
        now_epoch = int(datetime.now().timestamp())
        is_locked = status.locked_until > now_epoch

        self._failed_attempts_value.setText(str(status.failed_attempts))
        self._lock_count_value.setText(str(status.lock_count))
        self._locked_until_value.setText(
            _format_unix_timestamp(status.locked_until)
        )
        self._last_failed_value.setText(
            _format_unix_timestamp(status.last_failed_at)
        )

        self._lock_state_badge.setText("TERKUNCI" if is_locked else "AMAN")
        self._lock_state_badge.setProperty(
            "variant",
            "inactive" if is_locked else "active",
        )
        style = self._lock_state_badge.style()
        if style is not None:
            style.unpolish(self._lock_state_badge)
            style.polish(self._lock_state_badge)

    def _on_save_clicked(self) -> None:
        """Memancarkan sinyal penyimpanan konfigurasi keamanan baru."""
        self.save_security_settings_requested.emit(
            self._max_attempts_spin.value(),
            self._base_lockout_spin.value(),
        )

    def _on_reset_lockout_clicked(self) -> None:
        """Memancarkan sinyal permintaan reset status penguncian global."""
        self.reset_lockout_requested.emit()


class LoginLogsPanel(QWidget):
    """Panel audit riwayat autentikasi berdasarkan skema tabel login_logs.

    Attributes:
        refresh_logs_requested: Dipancarkan saat tombol Muat Ulang Log ditekan.
        clear_logs_requested: Dipancarkan saat tombol Bersihkan Log ditekan.
    """

    refresh_logs_requested = Signal()
    clear_logs_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi instance LoginLogsPanel.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._all_logs: list[LoginLogRecord] = []
        self._status_filter = QComboBox(self)
        self._count_label = QLabel("0 catatan", self)
        self._refresh_button = QPushButton("Muat Ulang Log", self)
        self._clear_button = QPushButton("Bersihkan Log", self)
        self._table = QTableWidget(0, 4, self)

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Menyusun toolbar filter status log dan tabel audit login."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        toolbar = QFrame(self)
        toolbar.setObjectName("surfaceCard")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(14, 10, 14, 10)
        toolbar_layout.setSpacing(10)

        self._status_filter.setObjectName("filterCombo")
        self._status_filter.setMinimumHeight(36)
        self._status_filter.setMinimumWidth(160)
        self._status_filter.addItem("Semua Status", "ALL")
        self._status_filter.addItem("SUCCESS", "SUCCESS")
        self._status_filter.addItem("FAILED", "FAILED")

        self._count_label.setObjectName("mutedMetaLabel")

        self._refresh_button.setObjectName("secondaryButton")
        self._refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_button.setMinimumHeight(36)

        self._clear_button.setObjectName("dangerButton")
        self._clear_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_button.setMinimumHeight(36)

        toolbar_layout.addWidget(self._status_filter)
        toolbar_layout.addWidget(self._count_label)
        toolbar_layout.addStretch(1)
        toolbar_layout.addWidget(self._refresh_button)
        toolbar_layout.addWidget(self._clear_button)

        self._configure_table()

        layout.addWidget(toolbar)
        layout.addWidget(self._table, 1)

    def _configure_table(self) -> None:
        """Mengatur properti dan proporsi kolom tabel riwayat login."""
        self._table.setObjectName("dataTable")
        self._table.setHorizontalHeaderLabels(
            ["ID Log", "Pengguna", "Status", "Waktu Percobaan"]
        )
        self._table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self._table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self._table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self._table.setAlternatingRowColors(True)
        self._table.setShowGrid(False)

        vertical_header = self._table.verticalHeader()
        if vertical_header is not None:
            vertical_header.setVisible(False)
            vertical_header.setDefaultSectionSize(42)

        header = self._table.horizontalHeader()
        if header is not None:
            header.setHighlightSections(False)
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
            header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
            header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
            self._table.setColumnWidth(2, 130)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal filter status dan tombol aksi log."""
        self._status_filter.currentIndexChanged.connect(self._render_logs)
        self._refresh_button.clicked.connect(self._on_refresh_clicked)
        self._clear_button.clicked.connect(self._on_clear_clicked)

    def set_login_logs(self, logs: list[LoginLogRecord]) -> None:
        """Memperbarui daftar catatan riwayat login pada tabel.

        Args:
            logs: Daftar objek LoginLogRecord dari backend.
        """
        self._all_logs = list(logs)
        self._render_logs()

    def _render_logs(self) -> None:
        """Menyaring dan menampilkan ulang baris riwayat login."""
        selected_status = str(self._status_filter.currentData() or "ALL")
        visible_logs = [
            entry
            for entry in self._all_logs
            if selected_status == "ALL"
            or entry.status.upper() == selected_status
        ]

        self._table.setRowCount(len(visible_logs))
        for row_index, entry in enumerate(visible_logs):
            id_item = QTableWidgetItem(f"#{entry.log_id}")
            id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            user_display = (
                f"{entry.user_name} (ID: {entry.user_id})"
                if entry.user_id is not None
                else entry.user_name or "Tidak Dikenal"
            )
            user_item = QTableWidgetItem(user_display)

            is_success = entry.status.upper() == "SUCCESS"
            time_item = QTableWidgetItem(_format_unix_timestamp(entry.created_at))
            time_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self._table.setItem(row_index, 0, id_item)
            self._table.setItem(row_index, 1, user_item)
            self._table.setCellWidget(
                row_index,
                2,
                _create_badge_cell(
                    entry.status.upper(),
                    "active" if is_success else "inactive",
                ),
            )
            self._table.setItem(row_index, 3, time_item)

        self._count_label.setText(f"{len(visible_logs)} catatan")

    def _on_refresh_clicked(self) -> None:
        """Memancarkan sinyal permintaan muat ulang riwayat login."""
        self.refresh_logs_requested.emit()

    def _on_clear_clicked(self) -> None:
        """Memancarkan sinyal permintaan pembersihan riwayat login."""
        self.clear_logs_requested.emit()


class PengaturanUserPage(QWidget):
    """Halaman utama pengaturan pengguna, keamanan, dan backup database.

    Halaman ini memusatkan seluruh sinyal frontend agar backend dapat
    terhubung secara bersih pada satu titik, serta menyediakan gerbang
    tampilan terkunci untuk pembatasan akses khusus Super User.

    Attributes:
        add_user_requested: Permintaan membuka alur tambah pengguna baru.
        edit_user_requested: Permintaan mengubah pengguna berdasarkan user_id.
        reset_user_key_requested: Permintaan ubah kunci akses berdasarkan user_id.
        toggle_user_status_requested: Permintaan ubah status (user_id, is_active).
        delete_user_requested: Permintaan hapus pengguna berdasarkan user_id.
        refresh_users_requested: Permintaan muat ulang data tabel users.
        backup_database_requested: Permintaan menjalankan backup database terenkripsi.
        restore_database_requested: Permintaan menjalankan restore database terenkripsi.
        save_security_settings_requested: Permintaan simpan (max_attempts, base_seconds).
        reset_lockout_requested: Permintaan reset status system_lockout.
        refresh_logs_requested: Permintaan muat ulang tabel login_logs.
        clear_logs_requested: Permintaan hapus riwayat login_logs.
        superuser_reauth_requested: Permintaan verifikasi ulang akses Super User.
    """

    add_user_requested = Signal()
    edit_user_requested = Signal(int)
    reset_user_key_requested = Signal(int)
    toggle_user_status_requested = Signal(int, bool)
    delete_user_requested = Signal(int)
    refresh_users_requested = Signal()

    backup_database_requested = Signal()
    restore_database_requested = Signal()

    save_security_settings_requested = Signal(int, int)
    reset_lockout_requested = Signal()

    refresh_logs_requested = Signal()
    clear_logs_requested = Signal()

    superuser_reauth_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi halaman PengaturanUserPage beserta seluruh komponennya.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("pengaturanUserPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._root_stack = QStackedWidget(self)
        self._locked_view = AccessLockedView(self)
        self._content_container = QWidget(self)

        self._backup_button = QPushButton("Backup Database", self)
        self._restore_button = QPushButton("Restore Database", self)

        self._total_users_card = StatCardWidget(
            "TOTAL PENGGUNA",
            "0",
            "Seluruh akun terdaftar",
            "blue",
            self,
        )
        self._active_users_card = StatCardWidget(
            "PENGGUNA AKTIF",
            "0",
            "Akun diizinkan login",
            "green",
            self,
        )
        self._superuser_card = StatCardWidget(
            "SUPER USER",
            "0",
            "Pemegang kendali penuh",
            "mauve",
            self,
        )
        self._lockout_card = StatCardWidget(
            "STATUS KEAMANAN",
            "AMAN",
            "0 kegagalan aktif",
            "amber",
            self,
        )

        self._tabs = QTabWidget(self)
        self._user_panel = UserManagementPanel(self)
        self._security_panel = SecuritySettingsPanel(self)
        self._logs_panel = LoginLogsPanel(self)

        self._setup_ui()
        self._connect_signals()
        self._apply_styles()
        self.set_superuser_access(True)

    def _setup_ui(self) -> None:
        """Menyusun tata letak utama, header aksi backup, kartu metrik, dan tab."""
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        content_layout = QVBoxLayout(self._content_container)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(16)

        header_frame = self._build_header_bar()
        stats_layout = self._build_stats_row()

        self._tabs.setObjectName("mainTabs")
        self._tabs.addTab(self._user_panel, "Manajemen Pengguna")
        self._tabs.addTab(self._security_panel, "Keamanan & Penguncian")
        self._tabs.addTab(self._logs_panel, "Riwayat Login")

        content_layout.addWidget(header_frame)
        content_layout.addLayout(stats_layout)
        content_layout.addWidget(self._tabs, 1)

        self._root_stack.addWidget(self._locked_view)
        self._root_stack.addWidget(self._content_container)
        outer_layout.addWidget(self._root_stack)

    def _build_header_bar(self) -> QFrame:
        """Membangun area header halaman lengkap dengan tombol Backup dan Restore.

        Returns:
            Widget QFrame header yang berisi judul, lencana Super User, dan tombol aksi.
        """
        header_frame = QFrame(self._content_container)
        header_frame.setObjectName("headerCard")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(20, 16, 20, 16)
        header_layout.setSpacing(12)

        title_block = QVBoxLayout()
        title_block.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setSpacing(10)

        title_label = QLabel("Pengaturan Pengguna & Keamanan", header_frame)
        title_label.setObjectName("pageTitle")

        access_badge = QLabel("SUPERUSER ONLY", header_frame)
        access_badge.setObjectName("statusBadge")
        access_badge.setProperty("variant", "superuser")

        title_row.addWidget(title_label)
        title_row.addWidget(access_badge)
        title_row.addStretch(1)

        subtitle_label = QLabel(
            "Kelola akun pengguna aplikasi, kebijakan penguncian login, serta "
            "cadangan database terenkripsi.",
            header_frame,
        )
        subtitle_label.setObjectName("pageSubtitle")

        title_block.addLayout(title_row)
        title_block.addWidget(subtitle_label)

        self._backup_button.setObjectName("backupButton")
        self._backup_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._backup_button.setMinimumHeight(40)

        self._restore_button.setObjectName("secondaryButton")
        self._restore_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._restore_button.setMinimumHeight(40)

        header_layout.addLayout(title_block, 1)
        header_layout.addWidget(self._restore_button)
        header_layout.addWidget(self._backup_button)
        return header_frame

    def _build_stats_row(self) -> QHBoxLayout:
        """Membangun deretan kartu ringkasan statistik di bawah header.

        Returns:
            Objek QHBoxLayout berisi empat kartu statistik responsif.
        """
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(12)
        stats_layout.addWidget(self._total_users_card)
        stats_layout.addWidget(self._active_users_card)
        stats_layout.addWidget(self._superuser_card)
        stats_layout.addWidget(self._lockout_card)
        return stats_layout

    def _connect_signals(self) -> None:
        """Meneruskan seluruh sinyal dari panel anak ke sinyal tingkat halaman."""
        self._backup_button.clicked.connect(self._on_backup_clicked)
        self._restore_button.clicked.connect(self._on_restore_clicked)
        self._locked_view.unlock_requested.connect(self._on_reauth_requested)

        self._user_panel.add_user_requested.connect(self.add_user_requested)
        self._user_panel.edit_user_requested.connect(self.edit_user_requested)
        self._user_panel.reset_user_key_requested.connect(
            self.reset_user_key_requested
        )
        self._user_panel.toggle_user_status_requested.connect(
            self.toggle_user_status_requested
        )
        self._user_panel.delete_user_requested.connect(
            self.delete_user_requested
        )
        self._user_panel.refresh_users_requested.connect(
            self.refresh_users_requested
        )

        self._security_panel.save_security_settings_requested.connect(
            self.save_security_settings_requested
        )
        self._security_panel.reset_lockout_requested.connect(
            self.reset_lockout_requested
        )

        self._logs_panel.refresh_logs_requested.connect(
            self.refresh_logs_requested
        )
        self._logs_panel.clear_logs_requested.connect(self.clear_logs_requested)

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS gelap modern selaras dengan CustomTitleBar."""
        self.setStyleSheet(
            """
            QWidget#pengaturanUserPage {
                background-color: #181825;
                color: #CDD6F4;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }
            QFrame#headerCard,
            QFrame#surfaceCard,
            QFrame#lockedCard {
                background-color: #1E1E2E;
                border: 1px solid #313244;
                border-radius: 12px;
            }
            QFrame#statCard {
                background-color: #1E1E2E;
                border: 1px solid #313244;
                border-radius: 12px;
                border-left: 4px solid #89B4FA;
            }
            QFrame#statCard[accent="green"] {
                border-left-color: #A6E3A1;
            }
            QFrame#statCard[accent="mauve"] {
                border-left-color: #CBA6F7;
            }
            QFrame#statCard[accent="amber"] {
                border-left-color: #FAB387;
            }
            QLabel#pageTitle {
                color: #F5F7FF;
                font-size: 20px;
                font-weight: 700;
            }
            QLabel#pageSubtitle,
            QLabel#mutedMetaLabel,
            QLabel#statCardSubtitle,
            QLabel#lockedDescription {
                color: #9399B2;
                font-size: 12px;
            }
            QLabel#sectionTitle,
            QLabel#lockedTitle {
                color: #CDD6F4;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#statCardTitle {
                color: #A6ADC8;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.6px;
            }
            QLabel#statCardValue {
                color: #FFFFFF;
                font-size: 24px;
                font-weight: 700;
            }
            QLabel#fieldLabel {
                color: #BAC2DE;
                font-weight: 600;
            }
            QLabel#metricInlineValue {
                color: #F5F7FF;
                font-weight: 700;
            }
            QWidget#tableBadgeContainer {
                background: transparent;
            }
            QLabel#statusBadge {
                padding: 3px 10px;
                border-radius: 10px;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.4px;
            }
            QLabel#statusBadge[variant="superuser"] {
                background-color: rgba(203, 166, 247, 0.16);
                color: #CBA6F7;
                border: 1px solid rgba(203, 166, 247, 0.45);
            }
            QLabel#statusBadge[variant="admin"] {
                background-color: rgba(137, 180, 250, 0.16);
                color: #89B4FA;
                border: 1px solid rgba(137, 180, 250, 0.45);
            }
            QLabel#statusBadge[variant="kasir"] {
                background-color: rgba(148, 226, 213, 0.14);
                color: #94E2D5;
                border: 1px solid rgba(148, 226, 213, 0.40);
            }
            QLabel#statusBadge[variant="active"] {
                background-color: rgba(166, 227, 161, 0.16);
                color: #A6E3A1;
                border: 1px solid rgba(166, 227, 161, 0.45);
            }
            QLabel#statusBadge[variant="inactive"] {
                background-color: rgba(243, 139, 168, 0.16);
                color: #F38BA8;
                border: 1px solid rgba(243, 139, 168, 0.45);
            }
            QLineEdit#searchInput,
            QComboBox#filterCombo,
            QSpinBox#formSpinBox {
                background-color: #11111B;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 6px 12px;
            }
            QLineEdit#searchInput:focus,
            QComboBox#filterCombo:focus,
            QSpinBox#formSpinBox:focus {
                border: 1px solid #89B4FA;
            }
            QComboBox#filterCombo QAbstractItemView {
                background-color: #1E1E2E;
                color: #CDD6F4;
                border: 1px solid #45475A;
                selection-background-color: #313244;
                selection-color: #89B4FA;
                outline: none;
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
            QPushButton#backupButton {
                background-color: #10B981;
                color: #0B1410;
                border: none;
                border-radius: 8px;
                padding: 0px 18px;
                font-weight: 700;
            }
            QPushButton#backupButton:hover {
                background-color: #34D399;
            }
            QPushButton#backupButton:pressed {
                background-color: #059669;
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
            QPushButton#secondaryButton:pressed {
                background-color: #585B70;
            }
            QPushButton#warningButton {
                background-color: rgba(250, 179, 135, 0.16);
                color: #FAB387;
                border: 1px solid rgba(250, 179, 135, 0.45);
                border-radius: 8px;
                padding: 0px 14px;
                font-weight: 600;
            }
            QPushButton#warningButton:hover {
                background-color: rgba(250, 179, 135, 0.26);
            }
            QPushButton#dangerButton {
                background-color: rgba(243, 139, 168, 0.15);
                color: #F38BA8;
                border: 1px solid rgba(243, 139, 168, 0.45);
                border-radius: 8px;
                padding: 0px 14px;
                font-weight: 600;
            }
            QPushButton#dangerButton:hover {
                background-color: rgba(243, 139, 168, 0.26);
            }
            QPushButton:disabled {
                background-color: #242436;
                color: #6C7086;
                border: 1px solid #313244;
            }
            QTabWidget#mainTabs::pane {
                border: none;
                background: transparent;
            }
            QTabWidget#mainTabs QTabBar::tab {
                background-color: #1E1E2E;
                color: #9399B2;
                border: 1px solid #313244;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 9px 18px;
                margin-right: 6px;
                font-weight: 600;
            }
            QTabWidget#mainTabs QTabBar::tab:selected {
                background-color: #313244;
                color: #FFFFFF;
                border-color: #45475A;
            }
            QTabWidget#mainTabs QTabBar::tab:hover:!selected {
                color: #CDD6F4;
                background-color: #26263A;
            }
            QTableWidget#dataTable {
                background-color: #1E1E2E;
                alternate-background-color: #232336;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 12px;
                gridline-color: transparent;
                selection-background-color: rgba(137, 180, 250, 0.22);
                selection-color: #FFFFFF;
                outline: none;
            }
            QTableWidget#dataTable::item {
                padding: 6px 10px;
                border-bottom: 1px solid #2A2A3E;
            }
            QTableWidget#dataTable QHeaderView::section {
                background-color: #181825;
                color: #A6ADC8;
                border: none;
                border-bottom: 1px solid #313244;
                padding: 10px 10px;
                font-weight: 700;
                font-size: 12px;
            }
            """
        )

    def set_superuser_access(
        self,
        is_authorized: bool,
        reason: str | None = None,
    ) -> None:
        """Mengunci atau membuka akses halaman sesuai otorisasi Super User.

        Args:
            is_authorized: True untuk menampilkan konten penuh, False untuk
                menampilkan layar terkunci khusus Super User.
            reason: Pesan penjelasan opsional saat halaman dalam keadaan terkunci.
        """
        if reason is not None:
            self._locked_view.set_reason(reason)
        self._root_stack.setCurrentWidget(
            self._content_container if is_authorized else self._locked_view
        )

    def set_users_data(self, users: list[UserRecord]) -> None:
        """Memperbarui tabel pengguna dan kartu statistik ringkasan pengguna.

        Args:
            users: Daftar data pengguna hasil kueri backend.
        """
        self._user_panel.set_users(users)
        total_count = len(users)
        active_count = sum(1 for user in users if user.is_active)
        superuser_count = sum(
            1 for user in users if user.role.strip().upper() == "SUPERUSER"
        )
        inactive_count = total_count - active_count

        self._total_users_card.set_metric(
            str(total_count),
            f"{inactive_count} akun nonaktif",
        )
        self._active_users_card.set_metric(
            str(active_count),
            "Akun diizinkan login",
        )
        self._superuser_card.set_metric(
            str(superuser_count),
            "Pemegang kendali penuh",
        )

    def set_security_settings(self, settings: SecuritySettingsRecord) -> None:
        """Memperbarui tampilan formulir kebijakan keamanan dari backend.

        Args:
            settings: Objek SecuritySettingsRecord dari tabel settings.
        """
        self._security_panel.set_security_settings(settings)

    def set_lockout_status(self, status: LockoutStatusRecord) -> None:
        """Memperbarui status penguncian global pada panel keamanan dan kartu atas.

        Args:
            status: Objek LockoutStatusRecord dari tabel system_lockout.
        """
        self._security_panel.set_lockout_status(status)
        now_epoch = int(datetime.now().timestamp())
        is_locked = status.locked_until > now_epoch
        self._lockout_card.set_metric(
            "TERKUNCI" if is_locked else "AMAN",
            f"{status.failed_attempts} kegagalan beruntun",
        )

    def set_login_logs(self, logs: list[LoginLogRecord]) -> None:
        """Memperbarui tabel riwayat login pada tab Riwayat Login.

        Args:
            logs: Daftar objek LoginLogRecord dari tabel login_logs.
        """
        self._logs_panel.set_login_logs(logs)

    def set_backup_busy(self, is_busy: bool) -> None:
        """Menonaktifkan tombol backup dan restore saat proses sedang berjalan.

        Args:
            is_busy: True ketika operasi backup atau restore sedang berlangsung.
        """
        self._backup_button.setEnabled(not is_busy)
        self._restore_button.setEnabled(not is_busy)
        self._backup_button.setText(
            "Memproses Backup..." if is_busy else "Backup Database"
        )

    def get_selected_user(self) -> UserRecord | None:
        """Mengambil data pengguna yang sedang dipilih pada tabel CRUD.

        Returns:
            Objek UserRecord terpilih atau None jika belum ada pilihan.
        """
        return self._user_panel.get_selected_user()

    def _on_backup_clicked(self) -> None:
        """Memancarkan sinyal permintaan backup database terenkripsi."""
        self.backup_database_requested.emit()

    def _on_restore_clicked(self) -> None:
        """Memancarkan sinyal permintaan restore database terenkripsi."""
        self.restore_database_requested.emit()

    def _on_reauth_requested(self) -> None:
        """Memancarkan sinyal permintaan verifikasi ulang Super User."""
        self.superuser_reauth_requested.emit()


def _load_preview_sample_data(page: PengaturanUserPage) -> None:
    """Mengisi data contoh semata-mata untuk pratinjau visual mandiri.

    Args:
        page: Instance PengaturanUserPage yang akan ditampilkan.
    """
    now_epoch = int(datetime.now().timestamp())
    page.set_users_data(
        [
            UserRecord(
                user_id=1,
                name="Owner Barokah",
                role="SUPERUSER",
                is_active=True,
                created_at="2026-11-29 08:00:00",
                updated_at="2026-11-29 08:00:00",
            ),
            UserRecord(
                user_id=2,
                name="Kasir Shift Pagi",
                role="KASIR",
                is_active=True,
                created_at="2026-11-29 09:15:00",
                updated_at="2026-11-29 09:15:00",
            ),
            UserRecord(
                user_id=3,
                name="Admin Stok",
                role="ADMIN",
                is_active=False,
                created_at="2026-11-28 14:30:00",
                updated_at="2026-11-29 10:05:00",
            ),
        ]
    )
    page.set_security_settings(
        SecuritySettingsRecord(
            max_failed_attempts=3,
            base_lockout_seconds=60,
        )
    )
    page.set_lockout_status(
        LockoutStatusRecord(
            failed_attempts=0,
            lock_count=0,
            locked_until=0,
            last_failed_at=now_epoch - 3600,
        )
    )
    page.set_login_logs(
        [
            LoginLogRecord(
                log_id=12,
                user_id=1,
                user_name="Owner Barokah",
                status="SUCCESS",
                created_at=now_epoch - 120,
            ),
            LoginLogRecord(
                log_id=11,
                user_id=None,
                user_name="Tidak Dikenal",
                status="FAILED",
                created_at=now_epoch - 3600,
            ),
        ]
    )