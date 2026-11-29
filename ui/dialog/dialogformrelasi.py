"""Dialog formulir tambah/ubah profil dan konfirmasi arsip Pelanggan/Supplier."""

from __future__ import annotations

import html
from typing import Literal

from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.relasi_backend import (
    ArchiveImpactDTO,
    RelationInputDTO,
    RelationProfileDTO,
)
from util.customdialog import CustomDialog, DialogTitleBarConfig
from util.helper.formatrupiah import format_rupiah
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap

RelationType = Literal["customer", "supplier"]

# ---------------------------------------------------------------------------
# Palet warna (Catppuccin Mocha, selaras dengan default CustomDialog)
# ---------------------------------------------------------------------------
_BASE = "#1E1E2E"
_MANTLE = "#181825"
_CRUST = "#11111B"
_SURFACE0 = "#313244"
_SURFACE1 = "#45475A"
_SURFACE2 = "#585B70"
_OVERLAY1 = "#7F849C"
_SUBTEXT = "#A6ADC8"
_TEXT = "#CDD6F4"
_BLUE = "#89B4FA"
_LAVENDER = "#B4BEFE"
_MAUVE = "#CBA6F7"
_TEAL = "#94E2D5"
_PEACH = "#FAB387"
_GREEN = "#A6E3A1"
_YELLOW = "#F9E2AF"
_RED = "#F38BA8"
_MAROON = "#EBA0AC"

_TITLEBAR_CONFIG = DialogTitleBarConfig(
    titlebar_color=_MANTLE,
    title_text_color=_TEXT,
    border_color=_SURFACE0,
    background_color=_BASE,
)

# ---------------------------------------------------------------------------
# Ikon SVG inline (gaya outline)
# ---------------------------------------------------------------------------
_SVG_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
    'stroke-linejoin="round">{body}</svg>'
)
_ICON_USER = (
    '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>'
    '<circle cx="12" cy="7" r="4"/>'
)
_ICON_STORE = (
    '<path d="M3 9l1.6-5.2A1.2 1.2 0 0 1 5.75 3h12.5a1.2 1.2 0 0 1 1.15.8L21 9"/>'
    '<path d="M3 9h18v1.5a2.5 2.5 0 0 1-4.5 1.5 2.5 2.5 0 0 1-4.5 0 '
    '2.5 2.5 0 0 1-4.5 0A2.5 2.5 0 0 1 3 10.5z"/>'
    '<path d="M5 12.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-7.5"/>'
    '<path d="M10 21v-4.5a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1V21"/>'
)
_ICON_ID = (
    '<rect x="3" y="4" width="18" height="16" rx="2"/>'
    '<circle cx="9" cy="10" r="2"/>'
    '<path d="M15 8h2M15 12h2M7 16h10"/>'
)
_ICON_PHONE = (
    '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 '
    "19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3"
    "a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91"
    "a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7"
    'A2 2 0 0 1 22 16.92z"/>'
)
_ICON_PIN = (
    '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/>'
    '<circle cx="12" cy="10" r="3"/>'
)
_ICON_POWER = '<path d="M12 2v10"/><path d="M18.4 6.6a9 9 0 1 1-12.77.04"/>'
_ICON_ALERT = (
    '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16'
    'a2 2 0 0 0 1.73-3Z"/>'
    '<path d="M12 9v4"/><path d="M12 17h.01"/>'
)
_ICON_ALERT_CIRCLE = (
    '<circle cx="12" cy="12" r="10"/>'
    '<path d="M12 8v4"/><path d="M12 16h.01"/>'
)
_ICON_ARCHIVE = (
    '<rect x="2" y="3" width="20" height="5" rx="1"/>'
    '<path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/>'
    '<path d="M10 12h4"/>'
)
_ICON_RESTORE = (
    '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
    '<path d="M3 3v5h5"/>'
)
_ICON_SHIELD = (
    '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6'
    'a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5'
    'a1 1 0 0 1 1 1z"/>'
    '<path d="m9 12 2 2 4-4"/>'
)
_ICON_INFO = (
    '<circle cx="12" cy="12" r="10"/>'
    '<path d="M12 16v-4"/><path d="M12 8h.01"/>'
)
_ICON_CHECK = '<path d="M20 6 9 17l-5-5"/>'
_ICON_CLOSE = '<path d="M18 6 6 18"/><path d="M6 6l12 12"/>'


def _svg(body: str, color: str, stroke: float) -> str:
    """Menyusun dokumen SVG lengkap dari potongan ikon.

    Args:
        body: Isi elemen SVG tanpa tag <svg>.
        color: Warna garis ikon.
        stroke: Ketebalan garis ikon.

    Returns:
        String SVG lengkap.
    """
    return _SVG_TEMPLATE.format(color=color, stroke=stroke, body=body)


def _pix(body: str, color: str, size: int, stroke: float = 2.0) -> QPixmap:
    """Merender ikon SVG menjadi QPixmap HiDPI melalui svg_helper aplikasi.

    Args:
        body: Isi elemen SVG tanpa tag <svg>.
        color: Warna garis ikon.
        size: Ukuran logis ikon.
        stroke: Ketebalan garis ikon.

    Returns:
        QPixmap ikon.
    """
    return render_svg_pixmap(_svg(body, color, stroke), size=size, dpr=3.0)


def _icon(body: str, color: str, size: int, stroke: float = 2.0):  # noqa: ANN202
    """Membuat QIcon dari ikon SVG melalui svg_helper aplikasi.

    Args:
        body: Isi elemen SVG tanpa tag <svg>.
        color: Warna garis ikon.
        size: Ukuran logis ikon.
        stroke: Ketebalan garis ikon.

    Returns:
        QIcon ikon.
    """
    return build_svg_icon(_svg(body, color, stroke), size=size, dpr=3.0)


def _alpha(hex_color: str, alpha_hex: str) -> str:
    """Mengubah warna #RRGGBB menjadi #AARRGGBB untuk QSS.

    Args:
        hex_color: Warna dasar format #RRGGBB.
        alpha_hex: Nilai alpha dua digit heksadesimal, misal "26".

    Returns:
        String warna format #AARRGGBB.
    """
    return f"#{alpha_hex}{hex_color.lstrip('#')}"


def _icon_label(parent: QWidget, body: str, color: str, size: int) -> QLabel:
    """Membuat QLabel transparan berisi ikon SVG.

    Args:
        parent: Widget induk.
        body: Potongan SVG ikon.
        color: Warna ikon.
        size: Ukuran ikon.

    Returns:
        QLabel berisi ikon.
    """
    label = QLabel(parent)
    label.setPixmap(_pix(body, color, size))
    label.setStyleSheet("background: transparent; border: none;")
    return label


def _repolish(widget: QWidget) -> None:
    """Memaksa QSS diterapkan ulang setelah properti dinamis berubah.

    Args:
        widget: Widget yang akan di-repolish.
    """
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def _make_badge(parent: QWidget, icon: str, start: str, end: str, glow: QColor) -> QLabel:
    """Membuat badge ikon bergradasi dengan efek glow untuk header.

    Args:
        parent: Widget induk.
        icon: Potongan SVG ikon.
        start: Warna awal gradasi.
        end: Warna akhir gradasi.
        glow: Warna bayangan glow.

    Returns:
        QLabel badge.
    """
    badge = QLabel(parent)
    badge.setFixedSize(52, 52)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setStyleSheet(
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
        f"stop:0 {start}, stop:1 {end}); border-radius: 14px;"
    )
    badge.setPixmap(_pix(icon, _CRUST, 26, stroke=2.1))
    effect = QGraphicsDropShadowEffect(badge)
    effect.setBlurRadius(26)
    effect.setOffset(0, 4)
    effect.setColor(glow)
    badge.setGraphicsEffect(effect)
    return badge


def _header_card_style(start: str, end: str) -> str:
    """Menyusun QSS kartu header bergradasi tembus pandang.

    Args:
        start: Warna aksen awal.
        end: Warna aksen akhir.

    Returns:
        String QSS untuk QFrame#headerCard.
    """
    return (
        "QFrame#headerCard {"
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
        f"stop:0 {_alpha(start, '2E')}, stop:0.6 {_alpha(end, '20')}, "
        f"stop:1 {_alpha(end, '0F')});"
        f"border: 1px solid {_alpha(start, '4D')};"
        "border-radius: 14px; }"
    )


def _primary_btn_style(start: str, end: str) -> str:
    """Menyusun QSS tombol utama bergradasi sesuai aksen dialog.

    Args:
        start: Warna awal gradasi.
        end: Warna akhir gradasi.

    Returns:
        String QSS untuk QPushButton#primaryBtn.
    """
    hover_start = QColor(start).lighter(112).name()
    hover_end = QColor(end).lighter(112).name()
    press_start = QColor(start).darker(115).name()
    press_end = QColor(end).darker(115).name()
    return (
        "QPushButton#primaryBtn {"
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        f"stop:0 {start}, stop:1 {end}); }}"
        "QPushButton#primaryBtn:hover {"
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        f"stop:0 {hover_start}, stop:1 {hover_end}); }}"
        "QPushButton#primaryBtn:pressed {"
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        f"stop:0 {press_start}, stop:1 {press_end}); }}"
    )


class _ToggleSwitch(QCheckBox):
    """QCheckBox yang digambar sebagai sakelar geser (toggle switch).

    Tetap merupakan QCheckBox sehingga isChecked/setChecked/toggled tidak berubah.
    """

    _TRACK_W = 40
    _TRACK_H = 22
    _GAP = 10

    def __init__(self, text: str, accent: str, parent: QWidget | None = None) -> None:
        """Menginisialisasi sakelar.

        Args:
            text: Teks di samping sakelar.
            accent: Warna track saat aktif.
            parent: Widget induk opsional.
        """
        super().__init__(text, parent)
        self._accent = QColor(accent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def sizeHint(self) -> QSize:
        """Mengembalikan ukuran yang cukup untuk track dan teks.

        Returns:
            Ukuran yang disarankan.
        """
        metrics = self.fontMetrics()
        width = self._TRACK_W + self._GAP + metrics.horizontalAdvance(self.text()) + 4
        return QSize(width, max(self._TRACK_H + 4, metrics.height() + 4))

    def minimumSizeHint(self) -> QSize:
        """Mengembalikan ukuran minimum sama dengan sizeHint.

        Returns:
            Ukuran minimum.
        """
        return self.sizeHint()

    def hitButton(self, pos: QPoint) -> bool:
        """Seluruh area widget dapat diklik untuk mengubah status.

        Args:
            pos: Posisi klik.

        Returns:
            True jika posisi berada di dalam widget.
        """
        return self.rect().contains(pos)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: ARG002
        """Menggambar track, knob, dan teks sakelar.

        Args:
            event: Event paint.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        checked = self.isChecked()

        top = (self.height() - self._TRACK_H) / 2
        track = QRectF(0.5, top + 0.5, self._TRACK_W - 1, self._TRACK_H - 1)
        if checked:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._accent)
        else:
            painter.setPen(QColor(_SURFACE2))
            painter.setBrush(QColor(_SURFACE0))
        painter.drawRoundedRect(track, self._TRACK_H / 2, self._TRACK_H / 2)

        knob_d = self._TRACK_H - 6
        knob_x = (self._TRACK_W - knob_d - 3) if checked else 3
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(_CRUST) if checked else QColor(_OVERLAY1))
        painter.drawEllipse(QRectF(knob_x, top + 3, knob_d, knob_d))

        if self.hasFocus():
            focus = QColor(self._accent)
            focus.setAlpha(110)
            painter.setPen(focus)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(track.adjusted(-2, -2, 2, 2), 13, 13)

        font = QFont(self.font())
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(_TEXT) if checked else QColor(_SUBTEXT))
        text_rect = QRectF(
            self._TRACK_W + self._GAP, 0, self.width() - self._TRACK_W - self._GAP, self.height()
        )
        painter.drawText(
            text_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self.text()
        )
        painter.end()


# ---------------------------------------------------------------------------
# QSS dialog (diterapkan pada content_widget agar tidak bocor ke title bar)
# ---------------------------------------------------------------------------
_DIALOG_QSS = f"""
QWidget#CustomDialogContent {{
    background-color: transparent;
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
}}

/* ---------- Header ---------- */
QLabel#headerKicker {{
    color: {_SUBTEXT};
    font-size: 10px;
    font-weight: 700;
    background: transparent;
}}
QLabel#headerTitle {{
    color: {_TEXT};
    font-size: 17px;
    font-weight: 700;
    background: transparent;
}}
QLabel#headerSubtitle {{
    color: {_SUBTEXT};
    font-size: 12px;
    background: transparent;
}}
QLabel#modeChip {{
    border-radius: 8px;
    padding: 1px 9px;
    font-size: 10px;
    font-weight: 800;
}}

/* ---------- Kartu form ---------- */
QFrame#formCard {{
    background-color: {_MANTLE};
    border: 1px solid {_SURFACE0};
    border-radius: 14px;
}}
QLabel#sectionTitle {{
    color: {_OVERLAY1};
    font-size: 11px;
    font-weight: 700;
    background: transparent;
}}
QFrame#sectionDivider {{
    background-color: {_SURFACE0};
    border: none;
    max-height: 1px;
    min-height: 1px;
}}
QLabel#fieldLabel {{
    color: {_TEXT};
    font-size: 12px;
    font-weight: 600;
    background: transparent;
}}
QLabel#chipRequired {{
    color: {_RED};
    background-color: #26F38BA8;
    border: 1px solid #59F38BA8;
    border-radius: 8px;
    padding: 1px 8px;
    font-size: 10px;
    font-weight: 700;
}}
QLabel#chipOptional {{
    color: {_TEAL};
    background-color: #1F94E2D5;
    border: 1px solid #4D94E2D5;
    border-radius: 8px;
    padding: 1px 8px;
    font-size: 10px;
    font-weight: 700;
}}

/* ---------- Input ---------- */
QLineEdit#fieldInput {{
    background-color: {_CRUST};
    color: {_TEXT};
    border: 1px solid {_SURFACE1};
    border-radius: 10px;
    padding: 0px 12px 0px 6px;
    font-size: 13px;
    selection-background-color: {_BLUE};
    selection-color: {_CRUST};
}}
QTextEdit#fieldText {{
    background-color: {_CRUST};
    color: {_TEXT};
    border: 1px solid {_SURFACE1};
    border-radius: 10px;
    padding: 6px 8px;
    font-size: 13px;
    selection-background-color: {_BLUE};
    selection-color: {_CRUST};
}}
QLineEdit#fieldInput:hover, QTextEdit#fieldText:hover {{
    border: 1px solid {_SURFACE2};
    background-color: #14141F;
}}
QLineEdit#fieldInput:focus, QTextEdit#fieldText:focus {{
    border: 1px solid {_BLUE};
    background-color: #161625;
}}
QLineEdit#fieldInput[invalid="true"] {{
    border: 1px solid {_RED};
    background-color: #1AF38BA8;
}}

/* ---------- Status aktif ---------- */
QFrame#statusRow {{
    background-color: {_CRUST};
    border: 1px solid {_SURFACE0};
    border-radius: 10px;
}}
QLabel#statusHint {{
    color: {_OVERLAY1};
    font-size: 11px;
    background: transparent;
}}

/* ---------- Pesan error ---------- */
QLabel#errorLabel {{
    color: {_RED};
    background-color: #1FF38BA8;
    border: 1px solid #59F38BA8;
    border-radius: 10px;
    padding: 9px 12px 9px 38px;
    font-size: 12px;
    font-weight: 600;
}}

/* ---------- Konfirmasi arsip ---------- */
QFrame#profileCard {{
    background-color: {_MANTLE};
    border: 1px solid {_SURFACE0};
    border-radius: 14px;
}}
QLabel#avatar {{
    border-radius: 21px;
    font-size: 16px;
    font-weight: 800;
}}
QLabel#profileName {{
    color: {_TEXT};
    font-size: 14px;
    font-weight: 700;
    background: transparent;
}}
QLabel#impactText {{
    color: {_SUBTEXT};
    font-size: 12px;
    background: transparent;
}}
QFrame#warnCard {{
    background-color: #14F9E2AF;
    border: 1px solid #40F9E2AF;
    border-left: 3px solid {_YELLOW};
    border-radius: 10px;
}}
QLabel#warnTitle {{
    color: {_YELLOW};
    font-size: 12px;
    font-weight: 800;
    background: transparent;
}}
QLabel#impactWarn {{
    color: {_TEXT};
    font-size: 12px;
    background: transparent;
}}
QFrame#statTile {{
    background-color: #33181825;
    border: 1px solid #3345475A;
    border-radius: 9px;
}}
QLabel#statValue {{
    font-size: 14px;
    font-weight: 800;
    background: transparent;
}}
QLabel#statLabel {{
    color: {_OVERLAY1};
    font-size: 10px;
    font-weight: 700;
    background: transparent;
}}
QFrame#safeCard {{
    background-color: #12A6E3A1;
    border: 1px solid #33A6E3A1;
    border-radius: 10px;
}}
QLabel#safeText {{
    color: {_SUBTEXT};
    font-size: 11px;
    background: transparent;
}}

/* ---------- Footer ---------- */
QLabel#footerHint {{
    color: {_OVERLAY1};
    font-size: 11px;
    background: transparent;
}}

/* ---------- Tombol ---------- */
QPushButton#secondaryBtn {{
    background-color: transparent;
    color: {_TEXT};
    border: 1px solid {_SURFACE1};
    border-radius: 10px;
    padding: 0px 18px;
    min-height: 38px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton#secondaryBtn:hover {{
    background-color: {_SURFACE0};
    border: 1px solid {_SURFACE2};
}}
QPushButton#secondaryBtn:pressed {{
    background-color: {_SURFACE1};
}}
QPushButton#primaryBtn {{
    color: {_CRUST};
    border: none;
    border-radius: 10px;
    padding: 0px 20px;
    min-height: 38px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#dangerBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {_RED}, stop:1 {_MAROON});
    color: {_CRUST};
    border: none;
    border-radius: 10px;
    padding: 0px 20px;
    min-height: 38px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#dangerBtn:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #F7A6BD, stop:1 #F2B8C1);
}}
QPushButton#dangerBtn:pressed {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #D9728F, stop:1 #CF8792);
}}
QPushButton#primaryBtn:focus, QPushButton#secondaryBtn:focus,
QPushButton#dangerBtn:focus {{
    outline: none;
}}
"""


class _LeadingIconPinner(QObject):
    """Menempatkan ikon di sisi kiri QLabel tanpa terpengaruh padding QSS.

    Layout di dalam QLabel ikut terdorong padding stylesheet sehingga ikon
    menimpa teks; posisi ikon karenanya diatur manual setiap kali label berubah ukuran.
    """

    def __init__(self, host: QLabel, icon: QLabel, left: int = 12) -> None:
        """Memasang ikon pada label induk.

        Args:
            host: Label yang memuat teks.
            icon: Label ikon (anak dari host).
            left: Jarak ikon dari tepi kiri host.
        """
        super().__init__(host)
        self._host = host
        self._icon = icon
        self._left = left
        host.installEventFilter(self)
        self._place()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Memposisikan ulang ikon saat label diubah ukuran atau ditampilkan.

        Args:
            watched: Objek yang dipantau.
            event: Event yang diterima.

        Returns:
            Selalu False agar event tetap diproses normal.
        """
        if watched is self._host and event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self._place()
        return False

    def _place(self) -> None:
        """Menempatkan ikon di tengah vertikal sisi kiri label."""
        y = max(0, (self._host.height() - self._icon.height()) // 2)
        self._icon.move(self._left, y)
        self._icon.raise_()


class RelationFormDialog(CustomDialog):
    """Dialog tambah atau edit profil pelanggan dan supplier."""

    def __init__(
        self,
        relation_type: RelationType,
        profile: RelationProfileDTO | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi dialog formulir pelanggan atau supplier.

        Args:
            relation_type: Jenis relasi ('customer' atau 'supplier').
            profile: Profil relasi jika mode edit, atau None jika tambah baru.
            parent: Widget induk opsional.
        """
        super().__init__(parent, titlebar_config=_TITLEBAR_CONFIG)
        self._relation_type = relation_type
        self._profile = profile
        entity = "Pelanggan" if relation_type == "customer" else "Supplier"
        is_edit = profile is not None

        # Aksen: pelanggan teal→hijau, supplier biru→ungu.
        if relation_type == "customer":
            accent, accent_end, head_icon = _TEAL, _GREEN, _ICON_USER
            glow = QColor(148, 226, 213, 110)
        else:
            accent, accent_end, head_icon = _BLUE, _MAUVE, _ICON_STORE
            glow = QColor(137, 180, 250, 120)

        self.setWindowTitle(f"{'Ubah' if is_edit else 'Tambah'} {entity}")
        self.setMinimumWidth(480)
        self.content_widget.setStyleSheet(
            _DIALOG_QSS
            + _header_card_style(accent, accent_end)
            + _primary_btn_style(accent, accent_end)
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(14)
        self.setLayout(layout)

        # ---------------- Header ----------------
        header = QFrame(self.content_widget)
        header.setObjectName("headerCard")
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(14, 14, 14, 14)
        header_row.setSpacing(14)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)

        kicker_row = QHBoxLayout()
        kicker_row.setSpacing(6)
        kicker = QLabel(f"DATA {entity.upper()}", header)
        kicker.setObjectName("headerKicker")
        mode_color = _PEACH if is_edit else _GREEN
        mode_chip = QLabel("MODE EDIT" if is_edit else "BARU", header)
        mode_chip.setObjectName("modeChip")
        mode_chip.setStyleSheet(
            f"color: {mode_color}; background-color: {_alpha(mode_color, '1F')};"
            f"border: 1px solid {_alpha(mode_color, '59')};"
        )
        kicker_row.addWidget(kicker)
        kicker_row.addWidget(mode_chip)
        kicker_row.addStretch(1)

        title_lbl = QLabel(f"{'Ubah Profil' if is_edit else 'Tambah'} {entity}", header)
        title_lbl.setObjectName("headerTitle")
        subtitle_lbl = QLabel(
            f"Lengkapi identitas {entity.lower()} untuk pencatatan transaksi.",
            header,
        )
        subtitle_lbl.setObjectName("headerSubtitle")
        subtitle_lbl.setWordWrap(True)
        title_col.addLayout(kicker_row)
        title_col.addWidget(title_lbl)
        title_col.addWidget(subtitle_lbl)

        header_row.addWidget(
            _make_badge(header, head_icon, accent, accent_end, glow),
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )
        header_row.addLayout(title_col, 1)
        layout.addWidget(header)

        # ---------------- Kartu form ----------------
        card = QFrame(self.content_widget)
        card.setObjectName("formCard")
        form_layout = QVBoxLayout(card)
        form_layout.setContentsMargins(16, 14, 16, 16)
        form_layout.setSpacing(14)

        section_row = QHBoxLayout()
        section_row.setSpacing(8)
        section_title = QLabel(f"INFORMASI {entity.upper()}", card)
        section_title.setObjectName("sectionTitle")
        section_row.addWidget(_icon_label(card, _ICON_ID, _OVERLAY1, 14))
        section_row.addWidget(section_title)
        section_row.addStretch(1)
        form_layout.addLayout(section_row)

        divider = QFrame(card)
        divider.setObjectName("sectionDivider")
        form_layout.addWidget(divider)

        self.name_input = QLineEdit(card)
        self.name_input.setObjectName("fieldInput")
        self.name_input.setFixedHeight(40)
        self.name_input.setPlaceholderText(f"Masukkan nama {entity.lower()}...")
        self.name_input.setClearButtonEnabled(True)
        self.name_input.addAction(
            _icon(head_icon, accent, 16), QLineEdit.ActionPosition.LeadingPosition
        )

        self.phone_input = QLineEdit(card)
        self.phone_input.setObjectName("fieldInput")
        self.phone_input.setFixedHeight(40)
        self.phone_input.setPlaceholderText("Contoh: 0812-3456-7890 (opsional)")
        self.phone_input.setClearButtonEnabled(True)
        self.phone_input.addAction(
            _icon(_ICON_PHONE, _GREEN, 16), QLineEdit.ActionPosition.LeadingPosition
        )

        self.address_input = QTextEdit(card)
        self.address_input.setObjectName("fieldText")
        self.address_input.setFixedHeight(76)
        self.address_input.setAcceptRichText(False)
        self.address_input.setTabChangesFocus(True)
        self.address_input.setPlaceholderText("Alamat lengkap atau catatan lokasi (opsional)")

        form_layout.addWidget(
            self._build_field(card, f"Nama {entity}", True, None, None, self.name_input)
        )
        form_layout.addWidget(
            self._build_field(
                card, "No. Telepon / WhatsApp", False, None, None, self.phone_input
            )
        )
        form_layout.addWidget(
            self._build_field(card, "Alamat", False, _ICON_PIN, _PEACH, self.address_input)
        )

        self.active_check = _ToggleSwitch(f"{entity} Berstatus Aktif", _GREEN, card)
        self.active_check.setObjectName("activeCheck")
        self.active_check.setChecked(True)
        self.active_check.setVisible(is_edit)

        if is_edit:
            form_layout.addWidget(self._build_status_row(card))
        layout.addWidget(card)

        # ---------------- Pesan error ----------------
        self.error_label = QLabel("", self.content_widget)
        self.error_label.setObjectName("errorLabel")
        self.error_label.setWordWrap(True)
        error_icon = _icon_label(self.error_label, _ICON_ALERT_CIRCLE, _RED, 16)
        error_icon.setFixedSize(16, 16)
        _LeadingIconPinner(self.error_label, error_icon)
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        if profile is not None:
            self.name_input.setText(profile.name)
            self.phone_input.setText(profile.phone)
            self.address_input.setPlainText(profile.address)
            self.active_check.setChecked(profile.is_active)

        # ---------------- Footer & tombol ----------------
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addWidget(_icon_label(self.content_widget, _ICON_INFO, _OVERLAY1, 13))
        hint = QLabel("Kolom bertanda Wajib harus diisi", self.content_widget)
        hint.setObjectName("footerHint")
        btn_row.addWidget(hint)
        btn_row.addStretch(1)

        cancel_btn = QPushButton("Batal", self.content_widget)
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.setIcon(_icon(_ICON_CLOSE, _TEXT, 14))
        cancel_btn.setIconSize(QSize(14, 14))
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setAutoDefault(False)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(
            "Simpan Perubahan" if is_edit else f"Simpan {entity}",
            self.content_widget,
        )
        save_btn.setObjectName("primaryBtn")
        save_btn.setIcon(_icon(_ICON_CHECK, _CRUST, 15, stroke=2.6))
        save_btn.setIconSize(QSize(15, 15))
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._validate_and_accept)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

        self.name_input.textChanged.connect(lambda _t: self.error_label.setVisible(False))
        self.name_input.textChanged.connect(self._clear_name_invalid)
        self.name_input.setFocus()

    # ------------------------------------------------------------------
    # Pembangun komponen UI
    # ------------------------------------------------------------------
    @staticmethod
    def _build_field(
        parent: QWidget,
        label_text: str,
        required: bool,
        icon_body: str | None,
        icon_color: str | None,
        field: QWidget,
    ) -> QWidget:
        """Membangun satu blok field: label, chip status, dan input.

        Args:
            parent: Widget induk.
            label_text: Teks label field.
            required: True jika field wajib diisi.
            icon_body: Ikon opsional di samping label (untuk input tanpa ikon internal).
            icon_color: Warna ikon label.
            field: Widget input yang ditampilkan.

        Returns:
            Widget berisi satu field lengkap.
        """
        wrapper = QWidget(parent)
        wrapper.setStyleSheet("background: transparent;")
        box = QVBoxLayout(wrapper)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)
        if icon_body is not None and icon_color is not None:
            top.addWidget(_icon_label(wrapper, icon_body, icon_color, 14))
        label = QLabel(label_text, wrapper)
        label.setObjectName("fieldLabel")
        chip = QLabel("Wajib" if required else "Opsional", wrapper)
        chip.setObjectName("chipRequired" if required else "chipOptional")
        top.addWidget(label)
        top.addWidget(chip)
        top.addStretch(1)
        label.setBuddy(field)

        field.setParent(wrapper)
        box.addLayout(top)
        box.addWidget(field)
        return wrapper

    def _build_status_row(self, parent: QWidget) -> QFrame:
        """Membangun baris status aktif berisi ikon, sakelar, dan keterangan.

        Args:
            parent: Widget induk.

        Returns:
            QFrame baris status.
        """
        row = QFrame(parent)
        row.setObjectName("statusRow")
        box = QHBoxLayout(row)
        box.setContentsMargins(12, 10, 12, 10)
        box.setSpacing(10)

        self._status_icon = QLabel(row)
        self._status_icon.setFixedSize(30, 30)
        self._status_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.active_check.setParent(row)
        self._status_hint = QLabel(row)
        self._status_hint.setObjectName("statusHint")
        text_col.addWidget(self.active_check)
        text_col.addWidget(self._status_hint)

        box.addWidget(self._status_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(text_col, 1)

        # Hanya memperbarui tampilan ikon/keterangan; nilai tetap dari QCheckBox.
        self.active_check.toggled.connect(self._refresh_status_row)
        self._refresh_status_row(self.active_check.isChecked())
        return row

    def _refresh_status_row(self, checked: bool) -> None:
        """Memperbarui ikon dan keterangan sesuai status aktif.

        Args:
            checked: Status sakelar aktif.
        """
        color = _GREEN if checked else _OVERLAY1
        self._status_icon.setStyleSheet(
            f"background-color: {_alpha(color, '26')};"
            f"border: 1px solid {_alpha(color, '59')}; border-radius: 9px;"
        )
        self._status_icon.setPixmap(_pix(_ICON_POWER, color, 15))
        self._status_hint.setText(
            "Muncul pada daftar pilihan transaksi."
            if checked
            else "Diarsipkan: disembunyikan dari pilihan transaksi."
        )

    def _clear_name_invalid(self, _text: str) -> None:
        """Menghapus sorotan merah pada input nama saat mulai diketik.

        Args:
            _text: Teks terbaru (tidak digunakan).
        """
        if self.name_input.property("invalid"):
            self.name_input.setProperty("invalid", False)
            _repolish(self.name_input)

    # ------------------------------------------------------------------
    # Logika (tidak berubah)
    # ------------------------------------------------------------------
    def _validate_and_accept(self) -> None:
        """Memastikan nama relasi terisi sebelum menutup dialog."""
        if not self.name_input.text().strip():
            entity = "pelanggan" if self._relation_type == "customer" else "supplier"
            self.error_label.setText(f"Nama {entity} wajib diisi.")
            self.error_label.setVisible(True)
            self.name_input.setProperty("invalid", True)
            _repolish(self.name_input)
            self.name_input.setFocus()
            return
        self.accept()

    def get_payload(self) -> RelationInputDTO:
        """Mengembalikan data formulir dalam bentuk RelationInputDTO."""
        return RelationInputDTO(
            name=self.name_input.text().strip(),
            phone=self.phone_input.text().strip(),
            address=self.address_input.toPlainText().strip(),
            is_active=self.active_check.isChecked(),
        )


class RelationArchiveConfirmDialog(CustomDialog):
    """Dialog konfirmasi pengarsipan atau aktivasi kembali profil relasi."""

    def __init__(
        self,
        impact: ArchiveImpactDTO,
        target_active: bool,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi dialog konfirmasi perubahan status aktif relasi.

        Args:
            impact: Informasi dampak tagihan aktif sebelum mengubah status relasi.
            target_active: Status aktif tujuan setelah konfirmasi.
            parent: Widget induk opsional.
        """
        super().__init__(parent, titlebar_config=_TITLEBAR_CONFIG)
        entity = "Pelanggan" if impact.relation_type == "customer" else "Supplier"
        action_label = "Aktifkan Kembali" if target_active else "Arsipkan"

        if target_active:
            accent, accent_end, head_icon = _GREEN, _TEAL, _ICON_RESTORE
            glow = QColor(166, 227, 161, 110)
        else:
            accent, accent_end, head_icon = _RED, _PEACH, _ICON_ARCHIVE
            glow = QColor(243, 139, 168, 110)

        self.setWindowTitle(f"{action_label} {entity}")
        self.setMinimumWidth(470)
        self.content_widget.setStyleSheet(
            _DIALOG_QSS
            + _header_card_style(accent, accent_end)
            + _primary_btn_style(_GREEN, _TEAL)
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(14)
        self.setLayout(layout)

        # ---------------- Header ----------------
        header = QFrame(self.content_widget)
        header.setObjectName("headerCard")
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(14, 14, 14, 14)
        header_row.setSpacing(14)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        kicker = QLabel(f"STATUS {entity.upper()}", header)
        kicker.setObjectName("headerKicker")
        title_lbl = QLabel(f"Konfirmasi {action_label} {entity}", header)
        title_lbl.setObjectName("headerTitle")
        subtitle_lbl = QLabel(
            "Profil akan kembali muncul di pilihan transaksi."
            if target_active
            else "Profil disembunyikan dari pilihan transaksi baru.",
            header,
        )
        subtitle_lbl.setObjectName("headerSubtitle")
        subtitle_lbl.setWordWrap(True)
        title_col.addWidget(kicker)
        title_col.addWidget(title_lbl)
        title_col.addWidget(subtitle_lbl)

        header_row.addWidget(
            _make_badge(header, head_icon, accent, accent_end, glow),
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )
        header_row.addLayout(title_col, 1)
        layout.addWidget(header)

        # ---------------- Kartu profil ----------------
        profile_card = QFrame(self.content_widget)
        profile_card.setObjectName("profileCard")
        profile_row = QHBoxLayout(profile_card)
        profile_row.setContentsMargins(14, 12, 14, 12)
        profile_row.setSpacing(12)

        initial = (impact.name.strip()[:1] or "?").upper()
        avatar = QLabel(initial, profile_card)
        avatar.setObjectName("avatar")
        avatar.setFixedSize(42, 42)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet(
            f"color: {accent}; background-color: {_alpha(accent, '26')};"
            f"border: 1px solid {_alpha(accent, '66')};"
        )

        info_col = QVBoxLayout()
        info_col.setSpacing(3)
        name_lbl = QLabel(impact.name, profile_card)
        name_lbl.setObjectName("profileName")
        name_lbl.setTextFormat(Qt.TextFormat.PlainText)
        name_lbl.setWordWrap(True)
        desc = QLabel(
            f"Apakah Anda yakin ingin {'mengaktifkan kembali' if target_active else 'mengarsipkan'} "
            f"<b style='color:{_TEXT}'>{html.escape(impact.name)}</b>?",
            profile_card,
        )
        desc.setObjectName("impactText")
        desc.setTextFormat(Qt.TextFormat.RichText)
        desc.setWordWrap(True)
        info_col.addWidget(name_lbl)
        info_col.addWidget(desc)

        profile_row.addWidget(avatar, 0, Qt.AlignmentFlag.AlignVCenter)
        profile_row.addLayout(info_col, 1)
        layout.addWidget(profile_card)

        # ---------------- Peringatan tagihan ----------------
        if not target_active and impact.outstanding_amount > 0:
            bill_label = "piutang" if impact.relation_type == "customer" else "utang"
            warn_card = QFrame(self.content_widget)
            warn_card.setObjectName("warnCard")
            warn_box = QVBoxLayout(warn_card)
            warn_box.setContentsMargins(12, 10, 12, 12)
            warn_box.setSpacing(8)

            warn_head = QHBoxLayout()
            warn_head.setSpacing(8)
            warn_title = QLabel(f"Masih ada {bill_label} aktif", warn_card)
            warn_title.setObjectName("warnTitle")
            warn_head.addWidget(_icon_label(warn_card, _ICON_ALERT, _YELLOW, 16))
            warn_head.addWidget(warn_title)
            warn_head.addStretch(1)
            warn_box.addLayout(warn_head)

            tiles = QHBoxLayout()
            tiles.setSpacing(8)
            tiles.addWidget(
                self._stat_tile(
                    warn_card, format_rupiah(impact.outstanding_amount), f"SISA {bill_label.upper()}", _PEACH
                ),
                2,
            )
            tiles.addWidget(
                self._stat_tile(warn_card, str(impact.unpaid_invoice_count), "NOTA BELUM LUNAS", _YELLOW),
                1,
            )
            overdue_color = _RED if impact.overdue_invoice_count > 0 else _OVERLAY1
            tiles.addWidget(
                self._stat_tile(
                    warn_card, str(impact.overdue_invoice_count), "JATUH TEMPO", overdue_color
                ),
                1,
            )
            warn_box.addLayout(tiles)

            warn = QLabel(
                f"Perhatian: {entity} ini masih memiliki sisa {bill_label} sebesar "
                f"{format_rupiah(impact.outstanding_amount)} pada {impact.unpaid_invoice_count} nota "
                f"({impact.overdue_invoice_count} jatuh tempo). Data riwayat transaksi tetap aman.",
                warn_card,
            )
            warn.setObjectName("impactWarn")
            warn.setWordWrap(True)
            warn_box.addWidget(warn)
            layout.addWidget(warn_card)
        else:
            safe_card = QFrame(self.content_widget)
            safe_card.setObjectName("safeCard")
            safe_row = QHBoxLayout(safe_card)
            safe_row.setContentsMargins(12, 8, 12, 8)
            safe_row.setSpacing(8)
            safe_text = QLabel(
                "Riwayat transaksi tetap tersimpan dan status dapat diubah kembali kapan saja.",
                safe_card,
            )
            safe_text.setObjectName("safeText")
            safe_text.setWordWrap(True)
            safe_row.addWidget(
                _icon_label(safe_card, _ICON_SHIELD, _GREEN, 15), 0, Qt.AlignmentFlag.AlignTop
            )
            safe_row.addWidget(safe_text, 1)
            layout.addWidget(safe_card)

        # ---------------- Tombol ----------------
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch(1)

        cancel_btn = QPushButton("Batal", self.content_widget)
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.setIcon(_icon(_ICON_CLOSE, _TEXT, 14))
        cancel_btn.setIconSize(QSize(14, 14))
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setAutoDefault(False)
        cancel_btn.clicked.connect(self.reject)

        confirm_btn = QPushButton(f"Ya, {action_label}", self.content_widget)
        confirm_btn.setObjectName("primaryBtn" if target_active else "dangerBtn")
        confirm_btn.setIcon(_icon(head_icon, _CRUST, 15, stroke=2.4))
        confirm_btn.setIconSize(QSize(15, 15))
        confirm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        confirm_btn.setDefault(True)
        confirm_btn.clicked.connect(self.accept)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(confirm_btn)
        layout.addLayout(btn_row)

    @staticmethod
    def _stat_tile(parent: QWidget, value: str, label: str, color: str) -> QFrame:
        """Membuat ubin angka ringkas untuk peringatan tagihan.

        Args:
            parent: Widget induk.
            value: Nilai yang ditampilkan.
            label: Keterangan nilai.
            color: Warna nilai.

        Returns:
            QFrame ubin statistik.
        """
        tile = QFrame(parent)
        tile.setObjectName("statTile")
        box = QVBoxLayout(tile)
        box.setContentsMargins(10, 7, 10, 7)
        box.setSpacing(1)
        value_lbl = QLabel(value, tile)
        value_lbl.setObjectName("statValue")
        value_lbl.setStyleSheet(f"color: {color};")
        label_lbl = QLabel(label, tile)
        label_lbl.setObjectName("statLabel")
        box.addWidget(value_lbl)
        box.addWidget(label_lbl)
        return tile