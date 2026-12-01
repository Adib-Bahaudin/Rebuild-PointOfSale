"""Modul antarmuka halaman aktivasi lisensi / login pengguna berbasis PySide6.

Menyediakan tampilan gelap modern bertema neon-gradien dengan ikon SVG vektor,
kartu login bergaya glass/elevated, serta input Access Key kustom tanpa mengubah
logika autentikasi aplikasi.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from config import get_asset_path
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QRadialGradient,
    QShortcut,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)


SVG_BRAND_SHIELD = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">'
    '<defs>'
    '<linearGradient id="bgGrad" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#06B6D4"/>'
    '<stop offset="50%" stop-color="#3B82F6"/>'
    '<stop offset="100%" stop-color="#A855F7"/>'
    '</linearGradient>'
    '</defs>'
    '<rect x="6" y="6" width="52" height="52" rx="16" fill="#0B1325" stroke="url(#bgGrad)" stroke-width="2.2"/>'
    '<path d="M32 16L45 21.5V31.5C45 40 39.4 46.8 32 49.5C24.6 46.8 19 40 19 31.5V21.5L32 16Z" '
    'fill="url(#bgGrad)" fill-opacity="0.16" stroke="url(#bgGrad)" stroke-width="2" stroke-linejoin="round"/>'
    '<circle cx="32" cy="30" r="3.5" stroke="#38BDF8" stroke-width="2"/>'
    '<path d="M32 33.5V39" stroke="#A855F7" stroke-width="2.2" stroke-linecap="round"/>'
    '</svg>'
)

SVG_KEY_INPUT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="7.5" cy="15.5" r="4.5"/>'
    '<path d="m21 2-9.6 9.6"/>'
    '<path d="m15.5 7.5 3 3L22 7l-3-3"/>'
    '</svg>'
)

SVG_EYE_FALLBACK_OPEN = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/>'
    '<circle cx="12" cy="12" r="3"/>'
    '</svg>'
)

SVG_EYE_FALLBACK_CLOSED = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/>'
    '<path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"/>'
    '<path d="M6.61 6.61A13.526 13.526 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61"/>'
    '<line x1="2" y1="2" x2="22" y2="22"/>'
    '</svg>'
)

SVG_LOGIN_ARROW = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/>'
    '<polyline points="10 17 15 12 10 7"/>'
    '<line x1="15" y1="12" x2="3" y2="12"/>'
    '</svg>'
)

SVG_SPARKLE_KEY = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.9L12 3Z"/>'
    '<path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>'
    '</svg>'
)

SVG_STATUS_PULSE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
    '<circle cx="8" cy="8" r="6" fill="{color}" fill-opacity="0.28"/>'
    '<circle cx="8" cy="8" r="3" fill="{color}"/>'
    '</svg>'
)

SVG_FOOTER_SHIELD = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/>'
    '<path d="m9 12 2 2 4-4"/>'
    '</svg>'
)


@dataclass(frozen=True)
class VisibilityIconConfig:
    """Menyimpan konfigurasi path ikon untuk fitur visibilitas Access Key.

    Attributes:
        normal: Lokasi file ikon ketika karakter tersembunyi (default).
        pressed: Lokasi file ikon ketika tombol ditekan dan karakter ditampilkan.
    """

    normal: Path
    pressed: Path


class AccessKeyInput(QFrame):
    """Komponen antarmuka kustom untuk kolom input Access Key.

    Menggabungkan ikon kunci SVG, QLineEdit, dan QPushButton visibilitas
    di dalam satu QFrame bergaya gelap modern dengan aksen fokus neon.
    """

    def __init__(
        self, icon_config: VisibilityIconConfig, parent: Optional[QWidget] = None
    ) -> None:
        """Menginisialisasi komponen input Access Key beserta interaksi visibilitasnya.

        Args:
            icon_config: Objek VisibilityIconConfig yang berisi path ikon custom.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._icon_config: VisibilityIconConfig = icon_config

        self.setFixedHeight(48)
        self.setObjectName("AccessKeyContainer")
        self.setStyleSheet(
            """
            QFrame#AccessKeyContainer {
                background-color: #091020;
                border: 1.5px solid #1E293B;
                border-radius: 11px;
            }
            QFrame#AccessKeyContainer:hover {
                border: 1.5px solid #334155;
                background-color: #0B1426;
            }
            QFrame#AccessKeyContainer:focus-within {
                border: 1.5px solid #38BDF8;
                background-color: #0C162B;
            }
            """
        )

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(14, 0, 8, 0)
        self._layout.setSpacing(10)

        self.leading_icon = QLabel(self)
        self.leading_icon.setFixedSize(QSize(20, 20))
        self.leading_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.leading_icon.setPixmap(
            render_svg_pixmap(SVG_KEY_INPUT.replace("{color}", "#38BDF8"), size=17)
        )
        self.leading_icon.setStyleSheet("background: transparent; border: none;")

        self.input_field = QLineEdit(self)
        self.input_field.setPlaceholderText("Masukkan Access Key Anda...")
        self.input_field.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_field.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        self.input_field.setStyleSheet(
            """
            QLineEdit {
                background-color: transparent;
                border: none;
                color: #F1F5F9;
                font-size: 14px;
                font-weight: 500;
                selection-background-color: #0284C7;
                selection-color: #FFFFFF;
            }
            """
        )

        self.visibility_button = QPushButton(self)
        self.visibility_button.setFixedSize(QSize(32, 32))
        self.visibility_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.visibility_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.visibility_button.setStyleSheet(
            """
            QPushButton {
                background-color: rgba(148, 163, 184, 0.08);
                border: 1px solid rgba(148, 163, 184, 0.14);
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: rgba(56, 189, 248, 0.16);
                border: 1px solid rgba(56, 189, 248, 0.35);
            }
            QPushButton:pressed {
                background-color: rgba(56, 189, 248, 0.25);
            }
            """
        )

        self._layout.addWidget(self.leading_icon)
        self._layout.addWidget(self.input_field)
        self._layout.addWidget(self.visibility_button)

        self._apply_icon(self._icon_config.normal, is_pressed=False)
        self._connect_signals()

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal tombol dengan logika visibilitas karakter."""
        self.visibility_button.pressed.connect(self._show_key)
        self.visibility_button.released.connect(self._hide_key)

    def _apply_icon(self, icon_path: Path, is_pressed: bool = False) -> None:
        """Menerapkan ikon ke tombol berdasarkan path yang diberikan atau SVG fallback.

        Args:
            icon_path: Path menuju file aset ikon.
            is_pressed: Status apakah tombol sedang ditekan.
        """
        resolved_path = icon_path.expanduser().resolve()
        if resolved_path.exists() and resolved_path.is_file():
            self.visibility_button.setIcon(QIcon(str(resolved_path)))
            self.visibility_button.setIconSize(QSize(18, 18))
            self.visibility_button.setText("")
        else:
            fallback_svg = SVG_EYE_FALLBACK_OPEN if is_pressed else SVG_EYE_FALLBACK_CLOSED
            self.visibility_button.setIcon(
                build_svg_icon(fallback_svg, color="#94A3B8", size=17)
            )
            self.visibility_button.setIconSize(QSize(17, 17))
            self.visibility_button.setText("")

    def _show_key(self) -> None:
        """Menampilkan karakter input dan mengubah status ikon menjadi pressed."""
        self.input_field.setEchoMode(QLineEdit.EchoMode.Normal)
        self._apply_icon(self._icon_config.pressed, is_pressed=True)

    def _hide_key(self) -> None:
        """Menyembunyikan karakter input dan mengembalikan status ikon menjadi normal."""
        self.input_field.setEchoMode(QLineEdit.EchoMode.Password)
        self._apply_icon(self._icon_config.normal, is_pressed=False)

    def get_key(self) -> str:
        """Mengambil teks Access Key yang telah dimasukkan oleh pengguna.

        Returns:
            String yang berisi Access Key.
        """
        return self.input_field.text().strip()

    def clear_key(self) -> None:
        """Mengosongkan kolom input Access Key dan mengembalikan mode tersembunyi."""
        self.input_field.clear()
        self._hide_key()


class LoginContent(QFrame):
    """Kartu utama antarmuka login dengan aksen neon, ikon SVG, dan efek elevasi.

    Menampung lencana brand, judul, kolom input Access Key, tombol aksi utama,
    serta tombol bantuan sekunder.
    """

    login_requested = Signal(str)
    create_key_requested = Signal()

    def __init__(
        self, icon_config: VisibilityIconConfig, parent: Optional[QWidget] = None
    ) -> None:
        """Menginisialisasi layout dan komponen form login.

        Args:
            icon_config: Konfigurasi ikon untuk komponen input key.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("LoginCard")
        self.setFixedWidth(420)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            """
            QFrame#LoginCard {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0F172A,
                    stop:0.55 #111C33,
                    stop:1 #131B2E
                );
                border: 1px solid rgba(56, 189, 248, 0.24);
                border-radius: 20px;
            }
            """
        )

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(48)
        shadow.setOffset(0, 14)
        shadow.setColor(QColor(6, 182, 212, 45))
        self.setGraphicsEffect(shadow)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(32, 28, 32, 28)
        self._layout.setSpacing(14)

        self._setup_top_accent_bar()
        self._setup_headers()

        input_caption = QLabel("ACCESS KEY", self)
        input_caption.setStyleSheet(
            """
            QLabel {
                color: #94A3B8;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1.2px;
                background: transparent;
                border: none;
            }
            """
        )

        self.key_input = AccessKeyInput(icon_config=icon_config, parent=self)
        self._setup_buttons()

        self._layout.addWidget(self._accent_bar)
        self._layout.addSpacing(4)
        self._layout.addWidget(self.brand_icon_label, alignment=Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self._status_pill, alignment=Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self.title_label)
        self._layout.addWidget(self.subtitle_label)
        self._layout.addSpacing(10)
        self._layout.addWidget(input_caption)
        self._layout.addWidget(self.key_input)
        self._layout.addSpacing(6)
        self._layout.addWidget(self.login_button)
        self._layout.addWidget(self.create_key_button)

        self._connect_signals()

    def _setup_top_accent_bar(self) -> None:
        """Membuat garis aksen gradien neon tipis di bagian atas kartu."""
        self._accent_bar = QFrame(self)
        self._accent_bar.setFixedHeight(3)
        self._accent_bar.setStyleSheet(
            """
            QFrame {
                border: none;
                border-radius: 1px;
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4,
                    stop:0.5 #3B82F6,
                    stop:1 #A855F7
                );
            }
            """
        )

    def _setup_headers(self) -> None:
        """Membangun ikon brand SVG, badge status, judul, dan subjudul form login."""
        self.brand_icon_label = QLabel(self)
        self.brand_icon_label.setFixedSize(QSize(64, 64))
        self.brand_icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.brand_icon_label.setPixmap(render_svg_pixmap(SVG_BRAND_SHIELD, size=64))
        self.brand_icon_label.setStyleSheet("background: transparent; border: none;")

        self._status_pill = QFrame(self)
        self._status_pill.setStyleSheet(
            """
            QFrame {
                background-color: rgba(6, 182, 212, 0.12);
                border: 1px solid rgba(56, 189, 248, 0.28);
                border-radius: 12px;
            }
            """
        )
        pill_layout = QHBoxLayout(self._status_pill)
        pill_layout.setContentsMargins(10, 4, 12, 4)
        pill_layout.setSpacing(6)

        pulse_dot = QLabel(self._status_pill)
        pulse_dot.setFixedSize(QSize(12, 12))
        pulse_dot.setPixmap(
            render_svg_pixmap(SVG_STATUS_PULSE.replace("{color}", "#00F5D4"), size=12)
        )
        pulse_dot.setStyleSheet("background: transparent; border: none;")

        pill_text = QLabel("BAROKAH POS  •  SECURE ACCESS", self._status_pill)
        pill_text.setStyleSheet(
            """
            QLabel {
                color: #7DD3FC;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.9px;
                background: transparent;
                border: none;
            }
            """
        )
        pill_layout.addWidget(pulse_dot)
        pill_layout.addWidget(pill_text)

        self.title_label = QLabel("License Activation", self)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet(
            """
            QLabel {
                color: #F8FAFC;
                font-size: 24px;
                font-weight: 800;
                letter-spacing: 0.3px;
                background: transparent;
                border: none;
            }
            """
        )

        self.subtitle_label = QLabel(
            "Masukkan Access Key Anda untuk membuka sistem kasir", self
        )
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setStyleSheet(
            """
            QLabel {
                color: #94A3B8;
                font-size: 13px;
                font-weight: 400;
                background: transparent;
                border: none;
            }
            """
        )

    def _setup_buttons(self) -> None:
        """Membangun tombol aksi utama dan sekunder dengan gaya gradien neon serta ikon SVG."""
        self.login_button = QPushButton("  Verify & Login", self)
        self.login_button.setFixedHeight(48)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.setIcon(
            build_svg_icon(SVG_LOGIN_ARROW, color="#FFFFFF", size=18)
        )
        self.login_button.setIconSize(QSize(18, 18))
        self.login_button.setStyleSheet(
            """
            QPushButton {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4,
                    stop:0.5 #3B82F6,
                    stop:1 #8B5CF6
                );
                color: #FFFFFF;
                border: 1px solid rgba(125, 211, 252, 0.35);
                border-radius: 11px;
                font-size: 14px;
                font-weight: 700;
                letter-spacing: 0.3px;
            }
            QPushButton:hover {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #22D3EE,
                    stop:0.5 #60A5FA,
                    stop:1 #A78BFA
                );
                border: 1px solid rgba(186, 230, 253, 0.6);
            }
            QPushButton:pressed {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0891B2,
                    stop:0.5 #2563EB,
                    stop:1 #7C3AED
                );
            }
            """
        )

        self.create_key_button = QPushButton("  Get Access Key", self)
        self.create_key_button.setFixedHeight(40)
        self.create_key_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.create_key_button.setIcon(
            build_svg_icon(SVG_SPARKLE_KEY, color="#38BDF8", size=16)
        )
        self.create_key_button.setIconSize(QSize(16, 16))
        self.create_key_button.setStyleSheet(
            """
            QPushButton {
                background-color: rgba(30, 41, 59, 0.45);
                color: #7DD3FC;
                border: 1px solid rgba(56, 189, 248, 0.18);
                border-radius: 10px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.45);
                color: #BAE6FD;
            }
            QPushButton:pressed {
                background-color: rgba(56, 189, 248, 0.24);
            }
            """
        )

    def _connect_signals(self) -> None:
        """Menghubungkan klik tombol dan shortcut Enter/Numpad Enter ke sinyal publik."""
        self.login_button.clicked.connect(
            lambda: self.login_requested.emit(self.key_input.get_key())
        )
        self.create_key_button.clicked.connect(self.create_key_requested.emit)

        self._return_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Return), self)
        self._return_shortcut.activated.connect(self.login_button.click)

        self._enter_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Enter), self)
        self._enter_shortcut.activated.connect(self.login_button.click)


class LoginFooter(QWidget):
    """Menampilkan informasi ringkas dan lencana keamanan pada bagian bawah halaman login."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """Menginisialisasi layout footer berisi ikon keamanan dan dua baris teks.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 22)
        self._layout.setSpacing(6)

        info_row = QHBoxLayout()
        info_row.setContentsMargins(0, 0, 0, 0)
        info_row.setSpacing(6)
        info_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        shield_icon = QLabel(self)
        shield_icon.setFixedSize(QSize(14, 14))
        shield_icon.setPixmap(
            render_svg_pixmap(SVG_FOOTER_SHIELD.replace("{color}", "#38BDF8"), size=14)
        )
        shield_icon.setStyleSheet("background: transparent; border: none;")

        self.info_label = QLabel(
            "Point Of Sale - Gratis Tidak Diperjual Belikan", self
        )
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.info_label.setStyleSheet(
            """
            QLabel {
                color: #94A3B8;
                font-size: 11.5px;
                font-weight: 500;
                background: transparent;
                border: none;
            }
            """
        )

        info_row.addWidget(shield_icon)
        info_row.addWidget(self.info_label)

        self.copyright_label = QLabel(
            "© 2026 Barokah Copy & Printing. All rights reserved.", self
        )
        self.copyright_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.copyright_label.setStyleSheet(
            """
            QLabel {
                color: #64748B;
                font-size: 11px;
                font-weight: 400;
                background: transparent;
                border: none;
            }
            """
        )

        self._layout.addLayout(info_row)
        self._layout.addWidget(self.copyright_label)


class LoginPage(QWidget):
    """Halaman utama Login yang menggabungkan latar gradien neon, kartu form, dan footer.

    Dirancang agar kompatibel penuh saat disisipkan ke dalam CustomTitleBar
    melalui metode set_content_widget.
    """

    login_requested = Signal(str)
    create_key_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """Mengonfigurasi hierarki visual halaman login secara keseluruhan.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("LoginPage { background-color: #080E1D; }")

        icon_config = VisibilityIconConfig(
            normal=get_asset_path("icons/eye_normal.svg"),
            pressed=get_asset_path("icons/eye_pressed.svg"),
        )

        self._main_layout = QVBoxLayout(self)
        self._main_layout.setContentsMargins(24, 16, 24, 0)
        self._main_layout.setSpacing(0)

        self.content_container = LoginContent(icon_config=icon_config, parent=self)
        self.footer_container = LoginFooter(parent=self)

        self.content_container.login_requested.connect(self.login_requested.emit)
        self.content_container.create_key_requested.connect(
            self.create_key_requested.emit
        )

        top_spacer = QSpacerItem(
            20, 36, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding
        )
        bottom_spacer = QSpacerItem(
            20, 36, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding
        )

        content_center_layout = QHBoxLayout()
        content_center_layout.addStretch()
        content_center_layout.addWidget(self.content_container)
        content_center_layout.addStretch()

        self._main_layout.addItem(top_spacer)
        self._main_layout.addLayout(content_center_layout)
        self._main_layout.addItem(bottom_spacer)
        self._main_layout.addWidget(self.footer_container)

    def clear_input(self) -> None:
        """Mengosongkan input Access Key dan memfokuskan kembali kolom input."""
        self.content_container.key_input.clear_key()
        self.content_container.key_input.input_field.setFocus()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar belakang gelap dengan pendaran gradien neon dan pola grid halus."""
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(self.rect())
        base_grad = QLinearGradient(0, 0, rect.width(), rect.height())
        base_grad.setColorAt(0.0, QColor("#070C18"))
        base_grad.setColorAt(0.5, QColor("#0A1124"))
        base_grad.setColorAt(1.0, QColor("#0B0F20"))
        painter.fillRect(rect, QBrush(base_grad))

        cyan_glow = QRadialGradient(
            QPointF(rect.width() * 0.22, rect.height() * 0.22),
            max(rect.width(), rect.height()) * 0.48,
        )
        cyan_glow.setColorAt(0.0, QColor(6, 182, 212, 42))
        cyan_glow.setColorAt(0.55, QColor(59, 130, 246, 16))
        cyan_glow.setColorAt(1.0, QColor(6, 182, 212, 0))
        painter.fillRect(rect, QBrush(cyan_glow))

        purple_glow = QRadialGradient(
            QPointF(rect.width() * 0.78, rect.height() * 0.78),
            max(rect.width(), rect.height()) * 0.5,
        )
        purple_glow.setColorAt(0.0, QColor(168, 85, 247, 40))
        purple_glow.setColorAt(0.55, QColor(236, 72, 153, 14))
        purple_glow.setColorAt(1.0, QColor(168, 85, 247, 0))
        painter.fillRect(rect, QBrush(purple_glow))

        dot_pen = QPen(QColor(148, 163, 184, 18), 1.4)
        painter.setPen(dot_pen)
        step = 34
        for x in range(18, int(rect.width()), step):
            for y in range(18, int(rect.height()), step):
                painter.drawPoint(x, y)

        arc_pen = QPen(QColor(56, 189, 248, 22), 1.2)
        painter.setPen(arc_pen)
        arc_path = QPainterPath()
        arc_path.moveTo(0, rect.height() * 0.72)
        arc_path.cubicTo(
            rect.width() * 0.28,
            rect.height() * 0.62,
            rect.width() * 0.65,
            rect.height() * 0.92,
            rect.width(),
            rect.height() * 0.78,
        )
        painter.drawPath(arc_path)
        painter.end()
