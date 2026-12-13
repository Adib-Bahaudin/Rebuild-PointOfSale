"""Modul antarmuka kasir utama (DashboardPOS) berbasis PySide6.

Modul ini menyediakan komponen UI murni untuk layar kasir POS bergaya modern
dengan palet gelap beraksen neon, gradasi halus, ilustrasi SVG vektor bawaan,
dan widget terkustomisasi tanpa mengubah logika bisnis aplikasi.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from functools import partial
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import (
    QByteArray,
    QDate,
    QDateTime,
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTime,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QIcon,
    QKeyEvent,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
    QPolygonF,
    QShortcut,
    QShowEvent,
    QTextOption,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QDateTimeEdit,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.customsidebar import Sidebar
from util.helper.formatrupiah import format_rupiah

if TYPE_CHECKING:
    from core.transaksi_backend import TransactionController
    from util.core.dashboard_transaksi_helper import DashboardTransaksiHelper

SCROLLBAR_STYLE = """
QScrollBar:vertical {
    background: #0D1322;
    width: 8px;
    margin: 2px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #334155;
    min-height: 24px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #38BDF8;
}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: none;
    height: 0px;
}
QScrollBar:horizontal {
    background: #0D1322;
    height: 8px;
    margin: 2px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #334155;
    min-width: 24px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover {
    background: #38BDF8;
}
QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {
    background: none;
    width: 0px;
}
"""

SVG_POS_EMBLEM = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1E1B4B"/>
      <stop offset="55%" stop-color="#0F172A"/>
      <stop offset="100%" stop-color="#064E3B"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="50%" stop-color="#A855F7"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
    <linearGradient id="screenGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#22D3EE"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
    <linearGradient id="accentGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#F472B6"/>
      <stop offset="100%" stop-color="#A855F7"/>
    </linearGradient>
  </defs>
  <rect x="3" y="3" width="58" height="58" rx="16" fill="url(#bgGrad)"
        stroke="url(#borderGrad)" stroke-width="2.5"/>
  <rect x="14" y="15" width="36" height="22" rx="5" fill="#0B1120"
        stroke="url(#screenGrad)" stroke-width="2"/>
  <rect x="18" y="19" width="16" height="5" rx="2.5" fill="url(#screenGrad)"/>
  <circle cx="43" cy="21.5" r="2.5" fill="#F472B6"/>
  <rect x="18" y="28" width="28" height="4" rx="2" fill="#334155"/>
  <rect x="18" y="28" width="14" height="4" rx="2" fill="url(#accentGrad)"/>
  <path d="M16 42 L48 42 L51 49 C51.5 50.2 50.6 51.5 49.2 51.5
           L14.8 51.5 C13.4 51.5 12.5 50.2 13 49 Z"
        fill="#1E293B" stroke="#38BDF8" stroke-width="1.6"/>
  <rect x="24" y="45" width="16" height="3" rx="1.5" fill="#34D399"/>
  <circle cx="51" cy="13" r="3" fill="#22D3EE" opacity="0.9"/>
</svg>
"""

SVG_USER_BADGE = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#34D399" stroke-width="2.2"
     stroke-linecap="round" stroke-linejoin="round">
  <circle cx="12" cy="8" r="4"/>
  <path d="M4 20c1.6-3.8 4.8-5.5 8-5.5s6.4 1.7 8 5.5"/>
</svg>
"""

SVG_ROLE_BADGE = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#C084FC" stroke-width="2.2"
     stroke-linecap="round" stroke-linejoin="round">
  <path d="M12 3l7 3v5c0 4.8-3 8.5-7 10-4-1.5-7-5.2-7-10V6l7-3z"/>
  <path d="M9.5 12l1.8 1.8 3.7-3.8"/>
</svg>
"""

SVG_SEARCH = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#38BDF8" stroke-width="2.3"
     stroke-linecap="round" stroke-linejoin="round">
  <circle cx="11" cy="11" r="7"/>
  <line x1="20" y1="20" x2="16.2" y2="16.2"/>
</svg>
"""

SVG_CART_PLUS = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#042F2E" stroke-width="2.4"
     stroke-linecap="round" stroke-linejoin="round">
  <circle cx="9" cy="20" r="1.5" fill="#042F2E"/>
  <circle cx="18" cy="20" r="1.5" fill="#042F2E"/>
  <path d="M2 3h3l2.4 11.2a2 2 0 0 0 2 1.6h8.8a2 2 0 0 0 1.9-1.4L22 7H6"/>
  <line x1="13" y1="10" x2="13" y2="14"/>
  <line x1="11" y1="12" x2="15" y2="12"/>
</svg>
"""

SVG_EMPTY_CART = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
  <defs>
    <linearGradient id="haloGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0EA5E9" stop-opacity="0.18"/>
      <stop offset="50%" stop-color="#8B5CF6" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0.18"/>
    </linearGradient>
    <linearGradient id="cartStroke" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="55%" stop-color="#A855F7"/>
      <stop offset="100%" stop-color="#34D399"/>
    </linearGradient>
  </defs>
  <circle cx="60" cy="60" r="46" fill="url(#haloGrad)"
          stroke="#334155" stroke-width="1.2"/>
  <path d="M28 38 L38 38 L46 74 L84 74 L92 48 L41 48" fill="none"
        stroke="url(#cartStroke)" stroke-width="4"
        stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="52" cy="86" r="5" fill="#0F172A" stroke="#38BDF8" stroke-width="3"/>
  <circle cx="78" cy="86" r="5" fill="#0F172A" stroke="#34D399" stroke-width="3"/>
  <circle cx="88" cy="30" r="4" fill="#F472B6"/>
  <circle cx="32" cy="78" r="3" fill="#22D3EE"/>
  <path d="M62 28 L64 33 L69 35 L64 37 L62 42 L60 37 L55 35 L60 33 Z" fill="#34D399"/>
</svg>
"""

SVG_TRASH = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#FB7185" stroke-width="2.2"
     stroke-linecap="round" stroke-linejoin="round">
  <polyline points="3 6 5 6 21 6"/>
  <path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2"/>
  <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>
  <line x1="10" y1="11" x2="10" y2="17"/>
  <line x1="14" y1="11" x2="14" y2="17"/>
</svg>
"""

SVG_RECEIPT = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#34D399" stroke-width="2.2"
     stroke-linecap="round" stroke-linejoin="round">
  <path d="M6 3h12v18l-3-2-3 2-3-2-3 2V3z"/>
  <line x1="9" y1="8" x2="15" y2="8"/>
  <line x1="9" y1="12" x2="15" y2="12"/>
  <line x1="9" y1="16" x2="12" y2="16"/>
</svg>
"""

SVG_COINS = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#22D3EE" stroke-width="2.1"
     stroke-linecap="round" stroke-linejoin="round">
  <ellipse cx="10" cy="8" rx="6" ry="3"/>
  <path d="M4 8v5c0 1.7 2.7 3 6 3s6-1.3 6-3V8"/>
  <path d="M4 13v4c0 1.7 2.7 3 6 3s6-1.3 6-3v-4"/>
  <path d="M16 10.5c2.4.5 4 1.5 4 2.8v4c0 1.3-1.6 2.3-4 2.8"/>
</svg>
"""

SVG_DISCOUNT = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#1E1B4B" stroke-width="2.3"
     stroke-linecap="round" stroke-linejoin="round">
  <path d="M20.6 11.4l-8-8A2 2 0 0 0 11.2 3H5a2 2 0 0 0-2 2v6.2
           a2 2 0 0 0 .6 1.4l8 8a2 2 0 0 0 2.8 0l6.2-6.2a2 2 0 0 0 0-2.8z"/>
  <circle cx="8" cy="8" r="1.4" fill="#1E1B4B"/>
</svg>
"""

SVG_ROUNDING = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#FFFFFF" stroke-width="2.2"
     stroke-linecap="round" stroke-linejoin="round">
  <line x1="4" y1="7" x2="20" y2="7"/>
  <circle cx="9" cy="7" r="2.2" fill="#38BDF8"/>
  <line x1="4" y1="17" x2="20" y2="17"/>
  <circle cx="15" cy="17" r="2.2" fill="#A5B4FC"/>
</svg>
"""

SVG_TIP = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#FFFFFF" stroke-width="2.2"
     stroke-linecap="round" stroke-linejoin="round">
  <path d="M12 3l2.2 5.4L20 10.5l-5.8 2.1L12 18l-2.2-5.4L4 10.5l5.8-2.1L12 3z"/>
  <circle cx="19" cy="5" r="1.3" fill="#67E8F9"/>
</svg>
"""

SVG_PAY = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#042F2E" stroke-width="2.5"
     stroke-linecap="round" stroke-linejoin="round">
  <circle cx="12" cy="12" r="9"/>
  <polyline points="8.5 12.2 11 14.8 16 9.5"/>
</svg>
"""

SVG_CALENDAR = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="#FDA4AF" stroke-width="2.2"
     stroke-linecap="round" stroke-linejoin="round">
  <rect x="3" y="4" width="18" height="18" rx="2"/>
  <line x1="16" y1="2" x2="16" y2="6"/>
  <line x1="8" y1="2" x2="8" y2="6"/>
  <line x1="3" y1="10" x2="21" y2="10"/>
</svg>
"""


def create_svg_widget(svg_markup: str, size: QSize) -> QSvgWidget:
    """Membuat QSvgWidget dari string markup SVG secara langsung di memori.

    Args:
        svg_markup: String XML dokumen SVG.
        size: Dimensi tetap widget SVG yang diinginkan.

    Returns:
        Instance QSvgWidget dengan latar belakang transparan.
    """
    svg_widget = QSvgWidget()
    svg_widget.load(QByteArray(svg_markup.encode("utf-8")))
    svg_widget.setFixedSize(size)
    svg_widget.setStyleSheet("background-color: transparent; border: none;")
    renderer = svg_widget.renderer()
    if renderer is not None:
        renderer.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio)
    return svg_widget


def create_svg_icon(svg_markup: str, size: int = 18) -> QIcon:
    """Merender markup SVG menjadi QIcon tajam beresolusi tinggi.

    Args:
        svg_markup: String XML dokumen SVG.
        size: Ukuran sisi persegi ikon dalam piksel.

    Returns:
        Objek QIcon siap pakai untuk tombol atau aksi input.
    """
    renderer = QSvgRenderer(QByteArray(svg_markup.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0.0, 0.0, float(size), float(size)))
    painter.end()
    return QIcon(pixmap)


class ModernComboBox(QComboBox):
    """Dropdown kustom dengan indikator panah vektor neon yang tidak kaku."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi ModernComboBox dengan kursor tangan dan tampilan modern.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar ulang combo box beserta ikon panah chevron anti-aliased.

        Args:
            event: Objek event penggambaran Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        arrow_color = QColor("#22D3EE") if self.hasFocus() else QColor("#94A3B8")
        pen = QPen(
            arrow_color,
            1.9,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(pen)
        center_x = float(self.width() - 15)
        center_y = float(self.height()) / 2.0
        chevron = QPolygonF(
            [
                QPointF(center_x - 4.0, center_y - 2.0),
                QPointF(center_x, center_y + 2.5),
                QPointF(center_x + 4.0, center_y - 2.0),
            ]
        )
        painter.drawPolyline(chevron)
        painter.end()


class ModernToggleCheckBox(QCheckBox):
    """Checkbox bergaya toggle switch modern dengan gradasi neon saat aktif."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        """Menginisialisasi ModernToggleCheckBox.

        Args:
            text: Teks label yang ditampilkan di samping toggle switch.
            parent: Widget induk opsional.
        """
        super().__init__(text, parent)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def sizeHint(self) -> QSize:
        """Menghitung ukuran ideal widget mencakup jalur switch dan label teks.

        Returns:
            Dimensi QSize yang disarankan.
        """
        text_width = self.fontMetrics().horizontalAdvance(self.text())
        height = max(24, self.fontMetrics().height() + 6)
        return QSize(40 + 10 + text_width + 8, height)

    def hitButton(self, pos: QPoint) -> bool:
        """Memastikan seluruh area toggle dan teks label dapat diklik.

        Args:
            pos: Koordinat klik relatif terhadap widget.

        Returns:
            True jika posisi klik berada di dalam batas widget.
        """
        return self.contentsRect().contains(pos)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar jalur switch neon, knob bulat, dan label teks.

        Args:
            event: Objek event penggambaran Qt.
        """
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        track_width = 36.0
        track_height = 20.0
        track_y = (float(self.height()) - track_height) / 2.0
        track_rect = QRectF(1.0, track_y, track_width, track_height)

        if self.isChecked():
            track_grad = QLinearGradient(
                0.0, track_y, track_width, track_y + track_height
            )
            track_grad.setColorAt(0.0, QColor("#10B981"))
            track_grad.setColorAt(1.0, QColor("#06B6D4"))
            painter.setBrush(QBrush(track_grad))
            border_color = QColor("#67E8F9") if self.hasFocus() else QColor("#34D399")
            painter.setPen(QPen(border_color, 1.2))
        else:
            painter.setBrush(QBrush(QColor("#1E293B")))
            border_color = QColor("#38BDF8") if self.hasFocus() else QColor("#475569")
            painter.setPen(QPen(border_color, 1.2))

        painter.drawRoundedRect(track_rect, 10.0, 10.0)

        knob_diameter = 14.0
        knob_x = track_width - knob_diameter - 2.0 if self.isChecked() else 4.0
        knob_y = track_y + (track_height - knob_diameter) / 2.0
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#F8FAFC")))
        painter.drawEllipse(QRectF(knob_x, knob_y, knob_diameter, knob_diameter))

        text_color = (
            QColor("#34D399")
            if (self.isChecked() or self.hasFocus())
            else QColor("#CBD5E1")
        )
        painter.setPen(text_color)
        text_rect = QRectF(
            track_width + 10.0,
            0.0,
            float(self.width()) - (track_width + 10.0),
            float(self.height()),
        )
        text_option = QTextOption(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        painter.drawText(text_rect, self.text(), text_option)
        painter.end()


class CardWidget(QFrame):
    """Widget dasar dengan gaya visual kartu gelap bergradasi dan tepi bercahaya.

    Digunakan sebagai kontainer pengelompokan panel UI agar memiliki hirarki
    visual yang bersih, hidup, dan modern.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        border_color: str = "#2A385C",
    ) -> None:
        """Menginisialisasi CardWidget dengan lembar gaya QSS bertema neon gelap.

        Args:
            parent: Widget induk opsional.
            border_color: Warna garis tepi halus kartu dalam format heksadesimal.
        """
        super().__init__(parent)
        self.setObjectName("modernCard")
        self.setStyleSheet(
            f"""
            QFrame#modernCard {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #172036,
                    stop:1 #111827
                );
                border: 1px solid {border_color};
                border-radius: 12px;
            }}
            """
        )


class TransactionHeader(QWidget):
    """Bagian header untuk area transaksi utama.

    Menampilkan emblem SVG POS neon, judul halaman, identitas kasir, dan role akses.
    """

    def __init__(
        self,
        user_name: str = "KASIR",
        user_role: str = "USER",
        parent: QWidget | None = None,
        allow_custom_date: bool = False,
    ) -> None:
        """Menginisialisasi elemen header transaksi.

        Args:
            user_name: Nama kasir yang sedang login.
            user_role: Role atau level akses pengguna yang sedang login.
            parent: Widget induk opsional.
            allow_custom_date: Jika True, menampilkan kontrol pemilihan tanggal
                dan waktu transaksi manual pada sisi kanan header.
        """
        super().__init__(parent)
        self._allow_custom_date: bool = allow_custom_date
        self.sale_datetime_edit: QDateTimeEdit | None = None
        self._setup_ui(user_name, user_role)

    def _setup_ui(self, user_name: str, user_role: str) -> None:
        """Menyusun tata letak ikon SVG, judul, dan lencana identitas kasir.

        Args:
            user_name: Nama kasir yang sedang login.
            user_role: Role akses pengguna yang sedang login.
        """
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(12)

        pos_icon = create_svg_widget(SVG_POS_EMBLEM, QSize(56, 56))
        glow = QGraphicsDropShadowEffect(pos_icon)
        glow.setBlurRadius(18.0)
        glow.setOffset(0.0, 2.0)
        glow.setColor(QColor(56, 189, 248, 85))
        pos_icon.setGraphicsEffect(glow)
        layout.addWidget(pos_icon)

        header_title = (
            "SISIPKAN TRANSAKSI" if self._allow_custom_date else "TRANSAKSI PENJUALAN"
        )
        self.title_label = QLabel(header_title)
        self.title_label.setStyleSheet(
            """
            QLabel {
                font-size: 20px;
                font-weight: 800;
                letter-spacing: 0.8px;
                color: #F8FAFC;
                background-color: transparent;
            }
            """
        )

        cashier_pill = QFrame()
        cashier_pill.setStyleSheet(
            """
            QFrame {
                background-color: rgba(16, 185, 129, 0.14);
                border: 1px solid #10B981;
                border-radius: 12px;
            }
            """
        )
        cashier_pill_layout = QHBoxLayout(cashier_pill)
        cashier_pill_layout.setContentsMargins(10, 3, 12, 3)
        cashier_pill_layout.setSpacing(6)
        cashier_pill_layout.addWidget(create_svg_widget(SVG_USER_BADGE, QSize(13, 13)))

        self.cashier_badge = QLabel(f"NAMA KASIR : {user_name.upper()}")
        self.cashier_badge.setStyleSheet(
            """
            QLabel {
                color: #34D399;
                border: none;
                background-color: transparent;
                font-size: 11px;
                font-weight: 700;
            }
            """
        )
        cashier_pill_layout.addWidget(self.cashier_badge)

        role_pill = QFrame()
        role_pill.setStyleSheet(
            """
            QFrame {
                background-color: rgba(168, 85, 247, 0.15);
                border: 1px solid #A855F7;
                border-radius: 12px;
            }
            """
        )
        role_pill_layout = QHBoxLayout(role_pill)
        role_pill_layout.setContentsMargins(10, 3, 12, 3)
        role_pill_layout.setSpacing(6)
        role_pill_layout.addWidget(create_svg_widget(SVG_ROLE_BADGE, QSize(13, 13)))

        self.role_badge = QLabel(user_role.upper())
        self.role_badge.setStyleSheet(
            """
            QLabel {
                color: #D8B4FE;
                border: none;
                background-color: transparent;
                font-size: 11px;
                font-weight: 700;
            }
            """
        )
        role_pill_layout.addWidget(self.role_badge)

        title_layout = QVBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(5)
        title_layout.addWidget(self.title_label)

        badge_layout = QHBoxLayout()
        badge_layout.setContentsMargins(0, 0, 0, 0)
        badge_layout.setSpacing(8)
        badge_layout.addWidget(cashier_pill)
        badge_layout.addWidget(role_pill)

        if self._allow_custom_date:
            mode_pill = QFrame()
            mode_pill.setStyleSheet(
                """
                QFrame {
                    background-color: rgba(220, 38, 38, 0.16);
                    border: 1px solid #EF4444;
                    border-radius: 12px;
                }
                """
            )
            mode_pill_layout = QHBoxLayout(mode_pill)
            mode_pill_layout.setContentsMargins(10, 3, 12, 3)
            mode_pill_layout.setSpacing(6)
            mode_label = QLabel("TANGGAL MANUAL")
            mode_label.setStyleSheet(
                """
                QLabel {
                    color: #FCA5A5;
                    border: none;
                    background-color: transparent;
                    font-size: 11px;
                    font-weight: 700;
                }
                """
            )
            mode_pill_layout.addWidget(mode_label)
            badge_layout.addWidget(mode_pill)

        badge_layout.addStretch()

        title_layout.addLayout(badge_layout)

        layout.addLayout(title_layout)
        layout.addStretch()

        if self._allow_custom_date:
            layout.addWidget(self._build_custom_date_card())

    def _build_custom_date_card(self) -> QFrame:
        """Membangun kartu input tanggal dan waktu transaksi manual.

        Kartu ditempatkan di sisi kanan header agar kasir dapat mengubah
        waktu transaksi tanpa meninggalkan halaman.

        Returns:
            Widget QFrame berisi pemilih tanggal transaksi dan tombol reset
            ke waktu saat ini.
        """
        date_card = QFrame(self)
        date_card.setObjectName("customSaleDateCard")
        date_card.setStyleSheet(
            """
            QFrame#customSaleDateCard {
                background-color: rgba(23, 32, 54, 0.92);
                border: 1px solid #DC2626;
                border-radius: 10px;
            }
            QLabel#customSaleDateTitle {
                color: #FCA5A5;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.5px;
                background: transparent;
                border: none;
            }
            QDateTimeEdit#customSaleDateInput {
                background-color: #0B1120;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 7px;
                padding: 4px 10px;
                font-size: 12px;
                font-weight: 700;
                min-height: 24px;
                min-width: 170px;
            }
            QDateTimeEdit#customSaleDateInput:hover {
                border-color: #EF4444;
            }
            QDateTimeEdit#customSaleDateInput:focus {
                border-color: #22D3EE;
                background-color: #0F172A;
            }
            QDateTimeEdit#customSaleDateInput::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
                background: transparent;
            }
            QPushButton#resetSaleDateButton {
                background-color: #1E293B;
                color: #E2E8F0;
                border: 1px solid #475569;
                border-radius: 7px;
                padding: 4px 10px;
                font-size: 11px;
                font-weight: 600;
                min-height: 24px;
            }
            QPushButton#resetSaleDateButton:hover {
                background-color: #334155;
                border-color: #94A3B8;
                color: #FFFFFF;
            }
            QCalendarWidget QWidget {
                alternate-background-color: #1E293B;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background-color: #1E293B;
                border-bottom: 1px solid #334155;
            }
            QCalendarWidget QToolButton {
                color: #F8FAFC;
                background-color: transparent;
                font-weight: 600;
                padding: 4px 8px;
                border-radius: 5px;
            }
            QCalendarWidget QToolButton:hover {
                background-color: #334155;
            }
            QCalendarWidget QAbstractItemView:enabled {
                background-color: #0F172A;
                color: #E2E8F0;
                selection-background-color: #DC2626;
                selection-color: #FFFFFF;
            }
            """
        )

        card_layout = QVBoxLayout(date_card)
        card_layout.setContentsMargins(12, 6, 12, 8)
        card_layout.setSpacing(4)

        label_row = QHBoxLayout()
        label_row.setContentsMargins(0, 0, 0, 0)
        label_row.setSpacing(6)
        label_row.addWidget(create_svg_widget(SVG_CALENDAR, QSize(13, 13)))

        title_lbl = QLabel("TANGGAL & WAKTU TRANSAKSI", date_card)
        title_lbl.setObjectName("customSaleDateTitle")
        label_row.addWidget(title_lbl)
        label_row.addStretch()

        input_row = QHBoxLayout()
        input_row.setContentsMargins(0, 0, 0, 0)
        input_row.setSpacing(6)

        datetime_edit = QDateTimeEdit(QDateTime.currentDateTime(), date_card)
        datetime_edit.setObjectName("customSaleDateInput")
        datetime_edit.setCalendarPopup(True)
        datetime_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        datetime_edit.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.sale_datetime_edit = datetime_edit

        reset_btn = QPushButton("Sekarang", date_card)
        reset_btn.setObjectName("resetSaleDateButton")
        reset_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        reset_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        reset_btn.clicked.connect(self.reset_sale_datetime_to_now)

        input_row.addWidget(datetime_edit)
        input_row.addWidget(reset_btn)

        card_layout.addLayout(label_row)
        card_layout.addLayout(input_row)
        return date_card

    def reset_sale_datetime_to_now(self) -> None:
        """Mengatur ulang input tanggal dan waktu transaksi ke waktu saat ini."""
        if self.sale_datetime_edit is not None:
            self.sale_datetime_edit.setDateTime(QDateTime.currentDateTime())

    def get_sale_datetime(self) -> datetime | None:
        """Mengambil tanggal dan waktu transaksi manual yang dipilih pengguna.

        Returns:
            Objek datetime Python jika mode tanggal manual aktif, atau None
            untuk transaksi dashboard normal agar backend memakai waktu otomatis.
        """
        if not self._allow_custom_date or self.sale_datetime_edit is None:
            return None
        qt_dt = self.sale_datetime_edit.dateTime()
        qt_date = qt_dt.date()
        qt_time = qt_dt.time()
        return datetime(
            qt_date.year(),
            qt_date.month(),
            qt_date.day(),
            qt_time.hour(),
            qt_time.minute(),
            qt_time.second(),
        )

    def set_sale_datetime(self, value: datetime) -> None:
        """Menetapkan tanggal dan waktu transaksi pada input manual.

        Args:
            value: Objek datetime Python yang akan ditampilkan pada kontrol tanggal.
        """
        if self.sale_datetime_edit is not None:
            qt_dt = QDateTime(
                QDate(value.year, value.month, value.day),
                QTime(value.hour, value.minute, value.second),
            )
            self.sale_datetime_edit.setDateTime(qt_dt)

    def set_user_info(self, user_name: str, user_role: str) -> None:
        """Memperbarui informasi identitas kasir dan role pada badge header.

        Args:
            user_name: Nama kasir baru.
            user_role: Role akses kasir baru.
        """
        self.cashier_badge.setText(f"NAMA KASIR : {user_name.upper()}")
        self.role_badge.setText(user_role.upper())


class QuickSearchLineEdit(QLineEdit):
    """Input pencarian produk cepat yang dioptimalkan untuk keyboard dan autocomplete.

    Signals:
        item_submitted: Dipancarkan saat Enter ditekan ketika popup
            autocomplete tidak terbuka.
    """

    item_submitted = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi QuickSearchLineEdit dengan tombol hapus cepat.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setClearButtonEnabled(True)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Menangani tombol Enter dan Panah Bawah tanpa bentrok popup completer.

        Args:
            event: Objek QKeyEvent dari sistem input Qt.
        """
        completer = self.completer()
        popup_visible = False
        if completer is not None:
            popup = completer.popup()
            if popup is not None:
                popup_visible = popup.isVisible()

        key = event.key()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not popup_visible:
            self.item_submitted.emit(self.text().strip())
            event.accept()
            return

        if (
            key == Qt.Key.Key_Down
            and not popup_visible
            and completer is not None
            and self.text().strip()
            and completer.completionCount() > 0
        ):
            completer.complete()
            event.accept()
            return

        super().keyPressEvent(event)


class ProductSearchPanel(CardWidget):
    """Panel pencarian produk di atas keranjang belanja.

    Berisi field input pencarian berikon SVG, dropdown kategori kustom,
    dan tombol tambah ke keranjang bergaya gradasi neon.
    """

    search_submitted = Signal(str, str)
    add_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi form pencarian produk.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent, border_color="#29436A")
        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun komponen input pencarian, dropdown kategori, dan tombol aksi."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(8)

        input_layout = QHBoxLayout()
        input_layout.setSpacing(10)

        self.search_input = QuickSearchLineEdit(self)
        self.search_input.setPlaceholderText(
            "Scan barcode atau ketik nama produk / SKU lalu tekan Enter..."
        )
        self.search_input.setMinimumHeight(40)
        self.search_input.addAction(
            create_svg_icon(SVG_SEARCH, 17),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        self.category_combo = ModernComboBox()
        self.category_combo.addItems(
            ["Semua Produk", "Produk Satuan", "Produk Paket", "Jasa"]
        )
        self.category_combo.setFixedWidth(200)
        self.category_combo.setMinimumHeight(40)
        self.category_combo.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        self.add_btn = QPushButton("Tambah ke Keranjang")
        self.add_btn.setIcon(create_svg_icon(SVG_CART_PLUS, 17))
        self.add_btn.setIconSize(QSize(17, 17))
        self.add_btn.setMinimumHeight(40)
        self.add_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.add_btn.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        input_layout.addWidget(self.search_input, stretch=1)
        input_layout.addWidget(self.category_combo)
        input_layout.addWidget(self.add_btn)

        self.helper_label = QLabel("Cari produk berdasarkan SKU atau nama produk.")

        layout.addLayout(input_layout)
        layout.addWidget(self.helper_label)

        self.search_input.item_submitted.connect(self._on_search_enter)
        self.add_btn.clicked.connect(self.add_requested.emit)

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS neon pada seluruh kontrol pencarian."""
        self.search_input.setStyleSheet(
            """
            QLineEdit {
                background-color: #0B1120;
                border: 1.5px solid #283553;
                border-radius: 8px;
                padding: 8px 12px;
                color: #F1F5F9;
                font-size: 13px;
            }
            QLineEdit:hover {
                border: 1.5px solid #3B5284;
            }
            QLineEdit:focus {
                border: 1.5px solid #22D3EE;
                background-color: #0F172A;
            }
            """
        )

        self.category_combo.setStyleSheet(
            f"""
            QComboBox {{
                background-color: #0B1120;
                border: 1.5px solid #283553;
                border-radius: 8px;
                padding: 8px 30px 8px 12px;
                color: #E2E8F0;
                font-size: 13px;
                font-weight: 500;
            }}
            QComboBox:hover {{
                border: 1.5px solid #3B5284;
            }}
            QComboBox:focus {{
                border: 1.5px solid #22D3EE;
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 28px;
                border: none;
                background: transparent;
            }}
            QComboBox::down-arrow {{
                image: none;
                width: 0px;
                height: 0px;
            }}
            QComboBox QAbstractItemView {{
                background-color: #0F172A;
                color: #E2E8F0;
                border: 1px solid #38BDF8;
                border-radius: 8px;
                padding: 4px;
                outline: none;
                selection-background-color: #1D4ED8;
                selection-color: #FFFFFF;
            }}
            {SCROLLBAR_STYLE}
            """
        )

        self.add_btn.setStyleSheet(
            """
            QPushButton {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10B981,
                    stop:1 #06B6D4
                );
                color: #042F2E;
                border: none;
                border-radius: 8px;
                padding: 8px 20px;
                font-size: 13px;
                font-weight: 800;
                outline: none;
            }
            QPushButton:hover {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #34D399,
                    stop:1 #22D3EE
                );
            }
            QPushButton:pressed {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #059669,
                    stop:1 #0891B2
                );
            }
            QPushButton:focus {
                border: 2px solid #F8FAFC;
                padding: 6px 18px;
            }
            """
        )

        self.helper_label.setStyleSheet(
            "color: #94A3B8; font-size: 11px; background-color: transparent;"
        )

    def _on_search_enter(self) -> None:
        """Memancarkan sinyal saat pengguna menekan Enter pada input pencarian."""
        self.search_submitted.emit(
            self.search_input.text().strip(),
            self.category_combo.currentText(),
        )

    def get_search_query(self) -> str:
        """Mengambil teks kata kunci pencarian yang sedang diinput.

        Returns:
            String kata kunci pencarian tanpa spasi di awal dan akhir.
        """
        return self.search_input.text().strip()

    def get_selected_category(self) -> str:
        """Mengambil kategori produk yang sedang dipilih pada dropdown.

        Returns:
            Nama kategori terpilih.
        """
        return self.category_combo.currentText()

    def set_categories(self, categories: list[str]) -> None:
        """Memperbarui daftar pilihan kategori pada dropdown pencarian.

        Args:
            categories: Daftar nama kategori baru.
        """
        self.category_combo.clear()
        self.category_combo.addItems(categories)

    def clear_search(self) -> None:
        """Mengosongkan input pencarian dan mengembalikan teks bantuan awal."""
        self.search_input.clear()
        self.helper_label.setText("Cari produk berdasarkan SKU atau nama produk.")
        self.helper_label.setStyleSheet(
            "color: #94A3B8; font-size: 11px; background-color: transparent;"
        )

    def set_helper_text(self, text: str, is_error: bool = False) -> None:
        """Mengubah teks petunjuk atau menampilkan status error pencarian.

        Args:
            text: Pesan teks yang ingin ditampilkan.
            is_error: True jika pesan merupakan notifikasi error.
        """
        self.helper_label.setText(text)
        color = "#FB7185" if is_error else "#94A3B8"
        self.helper_label.setStyleSheet(
            f"color: {color}; font-size: 11px; font-weight: 600; "
            "background-color: transparent;"
        )


class QuantityControlWidget(QWidget):
    """Widget pengontrol kuantitas item keranjang beserta tombol plus-minus."""

    quantity_changed = Signal(int)

    def __init__(self, initial_qty: int = 1, parent: QWidget | None = None) -> None:
        """Menginisialisasi komponen pengatur kuantitas beserta interaksinya.

        Args:
            initial_qty: Nilai kuantitas awal yang ditampilkan.
            parent: Objek widget induk opsional.
        """
        super().__init__(parent)
        self._last_qty: int = initial_qty
        self._setup_ui(initial_qty)

    def _setup_ui(self, initial_qty: int) -> None:
        """Menyusun tombol kurang, spinbox angka, dan tombol tambah.

        Args:
            initial_qty: Nilai kuantitas awal untuk spinbox.
        """
        self.setStyleSheet("background-color: transparent;")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 2, 3, 2)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_minus = QPushButton("-")
        self.btn_minus.setFixedSize(25, 25)
        self.btn_minus.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_minus.setStyleSheet(
            """
            QPushButton {
                background-color: #0F172A;
                color: #F472B6;
                border: 1px solid #334155;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(244, 114, 182, 0.2);
                border: 1px solid #F472B6;
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: rgba(244, 114, 182, 0.35);
            }
            """
        )

        self.qty_spin = QSpinBox()
        self.qty_spin.setRange(0, 99999)
        self.qty_spin.setValue(initial_qty)
        self.qty_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qty_spin.setFixedSize(48, 25)
        self.qty_spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.qty_spin.setStyleSheet(
            """
            QSpinBox {
                background-color: #0B1120;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 700;
                padding: 0px;
            }
            QSpinBox:focus {
                border: 1.5px solid #22D3EE;
                color: #67E8F9;
            }
            QSpinBox::up-button,
            QSpinBox::down-button {
                subcontrol-origin: border;
                width: 0px;
                height: 0px;
                border: none;
                background: transparent;
            }
            """
        )

        self.btn_plus = QPushButton("+")
        self.btn_plus.setFixedSize(25, 25)
        self.btn_plus.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_plus.setStyleSheet(
            """
            QPushButton {
                background-color: #0F172A;
                color: #34D399;
                border: 1px solid #334155;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(52, 211, 153, 0.2);
                border: 1px solid #34D399;
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: rgba(52, 211, 153, 0.35);
            }
            """
        )

        self.btn_minus.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_plus.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.btn_minus.clicked.connect(self._on_minus_clicked)
        self.btn_plus.clicked.connect(self._on_plus_clicked)
        self.qty_spin.editingFinished.connect(self._on_editing_finished)

        layout.addWidget(self.btn_minus)
        layout.addWidget(self.qty_spin)
        layout.addWidget(self.btn_plus)

    def _on_minus_clicked(self) -> None:
        """Menurunkan nilai kuantitas sebanyak satu unit dan memancarkan sinyal."""
        self.qty_spin.setFocus()
        new_val = self.qty_spin.value() - 1
        self.quantity_changed.emit(new_val)

    def _on_plus_clicked(self) -> None:
        """Menaikkan nilai kuantitas sebanyak satu unit dan memancarkan sinyal."""
        self.qty_spin.setFocus()
        new_val = self.qty_spin.value() + 1
        self.quantity_changed.emit(new_val)

    def _on_editing_finished(self) -> None:
        """Memancarkan sinyal kuantitas baru setelah kasir selesai mengetikkan angka."""
        current_val = self.qty_spin.value()
        if current_val != self._last_qty:
            self._last_qty = current_val
            self.quantity_changed.emit(current_val)

    def get_value(self) -> int:
        """Mengambil nilai kuantitas saat ini dari spinbox.

        Returns:
            Nilai integer kuantitas produk.
        """
        return self.qty_spin.value()

    def set_value(self, value: int) -> None:
        """Mengatur nilai kuantitas pada spinbox.

        Args:
            value: Nilai integer kuantitas baru.
        """
        self._last_qty = value
        self.qty_spin.setValue(value)


class CartPanel(CardWidget):
    """Panel keranjang belanja yang menampilkan tabel transaksi.

    Menampilkan kolom data produk, ilustrasi status kosong (empty state),
    dan tombol kontrol pembersihan keranjang.
    """

    clear_cart_requested = Signal()
    item_removed = Signal(int)
    item_quantity_changed = Signal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi tabel keranjang belanja dan status antarmuka kosong.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent, border_color="#2B395B")
        self._cart_items: list[dict[str, Any]] = []
        self._qty_inputs: list[QSpinBox] = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Menyusun tabel keranjang, empty state berilustrasi SVG, dan tombol bawah."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 14)
        layout.setSpacing(12)

        self.table = QTableWidget(0, 8)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setTabKeyNavigation(False)
        self.table.setHorizontalHeaderLabels(
            ["No", "SKU", "Produk", "Tipe", "Harga", "Qty", "Subtotal", "Aksi"]
        )

        vertical_header = self.table.verticalHeader()
        if vertical_header is not None:
            vertical_header.setVisible(False)
            vertical_header.setDefaultSectionSize(42)

        horizontal_header = self.table.horizontalHeader()
        if horizontal_header is not None:
            horizontal_header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
            horizontal_header.setSectionsClickable(False)
            horizontal_header.setHighlightSections(False)
            horizontal_header.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
            )

        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setColumnWidth(0, 44)
        self.table.setColumnWidth(5, 122)
        self.table.setColumnWidth(7, 88)
        self.table.setStyleSheet(
            f"""
            QTableWidget {{
                background-color: #0D1322;
                alternate-background-color: #131B2E;
                border: 1px solid #263352;
                border-radius: 10px;
                color: #E2E8F0;
                font-size: 12px;
                outline: none;
            }}
            QTableWidget::item {{
                border-bottom: 1px solid #1E293B;
                padding: 4px 6px;
            }}
            QHeaderView::section {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1D2845,
                    stop:1 #131B31
                );
                color: #93C5FD;
                font-size: 12px;
                font-weight: 700;
                padding: 9px 6px;
                border: none;
                border-bottom: 2px solid #22D3EE;
                border-right: 1px solid #243150;
            }}
            QHeaderView::section:last {{
                border-right: none;
            }}
            {SCROLLBAR_STYLE}
            """
        )

        empty_container = QWidget()
        empty_container.setStyleSheet("background-color: transparent;")
        empty_layout = QVBoxLayout(empty_container)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(8)

        empty_svg = create_svg_widget(SVG_EMPTY_CART, QSize(92, 92))
        self.empty_state_label = QLabel("Keranjang masih kosong.")
        self.empty_state_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_state_label.setStyleSheet(
            "color: #E2E8F0; font-size: 15px; font-weight: 700; "
            "background-color: transparent;"
        )

        empty_hint = QLabel(
            "Ketik nama produk atau scan SKU di atas untuk memulai transaksi."
        )
        empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_hint.setStyleSheet(
            "color: #64748B; font-size: 12px; background-color: transparent;"
        )

        empty_layout.addWidget(empty_svg, alignment=Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.empty_state_label)
        empty_layout.addWidget(empty_hint)

        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setStyleSheet("background-color: transparent;")
        self.stacked_widget.addWidget(empty_container)
        self.stacked_widget.addWidget(self.table)
        self.stacked_widget.setCurrentIndex(0)

        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()

        self.clear_btn = QPushButton("Kosongkan Keranjang")
        self.clear_btn.setIcon(create_svg_icon(SVG_TRASH, 15))
        self.clear_btn.setIconSize(QSize(15, 15))
        self.clear_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.clear_btn.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.clear_btn.setStyleSheet(
            """
            QPushButton {
                background-color: rgba(251, 113, 133, 0.08);
                color: #FDA4AF;
                border: 1px solid #881337;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
                outline: none;
            }
            QPushButton:hover {
                background-color: rgba(251, 113, 133, 0.2);
                border: 1px solid #FB7185;
                color: #FFFFFF;
            }
            QPushButton:focus {
                border: 1.5px solid #22D3EE;
                color: #67E8F9;
            }
            """
        )
        self.clear_btn.clicked.connect(self.clear_cart_requested.emit)
        bottom_layout.addWidget(self.clear_btn)

        layout.addWidget(self.stacked_widget, stretch=1)
        layout.addLayout(bottom_layout)

    def _create_selectable_label(
        self,
        text: str,
        alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft
        | Qt.AlignmentFlag.AlignVCenter,
        color: str = "#F1F5F9",
        bold: bool = False,
    ) -> QLabel:
        """Membuat QLabel transparan yang teksnya dapat diblok dan disalin.

        Args:
            text: Teks yang akan ditampilkan di dalam sel.
            alignment: Perataan teks di dalam sel.
            color: Warna teks dalam format heksadesimal.
            bold: True jika teks ditampilkan tebal.

        Returns:
            Widget QLabel dengan interaksi seleksi teks aktif.
        """
        label = QLabel(text)
        label.setAlignment(alignment)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setCursor(QCursor(Qt.CursorShape.IBeamCursor))
        weight = "600" if bold else "400"
        label.setStyleSheet(
            f"""
            QLabel {{
                background-color: transparent;
                color: {color};
                font-weight: {weight};
                padding: 0px 6px;
            }}
            """
        )
        return label

    def _handle_quantity_changed(self, item_id: int, new_qty: int) -> None:
        """Meneruskan perubahan kuantitas item ke sinyal item_quantity_changed.

        Args:
            item_id: Identitas unik baris atau item keranjang.
            new_qty: Nilai kuantitas terbaru.
        """
        self.item_quantity_changed.emit(item_id, new_qty)

    def _handle_remove_clicked(self, item_id: int, _checked: bool = False) -> None:
        """Meneruskan aksi penghapusan item ke sinyal item_removed.

        Args:
            item_id: Identitas unik baris atau item keranjang.
            _checked: Status klik tombol dari sinyal Qt.
        """
        self.item_removed.emit(item_id)

    def set_items(self, items: list[dict[str, Any]]) -> None:
        """Memuat daftar item transaksi ke dalam tabel keranjang belanja.

        Args:
            items: Daftar dictionary informasi item yang memuat sku, name,
                item_type, price, qty, subtotal, dan opsi id.
        """
        self._cart_items = list(items)
        if not items:
            self.clear_cart()
            return

        focused_row: int | None = None
        for idx, spin in enumerate(self._qty_inputs):
            if spin.hasFocus():
                focused_row = idx
                break

        self._qty_inputs.clear()
        self.table.setRowCount(len(items))

        for row_idx, item in enumerate(items):
            item_id = int(item.get("id", row_idx))

            no_item = QTableWidgetItem(str(row_idx + 1))
            no_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            no_item.setForeground(QBrush(QColor("#94A3B8")))
            no_item.setFlags(no_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            sku_label = self._create_selectable_label(
                str(item.get("sku", "")),
                Qt.AlignmentFlag.AlignCenter,
                color="#7DD3FC",
                bold=True,
            )

            name_label = self._create_selectable_label(
                str(item.get("name", "")),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                color="#F8FAFC",
                bold=True,
            )

            type_item = QTableWidgetItem(str(item.get("item_type", "Produk")))
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            type_item.setForeground(QBrush(QColor("#C4B5FD")))
            type_item.setFlags(type_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            price_val = item.get("price", 0)
            price_item = QTableWidgetItem(format_rupiah(int(price_val)))
            price_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            price_item.setForeground(QBrush(QColor("#CBD5E1")))
            price_item.setFlags(price_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            qty_val = int(item.get("qty", 1))
            qty_control = QuantityControlWidget(initial_qty=qty_val)
            qty_control.quantity_changed.connect(
                partial(self._handle_quantity_changed, item_id)
            )
            self._qty_inputs.append(qty_control.qty_spin)

            subtotal_val = item.get("subtotal", price_val * qty_val)
            subtotal_item = QTableWidgetItem(format_rupiah(int(subtotal_val)))
            subtotal_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            subtotal_item.setForeground(QBrush(QColor("#34D399")))
            subtotal_font = subtotal_item.font()
            subtotal_font.setBold(True)
            subtotal_item.setFont(subtotal_font)
            subtotal_item.setFlags(subtotal_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            self.table.setItem(row_idx, 0, no_item)
            self.table.setCellWidget(row_idx, 1, sku_label)
            self.table.setCellWidget(row_idx, 2, name_label)
            self.table.setItem(row_idx, 3, type_item)
            self.table.setItem(row_idx, 4, price_item)
            self.table.setCellWidget(row_idx, 5, qty_control)
            self.table.setItem(row_idx, 6, subtotal_item)
            self.table.setCellWidget(row_idx, 7, self._create_delete_cell(item_id))

        self.stacked_widget.setCurrentIndex(1)

        if focused_row is not None and self._qty_inputs:
            target_idx = min(focused_row, len(self._qty_inputs) - 1)
            target_spin = self._qty_inputs[target_idx]
            target_spin.setFocus()
            target_spin.selectAll()

    def _create_delete_cell(self, item_id: int) -> QWidget:
        """Membuat kontainer tombol hapus item untuk kolom aksi tabel.

        Args:
            item_id: Identitas unik item yang akan dihapus saat tombol ditekan.

        Returns:
            Widget kontainer berisi tombol hapus berikon SVG.
        """
        action_widget = QWidget()
        action_widget.setStyleSheet("background-color: transparent;")
        action_layout = QHBoxLayout(action_widget)
        action_layout.setContentsMargins(4, 2, 4, 2)
        action_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        del_btn = QPushButton("Hapus")
        del_btn.setIcon(create_svg_icon(SVG_TRASH, 12))
        del_btn.setIconSize(QSize(12, 12))
        del_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        del_btn.setStyleSheet(
            """
            QPushButton {
                background-color: rgba(251, 113, 133, 0.1);
                color: #FB7185;
                border: 1px solid #BE123C;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: rgba(251, 113, 133, 0.28);
                border: 1px solid #FB7185;
                color: #FFFFFF;
            }
            """
        )
        del_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        del_btn.clicked.connect(partial(self._handle_remove_clicked, item_id))
        action_layout.addWidget(del_btn)
        return action_widget

    def clear_cart(self) -> None:
        """Mengosongkan isi tabel keranjang belanja dan menampilkan status kosong."""
        self._cart_items = []
        self._qty_inputs.clear()
        self.table.setRowCount(0)
        self.stacked_widget.setCurrentIndex(0)

    def get_items(self) -> list[dict[str, Any]]:
        """Mengembalikan salinan data item yang saat ini ada di keranjang belanja.

        Returns:
            Daftar dictionary item transaksi.
        """
        return list(self._cart_items)

    def get_qty_inputs(self) -> list[QSpinBox]:
        """Mengembalikan daftar widget QSpinBox kuantitas sesuai urutan baris tabel.

        Returns:
            Daftar QSpinBox untuk pengaturan urutan fokus Tab.
        """
        return list(self._qty_inputs)


class TransactionSummaryPanel(CardWidget):
    """Panel ringkasan nominal transaksi penjualan.

    Menampilkan rincian angka berwarna untuk subtotal, diskon, pembulatan,
    tip, dan banner sorotan total tagihan akhir.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi layout ringkasan angka transaksi.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent, border_color="#1D5B56")
        self.value_labels: dict[str, QLabel] = {}
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Menyusun baris rincian nominal dan kotak sorotan total tagihan."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(5)

        items: list[tuple[str, str, str]] = [
            ("Subtotal", "Rp 0", "#F1F5F9"),
            ("Diskon", "Rp 0", "#FBBF24"),
            ("Pembulatan", "Rp 0", "#38BDF8"),
            ("Tip / Bonus", "Rp 0", "#2DD4BF"),
        ]

        for label_text, value_text, value_color in items:
            row_layout = QHBoxLayout()
            row_layout.setContentsMargins(2, 0, 2, 0)
            lbl = QLabel(label_text)
            lbl.setStyleSheet(
                "color: #94A3B8; font-size: 12px; font-weight: 500; "
                "background-color: transparent;"
            )
            val = QLabel(value_text)
            val.setStyleSheet(
                f"color: {value_color}; font-size: 13px; font-weight: 700; "
                "background-color: transparent;"
            )
            val.setAlignment(Qt.AlignmentFlag.AlignRight)
            row_layout.addWidget(lbl)
            row_layout.addWidget(val)
            layout.addLayout(row_layout)
            self.value_labels[label_text] = val

        layout.addSpacing(4)

        total_frame = QFrame()
        total_frame.setStyleSheet(
            """
            QFrame {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(16, 185, 129, 0.16),
                    stop:1 rgba(6, 182, 212, 0.14)
                );
                border: 1px solid rgba(52, 211, 153, 0.45);
                border-radius: 10px;
            }
            """
        )
        total_box_layout = QVBoxLayout(total_frame)
        total_box_layout.setContentsMargins(12, 8, 12, 8)
        total_box_layout.setSpacing(2)

        total_header = QHBoxLayout()
        total_header.setSpacing(6)
        total_header.addWidget(create_svg_widget(SVG_RECEIPT, QSize(15, 15)))

        total_lbl = QLabel("TOTAL TAGIHAN")
        total_lbl.setStyleSheet(
            """
            QLabel {
                color: #A7F3D0;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.7px;
                border: none;
                background-color: transparent;
            }
            """
        )
        total_header.addWidget(total_lbl)
        total_header.addStretch()

        self.total_val = QLabel("Rp 0")
        self.total_val.setStyleSheet(
            """
            QLabel {
                color: #34D399;
                font-size: 24px;
                font-weight: 800;
                border: none;
                background-color: transparent;
            }
            """
        )
        self.total_val.setAlignment(Qt.AlignmentFlag.AlignLeft)

        total_box_layout.addLayout(total_header)
        total_box_layout.addWidget(self.total_val)

        layout.addWidget(total_frame)

    def update_summary(
        self,
        subtotal: int | float = 0,
        diskon: int | float = 0,
        pembulatan: int | float = 0,
        tip: int | float = 0,
        total: int | float = 0,
    ) -> None:
        """Memperbarui seluruh rincian angka ringkasan transaksi.

        Args:
            subtotal: Nilai subtotal barang.
            diskon: Nilai potongan harga atau diskon.
            pembulatan: Nilai penyesuaian pembulatan.
            tip: Nilai tip atau bonus kasir.
            total: Nilai akhir total tagihan.
        """
        if "Subtotal" in self.value_labels:
            self.value_labels["Subtotal"].setText(format_rupiah(int(subtotal)))
        if "Diskon" in self.value_labels:
            self.value_labels["Diskon"].setText(format_rupiah(int(diskon)))
        if "Pembulatan" in self.value_labels:
            self.value_labels["Pembulatan"].setText(format_rupiah(int(pembulatan)))
        if "Tip / Bonus" in self.value_labels:
            self.value_labels["Tip / Bonus"].setText(format_rupiah(int(tip)))
        self.total_val.setText(format_rupiah(int(total)))

    def reset_summary(self) -> None:
        """Mengembalikan seluruh tampilan ringkasan nominal ke nilai awal nol."""
        for val_lbl in self.value_labels.values():
            val_lbl.setText("Rp 0")
        self.total_val.setText("Rp 0")


class PaymentPanel(CardWidget):
    """Panel form input detail pembayaran.

    Menyediakan field untuk nominal bayar, metode pembayaran, data customer,
    catatan, estimasi kembalian, dan toggle cetak nota.
    """

    method_changed = Signal(str)
    amount_changed = Signal(str)
    amount_submitted = Signal()
    customer_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi form pembayaran.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent, border_color="#2E3B63")
        self._default_print_receipt: bool = False
        self._setup_ui()

    def _build_input_style(self) -> str:
        """Menyusun lembar gaya QSS seragam untuk seluruh input formulir pembayaran.

        Returns:
            String aturan QSS untuk QComboBox, QLineEdit, dan QTextEdit.
        """
        return f"""
            QComboBox, QLineEdit, QTextEdit {{
                background-color: #0B1120;
                border: 1.5px solid #283553;
                border-radius: 7px;
                padding: 5px 9px;
                color: #F1F5F9;
                font-size: 12px;
            }}
            QComboBox {{
                padding-right: 28px;
            }}
            QComboBox:hover, QLineEdit:hover, QTextEdit:hover {{
                border: 1.5px solid #3B5284;
            }}
            QComboBox:focus, QLineEdit:focus, QTextEdit:focus {{
                border: 1.5px solid #22D3EE;
                background-color: #0F172A;
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 26px;
                border: none;
                background: transparent;
            }}
            QComboBox::down-arrow {{
                image: none;
                width: 0px;
                height: 0px;
            }}
            QComboBox QLineEdit {{
                border: none;
                padding: 0px;
                background: transparent;
                color: #F1F5F9;
            }}
            QComboBox QAbstractItemView {{
                background-color: #0F172A;
                color: #F1F5F9;
                border: 1px solid #38BDF8;
                border-radius: 8px;
                padding: 4px;
                outline: none;
                selection-background-color: #1D4ED8;
                selection-color: #FFFFFF;
            }}
            {SCROLLBAR_STYLE}
        """

    def _setup_ui(self) -> None:
        """Menyusun seluruh field formulir pembayaran dan panel kembalian."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        common_input_style = self._build_input_style()
        field_label_style = (
            "color: #CBD5E1; font-size: 12px; font-weight: 600; "
            "background-color: transparent;"
        )

        amount_layout = QHBoxLayout()
        amount_layout.setSpacing(8)
        amount_lbl = QLabel("Nominal Bayar")
        amount_lbl.setFixedWidth(100)
        amount_lbl.setStyleSheet(field_label_style)
        self.amount_input = QLineEdit()
        self.amount_input.setMinimumHeight(32)
        self.amount_input.setPlaceholderText("Rp. ")
        self.amount_input.setStyleSheet(common_input_style)
        self.amount_input.textChanged.connect(self._on_amount_text_changed)
        self.amount_input.returnPressed.connect(self.amount_submitted.emit)
        amount_layout.addWidget(amount_lbl)
        amount_layout.addWidget(self.amount_input)

        method_layout = QHBoxLayout()
        method_layout.setSpacing(8)
        method_lbl = QLabel("Metode Bayar")
        method_lbl.setFixedWidth(100)
        method_lbl.setStyleSheet(field_label_style)
        self.method_combo = ModernComboBox()
        self.method_combo.addItems(["Tunai", "QRIS", "Transfer", "Belum Lunas"])
        self.method_combo.setMinimumHeight(32)
        self.method_combo.setStyleSheet(common_input_style)
        self.method_combo.currentTextChanged.connect(self._on_method_selection_changed)
        method_layout.addWidget(method_lbl)
        method_layout.addWidget(self.method_combo)

        cust_layout = QHBoxLayout()
        cust_layout.setSpacing(8)
        cust_lbl = QLabel("Nama Customer")
        cust_lbl.setFixedWidth(100)
        cust_lbl.setStyleSheet(field_label_style)
        self.cust_combo = ModernComboBox()
        self.cust_combo.setEditable(True)
        self.cust_combo.setMinimumHeight(32)
        self.cust_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.cust_combo.setStyleSheet(common_input_style)

        cust_completer = self.cust_combo.completer()
        if cust_completer is not None:
            cust_completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
            cust_completer.setFilterMode(Qt.MatchFlag.MatchContains)
            cust_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            popup = cust_completer.popup()
            if popup is not None:
                popup.setStyleSheet(
                    """
                    QAbstractItemView {
                        background-color: #0F172A;
                        color: #F1F5F9;
                        border: 1px solid #38BDF8;
                        border-radius: 6px;
                        selection-background-color: #1D4ED8;
                        selection-color: #FFFFFF;
                        padding: 3px;
                    }
                    """
                )

        cust_line = self.cust_combo.lineEdit()
        if cust_line is None:
            cust_line = QLineEdit(self.cust_combo)
            self.cust_combo.setLineEdit(cust_line)
        self.cust_input: QLineEdit = cust_line
        self.cust_input.setPlaceholderText("Opsional, misal: Pelanggan ...")
        self.cust_input.textChanged.connect(self.customer_changed.emit)
        self.cust_combo.setCurrentIndex(-1)
        self.cust_combo.clearEditText()
        cust_layout.addWidget(cust_lbl)
        cust_layout.addWidget(self.cust_combo)

        note_layout = QVBoxLayout()
        note_layout.setSpacing(6)
        note_lbl = QLabel("Catatan Kasir")
        note_lbl.setStyleSheet(field_label_style)
        self.note_input = QTextEdit()
        self.note_input.setMinimumHeight(52)
        self.note_input.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.note_input.setPlaceholderText("tulis informasi disini")
        self.note_input.setStyleSheet(common_input_style)

        change_box = QFrame()
        change_box.setStyleSheet(
            """
            QFrame {
                background-color: rgba(14, 165, 233, 0.1);
                border: 1px solid rgba(56, 189, 248, 0.35);
                border-radius: 8px;
            }
            """
        )
        change_box_layout = QHBoxLayout(change_box)
        change_box_layout.setContentsMargins(10, 6, 10, 6)
        change_box_layout.setSpacing(8)
        change_box_layout.addWidget(create_svg_widget(SVG_COINS, QSize(17, 17)))

        self.change_lbl = QLabel("Kembalian: Rp 0")
        self.change_lbl.setStyleSheet(
            """
            QLabel {
                color: #E2E8F0;
                font-size: 13px;
                font-weight: 700;
                border: none;
                background-color: transparent;
            }
            """
        )
        change_box_layout.addWidget(self.change_lbl)
        change_box_layout.addStretch()

        self.print_check = ModernToggleCheckBox("Cetak Nota Transaksi")

        note_layout.addWidget(note_lbl)
        note_layout.addWidget(self.note_input, stretch=1)
        note_layout.addWidget(change_box)
        note_layout.addWidget(self.print_check)

        layout.addLayout(amount_layout)
        layout.addLayout(method_layout)
        layout.addLayout(cust_layout)
        layout.addLayout(note_layout, stretch=1)

    def _on_amount_text_changed(self, text: str) -> None:
        """Memformat input nominal bayar menjadi format mata uang Rupiah.

        Args:
            text: Teks mentah yang baru diketikkan pengguna.
        """
        digits = "".join(ch for ch in text if ch.isdigit())
        formatted = format_rupiah(int(digits)) if digits else ""
        if self.amount_input.text() != formatted:
            self.amount_input.blockSignals(True)
            self.amount_input.setText(formatted)
            self.amount_input.setCursorPosition(len(formatted))
            self.amount_input.blockSignals(False)
        self.amount_changed.emit(formatted)

    def _on_method_selection_changed(self, method: str) -> None:
        """Menangani penyesuaian visual formulir saat metode pembayaran berganti.

        Args:
            method: Nama metode pembayaran yang dipilih.
        """
        if method == "Belum Lunas":
            self.amount_input.setPlaceholderText("Rp. 0 (Tempo) / > 1.000 (DP)")
            self.cust_input.setPlaceholderText("Wajib diisi (Piutang Pelanggan)...")
        else:
            self.amount_input.setPlaceholderText("Rp. ")
            self.cust_input.setPlaceholderText("Opsional, misal: Pelanggan ...")
        self.method_changed.emit(method)

    def get_payment_status(self) -> str:
        """Mendeteksi otomatis payment_status berdasarkan metode bayar dan nominal.

        Returns:
            String status pelunasan berupa PAID, PARTIAL, atau UNPAID.
        """
        method = self.method_combo.currentText().strip()
        raw_text = (
            self.amount_input.text()
            .replace("Rp", "")
            .replace(".", "")
            .replace(",", "")
            .strip()
        )
        parsed_amount = int(raw_text) if raw_text.isdigit() else 0

        if method == "Belum Lunas":
            if parsed_amount > 1000:
                return "PARTIAL"
            return "UNPAID"
        return "PAID"

    def validate_payment(self) -> tuple[bool, str]:
        """Memvalidasi aturan bisnis input pembayaran sebelum transaksi dieksekusi.

        Returns:
            Tuple (is_valid, error_message) hasil validasi pembayaran.
        """
        data = self.get_payment_data()
        method = data["payment_method"]
        amount = data["amount_paid"]
        cust = data["customer_name"]
        status = data["payment_status"]

        if method == "Belum Lunas":
            if 0 < amount <= 1000:
                return (
                    False,
                    "Untuk metode 'Belum Lunas', nominal bayar harus Rp 0 "
                    "(tanpa DP/tempo) atau lebih dari Rp 1.000 (uang muka / DP).",
                )
            if not cust:
                return (
                    False,
                    "Nama Customer wajib diisi untuk transaksi 'Belum Lunas' "
                    "(UNPAID / PARTIAL) agar piutang jelas tertagih ke "
                    "pelanggan tertentu.",
                )
        elif status != "PAID" and not cust:
            return (
                False,
                "Nama Customer wajib diisi ketika status pembayaran belum lunas "
                "agar piutang jelas tertagih ke pelanggan tertentu.",
            )

        return True, ""

    def get_payment_data(self) -> dict[str, Any]:
        """Mengambil seluruh data form input pembayaran saat ini.

        Returns:
            Dictionary rincian metode pembayaran, payment_status, nominal,
            nama pelanggan, catatan transaksi, dan status cetak nota.
        """
        raw_text = (
            self.amount_input.text()
            .replace("Rp", "")
            .replace(".", "")
            .replace(",", "")
            .strip()
        )
        parsed_amount = int(raw_text) if raw_text.isdigit() else 0
        method = self.method_combo.currentText().strip()
        payment_status = self.get_payment_status()

        return {
            "payment_method": method,
            "payment_status": payment_status,
            "amount_paid": parsed_amount,
            "raw_amount_text": self.amount_input.text(),
            "customer_name": self.cust_input.text().strip(),
            "note": self.note_input.toPlainText().strip(),
            "print_receipt": self.print_check.isChecked(),
        }

    def set_change_amount(self, amount: int | float) -> None:
        """Memperbarui nilai teks nominal kembalian beserta aksen warnanya.

        Args:
            amount: Nilai kembalian yang harus diberikan ke customer.
        """
        numeric_amount = int(amount)
        formatted = format_rupiah(numeric_amount)
        self.change_lbl.setText(f"Kembalian: {formatted}")

        if numeric_amount > 0:
            color = "#34D399"
        elif numeric_amount < 0:
            color = "#FB7185"
        else:
            color = "#E2E8F0"

        self.change_lbl.setStyleSheet(
            f"""
            QLabel {{
                color: {color};
                font-size: 13px;
                font-weight: 700;
                border: none;
                background-color: transparent;
            }}
            """
        )

    def clear_form(self) -> None:
        """Mengosongkan isian formulir pembayaran dan mengembalikan ke status awal."""
        self.method_combo.setCurrentIndex(0)
        self.amount_input.clear()
        self.amount_input.setPlaceholderText("Rp. ")
        self.cust_combo.blockSignals(True)
        self.cust_combo.setCurrentIndex(-1)
        self.cust_combo.clearEditText()
        self.cust_combo.blockSignals(False)
        self.cust_input.setPlaceholderText("Opsional, misal: Pelanggan ...")
        self.note_input.clear()
        self.set_change_amount(0)
        self.print_check.setChecked(self._default_print_receipt)

    def set_default_print_receipt(
        self,
        default_enabled: bool,
        apply_now: bool = True,
    ) -> None:
        """Mengatur status bawaan toggle cetak nota pada panel pembayaran.

        Args:
            default_enabled: True untuk default cetak nota setiap transaksi,
                False untuk tanpa nota.
            apply_now: Jika True, langsung menerapkan nilai bawaan ke toggle saat ini.
        """
        self._default_print_receipt = default_enabled
        if apply_now:
            self.print_check.setChecked(self._default_print_receipt)

    def set_customers(self, customers: Sequence[str | dict[str, Any]]) -> None:
        """Mengisi daftar pelanggan pada dropdown tanpa menimpa ketikan aktif.

        Args:
            customers: Daftar nama string atau dictionary pelanggan (id, name, phone).
        """
        current_text = self.cust_input.text()
        self.cust_combo.blockSignals(True)
        self.cust_input.blockSignals(True)
        self.cust_combo.clear()

        for customer in customers:
            if isinstance(customer, dict):
                name = str(customer.get("name", "")).strip()
                cust_id = customer.get("id")
                phone = str(customer.get("phone", "")).strip()
            else:
                name = customer.strip()
                cust_id = None
                phone = ""

            if not name:
                continue

            self.cust_combo.addItem(name, cust_id)
            if phone:
                idx = self.cust_combo.count() - 1
                self.cust_combo.setItemData(
                    idx,
                    f"{name} ({phone})",
                    Qt.ItemDataRole.ToolTipRole,
                )

        if current_text:
            matched_idx = self.cust_combo.findText(
                current_text,
                Qt.MatchFlag.MatchFixedString,
            )
            self.cust_combo.setCurrentIndex(matched_idx)
            self.cust_combo.setEditText(current_text)
        else:
            self.cust_combo.setCurrentIndex(-1)
            self.cust_combo.clearEditText()

        self.cust_input.blockSignals(False)
        self.cust_combo.blockSignals(False)

    def set_payment_amount(self, amount: int | float | str) -> None:
        """Memperbarui teks pada input nominal pembayaran.

        Args:
            amount: Nilai nominal yang akan diisikan ke form.
        """
        self.amount_input.setText(str(amount))

    def set_payment_methods(self, methods: list[str]) -> None:
        """Memperbarui daftar opsi metode pembayaran yang tersedia.

        Args:
            methods: Daftar string metode pembayaran.
        """
        self.method_combo.clear()
        self.method_combo.addItems(methods)


class TransactionActionPanel(CardWidget):
    """Panel aksi utama untuk eksekusi akhir transaksi.

    Menampilkan grid tombol aksi pembayaran dan modifikasi transaksi
    dengan gradasi warna cerah dan ikon SVG.
    """

    discount_clicked = Signal()
    rounding_clicked = Signal()
    tip_clicked = Signal()
    pay_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi grid tombol aksi transaksi.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent, border_color="#2A3B63")
        self._setup_ui()

    def _build_gradient_button_style(
        self,
        start_color: str,
        end_color: str,
        hover_start: str,
        hover_end: str,
        text_color: str,
    ) -> str:
        """Membuat string QSS tombol dengan gradasi neon dan state interaktif.

        Args:
            start_color: Warna awal gradasi kondisi normal.
            end_color: Warna akhir gradasi kondisi normal.
            hover_start: Warna awal gradasi saat kursor melayang.
            hover_end: Warna akhir gradasi saat kursor melayang.
            text_color: Warna teks tombol.

        Returns:
            Lembar gaya QSS lengkap untuk QPushButton.
        """
        return f"""
            QPushButton {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 {start_color},
                    stop:1 {end_color}
                );
                color: {text_color};
                border: none;
                border-radius: 9px;
                padding: 9px 10px;
                font-weight: 800;
                font-size: 13px;
                outline: none;
            }}
            QPushButton:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 {hover_start},
                    stop:1 {hover_end}
                );
            }}
            QPushButton:pressed {{
                background-color: {end_color};
            }}
            QPushButton:focus {{
                border: 2px solid #F8FAFC;
                padding: 7px 8px;
            }}
            QPushButton:disabled {{
                background-color: #1E293B;
                color: #64748B;
                border: 1px solid #334155;
            }}
        """

    def _setup_ui(self) -> None:
        """Menyusun grid 2x2 tombol Diskon, Pembulatan, Tip, dan Bayar."""
        layout = QGridLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        self.btn_diskon = QPushButton("Diskon")
        self.btn_diskon.setIcon(create_svg_icon(SVG_DISCOUNT, 16))
        self.btn_diskon.setIconSize(QSize(16, 16))
        self.btn_diskon.setStyleSheet(
            self._build_gradient_button_style(
                "#FBBF24",
                "#F97316",
                "#FDE047",
                "#FB923C",
                "#1E1B4B",
            )
        )
        self.btn_diskon.clicked.connect(self.discount_clicked.emit)

        self.btn_pembulatan = QPushButton("Pembulatan")
        self.btn_pembulatan.setIcon(create_svg_icon(SVG_ROUNDING, 16))
        self.btn_pembulatan.setIconSize(QSize(16, 16))
        self.btn_pembulatan.setStyleSheet(
            self._build_gradient_button_style(
                "#38BDF8",
                "#6366F1",
                "#7DD3FC",
                "#818CF8",
                "#FFFFFF",
            )
        )
        self.btn_pembulatan.clicked.connect(self.rounding_clicked.emit)

        self.btn_tip = QPushButton("Tip / Bonus")
        self.btn_tip.setIcon(create_svg_icon(SVG_TIP, 16))
        self.btn_tip.setIconSize(QSize(16, 16))
        self.btn_tip.setStyleSheet(
            self._build_gradient_button_style(
                "#14B8A6",
                "#0EA5E9",
                "#2DD4BF",
                "#38BDF8",
                "#FFFFFF",
            )
        )
        self.btn_tip.clicked.connect(self.tip_clicked.emit)

        self.btn_bayar = QPushButton("Bayar")
        self.btn_bayar.setIcon(create_svg_icon(SVG_PAY, 17))
        self.btn_bayar.setIconSize(QSize(17, 17))
        self.btn_bayar.setStyleSheet(
            self._build_gradient_button_style(
                "#10B981",
                "#06B6D4",
                "#34D399",
                "#22D3EE",
                "#042F2E",
            )
        )
        pay_glow = QGraphicsDropShadowEffect(self.btn_bayar)
        pay_glow.setBlurRadius(16.0)
        pay_glow.setOffset(0.0, 2.0)
        pay_glow.setColor(QColor(16, 185, 129, 95))
        self.btn_bayar.setGraphicsEffect(pay_glow)
        self.btn_bayar.clicked.connect(self.pay_clicked.emit)

        action_buttons = [
            self.btn_diskon,
            self.btn_pembulatan,
            self.btn_tip,
            self.btn_bayar,
        ]
        for btn in action_buttons:
            btn.setMinimumHeight(38)
            btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            btn.installEventFilter(self)

        layout.addWidget(self.btn_diskon, 0, 0)
        layout.addWidget(self.btn_pembulatan, 0, 1)
        layout.addWidget(self.btn_tip, 1, 0)
        layout.addWidget(self.btn_bayar, 1, 1)

    def set_pay_enabled(self, enabled: bool) -> None:
        """Mengatur status ketersediaan tombol Bayar.

        Args:
            enabled: True jika tombol aktif, False jika dinonaktifkan.
        """
        self.btn_bayar.setEnabled(enabled)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Menangkap tombol Enter saat fokus berada pada tombol aksi.

        Args:
            watched: Objek widget yang sedang dipantau.
            event: Objek event yang terjadi pada widget.

        Returns:
            True jika event ditangani, selain itu diteruskan ke superclass.
        """
        if (
            isinstance(watched, QPushButton)
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        ):
            watched.animateClick()
            return True
        return super().eventFilter(watched, event)


class DashboardPOS(QWidget):
    """Komponen utama (root) yang merakit seluruh bagian UI Dashboard POS.

    Menggabungkan sidebar navigasi, area transaksi utama, dan panel
    samping kanan menggunakan layout dinamis.
    """

    navigation_requested = Signal(str)
    search_requested = Signal(str, str)
    add_to_cart_requested = Signal()
    clear_cart_requested = Signal()
    item_removed = Signal(int)
    item_quantity_changed = Signal(int, int)
    discount_requested = Signal()
    rounding_requested = Signal()
    tip_requested = Signal()
    checkout_requested = Signal()
    payment_amount_changed = Signal(str)
    payment_method_changed = Signal(str)
    page_entered = Signal()

    _transaksi_helper: DashboardTransaksiHelper
    _transaksi_controller: TransactionController

    def __init__(
        self,
        user_name: str = "KASIR",
        user_role: str = "USER",
        parent: QWidget | None = None,
        allow_custom_date: bool = False,
        show_sidebar: bool = True,
    ) -> None:
        """Menginisialisasi dan merakit seluruh sub-komponen dashboard.

        Args:
            user_name: Nama kasir yang sedang login, diteruskan ke TransactionHeader.
            user_role: Role pengguna yang sedang login, diteruskan ke TransactionHeader.
            parent: Widget induk opsional.
            allow_custom_date: Jika True, mengaktifkan input tanggal transaksi manual.
            show_sidebar: Jika False, menyembunyikan sidebar navigasi internal.
        """
        super().__init__(parent)
        self._allow_custom_date: bool = allow_custom_date
        self._show_sidebar: bool = show_sidebar
        self.setObjectName("dashboardRoot")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            """
            QWidget#dashboardRoot {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #090D18,
                    stop:0.55 #0F172A,
                    stop:1 #0B1325
                );
            }
            QWidget#transparentPane {
                background-color: transparent;
            }
            """
        )

        self._setup_layout(user_name, user_role)
        self._connect_signals()

        self.shortcut_pay = QShortcut(QKeySequence("Ctrl+B"), self)
        self.shortcut_pay.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.shortcut_pay.activated.connect(self._on_shortcut_pay)

        self.shortcut_search = QShortcut(QKeySequence("F1"), self)
        self.shortcut_search.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.shortcut_search.activated.connect(self.focus_search_input)

        self._update_cart_tab_order()

    def _setup_layout(self, user_name: str, user_role: str) -> None:
        """Menyusun sidebar, panel tengah transaksi, dan panel kanan pembayaran.

        Args:
            user_name: Nama kasir aktif.
            user_role: Role akses kasir aktif.
        """
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = Sidebar()
        if not self._show_sidebar:
            self.sidebar.hide()

        center_widget = QWidget()
        center_widget.setObjectName("transparentPane")
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(20, 12, 10, 20)
        center_layout.setSpacing(14)

        self.header = TransactionHeader(
            user_name=user_name,
            user_role=user_role,
            allow_custom_date=self._allow_custom_date,
        )
        self.search_panel = ProductSearchPanel()
        self.cart_panel = CartPanel()

        center_layout.addWidget(self.header)
        center_layout.addWidget(self.search_panel)
        center_layout.addWidget(self.cart_panel, stretch=1)

        right_widget = QWidget()
        right_widget.setObjectName("transparentPane")
        right_widget.setFixedWidth(360)
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(10, 16, 20, 20)
        right_layout.setSpacing(12)

        self.summary_panel = TransactionSummaryPanel()
        self.payment_panel = PaymentPanel()
        self.action_panel = TransactionActionPanel()

        right_layout.addWidget(self.summary_panel)
        right_layout.addWidget(self.payment_panel, stretch=1)
        right_layout.addWidget(self.action_panel)

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(center_widget, stretch=1)
        main_layout.addWidget(right_widget)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal sub-panel ke sinyal publik DashboardPOS."""
        self.sidebar.nav_changed.connect(self.navigation_requested.emit)
        self.search_panel.search_submitted.connect(self.search_requested.emit)
        self.search_panel.add_requested.connect(self.add_to_cart_requested.emit)
        self.cart_panel.clear_cart_requested.connect(self.clear_cart_requested.emit)
        self.cart_panel.item_removed.connect(self.item_removed.emit)
        self.cart_panel.item_quantity_changed.connect(self.item_quantity_changed.emit)
        self.action_panel.discount_clicked.connect(self.discount_requested.emit)
        self.action_panel.rounding_clicked.connect(self.rounding_requested.emit)
        self.action_panel.tip_clicked.connect(self.tip_requested.emit)
        self.action_panel.pay_clicked.connect(self.checkout_requested.emit)
        self.payment_panel.amount_changed.connect(self.payment_amount_changed.emit)
        self.payment_panel.amount_submitted.connect(self._on_amount_submitted)
        self.payment_panel.method_changed.connect(self.payment_method_changed.emit)

    def set_user_info(self, user_name: str, user_role: str) -> None:
        """Memperbarui informasi identitas kasir dan level akses pengguna.

        Args:
            user_name: Nama pengguna aktif.
            user_role: Peran akses pengguna.
        """
        self.header.set_user_info(user_name, user_role)

    def get_custom_sale_datetime(self) -> datetime | None:
        """Mengembalikan tanggal dan waktu transaksi manual jika mode aktif.

        Returns:
            Objek datetime pilihan pengguna atau None untuk mode tanggal otomatis.
        """
        return self.header.get_sale_datetime()

    def set_custom_sale_datetime(self, value: datetime) -> None:
        """Menetapkan tanggal dan waktu transaksi pada input mode tanggal manual.

        Args:
            value: Objek datetime Python untuk diisikan ke pemilih tanggal.
        """
        self.header.set_sale_datetime(value)

    def _update_cart_tab_order(self) -> None:
        """Mengatur urutan fokus Tab dari pencarian ke Qty lalu ke nominal bayar."""
        qty_inputs = self.cart_panel.get_qty_inputs()
        if not qty_inputs:
            QWidget.setTabOrder(
                self.search_panel.search_input,
                self.payment_panel.amount_input,
            )
            return

        QWidget.setTabOrder(self.search_panel.search_input, qty_inputs[0])
        for idx in range(len(qty_inputs) - 1):
            QWidget.setTabOrder(qty_inputs[idx], qty_inputs[idx + 1])
        QWidget.setTabOrder(qty_inputs[-1], self.payment_panel.amount_input)

    def set_cart_items(self, items: list[dict[str, Any]]) -> None:
        """Memperbarui daftar item transaksi yang ditampilkan di keranjang belanja.

        Args:
            items: Daftar dictionary data item transaksi.
        """
        self.cart_panel.set_items(items)
        self._update_cart_tab_order()

    def set_default_print_receipt(
        self,
        default_enabled: bool,
        apply_now: bool = True,
    ) -> None:
        """Memperbarui status bawaan toggle cetak nota pada panel pembayaran.

        Args:
            default_enabled: True untuk default cetak nota setiap transaksi,
                False untuk tanpa nota.
            apply_now: Jika True, langsung menerapkan nilai bawaan ke toggle saat ini.
        """
        self.payment_panel.set_default_print_receipt(
            default_enabled=default_enabled,
            apply_now=apply_now,
        )

    def get_cart_items(self) -> list[dict[str, Any]]:
        """Mengambil data item yang sedang berada di dalam keranjang belanja.

        Returns:
            Daftar data barang dalam keranjang.
        """
        return self.cart_panel.get_items()

    def update_summary(
        self,
        subtotal: int | float = 0,
        diskon: int | float = 0,
        pembulatan: int | float = 0,
        tip: int | float = 0,
        total: int | float = 0,
    ) -> None:
        """Memperbarui seluruh nilai nominal pada ringkasan transaksi.

        Args:
            subtotal: Nilai subtotal barang.
            diskon: Nilai diskon potongan.
            pembulatan: Nilai penyesuaian pembulatan.
            tip: Nilai tip kasir.
            total: Nilai total tagihan akhir.
        """
        self.summary_panel.update_summary(
            subtotal=subtotal,
            diskon=diskon,
            pembulatan=pembulatan,
            tip=tip,
            total=total,
        )

    def get_payment_data(self) -> dict[str, Any]:
        """Mengambil data isian metode pembayaran dan detail transaksi saat ini.

        Returns:
            Dictionary rincian pembayaran dari form.
        """
        return self.payment_panel.get_payment_data()

    def validate_payment(self) -> tuple[bool, str]:
        """Memvalidasi aturan formulir pembayaran sebelum transaksi dieksekusi.

        Returns:
            Tuple (is_valid, error_message).
        """
        return self.payment_panel.validate_payment()

    def set_change_amount(self, amount: int | float) -> None:
        """Memperbarui nominal estimasi kembalian customer pada panel pembayaran.

        Args:
            amount: Nilai kembalian yang dihitung.
        """
        self.payment_panel.set_change_amount(amount)

    def set_payment_amount(self, amount: int | float | str) -> None:
        """Memperbarui teks nominal pembayaran pada panel pembayaran.

        Args:
            amount: Nilai nominal yang akan diisikan.
        """
        self.payment_panel.set_payment_amount(amount)

    def set_customers(self, customers: Sequence[str | dict[str, Any]]) -> None:
        """Memperbarui daftar pelanggan pada dropdown auto-completer pembayaran.

        Args:
            customers: Daftar nama string atau dictionary pelanggan dari database.
        """
        self.payment_panel.set_customers(customers)

    def on_page_entered(self) -> None:
        """Hook siklus hidup yang dipanggil MainShell saat halaman dibuka."""
        self.page_entered.emit()

    def _on_amount_submitted(self) -> None:
        """Memicu klik tombol Bayar saat kasir menekan Enter pada input nominal."""
        if self.action_panel.btn_bayar.isEnabled():
            self.action_panel.btn_bayar.animateClick()

    def _on_shortcut_pay(self) -> None:
        """Memicu klik tombol Bayar saat shortcut Ctrl+B ditekan."""
        if self.action_panel.btn_bayar.isEnabled():
            self.action_panel.btn_bayar.animateClick()

    def clear_transaction(self) -> None:
        """Mengosongkan keranjang, ringkasan transaksi, dan formulir bayar."""
        self.cart_panel.clear_cart()
        self.summary_panel.reset_summary()
        self.payment_panel.clear_form()
        self.search_panel.clear_search()
        self._update_cart_tab_order()
        QTimer.singleShot(0, self.focus_search_input)

    def focus_search_input(self) -> None:
        """Memindahkan fokus keyboard ke input pencarian produk."""
        self.search_panel.search_input.setFocus()
        self.search_panel.search_input.selectAll()

    def showEvent(self, event: QShowEvent) -> None:
        """Memfokuskan kolom pencarian secara otomatis saat halaman tampil pertama kali.

        Args:
            event: Objek event saat widget ditampilkan.
        """
        super().showEvent(event)
        QTimer.singleShot(0, self.focus_search_input)
