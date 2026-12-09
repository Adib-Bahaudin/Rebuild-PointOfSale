"""Modul antarmuka pengguna (UI) halaman Pemasukan Kas berbasis PySide6.

Halaman ini murni lapisan tampilan untuk mencatat kas masuk manual di luar
penjualan. Seluruh data masuk melalui metode publik halaman, sedangkan setiap
aksi pengguna keluar melalui sinyal Qt. Modul ini tidak membuka koneksi
database, tidak menjalankan SQL, dan tidak memuat logika bisnis.
"""

from __future__ import annotations

from typing import TypedDict, override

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
from PySide6.QtGui import QColor, QKeySequence, QPalette, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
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

INVALID_INDEX = QModelIndex()

COLOR_CYAN = "#22D3EE"
COLOR_MUTED = "#9AA3C7"

SVG_REFRESH = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M20 11a8 8 0 1 0-2.3 6.3'/>"
    "<path d='M20 5v6h-6'/>"
    "</svg>"
)

SVG_SAVE = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2.2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='9'/>"
    "<path d='M7.5 12.5l3 3 6-6.5'/>"
    "</svg>"
)

SVG_CLEAR = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M14.5 4.5l5 5-9.5 9.5H7l-3.5-3.5a1.5 1.5 0 0 1 0-2z'/>"
    "<path d='M9 9.5l5.5 5.5'/>"
    "<path d='M10 19h10'/>"
    "</svg>"
)

SVG_VOID = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='2' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12'/>"
    "<path d='M4 7h16'/>"
    "<path d='M9 7V4.5h6V7'/>"
    "</svg>"
)

SVG_EMPTY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 96 96' fill='none'>"
    "<circle cx='48' cy='48' r='40' stroke='{color}' stroke-width='3' "
    "stroke-opacity='0.35'/>"
    "<path d='M30 26h36v44l-6-4-6 4-6-4-6 4-6-4-6 4z' stroke='{color}' "
    "stroke-width='3' stroke-linejoin='round'/>"
    "<path d='M38 40h20M38 50h14' stroke='{color}' stroke-width='3' "
    "stroke-linecap='round'/>"
    "</svg>"
)

PAGE_QSS = """
QWidget#PemasukanPage {
    background-color: #12142B;
}
QLabel#PageTitle {
    color: #FFFFFF;
    font-size: 22px;
    font-weight: 800;
}
QLabel#PageSubtitle {
    color: #9AA3C7;
    font-size: 12px;
}
QLabel#SectionTitle {
    color: #FFFFFF;
    font-size: 15px;
    font-weight: 700;
}
QLabel#FieldLabel {
    color: #B4BBE0;
    font-size: 12px;
    font-weight: 600;
}
QLabel#HintLabel {
    color: #9AA3C7;
    font-size: 11px;
}
QLabel#ActivityLabel {
    color: #67E8F9;
    font-size: 11px;
    font-weight: 700;
}
QLabel#ErrorLabel {
    color: #FF7A93;
    font-size: 11px;
    font-weight: 600;
}
QLabel#CreatedByLabel {
    color: #FFFFFF;
    font-size: 12px;
    font-weight: 700;
}
QFrame#PanelFrame {
    background-color: #181A33;
    border: 1px solid #2D325A;
    border-radius: 12px;
}
QFrame#SummaryCard {
    background-color: #181A33;
    border: 1px solid #2D325A;
    border-radius: 12px;
}
QLabel#SummaryTitle {
    color: #C9CEF0;
    font-size: 12px;
    font-weight: 600;
}
QLabel#SummaryValue {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 800;
}
QLineEdit, QComboBox, QDateTimeEdit, QDateEdit, QPlainTextEdit {
    background-color: #0F1123;
    color: #EEF0FF;
    border: 1px solid #2D325A;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 13px;
    selection-background-color: #7C3AED;
    selection-color: #FFFFFF;
}
QPlainTextEdit {
    padding: 8px;
}
QLineEdit:hover, QComboBox:hover, QDateTimeEdit:hover,
QDateEdit:hover, QPlainTextEdit:hover {
    border-color: #4B5394;
}
QLineEdit:focus, QComboBox:focus, QDateTimeEdit:focus,
QDateEdit:focus, QPlainTextEdit:focus {
    border-color: #22D3EE;
}
QLineEdit:disabled, QComboBox:disabled, QDateTimeEdit:disabled,
QDateEdit:disabled, QPlainTextEdit:disabled {
    color: #606789;
    background-color: #14162A;
    border-color: #23264A;
}
QPushButton#PrimaryButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    border-radius: 10px;
    padding: 9px 18px;
    font-size: 13px;
    font-weight: 700;
}
QPushButton#PrimaryButton:hover, QPushButton#PrimaryButton:focus {
    background-color: #1D4ED8;
}
QPushButton#PrimaryButton:disabled {
    background-color: #23264A;
    color: #606789;
    border-color: #2D325A;
}
QPushButton#SecondaryButton {
    background-color: #23264A;
    color: #D8DCF8;
    border: 1px solid #414780;
    border-radius: 10px;
    padding: 9px 16px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#SecondaryButton:hover, QPushButton#SecondaryButton:focus {
    background-color: #2D325A;
    color: #FFFFFF;
}
QPushButton#SecondaryButton:disabled {
    color: #606789;
    border-color: #2D325A;
}
QPushButton#DangerButton {
    background-color: rgba(251, 77, 109, 0.14);
    color: #FFD0D8;
    border: 1px solid #FB4D6D;
    border-radius: 10px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#DangerButton:hover, QPushButton#DangerButton:focus {
    background-color: #BE1E45;
    color: #FFFFFF;
}
QPushButton#DangerButton:disabled {
    background-color: transparent;
    border-color: #2D325A;
    color: #606789;
}
QPushButton#RefreshButton {
    background-color: rgba(34, 211, 238, 0.1);
    color: #CFFAFE;
    border: 1px solid rgba(34, 211, 238, 0.55);
    border-radius: 10px;
    padding: 7px 16px;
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
QSplitter#MainSplitter {
    background: transparent;
}
QSplitter#MainSplitter::handle:horizontal {
    background: transparent;
    width: 10px;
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
QTableView#HistoryTable QHeaderView::section {
    background-color: #242052;
    color: #D5CCFF;
    font-size: 11px;
    font-weight: 700;
    padding: 8px 10px;
    border: none;
    border-bottom: 2px solid #8B5CF6;
}
QWidget#EmptyState {
    background-color: #151730;
    border: 1px dashed #414780;
    border-radius: 12px;
}
QLabel#EmptyTitle {
    color: #FFFFFF;
    font-size: 15px;
    font-weight: 700;
}
QLabel#EmptySubtitle {
    color: #9AA3C7;
    font-size: 12px;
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

VOID_DIALOG_QSS = """
QDialog {
    background-color: #181A33;
}
QLabel {
    color: #EEF0FF;
    font-size: 13px;
    font-weight: 600;
}
QPlainTextEdit {
    background-color: #0F1123;
    color: #EEF0FF;
    border: 1px solid #2D325A;
    border-radius: 10px;
    padding: 8px;
    font-size: 13px;
    selection-background-color: #7C3AED;
    selection-color: #FFFFFF;
}
QPlainTextEdit:focus {
    border-color: #22D3EE;
}
QPushButton {
    background-color: #23264A;
    color: #D8DCF8;
    border: 1px solid #414780;
    border-radius: 10px;
    padding: 8px 18px;
    font-size: 13px;
    font-weight: 600;
    min-width: 88px;
}
QPushButton:hover {
    border-color: #22D3EE;
    color: #FFFFFF;
}
"""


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
        self.setMinimumWidth(320)
        self._created_by: str = "-"
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Menyusun kartu form berisi field input dan tombol aksi."""
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame(self)
        card.setObjectName("PanelFrame")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(10)

        heading = QLabel("Catat Kas Masuk", card)
        heading.setObjectName("SectionTitle")
        card_layout.addWidget(heading)

        self.date_edit = QDateTimeEdit(QDateTime.currentDateTime(), card)
        self.date_edit.setObjectName("DateInput")
        self.date_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.date_edit.setCalendarPopup(True)
        card_layout.addWidget(self._field_label("Tanggal dan Jam", card))
        card_layout.addWidget(self.date_edit)
        attach_tooltip(
            self.date_edit,
            "Tanggal dan waktu pencatatan kas masuk",
            position=TooltipPosition.RIGHT,
        )

        self.category_combo = QComboBox(card)
        self.category_combo.setObjectName("CategoryCombo")
        self.category_combo.addItem("Pilih kategori", None)
        category_row = QHBoxLayout()
        category_row.setContentsMargins(0, 0, 0, 0)
        category_row.addWidget(self._field_label("Kategori", card))
        category_row.addStretch(1)
        self.activity_label = QLabel("-", card)
        self.activity_label.setObjectName("ActivityLabel")
        category_row.addWidget(self.activity_label)
        card_layout.addLayout(category_row)
        card_layout.addWidget(self.category_combo)
        attach_tooltip(
            self.category_combo,
            "Pilih kategori kas masuk yang masih aktif",
            position=TooltipPosition.RIGHT,
        )
        self.error_category = self._error_label(card)
        card_layout.addWidget(self.error_category)

        self.amount_input = IncomeAmountInput(card)
        self.amount_input.setObjectName("AmountInput")
        card_layout.addWidget(self._field_label("Nominal", card))
        card_layout.addWidget(self.amount_input)
        attach_tooltip(
            self.amount_input,
            "Nominal kas masuk dalam Rupiah bulat, lebih dari 0",
            position=TooltipPosition.RIGHT,
        )
        self.error_amount = self._error_label(card)
        card_layout.addWidget(self.error_amount)

        self.method_combo = QComboBox(card)
        self.method_combo.setObjectName("MethodCombo")
        self.method_combo.addItem("Tunai")
        card_layout.addWidget(self._field_label("Metode Pembayaran", card))
        card_layout.addWidget(self.method_combo)
        attach_tooltip(
            self.method_combo,
            "Metode pembayaran kas masuk",
            position=TooltipPosition.RIGHT,
        )

        self.ref_input = QLineEdit(card)
        self.ref_input.setObjectName("RefInput")
        self.ref_input.setPlaceholderText("Opsional, misalnya nomor transfer")
        card_layout.addWidget(self._field_label("Nomor Referensi", card))
        card_layout.addWidget(self.ref_input)

        self.desc_input = QPlainTextEdit(card)
        self.desc_input.setObjectName("DescInput")
        self.desc_input.setPlaceholderText("Keterangan kas masuk...")
        self.desc_input.setFixedHeight(70)
        card_layout.addWidget(self._field_label("Keterangan", card))
        card_layout.addWidget(self.desc_input)
        attach_tooltip(
            self.desc_input,
            "Keterangan detail kas masuk yang dicatat",
            position=TooltipPosition.RIGHT,
        )
        self.error_description = self._error_label(card)
        card_layout.addWidget(self.error_description)

        self.error_general = self._error_label(card)
        card_layout.addWidget(self.error_general)

        created_row = QHBoxLayout()
        created_row.setContentsMargins(0, 4, 0, 0)
        created_row.addWidget(self._field_label("Dicatat Oleh", card))
        created_row.addStretch(1)
        self.created_by_label = QLabel(self._created_by, card)
        self.created_by_label.setObjectName("CreatedByLabel")
        created_row.addWidget(self.created_by_label)
        card_layout.addLayout(created_row)

        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 4, 0, 0)
        button_row.setSpacing(10)
        self.save_btn = QPushButton("Simpan", card)
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setIcon(build_svg_icon(SVG_SAVE, "#FFFFFF", 16))
        self.save_btn.setIconSize(QSize(16, 16))
        attach_tooltip(
            self.save_btn,
            "Simpan kas masuk (Ctrl+S)",
            position=TooltipPosition.TOP,
        )
        self.clear_btn = QPushButton("Bersihkan", card)
        self.clear_btn.setObjectName("SecondaryButton")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setIcon(build_svg_icon(SVG_CLEAR, COLOR_CYAN, 16))
        self.clear_btn.setIconSize(QSize(16, 16))
        attach_tooltip(
            self.clear_btn,
            "Kosongkan seluruh isian form",
            position=TooltipPosition.TOP,
        )
        button_row.addWidget(self.save_btn, 1)
        button_row.addWidget(self.clear_btn)
        card_layout.addLayout(button_row)

        outer.addWidget(card)

    def _field_label(self, text: str, parent: QWidget) -> QLabel:
        """Membuat label judul field form.

        Args:
            text: Teks judul field.
            parent: Widget induk label.

        Returns:
            Label judul field yang sudah diberi gaya.
        """
        label = QLabel(text, parent)
        label.setObjectName("FieldLabel")
        return label

    def _error_label(self, parent: QWidget) -> QLabel:
        """Membuat label pesan error yang disembunyikan secara bawaan.

        Args:
            parent: Widget induk label.

        Returns:
            Label error yang siap dipakai pada field form.
        """
        label = QLabel(parent)
        label.setObjectName("ErrorLabel")
        label.setWordWrap(True)
        label.setVisible(False)
        return label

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
        category_id = int(raw_category) if isinstance(raw_category, int) else None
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
        self.error_category.setText(errors.get("category", ""))
        self.error_category.setVisible(bool(errors.get("category")))

        self.error_amount.setText(errors.get("amount", ""))
        self.error_amount.setVisible(bool(errors.get("amount")))

        self.error_description.setText(errors.get("description", ""))
        self.error_description.setVisible(bool(errors.get("description")))

        self.error_general.setText(errors.get("general", ""))
        self.error_general.setVisible(bool(errors.get("general")))

    def _clear_all_errors(self) -> None:
        """Menyembunyikan seluruh pesan error pada form."""
        self.error_category.setVisible(False)
        self.error_amount.setVisible(False)
        self.error_description.setVisible(False)
        self.error_general.setVisible(False)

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
        self.save_btn.setText("Menyimpan..." if is_busy else "Simpan")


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
        self._connect_signals()
        self._set_default_date_range()

    def _setup_ui(self) -> None:
        """Menyusun kontrol filter dalam grid dua baris."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        frame = QFrame(self)
        frame.setObjectName("PanelFrame")
        grid = QGridLayout(frame)
        grid.setContentsMargins(14, 10, 14, 10)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)

        self.date_from_edit = QDateEdit(frame)
        self.date_from_edit.setObjectName("DateFromInput")
        self.date_from_edit.setCalendarPopup(True)
        self.date_from_edit.setDisplayFormat("yyyy-MM-dd")

        self.date_to_edit = QDateEdit(frame)
        self.date_to_edit.setObjectName("DateToInput")
        self.date_to_edit.setCalendarPopup(True)
        self.date_to_edit.setDisplayFormat("yyyy-MM-dd")

        self.category_combo = QComboBox(frame)
        self.category_combo.setObjectName("FilterCategoryCombo")
        self.category_combo.addItem("Semua Kategori", None)

        self.activity_combo = QComboBox(frame)
        self.activity_combo.setObjectName("FilterActivityCombo")
        self.activity_combo.addItem("Semua", None)
        self.activity_combo.addItem("Operasional", "OPERATIONAL")
        self.activity_combo.addItem("Non-Operasional", "NON_OPERATIONAL")

        self.status_combo = QComboBox(frame)
        self.status_combo.setObjectName("FilterStatusCombo")
        self.status_combo.addItem("Aktif", 0)
        self.status_combo.addItem("Dibatalkan", 1)
        self.status_combo.addItem("Semua", None)

        self.search_input = QLineEdit(frame)
        self.search_input.setObjectName("FilterSearchInput")
        self.search_input.setPlaceholderText("Cari keterangan atau referensi...")
        self.search_input.setToolTip(
            "Pencarian diproses otomatis setelah 300 ms jeda mengetik."
        )

        self._add_filter_field(grid, 0, 0, "Tanggal Awal", self.date_from_edit)
        self._add_filter_field(grid, 0, 1, "Tanggal Akhir", self.date_to_edit)
        self._add_filter_field(grid, 0, 2, "Kategori", self.category_combo)
        self._add_filter_field(grid, 1, 0, "Jenis Aktivitas", self.activity_combo)
        self._add_filter_field(grid, 1, 1, "Status", self.status_combo)
        self._add_filter_field(grid, 1, 2, "Pencarian", self.search_input)

        for column in range(3):
            grid.setColumnStretch(column, 1)
        layout.addWidget(frame)

    def _add_filter_field(
        self,
        grid: QGridLayout,
        row: int,
        column: int,
        text: str,
        widget: QWidget,
    ) -> None:
        """Menambahkan judul dan kontrol filter ke dalam grid.

        Setiap field menempati dua baris grid, yaitu baris judul dan baris
        kontrol, sehingga judul tidak bertumpuk dengan input lain.

        Args:
            grid: Grid layout tujuan penempatan kontrol.
            row: Indeks baris field dihitung dua baris per field.
            column: Kolom grid untuk judul field.
            text: Judul field filter.
            widget: Kontrol input filter.
        """
        label = QLabel(text, self)
        label.setObjectName("FieldLabel")
        grid.addWidget(label, row * 2, column)
        grid.addWidget(widget, row * 2 + 1, column)

    def _connect_signals(self) -> None:
        """Menghubungkan event perubahan kontrol filter."""
        self.date_from_edit.dateChanged.connect(self._on_date_from_changed)
        self.date_to_edit.dateChanged.connect(self._on_date_to_changed)
        self.category_combo.currentIndexChanged.connect(self._emit_filter)
        self.activity_combo.currentIndexChanged.connect(self._emit_filter)
        self.status_combo.currentIndexChanged.connect(self._emit_filter)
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
        category_id = int(raw_category) if isinstance(raw_category, int) else None

        raw_activity = self.activity_combo.currentData()
        activity_type = str(raw_activity) if raw_activity is not None else None

        raw_status = self.status_combo.currentData()
        is_void = int(raw_status) if raw_status is not None else None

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
    """Satu kartu ringkasan kas masuk berisi judul dan nilai utama.

    Attributes:
        value_label: Label yang menampilkan nilai utama kartu.
    """

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        """Menginisialisasi kartu ringkasan dengan judul dan nilai bawaan.

        Args:
            title: Judul kartu ringkasan.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("SummaryCard")
        self.setMinimumHeight(76)

        title_label = QLabel(title, self)
        title_label.setObjectName("SummaryTitle")

        self.value_label = QLabel("Rp 0", self)
        self.value_label.setObjectName("SummaryValue")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(2)
        layout.addWidget(title_label)
        layout.addWidget(self.value_label)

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
        self.card_total = IncomeSummaryCard("Total Kas Masuk", self)
        self.card_operational = IncomeSummaryCard("Operasional", self)
        self.card_non_operational = IncomeSummaryCard("Non-Operasional", self)
        self.card_count = IncomeSummaryCard("Jumlah Transaksi", self)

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

    def reset_all(self) -> None:
        """Mengembalikan seluruh kartu ke nilai tampilan bawaan."""
        self.card_total.reset_value()
        self.card_operational.reset_value()
        self.card_non_operational.reset_value()
        self.card_count.set_value("0")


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
    """

    refresh_requested = Signal()
    filter_changed = Signal(object)
    save_requested = Signal(object)
    void_requested = Signal(int, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi halaman Pemasukan Kas dan seluruh komponen anak.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("PemasukanPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._is_busy = False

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

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        self.title_label = QLabel("Pemasukan Kas", self)
        self.title_label.setObjectName("PageTitle")
        subtitle = QLabel("Kas masuk manual di luar penjualan", self)
        subtitle.setObjectName("PageSubtitle")
        title_box.addWidget(self.title_label)
        title_box.addWidget(subtitle)

        self.refresh_btn = QPushButton("Muat Ulang", self)
        self.refresh_btn.setObjectName("RefreshButton")
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setIcon(build_svg_icon(SVG_REFRESH, "#FFFFFF", 14))
        self.refresh_btn.setIconSize(QSize(14, 14))
        attach_tooltip(
            self.refresh_btn,
            "Muat ulang data pemasukan kas (F5)",
            position=TooltipPosition.TOP,
        )

        header_layout.addLayout(title_box)
        header_layout.addStretch(1)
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
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        self.filter_widget = PemasukanFilterWidget(self)
        right_layout.addWidget(self.filter_widget)

        history_header = QHBoxLayout()
        history_title = QLabel("Riwayat Kas Masuk", self.right_panel)
        history_title.setObjectName("SectionTitle")
        history_header.addWidget(history_title)
        history_header.addStretch(1)
        self.void_btn = QPushButton("Batalkan Transaksi", self)
        self.void_btn.setObjectName("DangerButton")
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
        right_layout.addWidget(self.filter_status_label)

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
        self.table_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_view.setSortingEnabled(True)
        self.table_view.setShowGrid(False)
        self.table_view.verticalHeader().setVisible(False)
        self.table_view.verticalHeader().setDefaultSectionSize(36)
        self.table_view.horizontalHeader().setHighlightSections(False)
        self.table_view.horizontalHeader().setStretchLastSection(True)
        self.table_view.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table_model = IncomeTableModel(self.table_view)
        self.table_view.setModel(self.table_model)
        self.stack.addWidget(self.table_view)

        self.empty_widget = QWidget(self.stack)
        self.empty_widget.setObjectName("EmptyState")
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setContentsMargins(0, 0, 0, 0)
        empty_layout.setSpacing(10)
        empty_layout.addStretch(1)

        empty_icon = QLabel(self.empty_widget)
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon.setPixmap(build_svg_icon(SVG_EMPTY, COLOR_MUTED, 88).pixmap(88, 88))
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
        self.form.save_requested.connect(self._on_form_save_requested)
        self.form.clear_requested.connect(self._on_form_clear_requested)
        self.filter_widget.filter_changed.connect(self._on_filter_changed)
        self.table_view.selectionModel().selectionChanged.connect(
            self._on_selection_changed
        )
        self.void_btn.clicked.connect(self._on_void_clicked)

    def _setup_shortcuts(self) -> None:
        """Mengatur pintasan keyboard Ctrl+S untuk simpan dan F5 untuk muat."""
        self._save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self._save_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self._save_shortcut.activated.connect(self._on_shortcut_save)

        self._refresh_shortcut = QShortcut(QKeySequence("F5"), self)
        self._refresh_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self._refresh_shortcut.activated.connect(self.refresh_requested.emit)

    def _on_form_save_requested(self, data: IncomeInput) -> None:
        """Menangani permintaan simpan dari form dan meneruskannya ke backend.

        Args:
            data: Data input kas masuk hasil validasi form.
        """
        self.set_busy(True)
        self.save_requested.emit(data)

    def _on_form_clear_requested(self) -> None:
        """Menangani permintaan bersih dari form dengan menyegarkan tampilan."""
        self.status_label.setVisible(False)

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

        reason = self._ask_void_reason()
        if not reason:
            return

        self.set_busy(True)
        self.void_requested.emit(record["id"], reason)

    def _ask_void_reason(self) -> str | None:
        """Menampilkan dialog input multi-baris untuk alasan pembatalan.

        Dialog tetap terbuka dengan pesan galat bila alasan diisi kosong.
        Proses hanya berhenti saat pengguna mengonfirmasi alasan yang valid
        atau menutup dialog.

        Returns:
            Alasan yang sudah dipangkas spasi, atau None bila pengguna
            menutup dialog tanpa mengisi alasan.
        """
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Batalkan Transaksi")
        dialog.setLabelText("Alasan pembatalan:")
        dialog.setOption(
            QInputDialog.InputDialogOption.UsePlainTextEditForTextInput, True
        )
        dialog.setStyleSheet(VOID_DIALOG_QSS)
        dialog.setMinimumSize(420, 240)

        while dialog.exec() == QDialog.DialogCode.Accepted:
            reason = dialog.textValue().strip()
            if reason:
                return reason
            dialog.setLabelText("Alasan pembatalan tidak boleh kosong.")

        return None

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
        self.refresh_btn.setEnabled(not is_busy)
        self._update_void_button_state()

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
        self.status_label.setVisible(True)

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
        self.status_label.setVisible(True)

    def set_empty_state(self) -> None:
        """Mengosongkan kartu ringkasan, tabel, status filter, dan status pesan."""
        self.summary_cards.reset_all()
        self.table_model.set_rows([])
        self.filter_status_label.clear()
        self.status_label.clear()
        self.status_label.setVisible(False)
        self.stack.setCurrentIndex(1)

    def _update_empty_state(self) -> None:
        """Menampilkan tabel atau tampilan kosong sesuai keberadaan data."""
        has_data = self.table_model.rowCount() > 0
        self.stack.setCurrentIndex(0 if has_data else 1)


class PemasukanWindow(FramelessMainWindow):
    """Jendela frameless mandiri yang membungkus PemasukanPage.

    Attributes:
        page: Instance PemasukanPage sebagai konten utama jendela.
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
        self.page = PemasukanPage(self)
        self.set_content_widget(self.page)
