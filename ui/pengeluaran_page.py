"""Modul antarmuka pengguna (UI) halaman Pengeluaran Kas berbasis PySide6.

Halaman ini digunakan untuk pencatatan pengeluaran kas selain pembelian barang,
seperti gaji, listrik, sewa, transportasi, perlengkapan toko, prive, dan
pembayaran pinjaman. Semua komunikasi dengan backend dilakukan melalui sinyal
Qt dan metode publik, tanpa akses langsung ke basis data atau logika bisnis.
"""

from __future__ import annotations

from typing import TypedDict

from PySide6.QtCore import (
    QAbstractTableModel,
    QDate,
    QDateTime,
    QModelIndex,
    QPersistentModelIndex,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeySequence,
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
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTableView,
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
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<polyline points='23 4 23 10 17 10'/>"
    "<path d='M20.49 15a9 9 0 1 1-2.12-9.36L23 10'/>"
    "</svg>"
)

SVG_SAVE = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2.4' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z'/>"
    "<polyline points='17 21 17 13 7 13 7 21'/>"
    "<polyline points='7 3 7 8 15 8'/>"
    "</svg>"
)

SVG_CLEAR = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<line x1='3' y1='3' x2='21' y2='21'/>"
    "<line x1='21' y1='3' x2='3' y2='21'/>"
    "</svg>"
)

SVG_DELETE = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<polyline points='3 6 5 6 21 6'/>"
    "<path d='M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6'/>"
    "<path d='M10 11v6'/>"
    "<path d='M14 11v6'/>"
    "<path d='M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2'/>"
    "</svg>"
)

SVG_SEARCH = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='11' cy='11' r='7'/>"
    "<line x1='20' y1='20' x2='16.65' y2='16.65'/>"
    "</svg>"
)

SVG_CATEGORY = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z'/>"
    "<line x1='7' y1='7' x2='7.01' y2='7'/>"
    "</svg>"
)

SVG_CLOCK = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='10'/>"
    "<polyline points='12 6 12 12 16 14'/>"
    "</svg>"
)

SVG_METHOD = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<rect x='2' y='5' width='20' height='14' rx='2'/>"
    "<path d='M16 12h4'/>"
    "</svg>"
)

SVG_REF = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M14 5L14 15L7 10'/>"
    "<path d='M10 5L10 15L17 10'/>"
    "</svg>"
)

SVG_DESC = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<polyline points='16 18 22 12 16 6'/>"
    "<polyline points='8 6 2 12 8 18'/>"
    "</svg>"
)

SVG_USER = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2'/>"
    "<circle cx='12' cy='7' r='4'/>"
    "</svg>"
)

SVG_INFO = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='10'/>"
    "<line x1='12' y1='16' x2='12' y2='12'/>"
    "<line x1='12' y1='8' x2='12.01' y2='8'/>"
    "</svg>"
)

SVG_EMPTY = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<rect x='3' y='3' width='18' height='18' rx='2' ry='2'/>"
    "<line x1='3' y1='9' x2='21' y2='9'/>"
    "<line x1='9' y1='21' x2='9' y2='9'/>"
    "</svg>"
)

SVG_WALLET = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<rect x='2' y='5' width='20' height='14' rx='2'/>"
    "<path d='M16 12h4'/>"
    "</svg>"
)

SVG_ALERT = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M10 29h4l-2 3-5-9-11 1-9-12 2-3 11-2v50'/>"
    "<line x1='12' y1='19' x2='12' y2='23'/>"
    "<line x1='12' y1='7' x2='12.01' y2='7'/>"
    "</svg>"
)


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
        self.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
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
                return int(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
            return int(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            )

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

    def flags(
        self, index: QModelIndex | QPersistentModelIndex
    ) -> Qt.ItemFlag:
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
    ) -> None:
        """Menginisialisasi kartu ringkasan dengan judul dan ikon SVG.

        Args:
            title: Judul kartu yang ditampilkan.
            icon_svg: Markup SVG ikon kartu.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("ExpenseSummaryCard")
        self.setFixedHeight(96)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self._title_label = QLabel(title, self)
        self._title_label.setObjectName("SummaryTitle")

        self._icon_label = QLabel(self)
        self._icon_label.setObjectName("SummaryIcon")
        self._icon_label.setFixedSize(28, 28)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setPixmap(
            build_svg_icon(icon_svg, "#93C5FD", 15).pixmap(15, 15)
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
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(4)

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
        """Menerapkan gaya QSS untuk kartu ringkasan."""
        self.setStyleSheet(
            """
            QFrame#ExpenseSummaryCard {
                background-color: #1E1E2E;
                border: 1px solid #313244;
                border-radius: 10px;
            }
            QLabel#SummaryTitle {
                color: #9399B2;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.3px;
                background: transparent;
            }
            QLabel#SummaryValue {
                color: #FFFFFF;
                font-size: 20px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#SummaryIcon {
                background-color: rgba(147, 197, 253, 0.15);
                border: 1px solid rgba(147, 197, 253, 0.3);
                border-radius: 8px;
                background: transparent;
            }
            """
        )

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
            "Total Pengeluaran", SVG_WALLET, self
        )
        self.card_operational = ExpenseSummaryCard(
            "Operasional", SVG_CATEGORY, self
        )
        self.card_non_operational = ExpenseSummaryCard(
            "Non-Operasional", SVG_CATEGORY, self
        )
        self.card_count = ExpenseSummaryCard(
            "Jumlah Transaksi", SVG_USER, self
        )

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
        self.card_non_operational.set_value(
            format_rupiah(summary["non_operational"])
        )
        self.card_count.set_value(str(summary["count"]))

    def reset_all(self) -> None:
        """Mengembalikan semua kartu ke kondisi tampilan bawaan."""
        self.card_total.reset_display()
        self.card_operational.reset_display()
        self.card_non_operational.reset_display()
        self.card_count.reset_display()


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
        """Menyusun kontrol form secara vertikal dengan label dan pesan error."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        form_frame = QFrame(self)
        form_frame.setObjectName("ExpenseFormFrame")
        grid = QGridLayout(form_frame)
        grid.setContentsMargins(16, 16, 16, 16)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)

        date_label = QLabel("Tanggal dan Jam", form_frame)
        date_label.setObjectName("FieldLabel")
        self.date_edit = QDateTimeEdit(QDateTime.currentDateTime(), form_frame)
        self.date_edit.setObjectName("DateInput")
        self.date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setFixedHeight(36)
        attach_tooltip(
            self.date_edit,
            "Tanggal dan waktu pengeluaran kas",
            position=TooltipPosition.RIGHT,
        )
        grid.addWidget(date_label, 0, 0)
        grid.addWidget(self.date_edit, 0, 1)

        cat_label = QLabel("Kategori", form_frame)
        cat_label.setObjectName("FieldLabel")
        self.category_combo = QComboBox(form_frame)
        self.category_combo.setObjectName("CategoryCombo")
        self.category_combo.setFixedHeight(36)
        self.category_combo.addItem("Pilih kategori", None)
        attach_tooltip(
            self.category_combo,
            "Pilih kategori pengeluaran yang aktif",
            position=TooltipPosition.RIGHT,
        )
        grid.addWidget(cat_label, 1, 0)
        grid.addWidget(self.category_combo, 1, 1)

        self.activity_label = QLabel("-", form_frame)
        self.activity_label.setObjectName("ActivityLabel")
        self.activity_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        grid.addWidget(self.activity_label, 2, 1)

        self.error_category = QLabel(form_frame)
        self.error_category.setObjectName("FieldError")
        self.error_category.setVisible(False)
        grid.addWidget(self.error_category, 3, 1)

        nominal_label = QLabel("Nominal", form_frame)
        nominal_label.setObjectName("FieldLabel")
        self.nominal_input = NominalInput(form_frame)
        self.nominal_input.setObjectName("NominalInput")
        self.nominal_input.setFixedHeight(36)
        attach_tooltip(
            self.nominal_input,
            "Nominal pengeluaran dalam Rupiah, bilangan bulat lebih dari 0",
            position=TooltipPosition.RIGHT,
        )
        grid.addWidget(nominal_label, 4, 0)
        grid.addWidget(self.nominal_input, 4, 1)

        self.error_nominal = QLabel(form_frame)
        self.error_nominal.setObjectName("FieldError")
        self.error_nominal.setVisible(False)
        grid.addWidget(self.error_nominal, 5, 1)

        method_label = QLabel("Metode Pembayaran", form_frame)
        method_label.setObjectName("FieldLabel")
        self.method_combo = QComboBox(form_frame)
        self.method_combo.setObjectName("MethodCombo")
        self.method_combo.setFixedHeight(36)
        self.method_combo.addItem("Tunai")
        attach_tooltip(
            self.method_combo,
            "Metode pembayaran pengeluaran",
            position=TooltipPosition.RIGHT,
        )
        grid.addWidget(method_label, 6, 0)
        grid.addWidget(self.method_combo, 6, 1)

        ref_label = QLabel("Nomor Referensi", form_frame)
        ref_label.setObjectName("FieldLabel")
        self.ref_input = QLineEdit(form_frame)
        self.ref_input.setObjectName("RefInput")
        self.ref_input.setPlaceholderText("Opsional, misalnya nomor transfer")
        self.ref_input.setFixedHeight(36)
        attach_tooltip(
            self.ref_input,
            "Nomor referensi transaksi, kosongkan jika tidak ada",
            position=TooltipPosition.RIGHT,
        )
        grid.addWidget(ref_label, 7, 0)
        grid.addWidget(self.ref_input, 7, 1)

        desc_label = QLabel("Keterangan", form_frame)
        desc_label.setObjectName("FieldLabel")
        self.desc_input = QPlainTextEdit(form_frame)
        self.desc_input.setObjectName("DescInput")
        self.desc_input.setPlaceholderText("Keterangan pengeluaran...")
        self.desc_input.setFixedHeight(70)
        attach_tooltip(
            self.desc_input,
            "Keterangan detail pengeluaran kas",
            position=TooltipPosition.RIGHT,
        )
        grid.addWidget(desc_label, 8, 0, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(self.desc_input, 8, 1)

        self.error_desc = QLabel(form_frame)
        self.error_desc.setObjectName("FieldError")
        self.error_desc.setVisible(False)
        grid.addWidget(self.error_desc, 9, 1)

        created_label = QLabel("Dicatat Oleh", form_frame)
        created_label.setObjectName("FieldLabel")
        self.created_by_label = QLabel(self._created_by, form_frame)
        self.created_by_label.setObjectName("CreatedByLabel")
        self.created_by_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        grid.addWidget(created_label, 10, 0)
        grid.addWidget(self.created_by_label, 10, 1)

        self.error_general = QLabel(form_frame)
        self.error_general.setObjectName("FormError")
        self.error_general.setVisible(False)
        self.error_general.setWordWrap(True)
        grid.addWidget(self.error_general, 11, 1)

        grid.setColumnStretch(1, 1)
        layout.addWidget(form_frame)

        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 0, 0, 0)
        button_row.setSpacing(10)

        self.save_btn = QPushButton("Simpan Pengeluaran", self)
        self.save_btn.setObjectName("SaveButton")
        self.save_btn.setFixedHeight(38)
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setIcon(build_svg_icon(SVG_SAVE, "#FFFFFF", 16))
        self.save_btn.setIconSize(QSize(16, 16))
        attach_tooltip(
            self.save_btn,
            "Simpan pencatatan pengeluaran kas (Ctrl+S)",
            position=TooltipPosition.TOP,
        )

        self.clear_btn = QPushButton("Bersihkan", self)
        self.clear_btn.setObjectName("ClearButton")
        self.clear_btn.setFixedHeight(38)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setIcon(build_svg_icon(SVG_CLEAR, "#FFFFFF", 16))
        self.clear_btn.setIconSize(QSize(16, 16))
        attach_tooltip(
            self.clear_btn,
            "Bersihkan seluruh isian form",
            position=TooltipPosition.TOP,
        )

        button_row.addWidget(self.save_btn)
        button_row.addWidget(self.clear_btn)
        button_row.addStretch(1)

        layout.addLayout(button_row)
        layout.addStretch(1)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk seluruh kontrol form."""
        self.setStyleSheet(
            """
            QFrame#ExpenseFormFrame {
                background-color: #1E1E2E;
                border: 1px solid #313244;
                border-radius: 10px;
            }
            QLabel#FieldLabel {
                color: #9399B2;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.3px;
                background: transparent;
            }
            QLabel#ActivityLabel {
                color: #60A5FA;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#CreatedByLabel {
                color: #CBD5E1;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#FieldError {
                color: #F87171;
                font-size: 10px;
                font-weight: 500;
                background: transparent;
                padding-left: 2px;
            }
            QLabel#FormError {
                color: #F87171;
                font-size: 11px;
                font-weight: 500;
                background: transparent;
                padding-left: 2px;
            }
            QComboBox#CategoryCombo, QComboBox#MethodCombo,
            QDateTimeEdit#DateInput, QLineEdit#RefInput,
            NominalInput#NominalInput {
                background-color: #181825;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 0px 12px;
                font-size: 13px;
            }
            QComboBox#CategoryCombo:focus, QComboBox#MethodCombo:focus,
            QDateTimeEdit#DateInput:focus, QLineEdit#RefInput:focus,
            NominalInput#NominalInput:focus {
                border-color: #60A5FA;
            }
            QComboBox::drop-down {
                border: none;
                width: 26px;
            }
            QComboBox QAbstractItemView {
                background-color: #1E1E2E;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 6px;
                selection-background-color: #2563EB;
                selection-color: #FFFFFF;
                outline: none;
                padding: 4px;
            }
            QPlainTextEdit#DescInput {
                background-color: #181825;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
            }
            QPlainTextEdit#DescInput:focus {
                border-color: #60A5FA;
            }
            QPushButton#SaveButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #3B82F6,
                    stop: 1 #2563EB
                );
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 0px 18px;
                font-size: 13px;
                font-weight: 700;
            }
            QPushButton#SaveButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #60A5FA,
                    stop: 1 #3B82F6
                );
            }
            QPushButton#SaveButton:pressed {
                background-color: #1D4ED8;
            }
            QPushButton#SaveButton:disabled {
                background-color: #475569;
                color: #94A3B8;
            }
            QPushButton#ClearButton {
                background-color: #25273B;
                color: #CBD5E1;
                border: 1px solid #3E4360;
                border-radius: 8px;
                padding: 0px 14px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton#ClearButton:hover {
                background-color: #32354E;
                border-color: #60A5FA;
                color: #FFFFFF;
            }
            QPushButton#ClearButton:pressed {
                background-color: #1E2030;
            }
            QPushButton#ClearButton:disabled {
                background-color: #313244;
                color: #64748B;
                border-color: #3E4360;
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
            self.category_combo.setItemData(
                0, "-", Qt.ItemDataRole.UserRole + 1
            )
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
            transaction_date=self.date_edit.dateTime().toString(
                "yyyy-MM-dd HH:mm:ss"
            ),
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
        """Menyusun kontrol filter dalam grid tanpa panel kalender mengambang."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        filter_frame = QFrame(self)
        filter_frame.setObjectName("ExpenseFilterFrame")
        grid = QGridLayout(filter_frame)
        grid.setContentsMargins(16, 12, 16, 12)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)

        date_from_label = QLabel("Tanggal Awal", filter_frame)
        date_from_label.setObjectName("FieldLabel")
        self.date_from_edit = QDateEdit(filter_frame)
        self.date_from_edit.setObjectName("DateFromInput")
        self.date_from_edit.setCalendarPopup(True)
        self.date_from_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_from_edit.setFixedHeight(32)

        date_to_label = QLabel("Tanggal Akhir", filter_frame)
        date_to_label.setObjectName("FieldLabel")
        self.date_to_edit = QDateEdit(filter_frame)
        self.date_to_edit.setObjectName("DateToInput")
        self.date_to_edit.setCalendarPopup(True)
        self.date_to_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_to_edit.setFixedHeight(32)

        grid.addWidget(date_from_label, 0, 0)
        grid.addWidget(self.date_from_edit, 0, 1)
        grid.addWidget(date_to_label, 0, 2)
        grid.addWidget(self.date_to_edit, 0, 3)

        cat_label = QLabel("Kategori", filter_frame)
        cat_label.setObjectName("FieldLabel")
        self.category_combo = QComboBox(filter_frame)
        self.category_combo.setObjectName("FilterCategoryCombo")
        self.category_combo.setFixedHeight(32)
        self.category_combo.addItem("Semua Kategori", None)

        type_label = QLabel("Jenis Aktivitas", filter_frame)
        type_label.setObjectName("FieldLabel")
        self.activity_combo = QComboBox(filter_frame)
        self.activity_combo.setObjectName("FilterActivityCombo")
        self.activity_combo.setFixedHeight(32)
        self.activity_combo.addItem("Semua", None)
        self.activity_combo.addItem("Operasional", "OPERATIONAL")
        self.activity_combo.addItem("Non-Operasional", "NON_OPERATIONAL")

        grid.addWidget(cat_label, 1, 0)
        grid.addWidget(self.category_combo, 1, 1)
        grid.addWidget(type_label, 1, 2)
        grid.addWidget(self.activity_combo, 1, 3)

        status_label = QLabel("Status", filter_frame)
        status_label.setObjectName("FieldLabel")
        self.status_combo = QComboBox(filter_frame)
        self.status_combo.setObjectName("FilterStatusCombo")
        self.status_combo.setFixedHeight(32)
        self.status_combo.addItem("Aktif", 0)
        self.status_combo.addItem("Dibatalkan", 1)
        self.status_combo.addItem("Semua", None)

        search_label = QLabel("Pencarian", filter_frame)
        search_label.setObjectName("FieldLabel")
        self.search_input = QLineEdit(filter_frame)
        self.search_input.setObjectName("FilterSearchInput")
        self.search_input.setPlaceholderText(
            "Cari keterangan atau nomor referensi..."
        )
        self.search_input.setFixedHeight(32)
        self.search_input.addAction(
            build_svg_icon(SVG_SEARCH, "#94A3B8", 14),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        grid.addWidget(status_label, 2, 0)
        grid.addWidget(self.status_combo, 2, 1)
        grid.addWidget(search_label, 2, 2)
        grid.addWidget(self.search_input, 2, 3)

        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        layout.addWidget(filter_frame)

        hint_label = QLabel(
            "Pencarian diberlakukan secara otomatis setelah 300 ms jeda mengetik.",
            self,
        )
        hint_label.setObjectName("FilterHint")
        layout.addWidget(hint_label)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk panel filter dan seluruh inputnya."""
        self.setStyleSheet(
            """
            QFrame#ExpenseFilterFrame {
                background-color: #1E1E2E;
                border: 1px solid #313244;
                border-radius: 10px;
            }
            QLabel#FieldLabel {
                color: #9399B2;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.3px;
                background: transparent;
            }
            QLabel#FilterHint {
                color: #64748B;
                font-size: 10px;
                font-style: italic;
                background: transparent;
                padding-left: 2px;
            }
            QDateEdit#DateFromInput, QDateEdit#DateToInput,
            QComboBox#FilterCategoryCombo, QComboBox#FilterActivityCombo,
            QComboBox#FilterStatusCombo, QLineEdit#FilterSearchInput {
                background-color: #181825;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 0px 12px;
                font-size: 13px;
            }
            QDateEdit#DateFromInput:focus, QDateEdit#DateToInput:focus,
            QComboBox#FilterCategoryCombo:focus,
            QComboBox#FilterActivityCombo:focus,
            QComboBox#FilterStatusCombo:focus,
            QLineEdit#FilterSearchInput:focus {
                border-color: #60A5FA;
            }
            QComboBox::drop-down {
                border: none;
                width: 26px;
            }
            QComboBox QAbstractItemView {
                background-color: #1E1E2E;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 6px;
                selection-background-color: #2563EB;
                selection-color: #FFFFFF;
                outline: none;
                padding: 4px;
            }
            QLineEdit#FilterSearchInput {
                padding-left: 36px;
            }
            """
        )

    def _connect_signals(self) -> None:
        """Menghubungkan event perubahan kontrol filter."""
        self.date_from_edit.dateChanged.connect(self._on_date_from_changed)
        self.date_to_edit.dateChanged.connect(self._on_date_to_changed)
        self.category_combo.currentIndexChanged.connect(
            lambda _: self._emit_filter()
        )
        self.activity_combo.currentIndexChanged.connect(
            lambda _: self._emit_filter()
        )
        self.status_combo.currentIndexChanged.connect(
            lambda _: self._emit_filter()
        )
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
        self.reason_input.setPlaceholderText(
            "Masukkan alasan pembatalan transaksi..."
        )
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

        cancel_btn = button_box.addButton(
            QDialogButtonBox.StandardButton.Cancel
        )
        cancel_btn.setObjectName("VoidCancelButton")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        layout.addWidget(button_box)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk dialog pembatalan."""
        self.setStyleSheet(
            """
            QDialog#VoidTransactionDialog {
                background-color: #1E1E2E;
            }
            QLabel#DialogTitle {
                color: #FFFFFF;
                font-size: 16px;
                font-weight: 700;
                background: transparent;
            }
            QFrame#DialogInfoFrame {
                background-color: #181825;
                border: 1px solid #313244;
                border-radius: 8px;
            }
            QLabel#DialogFieldLabel {
                color: #9399B2;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#DialogFieldValue {
                color: #CBD5E1;
                font-size: 12px;
                font-weight: 500;
                background: transparent;
            }
            QLabel#FieldLabel {
                color: #9399B2;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.3px;
                background: transparent;
            }
            QPlainTextEdit#VoidReasonInput {
                background-color: #181825;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
            }
            QPlainTextEdit#VoidReasonInput:focus {
                border-color: #60A5FA;
            }
            QLabel#FieldError {
                color: #F87171;
                font-size: 10px;
                font-weight: 500;
                background: transparent;
                padding-left: 2px;
            }
            QPushButton#VoidButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #EF4444,
                    stop: 1 #DC2626
                );
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 0px 18px;
                font-size: 13px;
                font-weight: 700;
                min-width: 120px;
            }
            QPushButton#VoidButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #F87171,
                    stop: 1 #EF4444
                );
            }
            QPushButton#VoidButton:pressed {
                background-color: #B91C1C;
            }
            QPushButton#VoidCancelButton {
                background-color: #25273B;
                color: #CBD5E1;
                border: 1px solid #3E4360;
                border-radius: 8px;
                padding: 0px 14px;
                font-size: 13px;
                font-weight: 600;
                min-width: 80px;
            }
            QPushButton#VoidCancelButton:hover {
                background-color: #32354E;
                border-color: #60A5FA;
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
        self._is_busy: bool = False

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._setup_shortcuts()

    def _setup_ui(self) -> None:
        """Menyusun header, kartu ringkasan, splitter form dan riwayat."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(16, 12, 16, 12)
        root_layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        self.title_label = QLabel("Pengeluaran Kas", self)
        self.title_label.setObjectName("PageTitle")

        self.refresh_btn = QPushButton("Muat Ulang", self)
        self.refresh_btn.setObjectName("RefreshButton")
        self.refresh_btn.setFixedHeight(32)
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setIcon(build_svg_icon(SVG_REFRESH, "#FFFFFF", 14))
        self.refresh_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.refresh_btn,
            "Muat ulang data pengeluaran (F5)",
            position=TooltipPosition.TOP,
        )

        header_layout.addWidget(self.title_label)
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
        self.table_view.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table_model = ExpenseTableModel(self.table_view)
        self.table_view.setModel(self.table_model)

        self.stack.addWidget(self.table_view)

        self.empty_widget = QWidget(self.stack)
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setContentsMargins(0, 0, 0, 0)
        empty_layout.setSpacing(12)
        empty_layout.addStretch(1)

        empty_icon = QLabel(self.empty_widget)
        empty_icon.setObjectName("EmptyIcon")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon.setPixmap(
            build_svg_icon(SVG_EMPTY, "#64748B", 48).pixmap(48, 48)
        )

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

        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(10)

        self.void_btn = QPushButton("Batalkan Transaksi", self)
        self.void_btn.setObjectName("VoidButton")
        self.void_btn.setFixedHeight(34)
        self.void_btn.setEnabled(False)
        self.void_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.void_btn.setIcon(build_svg_icon(SVG_DELETE, "#FFFFFF", 14))
        self.void_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.void_btn,
            "Batalkan transaksi aktif yang dipilih (butuh alasan)",
            position=TooltipPosition.TOP,
        )

        action_row.addWidget(self.void_btn)
        action_row.addStretch(1)
        root_layout.addLayout(action_row)

        self.status_label = QLabel(self)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setVisible(False)
        root_layout.addWidget(self.status_label)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk halaman dan seluruh komponen anak."""
        self.setStyleSheet(
            """
            QWidget#PengeluaranPage {
                background-color: #131524;
            }
            QLabel#PageTitle {
                color: #FFFFFF;
                font-size: 18px;
                font-weight: 700;
                background: transparent;
            }
            QPushButton#RefreshButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #3B82F6,
                    stop: 1 #2563EB
                );
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 0px 16px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#RefreshButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #60A5FA,
                    stop: 1 #3B82F6
                );
            }
            QPushButton#RefreshButton:disabled {
                background-color: #475569;
                color: #94A3B8;
            }
            QSplitter#MainSplitter {
                background: transparent;
            }
            QSplitter::handle {
                background-color: #313244;
                width: 2px;
            }
            QTableView#HistoryTable {
                background-color: #1E1E2E;
                border: 1px solid #313244;
                border-radius: 8px;
                gridline-color: #2A2A3E;
                font-size: 12px;
                selection-background-color: #23385E;
                selection-color: #FFFFFF;
            }
            QTableView#HistoryTable::item {
                padding: 6px 8px;
                border: none;
            }
            QTableView#HistoryTable::item:selected {
                background-color: #23385E;
            }
            QHeaderView::section {
                background-color: #1B223C;
                color: #CBD5E1;
                font-size: 11px;
                font-weight: 600;
                padding: 6px 8px;
                border: none;
                border-bottom: 1px solid #263052;
            }
            QWidget#HistoryStack {
                background: transparent;
            }
            QLabel#EmptyIcon {
                background: transparent;
            }
            QLabel#EmptyTitle {
                color: #FFFFFF;
                font-size: 15px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#EmptySubtitle {
                color: #94A3B8;
                font-size: 12px;
                background: transparent;
            }
            QPushButton#VoidButton {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #EF4444,
                    stop: 1 #DC2626
                );
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 0px 16px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#VoidButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #F87171,
                    stop: 1 #EF4444
                );
            }
            QPushButton#VoidButton:pressed {
                background-color: #B91C1C;
            }
            QPushButton#VoidButton:disabled {
                background-color: #475569;
                color: #94A3B8;
            }
            QLabel#StatusLabel {
                color: #22D3EE;
                font-size: 12px;
                font-weight: 500;
                background: transparent;
                padding: 6px 0px;
            }
            """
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
                self.void_btn.setEnabled(
                    record is not None and record["is_void"] == 0
                )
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
            "font-weight: 500; background: transparent; padding: 6px 0px; }"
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
            "font-weight: 500; background: transparent; padding: 6px 0px; }"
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
