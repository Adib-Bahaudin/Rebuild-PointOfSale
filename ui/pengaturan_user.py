"""Modul antarmuka frontend pengaturan pengguna, keamanan, dan backup database.

Modul ini menyediakan halaman manajemen pengguna (CRUD), konfigurasi keamanan
sistem, pemantauan status penguncian, riwayat login, serta pemicu backup dan
restore database berbasis PySide6 dengan tema gelap neon-gradien, ikon SVG
vektor, dan kontrol bergaya kustom. Seluruh aksi dipancarkan melalui Signal
agar terpisah penuh dari lapisan backend maupun dialog.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPaintEvent,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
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

from config import get_asset_path
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap


SVG_HEADER_SETTINGS = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/>'
    '<circle cx="12" cy="11" r="3"/>'
    '<path d="M12 14v3"/>'
    "</svg>"
)

SVG_LIVE_PULSE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
    '<circle cx="8" cy="8" r="6" fill="{color}" fill-opacity="0.28"/>'
    '<circle cx="8" cy="8" r="3" fill="{color}"/>'
    "</svg>"
)

SVG_USERS_GROUP = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
    '<circle cx="9" cy="7" r="4"/>'
    '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
    '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    "</svg>"
)

SVG_USER_CHECK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
    '<circle cx="9" cy="7" r="4"/>'
    '<polyline points="16 11 18 13 22 9"/>'
    "</svg>"
)

SVG_CROWN_SHIELD = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>'
    "</svg>"
)

SVG_SHIELD_LOCK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>'
    '<path d="M7 11V7a5 5 0 0 1 10 0v4"/>'
    "</svg>"
)

SVG_LOCKED_EMBLEM = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">'
    '<defs>'
    '<linearGradient id="lockGrad" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#A855F7"/>'
    '<stop offset="50%" stop-color="#EC4899"/>'
    '<stop offset="100%" stop-color="#F59E0B"/>'
    '</linearGradient>'
    '</defs>'
    '<rect x="6" y="6" width="52" height="52" rx="16" fill="#0B1325" stroke="url(#lockGrad)" stroke-width="2.2"/>'
    '<rect x="20" y="29" width="24" height="18" rx="4" fill="url(#lockGrad)" fill-opacity="0.18" stroke="url(#lockGrad)" stroke-width="2"/>'
    '<path d="M24 29v-5a8 8 0 0 1 16 0v5" stroke="url(#lockGrad)" stroke-width="2.2" stroke-linecap="round"/>'
    '<circle cx="32" cy="38" r="2.5" fill="#F472B6"/>'
    "</svg>"
)

SVG_BACKUP_DB = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<ellipse cx="12" cy="5" rx="9" ry="3"/>'
    '<path d="M3 5v14a9 3 0 0 0 18 0V5"/>'
    '<path d="M3 12a9 3 0 0 0 18 0"/>'
    "</svg>"
)

SVG_RESTORE_DB = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/>'
    '<path d="M3 3v5h5"/>'
    '<path d="M12 7v5l3 2"/>'
    "</svg>"
)

SVG_SEARCH = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<circle cx="11" cy="11" r="8"/>'
    '<line x1="21" y1="21" x2="16.65" y2="16.65"/>'
    "</svg>"
)

SVG_USER_PLUS = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
    '<circle cx="8.5" cy="7" r="4"/>'
    '<line x1="20" y1="8" x2="20" y2="14"/>'
    '<line x1="23" y1="11" x2="17" y2="11"/>'
    "</svg>"
)

SVG_EDIT_PEN = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M12 20h9"/>'
    '<path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4Z"/>'
    "</svg>"
)

SVG_KEY_RESET = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<circle cx="7.5" cy="15.5" r="4.5"/>'
    '<path d="m21 2-9.6 9.6"/>'
    '<path d="m15.5 7.5 3 3L22 7l-3-3"/>'
    "</svg>"
)

SVG_POWER_TOGGLE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/>'
    '<line x1="12" y1="2" x2="12" y2="12"/>'
    "</svg>"
)

SVG_TRASH = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="3 6 5 6 21 6"/>'
    '<path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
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

SVG_SAVE_CHECK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/>'
    '<polyline points="17 21 17 13 7 13 7 21"/>'
    '<polyline points="7 3 7 8 15 8"/>'
    "</svg>"
)

SVG_UNLOCK_RESET = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>'
    '<path d="M7 11V7a5 5 0 0 1 9.9-1"/>'
    "</svg>"
)

SVG_POLICY_SLIDERS = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<line x1="4" y1="21" x2="4" y2="14"/>'
    '<line x1="4" y1="10" x2="4" y2="3"/>'
    '<line x1="12" y1="21" x2="12" y2="12"/>'
    '<line x1="12" y1="8" x2="12" y2="3"/>'
    '<line x1="20" y1="21" x2="20" y2="16"/>'
    '<line x1="20" y1="12" x2="20" y2="3"/>'
    '<line x1="1" y1="14" x2="7" y2="14"/>'
    '<line x1="9" y1="8" x2="15" y2="8"/>'
    '<line x1="17" y1="16" x2="23" y2="16"/>'
    "</svg>"
)

SVG_ACTIVITY_PULSE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>'
    "</svg>"
)

SVG_AUDIT_LOGS = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/>'
    '<polyline points="14 2 14 8 20 8"/>'
    '<line x1="16" y1="13" x2="8" y2="13"/>'
    '<line x1="16" y1="17" x2="8" y2="17"/>'
    "</svg>"
)


_STAT_ACCENT_GRADIENTS: dict[str, tuple[str, str, str]] = {
    "blue": ("#06B6D4", "#3B82F6", "rgba(6, 182, 212, 0.16)"),
    "green": ("#10B981", "#00F5D4", "rgba(16, 185, 129, 0.16)"),
    "mauve": ("#A855F7", "#EC4899", "rgba(168, 85, 247, 0.16)"),
    "amber": ("#F59E0B", "#F97316", "rgba(245, 158, 11, 0.16)"),
}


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
    """Kartu ringkasan statistik bergaya neon-gradien dengan ikon SVG vektor."""

    def __init__(
        self,
        title: str,
        initial_value: str,
        subtitle: str,
        accent_variant: str,
        parent: QWidget | None = None,
        icon_svg: str = SVG_USERS_GROUP,
    ) -> None:
        """Menginisialisasi instance StatCardWidget.

        Args:
            title: Judul metrik singkat.
            initial_value: Nilai awal yang ditampilkan dengan huruf besar.
            subtitle: Keterangan tambahan di bawah nilai utama.
            accent_variant: Varian warna aksen tepi kartu.
            parent: Widget induk opsional.
            icon_svg: Markup SVG untuk lencana ikon kartu.
        """
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setProperty("accent", accent_variant)
        self._accent_variant = accent_variant
        self._icon_svg = icon_svg
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self._title_label = QLabel(title, self)
        self._value_label = QLabel(initial_value, self)
        self._subtitle_label = QLabel(subtitle, self)
        self._icon_badge = QLabel(self)
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Menyusun tata letak kartu statistik dengan garis aksen dan ikon SVG."""
        start_hex, end_hex, badge_bg = _STAT_ACCENT_GRADIENTS.get(
            self._accent_variant,
            ("#06B6D4", "#3B82F6", "rgba(6, 182, 212, 0.16)"),
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 14)
        root.setSpacing(10)

        top_bar = QFrame(self)
        top_bar.setFixedHeight(3)
        top_bar.setStyleSheet(
            f"""
            QFrame {{
                border: none;
                border-radius: 1px;
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {start_hex},
                    stop:1 {end_hex}
                );
            }}
            """
        )

        body_row = QHBoxLayout()
        body_row.setContentsMargins(0, 0, 0, 0)
        body_row.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(3)

        self._title_label.setObjectName("statCardTitle")
        self._value_label.setObjectName("statCardValue")
        self._subtitle_label.setObjectName("statCardSubtitle")

        text_col.addWidget(self._title_label)
        text_col.addWidget(self._value_label)
        text_col.addWidget(self._subtitle_label)

        self._icon_badge.setFixedSize(QSize(40, 40))
        self._icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_badge.setPixmap(
            render_svg_pixmap(self._icon_svg.replace("{color}", start_hex), size=20)
        )
        self._icon_badge.setStyleSheet(
            f"""
            QLabel {{
                background-color: {badge_bg};
                border: 1px solid {start_hex};
                border-radius: 11px;
            }}
            """
        )

        body_row.addLayout(text_col, 1)
        body_row.addWidget(self._icon_badge, 0, Qt.AlignmentFlag.AlignTop)

        root.addWidget(top_bar)
        root.addLayout(body_row)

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
        """Menyusun kartu informasi akses terkunci bergaya neon-elevated di tengah area halaman."""
        outer_layout = QVBoxLayout(self)
        outer_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer_layout.setContentsMargins(24, 24, 24, 24)

        card = QFrame(self)
        card.setObjectName("lockedCard")
        card.setMaximumWidth(480)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(42)
        shadow.setOffset(0, 12)
        shadow.setColor(QColor(168, 85, 247, 45))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 28, 32, 32)
        card_layout.setSpacing(14)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        accent_bar = QFrame(card)
        accent_bar.setFixedHeight(3)
        accent_bar.setStyleSheet(
            """
            QFrame {
                border: none;
                border-radius: 1px;
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #A855F7,
                    stop:0.5 #EC4899,
                    stop:1 #F59E0B
                );
            }
            """
        )

        emblem = QLabel(card)
        emblem.setFixedSize(QSize(64, 64))
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem.setPixmap(render_svg_pixmap(SVG_LOCKED_EMBLEM, size=64))
        emblem.setStyleSheet("background: transparent; border: none;")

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

        unlock_button = QPushButton("  Verifikasi Akses Super User", card)
        unlock_button.setObjectName("primaryButton")
        unlock_button.setCursor(Qt.CursorShape.PointingHandCursor)
        unlock_button.setMinimumHeight(44)
        unlock_button.setIcon(
            build_svg_icon(SVG_UNLOCK_RESET, color="#FFFFFF", size=17)
        )
        unlock_button.setIconSize(QSize(17, 17))
        unlock_button.clicked.connect(self._emit_unlock_request)

        card_layout.addWidget(accent_bar)
        card_layout.addSpacing(4)
        card_layout.addWidget(emblem, 0, Qt.AlignmentFlag.AlignCenter)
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

        self._add_button = QPushButton("  Tambah User", self)
        self._edit_button = QPushButton("  Edit User", self)
        self._reset_key_button = QPushButton("  Ubah Kunci", self)
        self._toggle_status_button = QPushButton("  Nonaktifkan", self)
        self._delete_button = QPushButton("  Hapus User", self)
        self._refresh_button = QPushButton("  Muat Ulang", self)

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
        self._search_input.setMinimumHeight(38)
        self._search_input.addAction(
            build_svg_icon(SVG_SEARCH, color="#38BDF8", size=16),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        self._role_filter.setObjectName("filterCombo")
        self._role_filter.setMinimumHeight(38)
        self._role_filter.setMinimumWidth(155)
        self._role_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        self._role_filter.addItem("Semua Peran", "ALL")
        self._role_filter.addItem("SUPERUSER", "SUPERUSER")
        self._role_filter.addItem("ADMIN", "ADMIN")
        self._role_filter.addItem("KASIR", "KASIR")

        self._status_filter.setObjectName("filterCombo")
        self._status_filter.setMinimumHeight(38)
        self._status_filter.setMinimumWidth(150)
        self._status_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        self._status_filter.addItem("Semua Status", "ALL")
        self._status_filter.addItem("Aktif", "ACTIVE")
        self._status_filter.addItem("Nonaktif", "INACTIVE")

        self._refresh_button.setObjectName("secondaryButton")
        self._refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_button.setMinimumHeight(38)
        self._refresh_button.setIcon(
            build_svg_icon(SVG_REFRESH, color="#38BDF8", size=15)
        )
        self._refresh_button.setIconSize(QSize(15, 15))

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
        self._add_button.setIcon(
            build_svg_icon(SVG_USER_PLUS, color="#FFFFFF", size=16)
        )
        self._edit_button.setObjectName("secondaryButton")
        self._edit_button.setIcon(
            build_svg_icon(SVG_EDIT_PEN, color="#7DD3FC", size=15)
        )
        self._reset_key_button.setObjectName("warningButton")
        self._reset_key_button.setIcon(
            build_svg_icon(SVG_KEY_RESET, color="#FBBF24", size=15)
        )
        self._toggle_status_button.setObjectName("secondaryButton")
        self._toggle_status_button.setIcon(
            build_svg_icon(SVG_POWER_TOGGLE, color="#34D399", size=15)
        )
        self._delete_button.setObjectName("dangerButton")
        self._delete_button.setIcon(
            build_svg_icon(SVG_TRASH, color="#FB7185", size=15)
        )

        for button in (
            self._add_button,
            self._edit_button,
            self._reset_key_button,
            self._toggle_status_button,
            self._delete_button,
        ):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(36)
            button.setIconSize(QSize(15, 15))

        self._count_label.setObjectName("countPillLabel")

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
            vertical_header.setDefaultSectionSize(46)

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
                "  Nonaktifkan" if selected.is_active else "  Aktifkan"
            )
        else:
            self._toggle_status_button.setText("  Nonaktifkan")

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
        self._save_settings_button = QPushButton("  Simpan Kebijakan Keamanan", self)

        self._lock_state_badge = QLabel("AMAN", self)
        self._failed_attempts_value = QLabel("0", self)
        self._lock_count_value = QLabel("0", self)
        self._locked_until_value = QLabel("-", self)
        self._last_failed_value = QLabel("-", self)
        self._reset_lockout_button = QPushButton("  Reset Penguncian Sistem", self)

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
        policy_layout.setContentsMargins(20, 16, 20, 20)
        policy_layout.setSpacing(14)

        policy_accent = QFrame(policy_card)
        policy_accent.setFixedHeight(3)
        policy_accent.setStyleSheet(
            """
            QFrame {
                border: none;
                border-radius: 1px;
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4,
                    stop:1 #3B82F6
                );
            }
            """
        )

        policy_header = QHBoxLayout()
        policy_header.setSpacing(10)
        policy_icon = QLabel(policy_card)
        policy_icon.setFixedSize(QSize(34, 34))
        policy_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        policy_icon.setPixmap(
            render_svg_pixmap(SVG_POLICY_SLIDERS.replace("{color}", "#38BDF8"), size=18)
        )
        policy_icon.setStyleSheet(
            """
            QLabel {
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.35);
                border-radius: 9px;
            }
            """
        )

        policy_title = QLabel("Kebijakan Penguncian Login", policy_card)
        policy_title.setObjectName("sectionTitle")
        policy_header.addWidget(policy_icon)
        policy_header.addWidget(policy_title, 1)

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
        self._max_attempts_spin.setMinimumHeight(40)

        lockout_label = QLabel("Durasi Lockout Dasar", policy_card)
        lockout_label.setObjectName("fieldLabel")
        self._base_lockout_spin.setObjectName("formSpinBox")
        self._base_lockout_spin.setRange(10, 3600)
        self._base_lockout_spin.setSingleStep(10)
        self._base_lockout_spin.setValue(60)
        self._base_lockout_spin.setSuffix(" detik")
        self._base_lockout_spin.setMinimumHeight(40)

        form_grid.addWidget(attempts_label, 0, 0)
        form_grid.addWidget(self._max_attempts_spin, 0, 1)
        form_grid.addWidget(lockout_label, 1, 0)
        form_grid.addWidget(self._base_lockout_spin, 1, 1)

        self._save_settings_button.setObjectName("primaryButton")
        self._save_settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._save_settings_button.setMinimumHeight(40)
        self._save_settings_button.setIcon(
            build_svg_icon(SVG_SAVE_CHECK, color="#FFFFFF", size=16)
        )
        self._save_settings_button.setIconSize(QSize(16, 16))

        policy_layout.addWidget(policy_accent)
        policy_layout.addLayout(policy_header)
        policy_layout.addWidget(policy_desc)
        policy_layout.addLayout(form_grid)
        policy_layout.addStretch(1)
        policy_layout.addWidget(self._save_settings_button)

        lockout_card = QFrame(self)
        lockout_card.setObjectName("surfaceCard")
        lockout_layout = QVBoxLayout(lockout_card)
        lockout_layout.setContentsMargins(20, 16, 20, 20)
        lockout_layout.setSpacing(14)

        lockout_accent = QFrame(lockout_card)
        lockout_accent.setFixedHeight(3)
        lockout_accent.setStyleSheet(
            """
            QFrame {
                border: none;
                border-radius: 1px;
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #F59E0B,
                    stop:1 #EC4899
                );
            }
            """
        )

        lockout_header = QHBoxLayout()
        lockout_header.setSpacing(10)
        lockout_icon = QLabel(lockout_card)
        lockout_icon.setFixedSize(QSize(34, 34))
        lockout_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lockout_icon.setPixmap(
            render_svg_pixmap(SVG_ACTIVITY_PULSE.replace("{color}", "#F59E0B"), size=18)
        )
        lockout_icon.setStyleSheet(
            """
            QLabel {
                background-color: rgba(245, 158, 11, 0.14);
                border: 1px solid rgba(245, 158, 11, 0.35);
                border-radius: 9px;
            }
            """
        )

        lockout_title = QLabel("Status Penguncian Global", lockout_card)
        lockout_title.setObjectName("sectionTitle")
        self._lock_state_badge.setObjectName("statusBadge")
        self._lock_state_badge.setProperty("variant", "active")
        lockout_header.addWidget(lockout_icon)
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

        info_container = QFrame(lockout_card)
        info_container.setObjectName("innerMetricBox")
        info_grid = QGridLayout(info_container)
        info_grid.setContentsMargins(14, 12, 14, 12)
        info_grid.setHorizontalSpacing(14)
        info_grid.setVerticalSpacing(10)

        rows: list[tuple[str, QLabel]] = [
            ("Kegagalan Saat Ini", self._failed_attempts_value),
            ("Total Eskalasi Kunci", self._lock_count_value),
            ("Terkunci Hingga", self._locked_until_value),
            ("Kegagalan Terakhir", self._last_failed_value),
        ]
        for idx, (label_text, value_widget) in enumerate(rows):
            key_label = QLabel(label_text, info_container)
            key_label.setObjectName("fieldLabel")
            value_widget.setObjectName("metricInlineValue")
            value_widget.setAlignment(Qt.AlignmentFlag.AlignRight)
            info_grid.addWidget(key_label, idx, 0)
            info_grid.addWidget(value_widget, idx, 1)

        self._reset_lockout_button.setObjectName("warningButton")
        self._reset_lockout_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_lockout_button.setMinimumHeight(40)
        self._reset_lockout_button.setIcon(
            build_svg_icon(SVG_UNLOCK_RESET, color="#FBBF24", size=16)
        )
        self._reset_lockout_button.setIconSize(QSize(16, 16))

        lockout_layout.addWidget(lockout_accent)
        lockout_layout.addLayout(lockout_header)
        lockout_layout.addWidget(lockout_desc)
        lockout_layout.addWidget(info_container)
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
        self._refresh_button = QPushButton("  Muat Ulang Log", self)
        self._clear_button = QPushButton("  Bersihkan Log", self)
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
        self._status_filter.setMinimumHeight(38)
        self._status_filter.setMinimumWidth(165)
        self._status_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        self._status_filter.addItem("Semua Status", "ALL")
        self._status_filter.addItem("SUCCESS", "SUCCESS")
        self._status_filter.addItem("FAILED", "FAILED")

        self._count_label.setObjectName("countPillLabel")

        self._refresh_button.setObjectName("secondaryButton")
        self._refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_button.setMinimumHeight(38)
        self._refresh_button.setIcon(
            build_svg_icon(SVG_REFRESH, color="#38BDF8", size=15)
        )
        self._refresh_button.setIconSize(QSize(15, 15))

        self._clear_button.setObjectName("dangerButton")
        self._clear_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_button.setMinimumHeight(38)
        self._clear_button.setIcon(
            build_svg_icon(SVG_TRASH, color="#FB7185", size=15)
        )
        self._clear_button.setIconSize(QSize(15, 15))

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
            vertical_header.setDefaultSectionSize(44)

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

        self._backup_button = QPushButton("  Backup Database", self)
        self._restore_button = QPushButton("  Restore Database", self)

        self._total_users_card = StatCardWidget(
            "TOTAL PENGGUNA",
            "0",
            "Seluruh akun terdaftar",
            "blue",
            self,
            icon_svg=SVG_USERS_GROUP,
        )
        self._active_users_card = StatCardWidget(
            "PENGGUNA AKTIF",
            "0",
            "Akun diizinkan login",
            "green",
            self,
            icon_svg=SVG_USER_CHECK,
        )
        self._superuser_card = StatCardWidget(
            "SUPER USER",
            "0",
            "Pemegang kendali penuh",
            "mauve",
            self,
            icon_svg=SVG_CROWN_SHIELD,
        )
        self._lockout_card = StatCardWidget(
            "STATUS KEAMANAN",
            "AMAN",
            "0 kegagalan aktif",
            "amber",
            self,
            icon_svg=SVG_SHIELD_LOCK,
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
        content_layout.setContentsMargins(22, 18, 22, 18)
        content_layout.setSpacing(14)

        header_frame = self._build_header_bar()
        stats_layout = self._build_stats_row()

        self._tabs.setObjectName("mainTabs")
        self._tabs.setIconSize(QSize(16, 16))
        self._tabs.addTab(
            self._user_panel,
            build_svg_icon(SVG_USERS_GROUP, color="#38BDF8", size=16),
            "Manajemen Pengguna",
        )
        self._tabs.addTab(
            self._security_panel,
            build_svg_icon(SVG_SHIELD_LOCK, color="#A855F7", size=16),
            "Keamanan & Penguncian",
        )
        self._tabs.addTab(
            self._logs_panel,
            build_svg_icon(SVG_AUDIT_LOGS, color="#10B981", size=16),
            "Riwayat Login",
        )

        content_layout.addWidget(header_frame)
        content_layout.addLayout(stats_layout)
        content_layout.addWidget(self._tabs, 1)

        self._root_stack.addWidget(self._locked_view)
        self._root_stack.addWidget(self._content_container)
        outer_layout.addWidget(self._root_stack)

    def _build_header_bar(self) -> QFrame:
        """Membangun area header halaman lengkap dengan lencana SVG dan tombol Backup/Restore.

        Returns:
            Widget QFrame header yang berisi judul, ikon SVG, lencana Super User, dan tombol aksi.
        """
        header_frame = QFrame(self._content_container)
        header_frame.setObjectName("headerCard")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(20, 16, 20, 16)
        header_layout.setSpacing(14)

        header_emblem = QLabel(header_frame)
        header_emblem.setFixedSize(QSize(46, 46))
        header_emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_emblem.setPixmap(
            render_svg_pixmap(SVG_HEADER_SETTINGS.replace("{color}", "#FFFFFF"), size=24)
        )
        header_emblem.setStyleSheet(
            """
            QLabel {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #06B6D4,
                    stop:0.5 #3B82F6,
                    stop:1 #A855F7
                );
                border: 1px solid rgba(186, 230, 253, 0.4);
                border-radius: 13px;
            }
            """
        )

        title_block = QVBoxLayout()
        title_block.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setSpacing(10)

        title_label = QLabel("Pengaturan Pengguna & Keamanan", header_frame)
        title_label.setObjectName("pageTitle")

        badge_pill = QFrame(header_frame)
        badge_pill.setObjectName("liveSuperBadge")
        badge_pill_layout = QHBoxLayout(badge_pill)
        badge_pill_layout.setContentsMargins(10, 3, 10, 3)
        badge_pill_layout.setSpacing(6)

        pulse_dot = QLabel(badge_pill)
        pulse_dot.setFixedSize(QSize(10, 10))
        pulse_dot.setPixmap(
            render_svg_pixmap(SVG_LIVE_PULSE.replace("{color}", "#C084FC"), size=10)
        )
        pulse_dot.setStyleSheet("background: transparent; border: none;")

        access_badge = QLabel("SUPERUSER ONLY", badge_pill)
        access_badge.setStyleSheet(
            """
            QLabel {
                color: #E9D5FF;
                font-size: 10.5px;
                font-weight: 700;
                letter-spacing: 0.7px;
                background: transparent;
                border: none;
            }
            """
        )
        badge_pill_layout.addWidget(pulse_dot)
        badge_pill_layout.addWidget(access_badge)

        title_row.addWidget(title_label)
        title_row.addWidget(badge_pill)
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
        self._backup_button.setIcon(
            build_svg_icon(SVG_BACKUP_DB, color="#FFFFFF", size=16)
        )
        self._backup_button.setIconSize(QSize(16, 16))

        self._restore_button.setObjectName("secondaryButton")
        self._restore_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._restore_button.setMinimumHeight(40)
        self._restore_button.setIcon(
            build_svg_icon(SVG_RESTORE_DB, color="#38BDF8", size=16)
        )
        self._restore_button.setIconSize(QSize(16, 16))

        header_layout.addWidget(header_emblem)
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

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar pendaran gradien neon halus pada latar belakang halaman."""
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())

        cyan_glow = QRadialGradient(
            QPointF(rect.width() * 0.14, rect.height() * 0.12),
            max(rect.width(), rect.height()) * 0.45,
        )
        cyan_glow.setColorAt(0.0, QColor(6, 182, 212, 24))
        cyan_glow.setColorAt(1.0, QColor(6, 182, 212, 0))
        painter.fillRect(rect, QBrush(cyan_glow))

        purple_glow = QRadialGradient(
            QPointF(rect.width() * 0.88, rect.height() * 0.88),
            max(rect.width(), rect.height()) * 0.48,
        )
        purple_glow.setColorAt(0.0, QColor(168, 85, 247, 22))
        purple_glow.setColorAt(1.0, QColor(168, 85, 247, 0))
        painter.fillRect(rect, QBrush(purple_glow))
        painter.end()

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS gelap modern bertema neon-gradien."""
        down_icon_path = get_asset_path("icons/icon_down.svg").as_posix()
        self.setStyleSheet(
            f"""
            QWidget#pengaturanUserPage {{
                background-color: #080E1D;
                color: #F1F5F9;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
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
            QFrame#lockedCard {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0F172A,
                    stop:1 #151C36
                );
                border: 1px solid rgba(168, 85, 247, 0.35);
                border-radius: 18px;
            }}
            QFrame#statCard {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0F172A,
                    stop:1 #111D35
                );
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 14px;
            }}
            QFrame#innerMetricBox {{
                background-color: #091020;
                border: 1px solid #1E293B;
                border-radius: 11px;
            }}
            QFrame#liveSuperBadge {{
                background-color: rgba(168, 85, 247, 0.16);
                border: 1px solid rgba(192, 132, 252, 0.42);
                border-radius: 11px;
            }}
            QLabel#pageTitle {{
                color: #F8FAFC;
                font-size: 20px;
                font-weight: 800;
                letter-spacing: 0.2px;
                background: transparent;
            }}
            QLabel#pageSubtitle,
            QLabel#mutedMetaLabel,
            QLabel#statCardSubtitle,
            QLabel#lockedDescription {{
                color: #94A3B8;
                font-size: 12px;
                background: transparent;
            }}
            QLabel#countPillLabel {{
                background-color: rgba(56, 189, 248, 0.10);
                color: #7DD3FC;
                border: 1px solid rgba(56, 189, 248, 0.24);
                border-radius: 10px;
                padding: 4px 12px;
                font-size: 11.5px;
                font-weight: 600;
            }}
            QLabel#sectionTitle,
            QLabel#lockedTitle {{
                color: #F1F5F9;
                font-size: 15.5px;
                font-weight: 700;
                background: transparent;
            }}
            QLabel#statCardTitle {{
                color: #94A3B8;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.7px;
                background: transparent;
            }}
            QLabel#statCardValue {{
                color: #FFFFFF;
                font-size: 24px;
                font-weight: 800;
                background: transparent;
            }}
            QLabel#fieldLabel {{
                color: #CBD5E1;
                font-weight: 600;
                background: transparent;
            }}
            QLabel#metricInlineValue {{
                color: #38BDF8;
                font-weight: 700;
                background: transparent;
            }}
            QWidget#tableBadgeContainer {{
                background: transparent;
            }}
            QLabel#statusBadge {{
                padding: 3px 10px;
                border-radius: 10px;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.4px;
            }}
            QLabel#statusBadge[variant="superuser"] {{
                background-color: rgba(168, 85, 247, 0.18);
                color: #E879F9;
                border: 1px solid rgba(217, 70, 239, 0.48);
            }}
            QLabel#statusBadge[variant="admin"] {{
                background-color: rgba(56, 189, 248, 0.18);
                color: #38BDF8;
                border: 1px solid rgba(56, 189, 248, 0.48);
            }}
            QLabel#statusBadge[variant="kasir"] {{
                background-color: rgba(20, 184, 166, 0.16);
                color: #2DD4BF;
                border: 1px solid rgba(45, 212, 191, 0.42);
            }}
            QLabel#statusBadge[variant="active"] {{
                background-color: rgba(16, 185, 129, 0.18);
                color: #34D399;
                border: 1px solid rgba(52, 211, 153, 0.48);
            }}
            QLabel#statusBadge[variant="inactive"] {{
                background-color: rgba(244, 63, 94, 0.18);
                color: #FB7185;
                border: 1px solid rgba(251, 113, 133, 0.48);
            }}
            QLineEdit#searchInput,
            QComboBox#filterCombo,
            QSpinBox#formSpinBox {{
                background-color: #091020;
                color: #F1F5F9;
                border: 1.5px solid #1E293B;
                border-radius: 10px;
                padding: 6px 12px;
                font-weight: 500;
            }}
            QLineEdit#searchInput:hover,
            QComboBox#filterCombo:hover,
            QSpinBox#formSpinBox:hover {{
                border: 1.5px solid #334155;
                background-color: #0C1528;
            }}
            QLineEdit#searchInput:focus,
            QComboBox#filterCombo:focus,
            QSpinBox#formSpinBox:focus {{
                border: 1.5px solid #38BDF8;
                background-color: #0D172C;
            }}
            QComboBox#filterCombo::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 28px;
                border: none;
                border-left: 1px solid rgba(148, 163, 184, 0.16);
                border-top-right-radius: 9px;
                border-bottom-right-radius: 9px;
                background-color: rgba(56, 189, 248, 0.08);
            }}
            QComboBox#filterCombo::down-arrow {{
                image: url({down_icon_path});
                width: 12px;
                height: 12px;
            }}
            QComboBox#filterCombo QAbstractItemView {{
                background-color: #0F172A;
                color: #F1F5F9;
                border: 1px solid rgba(56, 189, 248, 0.35);
                border-radius: 8px;
                padding: 4px;
                selection-background-color: rgba(56, 189, 248, 0.22);
                selection-color: #38BDF8;
                outline: none;
            }}
            QSpinBox#formSpinBox {{
                padding-right: 28px;
            }}
            QSpinBox#formSpinBox::up-button,
            QSpinBox#formSpinBox::down-button {{
                subcontrol-origin: border;
                width: 24px;
                border-left: 1px solid #1E293B;
                background-color: rgba(56, 189, 248, 0.08);
            }}
            QSpinBox#formSpinBox::up-button {{
                subcontrol-position: top right;
                border-top-right-radius: 9px;
                border-bottom: 1px solid #1E293B;
            }}
            QSpinBox#formSpinBox::down-button {{
                subcontrol-position: bottom right;
                border-bottom-right-radius: 9px;
            }}
            QSpinBox#formSpinBox::up-button:hover,
            QSpinBox#formSpinBox::down-button:hover {{
                background-color: rgba(56, 189, 248, 0.22);
            }}
            QSpinBox#formSpinBox::up-arrow {{
                width: 0px;
                height: 0px;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-bottom: 5px solid #38BDF8;
            }}
            QSpinBox#formSpinBox::down-arrow {{
                width: 0px;
                height: 0px;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid #38BDF8;
            }}
            QPushButton#primaryButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4,
                    stop:0.55 #3B82F6,
                    stop:1 #6366F1
                );
                color: #FFFFFF;
                border: 1px solid rgba(125, 211, 252, 0.35);
                border-radius: 10px;
                padding: 0px 16px;
                font-weight: 700;
            }}
            QPushButton#primaryButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #22D3EE,
                    stop:0.55 #60A5FA,
                    stop:1 #818CF8
                );
                border: 1px solid rgba(186, 230, 253, 0.6);
            }}
            QPushButton#primaryButton:pressed {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0891B2,
                    stop:0.55 #2563EB,
                    stop:1 #4F46E5
                );
            }}
            QPushButton#backupButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10B981,
                    stop:1 #06B6D4
                );
                color: #FFFFFF;
                border: 1px solid rgba(110, 231, 183, 0.42);
                border-radius: 10px;
                padding: 0px 18px;
                font-weight: 700;
            }}
            QPushButton#backupButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #34D399,
                    stop:1 #22D3EE
                );
            }}
            QPushButton#backupButton:pressed {{
                background-color: #059669;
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
            QPushButton#secondaryButton:pressed {{
                background-color: rgba(56, 189, 248, 0.24);
            }}
            QPushButton#warningButton {{
                background-color: rgba(245, 158, 11, 0.14);
                color: #FBBF24;
                border: 1px solid rgba(245, 158, 11, 0.45);
                border-radius: 10px;
                padding: 0px 14px;
                font-weight: 600;
            }}
            QPushButton#warningButton:hover {{
                background-color: rgba(245, 158, 11, 0.25);
                border: 1px solid rgba(251, 191, 36, 0.7);
            }}
            QPushButton#dangerButton {{
                background-color: rgba(244, 63, 94, 0.14);
                color: #FB7185;
                border: 1px solid rgba(244, 63, 94, 0.45);
                border-radius: 10px;
                padding: 0px 14px;
                font-weight: 600;
            }}
            QPushButton#dangerButton:hover {{
                background-color: rgba(244, 63, 94, 0.26);
                border: 1px solid rgba(251, 113, 133, 0.7);
            }}
            QPushButton:disabled {{
                background-color: rgba(15, 23, 42, 0.6);
                color: #475569;
                border: 1px solid #1E293B;
            }}
            QTabWidget#mainTabs::pane {{
                border: none;
                background: transparent;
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
                    stop:1 rgba(168, 85, 247, 0.22)
                );
                color: #FFFFFF;
                border: 1px solid rgba(56, 189, 248, 0.55);
            }}
            QTabWidget#mainTabs QTabBar::tab:hover:!selected {{
                color: #E2E8F0;
                background-color: rgba(30, 41, 59, 0.85);
                border: 1px solid rgba(56, 189, 248, 0.28);
            }}
            QTableWidget#dataTable {{
                background-color: #0B1220;
                alternate-background-color: #0F172A;
                color: #E2E8F0;
                border: 1px solid rgba(56, 189, 248, 0.18);
                border-radius: 14px;
                gridline-color: transparent;
                selection-background-color: rgba(56, 189, 248, 0.20);
                selection-color: #FFFFFF;
                outline: none;
            }}
            QTableWidget#dataTable::item {{
                padding: 6px 10px;
                border-bottom: 1px solid rgba(30, 41, 59, 0.8);
            }}
            QTableWidget#dataTable::item:hover {{
                background-color: rgba(56, 189, 248, 0.08);
            }}
            QTableWidget#dataTable QHeaderView::section {{
                background-color: #111C33;
                color: #94A3B8;
                border: none;
                border-bottom: 1px solid rgba(56, 189, 248, 0.25);
                padding: 11px 10px;
                font-weight: 700;
                font-size: 11.5px;
                letter-spacing: 0.4px;
            }}
            QTableWidget#dataTable QTableCornerButton::section {{
                background-color: #111C33;
                border: none;
            }}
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
            "  Memproses Backup..." if is_busy else "  Backup Database"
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
                created_at=now_epoch - 180,
            ),
            LoginLogRecord(
                log_id=11,
                user_id=None,
                user_name="Kunci Tidak Dikenal",
                status="FAILED",
                created_at=now_epoch - 950,
            ),
            LoginLogRecord(
                log_id=10,
                user_id=2,
                user_name="Kasir Shift Pagi",
                status="SUCCESS",
                created_at=now_epoch - 7200,
            ),
        ]
    )
