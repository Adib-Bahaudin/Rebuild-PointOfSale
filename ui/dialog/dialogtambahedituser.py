"""Modul dialog kustom untuk menambah atau mengubah data akun pengguna."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

try:
    from PySide6.QtSvg import QSvgRenderer
except ImportError:  # pragma: no cover - QtSvg normalnya ikut terpasang
    QSvgRenderer = None  # type: ignore[assignment,misc]

from core.user_backend import MIN_ACCESS_KEY_LENGTH
from ui.pengaturan_user import UserRecord
from util.customdialog import CustomDialog


# ---------------------------------------------------------------------------
# Palet warna (Catppuccin Mocha + aksen neon)
# ---------------------------------------------------------------------------
NEON_VIOLET = "#A78BFA"
NEON_INDIGO = "#6366F1"
NEON_CYAN = "#22D3EE"
NEON_PINK = "#F472B6"
NEON_GREEN = "#4ADE80"
NEON_AMBER = "#FBBF24"
TEXT_MAIN = "#E4E6F5"
TEXT_MUTED = "#9399B2"

ROLE_META: dict[str, tuple[str, str]] = {
    "KASIR": (NEON_GREEN, "Akses operasional kasir harian."),
    "ADMIN": (NEON_CYAN, "Akses manajemen operasional toko."),
    "SUPERUSER": (NEON_PINK, "Akses penuh ke seluruh fitur sistem."),
}


# ---------------------------------------------------------------------------
# Ikon SVG inline (gaya garis, viewBox 24x24)
# ---------------------------------------------------------------------------
SVG_USER = (
    '<circle cx="12" cy="8" r="4"/>'
    '<path d="M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/>'
)
SVG_USER_PLUS = (
    '<circle cx="9" cy="8" r="4"/>'
    '<path d="M2 21v-1a6 6 0 0 1 6-6h2a6 6 0 0 1 6 6v1"/>'
    '<path d="M19 8v6M16 11h6"/>'
)
SVG_USER_EDIT = (
    '<circle cx="10" cy="8" r="4"/>'
    '<path d="M3 21v-1a6 6 0 0 1 6-6h2"/>'
    '<path d="M18.4 13.6a1.9 1.9 0 0 1 2.7 2.7L16 21.4l-3.5.9.9-3.5z"/>'
)
SVG_SHIELD_CHECK = (
    '<path d="M12 3 4 6v6c0 5 3.4 8.6 8 9.9 4.6-1.3 8-4.9 8-9.9V6z"/>'
    '<path d="m9 12 2 2 4-4"/>'
)
SVG_KEY = (
    '<circle cx="7.5" cy="15.5" r="4.5"/>'
    '<path d="m10.7 12.3 9.3-9.3M17 6l3 3M15 8l2 2"/>'
)
SVG_LOCK = (
    '<rect x="4" y="11" width="16" height="10" rx="2"/>'
    '<path d="M8 11V7a4 4 0 0 1 8 0v4"/>'
)
SVG_EYE = (
    '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/>'
    '<circle cx="12" cy="12" r="3"/>'
)
SVG_EYE_OFF = (
    '<path d="M3 3l18 18"/>'
    '<path d="M10.6 5.1A10.8 10.8 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.2 4.1'
    'M6.6 6.6C3.9 8.3 2 12 2 12s3.6 7 10 7a10 10 0 0 0 5.4-1.6"/>'
    '<path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>'
)
SVG_CHECK = '<path d="M20 6 9 17l-5-5"/>'
SVG_PLUS = '<path d="M12 5v14M5 12h14"/>'
SVG_X = '<path d="M18 6 6 18M6 6l12 12"/>'
SVG_ALERT = '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.01"/>'
SVG_CHEVRON_DOWN = '<path d="m6 9 6 6 6-6"/>'


def _svg_markup(body: str, color: str, stroke_width: float = 2.0) -> str:
    """Membungkus potongan path SVG menjadi dokumen SVG lengkap.

    Args:
        body: Elemen-elemen SVG (path, circle, dll.).
        color: Warna garis dalam format hex.
        stroke_width: Ketebalan garis ikon.

    Returns:
        String dokumen SVG.
    """
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def _svg_pixmap(svg: str, size: int, scale: float = 2.0) -> QPixmap:
    """Merender dokumen SVG menjadi QPixmap tajam (HiDPI).

    Args:
        svg: Dokumen SVG lengkap.
        size: Ukuran logis pixmap (piksel).
        scale: Faktor resolusi render.

    Returns:
        QPixmap transparan berisi ikon.
    """
    px = max(1, int(size * scale))
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.GlobalColor.transparent)
    data = QByteArray(svg.encode("utf-8"))

    if QSvgRenderer is not None:
        renderer = QSvgRenderer(data)
        if renderer.isValid():
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            renderer.render(painter)
            painter.end()
    else:
        loaded = QPixmap()
        if loaded.loadFromData(data):
            pixmap = loaded.scaled(
                px,
                px,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )

    pixmap.setDevicePixelRatio(scale)
    return pixmap


@lru_cache(maxsize=64)
def _svg_icon(body: str, color: str, size: int = 18, stroke: float = 2.0) -> QIcon:
    """Membuat QIcon dari potongan SVG dengan warna tertentu (di-cache).

    Args:
        body: Elemen SVG ikon.
        color: Warna garis ikon.
        size: Ukuran logis ikon.
        stroke: Ketebalan garis.

    Returns:
        Objek QIcon siap pakai.
    """
    return QIcon(_svg_pixmap(_svg_markup(body, color, stroke), size))


def _svg_temp_file(name: str, svg: str) -> str:
    """Menyimpan SVG ke folder sementara agar dapat dirujuk dari QSS.

    Args:
        name: Nama berkas tujuan.
        svg: Isi dokumen SVG.

    Returns:
        Path berkas berformat POSIX, atau string kosong jika gagal.
    """
    try:
        folder = Path(tempfile.gettempdir()) / "pos_dialog_icons"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / name
        if not target.exists() or target.read_text(encoding="utf-8") != svg:
            target.write_text(svg, encoding="utf-8")
        return target.as_posix()
    except OSError:
        return ""


def _apply_glow(widget: QWidget, color: str, blur: int = 24, dy: int = 4) -> None:
    """Menambahkan efek pendar (glow) neon di sekitar widget.

    Args:
        widget: Widget target.
        color: Warna pendar.
        blur: Radius blur bayangan.
        dy: Pergeseran vertikal bayangan.
    """
    glow_color = QColor(color)
    glow_color.setAlpha(150)
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, dy)
    effect.setColor(glow_color)
    widget.setGraphicsEffect(effect)


def _rgba(hex_color: str, alpha: float) -> str:
    """Mengubah warna hex menjadi notasi rgba() untuk QSS."""
    c = QColor(hex_color)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"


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
    leading_svg: str = SVG_LOCK,
) -> tuple[QWidget, QLineEdit]:
    """Membuat grup input kata sandi dilengkapi tombol pengalih visibilitas.

    Tombol mata ditanam langsung di dalam kolom input (sisi kanan), dan ikon
    SVG ditampilkan di sisi kiri sebagai penanda jenis isian.

    Args:
        parent: Widget induk untuk kontainer input.
        placeholder: Teks petunjuk di dalam kolom input.
        leading_svg: Potongan SVG untuk ikon di sisi kiri input.

    Returns:
        Tuple berisi widget kontainer baris dan referensi objek QLineEdit.
    """
    wrapper = QWidget(parent)
    wrapper.setObjectName("passwordWrapper")
    row_layout = QHBoxLayout(wrapper)
    row_layout.setContentsMargins(0, 0, 0, 0)
    row_layout.setSpacing(0)

    line_edit = QLineEdit(wrapper)
    line_edit.setObjectName("formLineEdit")
    line_edit.setPlaceholderText(placeholder)
    line_edit.setEchoMode(QLineEdit.EchoMode.Password)
    line_edit.setMinimumHeight(40)
    line_edit.addAction(
        _svg_icon(leading_svg, NEON_VIOLET),
        QLineEdit.ActionPosition.LeadingPosition,
    )

    hidden_icon = _svg_icon(SVG_EYE, TEXT_MUTED)
    shown_icon = _svg_icon(SVG_EYE_OFF, NEON_CYAN)

    toggle_action = line_edit.addAction(
        hidden_icon,
        QLineEdit.ActionPosition.TrailingPosition,
    )
    toggle_action.setCheckable(True)
    toggle_action.setToolTip("Tampilkan kunci akses")

    def on_toggled(checked: bool) -> None:
        """Mengubah mode tampilan teks sandi dan ikon tombol pengalih.

        Args:
            checked: True untuk menampilkan teks polos, False untuk menyembunyikan.
        """
        line_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        )
        toggle_action.setIcon(shown_icon if checked else hidden_icon)
        toggle_action.setToolTip(
            "Sembunyikan kunci akses" if checked else "Tampilkan kunci akses"
        )

    toggle_action.toggled.connect(on_toggled)

    row_layout.addWidget(line_edit, 1)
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
        self.setFixedWidth(460)

        self._name_input = QLineEdit(self.content_widget)
        self._role_combo = QComboBox(self.content_widget)
        self._role_hint = QLabel("", self.content_widget)
        self._key_input: QLineEdit | None = None
        self._confirm_key_input: QLineEdit | None = None
        self._strength_bar: QProgressBar | None = None
        self._strength_label: QLabel | None = None
        self._match_label: QLabel | None = None
        self._error_frame = QFrame(self.content_widget)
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
        self._update_role_hint()

    # ------------------------------------------------------------------
    # Penyusunan UI
    # ------------------------------------------------------------------
    def _build_header(self) -> QFrame:
        """Membuat banner kepala dialog bergradasi dengan lencana ikon SVG."""
        header = QFrame(self.content_widget)
        header.setObjectName("headerBanner")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        badge = QLabel(header)
        badge.setObjectName("headerBadge")
        badge.setFixedSize(52, 52)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setPixmap(
            _svg_pixmap(
                _svg_markup(
                    SVG_USER_EDIT if self.is_edit_mode else SVG_USER_PLUS,
                    "#FFFFFF",
                    2.0,
                ),
                26,
            )
        )
        _apply_glow(badge, NEON_VIOLET, blur=28, dy=2)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        chip_row = QHBoxLayout()
        chip_row.setSpacing(0)
        mode_chip = QLabel(
            "MODE EDIT" if self.is_edit_mode else "MODE TAMBAH", header
        )
        mode_chip.setObjectName("modeChipEdit" if self.is_edit_mode else "modeChipAdd")
        chip_row.addWidget(mode_chip)
        chip_row.addStretch(1)

        title = QLabel(
            "Ubah Profil Akun" if self.is_edit_mode else "Buat Akun Baru", header
        )
        title.setObjectName("headerTitle")

        subtitle = QLabel(
            "Perbarui nama tampilan dan hak akses akun pengguna terpilih."
            if self.is_edit_mode
            else "Buat akun baru beserta kunci akses login yang unik.",
            header,
        )
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)

        text_col.addLayout(chip_row)
        text_col.addWidget(title)
        text_col.addWidget(subtitle)

        layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(text_col, 1)
        return header

    def _make_field_label(self, text: str, parent: QWidget) -> QLabel:
        """Membuat label judul kolom isian."""
        label = QLabel(text, parent)
        label.setObjectName("fieldLabel")
        return label

    def _make_section_divider(self, text: str, parent: QWidget) -> QWidget:
        """Membuat pemisah seksi berupa teks dan garis gradasi neon."""
        row = QWidget(parent)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 6, 0, 2)
        layout.setSpacing(10)

        icon = QLabel(row)
        icon.setPixmap(_svg_pixmap(_svg_markup(SVG_KEY, NEON_CYAN), 14))
        caption = QLabel(text, row)
        caption.setObjectName("sectionCaption")
        line = QFrame(row)
        line.setObjectName("accentLine")
        line.setFixedHeight(2)

        layout.addWidget(icon)
        layout.addWidget(caption)
        layout.addWidget(line, 1, Qt.AlignmentFlag.AlignVCenter)
        return row

    def _setup_ui(self) -> None:
        """Menyusun tata letak formulir input, pesan validasi, dan tombol aksi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 18, 20, 20)
        main_layout.setSpacing(14)

        main_layout.addWidget(self._build_header())

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(18, 16, 18, 18)
        form_layout.setSpacing(6)

        # --- Nama pengguna -------------------------------------------------
        self._name_input.setObjectName("formLineEdit")
        self._name_input.setPlaceholderText("Contoh: Kasir Shift Pagi")
        self._name_input.setMinimumHeight(40)
        self._name_input.setClearButtonEnabled(True)
        self._name_input.addAction(
            _svg_icon(SVG_USER, NEON_VIOLET),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        # --- Peran ---------------------------------------------------------
        self._role_combo.setObjectName("formComboBox")
        self._role_combo.setMinimumHeight(40)
        self._role_combo.setIconSize(QSize(18, 18))
        self._role_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._role_combo.setView(QListView(self._role_combo))
        for text, key in (
            ("KASIR — Operasional Kasir", "KASIR"),
            ("ADMIN — Manajemen Operasional", "ADMIN"),
            ("SUPERUSER — Akses Penuh Sistem", "SUPERUSER"),
        ):
            self._role_combo.addItem(
                _svg_icon(SVG_SHIELD_CHECK, ROLE_META[key][0]), text, key
            )

        self._role_hint.setObjectName("roleHint")
        self._role_hint.setWordWrap(True)

        form_layout.addWidget(self._make_field_label("Nama Pengguna", form_card))
        form_layout.addWidget(self._name_input)
        form_layout.addSpacing(8)
        form_layout.addWidget(self._make_field_label("Peran / Hak Akses", form_card))
        form_layout.addWidget(self._role_combo)
        form_layout.addSpacing(2)
        form_layout.addWidget(self._role_hint)

        # --- Kredensial (khusus mode tambah) -------------------------------
        if not self.is_edit_mode:
            form_layout.addSpacing(6)
            form_layout.addWidget(
                self._make_section_divider("Kredensial Login", form_card)
            )

            key_wrapper, key_edit = _create_password_field(
                form_card, "Masukkan kunci akses baru", SVG_KEY
            )
            self._key_input = key_edit

            strength_row = QHBoxLayout()
            strength_row.setContentsMargins(2, 2, 2, 0)
            strength_row.setSpacing(10)
            self._strength_bar = QProgressBar(form_card)
            self._strength_bar.setObjectName("strengthBar")
            self._strength_bar.setRange(0, 100)
            self._strength_bar.setValue(0)
            self._strength_bar.setTextVisible(False)
            self._strength_bar.setFixedHeight(6)
            self._strength_label = QLabel("Belum diisi", form_card)
            self._strength_label.setObjectName("strengthLabel")
            self._strength_label.setMinimumWidth(78)
            self._strength_label.setAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            strength_row.addWidget(self._strength_bar, 1)
            strength_row.addWidget(self._strength_label)

            confirm_wrapper, confirm_edit = _create_password_field(
                form_card, "Ketik ulang kunci akses", SVG_LOCK
            )
            self._confirm_key_input = confirm_edit

            self._match_label = QLabel("", form_card)
            self._match_label.setObjectName("matchLabel")
            self._match_label.hide()

            form_layout.addWidget(
                self._make_field_label(
                    f"Kunci Akses Login (min. {MIN_ACCESS_KEY_LENGTH} karakter)",
                    form_card,
                )
            )
            form_layout.addWidget(key_wrapper)
            form_layout.addLayout(strength_row)
            form_layout.addSpacing(8)
            form_layout.addWidget(
                self._make_field_label("Konfirmasi Kunci Akses", form_card)
            )
            form_layout.addWidget(confirm_wrapper)
            form_layout.addWidget(self._match_label)

            self._update_strength("")

        main_layout.addWidget(form_card)

        # --- Pesan eror ----------------------------------------------------
        self._error_frame.setObjectName("errorFrame")
        error_layout = QHBoxLayout(self._error_frame)
        error_layout.setContentsMargins(12, 9, 12, 9)
        error_layout.setSpacing(10)
        error_icon = QLabel(self._error_frame)
        error_icon.setPixmap(_svg_pixmap(_svg_markup(SVG_ALERT, NEON_PINK), 18))
        error_icon.setFixedSize(18, 18)
        self._error_label.setObjectName("errorLabel")
        self._error_label.setWordWrap(True)
        error_layout.addWidget(error_icon, 0, Qt.AlignmentFlag.AlignTop)
        error_layout.addWidget(self._error_label, 1)
        self._error_frame.hide()
        main_layout.addWidget(self._error_frame)

        # --- Tombol aksi ---------------------------------------------------
        button_row = QHBoxLayout()
        button_row.setSpacing(10)
        button_row.addStretch(1)

        self._cancel_button.setObjectName("secondaryButton")
        self._cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_button.setMinimumHeight(40)
        self._cancel_button.setMinimumWidth(100)
        self._cancel_button.setIcon(_svg_icon(SVG_X, TEXT_MAIN, 16))
        self._cancel_button.setIconSize(QSize(14, 14))

        self._submit_button.setObjectName("primaryButton")
        self._submit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._submit_button.setMinimumHeight(40)
        self._submit_button.setMinimumWidth(168)
        self._submit_button.setIcon(
            _svg_icon(
                SVG_CHECK if self.is_edit_mode else SVG_PLUS, "#FFFFFF", 16, 2.6
            )
        )
        self._submit_button.setIconSize(QSize(15, 15))
        self._submit_button.setDefault(True)
        _apply_glow(self._submit_button, "#7C3AED", blur=26, dy=4)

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
        self._role_combo.currentIndexChanged.connect(self._update_role_hint)
        if self._key_input is not None:
            self._key_input.textChanged.connect(self._clear_error)
            self._key_input.textChanged.connect(self._update_strength)
            self._key_input.textChanged.connect(self._update_match_hint)
        if self._confirm_key_input is not None:
            self._confirm_key_input.textChanged.connect(self._clear_error)
            self._confirm_key_input.textChanged.connect(self._update_match_hint)

    # ------------------------------------------------------------------
    # Umpan balik visual (tidak memengaruhi validasi)
    # ------------------------------------------------------------------
    def _update_role_hint(self) -> None:
        """Memperbarui keterangan dan warna aksen sesuai peran terpilih."""
        role = str(self._role_combo.currentData() or "KASIR")
        color, desc = ROLE_META.get(role, ROLE_META["KASIR"])
        self._role_hint.setText(f"●  {desc}")
        self._role_hint.setStyleSheet(
            f"""
            QLabel#roleHint {{
                color: {color};
                background-color: {_rgba(color, 0.08)};
                border: none;
                border-left: 3px solid {color};
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 11px;
                font-weight: 600;
            }}
            """
        )

    def _update_strength(self, text: str) -> None:
        """Menampilkan indikator kekuatan kunci akses secara visual.

        Args:
            text: Isi kolom kunci akses saat ini.
        """
        if self._strength_bar is None or self._strength_label is None:
            return
        value = text.strip()
        length_score = min(len(value), MIN_ACCESS_KEY_LENGTH) / max(
            MIN_ACCESS_KEY_LENGTH, 1
        )
        score = int(length_score * 40)
        score += 15 if any(c.islower() for c in value) else 0
        score += 15 if any(c.isupper() for c in value) else 0
        score += 15 if any(c.isdigit() for c in value) else 0
        score += 15 if any(not c.isalnum() for c in value) else 0
        if len(value) < MIN_ACCESS_KEY_LENGTH:
            score = min(score, 35)

        if not value:
            level, c1, c2 = "Belum diisi", "#45475A", "#45475A"
        elif score < 40:
            level, c1, c2 = "Lemah", "#F43F5E", NEON_PINK
        elif score < 75:
            level, c1, c2 = "Sedang", "#FB923C", NEON_AMBER
        else:
            level, c1, c2 = "Kuat", "#10B981", NEON_GREEN

        self._strength_bar.setValue(score)
        self._strength_bar.setStyleSheet(
            f"""
            QProgressBar {{
                background-color: #11111B;
                border: none;
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                border-radius: 3px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {c1}, stop:1 {c2});
            }}
            """
        )
        self._strength_label.setText(level)
        self._strength_label.setStyleSheet(
            f"color: {c2 if value else TEXT_MUTED}; font-size: 11px; font-weight: 700;"
        )

    def _update_match_hint(self) -> None:
        """Menampilkan petunjuk kecocokan kunci akses dan konfirmasinya."""
        if (
            self._match_label is None
            or self._key_input is None
            or self._confirm_key_input is None
        ):
            return
        confirm_val = self._confirm_key_input.text().strip()
        if not confirm_val:
            self._match_label.hide()
            return
        if confirm_val == self._key_input.text().strip():
            self._match_label.setText("✓  Kunci akses cocok")
            color = NEON_GREEN
        else:
            self._match_label.setText("✕  Kunci akses belum cocok")
            color = NEON_PINK
        self._match_label.setStyleSheet(
            f"color: {color}; font-size: 11px; font-weight: 600; padding: 2px 2px 0 2px;"
        )
        self._match_label.show()

    # ------------------------------------------------------------------
    # Gaya
    # ------------------------------------------------------------------
    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS konsisten pada seluruh komponen dialog."""
        arrow_path = _svg_temp_file(
            "chevron_down_cyan.svg", _svg_markup(SVG_CHEVRON_DOWN, NEON_CYAN, 2.4)
        )
        arrow_rule = (
            "QComboBox#formComboBox::down-arrow {"
            f' image: url("{arrow_path}"); width: 14px; height: 14px; }}'
            if arrow_path
            else ""
        )

        qss = """
            QWidget#CustomDialogContent {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1B1B2F, stop:1 #12121C);
                color: #E4E6F5;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }

            /* ---------- Header ---------- */
            QFrame#headerBanner {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(139, 92, 246, 0.22),
                    stop:0.55 rgba(99, 102, 241, 0.12),
                    stop:1 rgba(34, 211, 238, 0.16));
                border: 1px solid rgba(167, 139, 250, 0.35);
                border-radius: 14px;
            }
            QLabel#headerBadge {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #A855F7, stop:0.5 #6366F1, stop:1 #06B6D4);
                border-radius: 26px;
            }
            QLabel#headerTitle {
                color: #F8F8FF;
                font-size: 17px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#dialogSubtitle {
                color: #A6ADC8;
                font-size: 12px;
                background: transparent;
            }
            QLabel#modeChipAdd, QLabel#modeChipEdit {
                border-radius: 8px;
                padding: 2px 8px;
                font-size: 10px;
                font-weight: 800;
            }
            QLabel#modeChipAdd {
                color: #22D3EE;
                background-color: rgba(34, 211, 238, 0.12);
                border: 1px solid rgba(34, 211, 238, 0.45);
            }
            QLabel#modeChipEdit {
                color: #FBBF24;
                background-color: rgba(251, 191, 36, 0.12);
                border: 1px solid rgba(251, 191, 36, 0.45);
            }

            /* ---------- Kartu form ---------- */
            QFrame#formCard {
                background-color: rgba(30, 30, 46, 0.92);
                border: 1px solid #2E2F45;
                border-radius: 14px;
            }
            QLabel#fieldLabel {
                color: #BAC2DE;
                font-weight: 700;
                font-size: 12px;
                padding-left: 2px;
                background: transparent;
            }
            QLabel#sectionCaption {
                color: #22D3EE;
                font-size: 11px;
                font-weight: 800;
                background: transparent;
            }
            QFrame#accentLine {
                border: none;
                border-radius: 1px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(34, 211, 238, 0.8),
                    stop:0.5 rgba(167, 139, 250, 0.5),
                    stop:1 rgba(167, 139, 250, 0.0));
            }
            QWidget#passwordWrapper { background: transparent; }

            /* ---------- Input ---------- */
            QLineEdit#formLineEdit,
            QComboBox#formComboBox {
                background-color: #11111B;
                color: #E4E6F5;
                border: 1px solid #313244;
                border-radius: 10px;
                padding: 6px 10px;
                selection-background-color: #6366F1;
                selection-color: #FFFFFF;
            }
            QLineEdit#formLineEdit:hover,
            QComboBox#formComboBox:hover {
                border: 1px solid #585B70;
                background-color: #151522;
            }
            QLineEdit#formLineEdit:focus {
                border: 1px solid #A78BFA;
                background-color: #16162A;
            }
            QComboBox#formComboBox:focus,
            QComboBox#formComboBox:on {
                border: 1px solid #22D3EE;
                background-color: #16162A;
            }
            QComboBox#formComboBox {
                padding-right: 34px;
            }
            QComboBox#formComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 32px;
                border: none;
                background: transparent;
            }
            @ARROW_RULE@
            QComboBox#formComboBox QAbstractItemView {
                background-color: #1E1E2E;
                color: #E4E6F5;
                border: 1px solid #45475A;
                border-radius: 10px;
                padding: 4px;
                outline: none;
            }
            QComboBox#formComboBox QAbstractItemView::item {
                min-height: 32px;
                padding: 2px 8px;
                border-radius: 6px;
            }
            QComboBox#formComboBox QAbstractItemView::item:hover {
                background-color: #2A2B3D;
            }
            QComboBox#formComboBox QAbstractItemView::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(139, 92, 246, 0.45),
                    stop:1 rgba(34, 211, 238, 0.25));
                color: #FFFFFF;
            }

            /* ---------- Pesan eror ---------- */
            QFrame#errorFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(244, 114, 182, 0.18),
                    stop:1 rgba(244, 63, 94, 0.08));
                border: 1px solid rgba(244, 114, 182, 0.55);
                border-radius: 10px;
            }
            QLabel#errorLabel {
                color: #F9A8D4;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
                border: none;
            }

            /* ---------- Tombol ---------- */
            QPushButton#primaryButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #8B5CF6, stop:0.5 #6366F1, stop:1 #06B6D4);
                color: #FFFFFF;
                border: 1px solid rgba(255, 255, 255, 0.18);
                border-radius: 10px;
                padding: 0px 18px;
                font-weight: 700;
            }
            QPushButton#primaryButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #A78BFA, stop:0.5 #818CF8, stop:1 #22D3EE);
            }
            QPushButton#primaryButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7C3AED, stop:0.5 #4F46E5, stop:1 #0891B2);
            }
            QPushButton#secondaryButton {
                background-color: rgba(49, 50, 68, 0.6);
                color: #E4E6F5;
                border: 1px solid #45475A;
                border-radius: 10px;
                padding: 0px 16px;
                font-weight: 600;
            }
            QPushButton#secondaryButton:hover {
                background-color: rgba(244, 114, 182, 0.12);
                border: 1px solid rgba(244, 114, 182, 0.6);
                color: #FBCFE8;
            }
            QPushButton#secondaryButton:pressed {
                background-color: rgba(244, 114, 182, 0.22);
            }

            QToolTip {
                background-color: #1E1E2E;
                color: #E4E6F5;
                border: 1px solid #A78BFA;
                border-radius: 6px;
                padding: 4px 8px;
            }
        """
        self.content_widget.setStyleSheet(qss.replace("@ARROW_RULE@", arrow_rule))

    # ------------------------------------------------------------------
    # Validasi & hasil (logika tidak diubah)
    # ------------------------------------------------------------------
    def _show_error(self, message: str) -> None:
        """Menampilkan pesan kesalahan validasi pada label eror dialog.

        Args:
            message: Teks penjelasan kesalahan input.
        """
        self._error_label.setText(message)
        self._error_frame.show()

    def _clear_error(self) -> None:
        """Menyembunyikan label kesalahan ketika pengguna memperbaiki input."""
        if self._error_frame.isVisible():
            self._error_label.clear()
            self._error_frame.hide()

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