"""Modul antarmuka halaman manajemen Pelanggan dan Supplier berbasis PySide6.

Modul ini menyediakan komponen UI terpisah dari logika backend untuk mengelola
tampilan daftar pelanggan dan supplier dalam satu jendela menggunakan
QStackedWidget dan tombol pengalih dinamis, terintegrasi dengan
FramelessMainWindow dari customwindowtitlebar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, cast

from PySide6.QtCore import (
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
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListView,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.customwindowtitlebar import (
    ICON_PATHS,
    FramelessMainWindow,
    TitleBarIconConfig,
)
from util.helper.formatrupiah import format_rupiah
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap

if TYPE_CHECKING:
    from core.relasi_backend import RelasiBackend
    from util.core.relasi_helper import RelasiHelper

_SVG_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
    'stroke-linejoin="round">{body}</svg>'
)
_SVG_USERS = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
    '<circle cx="9" cy="7" r="4"/>'
    '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
    '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
)
_SVG_TRUCK = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/>'
    '<path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.62'
    'l-3.48-4.35A1 1 0 0 0 17.52 8H14"/>'
    '<circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
)
_SVG_USER_PLUS = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.2",
    body='<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
    '<circle cx="9" cy="7" r="4"/>'
    '<line x1="19" x2="19" y1="8" y2="14"/>'
    '<line x1="22" x2="16" y1="11" y2="11"/>',
)
_SVG_SEARCH = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.1",
    body='<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
)
_SVG_REFRESH = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.1",
    body='<path d="M3 12a9 9 0 0 1 15-6.7L21 8"/>'
    '<path d="M21 3v5h-5"/>'
    '<path d="M21 12a9 9 0 0 1-15 6.7L3 16"/>'
    '<path d="M8 16H3v5"/>',
)
_SVG_WALLET = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3'
    'a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/>'
    '<path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
)
_SVG_ALERT = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
)
_SVG_EYE = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/>'
    '<circle cx="12" cy="12" r="3"/>',
)
_SVG_EDIT = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<path d="M12 20h9"/>'
    '<path d="M16.376 3.622a1 1 0 0 1 3.002 3.002L7.368 18.635a2 2 0 0 1-.855.506'
    'l-2.872.838a.5.5 0 0 1-.62-.62l.838-2.872a2 2 0 0 1 .506-.854z"/>',
)
_SVG_ARCHIVE = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<rect width="20" height="5" x="2" y="3" rx="1"/>'
    '<path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/>'
    '<path d="M10 12h4"/>',
)
_SVG_CHECK = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.2",
    body='<path d="M20 6 9 17l-5-5"/>',
)
_SVG_COPY = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="2.0",
    body='<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/>'
    '<path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
)
_SVG_INBOX = _SVG_TEMPLATE.format(
    color="{color}",
    stroke="1.8",
    body='<path d="M22 12h-6l-2 3h-4l-2-3H2"/>'
    '<path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89'
    'A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
)

RelationType = Literal["customer", "supplier"]


@dataclass(frozen=True)
class RelationRecord:
    """Representasi data satu baris pelanggan atau supplier untuk tampilan tabel.

    Attributes:
        relation_id: ID unik relasi dari basis data.
        name: Nama pelanggan atau supplier.
        phone: Nomor telepon atau WhatsApp relasi.
        address: Alamat lengkap relasi.
        transaction_count: Jumlah total nota transaksi yang pernah tercatat.
        transaction_total: Akumulasi nilai transaksi dalam satuan Rupiah.
        outstanding_amount: Sisa piutang (pelanggan) atau utang (supplier).
        nearest_due_date: Tanggal jatuh tempo terdekat dalam format teks.
        is_overdue: Penanda apakah terdapat tagihan yang telah melewati jatuh tempo.
        is_active: Status aktif relasi sesuai kolom is_active di basis data.
    """

    relation_id: int
    name: str
    phone: str = ""
    address: str = ""
    transaction_count: int = 0
    transaction_total: int = 0
    outstanding_amount: int = 0
    nearest_due_date: str = ""
    is_overdue: bool = False
    is_active: bool = True


@dataclass(frozen=True)
class RelationKpiData:
    """Data ringkasan metrik KPI untuk ditampilkan pada kartu statistik atas.

    Attributes:
        active_count: Jumlah total relasi berstatus aktif.
        total_count: Jumlah seluruh relasi (aktif dan nonaktif).
        outstanding_total: Akumulasi sisa piutang atau utang berjalan.
        outstanding_relation_count: Jumlah relasi yang memiliki tunggakan.
        overdue_invoice_count: Jumlah nota yang jatuh tempo atau terlewati.
    """

    active_count: int = 0
    total_count: int = 0
    outstanding_total: int = 0
    outstanding_relation_count: int = 0
    overdue_invoice_count: int = 0


@dataclass(frozen=True)
class RelationFilterState:
    """Keadaan filter, pencarian, dan pengurutan aktif pada satu tampilan relasi.

    Attributes:
        search_query: Kata kunci pencarian nama, telepon, atau alamat.
        status_filter: Filter status data ('active', 'inactive', atau 'all').
        billing_filter: Filter status tagihan ('all', 'outstanding', 'overdue', 'paid').
        sort_by: Kriteria pengurutan data yang dipilih pengguna.
    """

    search_query: str = ""
    status_filter: str = "active"
    billing_filter: str = "all"
    sort_by: str = "name_asc"


def refresh_widget_style(widget: QWidget) -> None:
    """Memaksa pembaruan tampilan QSS saat properti dinamis widget berubah.

    Args:
        widget: Objek QWidget yang perlu dirender ulang gayanya.
    """
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def _apply_glow_effect(
    widget: QWidget,
    color_hex: str,
    alpha: int = 70,
    blur_radius: float = 18.0,
    offset_y: float = 2.0,
) -> None:
    """Menambahkan efek pendar lembut pada elemen fokus utama.

    Args:
        widget: Widget target yang diberi efek bayangan berpendar.
        color_hex: Kode warna heksadesimal pendar.
        alpha: Tingkat transparansi pendar (0-255).
        blur_radius: Radius keburaman bayangan.
        offset_y: Pergeseran vertikal bayangan.
    """
    shadow = QGraphicsDropShadowEffect(widget)
    glow_color = QColor(color_hex)
    glow_color.setAlpha(alpha)
    shadow.setColor(glow_color)
    shadow.setBlurRadius(blur_radius)
    shadow.setOffset(0.0, offset_y)
    widget.setGraphicsEffect(shadow)


class _ComboPopupDelegate(QStyledItemDelegate):
    """Delegate kustom untuk merender opsi dropdown filter dengan highlight neon."""

    def __init__(
        self,
        combo: QComboBox,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi delegate popup combobox."""
        super().__init__(parent)
        self._combo = combo

    def sizeHint(
        self,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> QSize:
        """Menentukan tinggi baris ideal opsi dropdown."""
        base = super().sizeHint(option, index)
        return QSize(base.width(), max(32, base.height()))

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        """Menggambar item dropdown dengan pembedaan opsi aktif dan hover."""
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        option_state = cast(QStyle.StateFlag, option.state)
        option_rect = cast(QRect, option.rect)
        is_active = index.row() == self._combo.currentIndex()
        is_hovered = bool(
            option_state
            & (QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_MouseOver)
        )
        item_rect = QRectF(option_rect).adjusted(2.0, 2.0, -2.0, -2.0)

        if is_active and is_hovered:
            painter.setBrush(QColor("#1E3A8A"))
            painter.setPen(QPen(QColor("#38BDF8"), 1.2))
            painter.drawRoundedRect(item_rect, 6.0, 6.0)
            text_color = QColor("#FFFFFF")
            weight = QFont.Weight.Bold
        elif is_hovered:
            painter.setBrush(QColor("#172554"))
            painter.setPen(QPen(QColor("#60A5FA"), 1.0))
            painter.drawRoundedRect(item_rect, 6.0, 6.0)
            text_color = QColor("#F8FAFC")
            weight = QFont.Weight.DemiBold
        elif is_active:
            painter.setBrush(QColor("#172038"))
            painter.setPen(QPen(QColor("#3B82F6"), 1.0))
            painter.drawRoundedRect(item_rect, 6.0, 6.0)
            text_color = QColor("#7DD3FC")
            weight = QFont.Weight.DemiBold
        else:
            text_color = QColor("#CBD5E1")
            weight = QFont.Weight.Normal

        if is_active:
            dot = QPointF(item_rect.right() - 10.0, item_rect.center().y())
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#22D3EE"))
            painter.drawEllipse(dot, 3.0, 3.0)

        item_font = QFont(cast(QFont, option.font))
        item_font.setWeight(weight)
        painter.setFont(item_font)
        painter.setPen(text_color)

        right_pad = -20.0 if is_active else -8.0
        text_rect = item_rect.adjusted(9.0, 0.0, right_pad, 0.0)
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        elided = painter.fontMetrics().elidedText(
            text, Qt.TextElideMode.ElideRight, int(text_rect.width())
        )
        painter.drawText(
            text_rect,
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            elided,
        )
        painter.restore()


class _ModernFilterComboBox(QComboBox):
    """QComboBox kustom dengan panah chevron vektor dan popup bertema gelap."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi combobox dengan QListView dan delegate kustom."""
        super().__init__(parent)
        popup = QListView(self)
        popup.setObjectName("FilterComboPopup")
        popup.setMouseTracking(True)
        popup.setCursor(Qt.CursorShape.PointingHandCursor)
        popup.setFrameShape(QFrame.Shape.NoFrame)
        popup.setStyleSheet(
            """
            QListView#FilterComboPopup {
                background-color: #0D1326;
                border: 1px solid #2563EB;
                border-radius: 8px;
                padding: 4px;
                outline: none;
            }
            """
        )
        self.setView(popup)
        self.setItemDelegate(_ComboPopupDelegate(self, self))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar combobox standar beserta panah chevron modern di kanan."""
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(QColor("#38BDF8" if self.hasFocus() else "#94A3B8"), 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        cx = float(self.width() - 14)
        cy = float(self.height()) / 2.0
        chevron = QPainterPath()
        chevron.moveTo(cx - 3.5, cy - 1.8)
        chevron.lineTo(cx, cy + 2.0)
        chevron.lineTo(cx + 3.5, cy - 1.8)
        painter.drawPath(chevron)
        painter.end()


class KpiCardWidget(QFrame):
    """Komponen kartu metrik ringkas dengan judul, nilai utama, ikon SVG, dan subteks.

    Attributes:
        accent_role: Peran warna aksen kartu ('primary', 'warning', 'danger', 'success').
    """

    _ROLE_PALETTE: dict[str, tuple[str, str]] = {
        "primary": ("#38BDF8", _SVG_USERS),
        "warning": ("#FBBF24", _SVG_WALLET),
        "danger": ("#FB7185", _SVG_ALERT),
        "success": ("#34D399", _SVG_CHECK),
    }

    def __init__(
        self,
        title: str,
        accent_role: str = "primary",
        svg_template: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi instance KpiCardWidget.

        Args:
            title: Label judul kartu yang menjelaskan metrik.
            accent_role: Kategori warna aksen nilai ('primary', 'warning', 'danger', 'success').
            svg_template: Template ikon SVG opsional untuk mengganti ikon bawaan peran.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.accent_role = accent_role
        self._custom_svg = svg_template
        self.setObjectName("KpiCard")
        self.setProperty("accentRole", accent_role)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(88)

        self._title_label = QLabel(title, self)
        self._value_label = QLabel("0", self)
        self._hint_label = QLabel("-", self)
        self._icon_badge = QLabel(self)

        self._setup_ui()
        self._sync_role_visuals(accent_role)

    def _setup_ui(self) -> None:
        """Menyusun tata letak kartu KPI dengan teks kiri dan badge ikon kanan."""
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 12, 14, 12)
        row.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        self._title_label.setObjectName("KpiTitle")
        self._value_label.setObjectName("KpiValue")
        self._value_label.setProperty("accentRole", self.accent_role)
        self._hint_label.setObjectName("KpiHint")

        text_col.addWidget(self._title_label)
        text_col.addWidget(self._value_label)
        text_col.addWidget(self._hint_label)

        self._icon_badge.setObjectName("KpiIconBadge")
        self._icon_badge.setFixedSize(40, 40)
        self._icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        row.addLayout(text_col, 1)
        row.addWidget(self._icon_badge, 0, Qt.AlignmentFlag.AlignVCenter)

    def _sync_role_visuals(self, role: str) -> None:
        """Menyesuaikan warna ikon badge dan properti aksen kartu."""
        color_hex, default_svg = self._ROLE_PALETTE.get(role, ("#38BDF8", _SVG_USERS))
        svg_markup = (self._custom_svg or default_svg).replace("{color}", color_hex)
        self._icon_badge.setPixmap(render_svg_pixmap(svg_markup, size=20, dpr=2.0))
        self.setProperty("accentRole", role)
        self._icon_badge.setProperty("accentRole", role)
        self._value_label.setProperty("accentRole", role)
        refresh_widget_style(self)
        refresh_widget_style(self._icon_badge)
        refresh_widget_style(self._value_label)

    def set_metrics(
        self,
        value_text: str,
        hint_text: str,
        accent_role: str | None = None,
    ) -> None:
        """Memperbarui nilai utama, keterangan bawah, dan warna aksen kartu.

        Args:
            value_text: Teks angka atau nominal utama yang ditampilkan.
            hint_text: Teks keterangan kontekstual singkat di bawah nilai.
            accent_role: Peran aksen opsional untuk memperbarui warna nilai.
        """
        self._value_label.setText(value_text)
        self._hint_label.setText(hint_text)
        if accent_role is not None and accent_role != self.accent_role:
            self.accent_role = accent_role
            self._sync_role_visuals(accent_role)


class RelationSwitcherWidget(QFrame):
    """Tombol pengalih segmen (segmented control) untuk mode Pelanggan dan Supplier.

    Attributes:
        mode_changed: Sinyal yang dipancarkan ketika mode aktif berubah.
    """

    mode_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi RelationSwitcherWidget dengan dua tombol dinamis.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("RelationSwitcher")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self._active_mode: RelationType = "customer"
        self._badge_counts: dict[RelationType, int] = {
            "customer": 0,
            "supplier": 0,
        }

        self._customer_button = QPushButton(self)
        self._supplier_button = QPushButton(self)

        self._setup_ui()
        self._connect_signals()
        self._sync_button_visuals()

    def _setup_ui(self) -> None:
        """Menyusun tata letak horizontal tombol pengalih segmen."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        for button in (self._customer_button, self._supplier_button):
            button.setObjectName("SwitcherButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFixedHeight(34)
            button.setMinimumWidth(144)
            button.setIconSize(QSize(15, 15))
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            layout.addWidget(button)

    def _connect_signals(self) -> None:
        """Menghubungkan event klik tombol ke perubahan mode aktif."""
        self._customer_button.clicked.connect(
            lambda _checked=False: self.set_active_mode("customer", emit_signal=True)
        )
        self._supplier_button.clicked.connect(
            lambda _checked=False: self.set_active_mode("supplier", emit_signal=True)
        )

    def _sync_button_visuals(self) -> None:
        """Menyinkronkan label angka, ikon SVG, dan status properti aktif kedua tombol."""
        self._customer_button.setText(f"Pelanggan  ·  {self._badge_counts['customer']}")
        self._supplier_button.setText(f"Supplier  ·  {self._badge_counts['supplier']}")

        is_customer = self._active_mode == "customer"
        self._customer_button.setProperty("active", is_customer)
        self._supplier_button.setProperty("active", not is_customer)
        self._customer_button.setIcon(
            build_svg_icon(_SVG_USERS, "#FFFFFF" if is_customer else "#38BDF8", 15)
        )
        self._supplier_button.setIcon(
            build_svg_icon(_SVG_TRUCK, "#FFFFFF" if not is_customer else "#C084FC", 15)
        )
        refresh_widget_style(self._customer_button)
        refresh_widget_style(self._supplier_button)

    def set_active_mode(
        self,
        relation_type: RelationType,
        emit_signal: bool = False,
    ) -> None:
        """Mengatur mode segmen aktif dan memperbarui gaya tombol.

        Args:
            relation_type: Jenis relasi tujuan ('customer' atau 'supplier').
            emit_signal: Jika True dan mode berubah, sinyal mode_changed dipancarkan.
        """
        changed = relation_type != self._active_mode
        self._active_mode = relation_type
        self._sync_button_visuals()
        if emit_signal and changed:
            self.mode_changed.emit(relation_type)

    def get_active_mode(self) -> RelationType:
        """Mengembalikan mode relasi yang sedang aktif.

        Returns:
            Literal 'customer' atau 'supplier'.
        """
        return self._active_mode

    def set_badge_count(self, relation_type: RelationType, count: int) -> None:
        """Memperbarui angka indikator jumlah data pada salah satu tombol segmen.

        Args:
            relation_type: Jenis relasi target ('customer' atau 'supplier').
            count: Angka jumlah yang akan ditampilkan.
        """
        self._badge_counts[relation_type] = max(0, count)
        self._sync_button_visuals()


class RelationFilterBar(QFrame):
    """Bilah pencarian, filter status data, filter tagihan, dan pengurutan.

    Attributes:
        filter_changed: Sinyal yang dipancarkan saat kriteria filter berubah.
        refresh_requested: Sinyal yang dipancarkan saat tombol muat ulang ditekan.
    """

    filter_changed = Signal(object)
    refresh_requested = Signal()

    def __init__(
        self,
        relation_type: RelationType,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi RelationFilterBar sesuai konteks relasi.

        Args:
            relation_type: Jenis relasi ('customer' atau 'supplier').
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._relation_type: RelationType = relation_type
        self.setObjectName("FilterBar")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._search_input = QLineEdit(self)
        self._status_combo: QComboBox = _ModernFilterComboBox(self)
        self._billing_combo: QComboBox = _ModernFilterComboBox(self)
        self._sort_combo: QComboBox = _ModernFilterComboBox(self)
        self._refresh_button = QPushButton("Muat Ulang", self)

        self._search_debounce = QTimer(self)
        self._search_debounce.setSingleShot(True)
        self._search_debounce.setInterval(220)

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Menyusun komponen input pencarian, dropdown filter, dan tombol refresh."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        entity_label = "pelanggan" if self._relation_type == "customer" else "supplier"
        debt_label = "Piutang" if self._relation_type == "customer" else "Utang"

        self._search_input.setObjectName("SearchInput")
        self._search_input.setPlaceholderText(
            f"Cari nama, nomor telepon, atau alamat {entity_label}... (Ctrl+F)"
        )
        self._search_input.setClearButtonEnabled(True)
        self._search_input.addAction(
            build_svg_icon(_SVG_SEARCH, "#38BDF8", 15),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self._search_input.setFixedHeight(35)

        self._status_combo.setObjectName("FilterCombo")
        self._status_combo.setFixedHeight(35)
        self._status_combo.setMinimumWidth(124)
        self._status_combo.addItem("Status: Aktif", "active")
        self._status_combo.addItem("Status: Nonaktif", "inactive")
        self._status_combo.addItem("Status: Semua", "all")

        self._billing_combo.setObjectName("FilterCombo")
        self._billing_combo.setFixedHeight(35)
        self._billing_combo.setMinimumWidth(164)
        self._billing_combo.addItem(f"{debt_label}: Semua", "all")
        self._billing_combo.addItem(f"Ada {debt_label}", "outstanding")
        self._billing_combo.addItem("Jatuh Tempo", "overdue")
        self._billing_combo.addItem("Lunas", "paid")

        self._sort_combo.setObjectName("FilterCombo")
        self._sort_combo.setFixedHeight(35)
        self._sort_combo.setMinimumWidth(182)
        self._sort_combo.addItem("Urut: Nama (A-Z)", "name_asc")
        self._sort_combo.addItem("Urut: Nama (Z-A)", "name_desc")
        self._sort_combo.addItem(f"Urut: {debt_label} Terbesar", "outstanding_desc")
        self._sort_combo.addItem("Urut: Jatuh Tempo Terdekat", "due_date_asc")
        self._sort_combo.addItem("Urut: Transaksi Terbanyak", "transaction_desc")

        self._refresh_button.setObjectName("SecondaryButton")
        self._refresh_button.setIcon(build_svg_icon(_SVG_REFRESH, "#38BDF8", 14))
        self._refresh_button.setIconSize(QSize(14, 14))
        self._refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_button.setFixedHeight(35)
        self._refresh_button.setMinimumWidth(104)
        self._refresh_button.setToolTip("Muat ulang data (F5)")

        layout.addWidget(self._search_input, 3)
        layout.addWidget(self._status_combo, 0)
        layout.addWidget(self._billing_combo, 0)
        layout.addWidget(self._sort_combo, 0)
        layout.addWidget(self._refresh_button, 0)

    def _connect_signals(self) -> None:
        """Menghubungkan perubahan input pencarian dan filter ke sinyal keluar."""
        self._search_input.textChanged.connect(self._on_search_text_changed)
        self._search_debounce.timeout.connect(self._emit_filter_state)
        self._status_combo.currentIndexChanged.connect(self._emit_filter_state)
        self._billing_combo.currentIndexChanged.connect(self._emit_filter_state)
        self._sort_combo.currentIndexChanged.connect(self._emit_filter_state)
        self._refresh_button.clicked.connect(self.refresh_requested.emit)

    def _on_search_text_changed(self, _text: str) -> None:
        """Memulai ulang timer debounce ketika teks pencarian berubah.

        Args:
            _text: Teks pencarian terkini dari QLineEdit.
        """
        self._search_debounce.start()

    def _emit_filter_state(self) -> None:
        """Memancarkan objek RelationFilterState terbaru ke konsumen sinyal."""
        self.filter_changed.emit(self.get_filter_state())

    def get_filter_state(self) -> RelationFilterState:
        """Membaca seluruh nilai filter dan pencarian saat ini.

        Returns:
            Objek RelationFilterState yang mencerminkan input pengguna.
        """
        return RelationFilterState(
            search_query=self._search_input.text().strip(),
            status_filter=str(self._status_combo.currentData() or "active"),
            billing_filter=str(self._billing_combo.currentData() or "all"),
            sort_by=str(self._sort_combo.currentData() or "name_asc"),
        )

    def focus_search(self) -> None:
        """Memindahkan fokus keyboard ke kolom pencarian dan memilih teksnya."""
        self._search_input.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self._search_input.selectAll()

    def clear_search(self) -> None:
        """Mengosongkan kolom pencarian tanpa memicu debounce tertunda."""
        self._search_debounce.stop()
        self._search_input.clear()

    def set_loading(self, is_loading: bool) -> None:
        """Mengatur status aktif tombol muat ulang saat data sedang diambil.

        Args:
            is_loading: True jika sedang memuat data, False jika selesai.
        """
        self._refresh_button.setEnabled(not is_loading)
        self._refresh_button.setText("Memuat..." if is_loading else "Muat Ulang")


class RelationTableView(QTableWidget):
    """Tabel data pelanggan atau supplier dengan sel status dan tombol aksi bersih.

    Attributes:
        detail_requested: Sinyal saat tombol Detail atau klik ganda baris dipicu.
        payment_requested: Sinyal saat tombol Bayar/Terima dipicu.
        edit_requested: Sinyal saat tombol Edit dipicu.
        toggle_active_requested: Sinyal saat tombol Arsip/Aktifkan dipicu.
        phone_copied: Sinyal saat nomor telepon berhasil disalin ke clipboard.
    """

    detail_requested = Signal(int)
    payment_requested = Signal(int)
    edit_requested = Signal(int)
    toggle_active_requested = Signal(int, bool)
    phone_copied = Signal(str, str)

    COLUMN_NAME: int = 0
    COLUMN_PHONE: int = 1
    COLUMN_ADDRESS: int = 2
    COLUMN_TRANSACTIONS: int = 3
    COLUMN_OUTSTANDING: int = 4
    COLUMN_STATUS: int = 5
    COLUMN_ACTIONS: int = 6

    def __init__(
        self,
        relation_type: RelationType,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi RelationTableView dengan konfigurasi kolom proporsional.

        Args:
            relation_type: Jenis relasi ('customer' atau 'supplier').
            parent: Widget induk opsional.
        """
        super().__init__(0, 7, parent)
        self._relation_type: RelationType = relation_type
        self._row_ids: list[int] = []

        self._configure_table()
        self.cellDoubleClicked.connect(self._handle_double_click)

    def _configure_table(self) -> None:
        """Mengatur header, mode seleksi, dimensi kolom, dan perilaku tabel."""
        self.setObjectName("RelationTable")
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setWordWrap(False)
        self.setIconSize(QSize(16, 16))

        debt_header = "Piutang" if self._relation_type == "customer" else "Utang"
        self.setHorizontalHeaderLabels(
            [
                "Nama",
                "Kontak",
                "Alamat",
                "Transaksi",
                debt_header,
                "Status",
                "Aksi",
            ]
        )

        v_header = self.verticalHeader()
        if v_header is not None:
            v_header.setVisible(False)
            v_header.setDefaultSectionSize(48)

        h_header = self.horizontalHeader()
        if h_header is not None:
            h_header.setDefaultAlignment(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            )
            h_header.setHighlightSections(False)
            h_header.setStretchLastSection(False)
            h_header.setSectionResizeMode(
                self.COLUMN_NAME, QHeaderView.ResizeMode.Stretch
            )
            h_header.setSectionResizeMode(
                self.COLUMN_PHONE, QHeaderView.ResizeMode.Fixed
            )
            h_header.setSectionResizeMode(
                self.COLUMN_ADDRESS, QHeaderView.ResizeMode.Stretch
            )
            h_header.setSectionResizeMode(
                self.COLUMN_TRANSACTIONS, QHeaderView.ResizeMode.Fixed
            )
            h_header.setSectionResizeMode(
                self.COLUMN_OUTSTANDING, QHeaderView.ResizeMode.Fixed
            )
            h_header.setSectionResizeMode(
                self.COLUMN_STATUS, QHeaderView.ResizeMode.Fixed
            )
            h_header.setSectionResizeMode(
                self.COLUMN_ACTIONS, QHeaderView.ResizeMode.Fixed
            )

        self.setColumnWidth(self.COLUMN_PHONE, 152)
        self.setColumnWidth(self.COLUMN_TRANSACTIONS, 100)
        self.setColumnWidth(self.COLUMN_OUTSTANDING, 150)
        self.setColumnWidth(self.COLUMN_STATUS, 95)
        self.setColumnWidth(self.COLUMN_ACTIONS, 300)

    def _handle_double_click(self, row: int, _column: int) -> None:
        """Membuka detail relasi ketika pengguna melakukan klik ganda pada baris.

        Args:
            row: Indeks baris yang diklik ganda.
            _column: Indeks kolom yang diklik ganda.
        """
        if 0 <= row < len(self._row_ids):
            self.detail_requested.emit(self._row_ids[row])

    def _create_text_item(
        self,
        text: str,
        tooltip: str = "",
        alignment: Qt.AlignmentFlag = (
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        ),
    ) -> QTableWidgetItem:
        """Membuat QTableWidgetItem standar dengan perataan dan tooltip opsional.

        Args:
            text: Teks yang ditampilkan di dalam sel.
            tooltip: Teks tooltip yang muncul saat pointer diarahkan ke sel.
            alignment: Kombinasi flag perataan teks Qt.

        Returns:
            Objek QTableWidgetItem siap dipasang ke tabel.
        """
        item = QTableWidgetItem(text)
        item.setTextAlignment(alignment)
        if tooltip:
            item.setToolTip(tooltip)
        return item

    def _create_phone_cell(self, record: RelationRecord) -> QWidget:
        """Membuat widget sel telepon dengan tombol salin cepat tanpa latar gelap.

        Args:
            record: Objek RelationRecord untuk baris terkait.

        Returns:
            Widget kontainer transparan berisi nomor telepon dan tombol salin.
        """
        container = QWidget(self)
        container.setObjectName("TransparentCell")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(6, 0, 6, 0)
        layout.setSpacing(6)

        phone_text = record.phone.strip() or "-"
        phone_label = QLabel(phone_text, container)
        phone_label.setObjectName("CellPhoneText")
        phone_label.setToolTip(phone_text)
        layout.addWidget(phone_label, 1)

        if record.phone.strip():
            copy_button = QPushButton(container)
            copy_button.setObjectName("InlineCopyButton")
            copy_button.setIcon(build_svg_icon(_SVG_COPY, "#38BDF8", 11))
            copy_button.setIconSize(QSize(11, 11))
            copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
            copy_button.setFixedHeight(22)
            copy_button.setToolTip(f"Salin nomor {record.phone}")
            copy_button.clicked.connect(
                lambda _checked=False, name=record.name, phone=record.phone: (
                    self._copy_phone(name, phone)
                )
            )
            layout.addWidget(copy_button, 0)

        return container

    def _copy_phone(self, name: str, phone: str) -> None:
        """Menyalin nomor telepon ke clipboard sistem dan memancarkan sinyal.

        Args:
            name: Nama relasi pemilik nomor.
            phone: Nomor telepon yang disalin.
        """
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(phone)
        self.phone_copied.emit(name, phone)

    def _create_outstanding_cell(self, record: RelationRecord) -> QWidget:
        """Membuat widget sel piutang/utang dengan indikator jatuh tempo.

        Args:
            record: Objek RelationRecord untuk baris terkait.

        Returns:
            Widget kontainer transparan berisi nominal tagihan dan tanggal tempo.
        """
        container = QWidget(self)
        container.setObjectName("TransparentCell")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(1)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        amount_label = QLabel(format_rupiah(record.outstanding_amount), container)
        amount_label.setObjectName("OutstandingAmount")
        if record.outstanding_amount <= 0:
            state = "clear"
        elif record.is_overdue:
            state = "overdue"
        else:
            state = "pending"
        amount_label.setProperty("billingState", state)
        layout.addWidget(amount_label)

        if record.outstanding_amount > 0 and record.nearest_due_date:
            prefix = "Lewat: " if record.is_overdue else "Tempo: "
            due_label = QLabel(f"{prefix}{record.nearest_due_date}", container)
            due_label.setObjectName("DueDateSubtext")
            due_label.setProperty("overdue", record.is_overdue)
            layout.addWidget(due_label)

        return container

    def _create_status_cell(self, is_active: bool) -> QWidget:
        """Membuat widget badge status Aktif atau Nonaktif berlatar transparan.

        Args:
            is_active: True untuk status aktif, False untuk nonaktif.

        Returns:
            Widget kontainer transparan dengan badge teks status.
        """
        container = QWidget(self)
        container.setObjectName("TransparentCell")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        badge = QLabel("Aktif" if is_active else "Nonaktif", container)
        badge.setObjectName("StatusBadge")
        badge.setProperty("active", is_active)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedHeight(24)
        badge.setMinimumWidth(68)
        layout.addWidget(badge)

        return container

    def _create_actions_cell(self, record: RelationRecord) -> QWidget:
        """Membuat baris tombol aksi per relasi tanpa kontainer gelap tambahan.

        Args:
            record: Objek RelationRecord untuk baris terkait.

        Returns:
            Widget kontainer transparan berisi tombol Detail, Bayar, Edit, dan Arsip.
        """
        container = QWidget(self)
        container.setObjectName("TransparentCell")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(4, 0, 6, 0)
        layout.setSpacing(5)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        detail_button = QPushButton("Detail", container)
        detail_button.setObjectName("RowActionNeutral")
        detail_button.setIcon(build_svg_icon(_SVG_EYE, "#93C5FD", 13))
        detail_button.setIconSize(QSize(13, 13))
        detail_button.setCursor(Qt.CursorShape.PointingHandCursor)
        detail_button.setFixedHeight(27)
        detail_button.clicked.connect(
            lambda _checked=False, rid=record.relation_id: self.detail_requested.emit(
                rid
            )
        )

        pay_label = "Terima" if self._relation_type == "customer" else "Bayar"
        pay_button = QPushButton(pay_label, container)
        pay_button.setObjectName("RowActionAccent")
        pay_color = "#22D3EE" if record.outstanding_amount > 0 else "#475569"
        pay_button.setIcon(build_svg_icon(_SVG_WALLET, pay_color, 13))
        pay_button.setIconSize(QSize(13, 13))
        pay_button.setCursor(Qt.CursorShape.PointingHandCursor)
        pay_button.setFixedHeight(27)
        pay_button.setEnabled(record.outstanding_amount > 0)
        pay_button.setToolTip(
            "Catat pembayaran atau cicilan"
            if record.outstanding_amount > 0
            else "Tidak ada sisa tagihan"
        )
        pay_button.clicked.connect(
            lambda _checked=False, rid=record.relation_id: self.payment_requested.emit(
                rid
            )
        )

        edit_button = QPushButton("Edit", container)
        edit_button.setObjectName("RowActionNeutral")
        edit_button.setIcon(build_svg_icon(_SVG_EDIT, "#C4B5FD", 13))
        edit_button.setIconSize(QSize(13, 13))
        edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_button.setFixedHeight(27)
        edit_button.clicked.connect(
            lambda _checked=False, rid=record.relation_id: self.edit_requested.emit(rid)
        )

        archive_text = "Arsip" if record.is_active else "Aktifkan"
        archive_button = QPushButton(archive_text, container)
        archive_button.setObjectName(
            "RowActionDanger" if record.is_active else "RowActionSuccess"
        )
        archive_icon_tpl = _SVG_ARCHIVE if record.is_active else _SVG_CHECK
        archive_icon_clr = "#FDA4AF" if record.is_active else "#34D399"
        archive_button.setIcon(build_svg_icon(archive_icon_tpl, archive_icon_clr, 13))
        archive_button.setIconSize(QSize(13, 13))
        archive_button.setCursor(Qt.CursorShape.PointingHandCursor)
        archive_button.setFixedHeight(27)
        target_active = not record.is_active
        archive_button.clicked.connect(
            lambda _checked=False, rid=record.relation_id, state=target_active: (
                self.toggle_active_requested.emit(rid, state)
            )
        )

        layout.addWidget(detail_button)
        layout.addWidget(pay_button)
        layout.addWidget(edit_button)
        layout.addWidget(archive_button)

        return container

    def set_records(self, records: list[RelationRecord]) -> None:
        """Mengisi ulang seluruh baris tabel dari daftar RelationRecord.

        Args:
            records: Daftar objek RelationRecord yang siap ditampilkan.
        """
        self.setRowCount(0)
        self._row_ids = []
        self.setRowCount(len(records))

        name_font = QFont(self.font())
        name_font.setBold(True)
        row_icon_tpl = _SVG_USERS if self._relation_type == "customer" else _SVG_TRUCK
        row_icon_clr = "#38BDF8" if self._relation_type == "customer" else "#C084FC"
        row_icon = build_svg_icon(row_icon_tpl, row_icon_clr, 15)

        metrics = QFontMetrics(self.font())
        for row_index, record in enumerate(records):
            self._row_ids.append(record.relation_id)

            name_item = self._create_text_item(record.name, tooltip=record.name)
            name_item.setFont(name_font)
            name_item.setIcon(row_icon)
            address_raw = record.address.strip() or "-"
            elided_address = metrics.elidedText(
                address_raw, Qt.TextElideMode.ElideRight, 260
            )
            address_item = self._create_text_item(elided_address, tooltip=address_raw)

            tx_summary = (
                f"{record.transaction_count} nota · "
                f"{format_rupiah(record.transaction_total)}"
            )
            tx_text = f"{record.transaction_count} nota"
            tx_item = self._create_text_item(tx_text, tooltip=tx_summary)

            self.setItem(row_index, self.COLUMN_NAME, name_item)
            self.setCellWidget(
                row_index, self.COLUMN_PHONE, self._create_phone_cell(record)
            )
            self.setItem(row_index, self.COLUMN_ADDRESS, address_item)
            self.setItem(row_index, self.COLUMN_TRANSACTIONS, tx_item)
            self.setCellWidget(
                row_index,
                self.COLUMN_OUTSTANDING,
                self._create_outstanding_cell(record),
            )
            self.setCellWidget(
                row_index,
                self.COLUMN_STATUS,
                self._create_status_cell(record.is_active),
            )
            self.setCellWidget(
                row_index,
                self.COLUMN_ACTIONS,
                self._create_actions_cell(record),
            )


class RelationPanelWidget(QWidget):
    """Satu panel lengkap (KPI, filter, tabel, dan empty state) untuk satu jenis relasi.

    Attributes:
        filter_changed: Sinyal perubahan filter khusus panel ini.
        refresh_requested: Sinyal permintaan muat ulang data panel ini.
        detail_requested: Sinyal permintaan tampilan detail relasi.
        payment_requested: Sinyal permintaan pelunasan atau cicilan.
        edit_requested: Sinyal permintaan pengubahan profil relasi.
        toggle_active_requested: Sinyal permintaan arsip atau aktivasi ulang.
        phone_copied: Sinyal salin nomor telepon berhasil.
    """

    filter_changed = Signal(object)
    refresh_requested = Signal()
    detail_requested = Signal(int)
    payment_requested = Signal(int)
    edit_requested = Signal(int)
    toggle_active_requested = Signal(int, bool)
    phone_copied = Signal(str, str)

    def __init__(
        self,
        relation_type: RelationType,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi RelationPanelWidget untuk pelanggan atau supplier.

        Args:
            relation_type: Jenis relasi ('customer' atau 'supplier').
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._relation_type: RelationType = relation_type

        entity_title = "Pelanggan" if relation_type == "customer" else "Supplier"
        debt_title = (
            "Total Piutang Pelanggan"
            if relation_type == "customer"
            else "Total Utang ke Supplier"
        )
        overdue_title = (
            "Piutang Jatuh Tempo"
            if relation_type == "customer"
            else "Utang Jatuh Tempo"
        )

        self._population_card = KpiCardWidget(
            f"{entity_title} Aktif",
            accent_role="primary",
            svg_template=_SVG_USERS if relation_type == "customer" else _SVG_TRUCK,
            parent=self,
        )
        self._outstanding_card = KpiCardWidget(
            debt_title,
            accent_role="warning",
            svg_template=_SVG_WALLET,
            parent=self,
        )
        self._overdue_card = KpiCardWidget(
            overdue_title,
            accent_role="danger",
            svg_template=_SVG_ALERT,
            parent=self,
        )
        self._filter_bar = RelationFilterBar(relation_type, self)
        self._table_stack = QStackedWidget(self)
        self._table = RelationTableView(relation_type, self)
        self._empty_state = self._build_empty_state(entity_title)
        self._row_count: int = 0

        self._setup_ui()
        self._connect_signals()
        self.set_kpi_data(RelationKpiData())
        self.set_records([])

    def _build_empty_state(self, entity_title: str) -> QFrame:
        """Membangun tampilan informasi saat data tabel sedang kosong.

        Args:
            entity_title: Nama jenis entitas ('Pelanggan' atau 'Supplier').

        Returns:
            QFrame berisi judul dan arahan singkat untuk kondisi tabel kosong.
        """
        container = QFrame(self)
        container.setObjectName("EmptyStateCard")
        layout = QVBoxLayout(container)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(10)

        icon_holder = QLabel(container)
        icon_holder.setObjectName("EmptyStateIcon")
        icon_holder.setFixedSize(64, 64)
        icon_holder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_holder.setPixmap(
            render_svg_pixmap(
                _SVG_INBOX.replace("{color}", "#38BDF8"), size=30, dpr=2.0
            )
        )

        title = QLabel(f"Belum ada data {entity_title.lower()} yang cocok", container)
        title.setObjectName("EmptyStateTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel(
            f"Tambahkan {entity_title.lower()} baru melalui tombol di pojok kanan atas "
            "atau sesuaikan filter pencarian.",
            container,
        )
        subtitle.setObjectName("EmptyStateSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(icon_holder, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        return container

    def _setup_ui(self) -> None:
        """Menyusun tata letak vertikal KPI, filter bar, dan kontainer tabel."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        kpi_layout = QHBoxLayout()
        kpi_layout.setContentsMargins(0, 0, 0, 0)
        kpi_layout.setSpacing(12)
        kpi_layout.addWidget(self._population_card, 1)
        kpi_layout.addWidget(self._outstanding_card, 1)
        kpi_layout.addWidget(self._overdue_card, 1)

        table_wrapper = QFrame(self)
        table_wrapper.setObjectName("TableContainer")
        table_wrapper_layout = QVBoxLayout(table_wrapper)
        table_wrapper_layout.setContentsMargins(0, 0, 0, 0)
        table_wrapper_layout.setSpacing(0)

        self._table_stack.addWidget(self._table)
        self._table_stack.addWidget(self._empty_state)
        table_wrapper_layout.addWidget(self._table_stack)

        layout.addLayout(kpi_layout)
        layout.addWidget(self._filter_bar)
        layout.addWidget(table_wrapper, 1)

    def _connect_signals(self) -> None:
        """Meneruskan seluruh sinyal dari filter bar dan tabel ke level panel."""
        self._filter_bar.filter_changed.connect(self.filter_changed.emit)
        self._filter_bar.refresh_requested.connect(self.refresh_requested.emit)
        self._table.detail_requested.connect(self.detail_requested.emit)
        self._table.payment_requested.connect(self.payment_requested.emit)
        self._table.edit_requested.connect(self.edit_requested.emit)
        self._table.toggle_active_requested.connect(self.toggle_active_requested.emit)
        self._table.phone_copied.connect(self.phone_copied.emit)

    def set_kpi_data(self, kpi: RelationKpiData) -> None:
        """Memperbarui nilai ketiga kartu KPI pada panel ini.

        Args:
            kpi: Objek RelationKpiData berisi ringkasan terbaru dari backend.
        """
        entity = "pelanggan" if self._relation_type == "customer" else "supplier"
        self._population_card.set_metrics(
            value_text=f"{kpi.active_count:,}".replace(",", "."),
            hint_text=f"Dari total {kpi.total_count} {entity} terdaftar",
            accent_role="primary",
        )
        self._outstanding_card.set_metrics(
            value_text=format_rupiah(kpi.outstanding_total),
            hint_text=f"{kpi.outstanding_relation_count} {entity} memiliki tagihan berjalan",
            accent_role="warning" if kpi.outstanding_total > 0 else "success",
        )
        self._overdue_card.set_metrics(
            value_text=f"{kpi.overdue_invoice_count} Nota",
            hint_text=(
                "Perlu segera ditindaklanjuti"
                if kpi.overdue_invoice_count > 0
                else "Tidak ada nota lewat jatuh tempo"
            ),
            accent_role="danger" if kpi.overdue_invoice_count > 0 else "success",
        )

    def set_records(self, records: list[RelationRecord]) -> None:
        """Memperbarui isi tabel dan beralih otomatis ke empty state bila kosong.

        Args:
            records: Daftar objek RelationRecord hasil query backend.
        """
        self._row_count = len(records)
        self._table.set_records(records)
        self._table_stack.setCurrentIndex(0 if records else 1)

    def get_row_count(self) -> int:
        """Mengembalikan jumlah baris data yang sedang ditampilkan pada tabel.

        Returns:
            Bilangan bulat jumlah baris aktif di tabel.
        """
        return self._row_count

    def get_filter_state(self) -> RelationFilterState:
        """Mengembalikan status filter saat ini dari bilah filter panel.

        Returns:
            Objek RelationFilterState terkini.
        """
        return self._filter_bar.get_filter_state()

    def focus_search(self) -> None:
        """Mengarahkan fokus kursor ke kolom pencarian panel ini."""
        self._filter_bar.focus_search()

    def clear_search(self) -> None:
        """Membersihkan input pencarian pada panel ini."""
        self._filter_bar.clear_search()

    def set_loading(self, is_loading: bool) -> None:
        """Menampilkan status pemuatan pada bilah filter panel.

        Args:
            is_loading: True saat memuat data, False saat selesai.
        """
        self._filter_bar.set_loading(is_loading)


class RelationManagementPage(QWidget):
    """Halaman utama manajemen Pelanggan dan Supplier berbasis QStackedWidget.

    Halaman ini memaksimalkan ruang kerja tanpa QTabWidget dengan memadukan
    header kompak, tombol pengalih segmen dinamis, tombol aksi primer kontekstual,
    dan QStackedWidget berisi panel Pelanggan serta Supplier yang independen.

    Attributes:
        active_mode_changed: Dipancarkan saat mode aktif berubah ('customer'/'supplier').
        add_relation_requested: Dipancarkan saat tombol Tambah ditekan.
        edit_relation_requested: Dipancarkan saat tombol Edit baris ditekan.
        detail_relation_requested: Dipancarkan saat Detail/klik ganda baris dipicu.
        payment_relation_requested: Dipancarkan saat tombol Bayar/Terima ditekan.
        toggle_active_requested: Dipancarkan saat status aktif relasi diubah.
        filter_changed: Dipancarkan saat filter atau pencarian berubah.
        refresh_requested: Dipancarkan saat muat ulang data diminta.
        phone_copied: Dipancarkan saat nomor telepon disalin ke clipboard.
    """

    active_mode_changed = Signal(str)
    add_relation_requested = Signal(str)
    edit_relation_requested = Signal(str, int)
    detail_relation_requested = Signal(str, int)
    payment_relation_requested = Signal(str, int)
    toggle_active_requested = Signal(str, int, bool)
    filter_changed = Signal(str, object)
    refresh_requested = Signal(str)
    phone_copied = Signal(str, str)
    page_entered = Signal()

    _relasi_helper: RelasiHelper
    _relasi_backend: RelasiBackend

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi halaman RelationManagementPage lengkap dengan shortcut.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("RelationManagementPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._active_mode: RelationType = "customer"
        self._header_badge = QLabel(self)
        self._title_label = QLabel("Pelanggan & Supplier", self)
        self._subtitle_label = QLabel(self)
        self._switcher = RelationSwitcherWidget(self)
        self._add_button = QPushButton(self)
        self._content_stack = QStackedWidget(self)

        self._customer_panel = RelationPanelWidget("customer", self)
        self._supplier_panel = RelationPanelWidget("supplier", self)
        self._panels: dict[RelationType, RelationPanelWidget] = {
            "customer": self._customer_panel,
            "supplier": self._supplier_panel,
        }

        self._footer_count_label = QLabel("Menampilkan 0 pelanggan", self)
        self._footer_feedback_label = QLabel("", self)
        self._feedback_timer = QTimer(self)
        self._feedback_timer.setSingleShot(True)
        self._feedback_timer.setInterval(2600)

        self._shortcuts: list[QShortcut] = []

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._setup_shortcuts()
        self._sync_mode_ui()

    def _setup_ui(self) -> None:
        """Menyusun struktur header, QStackedWidget konten, dan footer ringkas."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(18, 14, 18, 12)
        root_layout.setSpacing(12)

        header_card = QFrame(self)
        header_card.setObjectName("HeaderBannerCard")
        header_layout = QHBoxLayout(header_card)
        header_layout.setContentsMargins(16, 12, 16, 12)
        header_layout.setSpacing(14)

        self._header_badge.setParent(header_card)
        self._header_badge.setObjectName("HeaderIconBadge")
        self._header_badge.setFixedSize(44, 44)
        self._header_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title_column = QVBoxLayout()
        title_column.setContentsMargins(0, 0, 0, 0)
        title_column.setSpacing(2)

        self._title_label.setParent(header_card)
        self._title_label.setObjectName("PageTitle")
        self._subtitle_label.setParent(header_card)
        self._subtitle_label.setObjectName("PageSubtitle")
        title_column.addWidget(self._title_label)
        title_column.addWidget(self._subtitle_label)

        self._switcher.setParent(header_card)
        self._add_button.setParent(header_card)
        self._add_button.setObjectName("PrimaryButton")
        self._add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._add_button.setFixedHeight(38)
        self._add_button.setMinimumWidth(178)
        self._add_button.setIcon(build_svg_icon(_SVG_USER_PLUS, "#022C22", 16))
        self._add_button.setIconSize(QSize(16, 16))
        self._add_button.setToolTip("Tambah data baru sesuai mode aktif (Ctrl+N)")
        _apply_glow_effect(
            self._add_button, "#06B6D4", alpha=85, blur_radius=16.0, offset_y=2.0
        )

        header_layout.addWidget(self._header_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        header_layout.addLayout(title_column, 1)
        header_layout.addWidget(self._switcher, 0, Qt.AlignmentFlag.AlignVCenter)
        header_layout.addWidget(self._add_button, 0, Qt.AlignmentFlag.AlignVCenter)

        self._content_stack.addWidget(self._customer_panel)
        self._content_stack.addWidget(self._supplier_panel)

        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(2, 0, 2, 0)
        footer_layout.setSpacing(12)

        self._footer_count_label.setObjectName("FooterMeta")
        self._footer_feedback_label.setObjectName("FooterFeedback")

        shortcut_hint = QLabel(
            "Ctrl+F Cari  •  Ctrl+N Tambah  •  Ctrl+Tab Ganti Mode  •  F5 Muat Ulang",
            self,
        )
        shortcut_hint.setObjectName("FooterHint")

        footer_layout.addWidget(self._footer_count_label, 0)
        footer_layout.addWidget(self._footer_feedback_label, 1)
        footer_layout.addWidget(shortcut_hint, 0)

        root_layout.addWidget(header_card)
        root_layout.addWidget(self._content_stack, 1)
        root_layout.addLayout(footer_layout)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal internal seluruh subkomponen ke sinyal publik halaman."""
        self._switcher.mode_changed.connect(self._on_switcher_changed)
        self._add_button.clicked.connect(self._on_add_clicked)
        self._feedback_timer.timeout.connect(self._clear_footer_feedback)

        self._bind_panel_signals("customer", self._customer_panel)
        self._bind_panel_signals("supplier", self._supplier_panel)

    def _bind_panel_signals(
        self,
        relation_type: RelationType,
        panel: RelationPanelWidget,
    ) -> None:
        """Mengikat sinyal dari satu panel relasi ke sinyal publik terklasifikasi.

        Args:
            relation_type: Jenis relasi panel ('customer' atau 'supplier').
            panel: Instance RelationPanelWidget yang dihubungkan.
        """
        panel.filter_changed.connect(
            lambda state, rtype=relation_type: self.filter_changed.emit(rtype, state)
        )
        panel.refresh_requested.connect(
            lambda rtype=relation_type: self.refresh_requested.emit(rtype)
        )
        panel.detail_requested.connect(
            lambda rid, rtype=relation_type: self.detail_relation_requested.emit(
                rtype, rid
            )
        )
        panel.payment_requested.connect(
            lambda rid, rtype=relation_type: self.payment_relation_requested.emit(
                rtype, rid
            )
        )
        panel.edit_requested.connect(
            lambda rid, rtype=relation_type: self.edit_relation_requested.emit(
                rtype, rid
            )
        )
        panel.toggle_active_requested.connect(
            lambda rid, target_active, rtype=relation_type: (
                self.toggle_active_requested.emit(rtype, rid, target_active)
            )
        )
        panel.phone_copied.connect(self._handle_phone_copied)

    def _setup_shortcuts(self) -> None:
        """Mendaftarkan pintasan keyboard untuk navigasi cepat halaman."""
        bindings: list[tuple[str, object]] = [
            ("Ctrl+N", self._on_add_clicked),
            ("Ctrl+F", self._focus_active_search),
            ("Ctrl+Tab", self.toggle_mode),
            ("F5", self._emit_active_refresh),
        ]
        for sequence, callback in bindings:
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            if callable(callback):
                shortcut.activated.connect(callback)
            self._shortcuts.append(shortcut)

    def _on_switcher_changed(self, relation_type: str) -> None:
        """Menangani perubahan mode dari tombol pengalih segmen.

        Args:
            relation_type: String mode baru ('customer' atau 'supplier').
        """
        target: RelationType = "supplier" if relation_type == "supplier" else "customer"
        self._active_mode = target
        self._sync_mode_ui()
        self.active_mode_changed.emit(target)

    def _on_add_clicked(self) -> None:
        """Memancarkan sinyal permintaan penambahan data untuk mode aktif."""
        self.add_relation_requested.emit(self._active_mode)

    def _focus_active_search(self) -> None:
        """Memfokuskan kolom pencarian pada panel yang sedang ditampilkan."""
        self._panels[self._active_mode].focus_search()

    def _emit_active_refresh(self) -> None:
        """Memancarkan sinyal muat ulang data untuk mode yang sedang aktif."""
        self.refresh_requested.emit(self._active_mode)

    def _handle_phone_copied(self, name: str, phone: str) -> None:
        """Menampilkan umpan balik singkat pada footer saat nomor berhasil disalin.

        Args:
            name: Nama relasi pemilik nomor.
            phone: Nomor telepon yang disalin.
        """
        self._footer_feedback_label.setText(f"Nomor {name} ({phone}) disalin")
        self._feedback_timer.start()
        self.phone_copied.emit(name, phone)

    def _clear_footer_feedback(self) -> None:
        """Menghapus pesan umpan balik sementara pada footer."""
        self._footer_feedback_label.setText("")

    def _sync_mode_ui(self) -> None:
        """Menyinkronkan indeks QStackedWidget, ikon header, label dinamis, dan footer."""
        is_customer = self._active_mode == "customer"
        self._content_stack.setCurrentIndex(0 if is_customer else 1)

        self._header_badge.setProperty("mode", self._active_mode)
        refresh_widget_style(self._header_badge)
        if is_customer:
            self._header_badge.setPixmap(
                render_svg_pixmap(
                    _SVG_USERS.replace("{color}", "#FFFFFF"), size=22, dpr=2.0
                )
            )
            self._subtitle_label.setText(
                "Kelola profil pelanggan, pantau piutang berjalan, dan catat pelunasan."
            )
            self._add_button.setText("Tambah Pelanggan")
            self._add_button.setIcon(build_svg_icon(_SVG_USER_PLUS, "#042F2E", 16))
        else:
            self._header_badge.setPixmap(
                render_svg_pixmap(
                    _SVG_TRUCK.replace("{color}", "#FFFFFF"), size=22, dpr=2.0
                )
            )
            self._subtitle_label.setText(
                "Kelola data pemasok, pantau utang pembelian, dan jadwalkan pembayaran."
            )
            self._add_button.setText("Tambah Supplier")
            self._add_button.setIcon(build_svg_icon(_SVG_USER_PLUS, "#042F2E", 16))

        self._update_footer_count()

    def _update_footer_count(self) -> None:
        """Memperbarui teks jumlah baris yang ditampilkan pada footer."""
        panel = self._panels[self._active_mode]
        entity = "pelanggan" if self._active_mode == "customer" else "supplier"
        self._footer_count_label.setText(
            f"Menampilkan {panel.get_row_count()} {entity}"
        )

    def toggle_mode(self) -> None:
        """Mengalihkan mode aktif secara bergantian antara Pelanggan dan Supplier."""
        next_mode: RelationType = (
            "supplier" if self._active_mode == "customer" else "customer"
        )
        self.set_active_mode(next_mode, emit_signal=True)

    def on_page_entered(self) -> None:
        """Hook siklus hidup yang dipanggil otomatis oleh MainShell saat halaman dibuka."""
        self.page_entered.emit()

    def set_active_mode(
        self,
        relation_type: RelationType,
        emit_signal: bool = False,
    ) -> None:
        """Mengatur mode tampilan aktif secara terprogram.

        Args:
            relation_type: Mode tujuan ('customer' atau 'supplier').
            emit_signal: Jika True, memancarkan active_mode_changed saat berubah.
        """
        changed = relation_type != self._active_mode
        self._active_mode = relation_type
        self._switcher.set_active_mode(relation_type, emit_signal=False)
        self._sync_mode_ui()
        if emit_signal and changed:
            self.active_mode_changed.emit(relation_type)

    def get_active_mode(self) -> RelationType:
        """Mengembalikan mode relasi yang sedang aktif.

        Returns:
            Literal 'customer' atau 'supplier'.
        """
        return self._active_mode

    def get_filter_state(self, relation_type: RelationType) -> RelationFilterState:
        """Mengambil keadaan filter aktif untuk panel relasi tertentu.

        Args:
            relation_type: Jenis relasi ('customer' atau 'supplier').

        Returns:
            Objek RelationFilterState panel terkait.
        """
        return self._panels[relation_type].get_filter_state()

    def set_relation_records(
        self,
        relation_type: RelationType,
        records: list[RelationRecord],
    ) -> None:
        """Memperbarui data tabel untuk panel pelanggan atau supplier.

        Args:
            relation_type: Jenis relasi target ('customer' atau 'supplier').
            records: Daftar objek RelationRecord dari backend.
        """
        self._panels[relation_type].set_records(records)
        if relation_type == self._active_mode:
            self._update_footer_count()

    def set_kpi_data(
        self,
        relation_type: RelationType,
        kpi: RelationKpiData,
    ) -> None:
        """Memperbarui kartu KPI dan angka badge pengalih untuk panel tertentu.

        Args:
            relation_type: Jenis relasi target ('customer' atau 'supplier').
            kpi: Objek RelationKpiData dari backend.
        """
        self._panels[relation_type].set_kpi_data(kpi)
        self._switcher.set_badge_count(relation_type, kpi.active_count)

    def set_mode_badge_count(self, relation_type: RelationType, count: int) -> None:
        """Memperbarui angka badge pada tombol pengalih segmen secara mandiri.

        Args:
            relation_type: Jenis relasi target ('customer' atau 'supplier').
            count: Jumlah data yang ditampilkan pada badge tombol.
        """
        self._switcher.set_badge_count(relation_type, count)

    def set_loading_state(
        self,
        relation_type: RelationType,
        is_loading: bool,
    ) -> None:
        """Mengatur indikator status pemuatan pada panel tertentu.

        Args:
            relation_type: Jenis relasi target ('customer' atau 'supplier').
            is_loading: True jika sedang memproses pengambilan data.
        """
        self._panels[relation_type].set_loading(is_loading)

    def clear_search(self, relation_type: RelationType) -> None:
        """Mengosongkan kolom pencarian pada panel relasi yang ditentukan.

        Args:
            relation_type: Jenis relasi target ('customer' atau 'supplier').
        """
        self._panels[relation_type].clear_search()

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS tema gelap bergradiasi neon yang hidup dan modern."""
        self.setStyleSheet(
            """
            QWidget#RelationManagementPage {
                background: qlineargradient(
                    spread:pad, x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0F1326, stop:1 #090B14
                );
                color: #E2E8F0;
                font-family: "Segoe UI", "Inter", sans-serif;
            }
            QFrame#HeaderBannerCard {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #141B35, stop:0.55 #131930, stop:1 #1A1635
                );
                border: 1px solid #26345C;
                border-radius: 14px;
            }
            QLabel#HeaderIconBadge {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #06B6D4, stop:1 #3B82F6
                );
                border: 1px solid #67E8F9;
                border-radius: 12px;
            }
            QLabel#HeaderIconBadge[mode="supplier"] {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #8B5CF6, stop:1 #EC4899
                );
                border: 1px solid #F472B6;
            }
            QLabel#PageTitle {
                color: #F8FAFC;
                font-size: 20px;
                font-weight: 800;
                background: transparent;
            }
            QLabel#PageSubtitle {
                color: #94A3B8;
                font-size: 12px;
                background: transparent;
            }
            QFrame#RelationSwitcher {
                background-color: #0B1020;
                border: 1.5px solid #253256;
                border-radius: 11px;
            }
            QPushButton#SwitcherButton {
                background-color: transparent;
                color: #94A3B8;
                border: none;
                border-radius: 8px;
                padding: 0px 14px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#SwitcherButton:hover {
                color: #F8FAFC;
                background-color: rgba(56, 189, 248, 0.10);
            }
            QPushButton#SwitcherButton[active="true"] {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4, stop:1 #2563EB
                );
                color: #FFFFFF;
                border: 1px solid #38BDF8;
            }
            QPushButton#PrimaryButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #22D3EE, stop:1 #10B981
                );
                color: #022C22;
                border: 1px solid #6EE7B7;
                border-radius: 10px;
                padding: 0px 16px;
                font-size: 13px;
                font-weight: 800;
            }
            QPushButton#PrimaryButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #67E8F9, stop:1 #34D399
                );
            }
            QPushButton#PrimaryButton:pressed {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4, stop:1 #059669
                );
            }
            QPushButton#SecondaryButton {
                background-color: #131B32;
                color: #E2E8F0;
                border: 1.5px solid #2D406E;
                border-radius: 8px;
                padding: 0px 12px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#SecondaryButton:hover {
                background-color: #1A2648;
                border-color: #38BDF8;
                color: #FFFFFF;
            }
            QPushButton#SecondaryButton:disabled {
                color: #64748B;
                border-color: #1E293B;
            }
            QFrame#KpiCard {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #141B33, stop:1 #0F1426
                );
                border: 1px solid #25335A;
                border-top: 3px solid #38BDF8;
                border-radius: 12px;
            }
            QFrame#KpiCard[accentRole="warning"] {
                border-top: 3px solid #FBBF24;
            }
            QFrame#KpiCard[accentRole="danger"] {
                border-top: 3px solid #FB7185;
            }
            QFrame#KpiCard[accentRole="success"] {
                border-top: 3px solid #34D399;
            }
            QLabel#KpiIconBadge {
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.35);
                border-radius: 10px;
            }
            QLabel#KpiIconBadge[accentRole="warning"] {
                background-color: rgba(251, 191, 36, 0.14);
                border: 1px solid rgba(251, 191, 36, 0.38);
            }
            QLabel#KpiIconBadge[accentRole="danger"] {
                background-color: rgba(251, 113, 133, 0.14);
                border: 1px solid rgba(251, 113, 133, 0.38);
            }
            QLabel#KpiIconBadge[accentRole="success"] {
                background-color: rgba(52, 211, 153, 0.14);
                border: 1px solid rgba(52, 211, 153, 0.38);
            }
            QLabel#KpiTitle {
                color: #94A3B8;
                font-size: 11px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#KpiValue {
                color: #F8FAFC;
                font-size: 21px;
                font-weight: 800;
                background: transparent;
            }
            QLabel#KpiValue[accentRole="primary"] {
                color: #38BDF8;
            }
            QLabel#KpiValue[accentRole="warning"] {
                color: #FBBF24;
            }
            QLabel#KpiValue[accentRole="danger"] {
                color: #FB7185;
            }
            QLabel#KpiValue[accentRole="success"] {
                color: #34D399;
            }
            QLabel#KpiHint {
                color: #64748B;
                font-size: 11px;
                background: transparent;
            }
            QFrame#FilterBar {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #131A30, stop:1 #111629
                );
                border: 1px solid #25335A;
                border-radius: 12px;
            }
            QLineEdit#SearchInput {
                background-color: #0B1020;
                color: #F8FAFC;
                border: 1.5px solid #26345C;
                border-radius: 8px;
                padding: 0px 10px 0px 4px;
                font-size: 12px;
                selection-background-color: #0EA5E9;
            }
            QLineEdit#SearchInput:hover {
                border-color: #3B82F6;
            }
            QLineEdit#SearchInput:focus {
                border-color: #22D3EE;
                background-color: #0F172E;
            }
            QComboBox#FilterCombo {
                background-color: #0B1020;
                color: #E2E8F0;
                border: 1.5px solid #26345C;
                border-radius: 8px;
                padding: 0px 26px 0px 10px;
                font-size: 12px;
                font-weight: 600;
            }
            QComboBox#FilterCombo:hover {
                border-color: #3B82F6;
                background-color: #101932;
            }
            QComboBox#FilterCombo:focus {
                border-color: #22D3EE;
            }
            QComboBox#FilterCombo::drop-down {
                border: none;
                width: 24px;
                background: transparent;
            }
            QComboBox#FilterCombo::down-arrow {
                image: none;
                width: 0px;
                height: 0px;
            }
            QFrame#TableContainer {
                background-color: #111629;
                border: 1px solid #25335A;
                border-radius: 12px;
            }
            QTableWidget#RelationTable {
                background-color: transparent;
                alternate-background-color: #141B31;
                color: #E2E8F0;
                border: none;
                border-radius: 12px;
                font-size: 12px;
                selection-background-color: rgba(56, 189, 248, 0.16);
                selection-color: #FFFFFF;
                outline: 0;
            }
            QTableWidget#RelationTable::item {
                padding: 0px 10px;
                border-bottom: 1px solid #1E2947;
            }
            QTableWidget#RelationTable::item:selected {
                background-color: rgba(56, 189, 248, 0.16);
                color: #FFFFFF;
            }
            QHeaderView::section {
                background-color: #16203B;
                color: #7DD3FC;
                border: none;
                border-bottom: 2px solid #2563EB;
                padding: 10px 10px;
                font-size: 11px;
                font-weight: 800;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            QWidget#TransparentCell {
                background-color: transparent;
                border: none;
            }
            QLabel#CellPhoneText {
                color: #CBD5E1;
                font-size: 12px;
                background: transparent;
            }
            QPushButton#InlineCopyButton {
                background-color: rgba(56, 189, 248, 0.12);
                color: #38BDF8;
                border: 1px solid rgba(56, 189, 248, 0.30);
                border-radius: 6px;
                padding: 0px 7px;
                font-size: 10px;
                font-weight: 700;
            }
            QPushButton#InlineCopyButton:hover {
                background-color: rgba(56, 189, 248, 0.25);
                border-color: #38BDF8;
            }
            QLabel#OutstandingAmount {
                font-size: 12px;
                font-weight: 800;
                background: transparent;
            }
            QLabel#OutstandingAmount[billingState="clear"] {
                color: #34D399;
                font-weight: 600;
            }
            QLabel#OutstandingAmount[billingState="pending"] {
                color: #FBBF24;
            }
            QLabel#OutstandingAmount[billingState="overdue"] {
                color: #FB7185;
            }
            QLabel#DueDateSubtext {
                color: #94A3B8;
                font-size: 10px;
                background: transparent;
            }
            QLabel#DueDateSubtext[overdue="true"] {
                color: #FDA4AF;
                font-weight: 700;
            }
            QLabel#StatusBadge {
                border-radius: 12px;
                font-size: 11px;
                font-weight: 700;
                padding: 0px 8px;
            }
            QLabel#StatusBadge[active="true"] {
                background-color: rgba(52, 211, 153, 0.15);
                border: 1px solid rgba(52, 211, 153, 0.45);
                color: #34D399;
            }
            QLabel#StatusBadge[active="false"] {
                background-color: rgba(148, 163, 184, 0.14);
                border: 1px solid rgba(148, 163, 184, 0.30);
                color: #94A3B8;
            }
            QPushButton#RowActionNeutral {
                background-color: rgba(148, 163, 184, 0.10);
                color: #E2E8F0;
                border: 1px solid rgba(148, 163, 184, 0.25);
                border-radius: 7px;
                padding: 0px 8px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton#RowActionNeutral:hover {
                background-color: rgba(56, 189, 248, 0.18);
                border-color: #38BDF8;
                color: #FFFFFF;
            }
            QPushButton#RowActionAccent {
                background-color: rgba(34, 211, 238, 0.14);
                color: #22D3EE;
                border: 1px solid rgba(34, 211, 238, 0.40);
                border-radius: 7px;
                padding: 0px 8px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton#RowActionAccent:hover {
                background-color: rgba(34, 211, 238, 0.28);
                border-color: #67E8F9;
                color: #FFFFFF;
            }
            QPushButton#RowActionAccent:disabled {
                background-color: rgba(30, 41, 59, 0.35);
                border-color: rgba(51, 65, 85, 0.35);
                color: #475569;
            }
            QPushButton#RowActionDanger {
                background-color: rgba(251, 113, 133, 0.12);
                color: #FDA4AF;
                border: 1px solid rgba(251, 113, 133, 0.35);
                border-radius: 7px;
                padding: 0px 8px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton#RowActionDanger:hover {
                background-color: rgba(251, 113, 133, 0.26);
                border-color: #FB7185;
                color: #FFFFFF;
            }
            QPushButton#RowActionSuccess {
                background-color: rgba(52, 211, 153, 0.12);
                color: #34D399;
                border: 1px solid rgba(52, 211, 153, 0.38);
                border-radius: 7px;
                padding: 0px 8px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton#RowActionSuccess:hover {
                background-color: rgba(52, 211, 153, 0.26);
                border-color: #6EE7B7;
                color: #FFFFFF;
            }
            QFrame#EmptyStateCard {
                background-color: transparent;
                border: none;
            }
            QLabel#EmptyStateIcon {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(56, 189, 248, 0.18),
                    stop:1 rgba(139, 92, 246, 0.18)
                );
                border: 1.5px solid rgba(56, 189, 248, 0.40);
                border-radius: 32px;
            }
            QLabel#EmptyStateTitle {
                color: #E2E8F0;
                font-size: 15px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#EmptyStateSubtitle {
                color: #64748B;
                font-size: 12px;
                background: transparent;
            }
            QLabel#FooterMeta {
                color: #94A3B8;
                font-size: 11px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#FooterFeedback {
                color: #34D399;
                font-size: 11px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#FooterHint {
                color: #64748B;
                font-size: 11px;
                background: transparent;
            }
            QScrollBar:vertical {
                background-color: #0D1224;
                width: 8px;
                margin: 0px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: #2D3E6B;
                min-height: 28px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #38BDF8;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar:horizontal {
                background-color: #0D1224;
                height: 8px;
                margin: 0px;
                border-radius: 4px;
            }
            QScrollBar::handle:horizontal {
                background-color: #2D3E6B;
                min-width: 28px;
                border-radius: 4px;
            }
            QScrollBar::handle:horizontal:hover {
                background-color: #38BDF8;
            }
            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {
                width: 0px;
            }
            """
        )


class RelationManagementWindow(FramelessMainWindow):
    """Jendela frameless mandiri yang membungkus RelationManagementPage.

    Mengintegrasikan CustomTitleBar dari customwindowtitlebar.py dengan
    halaman manajemen Pelanggan dan Supplier serta menyinkronkan judul
    title bar sesuai mode aktif.

    Attributes:
        page: Instance RelationManagementPage sebagai konten utama jendela.
    """

    def __init__(
        self,
        icon_config: TitleBarIconConfig | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi RelationManagementWindow beserta halaman relasi.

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
            page_title="Pelanggan & Supplier - Pelanggan",
            parent=parent,
        )
        self.page = RelationManagementPage(self)
        self.set_content_widget(self.page)
        self.page.active_mode_changed.connect(self._sync_window_title)

    def _sync_window_title(self, relation_type: str) -> None:
        """Memperbarui judul pada CustomTitleBar mengikuti mode aktif.

        Args:
            relation_type: Mode aktif ('customer' atau 'supplier').
        """
        suffix = "Pelanggan" if relation_type == "customer" else "Supplier"
        self.setWindowTitle(f"Pelanggan & Supplier - {suffix}")
