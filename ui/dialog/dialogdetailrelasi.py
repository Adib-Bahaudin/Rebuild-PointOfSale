"""Dialog ringkasan detail profil, daftar nota, dan riwayat pembayaran relasi."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.relasi_backend import RelationDetailDTO
from util.customdialog import CustomDialog, DialogTitleBarConfig
from util.helper.formatrupiah import format_rupiah
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap

_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
_CENTER = Qt.AlignmentFlag.AlignCenter

_TITLEBAR_CONFIG = DialogTitleBarConfig(
    titlebar_color="#0D1020",
    title_text_color="#F1F5F9",
    border_color="#2A3256",
    background_color="#101324",
)

_SVG_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
    'stroke-linejoin="round">{body}</svg>'
)

_ICON_USER = (
    '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>'
    '<circle cx="12" cy="7" r="4"/>'
)
_ICON_BUILDING = (
    '<rect width="16" height="20" x="4" y="2" rx="2" ry="2"/>'
    '<path d="M9 22v-4h6v4"/>'
    '<path d="M8 6h.01"/><path d="M16 6h.01"/><path d="M12 6h.01"/>'
    '<path d="M12 10h.01"/><path d="M12 14h.01"/><path d="M16 10h.01"/>'
    '<path d="M16 14h.01"/><path d="M8 10h.01"/><path d="M8 14h.01"/>'
)
_ICON_PHONE = (
    '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 '
    "19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3"
    "a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11"
    "L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 "
    '12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>'
)
_ICON_MAP_PIN = (
    '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>'
    '<circle cx="12" cy="10" r="3"/>'
)
_ICON_RECEIPT = (
    '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2'
    'l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/>'
    '<path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/>'
    '<path d="M12 17.5v-11"/>'
)
_ICON_TRENDING = (
    '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/>'
    '<polyline points="16 7 22 7 22 13"/>'
)
_ICON_ALERT_CIRCLE = (
    '<circle cx="12" cy="12" r="10"/>'
    '<line x1="12" x2="12" y1="8" y2="12"/>'
    '<line x1="12" x2="12.01" y1="16" y2="16"/>'
)
_ICON_CHECK_CIRCLE = (
    '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
    '<polyline points="22 4 12 14.01 9 11.01"/>'
)
_ICON_ARCHIVE = (
    '<rect width="20" height="5" x="2" y="3" rx="1"/>'
    '<path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/>'
    '<path d="M10 12h4"/>'
)
_ICON_CALENDAR = (
    '<rect width="18" height="18" x="3" y="4" rx="2" ry="2"/>'
    '<line x1="16" x2="16" y1="2" y2="6"/>'
    '<line x1="8" x2="8" y1="2" y2="6"/>'
    '<line x1="3" x2="21" y1="10" y2="10"/>'
)
_ICON_CREDIT_CARD = (
    '<rect width="20" height="14" x="2" y="5" rx="2"/>'
    '<line x1="2" x2="22" y1="10" y2="10"/>'
)
_ICON_WALLET = (
    '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3'
    'a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/>'
    '<path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>'
)
_ICON_CLOSE = '<path d="M18 6 6 18"/><path d="M6 6l12 12"/>'
_ICON_INBOX = (
    '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/>'
    '<path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6'
    'l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>'
)


@dataclass(frozen=True)
class _RelationTheme:
    """Konfigurasi palet warna neon dan ikon berdasarkan tipe relasi."""

    accent_primary: str
    accent_secondary: str
    accent_tint_bg: str
    accent_border: str
    glow_rgba: tuple[int, int, int, int]
    avatar_icon: str


@dataclass(frozen=True)
class _StatCardSpec:
    """Spesifikasi konten dan gaya visual untuk satu kartu statistik."""

    key: str
    value: str
    accent: str
    tint_bg: str
    icon_body: str


@dataclass(frozen=True)
class _PillPalette:
    """Palet warna untuk komponen pil status dan metode pada tabel."""

    text_color: str
    bg_color: str
    border_color: str


_CUSTOMER_THEME = _RelationTheme(
    accent_primary="#22D3EE",
    accent_secondary="#6366F1",
    accent_tint_bg="rgba(34, 211, 238, 0.14)",
    accent_border="rgba(56, 189, 248, 0.42)",
    glow_rgba=(34, 211, 238, 105),
    avatar_icon=_ICON_USER,
)

_SUPPLIER_THEME = _RelationTheme(
    accent_primary="#F472B6",
    accent_secondary="#A855F7",
    accent_tint_bg="rgba(244, 114, 182, 0.14)",
    accent_border="rgba(232, 121, 249, 0.42)",
    glow_rgba=(236, 72, 153, 105),
    avatar_icon=_ICON_BUILDING,
)

_DIALOG_QSS = """
QWidget#CustomDialogContent {
    background-color: transparent;
    font-family: "Segoe UI", "Inter", sans-serif;
}
QFrame#sectionCard {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 #171C33,
        stop: 1 #111528
    );
    border: 1px solid #262E52;
    border-radius: 14px;
}
QFrame#metaChip {
    background-color: rgba(12, 16, 32, 0.62);
    border: 1px solid rgba(148, 163, 184, 0.18);
    border-radius: 8px;
}
QFrame#footerDivider {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 rgba(56, 189, 248, 0.05),
        stop: 0.35 rgba(56, 189, 248, 0.35),
        stop: 0.65 rgba(168, 85, 247, 0.35),
        stop: 1 rgba(168, 85, 247, 0.05)
    );
    max-height: 1px;
    min-height: 1px;
    border: none;
}
QLabel#headerTitle {
    color: #F8FAFC;
    font-size: 18px;
    font-weight: 800;
    background: transparent;
}
QLabel#metaChipText {
    color: #CBD5E1;
    font-size: 12px;
    font-weight: 500;
    background: transparent;
}
QLabel#statKey {
    color: #94A3B8;
    font-size: 10px;
    font-weight: 700;
    background: transparent;
}
QLabel#statValue {
    font-size: 15px;
    font-weight: 800;
    background: transparent;
}
QLabel#sectionTitle {
    color: #E2E8F0;
    font-size: 12px;
    font-weight: 800;
    background: transparent;
}
QLabel#emptyStateTitle {
    color: #94A3B8;
    font-size: 12px;
    font-weight: 600;
    background: transparent;
}
QTableWidget#dataTable {
    background-color: #0D101E;
    alternate-background-color: #12172B;
    color: #E2E8F0;
    border: 1px solid #242B4A;
    border-radius: 10px;
    gridline-color: transparent;
    font-size: 12px;
    outline: 0;
    selection-background-color: transparent;
}
QTableWidget#dataTable::item {
    padding: 4px 10px;
    border-bottom: 1px solid rgba(51, 65, 102, 0.32);
}
QTableWidget#dataTable::item:hover {
    background-color: rgba(56, 189, 248, 0.10);
}
QTableWidget#dataTable::item:selected {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 rgba(34, 211, 238, 0.22),
        stop: 1 rgba(129, 140, 248, 0.22)
    );
    color: #F8FAFC;
}
QTableWidget#dataTable QTableCornerButton::section {
    background-color: #1A203B;
    border: none;
}
QHeaderView::section {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 #1F2647,
        stop: 1 #171D37
    );
    color: #CBD5E1;
    border: none;
    border-bottom: 2px solid #323D6E;
    padding: 6px 10px;
    min-height: 30px;
    font-size: 11px;
    font-weight: 700;
}
QHeaderView::section:first {
    border-top-left-radius: 9px;
}
QHeaderView::section:last {
    border-top-right-radius: 9px;
}
QScrollBar:vertical {
    background: #0D101E;
    width: 8px;
    margin: 4px 2px 4px 2px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background-color: #33416E;
    min-height: 28px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 #22D3EE,
        stop: 1 #818CF8
    );
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
    background: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}
QScrollBar:horizontal {
    background: #0D101E;
    height: 8px;
    margin: 2px 4px 2px 4px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background-color: #33416E;
    min-width: 28px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #22D3EE,
        stop: 1 #818CF8
    );
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
    background: none;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
}
QPushButton#secondaryBtn {
    background-color: rgba(30, 38, 68, 0.85);
    color: #E2E8F0;
    border: 1px solid #3B4675;
    border-radius: 10px;
    padding: 0px 18px;
    min-height: 36px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#secondaryBtn:hover {
    background-color: rgba(45, 56, 98, 0.95);
    border: 1px solid #6366F1;
    color: #FFFFFF;
}
QPushButton#secondaryBtn:pressed {
    background-color: #1E2544;
}
QPushButton#primaryBtn {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #10B981,
        stop: 0.55 #06B6D4,
        stop: 1 #38BDF8
    );
    color: #06131A;
    border: 1px solid rgba(103, 232, 249, 0.65);
    border-radius: 10px;
    padding: 0px 20px;
    min-height: 36px;
    font-size: 13px;
    font-weight: 800;
}
QPushButton#primaryBtn:hover {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #34D399,
        stop: 0.55 #22D3EE,
        stop: 1 #7DD3FC
    );
    border: 1px solid #A5F3FC;
}
QPushButton#primaryBtn:pressed {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #059669,
        stop: 1 #0891B2
    );
}
"""


class RelationDetailDialog(CustomDialog):
    """Dialog tampilan detail profil, daftar nota, dan riwayat pembayaran relasi.

    Attributes:
        pay_requested: Penanda apakah pengguna menekan tombol permintaan pembayaran.
    """

    def __init__(
        self,
        detail: RelationDetailDTO,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi RelationDetailDialog dengan data lengkap relasi.

        Args:
            detail: Objek RelationDetailDTO dari RelasiBackend.
            parent: Widget induk opsional.
        """
        super().__init__(parent, titlebar_config=_TITLEBAR_CONFIG)
        self.pay_requested: bool = False
        self._detail = detail
        self._is_customer = detail.profile.relation_type == "customer"
        self._theme = _CUSTOMER_THEME if self._is_customer else _SUPPLIER_THEME

        entity = "Pelanggan" if self._is_customer else "Supplier"
        self.setWindowTitle(f"Detail {entity} - {detail.profile.name}")
        self.setMinimumSize(880, 600)
        self.content_widget.setStyleSheet(_DIALOG_QSS)

        self._setup_ui(entity)

    def _setup_ui(self, entity: str) -> None:
        """Menyusun tata letak utama dialog detail relasi.

        Args:
            entity: Label jenis entitas relasi (Pelanggan atau Supplier).
        """
        layout = QVBoxLayout()
        layout.setContentsMargins(18, 14, 18, 16)
        layout.setSpacing(12)
        self.setLayout(layout)

        layout.addWidget(self._build_header_card(entity))
        layout.addLayout(self._build_stats_row())
        layout.addWidget(self._build_invoice_section(), 3)
        layout.addWidget(self._build_payment_section(), 2)

        divider = QFrame(self.content_widget)
        divider.setObjectName("footerDivider")
        layout.addWidget(divider)
        layout.addLayout(self._build_footer_actions())

    def _build_header_card(self, entity: str) -> QFrame:
        """Membuat kartu profil utama dengan avatar gradasi neon dan metadata.

        Args:
            entity: Label jenis entitas relasi.

        Returns:
            Widget QFrame yang berisi informasi profil relasi.
        """
        profile = self._detail.profile
        header = QFrame(self.content_widget)
        header.setObjectName("headerCard")
        header.setStyleSheet(
            "QFrame#headerCard {"
            "background-color: qlineargradient("
            "x1:0, y1:0, x2:1, y2:1,"
            "stop:0 #1C2342, stop:0.55 #151A32, stop:1 #1C1838);"
            f"border: 1px solid {self._theme.accent_border};"
            f"border-left: 4px solid {self._theme.accent_primary};"
            "border-radius: 14px;"
            "}"
        )

        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(16, 14, 16, 14)
        header_row.setSpacing(14)

        avatar_badge = QLabel(header)
        avatar_badge.setFixedSize(52, 52)
        avatar_badge.setAlignment(_CENTER)
        avatar_badge.setStyleSheet(
            "background-color: qlineargradient("
            "x1:0, y1:0, x2:1, y2:1,"
            f"stop:0 {self._theme.accent_primary}, "
            f"stop:1 {self._theme.accent_secondary});"
            "border: 1px solid rgba(255, 255, 255, 0.25);"
            "border-radius: 14px;"
        )
        avatar_badge.setPixmap(
            render_svg_pixmap(
                _SVG_TEMPLATE.format(
                    color="#0B1020",
                    stroke=2.2,
                    body=self._theme.avatar_icon,
                ),
                size=26,
                dpr=3.0,
            )
        )
        self._apply_glow_effect(avatar_badge, self._theme.glow_rgba, blur_radius=20.0)

        info_col = QVBoxLayout()
        info_col.setSpacing(7)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)

        name_lbl = QLabel(profile.name, header)
        name_lbl.setObjectName("headerTitle")

        entity_pill = self._create_icon_pill(
            text=entity.upper(),
            icon_body=self._theme.avatar_icon,
            palette=_PillPalette(
                text_color=self._theme.accent_primary,
                bg_color=self._theme.accent_tint_bg,
                border_color=self._theme.accent_border,
            ),
            parent=header,
        )

        is_active = profile.is_active
        status_pill = self._create_icon_pill(
            text="AKTIF" if is_active else "ARSIP",
            icon_body=_ICON_CHECK_CIRCLE if is_active else _ICON_ARCHIVE,
            palette=_PillPalette(
                text_color="#34D399" if is_active else "#94A3B8",
                bg_color=(
                    "rgba(16, 185, 129, 0.16)"
                    if is_active
                    else "rgba(148, 163, 184, 0.14)"
                ),
                border_color=(
                    "rgba(52, 211, 153, 0.45)"
                    if is_active
                    else "rgba(148, 163, 184, 0.35)"
                ),
            ),
            parent=header,
        )

        title_row.addWidget(name_lbl)
        title_row.addWidget(entity_pill)
        title_row.addWidget(status_pill)
        title_row.addStretch(1)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(8)
        phone_chip = self._create_meta_chip(
            icon_body=_ICON_PHONE,
            icon_color="#38BDF8",
            text=profile.phone or "-",
            parent=header,
            wrap_text=False,
        )
        address_chip = self._create_meta_chip(
            icon_body=_ICON_MAP_PIN,
            icon_color="#C084FC",
            text=profile.address or "-",
            parent=header,
            wrap_text=True,
        )
        meta_row.addWidget(phone_chip)
        meta_row.addWidget(address_chip, 1)

        info_col.addLayout(title_row)
        info_col.addLayout(meta_row)

        header_row.addWidget(avatar_badge)
        header_row.addLayout(info_col, 1)
        return header

    def _build_stats_row(self) -> QHBoxLayout:
        """Menyusun baris empat kartu metrik ringkas dengan aksen warna neon.

        Returns:
            Layout horizontal berisi kartu statistik relasi.
        """
        detail = self._detail
        bill_label = "SISA PIUTANG" if self._is_customer else "SISA UTANG"
        has_outstanding = detail.outstanding_amount > 0

        due_text = detail.nearest_due_date or "-"
        if detail.is_overdue and detail.nearest_due_date:
            due_text = f"{detail.nearest_due_date} (Terlewat)"

        if detail.is_overdue:
            due_accent = "#FB7185"
            due_tint = "rgba(251, 113, 133, 0.16)"
        elif detail.nearest_due_date:
            due_accent = "#FBBF24"
            due_tint = "rgba(251, 191, 36, 0.16)"
        else:
            due_accent = "#A5B4FC"
            due_tint = "rgba(165, 180, 252, 0.15)"

        specs = (
            _StatCardSpec(
                key="JUMLAH NOTA",
                value=f"{detail.transaction_count} Nota",
                accent="#38BDF8",
                tint_bg="rgba(56, 189, 248, 0.16)",
                icon_body=_ICON_RECEIPT,
            ),
            _StatCardSpec(
                key="TOTAL TRANSAKSI",
                value=format_rupiah(detail.transaction_total),
                accent="#34D399",
                tint_bg="rgba(52, 211, 153, 0.16)",
                icon_body=_ICON_TRENDING,
            ),
            _StatCardSpec(
                key=bill_label,
                value=format_rupiah(detail.outstanding_amount),
                accent="#FB7185" if has_outstanding else "#34D399",
                tint_bg=(
                    "rgba(251, 113, 133, 0.16)"
                    if has_outstanding
                    else "rgba(52, 211, 153, 0.16)"
                ),
                icon_body=_ICON_ALERT_CIRCLE if has_outstanding else _ICON_CHECK_CIRCLE,
            ),
            _StatCardSpec(
                key="JATUH TEMPO TERDEKAT",
                value=due_text,
                accent=due_accent,
                tint_bg=due_tint,
                icon_body=_ICON_CALENDAR,
            ),
        )

        stats_row = QHBoxLayout()
        stats_row.setSpacing(10)
        for spec in specs:
            stats_row.addWidget(self._create_stat_card(spec), 1)
        return stats_row

    def _create_stat_card(self, spec: _StatCardSpec) -> QFrame:
        """Membuat satu kartu statistik dengan ikon SVG dan aksen neon atas.

        Args:
            spec: Spesifikasi teks, warna aksen, dan ikon kartu.

        Returns:
            Widget QFrame untuk kartu statistik.
        """
        card = QFrame(self.content_widget)
        card.setObjectName("statCard")
        card.setStyleSheet(
            "QFrame#statCard {"
            "background-color: qlineargradient("
            "x1:0, y1:0, x2:1, y2:1, stop:0 #181E38, stop:1 #111528);"
            "border: 1px solid #262E52;"
            f"border-top: 2px solid {spec.accent};"
            "border-radius: 12px;"
            "}"
            "QFrame#statCard:hover {"
            f"border: 1px solid {spec.accent};"
            f"border-top: 2px solid {spec.accent};"
            "}"
        )

        row = QHBoxLayout(card)
        row.setContentsMargins(12, 10, 12, 10)
        row.setSpacing(10)

        icon_box = QLabel(card)
        icon_box.setFixedSize(36, 36)
        icon_box.setAlignment(_CENTER)
        icon_box.setStyleSheet(
            f"background-color: {spec.tint_bg};"
            f"border: 1px solid {spec.accent};"
            "border-radius: 10px;"
        )
        icon_box.setPixmap(
            render_svg_pixmap(
                _SVG_TEMPLATE.format(
                    color=spec.accent, stroke=2.0, body=spec.icon_body
                ),
                size=18,
                dpr=3.0,
            )
        )

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        key_lbl = QLabel(spec.key, card)
        key_lbl.setObjectName("statKey")

        val_lbl = QLabel(spec.value, card)
        val_lbl.setObjectName("statValue")
        val_lbl.setStyleSheet(f"color: {spec.accent};")

        text_col.addWidget(key_lbl)
        text_col.addWidget(val_lbl)

        row.addWidget(icon_box)
        row.addLayout(text_col, 1)
        return card

    def _build_invoice_section(self) -> QFrame:
        """Membuat kartu seksi beserta tabel daftar nota transaksi.

        Returns:
            Widget QFrame seksi daftar nota.
        """
        invoices = self._detail.invoices
        card, box = self._create_section_card(
            title="DAFTAR NOTA TRANSAKSI",
            badge_text=f"{len(invoices)} nota",
            icon_body=_ICON_RECEIPT,
            accent_color="#38BDF8",
            accent_tint="rgba(56, 189, 248, 0.16)",
        )

        if not invoices:
            box.addWidget(
                self._create_empty_state(
                    "Belum ada nota transaksi tercatat untuk relasi ini.",
                    card,
                ),
                1,
            )
            return card

        table = QTableWidget(len(invoices), 7, card)
        self._style_table(table)
        table.setHorizontalHeaderLabels(
            [
                "No. Faktur",
                "Tanggal",
                "Total",
                "Terbayar",
                "Sisa",
                "Status",
                "Jatuh Tempo",
            ]
        )

        header = table.horizontalHeader()
        if header is not None:
            for col in (0, 1, 2, 3, 4, 5):
                header.setSectionResizeMode(
                    col, QHeaderView.ResizeMode.ResizeToContents
                )
            header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)

        self._populate_invoice_table(table)
        box.addWidget(table, 1)
        return card

    def _populate_invoice_table(self, table: QTableWidget) -> None:
        """Mengisi baris tabel nota transaksi beserta badge status berwarna.

        Args:
            table: Instance QTableWidget tujuan pengisian data nota.
        """
        bold_font = QFont()
        bold_font.setBold(True)

        for idx, inv in enumerate(self._detail.invoices):
            inv_num_item = QTableWidgetItem(inv.invoice_number)
            inv_num_item.setFont(bold_font)
            inv_num_item.setForeground(QColor("#E2E8F0"))

            date_item = QTableWidgetItem(inv.transaction_date)
            date_item.setForeground(QColor("#94A3B8"))

            total_item = QTableWidgetItem(format_rupiah(inv.total))
            total_item.setTextAlignment(_RIGHT)
            total_item.setForeground(QColor("#E2E8F0"))

            paid_item = QTableWidgetItem(format_rupiah(inv.amount_paid))
            paid_item.setTextAlignment(_RIGHT)
            paid_item.setForeground(QColor("#34D399"))

            rem_item = QTableWidgetItem(format_rupiah(inv.remaining_amount))
            rem_item.setTextAlignment(_RIGHT)
            rem_item.setFont(bold_font)
            rem_item.setForeground(
                QColor("#FB7185" if inv.remaining_amount > 0 else "#34D399")
            )

            due_item = QTableWidgetItem(inv.due_date or "-")
            due_item.setTextAlignment(_CENTER)
            if inv.is_overdue:
                due_item.setFont(bold_font)
                due_item.setForeground(QColor("#FB7185"))
            else:
                due_item.setForeground(QColor("#CBD5E1"))

            table.setItem(idx, 0, inv_num_item)
            table.setItem(idx, 1, date_item)
            table.setItem(idx, 2, total_item)
            table.setItem(idx, 3, paid_item)
            table.setItem(idx, 4, rem_item)
            table.setCellWidget(
                idx,
                5,
                self._create_table_pill(
                    inv.payment_status,
                    self._resolve_status_palette(inv.payment_status, inv.is_overdue),
                    table,
                ),
            )
            table.setItem(idx, 6, due_item)

    def _build_payment_section(self) -> QFrame:
        """Membuat kartu seksi beserta tabel riwayat pembayaran.

        Returns:
            Widget QFrame seksi riwayat pembayaran.
        """
        payments = self._detail.payments
        card, box = self._create_section_card(
            title="RIWAYAT PEMBAYARAN",
            badge_text=f"{len(payments)} pembayaran",
            icon_body=_ICON_CREDIT_CARD,
            accent_color="#34D399",
            accent_tint="rgba(52, 211, 153, 0.16)",
        )

        if not payments:
            box.addWidget(
                self._create_empty_state(
                    "Belum ada riwayat pembayaran yang tercatat.",
                    card,
                ),
                1,
            )
            return card

        table = QTableWidget(len(payments), 6, card)
        self._style_table(table)
        table.setHorizontalHeaderLabels(
            ["Tanggal", "No. Faktur", "Metode", "Nominal", "Referensi", "Catatan"]
        )

        header = table.horizontalHeader()
        if header is not None:
            for col in (0, 1, 2, 3, 4):
                header.setSectionResizeMode(
                    col, QHeaderView.ResizeMode.ResizeToContents
                )
            header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)

        self._populate_payment_table(table)
        box.addWidget(table, 1)
        return card

    def _populate_payment_table(self, table: QTableWidget) -> None:
        """Mengisi baris tabel riwayat pembayaran beserta badge metode pembayaran.

        Args:
            table: Instance QTableWidget tujuan pengisian data pembayaran.
        """
        bold_font = QFont()
        bold_font.setBold(True)

        for idx, pay in enumerate(self._detail.payments):
            date_item = QTableWidgetItem(pay.payment_date)
            date_item.setForeground(QColor("#94A3B8"))

            inv_item = QTableWidgetItem(pay.invoice_number)
            inv_item.setFont(bold_font)
            inv_item.setForeground(QColor("#E2E8F0"))

            amt_item = QTableWidgetItem(format_rupiah(pay.amount))
            amt_item.setTextAlignment(_RIGHT)
            amt_item.setFont(bold_font)
            amt_item.setForeground(QColor("#34D399"))

            ref_item = QTableWidgetItem(pay.reference_number or "-")
            ref_item.setForeground(QColor("#CBD5E1"))

            notes_item = QTableWidgetItem(pay.notes or "-")
            notes_item.setForeground(QColor("#94A3B8"))

            table.setItem(idx, 0, date_item)
            table.setItem(idx, 1, inv_item)
            table.setCellWidget(
                idx,
                2,
                self._create_table_pill(
                    pay.payment_method,
                    self._resolve_method_palette(pay.payment_method),
                    table,
                ),
            )
            table.setItem(idx, 3, amt_item)
            table.setItem(idx, 4, ref_item)
            table.setItem(idx, 5, notes_item)

    def _build_footer_actions(self) -> QHBoxLayout:
        """Menyusun baris footer berisi indikator status tagihan dan tombol aksi.

        Returns:
            Layout horizontal untuk bagian bawah dialog.
        """
        has_outstanding = self._detail.outstanding_amount > 0
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        footer_hint = self._create_icon_pill(
            text=(
                "Terdapat tagihan belum lunas"
                if has_outstanding
                else "Seluruh tagihan telah lunas"
            ),
            icon_body=_ICON_ALERT_CIRCLE if has_outstanding else _ICON_CHECK_CIRCLE,
            palette=_PillPalette(
                text_color="#FDA4AF" if has_outstanding else "#6EE7B7",
                bg_color=(
                    "rgba(244, 63, 94, 0.12)"
                    if has_outstanding
                    else "rgba(16, 185, 129, 0.12)"
                ),
                border_color=(
                    "rgba(251, 113, 133, 0.35)"
                    if has_outstanding
                    else "rgba(52, 211, 153, 0.35)"
                ),
            ),
            parent=self.content_widget,
        )
        btn_row.addWidget(footer_hint)
        btn_row.addStretch(1)

        close_btn = QPushButton("Tutup", self.content_widget)
        close_btn.setObjectName("secondaryBtn")
        close_btn.setIcon(
            build_svg_icon(
                _SVG_TEMPLATE.format(color="#E2E8F0", stroke=2.0, body=_ICON_CLOSE),
                size=14,
                dpr=3.0,
            )
        )
        close_btn.setIconSize(QSize(14, 14))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.reject)
        btn_row.addWidget(close_btn)

        if has_outstanding:
            pay_btn = QPushButton(
                "Terima Pembayaran" if self._is_customer else "Bayar Utang",
                self.content_widget,
            )
            pay_btn.setObjectName("primaryBtn")
            pay_btn.setIcon(
                build_svg_icon(
                    _SVG_TEMPLATE.format(
                        color="#06131A", stroke=2.2, body=_ICON_WALLET
                    ),
                    size=15,
                    dpr=3.0,
                )
            )
            pay_btn.setIconSize(QSize(15, 15))
            pay_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            pay_btn.clicked.connect(self._request_payment)
            self._apply_glow_effect(pay_btn, (6, 182, 212, 110), blur_radius=18.0)
            btn_row.addWidget(pay_btn)

        return btn_row

    def _create_section_card(
        self,
        title: str,
        badge_text: str,
        icon_body: str,
        accent_color: str,
        accent_tint: str,
    ) -> tuple[QFrame, QVBoxLayout]:
        """Membuat kartu seksi tabel beserta ikon SVG, judul, dan lencana jumlah.

        Args:
            title: Judul seksi.
            badge_text: Teks lencana penghitung data.
            icon_body: Elemen path SVG untuk ikon seksi.
            accent_color: Kode warna aksen utama seksi.
            accent_tint: Kode warna latar transparan untuk ikon dan lencana.

        Returns:
            Tuple berisi widget QFrame kartu dan QVBoxLayout kontennya.
        """
        card = QFrame(self.content_widget)
        card.setObjectName("sectionCard")
        box = QVBoxLayout(card)
        box.setContentsMargins(14, 10, 14, 12)
        box.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(8)

        icon_lbl = QLabel(card)
        icon_lbl.setFixedSize(26, 26)
        icon_lbl.setAlignment(_CENTER)
        icon_lbl.setStyleSheet(
            f"background-color: {accent_tint};"
            f"border: 1px solid {accent_color};"
            "border-radius: 7px;"
        )
        icon_lbl.setPixmap(
            render_svg_pixmap(
                _SVG_TEMPLATE.format(color=accent_color, stroke=2.0, body=icon_body),
                size=14,
                dpr=3.0,
            )
        )

        title_lbl = QLabel(title, card)
        title_lbl.setObjectName("sectionTitle")

        count_lbl = QLabel(badge_text, card)
        count_lbl.setStyleSheet(
            f"color: {accent_color};"
            f"background-color: {accent_tint};"
            f"border: 1px solid {accent_color};"
            "border-radius: 9px;"
            "padding: 2px 10px;"
            "font-size: 10px;"
            "font-weight: 700;"
        )

        head.addWidget(icon_lbl)
        head.addWidget(title_lbl)
        head.addStretch(1)
        head.addWidget(count_lbl)
        box.addLayout(head)
        return card, box

    @staticmethod
    def _create_meta_chip(
        icon_body: str,
        icon_color: str,
        text: str,
        parent: QWidget,
        wrap_text: bool,
    ) -> QFrame:
        """Membuat chip metadata berikon SVG untuk informasi telepon dan alamat.

        Args:
            icon_body: Elemen path SVG untuk ikon chip.
            icon_color: Kode warna ikon SVG.
            text: Teks metadata yang ditampilkan.
            parent: Widget induk chip.
            wrap_text: Penanda apakah teks dapat membungkus baris.

        Returns:
            Widget QFrame bergaya chip metadata.
        """
        chip = QFrame(parent)
        chip.setObjectName("metaChip")
        row = QHBoxLayout(chip)
        row.setContentsMargins(9, 4, 10, 4)
        row.setSpacing(6)

        icon_lbl = QLabel(chip)
        icon_lbl.setFixedSize(14, 14)
        icon_lbl.setAlignment(_CENTER)
        icon_lbl.setStyleSheet("background: transparent;")
        icon_lbl.setPixmap(
            render_svg_pixmap(
                _SVG_TEMPLATE.format(color=icon_color, stroke=2.0, body=icon_body),
                size=13,
                dpr=3.0,
            )
        )

        text_lbl = QLabel(text, chip)
        text_lbl.setObjectName("metaChipText")
        text_lbl.setWordWrap(wrap_text)

        row.addWidget(icon_lbl)
        row.addWidget(text_lbl, 1)
        return chip

    @staticmethod
    def _create_icon_pill(
        text: str,
        icon_body: str,
        palette: _PillPalette,
        parent: QWidget,
    ) -> QFrame:
        """Membuat pil status berikon SVG dengan warna neon lembut.

        Args:
            text: Teks utama di dalam pil.
            icon_body: Elemen path SVG untuk ikon kecil.
            palette: Palet warna teks, latar, dan garis tepi pil.
            parent: Widget induk pil.

        Returns:
            Widget QFrame berbentuk pil status.
        """
        pill = QFrame(parent)
        pill.setStyleSheet(
            f"background-color: {palette.bg_color};"
            f"border: 1px solid {palette.border_color};"
            "border-radius: 10px;"
        )
        row = QHBoxLayout(pill)
        row.setContentsMargins(8, 3, 9, 3)
        row.setSpacing(5)

        icon_lbl = QLabel(pill)
        icon_lbl.setFixedSize(12, 12)
        icon_lbl.setAlignment(_CENTER)
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        icon_lbl.setPixmap(
            render_svg_pixmap(
                _SVG_TEMPLATE.format(
                    color=palette.text_color,
                    stroke=2.2,
                    body=icon_body,
                ),
                size=11,
                dpr=3.0,
            )
        )

        text_lbl = QLabel(text, pill)
        text_lbl.setStyleSheet(
            f"color: {palette.text_color};"
            "background: transparent;"
            "border: none;"
            "font-size: 10px;"
            "font-weight: 800;"
        )

        row.addWidget(icon_lbl)
        row.addWidget(text_lbl)
        return pill

    @staticmethod
    def _create_table_pill(
        text: str,
        palette: _PillPalette,
        parent: QWidget,
    ) -> QWidget:
        """Membuat pil lencana terpusat untuk ditampilkan di dalam sel tabel.

        Args:
            text: Teks status atau metode pembayaran.
            palette: Palet warna pil.
            parent: Widget induk kontainer sel.

        Returns:
            Widget QWidget transparan yang menampung label pil di tengah sel.
        """
        container = QWidget(parent)
        container.setAutoFillBackground(False)
        container.setStyleSheet("background: transparent;")

        layout = QHBoxLayout(container)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setAlignment(_CENTER)

        badge = QLabel(text or "-", container)
        badge.setAlignment(_CENTER)
        badge.setStyleSheet(
            f"color: {palette.text_color};"
            f"background-color: {palette.bg_color};"
            f"border: 1px solid {palette.border_color};"
            "border-radius: 9px;"
            "padding: 2px 9px;"
            "font-size: 10px;"
            "font-weight: 700;"
        )
        layout.addWidget(badge)
        return container

    @staticmethod
    def _create_empty_state(message: str, parent: QWidget) -> QFrame:
        """Membuat tampilan kosong berikon SVG saat data tabel belum tersedia.

        Args:
            message: Pesan informatif yang ditampilkan kepada pengguna.
            parent: Widget induk penampung tampilan kosong.

        Returns:
            Widget QFrame berisi ikon SVG dan pesan kosong.
        """
        frame = QFrame(parent)
        frame.setMinimumHeight(110)
        frame.setStyleSheet(
            "background-color: #0D101E;border: 1px dashed #2E3760;border-radius: 10px;"
        )
        layout = QVBoxLayout(frame)
        layout.setAlignment(_CENTER)
        layout.setSpacing(6)

        icon_lbl = QLabel(frame)
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(_CENTER)
        icon_lbl.setStyleSheet(
            "background-color: rgba(129, 140, 248, 0.12);"
            "border: 1px solid rgba(129, 140, 248, 0.30);"
            "border-radius: 10px;"
        )
        icon_lbl.setPixmap(
            render_svg_pixmap(
                _SVG_TEMPLATE.format(color="#818CF8", stroke=1.8, body=_ICON_INBOX),
                size=18,
                dpr=3.0,
            )
        )

        msg_lbl = QLabel(message, frame)
        msg_lbl.setObjectName("emptyStateTitle")
        msg_lbl.setAlignment(_CENTER)

        layout.addWidget(icon_lbl, 0, _CENTER)
        layout.addWidget(msg_lbl, 0, _CENTER)
        return frame

    @staticmethod
    def _resolve_status_palette(status: str, is_overdue: bool) -> _PillPalette:
        """Menentukan palet warna pil berdasarkan status pembayaran nota.

        Args:
            status: Teks status pembayaran dari DTO.
            is_overdue: Penanda apakah nota sudah melewati jatuh tempo.

        Returns:
            Objek _PillPalette yang sesuai dengan kondisi status nota.
        """
        normalized = status.strip().lower()
        if "lunas" in normalized and "belum" not in normalized:
            return _PillPalette(
                text_color="#34D399",
                bg_color="rgba(16, 185, 129, 0.16)",
                border_color="rgba(52, 211, 153, 0.45)",
            )
        if is_overdue or "belum" in normalized or "terlewat" in normalized:
            return _PillPalette(
                text_color="#FB7185",
                bg_color="rgba(244, 63, 94, 0.16)",
                border_color="rgba(251, 113, 133, 0.45)",
            )
        if "sebagian" in normalized or "cicil" in normalized or "parsial" in normalized:
            return _PillPalette(
                text_color="#FBBF24",
                bg_color="rgba(245, 158, 11, 0.16)",
                border_color="rgba(251, 191, 36, 0.45)",
            )
        return _PillPalette(
            text_color="#38BDF8",
            bg_color="rgba(56, 189, 248, 0.16)",
            border_color="rgba(56, 189, 248, 0.45)",
        )

    @staticmethod
    def _resolve_method_palette(method: str) -> _PillPalette:
        """Menentukan palet warna pil berdasarkan metode pembayaran.

        Args:
            method: Nama metode pembayaran dari DTO.

        Returns:
            Objek _PillPalette yang sesuai dengan jenis metode pembayaran.
        """
        normalized = method.strip().lower()
        if "tunai" in normalized or "cash" in normalized:
            return _PillPalette(
                text_color="#34D399",
                bg_color="rgba(16, 185, 129, 0.15)",
                border_color="rgba(52, 211, 153, 0.40)",
            )
        if "transfer" in normalized or "bank" in normalized or "bca" in normalized:
            return _PillPalette(
                text_color="#38BDF8",
                bg_color="rgba(56, 189, 248, 0.15)",
                border_color="rgba(56, 189, 248, 0.40)",
            )
        if "qris" in normalized or "wallet" in normalized or "ovo" in normalized:
            return _PillPalette(
                text_color="#C084FC",
                bg_color="rgba(168, 85, 247, 0.16)",
                border_color="rgba(192, 132, 252, 0.42)",
            )
        return _PillPalette(
            text_color="#A5B4FC",
            bg_color="rgba(129, 140, 248, 0.15)",
            border_color="rgba(165, 180, 252, 0.40)",
        )

    @staticmethod
    def _apply_glow_effect(
        target: QWidget,
        rgba: tuple[int, int, int, int],
        blur_radius: float,
    ) -> None:
        """Menerapkan efek bayangan berpendar neon lembut pada widget.

        Args:
            target: Widget tujuan penerapan efek pendar.
            rgba: Komponen warna pendar dalam format (r, g, b, alpha).
            blur_radius: Radius keburaman pendar dalam piksel.
        """
        effect = QGraphicsDropShadowEffect(target)
        effect.setBlurRadius(blur_radius)
        effect.setOffset(0.0, 2.0)
        effect.setColor(QColor(*rgba))
        target.setGraphicsEffect(effect)

    @staticmethod
    def _style_table(table: QTableWidget) -> None:
        """Menerapkan pengaturan dasar dan proporsi baris tabel read-only.

        Args:
            table: Instance QTableWidget yang akan dikonfigurasi.
        """
        table.setObjectName("dataTable")
        table.setFrameShape(QFrame.Shape.NoFrame)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table.setMinimumHeight(120)

        h_head = table.horizontalHeader()
        if h_head is not None:
            h_head.setHighlightSections(False)
            h_head.setDefaultAlignment(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            )

        v_head = table.verticalHeader()
        if v_head is not None:
            v_head.setVisible(False)
            v_head.setDefaultSectionSize(36)

    def _request_payment(self) -> None:
        """Menandai permintaan pembayaran dari dialog detail dan menutup dialog."""
        self.pay_requested = True
        self.accept()
