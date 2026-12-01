"""Modul dialog kustom untuk ubah kunci akses pengguna dan verifikasi Super User."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.user_backend import MIN_ACCESS_KEY_LENGTH
from ui.dialog.dialogtambahedituser import (
    NEON_AMBER,
    NEON_CYAN,
    NEON_GREEN,
    NEON_PINK,
    NEON_VIOLET,
    ROLE_META,
    SVG_ALERT,
    SVG_CHECK,
    SVG_KEY,
    SVG_LOCK,
    SVG_SHIELD_CHECK,
    SVG_X,
    TEXT_MAIN,
    TEXT_MUTED,
    _apply_glow,
    _create_password_field,
    _refit_dialog,
    _rgba,
    _svg_icon,
    _svg_markup,
    _svg_pixmap,
)
from util.customdialog import CustomDialog


SVG_KEY_ROTATE = (
    '<circle cx="8" cy="15" r="4"/>'
    '<path d="m10.8 12.2 6.7-6.7M15.5 7.5l2 2"/>'
    '<path d="M21 4v4h-4"/><path d="M20.5 8A8 8 0 0 0 13 3"/>'
)
SVG_SHIELD_LOCK = (
    '<path d="M12 3 4 6v6c0 5 3.4 8.6 8 9.9 4.6-1.3 8-4.9 8-9.9V6z"/>'
    '<rect x="9" y="11" width="6" height="5" rx="1"/>'
    '<path d="M10 11V9.5a2 2 0 0 1 4 0V11"/>'
)
SVG_USERS = (
    '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20v-.5A5.5 5.5 0 0 1 8 14h2'
    'a5.5 5.5 0 0 1 5.5 5.5v.5"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14'
    'a5 5 0 0 1 3.5 5v1"/>'
)
SVG_DATABASE = (
    '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.8"/>'
    '<path d="M4.5 5.5v13c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-13"/>'
    '<path d="M4.5 12c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8"/>'
)


_KEY_DIALOG_STYLESHEET: str = """
QWidget#CustomDialogContent {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #1B1B2F, stop:1 #12121C);
    color: #E4E6F5;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

/* ---------- Header ---------- */
QFrame#headerBannerWarn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(251, 191, 36, 0.20),
        stop:0.55 rgba(249, 115, 22, 0.10),
        stop:1 rgba(244, 114, 182, 0.16));
    border: 1px solid rgba(251, 191, 36, 0.38);
    border-radius: 14px;
}
QFrame#headerBannerSecure {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 rgba(139, 92, 246, 0.22),
        stop:0.55 rgba(99, 102, 241, 0.12),
        stop:1 rgba(34, 211, 238, 0.16));
    border: 1px solid rgba(167, 139, 250, 0.38);
    border-radius: 14px;
}
QLabel#headerBadgeWarn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #FBBF24, stop:0.5 #F97316, stop:1 #EC4899);
    border-radius: 26px;
}
QLabel#headerBadgeSecure {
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
QLabel#chipWarn, QLabel#chipSecure {
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 10px;
    font-weight: 800;
}
QLabel#chipWarn {
    color: #FBBF24;
    background-color: rgba(251, 191, 36, 0.12);
    border: 1px solid rgba(251, 191, 36, 0.45);
}
QLabel#chipSecure {
    color: #22D3EE;
    background-color: rgba(34, 211, 238, 0.12);
    border: 1px solid rgba(34, 211, 238, 0.45);
}

/* ---------- Kartu target akun ---------- */
QFrame#targetUserBanner {
    background-color: rgba(30, 30, 46, 0.92);
    border: 1px solid #2E2F45;
    border-left: 3px solid #FBBF24;
    border-radius: 12px;
}
QLabel#targetAvatar {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #F97316, stop:1 #EC4899);
    color: #FFFFFF;
    border-radius: 19px;
    font-size: 15px;
    font-weight: 800;
}
QLabel#targetCaption {
    color: #9399B2;
    font-size: 10px;
    font-weight: 800;
    background: transparent;
}
QLabel#targetName {
    color: #F8F8FF;
    font-size: 14px;
    font-weight: 700;
    background: transparent;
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
QWidget#passwordWrapper { background: transparent; }

QLineEdit#formLineEdit {
    background-color: #11111B;
    color: #E4E6F5;
    border: 1px solid #313244;
    border-radius: 10px;
    padding: 6px 10px;
    selection-background-color: #6366F1;
    selection-color: #FFFFFF;
}
QLineEdit#formLineEdit:hover {
    border: 1px solid #585B70;
    background-color: #151522;
}
QLineEdit#formLineEdit:focus {
    border: 1px solid @FOCUS@;
    background-color: #16162A;
}

/* ---------- Info akses ---------- */
QFrame#scopeCard {
    background-color: rgba(34, 211, 238, 0.06);
    border: 1px dashed rgba(34, 211, 238, 0.35);
    border-radius: 10px;
}
QLabel#scopeTitle {
    color: #9399B2;
    font-size: 10px;
    font-weight: 800;
    background: transparent;
}
QLabel#scopeItem {
    color: #CDD6F4;
    font-size: 12px;
    font-weight: 600;
    background: transparent;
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
QPushButton#warningSolidButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FBBF24, stop:0.55 #F97316, stop:1 #EC4899);
    color: #1A1020;
    border: 1px solid rgba(255, 255, 255, 0.2);
    border-radius: 10px;
    padding: 0px 18px;
    font-weight: 800;
}
QPushButton#warningSolidButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FCD34D, stop:0.55 #FB923C, stop:1 #F472B6);
}
QPushButton#warningSolidButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #F59E0B, stop:0.55 #EA580C, stop:1 #DB2777);
}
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


def _build_header(
    parent: QWidget,
    *,
    icon_svg: str,
    chip_text: str,
    title: str,
    subtitle: str,
    secure: bool,
) -> QFrame:
    """Membuat banner kepala dialog bergradasi dengan lencana ikon SVG.

    Args:
        parent: Widget induk.
        icon_svg: Potongan SVG ikon lencana.
        chip_text: Teks chip kecil di atas judul.
        title: Judul utama dialog.
        subtitle: Teks penjelasan di bawah judul.
        secure: True untuk tema violet-cyan, False untuk tema amber-pink.

    Returns:
        QFrame banner header.
    """
    suffix = "Secure" if secure else "Warn"
    header = QFrame(parent)
    header.setObjectName(f"headerBanner{suffix}")
    layout = QHBoxLayout(header)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(14)

    badge = QLabel(header)
    badge.setObjectName(f"headerBadge{suffix}")
    badge.setFixedSize(52, 52)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setPixmap(_svg_pixmap(_svg_markup(icon_svg, "#FFFFFF", 2.0), 26))
    _apply_glow(badge, NEON_VIOLET if secure else "#F97316", blur=28, dy=2)

    text_col = QVBoxLayout()
    text_col.setSpacing(3)

    chip_row = QHBoxLayout()
    chip = QLabel(chip_text, header)
    chip.setObjectName(f"chip{suffix}")
    chip_row.addWidget(chip)
    chip_row.addStretch(1)

    title_label = QLabel(title, header)
    title_label.setObjectName("headerTitle")
    subtitle_label = QLabel(subtitle, header)
    subtitle_label.setObjectName("dialogSubtitle")
    subtitle_label.setWordWrap(True)

    text_col.addLayout(chip_row)
    text_col.addWidget(title_label)
    text_col.addWidget(subtitle_label)

    layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
    layout.addLayout(text_col, 1)
    return header


def _build_error_frame(parent: QWidget, error_label: QLabel) -> QFrame:
    """Membungkus label eror dalam kotak bergradasi dengan ikon peringatan.

    Args:
        parent: Widget induk.
        error_label: Label eror yang sudah dibuat dialog.

    Returns:
        QFrame kontainer pesan eror (tersembunyi secara default).
    """
    frame = QFrame(parent)
    frame.setObjectName("errorFrame")
    layout = QHBoxLayout(frame)
    layout.setContentsMargins(12, 9, 12, 9)
    layout.setSpacing(10)

    icon = QLabel(frame)
    icon.setFixedSize(18, 18)
    icon.setPixmap(_svg_pixmap(_svg_markup(SVG_ALERT, NEON_PINK), 18))

    error_label.setParent(frame)
    error_label.setObjectName("errorLabel")
    error_label.setWordWrap(True)

    layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignTop)
    layout.addWidget(error_label, 1)
    frame.hide()
    return frame


def _style_buttons(
    cancel_button: QPushButton,
    action_button: QPushButton,
    *,
    action_object_name: str,
    action_icon_svg: str,
    action_icon_color: str,
    glow_color: str,
    action_min_width: int,
) -> None:
    """Menerapkan ikon, ukuran, dan efek pendar pada pasangan tombol aksi."""
    cancel_button.setObjectName("secondaryButton")
    cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
    cancel_button.setMinimumHeight(40)
    cancel_button.setMinimumWidth(100)
    cancel_button.setIcon(_svg_icon(SVG_X, TEXT_MAIN, 16))
    cancel_button.setIconSize(QSize(14, 14))

    action_button.setObjectName(action_object_name)
    action_button.setCursor(Qt.CursorShape.PointingHandCursor)
    action_button.setMinimumHeight(40)
    action_button.setMinimumWidth(action_min_width)
    action_button.setIcon(_svg_icon(action_icon_svg, action_icon_color, 16, 2.6))
    action_button.setIconSize(QSize(15, 15))
    action_button.setDefault(True)
    _apply_glow(action_button, glow_color, blur=26, dy=4)


def _field_label(text: str, parent: QWidget) -> QLabel:
    """Membuat label judul kolom isian."""
    label = QLabel(text, parent)
    label.setObjectName("fieldLabel")
    return label


def _stylesheet(focus_color: str) -> str:
    """Mengembalikan lembar gaya dialog dengan warna fokus input tertentu."""
    return _KEY_DIALOG_STYLESHEET.replace("@FOCUS@", focus_color)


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
        self.setFixedWidth(450)

        self._error_label = QLabel("", self.content_widget)
        self._error_frame: QFrame | None = None
        self._strength_bar: QProgressBar | None = None
        self._strength_label: QLabel | None = None
        self._match_label: QLabel | None = None
        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._save_button = QPushButton("Simpan Kunci Baru", self.content_widget)

        self._setup_ui()
        self._connect_signals()
        self.content_widget.setStyleSheet(_stylesheet(NEON_AMBER))
        self._update_strength("")

    def _build_target_card(self) -> QFrame:
        """Membuat kartu identitas akun target berisi avatar inisial dan peran."""
        card = QFrame(self.content_widget)
        card.setObjectName("targetUserBanner")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        initial = (self._user_name.strip()[:1] or "?").upper()
        avatar = QLabel(initial, card)
        avatar.setObjectName("targetAvatar")
        avatar.setFixedSize(38, 38)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        caption = QLabel("TARGET AKUN", card)
        caption.setObjectName("targetCaption")
        name = QLabel(self._user_name, card)
        name.setObjectName("targetName")
        name.setWordWrap(True)
        text_col.addWidget(caption)
        text_col.addWidget(name)

        layout.addWidget(avatar)
        layout.addLayout(text_col, 1)

        if self._user_role:
            color = ROLE_META.get(self._user_role, (NEON_AMBER, ""))[0]
            role_chip = QLabel(card)
            role_chip.setText(self._user_role)
            role_chip.setStyleSheet(
                f"""
                QLabel {{
                    color: {color};
                    background-color: {_rgba(color, 0.12)};
                    border: 1px solid {_rgba(color, 0.5)};
                    border-radius: 9px;
                    padding: 3px 10px;
                    font-size: 10px;
                    font-weight: 800;
                }}
                """
            )
            layout.addWidget(role_chip, 0, Qt.AlignmentFlag.AlignVCenter)
        return card

    def _setup_ui(self) -> None:
        """Menyusun banner target akun, kolom kunci baru, dan tombol aksi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 18, 20, 20)
        main_layout.setSpacing(14)
        main_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        main_layout.addWidget(
            _build_header(
                self.content_widget,
                icon_svg=SVG_KEY_ROTATE,
                chip_text="KEAMANAN AKUN",
                title="Ganti Kunci Akses",
                subtitle="Kunci lama akan langsung tidak berlaku setelah "
                "kunci baru disimpan.",
                secure=False,
            )
        )
        main_layout.addWidget(self._build_target_card())

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(18, 16, 18, 18)
        form_layout.setSpacing(6)

        key_wrapper, self._new_key_input = _create_password_field(
            form_card,
            "Masukkan kunci akses baru",
            SVG_KEY,
        )

        strength_row = QHBoxLayout()
        strength_row.setContentsMargins(2, 2, 2, 0)
        strength_row.setSpacing(10)
        self._strength_bar = QProgressBar(form_card)
        self._strength_bar.setRange(0, 100)
        self._strength_bar.setTextVisible(False)
        self._strength_bar.setFixedHeight(6)
        self._strength_label = QLabel("Belum diisi", form_card)
        self._strength_label.setMinimumWidth(78)
        self._strength_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        strength_row.addWidget(self._strength_bar, 1)
        strength_row.addWidget(self._strength_label)

        confirm_wrapper, self._confirm_key_input = _create_password_field(
            form_card,
            "Ketik ulang kunci akses baru",
            SVG_LOCK,
        )

        self._match_label = QLabel("", form_card)
        self._match_label.hide()

        form_layout.addWidget(
            _field_label(
                f"Kunci Akses Baru (min. {MIN_ACCESS_KEY_LENGTH} karakter)",
                form_card,
            )
        )
        form_layout.addWidget(key_wrapper)
        form_layout.addLayout(strength_row)
        form_layout.addSpacing(8)
        form_layout.addWidget(_field_label("Konfirmasi Kunci Akses Baru", form_card))
        form_layout.addWidget(confirm_wrapper)
        form_layout.addWidget(self._match_label)
        main_layout.addWidget(form_card)

        self._error_frame = _build_error_frame(self.content_widget, self._error_label)
        main_layout.addWidget(self._error_frame)

        button_row = QHBoxLayout()
        button_row.setSpacing(10)
        button_row.addStretch(1)
        _style_buttons(
            self._cancel_button,
            self._save_button,
            action_object_name="warningSolidButton",
            action_icon_svg=SVG_CHECK,
            action_icon_color="#1A1020",
            glow_color="#F97316",
            action_min_width=170,
        )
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
        self._new_key_input.textChanged.connect(self._update_strength)
        self._new_key_input.textChanged.connect(self._update_match_hint)
        self._confirm_key_input.textChanged.connect(self._update_match_hint)

    def _update_strength(self, text: str) -> None:
        """Menampilkan indikator kekuatan kunci akses secara visual.

        Args:
            text: Isi kolom kunci akses baru saat ini.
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
            f"color: {c2 if value else TEXT_MUTED}; font-size: 11px; "
            "font-weight: 700; background: transparent;"
        )

    def _update_match_hint(self) -> None:
        """Menampilkan petunjuk kecocokan kunci akses baru dan konfirmasinya."""
        if self._match_label is None:
            return
        confirm_val = self._confirm_key_input.text().strip()
        if not confirm_val:
            if self._match_label.isVisible():
                self._match_label.hide()
                _refit_dialog(self)
            return
        if confirm_val == self._new_key_input.text().strip():
            self._match_label.setText("✓  Kunci akses cocok")
            color = NEON_GREEN
        else:
            self._match_label.setText("✕  Kunci akses belum cocok")
            color = NEON_PINK
        self._match_label.setStyleSheet(
            f"color: {color}; font-size: 11px; font-weight: 600; "
            "padding: 2px 2px 0 2px; background: transparent;"
        )
        if not self._match_label.isVisible():
            self._match_label.show()
            _refit_dialog(self)

    def _show_error(self, message: str) -> None:
        """Menampilkan pesan kesalahan validasi pada label eror.

        Args:
            message: Teks pesan kesalahan.
        """
        self._error_label.setText(message)
        if self._error_frame is not None:
            self._error_frame.show()
            _refit_dialog(self)

    def _clear_error(self) -> None:
        """Menyembunyikan label kesalahan saat pengguna mengubah teks."""
        if self._error_frame is not None and self._error_frame.isVisible():
            self._error_label.clear()
            self._error_frame.hide()
            _refit_dialog(self)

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
        self.setFixedWidth(430)

        self._error_label = QLabel("", self.content_widget)
        self._error_frame: QFrame | None = None
        self._cancel_button = QPushButton("Batal", self.content_widget)
        self._verify_button = QPushButton("Verifikasi", self.content_widget)

        self._setup_ui()
        self._connect_signals()
        self.content_widget.setStyleSheet(_stylesheet(NEON_VIOLET))

    def _build_scope_card(self, parent: QWidget) -> QFrame:
        """Membuat kartu ringkas daftar halaman yang akan dibuka."""
        card = QFrame(parent)
        card.setObjectName("scopeCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        title = QLabel("HALAMAN YANG AKAN DIBUKA", card)
        title.setObjectName("scopeTitle")
        layout.addWidget(title)

        for svg, color, text in (
            (SVG_USERS, NEON_VIOLET, "Pengaturan Pengguna"),
            (SVG_DATABASE, NEON_CYAN, "Backup Database"),
        ):
            row = QHBoxLayout()
            row.setSpacing(8)
            icon = QLabel(card)
            icon.setFixedSize(16, 16)
            icon.setPixmap(_svg_pixmap(_svg_markup(svg, color), 16))
            label = QLabel(text, card)
            label.setObjectName("scopeItem")
            row.addWidget(icon)
            row.addWidget(label, 1)
            layout.addLayout(row)
        return card

    def _setup_ui(self) -> None:
        """Menyusun instruksi otorisasi, kolom kunci Super User, dan tombol aksi."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 18, 20, 20)
        main_layout.setSpacing(14)
        main_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        main_layout.addWidget(
            _build_header(
                self.content_widget,
                icon_svg=SVG_SHIELD_LOCK,
                chip_text="AREA TERBATAS",
                title="Verifikasi Super User",
                subtitle="Masukkan kunci akses akun SUPERUSER aktif untuk "
                "membuka halaman Pengaturan Pengguna dan Backup Database.",
                secure=True,
            )
        )

        form_card = QFrame(self.content_widget)
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(18, 16, 18, 18)
        form_layout.setSpacing(6)

        key_wrapper, self._key_input = _create_password_field(
            form_card,
            "Masukkan kunci akses Super User",
            SVG_SHIELD_CHECK,
        )
        self._key_input.setMinimumHeight(42)

        form_layout.addWidget(_field_label("Kunci Akses Super User", form_card))
        form_layout.addWidget(key_wrapper)
        form_layout.addSpacing(10)
        form_layout.addWidget(self._build_scope_card(form_card))
        main_layout.addWidget(form_card)

        self._error_frame = _build_error_frame(self.content_widget, self._error_label)
        main_layout.addWidget(self._error_frame)

        button_row = QHBoxLayout()
        button_row.setSpacing(10)
        button_row.addStretch(1)
        _style_buttons(
            self._cancel_button,
            self._verify_button,
            action_object_name="primaryButton",
            action_icon_svg=SVG_SHIELD_CHECK,
            action_icon_color="#FFFFFF",
            glow_color="#7C3AED",
            action_min_width=136,
        )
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
        if self._error_frame is not None and self._error_frame.isVisible():
            self._error_label.clear()
            self._error_frame.hide()
            _refit_dialog(self)

    def _handle_verify(self) -> None:
        """Memastikan kunci akses terisi sebelum mengirimkan hasil dialog."""
        key_val = self._key_input.text().strip()
        if not key_val:
            self._error_label.setText("Kunci akses Super User tidak boleh kosong.")
            if self._error_frame is not None:
                self._error_frame.show()
                _refit_dialog(self)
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