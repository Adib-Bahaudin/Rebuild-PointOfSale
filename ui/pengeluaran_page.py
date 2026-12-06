"""Modul antarmuka pengguna (UI) halaman Pengeluaran Kas berbasis PySide6.

Halaman ini digunakan untuk pencatatan pengeluaran kas selain pembelian barang,
seperti gaji, listrik, sewa, transportasi, perlengkapan toko, prive, dan
pembayaran pinjaman. Semua komunikasi dengan backend dilakukan melalui sinyal
Qt dan metode publik, tanpa akses langsung ke basis data atau logika bisnis.
"""

from __future__ import annotations

from typing import Protocol, TypedDict, cast, override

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
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QRadialGradient,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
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
from util.customtooltip import TooltipPosition, attach_tooltip
from util.helper.formatrupiah import format_ribuan, format_rupiah
from util.helper.svg_helper import build_svg_icon

SVG_REFRESH = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M20 11a8 8 0 0 0-14.3-4.4L4 8.5'/>"
    "<path d='M4 4v4.500h4.500'/>"
    "<path d='M4 13a8 8 0 0 0 14.3 4.4L20 15.500'/>"
    "<path d='M20 20v-4.500h-4.500'/>"
    "</svg>"
)

SVG_SAVE = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.3' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='9.500' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M7.500 12.500l3 3 6-6.500'/>"
    "</svg>"
)

SVG_CLEAR = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M14.500 4.500l5 5-9.500 9.500H7l-3.500-3.500a1.500 1.500 0 0 1 0-2z' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M9 9.500l5.500 5.500'/>"
    "<path d='M10 19h10'/>"
    "</svg>"
)

SVG_DELETE = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M4 7h16'/>"
    "<path d='M9 7V4.500h6V7'/>"
    "<path d='M10 11v6M14 11v6'/>"
    "</svg>"
)

SVG_SEARCH = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='10.500' cy='10.500' r='6.500' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M15.500 15.500L20.500 20.500'/>"
    "</svg>"
)

SVG_CATEGORY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<rect x='3.500' y='3.500' width='7' height='7' rx='2' fill='{color}' fill-opacity='0.2'/>"
    "<circle cx='17' cy='7' r='3.800'/>"
    "<path d='M7 13.500l4 7H3z'/>"
    "<rect x='13.500' y='13.500' width='7' height='7' rx='2' fill='{color}' fill-opacity='0.2'/>"
    "</svg>"
)

SVG_CLOCK = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='9' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M12 7v5l3.500 2'/>"
    "</svg>"
)

SVG_METHOD = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<rect x='2.500' y='5' width='19' height='14' rx='3' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M2.500 10h19'/>"
    "<path d='M6 15h4'/>"
    "</svg>"
)

SVG_REF = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M9.500 4l-2 16M16.500 4l-2 16M5 9h15M4 15h15'/>"
    "</svg>"
)

SVG_DESC = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 3h9l4 4v14H6z' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M9 11h7M9 14.500h7M9 18h4'/>"
    "</svg>"
)

SVG_USER = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='8' r='4' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M4.500 20.500a7.500 6.500 0 0 1 15 0' fill='{color}' fill-opacity='0.2'/>"
    "</svg>"
)

SVG_INFO = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='9' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M12 11v5M12 8v0.100'/>"
    "</svg>"
)

SVG_EMPTY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 96 96' fill='none'>"
    "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
    "<stop offset='0' stop-color='#22D3EE'/>"
    "<stop offset='0.55' stop-color='#8B5CF6'/>"
    "<stop offset='1' stop-color='#F472B6'/>"
    "</linearGradient></defs>"
    "<circle cx='48' cy='48' r='44' fill='#8B5CF6' fill-opacity='0.10'/>"
    "<path d='M28 18h40v60l-6.7-5-6.6 5-6.7-5-6.7 5-6.6-5-6.7 5z' "
    "fill='#1B1F3A' stroke='url(#g)' stroke-width='3' stroke-linejoin='round'/>"
    "<path d='M37 32h22M37 43h22M37 54h12' stroke='{color}' "
    "stroke-width='3.5' stroke-linecap='round'/>"
    "<circle cx='70' cy='66' r='13' fill='url(#g)'/>"
    "<path d='M70 60v12M64 66h12' stroke='#FFFFFF' stroke-width='3' "
    "stroke-linecap='round'/>"
    "<circle cx='18' cy='30' r='3' fill='#FBBF24'/>"
    "<circle cx='80' cy='26' r='4' fill='#34D399'/>"
    "</svg>"
)

SVG_WALLET = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M3 7.500A2.500 2.500 0 0 1 5.500 5H18v3' fill='{color}' fill-opacity='0.2'/>"
    "<rect x='3' y='8' width='18' height='12' rx='3' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M16 14h1.500'/>"
    "</svg>"
)

SVG_ALERT = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M12 3.500L22 20.500H2z' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M12 10v4.500M12 17.500v0.100'/>"
    "</svg>"
)

SVG_BUILDING = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M4 20V10l5 3.500V10l5 3.500V4h5v16z' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M3 20.500h18'/>"
    "</svg>"
)

SVG_SPARK = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M12 3l2.200 6.800L21 12l-6.800 2.200L12 21l-2.200-6.800L3 12l6.800-2.200z' fill='{color}' fill-opacity='0.2'/>"
    "</svg>"
)

SVG_RECEIPT = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 3h12v18l-3-2-3 2-3-2-3 2z' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M9 8h6M9 12h6'/>"
    "</svg>"
)

SVG_CALENDAR = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<rect x='3.500' y='5' width='17' height='15.500' rx='3' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M3.500 10h17M8 3v4M16 3v4'/>"
    "</svg>"
)

SVG_CHEVRON_LEFT = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.4' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M14.500 6l-6 6 6 6'/>"
    "</svg>"
)

SVG_CHEVRON_RIGHT = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.4' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M9.500 6l6 6-6 6'/>"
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
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 2px; }
QScrollBar::handle {
    background: #3B4175;
    border-radius: 2px;
    min-height: 28px;
    min-width: 28px;
}
QScrollBar::handle:hover { background: #8B5CF6; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""


def _icon_label(svg: str, color: str, size: int, parent: QWidget) -> QLabel:
    """Membuat label berisi ikon SVG berwarna."""
    label = QLabel(parent)
    label.setPixmap(build_svg_icon(svg, color, size).pixmap(size, size))
    label.setStyleSheet("background: transparent; border: none;")
    return label


def _field_header(text: str, svg: str, color: str, parent: QWidget) -> QHBoxLayout:
    """Membuat baris judul field berupa ikon kecil dan teks label."""
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(6)
    row.addWidget(_icon_label(svg, color, 14, parent))
    label = QLabel(text, parent)
    label.setObjectName("FieldLabel")
    row.addWidget(label)
    row.addStretch(1)
    return row


class NeonComboBox(QComboBox):
    """QComboBox dengan panah chevron yang digambar sendiri."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setView(QListView(self))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(C_CYAN if self.isEnabled() else "#4A5075"), 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        x = self.width() - 18
        y = self.height() / 2
        painter.drawPolyline(
            [QPointF(x - 4, y - 2), QPointF(x, y + 2), QPointF(x + 4, y - 2)]
        )


def _paint_calendar_icon(widget: QWidget) -> None:
    """Menggambar ikon kalender di sisi kanan input tanggal."""
    painter = QPainter(widget)
    color = C_PINK if widget.isEnabled() else "#4A5075"
    pixmap = build_svg_icon(SVG_CALENDAR, color, 16).pixmap(16, 16)
    painter.drawPixmap(widget.width() - 26, (widget.height() - 16) // 2, pixmap)


def _style_calendar(edit: QDateTimeEdit) -> None:
    """Mengganti ikon navigasi kalender popup agar terlihat di latar gelap."""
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


class NeonDateEdit(QDateEdit):
    """QDateEdit dengan ikon kalender berwarna."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        _paint_calendar_icon(self)


class NeonDateTimeEdit(QDateTimeEdit):
    """QDateTimeEdit dengan ikon kalender berwarna."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        _paint_calendar_icon(self)


class CategoryItem(TypedDict):
    """Data kategori untuk dropdown form dan filter.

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


class ExpenseInput(TypedDict):
    """Data input pengeluaran yang dikirim ke backend saat menyimpan.

    Attributes:
        category_id: ID kategori yang dipilih.
        transaction_date: Tanggal dan waktu transaksi 'YYYY-MM-DD HH:MM:SS'.
        amount: Nominal pengeluaran dalam satuan Rupiah bulat.
        payment_method: Metode pembayaran, misalnya 'Tunai'.
        reference_number: Nomor referensi opsional atau None jika kosong.
        description: Keterangan transaksi tanpa spasi di awal/akhir.
    """

    category_id: int
    transaction_date: str
    amount: int
    payment_method: str
    reference_number: str | None
    description: str


class ExpenseRow(TypedDict):
    """Satu baris data riwayat pengeluaran untuk ditampilkan pada tabel.

    Attributes:
        id: ID unik transaksi (disimpan dalam model, tidak ditampilkan).
        transaction_date: Tanggal dan waktu transaksi.
        category_name: Nama kategori.
        activity_type: 'OPERATIONAL' atau 'NON_OPERATIONAL'.
        description: Keterangan transaksi.
        reference_number: Nomor referensi atau None.
        payment_method: Metode pembayaran.
        amount: Nominal dalam satuan Rupiah bulat.
        created_by: Nama pencatat transaksi.
        is_void: 1 jika transaksi dibatalkan, 0 jika aktif.
        void_reason: Alasan pembatalan atau None jika aktif.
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


class ExpenseFilter(TypedDict):
    """Parameter filter riwayat pengeluaran yang dikirim ke backend.

    Attributes:
        date_from: Tanggal awal filter 'YYYY-MM-DD'.
        date_to: Tanggal akhir filter 'YYYY-MM-DD'.
        category_id: ID kategori atau None untuk semua kategori.
        activity_type: 'OPERATIONAL', 'NON_OPERATIONAL', atau None.
        is_void: 0 (aktif), 1 (dibatalkan), atau None (semua).
        keyword: Kata kunci pencarian pada keterangan atau referensi.
    """

    date_from: str
    date_to: str
    category_id: int | None
    activity_type: str | None
    is_void: int | None
    keyword: str


class ExpenseSummary(TypedDict):
    """Ringkasan statistik pengeluaran kas.

    Attributes:
        total: Total nominal seluruh pengeluaran.
        operational: Total nominal kategori operasional.
        non_operational: Total nominal kategori non-operasional.
        count: Jumlah transaksi aktif.
    """

    total: int
    operational: int
    non_operational: int
    count: int


class NominalInput(QLineEdit):
    """Input nominal Rupiah dengan awalan 'Rp' dan pemisah ribuan otomatis.

    Hanya menerima angka bulat positif. Nilai kosong dikembalikan sebagai None.
    Format tampilan mengikuti konvensi Indonesia (pemisah ribuan titik).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi input nominal dengan perataan kanan dan placeholder.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setPlaceholderText("Rp 0")
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.textChanged.connect(self._on_text_changed)

    def _on_text_changed(self, text: str) -> None:
        """Memformat teks input menjadi awalan 'Rp' dengan pemisah ribuan titik.

        Args:
            text: Teks mentah dari kotak input.
        """
        cursor_pos = self.cursorPosition()
        digits = "".join(char for char in text if char.isdigit())
        if digits:
            expected = f"Rp {format_ribuan(int(digits))}"
        else:
            expected = ""

        if text != expected:
            self.blockSignals(True)
            self.setText(expected)
            self.blockSignals(False)
            new_pos = min(cursor_pos, len(expected))
            self.setCursorPosition(new_pos)

    def get_amount(self) -> int | None:
        """Mengambil nilai nominal bulat dari teks input.

        Returns:
            Nominal bulat jika ada angka, None jika input kosong.
        """
        digits = "".join(char for char in self.text() if char.isdigit())
        if not digits:
            return None
        return int(digits)

    def set_amount(self, amount: int | None) -> None:
        """Mengatur teks nominal dari nilai bulat.

        Args:
            amount: Nominal bulat atau None untuk mengosongkan input.
        """
        self.blockSignals(True)
        if amount is None:
            self.clear()
        else:
            self.setText(f"Rp {format_ribuan(amount)}")
        self.blockSignals(False)


class ExpenseTableModel(QAbstractTableModel):
    """Model tabel untuk menampilkan daftar riwayat pengeluaran kas.

    ID transaksi disimpan dalam Qt.ItemDataRole.UserRole agar tidak ditampilkan
    pada sel tabel. Pengurutan nominal dan tanggal didasarkan pada nilai asli,
    bukan teks tampilan.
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
        self._rows: list[ExpenseRow] = []
        self._sort_column: int = -1
        self._sort_order: Qt.SortOrder = Qt.SortOrder.AscendingOrder

    def rowCount(
        self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()
    ) -> int:
        """Mengembalikan jumlah baris data dalam model.

        Args:
            parent: Induk model (tidak digunakan, model datar).

        Returns:
            Jumlah baris transaksi.
        """
        return len(self._rows)

    def columnCount(
        self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()
    ) -> int:
        """Mengembalikan jumlah kolom tabel.

        Args:
            parent: Induk model (tidak digunakan, model datar).

        Returns:
            Jumlah kolom sesuai daftar judul.
        """
        return len(self.COLUMNS)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Mengembalikan data sel berdasarkan indeks dan peran data.

        Args:
            index: Indeks sel tabel.
            role: Peran data yang diminta (tampilan, perataan, warna, tooltip).

        Returns:
            Nilai sel sesuai peran, atau None jika tidak tersedia.
        """
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()
        if row < 0 or row >= len(self._rows):
            return None

        record = self._rows[row]
        is_void = record["is_void"] == 1

        if role == Qt.ItemDataRole.UserRole:
            return record["id"]

        if role == Qt.ItemDataRole.ToolTipRole:
            if is_void and record["void_reason"]:
                return f"Alasan pembatalan: {record['void_reason']}"
            return None

        if role == Qt.ItemDataRole.ForegroundRole:
            if is_void:
                return QColor("#94A3B8")
            return None

        if role == Qt.ItemDataRole.FontRole:
            if is_void:
                font = QFont()
                font.setItalic(True)
                return font
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            if col == self.COL_DATE:
                return record["transaction_date"]
            if col == self.COL_CATEGORY:
                return record["category_name"]
            if col == self.COL_TYPE:
                return record["activity_type"]
            if col == self.COL_DESC:
                return record["description"]
            if col == self.COL_REF:
                return record["reference_number"] or "-"
            if col == self.COL_METHOD:
                return record["payment_method"]
            if col == self.COL_AMOUNT:
                return format_rupiah(record["amount"])
            if col == self.COL_CREATED_BY:
                return record["created_by"]
            if col == self.COL_STATUS:
                return "Dibatalkan" if is_void else "Aktif"
            return None

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col == self.COL_AMOUNT:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        if role == Qt.ItemDataRole.EditRole:
            if col == self.COL_DATE:
                return record["transaction_date"]
            if col == self.COL_AMOUNT:
                return record["amount"]
            if col == self.COL_CATEGORY:
                return record["category_name"]
            if col == self.COL_TYPE:
                return record["activity_type"]
            return None

        return None

    def setData(
        self,
        index: QModelIndex | QPersistentModelIndex,
        value: object,
        role: int = Qt.ItemDataRole.EditRole,
    ) -> bool:
        """Model hanya-baca, tidak menerima perubahan data dari tampilan.

        Args:
            index: Indeks sel tabel.
            value: Nilai baru yang diusulkan.
            role: Peran data yang diubah.

        Returns:
            Selalu False karena model tidak dapat diedit dari tampilan.
        """
        return False

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Mengembalikan judul header kolom untuk section tertentu.

        Args:
            section: Indeks kolom header.
            orientation: Orientasi header (horizontal/vertikal).
            role: Peran data header.

        Returns:
            Teks judul kolom jika valid, None jika tidak.
        """
        if (
            orientation == Qt.Orientation.Horizontal
            and role == Qt.ItemDataRole.DisplayRole
        ):
            return self.COLUMNS[section]
        return None

    def flags(self, index: QModelIndex | QPersistentModelIndex) -> Qt.ItemFlag:
        """Mengembalikan flag item sel (hanya boleh dipilih dan diaktifkan).

        Args:
            index: Indeks sel tabel.

        Returns:
            Flag item Qt untuk sel tersebut.
        """
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled

    def sort(
        self,
        column: int,
        order: Qt.SortOrder = Qt.SortOrder.AscendingOrder,
    ) -> None:
        """Mengurutkan data berdasarkan kolom dan urutan yang ditentukan.

        Pengurutan nominal dan tanggal berdasarkan nilai asli, bukan teks.

        Args:
            column: Indeks kolom yang diurutkan.
            order: Urutan pengurutan naik atau turun.
        """
        self._sort_column = column
        self._sort_order = order

        def sort_key(row: ExpenseRow) -> str | int:
            if column == self.COL_DATE:
                return row["transaction_date"]
            if column == self.COL_AMOUNT:
                return row["amount"]
            if column == self.COL_CATEGORY:
                return row["category_name"]
            if column == self.COL_TYPE:
                return row["activity_type"]
            if column == self.COL_DESC:
                return row["description"]
            if column == self.COL_REF:
                return row["reference_number"] or ""
            if column == self.COL_METHOD:
                return row["payment_method"]
            if column == self.COL_CREATED_BY:
                return row["created_by"]
            if column == self.COL_STATUS:
                return "Dibatalkan" if row["is_void"] == 1 else "Aktif"
            return ""

        self.layoutAboutToBeChanged.emit()
        reverse = order == Qt.SortOrder.DescendingOrder
        self._rows.sort(key=sort_key, reverse=reverse)
        self.layoutChanged.emit()

    def set_rows(self, rows: list[ExpenseRow]) -> None:
        """Mengganti seluruh data tabel dengan daftar baris baru.

        Args:
            rows: Daftar objek ExpenseRow dari backend.
        """
        self.layoutAboutToBeChanged.emit()
        self._rows = list(rows)
        self.layoutChanged.emit()

    def get_row(self, row_index: int) -> ExpenseRow | None:
        """Mengambil data baris berdasarkan indeks visual.

        Args:
            row_index: Indeks baris berbasis nol.

        Returns:
            Objek ExpenseRow atau None jika indeks tidak valid.
        """
        if 0 <= row_index < len(self._rows):
            return self._rows[row_index]
        return None


class _ExpenseStyleOption(Protocol):
    """Atribut opsi gaya Qt yang diperlukan oleh delegate pengeluaran."""

    state: QStyle.StateFlag
    text: str
    palette: QPalette
    font: QFont
    rect: QRect


class ExpenseItemDelegate(QStyledItemDelegate):
    """Menggambar warna kolom serta pil jenis dan status pengeluaran."""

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
            ExpenseTableModel.COL_TYPE,
            ExpenseTableModel.COL_STATUS,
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
        style_option = cast(_ExpenseStyleOption, option)
        style_option.state &= ~QStyle.StateFlag.State_HasFocus
        if self._pill(index) is not None:
            style_option.text = ""
            return
        if index.data(Qt.ItemDataRole.ForegroundRole) is not None:
            return
        color = {
            ExpenseTableModel.COL_DATE: C_MUTED,
            ExpenseTableModel.COL_AMOUNT: C_AMBER,
            ExpenseTableModel.COL_REF: C_MUTED,
        }.get(index.column())
        if color:
            style_option.palette.setColor(QPalette.ColorRole.Text, QColor(color))
            style_option.palette.setColor(
                QPalette.ColorRole.HighlightedText, QColor(color)
            )
        if index.column() == ExpenseTableModel.COL_AMOUNT:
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
        style_option = cast(_ExpenseStyleOption, option)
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
            style_option = cast(_ExpenseStyleOption, option)
            font = QFont(style_option.font)
            font.setBold(True)
            size.setWidth(QFontMetrics(font).horizontalAdvance(pill[0]) + 34)
        return size


class ExpenseSummaryCard(QFrame):
    """Kartu ringkasan satu statistik pengeluaran dengan judul dan nilai.

    Attributes:
        title_label: Label judul kartu.
        value_label: Label nilai utama kartu.
    """

    def __init__(
        self,
        title: str,
        icon_svg: str,
        parent: QWidget | None = None,
        accent: str = C_CYAN,
        accent_end: str = C_BLUE,
    ) -> None:
        """Menginisialisasi kartu ringkasan dengan judul dan ikon SVG.

        Args:
            title: Judul kartu yang ditampilkan.
            icon_svg: Markup SVG ikon kartu.
            parent: Widget induk opsional.
            accent: Warna awal gradasi kartu.
            accent_end: Warna akhir gradasi kartu.
        """
        super().__init__(parent)
        self.setObjectName("ExpenseSummaryCard")
        self._accent = accent
        self._accent_end = accent_end
        self._ratio: tuple[int, int] | None = None
        self._show_ratio = False
        self.setFixedHeight(104)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self._title_label = QLabel(title, self)
        self._title_label.setObjectName("SummaryTitle")

        self._icon_label = QLabel(self)
        self._icon_label.setObjectName("SummaryIcon")
        self._icon_label.setFixedSize(36, 36)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setPixmap(
            build_svg_icon(icon_svg, "#FFFFFF", 20).pixmap(20, 20)
        )

        self._value_label = QLabel("Rp 0", self)
        self._value_label.setObjectName("SummaryValue")
        self._value_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self) -> None:
        """Menyusun header, ikon, dan nilai dalam tata letak vertikal."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 14, 14)
        layout.setSpacing(2)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)
        header_layout.addWidget(self._title_label)
        header_layout.addStretch()
        header_layout.addWidget(self._icon_label)

        layout.addLayout(header_layout)
        layout.addWidget(self._value_label)
        layout.addStretch(1)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk isi kartu (latar digambar di paintEvent)."""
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

    def paintEvent(self, event) -> None:
        """Menggambar latar gradasi, pendar neon, dan bar komposisi."""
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
        """Menampilkan bar komposisi (operasional, non-operasional).

        Args:
            ratio: Pasangan nominal, atau None untuk bar kosong.
        """
        self._show_ratio = True
        self._ratio = ratio
        self.update()

    def set_value(self, value_text: str) -> None:
        """Memperbarui teks nilai utama pada body kartu.

        Args:
            value_text: String nilai utama yang akan ditampilkan.
        """
        self._value_label.setText(value_text)

    def reset_display(self) -> None:
        """Mengembalikan nilai kartu ke kondisi bawaan."""
        self.set_value("Rp 0")


class ExpenseSummaryCards(QWidget):
    """Kontainer empat kartu ringkasan statistik pengeluaran.

    Menampilkan Total Pengeluaran, Operasional, Non-Operasional,
    dan Jumlah Transaksi secara horizontal.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi empat kartu ringkasan dalam tata letak sejajar.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.card_total = ExpenseSummaryCard(
            "Total Pengeluaran", SVG_WALLET, self, C_VIOLET, C_BLUE
        )
        self.card_operational = ExpenseSummaryCard(
            "Operasional", SVG_BUILDING, self, C_CYAN, "#0EA5A4"
        )
        self.card_non_operational = ExpenseSummaryCard(
            "Non-Operasional", SVG_SPARK, self, C_PINK, "#C026D3"
        )
        self.card_count = ExpenseSummaryCard(
            "Jumlah Transaksi", SVG_RECEIPT, self, C_AMBER, "#F97316"
        )
        self.card_total.set_ratio(None)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(self.card_total, stretch=1)
        layout.addWidget(self.card_operational, stretch=1)
        layout.addWidget(self.card_non_operational, stretch=1)
        layout.addWidget(self.card_count, stretch=1)

    def set_values(self, summary: ExpenseSummary) -> None:
        """Memperbarui nilai semua kartu dari objek ExpenseSummary.

        Args:
            summary: Objek ringkasan statistik dari backend.
        """
        self.card_total.set_value(format_rupiah(summary["total"]))
        self.card_operational.set_value(format_rupiah(summary["operational"]))
        self.card_non_operational.set_value(format_rupiah(summary["non_operational"]))
        self.card_count.set_value(str(summary["count"]))
        self.card_total.set_ratio((summary["operational"], summary["non_operational"]))

    def reset_all(self) -> None:
        """Mengembalikan semua kartu ke kondisi tampilan bawaan."""
        self.card_total.reset_display()
        self.card_operational.reset_display()
        self.card_non_operational.reset_display()
        self.card_count.reset_display()
        self.card_total.set_ratio(None)


class ExpenseFormWidget(QWidget):
    """Form input pencatatan pengeluaran kas.

    Signals:
        save_requested: Dipancarkan saat tombol Simpan ditekan, membawa ExpenseInput.
        clear_requested: Dipancarkan saat tombol Bersihkan ditekan.
    """

    save_requested = Signal(object)
    clear_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi seluruh kontrol input dan validasi form.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("ExpenseFormWidget")
        self._field_errors: dict[str, str] = {}
        self._categories: list[CategoryItem] = []
        self._payment_methods: list[str] = []
        self._created_by: str = "-"

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Menyusun kartu form: judul, area field bergulir, dan tombol aksi."""
        self.setMinimumWidth(344)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame(self)
        card.setObjectName("ExpenseFormFrame")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(1, 14, 1, 14)
        card_layout.setSpacing(10)
        outer.addWidget(card)

        heading = QLabel("Catat Pengeluaran", card)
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
            fields.addSpacing(3)
            fields.addLayout(_field_header(text, svg, color, form_frame))
            fields.addWidget(widget)

        def add_error(name: str) -> QLabel:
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
            "Tanggal dan waktu pengeluaran kas",
            position=TooltipPosition.RIGHT,
        )
        add_field("Tanggal dan Jam", SVG_CLOCK, C_PINK, self.date_edit)

        self.category_combo = NeonComboBox(form_frame)
        self.category_combo.setObjectName("CategoryCombo")
        self.category_combo.setFixedHeight(38)
        self.category_combo.addItem("Pilih kategori", None)
        attach_tooltip(
            self.category_combo,
            "Pilih kategori pengeluaran yang aktif",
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

        self.nominal_input = NominalInput(form_frame)
        self.nominal_input.setObjectName("NominalInput")
        self.nominal_input.setFixedHeight(46)
        attach_tooltip(
            self.nominal_input,
            "Nominal pengeluaran dalam Rupiah, bilangan bulat lebih dari 0",
            position=TooltipPosition.RIGHT,
        )
        add_field("Nominal", SVG_WALLET, C_AMBER, self.nominal_input)
        self.error_nominal = add_error("FieldError")

        self.method_combo = NeonComboBox(form_frame)
        self.method_combo.setObjectName("MethodCombo")
        self.method_combo.setFixedHeight(38)
        self.method_combo.addItem("Tunai")
        attach_tooltip(
            self.method_combo,
            "Metode pembayaran pengeluaran",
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
        self.desc_input.setPlaceholderText("Keterangan pengeluaran...")
        self.desc_input.setFixedHeight(66)
        attach_tooltip(
            self.desc_input,
            "Keterangan detail pengeluaran kas",
            position=TooltipPosition.RIGHT,
        )
        add_field("Keterangan", SVG_DESC, C_BLUE, self.desc_input)
        self.error_desc = add_error("FieldError")

        fields.addStretch(1)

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

        self.save_btn = QPushButton("Simpan Pengeluaran", card)
        self.save_btn.setObjectName("SaveButton")
        self.save_btn.setFixedHeight(42)
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setIcon(build_svg_icon(SVG_SAVE, "#FFFFFF", 18))
        self.save_btn.setIconSize(QSize(18, 18))
        attach_tooltip(
            self.save_btn,
            "Simpan pencatatan pengeluaran kas (Ctrl+S)",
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
            "Bersihkan seluruh isian form",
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
            QFrame#ExpenseFormFrame {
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
            QLineEdit#NominalInput {
                color: #FCD34D;
                font-size: 22px;
                font-weight: 800;
            }
            NominalInput#NominalInput:focus { border: 2px solid #FBBF24; }
            QPushButton#SaveButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0891B2, stop:0.5 #4F5BF0, stop:1 #9333EA);
                color: #FFFFFF;
                border: 2px solid transparent;
                border-radius: 12px;
                padding: 0px 8px;
                font-size: 13px;
                font-weight: 700;
            }
            QPushButton#SaveButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4, stop:0.5 #6366F1, stop:1 #C026D3);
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
        """Menampilkan label Operasional/Non-Operasional sesuai kategori terpilih.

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
        """Memvalidasi form dan memancarkan sinyal save_requested jika valid."""
        self._clear_all_errors()
        data = self.get_form_data()
        errors = self._validate(data)
        if errors:
            self.set_field_errors(errors)
            return
        self.save_requested.emit(data)

    def _on_clear_clicked(self) -> None:
        """Memancarkan sinyal clear_requested untuk mengosongkan form."""
        self.clear_requested.emit()

    def _validate(self, data: ExpenseInput) -> dict[str, str]:
        """Melakukan validasi input pada semua field wajib.

        Args:
            data: Data form yang akan divalidasi.

        Returns:
            Peta nama field ke pesan error, kosong jika semua valid.
        """
        errors: dict[str, str] = {}

        if data["category_id"] is None:
            errors["category"] = "Kategori harus dipilih."

        amount = data["amount"]
        if amount is None or amount <= 0:
            errors["nominal"] = "Nominal harus lebih dari 0."

        if not data["description"]:
            errors["description"] = "Keterangan tidak boleh kosong."

        return errors

    def set_categories(self, items: list[CategoryItem]) -> None:
        """Mengisi daftar kategori pada combo box form.

        Hanya kategori yang aktif ditampilkan. Item awal adalah
        "Pilih kategori" dengan data None.

        Args:
            items: Daftar objek CategoryItem dari backend.
        """
        self._categories = items
        self.category_combo.blockSignals(True)
        try:
            self.category_combo.clear()
            self.category_combo.addItem("Pilih kategori", None)
            self.category_combo.setItemData(0, "-", Qt.ItemDataRole.UserRole + 1)
            for item in items:
                if item["is_active"]:
                    self.category_combo.addItem(item["name"], item["id"])
                    index = self.category_combo.count() - 1
                    self.category_combo.setItemData(
                        index,
                        item["activity_type"],
                        Qt.ItemDataRole.UserRole + 1,
                    )
        finally:
            self.category_combo.blockSignals(False)
        self._on_category_changed(self.category_combo.currentIndex())

    def set_payment_methods(self, methods: list[str]) -> None:
        """Mengisi daftar metode pembayaran pada combo box.

        Args:
            methods: Daftar nama metode pembayaran dari backend.
        """
        self._payment_methods = list(methods)
        current = self.method_combo.currentText()
        self.method_combo.blockSignals(True)
        try:
            self.method_combo.clear()
            for method in methods:
                self.method_combo.addItem(method)
            if current and self.method_combo.findText(current) >= 0:
                self.method_combo.setCurrentText(current)
            elif self.method_combo.count() > 0:
                self.method_combo.setCurrentIndex(0)
        finally:
            self.method_combo.blockSignals(False)

    def set_created_by(self, name: str) -> None:
        """Mengatur nama pencatat yang ditampilkan pada label baca saja.

        Args:
            name: Nama pengguna pencatat transaksi.
        """
        self._created_by = name
        self.created_by_label.setText(name)

    def get_form_data(self) -> ExpenseInput:
        """Mengambil data input form dalam bentuk ExpenseInput.

        Returns:
            Objek ExpenseInput dengan nilai saat ini dari semua field.
        """
        category_data = self.category_combo.currentData()
        category_id = category_data if category_data is not None else None

        reference = self.ref_input.text().strip()
        reference_number: str | None = reference if reference else None

        return ExpenseInput(
            category_id=category_id if category_id is not None else 0,
            transaction_date=self.date_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss"),
            amount=self.nominal_input.get_amount() or 0,
            payment_method=self.method_combo.currentText(),
            reference_number=reference_number,
            description=self.desc_input.toPlainText().strip(),
        )

    def set_field_errors(self, errors: dict[str, str]) -> None:
        """Menampilkan pesan error pada field yang terkait.

        Args:
            errors: Peta nama field ke pesan error.
        """
        self._field_errors = errors
        self.error_category.setText(errors.get("category", ""))
        self.error_category.setVisible(bool(errors.get("category")))

        self.error_nominal.setText(errors.get("nominal", ""))
        self.error_nominal.setVisible(bool(errors.get("nominal")))

        self.error_desc.setText(errors.get("description", ""))
        self.error_desc.setVisible(bool(errors.get("description")))

        self.error_general.setText(errors.get("general", ""))
        self.error_general.setVisible(bool(errors.get("general")))

        for key, label in (
            ("category", self.error_category),
            ("nominal", self.error_nominal),
            ("description", self.error_desc),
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
        self.error_nominal.setVisible(False)
        self.error_desc.setVisible(False)
        self.error_general.setVisible(False)
        self._field_errors = {}

    def clear_form(self) -> None:
        """Mengosongkan seluruh isian form ke kondisi awal."""
        self.category_combo.blockSignals(True)
        self.method_combo.blockSignals(True)
        self.nominal_input.blockSignals(True)
        try:
            self.date_edit.setDateTime(QDateTime.currentDateTime())
            self.category_combo.setCurrentIndex(0)
            self.activity_label.setText("-")
            self.nominal_input.clear()
            self.method_combo.setCurrentIndex(0)
            self.ref_input.clear()
            self.desc_input.clear()
            self.created_by_label.setText(self._created_by)
        finally:
            self.category_combo.blockSignals(False)
            self.method_combo.blockSignals(False)
            self.nominal_input.blockSignals(False)
        self._clear_all_errors()

    def set_busy(self, is_busy: bool) -> None:
        """Mengaktifkan atau menonaktifkan kontrol form selama proses backend.

        Args:
            is_busy: True untuk menonaktifkan input, False untuk mengaktifkan.
        """
        self.save_btn.setEnabled(not is_busy)
        self.clear_btn.setEnabled(not is_busy)
        self.date_edit.setEnabled(not is_busy)
        self.category_combo.setEnabled(not is_busy)
        self.nominal_input.setEnabled(not is_busy)
        self.method_combo.setEnabled(not is_busy)
        self.ref_input.setEnabled(not is_busy)
        self.desc_input.setEnabled(not is_busy)


class ExpenseFilterWidget(QFrame):
    """Panel filter riwayat pengeluaran dengan tanggal, kategori, dan pencarian.

    Signals:
        filter_changed: Dipancarkan saat parameter filter berubah, membawa ExpenseFilter.
    """

    filter_changed = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kontrol filter dan timer debounce pencarian.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("ExpenseFilterWidget")
        self._categories: list[CategoryItem] = []
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(300)

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._set_default_date_range()

    def _setup_ui(self) -> None:
        """Menyusun kontrol filter dalam grid dua baris, label di atas input."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        filter_frame = QFrame(self)
        filter_frame.setObjectName("ExpenseFilterFrame")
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
        self.search_input.setPlaceholderText("Cari keterangan atau nomor referensi...")
        self.search_input.addAction(
            build_svg_icon(SVG_SEARCH, C_CYAN, 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        add_field(1, 1, "Status", SVG_INFO, C_GREEN, self.status_combo)
        add_field(1, 2, "Pencarian", SVG_SEARCH, C_AMBER, self.search_input)
        self.search_input.setToolTip(
            "Pencarian diberlakukan secara otomatis setelah 300 ms jeda mengetik."
        )

        for column in range(3):
            grid.setColumnStretch(column, 1)
        layout.addWidget(filter_frame)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk panel filter dan seluruh inputnya."""
        self.setStyleSheet(
            INPUT_QSS
            + """
            QFrame#ExpenseFilterFrame {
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
        self.category_combo.currentIndexChanged.connect(lambda _: self._emit_filter())
        self.activity_combo.currentIndexChanged.connect(lambda _: self._emit_filter())
        self.status_combo.currentIndexChanged.connect(lambda _: self._emit_filter())
        self.search_input.textChanged.connect(self._on_search_changed)
        self._debounce_timer.timeout.connect(self._emit_filter)

    def _set_default_date_range(self) -> None:
        """Menetapkan tanggal awal dan akhir default ke bulan berjalan."""
        today = QDate.currentDate()
        start_of_month = QDate(today.year(), today.month(), 1)
        self.date_from_edit.setDate(start_of_month)
        self.date_to_edit.setDate(today)

    def _on_date_from_changed(self, date: QDate) -> None:
        """Memastikan tanggal awal tidak melewati tanggal akhir.

        Args:
            date: Tanggal awal baru yang dipilih.
        """
        if date > self.date_to_edit.date():
            self.date_to_edit.setDate(date)
        self._emit_filter()

    def _on_date_to_changed(self, date: QDate) -> None:
        """Memastikan tanggal akhir tidak di awal dari tanggal awal.

        Args:
            date: Tanggal akhir baru yang dipilih.
        """
        if date < self.date_from_edit.date():
            self.date_from_edit.setDate(date)
        self._emit_filter()

    def _on_search_changed(self) -> None:
        """Memulai timer debounce saat teks pencarian berubah."""
        self._debounce_timer.start()

    def _emit_filter(self) -> None:
        """Mengambil filter saat ini dan memancarkan sinyal filter_changed."""
        self.filter_changed.emit(self.get_filter())

    def set_categories(self, items: list[CategoryItem]) -> None:
        """Mengisi daftar kategori pada combo filter termasuk yang nonaktif.

        Args:
            items: Daftar objek CategoryItem dari backend.
        """
        self._categories = items
        current_data = self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        try:
            self.category_combo.clear()
            self.category_combo.addItem("Semua Kategori", None)
            for item in items:
                label = item["name"]
                if not item["is_active"]:
                    label += " (Nonaktif)"
                self.category_combo.addItem(label, item["id"])
            if current_data is not None:
                idx = self.category_combo.findData(current_data)
                if idx >= 0:
                    self.category_combo.setCurrentIndex(idx)
        finally:
            self.category_combo.blockSignals(False)

    def get_filter(self) -> ExpenseFilter:
        """Mengambil parameter filter saat ini dalam bentuk ExpenseFilter.

        Returns:
            Objek ExpenseFilter dengan nilai kontrol filter sekarang.
        """
        category_data = self.category_combo.currentData()
        category_id = category_data if category_data is not None else None

        activity_data = self.activity_combo.currentData()
        activity_type = activity_data if activity_data is not None else None

        status_data = self.status_combo.currentData()
        is_void: int | None
        if status_data is None:
            is_void = None
        else:
            is_void = int(status_data)

        return ExpenseFilter(
            date_from=self.date_from_edit.date().toString("yyyy-MM-dd"),
            date_to=self.date_to_edit.date().toString("yyyy-MM-dd"),
            category_id=category_id,
            activity_type=activity_type,
            is_void=is_void,
            keyword=self.search_input.text().strip(),
        )

    def set_busy(self, is_busy: bool) -> None:
        """Mengaktifkan atau menonaktifkan kontrol filter selama proses backend.

        Args:
            is_busy: True untuk menonaktifkan input, False untuk mengaktifkan.
        """
        self.date_from_edit.setEnabled(not is_busy)
        self.date_to_edit.setEnabled(not is_busy)
        self.category_combo.setEnabled(not is_busy)
        self.activity_combo.setEnabled(not is_busy)
        self.status_combo.setEnabled(not is_busy)
        self.search_input.setEnabled(not is_busy)


class VoidTransactionDialog(QDialog):
    """Dialog konfirmasi pembatalan transaksi dengan input alasan wajib.

    Signals:
        void_confirmed: Dipancarkan saat konfirmasi dibatalkan, membawa (id, alasan).
    """

    void_confirmed = Signal(int, str)

    def __init__(
        self,
        transaction: ExpenseRow,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi dialog pembatalan dengan ringkasan transaksi.

        Args:
            transaction: Data baris transaksi yang akan dibatalkan.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("VoidTransactionDialog")
        self.setWindowTitle("Batalkan Transaksi")
        self.setMinimumWidth(420)
        self._transaction = transaction

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._populate_summary()

    def _setup_ui(self) -> None:
        """Menyusun judul, ringkasan transaksi, input alasan, dan tombol."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        title_label = QLabel("Batalkan Transaksi", self)
        title_label.setObjectName("DialogTitle")
        layout.addWidget(title_label)

        info_frame = QFrame(self)
        info_frame.setObjectName("DialogInfoFrame")
        info_layout = QGridLayout(info_frame)
        info_layout.setContentsMargins(12, 10, 12, 10)
        info_layout.setHorizontalSpacing(10)
        info_layout.setVerticalSpacing(4)

        fields = [
            ("Tanggal", self._transaction["transaction_date"]),
            ("Kategori", self._transaction["category_name"]),
            ("Jenis", self._transaction["activity_type"]),
            ("Nominal", format_rupiah(self._transaction["amount"])),
            ("Keterangan", self._transaction["description"] or "-"),
            (
                "Referensi",
                self._transaction["reference_number"] or "-",
            ),
            ("Metode", self._transaction["payment_method"]),
            ("Pencatat", self._transaction["created_by"]),
        ]

        for row_idx, (label_text, value_text) in enumerate(fields):
            label = QLabel(label_text, info_frame)
            label.setObjectName("DialogFieldLabel")
            value = QLabel(value_text, info_frame)
            value.setObjectName("DialogFieldValue")
            value.setWordWrap(True)
            info_layout.addWidget(label, row_idx, 0)
            info_layout.addWidget(value, row_idx, 1)

        info_layout.setColumnStretch(1, 1)
        layout.addWidget(info_frame)

        reason_label = QLabel("Alasan Pembatalan *", self)
        reason_label.setObjectName("FieldLabel")
        self.reason_input = QPlainTextEdit(self)
        self.reason_input.setObjectName("VoidReasonInput")
        self.reason_input.setPlaceholderText("Masukkan alasan pembatalan transaksi...")
        self.reason_input.setFixedHeight(70)
        attach_tooltip(
            self.reason_input,
            "Alasan pembatalan wajib diisi sebelum transaksi dibatalkan",
            position=TooltipPosition.RIGHT,
        )
        layout.addWidget(reason_label)
        layout.addWidget(self.reason_input)

        self.error_reason = QLabel(self)
        self.error_reason.setObjectName("FieldError")
        self.error_reason.setVisible(False)
        layout.addWidget(self.error_reason)

        button_box = QDialogButtonBox(self)
        button_box.setObjectName("VoidButtonBox")
        self.void_btn = button_box.addButton(
            "Batalkan Transaksi", QDialogButtonBox.ButtonRole.ActionRole
        )
        self.void_btn.setObjectName("VoidButton")
        self.void_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.void_btn.setIcon(build_svg_icon(SVG_DELETE, "#FFFFFF", 14))
        self.void_btn.setIconSize(QSize(14, 14))

        cancel_btn = button_box.addButton(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setObjectName("VoidCancelButton")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        layout.addWidget(button_box)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk dialog pembatalan."""
        self.setStyleSheet(
            INPUT_QSS
            + """
            QDialog#VoidTransactionDialog {
                background-color: #161830;
            }
            QLabel#DialogTitle {
                color: #FFFFFF;
                font-size: 17px;
                font-weight: 800;
                padding: 10px 14px;
                border-radius: 12px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #BE123C, stop:1 #7E22CE);
            }
            QFrame#DialogInfoFrame {
                background-color: #0F1123;
                border: 1px solid #2D325A;
                border-radius: 12px;
            }
            QLabel#DialogFieldLabel {
                color: #9AA3C7;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#DialogFieldValue {
                color: #EEF0FF;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#FieldLabel {
                color: #B4BBE0;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#FieldError {
                color: #FF7A93;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QPushButton#VoidButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #E11D48, stop:1 #C026D3);
                color: #FFFFFF;
                border: 2px solid transparent;
                border-radius: 10px;
                padding: 7px 18px;
                font-size: 13px;
                font-weight: 700;
                min-width: 120px;
            }
            QPushButton#VoidButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FB4D6D, stop:1 #D946EF);
            }
            QPushButton#VoidButton:focus { border-color: #FECDD3; }
            QPushButton#VoidButton:pressed { background: #9F1239; }
            QPushButton#VoidCancelButton {
                background-color: #23264A;
                color: #D8DCF8;
                border: 1px solid #414780;
                border-radius: 10px;
                padding: 8px 14px;
                font-size: 13px;
                font-weight: 600;
                min-width: 80px;
            }
            QPushButton#VoidCancelButton:hover,
            QPushButton#VoidCancelButton:focus {
                border-color: #22D3EE;
                color: #FFFFFF;
            }
            """
        )

    def _connect_signals(self) -> None:
        """Menghubungkan event tombol aksi dialog."""
        self.void_btn.clicked.connect(self._on_void_clicked)

    def _populate_summary(self) -> None:
        """Mengisi ringkasan transaksi pada frame informasi dialog."""
        pass

    def _on_void_clicked(self) -> None:
        """Memvalidasi alasan dan memancarkan sinyal void_confirmed jika valid."""
        reason = self.reason_input.toPlainText().strip()
        if not reason:
            self.error_reason.setText("Alasan pembatalan harus diisi.")
            self.error_reason.setVisible(True)
            self.reason_input.setFocus()
            return
        self.error_reason.setVisible(False)
        self.void_confirmed.emit(self._transaction["id"], reason)
        self.accept()


class PengeluaranPage(QWidget):
    """Halaman utama Pengeluaran Kas untuk pencatatan dan riwayat pengeluaran.

    Komponen dirancang terpisah dari logika basis data. Komunikasi dengan
    backend dilakukan melalui sinyal Qt dan metode publik terstruktur.

    Signals:
        refresh_requested: Dipancarkan saat tombol Muat Ulang atau F5 ditekan.
        filter_changed: Dipancarkan saat parameter filter berubah.
        save_requested: Dipancarkan saat data pengeluaran baru disimpan.
        void_requested: Dipancarkan saat transaksi aktif dibatalkan.
    """

    refresh_requested = Signal()
    filter_changed = Signal(object)
    save_requested = Signal(object)
    void_requested = Signal(int, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi halaman Pengeluaran Kas dan seluruh komponen anak.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("PengeluaranPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._is_busy: bool = False

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._setup_shortcuts()

    def _setup_ui(self) -> None:
        """Menyusun header, kartu ringkasan, splitter form dan riwayat."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(18, 14, 18, 14)
        root_layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        self.title_label = QLabel("Pengeluaran Kas", self)
        self.title_label.setObjectName("PageTitle")

        self.refresh_btn = QPushButton("Muat Ulang", self)
        self.refresh_btn.setObjectName("RefreshButton")
        self.refresh_btn.setFixedHeight(36)
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setIcon(build_svg_icon(SVG_REFRESH, "#FFFFFF", 14))
        self.refresh_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.refresh_btn,
            "Muat ulang data pengeluaran (F5)",
            position=TooltipPosition.TOP,
        )

        badge = _icon_label(SVG_WALLET, "#FFFFFF", 24, self)
        badge.setFixedSize(44, 44)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {C_CYAN}, stop:0.5 {C_VIOLET}, stop:1 {C_PINK});"
            "border-radius: 13px;"
        )

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(self.title_label)
        subtitle = QLabel("Biaya kas di luar pembelian barang", self)
        subtitle.setObjectName("PageSubtitle")
        title_box.addWidget(subtitle)

        header_layout.addWidget(badge)
        header_layout.addLayout(title_box)
        header_layout.addStretch(1)
        header_layout.addWidget(self.refresh_btn)
        root_layout.addLayout(header_layout)

        self.summary_cards = ExpenseSummaryCards(self)
        root_layout.addWidget(self.summary_cards)

        self.splitter = QSplitter(self)
        self.splitter.setObjectName("MainSplitter")
        self.splitter.setChildrenCollapsible(False)

        self.form = ExpenseFormWidget(self)
        self.splitter.addWidget(self.form)

        self.right_panel = QWidget(self)
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        self.filter_widget = ExpenseFilterWidget(self)
        right_layout.addWidget(self.filter_widget)

        history_header = QHBoxLayout()
        history_header.setContentsMargins(2, 0, 0, 0)
        history_title = QLabel("Riwayat Pengeluaran", self.right_panel)
        history_title.setObjectName("SectionTitle")
        history_header.addWidget(history_title)
        history_header.addStretch(1)
        self.void_btn = QPushButton("Batalkan Transaksi", self)
        self.void_btn.setObjectName("VoidButton")
        self.void_btn.setFixedHeight(34)
        self.void_btn.setEnabled(False)
        self.void_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.void_btn.setIcon(build_svg_icon(SVG_DELETE, "#FF8FA3", 14))
        self.void_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.void_btn,
            "Batalkan transaksi aktif yang dipilih (butuh alasan)",
            position=TooltipPosition.TOP,
        )
        history_header.addWidget(self.void_btn)
        right_layout.addLayout(history_header)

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
        self.table_view.setItemDelegate(ExpenseItemDelegate(self.table_view))
        self.table_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        self.table_model = ExpenseTableModel(self.table_view)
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

        empty_title = QLabel("Belum Ada Data Pengeluaran", self.empty_widget)
        empty_title.setObjectName("EmptyTitle")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        empty_subtitle = QLabel(
            "Mulai mencatat pengeluaran kas melalui form di sebelah kiri.",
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
        self.setStyleSheet(
            """
            QWidget#PengeluaranPage {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #17123A, stop:0.45 #0E1022, stop:1 #0B1A2C);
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
            QPushButton#RefreshButton {
                background-color: rgba(34, 211, 238, 0.1);
                color: #CFFAFE;
                border: 1px solid rgba(34, 211, 238, 0.55);
                border-radius: 10px;
                padding: 0px 16px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#RefreshButton:hover,
            QPushButton#RefreshButton:focus {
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
            QTableView#HistoryTable QHeaderView {
                background: transparent;
            }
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
            + INPUT_QSS[INPUT_QSS.index("QScrollBar:vertical") :]
        )

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal komponen anak dengan slot halaman."""
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)

        self.form.save_requested.connect(self._on_form_save_requested)
        self.form.clear_requested.connect(self.form.clear_form)

        self.filter_widget.filter_changed.connect(self._on_filter_changed)

        self.table_view.selectionModel().selectionChanged.connect(
            self._on_selection_changed
        )
        self.table_view.horizontalHeader().sectionClicked.connect(
            self._on_header_clicked
        )

        self.void_btn.clicked.connect(self._on_void_clicked)

    def _setup_shortcuts(self) -> None:
        """Mengatur pintasan keyboard: Ctrl+S simpan, F5 muat ulang."""
        self._save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self._save_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self._save_shortcut.activated.connect(self._on_shortcut_save)

        self._refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        self._refresh_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self._refresh_shortcut.activated.connect(self.refresh_requested.emit)

    def _on_form_save_requested(self, data: ExpenseInput) -> None:
        """Menangani permintaan simpan dari form dengan set_busy sebelum emit.

        Args:
            data: Data input pengeluaran dari form.
        """
        self.set_busy(True)
        self.save_requested.emit(data)

    def _on_filter_changed(self, filter_data: ExpenseFilter) -> None:
        """Menangani perubahan filter dan memancarkan ke backend.

        Args:
            filter_data: Objek ExpenseFilter dari widget filter.
        """
        self.filter_changed.emit(filter_data)

    def _on_selection_changed(self) -> None:
        """Mengaktifkan atau menonaktifkan tombol batalkan berdasarkan pilihan."""
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            self.void_btn.setEnabled(False)
            return

        row = indexes[0].row()
        record = self.table_model.get_row(row)
        if record is None or record["is_void"] == 1:
            self.void_btn.setEnabled(False)
        else:
            self.void_btn.setEnabled(True)

    def _on_header_clicked(self, column: int) -> None:
        """Mengatur pengurutan tabel saat header kolom diklik.

        Args:
            column: Indeks kolom header yang diklik.
        """
        current_order = self.table_model._sort_order
        if self.table_model._sort_column == column:
            new_order = (
                Qt.SortOrder.DescendingOrder
                if current_order == Qt.SortOrder.AscendingOrder
                else Qt.SortOrder.AscendingOrder
            )
        else:
            new_order = Qt.SortOrder.AscendingOrder
        self.table_model.sort(column, new_order)

    def _on_void_clicked(self) -> None:
        """Membuka dialog pembatalan untuk transaksi aktif yang dipilih."""
        indexes = self.table_view.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        record = self.table_model.get_row(row)
        if record is None or record["is_void"] == 1:
            return

        dialog = VoidTransactionDialog(record, self)
        dialog.void_confirmed.connect(self._on_void_confirmed)
        dialog.exec()

    def _on_void_confirmed(self, transaction_id: int, reason: str) -> None:
        """Menangani konfirmasi pembatalan dengan set_busy sebelum emit.

        Args:
            transaction_id: ID transaksi yang akan dibatalkan.
            reason: Alasan pembatalan dari pengguna.
        """
        self.set_busy(True)
        self.void_requested.emit(transaction_id, reason)

    def _on_shortcut_save(self) -> None:
        """Menangani pintasan Ctrl+S untuk menyimpan data form."""
        self.form.save_btn.click()

    def request_initial_data(self) -> None:
        """Meminta data awal dari backend melalui sinyal refresh_requested."""
        self.refresh_requested.emit()

    def set_categories(self, items: list[CategoryItem]) -> None:
        """Mengisi daftar kategori pada form dan filter.

        Form hanya menampilkan kategori aktif, filter menampilkan semua
        termasuk yang nonaktif.

        Args:
            items: Daftar objek CategoryItem dari backend.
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

    def set_expenses(self, rows: list[ExpenseRow]) -> None:
        """Mengisi data riwayat pada tabel dan memperbarui state tampilan.

        Args:
            rows: Daftar objek ExpenseRow dari backend.
        """
        self.table_model.set_rows(rows)
        self._update_empty_state()

    def set_summary(self, summary: ExpenseSummary) -> None:
        """Memperbarui nilai kartu ringkasan statistik.

        Args:
            summary: Objek ExpenseSummary dari backend.
        """
        self.summary_cards.set_values(summary)

    def get_filter(self) -> ExpenseFilter:
        """Mengambil parameter filter saat ini dari widget filter.

        Returns:
            Objek ExpenseFilter dengan nilai kontrol filter sekarang.
        """
        return self.filter_widget.get_filter()

    def get_form_data(self) -> ExpenseInput:
        """Mengambil data input form dalam bentuk ExpenseInput.

        Returns:
            Objek ExpenseInput dengan nilai saat ini dari semua field.
        """
        return self.form.get_form_data()

    def set_field_errors(self, errors: dict[str, str]) -> None:
        """Menampilkan pesan validasi error pada field yang terkait.

        Args:
            errors: Peta nama field ke pesan error dari backend.
        """
        self.form.set_field_errors(errors)

    def clear_form(self) -> None:
        """Mengosongkan seluruh isian form ke kondisi awal."""
        self.form.clear_form()

    def set_busy(self, is_busy: bool) -> None:
        """Mengaktifkan atau menonaktifkan kontrol selama proses backend.

        Dipanggil sebelum emit sinyal untuk mencegah pengiriman ganda,
        dan oleh backend setelah proses selesai.

        Args:
            is_busy: True untuk menonaktifkan input, False untuk mengaktifkan.
        """
        self._is_busy = is_busy
        self.form.set_busy(is_busy)
        self.filter_widget.set_busy(is_busy)
        self.refresh_btn.setEnabled(not is_busy)
        if not is_busy:
            indexes = self.table_view.selectionModel().selectedRows()
            if indexes:
                row = indexes[0].row()
                record = self.table_model.get_row(row)
                self.void_btn.setEnabled(record is not None and record["is_void"] == 0)
            else:
                self.void_btn.setEnabled(False)
        else:
            self.void_btn.setEnabled(False)

    def show_success(self, message: str) -> None:
        """Menampilkan pesan sukses sementara pada area status halaman.

        Args:
            message: Teks pesan sukses yang akan ditampilkan.
        """
        self.status_label.setText(f"Berhasil: {message}")
        self.status_label.setStyleSheet(
            "QLabel#StatusLabel { color: #34D399; font-size: 12px; "
            "font-weight: 600; padding: 8px 12px; border-radius: 10px; "
            "background-color: rgba(52, 211, 153, 0.12); "
            "border: 1px solid rgba(52, 211, 153, 0.5); }"
        )
        self.status_label.setVisible(True)

    def show_error(self, message: str) -> None:
        """Menampilkan pesan error sementara pada area status halaman.

        Args:
            message: Teks pesan error yang akan ditampilkan.
        """
        self.status_label.setText(f"Error: {message}")
        self.status_label.setStyleSheet(
            "QLabel#StatusLabel { color: #F87171; font-size: 12px; "
            "font-weight: 600; padding: 8px 12px; border-radius: 10px; "
            "background-color: rgba(248, 113, 113, 0.12); "
            "border: 1px solid rgba(248, 113, 113, 0.5); }"
        )
        self.status_label.setVisible(True)

    def _update_empty_state(self) -> None:
        """Menampilkan tabel atau state kosong berdasarkan keberadaan data."""
        has_data = self.table_model.rowCount() > 0
        self.stack.setCurrentIndex(0 if has_data else 1)


class PengeluaranWindow(FramelessMainWindow):
    """Jendela frameless mandiri yang membungkus PengeluaranPage.

    Mengintegrasikan CustomTitleBar dari customwindowtitlebar.py dengan
    halaman Pengeluaran Kas.

    Attributes:
        page: Instance PengeluaranPage sebagai konten utama jendela.
    """

    def __init__(
        self,
        icon_config: TitleBarIconConfig | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi PengeluaranWindow beserta halaman Pengeluaran Kas.

        Args:
            icon_config: Konfigurasi ikon custom title bar. Jika None, akan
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
            page_title="Pengeluaran Kas",
            parent=parent,
        )
        self.page = PengeluaranPage(self)
        self.set_content_widget(self.page)
