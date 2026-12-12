"""Modul antarmuka pengguna (UI) halaman Pemasukan Kas berbasis PySide6.

Halaman ini murni lapisan tampilan untuk mencatat kas masuk manual di luar
penjualan. Seluruh data masuk melalui metode publik halaman, sedangkan setiap
aksi pengguna keluar melalui sinyal Qt. Modul ini tidak membuka koneksi
database, tidak menjalankan SQL, dan tidak memuat logika bisnis.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, TypedDict, cast, override

from PySide6.QtCore import (
    QAbstractTableModel,
    QDate,
    QDateTime,
    QModelIndex,
    QPersistentModelIndex,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QHideEvent,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPalette,
    QPen,
    QRadialGradient,
    QShortcut,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListView,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ui.customwindowtitlebar import (
    ICON_PATHS,
    FramelessMainWindow,
    TitleBarIconConfig,
)
from ui.dialog.dialogbatalkeluar import VoidTransactionDialog
from util.customtooltip import TooltipPosition, attach_tooltip
from util.helper.formatrupiah import format_ribuan, format_rupiah
from util.helper.svg_helper import build_svg_icon

if TYPE_CHECKING:
    from ui.pengeluaran_page import ExpenseRow

INVALID_INDEX = QModelIndex()

SVG_REFRESH = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M20 11a8 8 0 0 0-14.3-4.4L4 8.5'/>"
    "<path d='M4 4v4.5h4.5'/>"
    "<path d='M4 13a8 8 0 0 0 14.3 4.4L20 15.5'/>"
    "<path d='M20 20v-4.5h-4.5'/>"
    "</svg>"
)

SVG_SAVE = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.3' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='9.5' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M7.5 12.5l3 3 6-6.5'/>"
    "</svg>"
)

SVG_CLEAR = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M14.5 4.5l5 5-9.5 9.5H7l-3.5-3.5a1.5 1.5 0 0 1 0-2z' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M9 9.5l5.5 5.5'/>"
    "<path d='M10 19h10'/>"
    "</svg>"
)

SVG_VOID = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M4 7h16'/>"
    "<path d='M9 7V4.5h6V7'/>"
    "<path d='M10 11v6M14 11v6'/>"
    "</svg>"
)

SVG_SEARCH = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='10.5' cy='10.5' r='6.5' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M15.5 15.5l5 5'/>"
    "</svg>"
)

SVG_CATEGORY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<rect x='3.5' y='3.5' width='7' height='7' rx='2' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<circle cx='17' cy='7' r='3.8'/>"
    "<path d='M7 13.5l4 7H3z'/>"
    "<rect x='13.5' y='13.5' width='7' height='7' rx='2' "
    "fill='{color}' fill-opacity='0.2'/>"
    "</svg>"
)

SVG_CLOCK = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='9' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M12 7v5l3.5 2'/>"
    "</svg>"
)

SVG_METHOD = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<rect x='2.5' y='5' width='19' height='14' rx='3' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M2.5 10h19'/>"
    "<path d='M6 15h4'/>"
    "</svg>"
)

SVG_REF = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M9.5 4l-2 16M16.5 4l-2 16M5 9h15M4 15h15'/>"
    "</svg>"
)

SVG_DESC = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 3h9l4 4v14H6z' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M9 11h7M9 14.5h7M9 18h4'/>"
    "</svg>"
)

SVG_USER = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='8' r='4' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M4.5 20.5a7.5 6.5 0 0 1 15 0' fill='{color}' fill-opacity='0.2'/>"
    "</svg>"
)

SVG_INFO = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='9' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M12 11v5M12 8v0.1'/>"
    "</svg>"
)

SVG_CASH_IN = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<rect x='2.5' y='7' width='19' height='13' rx='3' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M2.5 11h19'/>"
    "<path d='M12 2.5v7M9 6.5l3 3 3-3'/>"
    "</svg>"
)

SVG_WALLET = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M3 7.5A2.5 2.5 0 0 1 5.5 5H18v3' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<rect x='3' y='8' width='18' height='12' rx='3' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M16 14h1.5'/>"
    "</svg>"
)

SVG_BUILDING = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M4 20V10l5 3.5V10l5 3.5V4h5v16z' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M3 20.5h18'/>"
    "</svg>"
)

SVG_SPARK = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z' "
    "fill='{color}' fill-opacity='0.2'/>"
    "</svg>"
)

SVG_RECEIPT = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 3h12v18l-3-2-3 2-3-2-3 2z' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M9 8h6M9 12h6'/>"
    "</svg>"
)

SVG_CALENDAR = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<rect x='3.5' y='5' width='17' height='15.5' rx='3' "
    "fill='{color}' fill-opacity='0.2'/>"
    "<path d='M3.5 10h17M8 3v4M16 3v4'/>"
    "</svg>"
)

SVG_CHEVRON_LEFT = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.4' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M14.5 6l-6 6 6 6'/>"
    "</svg>"
)

SVG_CHEVRON_RIGHT = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.4' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M9.5 6l6 6-6 6'/>"
    "</svg>"
)

SVG_EMPTY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 96 96' fill='none'>"
    "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
    "<stop offset='0' stop-color='#22D3EE'/>"
    "<stop offset='0.55' stop-color='#34D399'/>"
    "<stop offset='1' stop-color='#8B5CF6'/>"
    "</linearGradient></defs>"
    "<circle cx='48' cy='48' r='44' fill='#34D399' fill-opacity='0.1'/>"
    "<rect x='20' y='34' width='56' height='36' rx='9' "
    "fill='#1B1F3A' stroke='url(#g)' stroke-width='3'/>"
    "<path d='M20 47h56' stroke='url(#g)' stroke-width='3'/>"
    "<circle cx='48' cy='38' r='10' fill='#0F1123' "
    "stroke='url(#g)' stroke-width='3'/>"
    "<path d='M48 32v11M44 39l4 4 4-4' stroke='{color}' "
    "stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>"
    "<path d='M34 56h10M52 56h10' stroke='{color}' stroke-width='3' "
    "stroke-linecap='round'/>"
    "<circle cx='18' cy='30' r='3' fill='#FBBF24'/>"
    "<circle cx='80' cy='26' r='4' fill='#F472B6'/>"
    "<circle cx='78' cy='72' r='3' fill='#22D3EE'/>"
    "</svg>"
)

C_CYAN = "#22D3EE"
C_BLUE = "#4F7CFF"
C_VIOLET = "#8B5CF6"
C_PINK = "#F472B6"
C_AMBER = "#FBBF24"
C_GREEN = "#34D399"
C_RED = "#FB4D6D"
C_MUTED = "#9AA3C7"

INPUT_QSS = """
QLineEdit, QComboBox, QDateEdit, QDateTimeEdit, QPlainTextEdit {
    background-color: #0F1123;
    color: #EEF0FF;
    border: 1px solid #2D325A;
    border-radius: 10px;
    padding: 0px 12px;
    font-size: 13px;
    selection-background-color: #7C3AED;
    selection-color: #FFFFFF;
}
QPlainTextEdit { padding: 6px 8px; }
QLineEdit:hover, QComboBox:hover, QDateEdit:hover,
QDateTimeEdit:hover, QPlainTextEdit:hover { border-color: #4B5394; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus,
QDateTimeEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #22D3EE;
    background-color: #121631;
}
QLineEdit:disabled, QComboBox:disabled, QDateEdit:disabled,
QDateTimeEdit:disabled, QPlainTextEdit:disabled {
    color: #606789;
    background-color: #14162A;
    border-color: #23264A;
}
QComboBox, QDateEdit, QDateTimeEdit { padding-right: 30px; }
QComboBox::drop-down, QDateEdit::drop-down, QDateTimeEdit::drop-down {
    subcontrol-origin: border;
    subcontrol-position: center right;
    border: none;
    background: transparent;
    width: 30px;
}
QComboBox::down-arrow, QDateEdit::down-arrow, QDateTimeEdit::down-arrow {
    image: none;
    width: 0px;
    height: 0px;
}
QComboBox QAbstractItemView {
    background-color: #181B35;
    color: #EEF0FF;
    border: 1px solid #8B5CF6;
    padding: 4px;
    outline: none;
}
QComboBox QAbstractItemView::item {
    min-height: 28px;
    padding: 0px 8px;
    border-radius: 6px;
}
QComboBox QAbstractItemView::item:hover,
QComboBox QAbstractItemView::item:selected {
    background-color: #4C2FB5;
    color: #FFFFFF;
}
QCalendarWidget QWidget#qt_calendar_navigationbar {
    background-color: #241B52;
}
QCalendarWidget QToolButton {
    color: #FFFFFF;
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 4px 8px;
    font-weight: 700;
}
QCalendarWidget QToolButton:hover { background-color: #4C2FB5; }
QCalendarWidget QSpinBox {
    background-color: #0F1123;
    color: #FFFFFF;
}
QCalendarWidget QMenu { background-color: #181B35; color: #EEF0FF; }
QCalendarWidget QAbstractItemView {
    background-color: #141730;
    alternate-background-color: #1D2144;
    color: #EEF0FF;
    selection-background-color: #7C3AED;
    selection-color: #FFFFFF;
    outline: none;
}
QCalendarWidget QAbstractItemView:disabled { color: #5B618A; }
"""

PAGE_QSS = """
QWidget#PemasukanPage {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #17123A, stop:0.45 #0E1022, stop:1 #0B1A2C);
}
QWidget#PemasukanRightPanel, QWidget#PemasukanSummaryCards,
QWidget#PemasukanFormWidget {
    background: transparent;
}
QLabel#PageTitle {
    color: #FFFFFF;
    font-size: 22px;
    font-weight: 800;
    background: transparent;
}
QLabel#PageSubtitle {
    color: #9AA3C7;
    font-size: 12px;
    background: transparent;
}
QLabel#SectionTitle {
    color: #FFFFFF;
    font-size: 15px;
    font-weight: 700;
    background: transparent;
}
QLabel#HintLabel {
    color: #A5B4FC;
    background-color: rgba(99, 102, 241, 0.12);
    border: 1px solid rgba(99, 102, 241, 0.35);
    border-radius: 8px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#AddExpenseButton {
    background-color: rgba(244, 114, 182, 0.12);
    color: #FBCFE8;
    border: 1px solid rgba(244, 114, 182, 0.6);
    border-radius: 10px;
    padding: 0px 16px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#AddExpenseButton:hover, QPushButton#AddExpenseButton:focus {
    background-color: rgba(244, 114, 182, 0.26);
    border-color: #F472B6;
    color: #FFFFFF;
}
QPushButton#AddExpenseButton:disabled {
    background-color: #1D2040;
    border-color: #2D325A;
    color: #606789;
}
QPushButton#RefreshButton {
    background-color: rgba(34, 211, 238, 0.1);
    color: #CFFAFE;
    border: 1px solid rgba(34, 211, 238, 0.55);
    border-radius: 10px;
    padding: 0px 16px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#RefreshButton:hover, QPushButton#RefreshButton:focus {
    background-color: rgba(34, 211, 238, 0.25);
    border-color: #22D3EE;
    color: #FFFFFF;
}
QPushButton#RefreshButton:disabled {
    background-color: #1D2040;
    border-color: #2D325A;
    color: #606789;
}
QSplitter#MainSplitter { background: transparent; }
QSplitter#MainSplitter::handle:horizontal {
    background: transparent;
    width: 10px;
}
QSplitter#MainSplitter::handle:horizontal:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 transparent, stop:0.5 #8B5CF6, stop:1 transparent);
}
QTableView#HistoryTable {
    background-color: #151730;
    alternate-background-color: #1A1D3A;
    color: #E6E9FF;
    border: 1px solid #2D325A;
    border-radius: 12px;
    padding: 2px;
    font-size: 12px;
    selection-background-color: #3B2A80;
    selection-color: #FFFFFF;
    outline: none;
}
QTableView#HistoryTable::item {
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #23264A;
}
QTableView#HistoryTable::item:selected {
    background-color: #3B2A80;
}
QTableView#HistoryTable QHeaderView { background: transparent; }
QTableView#HistoryTable QHeaderView::section {
    background-color: #242052;
    color: #D5CCFF;
    font-size: 11px;
    font-weight: 700;
    padding: 8px 18px 8px 10px;
    border: none;
    border-bottom: 2px solid #8B5CF6;
}
QWidget#HistoryStack { background: transparent; }
QWidget#EmptyState {
    background-color: #151730;
    border: 1px dashed #414780;
    border-radius: 12px;
}
QLabel#EmptyIcon { background: transparent; }
QLabel#EmptyTitle {
    color: #FFFFFF;
    font-size: 15px;
    font-weight: 700;
    background: transparent;
}
QLabel#EmptySubtitle {
    color: #9AA3C7;
    font-size: 12px;
    background: transparent;
}
QPushButton#VoidButton {
    background-color: rgba(251, 77, 109, 0.14);
    color: #FFD0D8;
    border: 1px solid #FB4D6D;
    border-radius: 10px;
    padding: 0px 14px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#VoidButton:hover, QPushButton#VoidButton:focus {
    background-color: #BE1E45;
    color: #FFFFFF;
}
QPushButton#VoidButton:pressed { background-color: #9F1239; }
QPushButton#VoidButton:disabled {
    background-color: transparent;
    border-color: #2D325A;
    color: #606789;
}
QLabel#StatusLabel {
    color: #67E8F9;
    background-color: rgba(34, 211, 238, 0.1);
    border: 1px solid rgba(34, 211, 238, 0.4);
    border-radius: 10px;
    font-size: 12px;
    font-weight: 600;
    padding: 8px 12px;
}
"""


def _icon_label(svg: str, color: str, size: int, parent: QWidget) -> QLabel:
    """Membuat label berisi ikon SVG berwarna.

    Args:
        svg: Markup SVG yang akan dirender.
        color: Warna ikon dalam format heksadesimal.
        size: Ukuran sisi ikon dalam piksel.
        parent: Widget induk label.

    Returns:
        Label berisi ikon SVG berukuran tetap.
    """
    label = QLabel(parent)
    label.setPixmap(build_svg_icon(svg, color, size).pixmap(size, size))
    label.setStyleSheet("background: transparent; border: none;")
    return label


def _field_header(text: str, svg: str, color: str, parent: QWidget) -> QHBoxLayout:
    """Membuat baris judul field berupa ikon kecil dan teks label.

    Args:
        text: Judul field yang ditampilkan.
        svg: Markup SVG ikon field.
        color: Warna ikon field.
        parent: Widget induk untuk ikon dan label.

    Returns:
        Tata letak horizontal berisi ikon dan teks judul.
    """
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(6)
    row.addWidget(_icon_label(svg, color, 14, parent))
    label = QLabel(text, parent)
    label.setObjectName("FieldLabel")
    row.addWidget(label)
    row.addStretch(1)
    return row


def _paint_calendar_icon(widget: QWidget) -> None:
    """Menggambar ikon kalender di sisi kanan input tanggal.

    Args:
        widget: Input tanggal yang akan digambar ikonnya.
    """
    painter = QPainter(widget)
    color = C_PINK if widget.isEnabled() else "#4A5075"
    pixmap = build_svg_icon(SVG_CALENDAR, color, 16).pixmap(16, 16)
    painter.drawPixmap(widget.width() - 26, (widget.height() - 16) // 2, pixmap)


def _style_calendar(edit: QDateTimeEdit) -> None:
    """Mengganti ikon navigasi kalender popup agar terlihat di latar gelap.

    Args:
        edit: Input tanggal yang memiliki kalender popup.
    """
    calendar = edit.calendarWidget()
    if calendar is None:
        return
    for name, svg in (
        ("qt_calendar_prevmonth", SVG_CHEVRON_LEFT),
        ("qt_calendar_nextmonth", SVG_CHEVRON_RIGHT),
    ):
        button = calendar.findChild(QToolButton, name)
        if button is not None:
            button.setIcon(build_svg_icon(svg, "#FFFFFF", 16))


class NeonComboBox(QComboBox):
    """QComboBox dengan panah chevron yang digambar sendiri."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi combo box dengan kursor tangan dan daftar khusus.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setView(QListView(self))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar chevron neon di sisi kanan combo box.

        Args:
            event: Event paint dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(C_CYAN if self.isEnabled() else "#4A5075"), 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        x_pos = self.width() - 18
        y_pos = self.height() / 2
        painter.drawPolyline(
            [
                QPointF(x_pos - 4, y_pos - 2),
                QPointF(x_pos, y_pos + 2),
                QPointF(x_pos + 4, y_pos - 2),
            ]
        )


class NeonDateEdit(QDateEdit):
    """QDateEdit dengan ikon kalender berwarna."""

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar input tanggal beserta ikon kalender.

        Args:
            event: Event paint dari Qt.
        """
        super().paintEvent(event)
        _paint_calendar_icon(self)


class NeonDateTimeEdit(QDateTimeEdit):
    """QDateTimeEdit dengan ikon kalender berwarna."""

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar input tanggal dan waktu beserta ikon kalender.

        Args:
            event: Event paint dari Qt.
        """
        super().paintEvent(event)
        _paint_calendar_icon(self)


class IncomeCategoryItem(TypedDict):
    """Data kategori kas masuk yang dikirim backend ke halaman.

    Attributes:
        id: ID unik kategori pada tabel finance_categories.
        name: Nama kategori yang ditampilkan kepada pengguna.
        activity_type: Tipe aktivitas 'OPERATIONAL' atau 'NON_OPERATIONAL'.
        is_active: Menandakan kategori masih aktif atau telah dinonaktifkan.
    """

    id: int
    name: str
    activity_type: str
    is_active: bool


class IncomeInput(TypedDict):
    """Data input kas masuk yang dikirim ke backend saat menyimpan.

    Attributes:
        category_id: ID kategori yang dipilih atau None bila belum dipilih.
        transaction_date: Tanggal dan waktu transaksi 'yyyy-MM-dd HH:mm:ss'.
        amount: Nominal kas masuk dalam satuan Rupiah bulat.
        payment_method: Metode pembayaran, misalnya 'Tunai'.
        reference_number: Nomor referensi opsional atau None jika kosong.
        description: Keterangan transaksi tanpa spasi di awal atau akhir.
    """

    category_id: int | None
    transaction_date: str
    amount: int
    payment_method: str
    reference_number: str | None
    description: str


class IncomeRow(TypedDict):
    """Satu baris riwayat kas masuk untuk ditampilkan pada tabel.

    Attributes:
        id: ID unik transaksi yang disimpan di model tabel.
        transaction_date: Tanggal dan waktu transaksi.
        category_name: Nama kategori kas masuk.
        activity_type: Tipe aktivitas 'OPERATIONAL' atau 'NON_OPERATIONAL'.
        description: Keterangan transaksi.
        reference_number: Nomor referensi atau None.
        payment_method: Metode pembayaran.
        amount: Nominal dalam satuan Rupiah bulat.
        created_by: Nama pencatat transaksi.
        is_void: 1 bila transaksi dibatalkan, 0 bila masih aktif.
        void_reason: Alasan pembatalan atau None bila transaksi aktif.
    """

    id: int
    transaction_date: str
    category_name: str
    activity_type: str
    description: str
    reference_number: str | None
    payment_method: str
    amount: int
    created_by: str
    is_void: int
    void_reason: str | None


class IncomeFilter(TypedDict):
    """Parameter filter riwayat kas masuk yang dikirim ke backend.

    Attributes:
        date_from: Tanggal awal filter 'yyyy-MM-dd'.
        date_to: Tanggal akhir filter 'yyyy-MM-dd'.
        category_id: ID kategori atau None untuk semua kategori.
        activity_type: 'OPERATIONAL', 'NON_OPERATIONAL', atau None.
        is_void: 0 untuk aktif, 1 untuk dibatalkan, atau None untuk semua.
        keyword: Kata kunci pencarian pada keterangan atau referensi.
    """

    date_from: str
    date_to: str
    category_id: int | None
    activity_type: str | None
    is_void: int | None
    keyword: str


class IncomeSummary(TypedDict):
    """Ringkasan statistik kas masuk pada rentang filter aktif.

    Attributes:
        total: Total nominal seluruh kas masuk.
        operational: Total nominal kategori operasional.
        non_operational: Total nominal kategori non-operasional.
        count: Jumlah transaksi pada rentang filter.
    """

    total: int
    operational: int
    non_operational: int
    count: int


class IncomeAmountInput(QLineEdit):
    """Input nominal kas masuk Rupiah bulat dengan pemisah ribuan.

    Kolom ini hanya menerima digit dan menampilkannya memakai pemisah ribuan
    gaya Indonesia. Nilai yang dikirim ke backend selalu berupa bilangan bulat.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi input nominal dengan placeholder dan perataan kanan.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setPlaceholderText("Rp 0")
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.textChanged.connect(self._on_text_changed)

    def _on_text_changed(self, text: str) -> None:
        """Memformat teks input menjadi awalan 'Rp' dengan pemisah ribuan.

        Args:
            text: Teks mentah dari kotak input nominal.
        """
        digits = "".join(char for char in text if char.isdigit())
        expected = f"Rp {format_ribuan(int(digits))}" if digits else ""
        if text == expected:
            return
        self.blockSignals(True)
        self.setText(expected)
        self.blockSignals(False)
        self.setCursorPosition(len(expected))

    def get_amount(self) -> int | None:
        """Mengambil nilai nominal bulat dari teks input.

        Returns:
            Nominal bulat bila angka tersedia, None bila input kosong.
        """
        digits = "".join(char for char in self.text() if char.isdigit())
        return int(digits) if digits else None


class IncomeTableModel(QAbstractTableModel):
    """Model tabel hanya-baca untuk riwayat kas masuk.

    ID transaksi disimpan pada peran data UserRole sehingga tidak ditampilkan
    di kolom mana pun. Baris yang telah dibatalkan diberi warna teks redup.
    """

    COLUMNS: tuple[str, ...] = (
        "Tanggal",
        "Kategori",
        "Jenis",
        "Keterangan",
        "Referensi",
        "Metode",
        "Nominal",
        "Pencatat",
        "Status",
    )

    COL_DATE: int = 0
    COL_CATEGORY: int = 1
    COL_TYPE: int = 2
    COL_DESC: int = 3
    COL_REF: int = 4
    COL_METHOD: int = 5
    COL_AMOUNT: int = 6
    COL_CREATED_BY: int = 7
    COL_STATUS: int = 8

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi model tabel dengan daftar baris kosong.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._rows: list[IncomeRow] = []

    @override
    def rowCount(
        self, parent: QModelIndex | QPersistentModelIndex = INVALID_INDEX
    ) -> int:
        """Mengembalikan jumlah baris data dalam model.

        Args:
            parent: Induk model yang tidak digunakan karena model bersifat datar.

        Returns:
            Jumlah baris transaksi yang tersimpan.
        """
        return len(self._rows)

    @override
    def columnCount(
        self, parent: QModelIndex | QPersistentModelIndex = INVALID_INDEX
    ) -> int:
        """Mengembalikan jumlah kolom tabel.

        Args:
            parent: Induk model yang tidak digunakan karena model bersifat datar.

        Returns:
            Jumlah kolom sesuai daftar judul kolom.
        """
        return len(self.COLUMNS)

    @override
    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Mengembalikan data sel sesuai indeks dan peran data.

        Args:
            index: Indeks sel tabel.
            role: Peran data yang diminta oleh tampilan.

        Returns:
            Nilai sel sesuai peran, atau None bila tidak tersedia.
        """
        if not index.isValid():
            return None

        row_index = index.row()
        column = index.column()
        if row_index < 0 or row_index >= len(self._rows):
            return None

        record = self._rows[row_index]
        is_void = record["is_void"] == 1

        if role == Qt.ItemDataRole.UserRole:
            return record["id"]

        if role == Qt.ItemDataRole.ToolTipRole:
            if is_void and record["void_reason"]:
                return f"Alasan pembatalan: {record['void_reason']}"
            return None

        if role == Qt.ItemDataRole.ForegroundRole:
            return QColor("#707A9E") if is_void else None

        if role == Qt.ItemDataRole.FontRole:
            if is_void:
                font = QFont()
                font.setItalic(True)
                return font
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            if column == self.COL_DATE:
                return record["transaction_date"]
            if column == self.COL_CATEGORY:
                return record["category_name"]
            if column == self.COL_TYPE:
                return record["activity_type"]
            if column == self.COL_DESC:
                return record["description"]
            if column == self.COL_REF:
                return record["reference_number"] or "-"
            if column == self.COL_METHOD:
                return record["payment_method"]
            if column == self.COL_AMOUNT:
                return format_rupiah(record["amount"])
            if column == self.COL_CREATED_BY:
                return record["created_by"]
            if column == self.COL_STATUS:
                return "Dibatalkan" if is_void else "Aktif"
            return None

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if column == self.COL_AMOUNT:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        return None

    @override
    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Mengembalikan judul header kolom untuk section tertentu.

        Args:
            section: Indeks kolom header.
            orientation: Orientasi header horizontal atau vertikal.
            role: Peran data header yang diminta.

        Returns:
            Teks judul kolom bila valid, None bila tidak.
        """
        if (
            orientation == Qt.Orientation.Horizontal
            and role == Qt.ItemDataRole.DisplayRole
            and 0 <= section < len(self.COLUMNS)
        ):
            return self.COLUMNS[section]
        return None

    @override
    def flags(self, index: QModelIndex | QPersistentModelIndex) -> Qt.ItemFlag:
        """Mengembalikan flag item sel yang hanya dapat dipilih.

        Args:
            index: Indeks sel tabel.

        Returns:
            Flag item Qt untuk sel tersebut.
        """
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled

    @override
    def sort(
        self,
        column: int,
        order: Qt.SortOrder = Qt.SortOrder.AscendingOrder,
    ) -> None:
        """Mengurutkan baris model berdasarkan kolom dan urutan pilihan.

        Args:
            column: Indeks kolom yang diurutkan.
            order: Urutan pengurutan naik atau turun.
        """

        def sort_key(record: IncomeRow) -> str | int:
            """Menyusun kunci pengurutan untuk satu baris transaksi.

            Args:
                record: Data baris transaksi yang akan diurutkan.

            Returns:
                Kunci pengurutan sesuai kolom yang dipilih.
            """
            if column == self.COL_DATE:
                return record["transaction_date"]
            if column == self.COL_CATEGORY:
                return record["category_name"]
            if column == self.COL_TYPE:
                return record["activity_type"]
            if column == self.COL_DESC:
                return record["description"]
            if column == self.COL_REF:
                return record["reference_number"] or ""
            if column == self.COL_METHOD:
                return record["payment_method"]
            if column == self.COL_AMOUNT:
                return record["amount"]
            if column == self.COL_CREATED_BY:
                return record["created_by"]
            if column == self.COL_STATUS:
                return "1" if record["is_void"] == 1 else "0"
            return ""

        self.beginResetModel()
        self._rows.sort(
            key=sort_key,
            reverse=order == Qt.SortOrder.DescendingOrder,
        )
        self.endResetModel()

    def set_rows(self, rows: list[IncomeRow]) -> None:
        """Mengganti seluruh data tabel dengan daftar baris baru.

        Args:
            rows: Daftar objek IncomeRow dari backend.
        """
        self.beginResetModel()
        self._rows = list(rows)
        self.endResetModel()

    def get_row(self, row_index: int) -> IncomeRow | None:
        """Mengambil data baris berdasarkan indeks baris.

        Args:
            row_index: Indeks baris berbasis nol.

        Returns:
            Objek IncomeRow atau None bila indeks tidak valid.
        """
        if 0 <= row_index < len(self._rows):
            return self._rows[row_index]
        return None


class _IncomeStyleOption(Protocol):
    """Atribut opsi gaya Qt yang diperlukan oleh delegate pemasukan."""

    state: QStyle.StateFlag
    text: str
    palette: QPalette
    font: QFont
    rect: QRect


class IncomeItemDelegate(QStyledItemDelegate):
    """Menggambar warna kolom serta pil jenis dan status kas masuk."""

    PILLS: dict[str, tuple[str, str]] = {
        "OPERATIONAL": ("Operasional", C_CYAN),
        "NON_OPERATIONAL": ("Non-Operasional", C_PINK),
        "Aktif": ("Aktif", C_GREEN),
        "Dibatalkan": ("Dibatalkan", C_RED),
    }

    def _pill(
        self, index: QModelIndex | QPersistentModelIndex
    ) -> tuple[str, str] | None:
        """Mengambil teks dan warna pil untuk kolom jenis atau status.

        Args:
            index: Indeks sel yang akan diperiksa.

        Returns:
            Pasangan teks dan warna pil, atau None jika sel tidak memakai pil.
        """
        if index.column() not in (
            IncomeTableModel.COL_TYPE,
            IncomeTableModel.COL_STATUS,
        ):
            return None
        return self.PILLS.get(str(index.data()))

    @override
    def initStyleOption(
        self,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        """Menyiapkan opsi gaya sel dan warna teks berdasarkan kolomnya.

        Args:
            option: Opsi gaya yang akan disesuaikan.
            index: Indeks sel yang akan digambar.
        """
        super().initStyleOption(option, index)
        style_option = cast(_IncomeStyleOption, option)
        style_option.state &= ~QStyle.StateFlag.State_HasFocus
        if self._pill(index) is not None:
            style_option.text = ""
            return
        if index.data(Qt.ItemDataRole.ForegroundRole) is not None:
            return
        color = {
            IncomeTableModel.COL_DATE: C_MUTED,
            IncomeTableModel.COL_AMOUNT: C_AMBER,
            IncomeTableModel.COL_REF: C_MUTED,
        }.get(index.column())
        if color:
            style_option.palette.setColor(QPalette.ColorRole.Text, QColor(color))
            style_option.palette.setColor(
                QPalette.ColorRole.HighlightedText, QColor(color)
            )
        if index.column() == IncomeTableModel.COL_AMOUNT:
            style_option.font.setBold(True)

    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        """Menggambar isi sel beserta pil jenis atau status bila diperlukan.

        Args:
            painter: Pelukis Qt untuk menggambar sel.
            option: Opsi gaya dan geometri sel.
            index: Indeks sel yang akan digambar.
        """
        super().paint(painter, option, index)
        pill = self._pill(index)
        if pill is None:
            return
        style_option = cast(_IncomeStyleOption, option)
        text, color_name = pill
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = QFont(style_option.font)
        font.setBold(True)
        painter.setFont(font)
        width = QFontMetrics(font).horizontalAdvance(text) + 20
        rect = QRectF(
            style_option.rect.x() + 6,
            style_option.rect.center().y() - 10,
            min(width, style_option.rect.width() - 10),
            21,
        )
        fill = QColor(color_name)
        fill.setAlpha(38)
        border = QColor(color_name)
        border.setAlpha(120)
        painter.setPen(QPen(border, 1))
        painter.setBrush(fill)
        painter.drawRoundedRect(rect, 10.5, 10.5)
        painter.setPen(QColor(color_name))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()

    @override
    def sizeHint(
        self,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> QSize:
        """Menghitung ukuran sel dengan ruang tambahan untuk pil.

        Args:
            option: Opsi gaya dan font yang digunakan sel.
            index: Indeks sel yang diukur.

        Returns:
            Ukuran sel yang telah disesuaikan dengan lebar teks pil.
        """
        size = super().sizeHint(option, index)
        pill = self._pill(index)
        if pill is not None:
            style_option = cast(_IncomeStyleOption, option)
            font = QFont(style_option.font)
            font.setBold(True)
            size.setWidth(QFontMetrics(font).horizontalAdvance(pill[0]) + 34)
        return size


class PemasukanFormWidget(QWidget):
    """Form input pencatatan kas masuk manual.

    Signals:
        save_requested: Dipancarkan saat tombol Simpan ditekan, membawa
            IncomeInput yang sudah lolos validasi form.
        clear_requested: Dipancarkan saat tombol Bersihkan ditekan.
    """

    save_requested = Signal(object)
    clear_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kontrol form, validasi, dan gaya tampilan.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("PemasukanFormWidget")
        self._field_errors: dict[str, str] = {}
        self._created_by: str = "-"

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Menyusun kartu form, area field bergulir, dan tombol aksi."""
        self.setMinimumWidth(344)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame(self)
        card.setObjectName("PemasukanFormFrame")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(1, 14, 1, 14)
        card_layout.setSpacing(10)
        outer.addWidget(card)

        heading = QLabel("Catat Kas Masuk", card)
        heading.setObjectName("SectionTitle")
        heading.setContentsMargins(15, 0, 15, 0)
        card_layout.addWidget(heading)

        self.scroll_area = QScrollArea(card)
        self.scroll_area.setObjectName("FormScroll")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        form_frame = QWidget()
        form_frame.setObjectName("FormBody")
        fields = QVBoxLayout(form_frame)
        fields.setContentsMargins(15, 0, 15, 2)
        fields.setSpacing(4)
        self.scroll_area.setWidget(form_frame)
        card_layout.addWidget(self.scroll_area, 1)

        def add_field(text: str, svg: str, color: str, widget: QWidget) -> None:
            """Menambahkan judul berikon dan kontrol input ke form.

            Args:
                text: Judul field yang ditampilkan.
                svg: Markup SVG ikon field.
                color: Warna ikon field.
                widget: Kontrol input yang ditambahkan.
            """
            fields.addSpacing(3)
            fields.addLayout(_field_header(text, svg, color, form_frame))
            fields.addWidget(widget)

        def add_error(name: str) -> QLabel:
            """Menambahkan label pesan error tersembunyi pada form.

            Args:
                name: Nama objek gaya untuk label error.

            Returns:
                Label error yang siap diisi pesan validasi.
            """
            label = QLabel(form_frame)
            label.setObjectName(name)
            label.setWordWrap(True)
            label.setVisible(False)
            fields.addWidget(label)
            return label

        self.date_edit = NeonDateTimeEdit(QDateTime.currentDateTime(), form_frame)
        self.date_edit.setObjectName("DateInput")
        self.date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setFixedHeight(38)
        _style_calendar(self.date_edit)
        attach_tooltip(
            self.date_edit,
            "Tanggal dan waktu pencatatan kas masuk",
            position=TooltipPosition.RIGHT,
        )
        add_field("Tanggal dan Jam", SVG_CLOCK, C_PINK, self.date_edit)

        self.category_combo = NeonComboBox(form_frame)
        self.category_combo.setObjectName("CategoryCombo")
        self.category_combo.setFixedHeight(38)
        self.category_combo.addItem("Pilih kategori", None)
        attach_tooltip(
            self.category_combo,
            "Pilih kategori kas masuk yang masih aktif",
            position=TooltipPosition.RIGHT,
        )
        fields.addSpacing(3)
        category_header = _field_header("Kategori", SVG_CATEGORY, C_VIOLET, form_frame)
        fields.addLayout(category_header)
        fields.addWidget(self.category_combo)

        self.activity_label = QLabel("-", form_frame)
        self.activity_label.setObjectName("ActivityLabel")
        category_header.addWidget(self.activity_label)
        self.error_category = add_error("FieldError")

        self.amount_input = IncomeAmountInput(form_frame)
        self.amount_input.setObjectName("AmountInput")
        self.amount_input.setFixedHeight(46)
        attach_tooltip(
            self.amount_input,
            "Nominal kas masuk dalam Rupiah bulat, lebih dari 0",
            position=TooltipPosition.RIGHT,
        )
        add_field("Nominal", SVG_WALLET, C_AMBER, self.amount_input)
        self.error_amount = add_error("FieldError")

        self.method_combo = NeonComboBox(form_frame)
        self.method_combo.setObjectName("MethodCombo")
        self.method_combo.setFixedHeight(38)
        self.method_combo.addItem("Tunai")
        attach_tooltip(
            self.method_combo,
            "Metode pembayaran kas masuk",
            position=TooltipPosition.RIGHT,
        )
        add_field("Metode Pembayaran", SVG_METHOD, C_CYAN, self.method_combo)

        self.ref_input = QLineEdit(form_frame)
        self.ref_input.setObjectName("RefInput")
        self.ref_input.setPlaceholderText("Opsional, misalnya nomor transfer")
        self.ref_input.setFixedHeight(38)
        attach_tooltip(
            self.ref_input,
            "Nomor referensi transaksi, kosongkan jika tidak ada",
            position=TooltipPosition.RIGHT,
        )
        add_field("Nomor Referensi", SVG_REF, C_GREEN, self.ref_input)

        self.desc_input = QPlainTextEdit(form_frame)
        self.desc_input.setObjectName("DescInput")
        self.desc_input.setPlaceholderText("Keterangan kas masuk...")
        self.desc_input.setFixedHeight(66)
        attach_tooltip(
            self.desc_input,
            "Keterangan detail kas masuk yang dicatat",
            position=TooltipPosition.RIGHT,
        )
        add_field("Keterangan", SVG_DESC, C_BLUE, self.desc_input)
        self.error_description = add_error("FieldError")

        fields.addStretch(1)

        info_frame = QFrame(form_frame)
        info_frame.setObjectName("InfoBanner")
        info_layout = QHBoxLayout(info_frame)
        info_layout.setContentsMargins(10, 8, 10, 8)
        info_layout.setSpacing(8)
        info_icon = _icon_label(SVG_INFO, C_CYAN, 18, info_frame)
        info_icon.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        info_text = QLabel(
            "Kas masuk manual untuk setoran modal, pendapatan bunga, atau "
            "koreksi kas. Pastikan nominal dan keterangan terisi agar "
            "riwayat mudah ditelusuri.",
            info_frame,
        )
        info_text.setObjectName("InfoText")
        info_text.setWordWrap(True)
        info_layout.addWidget(info_icon)
        info_layout.addWidget(info_text, 1)
        fields.addWidget(info_frame)

        created_row = QHBoxLayout()
        created_row.setContentsMargins(15, 0, 15, 0)
        created_row.setSpacing(6)
        created_row.addWidget(_icon_label(SVG_USER, C_MUTED, 14, card))
        created_label = QLabel("Dicatat Oleh", card)
        created_label.setObjectName("FieldLabel")
        created_row.addWidget(created_label)
        created_row.addStretch(1)
        self.created_by_label = QLabel(self._created_by, card)
        self.created_by_label.setObjectName("CreatedByLabel")
        created_row.addWidget(self.created_by_label)
        card_layout.addLayout(created_row)

        self.error_general = QLabel(card)
        self.error_general.setObjectName("FormError")
        self.error_general.setVisible(False)
        self.error_general.setWordWrap(True)
        self.error_general.setContentsMargins(15, 0, 15, 0)
        card_layout.addWidget(self.error_general)

        button_row = QHBoxLayout()
        button_row.setContentsMargins(15, 0, 15, 0)
        button_row.setSpacing(10)

        self.save_btn = QPushButton("Simpan Pemasukan", card)
        self.save_btn.setObjectName("SaveButton")
        self.save_btn.setFixedHeight(42)
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setIcon(build_svg_icon(SVG_SAVE, "#FFFFFF", 18))
        self.save_btn.setIconSize(QSize(18, 18))
        attach_tooltip(
            self.save_btn,
            "Simpan pencatatan kas masuk (Ctrl+S)",
            position=TooltipPosition.TOP,
        )

        self.clear_btn = QPushButton("Bersihkan", card)
        self.clear_btn.setObjectName("ClearButton")
        self.clear_btn.setFixedHeight(42)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setIcon(build_svg_icon(SVG_CLEAR, C_PINK, 16))
        self.clear_btn.setIconSize(QSize(16, 16))
        attach_tooltip(
            self.clear_btn,
            "Kosongkan seluruh isian form",
            position=TooltipPosition.TOP,
        )

        button_row.addWidget(self.save_btn, 1)
        button_row.addWidget(self.clear_btn)
        card_layout.addLayout(button_row)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk seluruh kontrol form."""
        self.setStyleSheet(
            INPUT_QSS
            + """
            QFrame#PemasukanFormFrame {
                background-color: #181A33;
                border: 1px solid #2D325A;
                border-radius: 14px;
            }
            QScrollArea#FormScroll, QWidget#FormBody {
                background: transparent;
                border: none;
            }
            QLabel#SectionTitle {
                color: #FFFFFF;
                font-size: 15px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#FieldLabel {
                color: #B4BBE0;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#ActivityLabel {
                color: #67E8F9;
                background-color: rgba(34, 211, 238, 0.12);
                border-radius: 9px;
                padding: 2px 10px;
                font-size: 11px;
                font-weight: 700;
            }
            QLabel#CreatedByLabel {
                color: #FFFFFF;
                font-size: 12px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#FieldError, QLabel#FormError {
                color: #FF7A93;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QFrame#InfoBanner {
                background-color: rgba(34, 211, 238, 0.08);
                border: 1px solid rgba(34, 211, 238, 0.35);
                border-radius: 12px;
            }
            QLabel#InfoText {
                color: #B8C1E8;
                font-size: 11px;
                background: transparent;
            }
            QLineEdit#AmountInput {
                color: #FCD34D;
                font-size: 22px;
                font-weight: 800;
            }
            QLineEdit#AmountInput:focus { border: 2px solid #FBBF24; }
            QPushButton#SaveButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #059669, stop:0.5 #0891B2, stop:1 #4F5BF0);
                color: #FFFFFF;
                border: 2px solid transparent;
                border-radius: 12px;
                padding: 0px 8px;
                font-size: 13px;
                font-weight: 700;
            }
            QPushButton#SaveButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10B981, stop:0.5 #06B6D4, stop:1 #6366F1);
            }
            QPushButton#SaveButton:focus { border-color: #A5F3FC; }
            QPushButton#SaveButton:pressed { background: #4338CA; }
            QPushButton#SaveButton:disabled {
                background: #2A2E4F;
                color: #6B7199;
            }
            QPushButton#ClearButton {
                background-color: rgba(244, 114, 182, 0.08);
                color: #FBCFE8;
                border: 1px solid rgba(244, 114, 182, 0.45);
                border-radius: 12px;
                padding: 0px 14px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton#ClearButton:hover, QPushButton#ClearButton:focus {
                background-color: rgba(244, 114, 182, 0.2);
                border-color: #F472B6;
                color: #FFFFFF;
            }
            QPushButton#ClearButton:pressed {
                background-color: rgba(244, 114, 182, 0.3);
            }
            QPushButton#ClearButton:disabled {
                background-color: #1D2040;
                color: #606789;
                border-color: #2D325A;
            }
            """
        )

    def _connect_signals(self) -> None:
        """Menghubungkan event interaksi kontrol form."""
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        self.save_btn.clicked.connect(self._on_save_clicked)
        self.clear_btn.clicked.connect(self._on_clear_clicked)

    def _on_category_changed(self, index: int) -> None:
        """Menampilkan label jenis aktivitas sesuai kategori terpilih.

        Args:
            index: Indeks item kategori yang dipilih pada combo box.
        """
        if index <= 0:
            self.activity_label.setText("-")
            return

        activity_type = self.category_combo.itemData(
            index, Qt.ItemDataRole.UserRole + 1
        )
        if activity_type == "OPERATIONAL":
            self.activity_label.setText("Operasional")
        elif activity_type == "NON_OPERATIONAL":
            self.activity_label.setText("Non-Operasional")
        else:
            self.activity_label.setText("-")

    def _on_save_clicked(self) -> None:
        """Memvalidasi form dan memancarkan save_requested bila valid."""
        self._clear_all_errors()
        data = self.get_form_data()
        errors = self._validate(data)
        if errors:
            self.set_field_errors(errors)
            return
        self.save_requested.emit(data)

    def _on_clear_clicked(self) -> None:
        """Mengosongkan form dan memancarkan sinyal clear_requested."""
        self.clear_form()
        self.clear_requested.emit()

    def _validate(self, data: IncomeInput) -> dict[str, str]:
        """Memvalidasi isian form yang wajib diisi.

        Args:
            data: Data form hasil pembacaan kontrol input.

        Returns:
            Peta nama field ke pesan error, kosong bila form valid.
        """
        errors: dict[str, str] = {}

        if data["category_id"] is None:
            errors["category"] = "Kategori harus dipilih."

        if data["amount"] <= 0:
            errors["amount"] = "Nominal harus lebih dari 0."

        if not data["description"]:
            errors["description"] = "Keterangan tidak boleh kosong."

        return errors

    def set_categories(self, items: list[IncomeCategoryItem]) -> None:
        """Mengisi combo kategori form dengan kategori aktif saja.

        Args:
            items: Daftar kategori kas masuk dari backend.
        """
        current_id = self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        try:
            self.category_combo.clear()
            self.category_combo.addItem("Pilih kategori", None)
            self.category_combo.setItemData(0, "-", Qt.ItemDataRole.UserRole + 1)
            for item in items:
                if not item["is_active"]:
                    continue
                self.category_combo.addItem(item["name"], item["id"])
                index = self.category_combo.count() - 1
                self.category_combo.setItemData(
                    index,
                    item["activity_type"],
                    Qt.ItemDataRole.UserRole + 1,
                )
            if isinstance(current_id, int):
                found = self.category_combo.findData(current_id)
                if found >= 0:
                    self.category_combo.setCurrentIndex(found)
        finally:
            self.category_combo.blockSignals(False)
        self._on_category_changed(self.category_combo.currentIndex())

    def set_payment_methods(self, methods: list[str]) -> None:
        """Mengisi combo metode pembayaran dengan daftar dari backend.

        Args:
            methods: Daftar nama metode pembayaran dari backend.
        """
        current_text = self.method_combo.currentText()
        self.method_combo.blockSignals(True)
        try:
            self.method_combo.clear()
            for method in methods:
                self.method_combo.addItem(method)
            if not methods:
                self.method_combo.addItem("Tunai")
            found = self.method_combo.findText(current_text)
            if found >= 0:
                self.method_combo.setCurrentIndex(found)
            else:
                cash_index = self.method_combo.findText("Tunai")
                self.method_combo.setCurrentIndex(cash_index if cash_index >= 0 else 0)
        finally:
            self.method_combo.blockSignals(False)

    def set_created_by(self, name: str) -> None:
        """Mengatur nama pencatat yang ditampilkan pada label baca saja.

        Args:
            name: Nama pengguna pencatat transaksi.
        """
        self._created_by = name
        self.created_by_label.setText(name)

    def get_form_data(self) -> IncomeInput:
        """Mengambil data form saat ini dalam bentuk IncomeInput.

        Returns:
            Objek IncomeInput berisi nilai seluruh kontrol input.
        """
        raw_category = self.category_combo.currentData()
        category_id = raw_category if isinstance(raw_category, int) else None
        reference = self.ref_input.text().strip()

        return IncomeInput(
            category_id=category_id,
            transaction_date=self.date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss"),
            amount=self.amount_input.get_amount() or 0,
            payment_method=self.method_combo.currentText() or "Tunai",
            reference_number=reference or None,
            description=self.desc_input.toPlainText().strip(),
        )

    def set_field_errors(self, errors: dict[str, str]) -> None:
        """Menampilkan pesan error pada field yang terkait.

        Args:
            errors: Peta nama field ke pesan error dari backend atau validasi.
        """
        self._field_errors = errors
        self.error_category.setText(errors.get("category", ""))
        self.error_category.setVisible(bool(errors.get("category")))

        self.error_amount.setText(errors.get("amount", ""))
        self.error_amount.setVisible(bool(errors.get("amount")))

        self.error_description.setText(errors.get("description", ""))
        self.error_description.setVisible(bool(errors.get("description")))

        self.error_general.setText(errors.get("general", ""))
        self.error_general.setVisible(bool(errors.get("general")))

        for key, label in (
            ("category", self.error_category),
            ("amount", self.error_amount),
            ("description", self.error_description),
        ):
            if errors.get(key):
                QTimer.singleShot(
                    0,
                    self,
                    lambda target=label: self.scroll_area.ensureWidgetVisible(
                        target, 0, 60
                    ),
                )
                break

    def _clear_all_errors(self) -> None:
        """Menyembunyikan seluruh pesan error pada form."""
        self.error_category.setVisible(False)
        self.error_amount.setVisible(False)
        self.error_description.setVisible(False)
        self.error_general.setVisible(False)
        self._field_errors = {}

    def clear_form(self) -> None:
        """Mengembalikan seluruh isian form ke kondisi awal."""
        self.category_combo.blockSignals(True)
        self.method_combo.blockSignals(True)
        self.amount_input.blockSignals(True)
        try:
            self.date_edit.setDateTime(QDateTime.currentDateTime())
            self.category_combo.setCurrentIndex(0)
            self.activity_label.setText("-")
            self.amount_input.setText("")
            cash_index = self.method_combo.findText("Tunai")
            self.method_combo.setCurrentIndex(cash_index if cash_index >= 0 else 0)
            self.ref_input.clear()
            self.desc_input.clear()
            self.created_by_label.setText(self._created_by)
        finally:
            self.category_combo.blockSignals(False)
            self.method_combo.blockSignals(False)
            self.amount_input.blockSignals(False)
        self._clear_all_errors()

    def set_busy(self, is_busy: bool) -> None:
        """Mengaktifkan atau menonaktifkan kontrol form saat proses backend.

        Args:
            is_busy: True untuk menonaktifkan input, False untuk mengaktifkan.
        """
        self.date_edit.setEnabled(not is_busy)
        self.category_combo.setEnabled(not is_busy)
        self.amount_input.setEnabled(not is_busy)
        self.method_combo.setEnabled(not is_busy)
        self.ref_input.setEnabled(not is_busy)
        self.desc_input.setEnabled(not is_busy)
        self.save_btn.setEnabled(not is_busy)
        self.clear_btn.setEnabled(not is_busy)
        self.save_btn.setText("Menyimpan..." if is_busy else "Simpan Pemasukan")


class PemasukanFilterWidget(QFrame):
    """Panel filter riwayat kas masuk.

    Signals:
        filter_changed: Dipancarkan saat parameter filter berubah, membawa
            IncomeFilter.
    """

    filter_changed = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kontrol filter dan timer debounce pencarian.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("PemasukanFilterWidget")
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(300)

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._set_default_date_range()

    def _setup_ui(self) -> None:
        """Menyusun kontrol filter dalam grid dua baris."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        filter_frame = QFrame(self)
        filter_frame.setObjectName("PemasukanFilterFrame")
        grid = QGridLayout(filter_frame)
        grid.setContentsMargins(14, 10, 14, 10)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(5)

        def add_field(
            row: int,
            column: int,
            text: str,
            svg: str,
            color: str,
            widget: QWidget,
        ) -> None:
            """Menambahkan judul berikon dan kontrol filter ke grid.

            Args:
                row: Indeks baris logis field.
                column: Indeks kolom grid field.
                text: Judul field filter.
                svg: Markup SVG ikon field.
                color: Warna ikon field.
                widget: Kontrol input filter.
            """
            grid.addLayout(
                _field_header(text, svg, color, filter_frame), row * 2, column
            )
            widget.setFixedHeight(34)
            grid.addWidget(widget, row * 2 + 1, column)

        self.date_from_edit = NeonDateEdit(filter_frame)
        self.date_from_edit.setObjectName("DateFromInput")
        self.date_from_edit.setCalendarPopup(True)
        self.date_from_edit.setDisplayFormat("yyyy-MM-dd")
        _style_calendar(self.date_from_edit)

        self.date_to_edit = NeonDateEdit(filter_frame)
        self.date_to_edit.setObjectName("DateToInput")
        self.date_to_edit.setCalendarPopup(True)
        self.date_to_edit.setDisplayFormat("yyyy-MM-dd")
        _style_calendar(self.date_to_edit)

        add_field(0, 0, "Tanggal Awal", SVG_CALENDAR, C_PINK, self.date_from_edit)
        add_field(0, 1, "Tanggal Akhir", SVG_CALENDAR, C_PINK, self.date_to_edit)

        self.category_combo = NeonComboBox(filter_frame)
        self.category_combo.setObjectName("FilterCategoryCombo")
        self.category_combo.addItem("Semua Kategori", None)

        self.activity_combo = NeonComboBox(filter_frame)
        self.activity_combo.setObjectName("FilterActivityCombo")
        self.activity_combo.addItem("Semua", None)
        self.activity_combo.addItem("Operasional", "OPERATIONAL")
        self.activity_combo.addItem("Non-Operasional", "NON_OPERATIONAL")

        add_field(0, 2, "Kategori", SVG_CATEGORY, C_VIOLET, self.category_combo)
        add_field(1, 0, "Jenis Aktivitas", SVG_SPARK, C_CYAN, self.activity_combo)

        self.status_combo = NeonComboBox(filter_frame)
        self.status_combo.setObjectName("FilterStatusCombo")
        self.status_combo.addItem("Aktif", 0)
        self.status_combo.addItem("Dibatalkan", 1)
        self.status_combo.addItem("Semua", None)

        self.search_input = QLineEdit(filter_frame)
        self.search_input.setObjectName("FilterSearchInput")
        self.search_input.setPlaceholderText("Cari keterangan atau referensi...")
        self.search_input.addAction(
            build_svg_icon(SVG_SEARCH, C_CYAN, 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        add_field(1, 1, "Status", SVG_INFO, C_GREEN, self.status_combo)
        add_field(1, 2, "Pencarian", SVG_SEARCH, C_AMBER, self.search_input)
        self.search_input.setToolTip(
            "Pencarian diproses otomatis setelah 300 ms jeda mengetik."
        )

        for column in range(3):
            grid.setColumnStretch(column, 1)
        layout.addWidget(filter_frame)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk panel filter dan seluruh inputnya."""
        self.setStyleSheet(
            INPUT_QSS
            + """
            QFrame#PemasukanFilterFrame {
                background-color: #181A33;
                border: 1px solid #2D325A;
                border-radius: 14px;
            }
            QLabel#FieldLabel {
                color: #B4BBE0;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QLineEdit#FilterSearchInput { padding-left: 4px; }
            """
        )

    def _connect_signals(self) -> None:
        """Menghubungkan event perubahan kontrol filter."""
        self.date_from_edit.dateChanged.connect(self._on_date_from_changed)
        self.date_to_edit.dateChanged.connect(self._on_date_to_changed)
        self.category_combo.currentIndexChanged.connect(self._on_filter_control)
        self.activity_combo.currentIndexChanged.connect(self._on_filter_control)
        self.status_combo.currentIndexChanged.connect(self._on_filter_control)
        self.search_input.textChanged.connect(self._on_search_changed)
        self._debounce_timer.timeout.connect(self._emit_filter)

    def _set_default_date_range(self) -> None:
        """Menetapkan rentang tanggal awal ke awal bulan sampai hari ini."""
        today = QDate.currentDate()
        self.date_from_edit.setDate(QDate(today.year(), today.month(), 1))
        self.date_to_edit.setDate(today)

    def _on_date_from_changed(self, date: QDate) -> None:
        """Menjaga tanggal awal tidak melewati tanggal akhir.

        Args:
            date: Tanggal awal baru yang dipilih pengguna.
        """
        if date > self.date_to_edit.date():
            self.date_to_edit.setDate(date)
        self._emit_filter()

    def _on_date_to_changed(self, date: QDate) -> None:
        """Menjaga tanggal akhir tidak lebih awal dari tanggal awal.

        Args:
            date: Tanggal akhir baru yang dipilih pengguna.
        """
        if date < self.date_from_edit.date():
            self.date_from_edit.setDate(date)
        self._emit_filter()

    def _on_filter_control(self, index: int) -> None:
        """Memancarkan filter ketika salah satu combo filter berubah.

        Args:
            index: Indeks item combo yang dipilih.
        """
        self._emit_filter()

    def _on_search_changed(self) -> None:
        """Menjalankan ulang timer debounce saat teks pencarian berubah."""
        self._debounce_timer.start()

    def _emit_filter(self) -> None:
        """Memancarkan filter_changed dengan parameter filter saat ini."""
        self.filter_changed.emit(self.get_filter())

    def set_categories(self, items: list[IncomeCategoryItem]) -> None:
        """Mengisi combo kategori filter termasuk kategori nonaktif.

        Args:
            items: Daftar kategori kas masuk dari backend.
        """
        current_id = self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        try:
            self.category_combo.clear()
            self.category_combo.addItem("Semua Kategori", None)
            for item in items:
                label = item["name"]
                if not item["is_active"]:
                    label += " (Nonaktif)"
                self.category_combo.addItem(label, item["id"])
            if isinstance(current_id, int):
                found = self.category_combo.findData(current_id)
                if found >= 0:
                    self.category_combo.setCurrentIndex(found)
        finally:
            self.category_combo.blockSignals(False)

    def get_filter(self) -> IncomeFilter:
        """Mengambil parameter filter saat ini dalam bentuk IncomeFilter.

        Returns:
            Objek IncomeFilter berisi nilai kontrol filter sekarang.
        """
        raw_category = self.category_combo.currentData()
        category_id = raw_category if isinstance(raw_category, int) else None

        raw_activity = self.activity_combo.currentData()
        activity_type = str(raw_activity) if raw_activity is not None else None

        raw_status = self.status_combo.currentData()
        is_void = raw_status if isinstance(raw_status, int) else None

        return IncomeFilter(
            date_from=self.date_from_edit.date().toString("yyyy-MM-dd"),
            date_to=self.date_to_edit.date().toString("yyyy-MM-dd"),
            category_id=category_id,
            activity_type=activity_type,
            is_void=is_void,
            keyword=self.search_input.text().strip(),
        )

    def set_busy(self, is_busy: bool) -> None:
        """Mengaktifkan atau menonaktifkan kontrol filter saat proses backend.

        Args:
            is_busy: True untuk menonaktifkan input, False untuk mengaktifkan.
        """
        self.date_from_edit.setEnabled(not is_busy)
        self.date_to_edit.setEnabled(not is_busy)
        self.category_combo.setEnabled(not is_busy)
        self.activity_combo.setEnabled(not is_busy)
        self.status_combo.setEnabled(not is_busy)
        self.search_input.setEnabled(not is_busy)


class IncomeSummaryCard(QFrame):
    """Satu kartu ringkasan kas masuk berisi judul, ikon, dan nilai utama.

    Attributes:
        value_label: Label yang menampilkan nilai utama kartu.
    """

    def __init__(
        self,
        title: str,
        parent: QWidget | None = None,
        *,
        icon_svg: str = SVG_WALLET,
        accent: str = C_GREEN,
        accent_end: str = C_CYAN,
    ) -> None:
        """Menginisialisasi kartu ringkasan dengan judul dan ikon SVG.

        Args:
            title: Judul kartu ringkasan.
            parent: Widget induk opsional.
            icon_svg: Markup SVG ikon kartu.
            accent: Warna awal gradasi kartu.
            accent_end: Warna akhir gradasi kartu.
        """
        super().__init__(parent)
        self.setObjectName("IncomeSummaryCard")
        self._accent = accent
        self._accent_end = accent_end
        self._ratio: tuple[int, int] | None = None
        self._show_ratio = False
        self.setFixedHeight(104)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        title_label = QLabel(title, self)
        title_label.setObjectName("SummaryTitle")

        self._icon_label = QLabel(self)
        self._icon_label.setObjectName("SummaryIcon")
        self._icon_label.setFixedSize(36, 36)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setPixmap(
            build_svg_icon(icon_svg, "#FFFFFF", 20).pixmap(20, 20)
        )

        self.value_label = QLabel("Rp 0", self)
        self.value_label.setObjectName("SummaryValue")
        self.value_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 14, 14)
        layout.setSpacing(2)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self._icon_label)

        layout.addLayout(header_layout)
        layout.addWidget(self.value_label)
        layout.addStretch(1)

        self._apply_styles()

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk isi kartu ringkasan."""
        self.setStyleSheet(
            f"""
            QLabel#SummaryTitle {{
                color: #C9CEF0;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }}
            QLabel#SummaryValue {{
                color: #FFFFFF;
                font-size: 22px;
                font-weight: 800;
                background: transparent;
            }}
            QLabel#SummaryIcon {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {self._accent}, stop:1 {self._accent_end});
                border-radius: 11px;
            }}
            """
        )

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar gradasi, pendar neon, dan bar komposisi.

        Args:
            event: Event paint dari Qt.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 14, 14)

        base = QLinearGradient(rect.topLeft(), rect.bottomRight())
        base.setColorAt(0, QColor("#1D2042"))
        base.setColorAt(1, QColor("#15172F"))
        painter.fillPath(path, base)

        glow = QRadialGradient(rect.topRight(), rect.width() * 0.75)
        start = QColor(self._accent)
        start.setAlpha(80)
        end = QColor(self._accent_end)
        end.setAlpha(0)
        glow.setColorAt(0, start)
        glow.setColorAt(1, end)
        painter.fillPath(path, glow)

        edge = QLinearGradient(rect.topLeft(), rect.bottomRight())
        first = QColor(self._accent)
        first.setAlpha(190)
        last = QColor(self._accent_end)
        last.setAlpha(60)
        edge.setColorAt(0, first)
        edge.setColorAt(1, last)
        painter.setPen(QPen(edge, 1.2))
        painter.drawPath(path)

        painter.setPen(Qt.PenStyle.NoPen)
        bar = QRectF(16, self.height() - 13, self.width() - 32, 4)
        if not self._show_ratio:
            line = QLinearGradient(bar.topLeft(), bar.topRight())
            line.setColorAt(0, QColor(self._accent))
            line.setColorAt(1, QColor(self._accent_end))
            painter.setBrush(line)
            painter.drawRoundedRect(QRectF(16, bar.y(), 42, 4), 2, 2)
            return

        painter.setBrush(QColor("#2D325A"))
        painter.drawRoundedRect(bar, 2, 2)
        if self._ratio is None:
            return
        operational, non_operational = self._ratio
        total = operational + non_operational
        if total <= 0:
            return
        split = bar.width() * operational / total
        clip = QPainterPath()
        clip.addRoundedRect(bar, 2, 2)
        painter.setClipPath(clip)
        painter.fillRect(QRectF(bar.x(), bar.y(), split, 4), QColor(C_CYAN))
        painter.fillRect(
            QRectF(bar.x() + split, bar.y(), bar.width() - split, 4),
            QColor(C_PINK),
        )

    def set_ratio(self, ratio: tuple[int, int] | None) -> None:
        """Menampilkan bar komposisi operasional dan non-operasional.

        Args:
            ratio: Pasangan nominal, atau None untuk bar kosong.
        """
        self._show_ratio = True
        self._ratio = ratio
        self.update()

    def set_value(self, text: str) -> None:
        """Memperbarui teks nilai utama pada kartu.

        Args:
            text: String nilai utama yang akan ditampilkan.
        """
        self.value_label.setText(text)

    def reset_value(self) -> None:
        """Mengembalikan nilai kartu ke tampilan bawaan 'Rp 0'."""
        self.value_label.setText("Rp 0")


class PemasukanSummaryCards(QWidget):
    """Kontainer empat kartu ringkasan kas masuk.

    Kartu yang ditampilkan adalah total, operasional, non-operasional, dan
    jumlah transaksi pada rentang filter aktif.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi empat kartu ringkasan dalam tata letak sejajar.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("PemasukanSummaryCards")
        self.card_total = IncomeSummaryCard(
            "Total Kas Masuk",
            self,
            icon_svg=SVG_WALLET,
            accent=C_GREEN,
            accent_end=C_CYAN,
        )
        self.card_operational = IncomeSummaryCard(
            "Operasional",
            self,
            icon_svg=SVG_BUILDING,
            accent=C_CYAN,
            accent_end=C_BLUE,
        )
        self.card_non_operational = IncomeSummaryCard(
            "Non-Operasional",
            self,
            icon_svg=SVG_SPARK,
            accent=C_PINK,
            accent_end=C_VIOLET,
        )
        self.card_count = IncomeSummaryCard(
            "Jumlah Transaksi",
            self,
            icon_svg=SVG_RECEIPT,
            accent=C_AMBER,
            accent_end="#F97316",
        )
        self.card_total.set_ratio(None)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(self.card_total, 1)
        layout.addWidget(self.card_operational, 1)
        layout.addWidget(self.card_non_operational, 1)
        layout.addWidget(self.card_count, 1)

    def set_values(self, summary: IncomeSummary) -> None:
        """Memperbarui nilai seluruh kartu dari objek ringkasan backend.

        Args:
            summary: Objek IncomeSummary dari backend.
        """
        self.card_total.set_value(format_rupiah(summary["total"]))
        self.card_operational.set_value(format_rupiah(summary["operational"]))
        self.card_non_operational.set_value(format_rupiah(summary["non_operational"]))
        self.card_count.set_value(str(summary["count"]))
        self.card_total.set_ratio((summary["operational"], summary["non_operational"]))

    def reset_all(self) -> None:
        """Mengembalikan seluruh kartu ke nilai tampilan bawaan."""
        self.card_total.reset_value()
        self.card_operational.reset_value()
        self.card_non_operational.reset_value()
        self.card_count.set_value("0")
        self.card_total.set_ratio(None)


class PemasukanPage(QWidget):
    """Halaman utama Pemasukan Kas untuk pencatatan dan riwayat kas masuk.

    Halaman ini menjadi antarmuka tunggal bagi backend. Data masuk melalui
    metode publik seperti set_categories atau set_incomes, sedangkan aksi
    pengguna seperti menyimpan atau membatalkan transaksi keluar melalui
    sinyal Qt.

    Signals:
        refresh_requested: Dipancarkan saat tombol Muat Ulang atau F5 ditekan.
        filter_changed: Dipancarkan saat parameter filter berubah.
        save_requested: Dipancarkan saat data kas masuk siap disimpan.
        void_requested: Dipancarkan saat transaksi aktif dibatalkan.
        add_expense_requested: Dipancarkan saat pengguna meminta halaman pengeluaran.
    """

    refresh_requested = Signal()
    filter_changed = Signal(object)
    save_requested = Signal(object)
    void_requested = Signal(int, str)
    add_expense_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi halaman Pemasukan Kas dan seluruh komponen anak.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("PemasukanPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._is_busy = False
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.setInterval(10000)
        self._status_timer.timeout.connect(self._hide_status)

        self._apply_palette()
        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._setup_shortcuts()

    def _apply_palette(self) -> None:
        """Menetapkan palet gelap agar kontrol bawaan tetap terbaca."""
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#12142B"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#EEF0FF"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#0F1123"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#EEF0FF"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#23264A"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#EEF0FF"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#3B2A80"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        self.setPalette(palette)

    def _setup_ui(self) -> None:
        """Menyusun header, kartu ringkasan, splitter form, dan riwayat."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(18, 14, 18, 14)
        root_layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        self.title_label = QLabel("Pemasukan Kas", self)
        self.title_label.setObjectName("PageTitle")

        self.add_expense_btn = QPushButton("Tambah Pengeluaran", self)
        self.add_expense_btn.setObjectName("AddExpenseButton")
        self.add_expense_btn.setFixedHeight(36)
        self.add_expense_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_expense_btn.setIcon(build_svg_icon(SVG_WALLET, "#FBCFE8", 14))
        self.add_expense_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.add_expense_btn,
            "Buka halaman untuk mencatat pengeluaran kas",
            position=TooltipPosition.TOP,
        )

        self.refresh_btn = QPushButton("Muat Ulang", self)
        self.refresh_btn.setObjectName("RefreshButton")
        self.refresh_btn.setFixedHeight(36)
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setIcon(build_svg_icon(SVG_REFRESH, "#FFFFFF", 14))
        self.refresh_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.refresh_btn,
            "Muat ulang data pemasukan kas (F5)",
            position=TooltipPosition.TOP,
        )

        badge = _icon_label(SVG_CASH_IN, "#FFFFFF", 24, self)
        badge.setFixedSize(44, 44)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {C_GREEN}, stop:0.5 {C_CYAN}, stop:1 {C_BLUE});"
            "border-radius: 13px;"
        )

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(self.title_label)
        subtitle = QLabel("Kas masuk manual di luar penjualan", self)
        subtitle.setObjectName("PageSubtitle")
        title_box.addWidget(subtitle)

        header_layout.addWidget(badge)
        header_layout.addLayout(title_box)
        header_layout.addStretch(1)
        header_layout.addWidget(self.add_expense_btn)
        header_layout.addWidget(self.refresh_btn)
        root_layout.addLayout(header_layout)

        self.summary_cards = PemasukanSummaryCards(self)
        root_layout.addWidget(self.summary_cards)

        self.splitter = QSplitter(self)
        self.splitter.setObjectName("MainSplitter")
        self.splitter.setChildrenCollapsible(False)

        self.form = PemasukanFormWidget(self)
        self.splitter.addWidget(self.form)

        self.right_panel = QWidget(self)
        self.right_panel.setObjectName("PemasukanRightPanel")
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        self.filter_widget = PemasukanFilterWidget(self)
        right_layout.addWidget(self.filter_widget)

        history_header = QHBoxLayout()
        history_header.setContentsMargins(2, 0, 0, 0)
        history_title = QLabel("Riwayat Kas Masuk", self.right_panel)
        history_title.setObjectName("SectionTitle")
        history_header.addWidget(history_title)
        history_header.addStretch(1)
        self.void_btn = QPushButton("Batalkan Transaksi", self)
        self.void_btn.setObjectName("VoidButton")
        self.void_btn.setFixedHeight(34)
        self.void_btn.setEnabled(False)
        self.void_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.void_btn.setIcon(build_svg_icon(SVG_VOID, "#FF8FA3", 14))
        self.void_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.void_btn,
            "Batalkan transaksi aktif yang dipilih, alasan wajib diisi",
            position=TooltipPosition.TOP,
        )
        history_header.addWidget(self.void_btn)
        right_layout.addLayout(history_header)

        self.filter_status_label = QLabel(self.right_panel)
        self.filter_status_label.setObjectName("HintLabel")
        self.filter_status_label.setSizePolicy(
            QSizePolicy.Policy.Maximum,
            QSizePolicy.Policy.Fixed,
        )
        self.filter_status_label.setVisible(False)
        right_layout.addWidget(
            self.filter_status_label,
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        self.stack = QStackedWidget(self.right_panel)
        self.stack.setObjectName("HistoryStack")

        self.table_view = QTableView(self.stack)
        self.table_view.setObjectName("HistoryTable")
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table_view.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table_view.setSortingEnabled(True)
        self.table_view.horizontalHeader().setStretchLastSection(True)
        self.table_view.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table_view.verticalHeader().setVisible(False)
        self.table_view.verticalHeader().setDefaultSectionSize(38)
        self.table_view.setShowGrid(False)
        self.table_view.horizontalHeader().setHighlightSections(False)
        self.table_view.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.table_view.setHorizontalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )
        self.table_view.setItemDelegate(IncomeItemDelegate(self.table_view))
        self.table_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        self.table_model = IncomeTableModel(self.table_view)
        self.table_view.setModel(self.table_model)
        self.stack.addWidget(self.table_view)

        self.empty_widget = QWidget(self.stack)
        self.empty_widget.setObjectName("EmptyState")
        self.empty_widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setContentsMargins(0, 0, 0, 0)
        empty_layout.setSpacing(12)
        empty_layout.addStretch(1)

        empty_icon = QLabel(self.empty_widget)
        empty_icon.setObjectName("EmptyIcon")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon.setPixmap(build_svg_icon(SVG_EMPTY, "#7C85B8", 96).pixmap(96, 96))

        empty_title = QLabel("Belum Ada Data Kas Masuk", self.empty_widget)
        empty_title.setObjectName("EmptyTitle")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        empty_subtitle = QLabel(
            "Catat kas masuk manual melalui form di sebelah kiri.",
            self.empty_widget,
        )
        empty_subtitle.setObjectName("EmptySubtitle")
        empty_subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        empty_layout.addWidget(empty_icon)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_subtitle)
        empty_layout.addStretch(1)

        self.stack.addWidget(self.empty_widget)
        self.stack.setCurrentIndex(1)

        right_layout.addWidget(self.stack, 1)
        self.splitter.addWidget(self.right_panel)

        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)

        root_layout.addWidget(self.splitter, 1)

        self.status_label = QLabel(self)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setVisible(False)
        root_layout.addWidget(self.status_label)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk halaman dan seluruh komponen anak."""
        self.setStyleSheet(PAGE_QSS)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal komponen anak dengan slot halaman."""
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        self.add_expense_btn.clicked.connect(self.add_expense_requested.emit)
        self.form.save_requested.connect(self._on_form_save_requested)
        self.form.clear_requested.connect(self._on_form_clear_requested)
        self.filter_widget.filter_changed.connect(self._on_filter_changed)
        self.table_view.selectionModel().selectionChanged.connect(
            self._on_selection_changed
        )
        self.void_btn.clicked.connect(self._on_void_clicked)

    def _setup_shortcuts(self) -> None:
        """Mengatur pintasan keyboard Ctrl+S untuk simpan dan F5 untuk muat."""
        self._shortcuts_allowed = True
        self._save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self._save_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._save_shortcut.activated.connect(self._on_shortcut_save)

        self._refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        self._refresh_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._refresh_shortcut.activated.connect(self.refresh_requested.emit)
        self._sync_shortcuts_enabled()

    def set_shortcuts_enabled(self, is_enabled: bool) -> None:
        """Mengaktifkan pintasan hanya pada halaman yang sedang ditampilkan.

        Args:
            is_enabled: True untuk mengaktifkan Ctrl+S dan F5 pada halaman.
        """
        self._shortcuts_allowed = is_enabled
        self._sync_shortcuts_enabled()

    def _sync_shortcuts_enabled(self) -> None:
        """Menyesuaikan status pintasan dengan visibilitas dan izin halaman."""
        is_enabled = self._shortcuts_allowed and self.isVisible()
        self._save_shortcut.setEnabled(is_enabled)
        self._refresh_shortcut.setEnabled(is_enabled)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        """Mengaktifkan pintasan saat halaman ditampilkan.

        Args:
            event: Event tampil dari Qt.
        """
        super().showEvent(event)
        self._sync_shortcuts_enabled()

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        """Menonaktifkan pintasan saat halaman disembunyikan.

        Args:
            event: Event sembunyi dari Qt.
        """
        super().hideEvent(event)
        self._sync_shortcuts_enabled()

    def _on_form_save_requested(self, data: IncomeInput) -> None:
        """Menangani permintaan simpan dari form dan meneruskannya ke backend.

        Args:
            data: Data input kas masuk hasil validasi form.
        """
        self.set_busy(True)
        self.save_requested.emit(data)

    def _on_form_clear_requested(self) -> None:
        """Menangani permintaan bersih dari form dengan menyegarkan tampilan."""
        self._hide_status()

    def _on_filter_changed(self, filter_data: IncomeFilter) -> None:
        """Meneruskan perubahan filter dari widget filter ke backend.

        Args:
            filter_data: Objek IncomeFilter dari widget filter.
        """
        self.filter_changed.emit(filter_data)

    def _on_selection_changed(self) -> None:
        """Menyesuaikan tombol batalkan berdasarkan baris yang dipilih."""
        self._update_void_button_state()

    def _on_void_clicked(self) -> None:
        """Meminta alasan pembatalan lalu memancarkan void_requested."""
        record = self._get_selected_record()
        if record is None or record["is_void"] == 1:
            return

        dialog = VoidTransactionDialog(cast("ExpenseRow", record), self)
        dialog.void_confirmed.connect(self._on_void_confirmed)
        dialog.exec()

    def _on_void_confirmed(self, transaction_id: int, reason: str) -> None:
        """Menangani konfirmasi pembatalan dari dialog.

        Args:
            transaction_id: ID transaksi yang akan dibatalkan.
            reason: Alasan pembatalan dari pengguna.
        """
        self.set_busy(True)
        self.void_requested.emit(transaction_id, reason)

    def _on_shortcut_save(self) -> None:
        """Menjalankan tombol Simpan ketika Ctrl+S ditekan."""
        self.form.save_btn.click()

    def _get_selected_record(self) -> IncomeRow | None:
        """Mengambil data baris yang sedang dipilih pada tabel.

        Returns:
            Objek IncomeRow yang dipilih atau None bila tidak ada pilihan.
        """
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return None
        return self.table_model.get_row(indexes[0].row())

    def _update_void_button_state(self) -> None:
        """Mengaktifkan tombol batalkan hanya untuk baris transaksi aktif."""
        if self._is_busy:
            self.void_btn.setEnabled(False)
            return
        record = self._get_selected_record()
        self.void_btn.setEnabled(record is not None and record["is_void"] == 0)

    def _update_filter_status(self) -> None:
        """Menyegarkan ringkasan filter yang sedang aktif pada tabel."""
        filter_data = self.get_filter()
        count = self.table_model.rowCount()
        self.filter_status_label.setText(
            f"{filter_data['date_from']} s/d {filter_data['date_to']} "
            f"• {count} transaksi"
        )
        self.filter_status_label.setVisible(True)

    def request_initial_data(self) -> None:
        """Meminta data awal dari backend melalui sinyal refresh_requested."""
        self.refresh_requested.emit()

    def set_categories(self, items: list[IncomeCategoryItem]) -> None:
        """Mengisi daftar kategori pada form dan filter.

        Form hanya menampilkan kategori aktif, sedangkan filter menampilkan
        seluruh kategori termasuk yang nonaktif.

        Args:
            items: Daftar kategori kas masuk dari backend.
        """
        self.form.set_categories(items)
        self.filter_widget.set_categories(items)

    def set_payment_methods(self, methods: list[str]) -> None:
        """Mengisi daftar metode pembayaran pada form.

        Args:
            methods: Daftar nama metode pembayaran dari backend.
        """
        self.form.set_payment_methods(methods)

    def set_created_by(self, name: str) -> None:
        """Mengatur nama pencatat yang ditampilkan pada form.

        Args:
            name: Nama pengguna pencatat transaksi.
        """
        self.form.set_created_by(name)

    def set_incomes(self, rows: list[IncomeRow]) -> None:
        """Mengisi tabel riwayat dan memperbarui tampilan empty state.

        Args:
            rows: Daftar riwayat kas masuk dari backend.
        """
        self.table_model.set_rows(rows)
        self._update_empty_state()
        self._update_filter_status()

    def set_summary(self, summary: IncomeSummary) -> None:
        """Memperbarui nilai kartu ringkasan statistik.

        Args:
            summary: Objek IncomeSummary dari backend.
        """
        self.summary_cards.set_values(summary)

    def set_field_errors(self, errors: dict[str, str]) -> None:
        """Menampilkan pesan validasi error pada field yang terkait.

        Args:
            errors: Peta nama field ke pesan error dari backend.
        """
        self.form.set_field_errors(errors)

    def clear_form(self) -> None:
        """Mengosongkan seluruh isian form ke kondisi awal."""
        self.form.clear_form()

    def get_form_data(self) -> IncomeInput:
        """Mengambil data input form saat ini.

        Returns:
            Objek IncomeInput berisi nilai seluruh kontrol input.
        """
        return self.form.get_form_data()

    def get_filter(self) -> IncomeFilter:
        """Mengambil parameter filter saat ini.

        Returns:
            Objek IncomeFilter berisi nilai kontrol filter sekarang.
        """
        return self.filter_widget.get_filter()

    def set_busy(self, is_busy: bool) -> None:
        """Mengaktifkan atau menonaktifkan seluruh kontrol selama proses.

        Args:
            is_busy: True untuk menonaktifkan input, False untuk mengaktifkan.
        """
        self._is_busy = is_busy
        self.form.set_busy(is_busy)
        self.filter_widget.set_busy(is_busy)
        self.add_expense_btn.setEnabled(not is_busy)
        self.refresh_btn.setEnabled(not is_busy)
        self._update_void_button_state()

    def _show_status(self) -> None:
        """Menampilkan label status dan memulai hitungan mundur 15 detik."""
        self.status_label.setVisible(True)
        self._status_timer.start()

    def _hide_status(self) -> None:
        """Menyembunyikan label status setelah durasi tampil berakhir."""
        self._status_timer.stop()
        self.status_label.setVisible(False)

    def show_success(self, message: str) -> None:
        """Menampilkan pesan sukses pada label status halaman.

        Args:
            message: Teks pesan sukses yang ditampilkan.
        """
        self.status_label.setText(f"Berhasil: {message}")
        self.status_label.setStyleSheet(
            "QLabel#StatusLabel { color: #34D399; font-size: 12px; "
            "font-weight: 600; padding: 8px 12px; border-radius: 10px; "
            "background-color: rgba(52, 211, 153, 0.12); "
            "border: 1px solid rgba(52, 211, 153, 0.5); }"
        )
        self._show_status()

    def show_error(self, message: str) -> None:
        """Menampilkan pesan error pada label status halaman.

        Args:
            message: Teks pesan error yang ditampilkan.
        """
        self.status_label.setText(f"Error: {message}")
        self.status_label.setStyleSheet(
            "QLabel#StatusLabel { color: #F87171; font-size: 12px; "
            "font-weight: 600; padding: 8px 12px; border-radius: 10px; "
            "background-color: rgba(248, 113, 113, 0.12); "
            "border: 1px solid rgba(248, 113, 113, 0.5); }"
        )
        self._show_status()

    def set_empty_state(self) -> None:
        """Mengosongkan kartu ringkasan, tabel, status filter, dan status pesan."""
        self.summary_cards.reset_all()
        self.table_model.set_rows([])
        self.filter_status_label.clear()
        self.filter_status_label.setVisible(False)
        self.status_label.clear()
        self._hide_status()
        self.stack.setCurrentIndex(1)

    def _update_empty_state(self) -> None:
        """Menampilkan tabel atau tampilan kosong sesuai keberadaan data."""
        has_data = self.table_model.rowCount() > 0
        self.stack.setCurrentIndex(0 if has_data else 1)


class PemasukanWindow(FramelessMainWindow):
    """Jendela frameless mandiri dengan stack Pemasukan dan Pengeluaran Kas.

    Jendela ini membuka halaman Pemasukan Kas sebagai tampilan awal, sedangkan
    tombol navigasi memungkinkan pengguna berpindah ke halaman Pengeluaran Kas.

    Attributes:
        kas_page: Stack halaman pengeluaran dan pemasukan kas.
        page: Instance PemasukanPage untuk kompatibilitas penghubung backend.
    """

    def __init__(
        self,
        icon_config: TitleBarIconConfig | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi jendela Pemasukan Kas beserta halamannya.

        Args:
            icon_config: Konfigurasi ikon custom title bar. Bila None, akan
                memuat konfigurasi bawaan dari ICON_PATHS.
            parent: Widget induk opsional.
        """
        resolved_config = (
            icon_config
            if icon_config is not None
            else TitleBarIconConfig.from_dict(ICON_PATHS)
        )
        super().__init__(
            icon_config=resolved_config,
            page_title="Pemasukan Kas",
            parent=parent,
        )
        from ui.kas_page import KasPage

        self.kas_page = KasPage(self)
        self.page = self.kas_page.pemasukan_page
        self.kas_page.show_pemasukan()
        self.set_content_widget(self.kas_page)
