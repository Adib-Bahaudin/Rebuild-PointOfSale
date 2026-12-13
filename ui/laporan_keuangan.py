"""Modul antarmuka Laporan Keuangan murni frontend berbasis PySide6.

Menyediakan halaman laporan arus kas, kartu ringkasan KPI, grafik QPainter
interaktif, tabel mutasi, rekap kategori, metode pembayaran, serta audit selisih.
Seluruh data diterima melalui metode publik dan interaksi pengguna dipancarkan
melalui sinyal Qt tanpa ketergantungan basis data atau logika backend.
"""

from __future__ import annotations

import contextlib
import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, TypedDict, cast, override

from PySide6.QtCore import (
    QAbstractTableModel,
    QDate,
    QDateTime,
    QEvent,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QEnterEvent,
    QFont,
    QFontMetrics,
    QHideEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QCalendarWidget,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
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
from util.customtooltip import (
    CustomTooltip,
    TooltipController,
    TooltipPosition,
    TooltipStyle,
    attach_tooltip,
)
from util.helper.formatrupiah import format_ribuan, format_rupiah
from util.helper.svg_helper import (
    build_svg_icon,
    paint_centered_svg,
    render_svg_pixmap,
)

if TYPE_CHECKING:
    from util.core.laporan_keuangan_helper import LaporanKeuanganHelper

C_BG = "#11111B"
C_SURFACE = "#181825"
C_SURFACE_ALT = "#1E1E2E"
C_BORDER = "#313244"
C_TEXT = "#CDD6F4"
C_MUTED = "#94A3B8"
C_IN = "#10B981"
C_IN_ALT = "#22D3EE"
C_OUT = "#F43F5E"
C_OUT_ALT = "#FB7185"
C_NET = "#06B6D4"
C_OPERATIONAL = "#8B5CF6"
C_AUDIT = "#F59E0B"
C_AUDIT_OK = "#10B981"

PRESET_TODAY = "today"
PRESET_7D = "7d"
PRESET_MONTH = "month"
PRESET_YEAR = "year"
PRESET_CUSTOM = "custom"

DIRECTION_ALL = "ALL"
DIRECTION_IN = "IN"
DIRECTION_OUT = "OUT"

ACTIVITY_ALL = "ALL"
ACTIVITY_OPERATIONAL = "OPERATIONAL"
ACTIVITY_NON_OPERATIONAL = "NON_OPERATIONAL"

SOURCE_ALL = "ALL"
SOURCE_SALE = "SALE"
SOURCE_PURCHASE = "PURCHASE"
SOURCE_MANUAL = "MANUAL"

PAYMENT_METHOD_ALL = "ALL"
GRANULARITY_DAILY = "DAILY"
GRANULARITY_MONTHLY = "MONTHLY"

CUSTOM_TOOLTIP_ROLE = int(Qt.ItemDataRole.UserRole) + 1

VIEW_MODE_IN = "IN"
VIEW_MODE_OUT = "OUT"
VIEW_MODE_METHOD = "METHOD"

SOURCE_LABELS: dict[str, str] = {
    SOURCE_SALE: "Penjualan",
    SOURCE_PURCHASE: "Pembelian",
    SOURCE_MANUAL: "Kas Manual",
}
DIRECTION_LABELS: dict[str, str] = {
    DIRECTION_IN: "MASUK",
    DIRECTION_OUT: "KELUAR",
}
ACTIVITY_LABELS: dict[str, str] = {
    ACTIVITY_OPERATIONAL: "Operasional",
    ACTIVITY_NON_OPERATIONAL: "Non-Operasional",
}
CHART_PALETTE: tuple[str, ...] = (
    "#10B981",
    "#22D3EE",
    "#8B5CF6",
    "#F59E0B",
    "#F43F5E",
    "#3B82F6",
    "#EC4899",
    "#14B8A6",
    "#F97316",
    "#A855F7",
)

SVG_FINANCE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="2" y="6" width="20" height="14" rx="3"/>'
    '<path d="M2 10h20"/>'
    '<circle cx="17" cy="15" r="1.4" fill="{color}"/>'
    "</svg>"
)
SVG_INCOME = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M12 3v13"/>'
    '<polyline points="7 11 12 16 17 11"/>'
    '<path d="M4 21h16"/>'
    "</svg>"
)
SVG_OUTCOME = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M12 21V8"/>'
    '<polyline points="7 13 12 8 17 13"/>'
    '<path d="M4 3h16"/>'
    "</svg>"
)
SVG_NET = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M12 3v18"/>'
    '<path d="M5 8h14"/>'
    '<path d="M7 16h10"/>'
    '<path d="m4 12 3-4 3 4"/>'
    '<path d="m14 12 3 4 3-4"/>'
    "</svg>"
)
SVG_OPERATIONAL = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="4" y="3" width="16" height="18" rx="2"/>'
    '<path d="M9 8h2M13 8h2M9 12h2M13 12h2M9 16h6"/>'
    "</svg>"
)
SVG_TREND = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M3 3v18h18"/>'
    '<polyline points="7 15 11 10 14 13 19 6"/>'
    "</svg>"
)
SVG_PIE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M21 12A9 9 0 1 1 12 3v9h9Z"/>'
    '<path d="M16 3.5A9 9 0 0 1 20.5 8H16V3.5Z"/>'
    "</svg>"
)
SVG_AUDIT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M10.3 3.6 2.4 18a2 2 0 0 0 1.8 3h15.6a2 2 0 0 0 1.8-3L13.7 3.6'
    'a2 2 0 0 0-3.4 0Z"/>'
    '<path d="M12 9v4"/>'
    '<path d="M12 17h.01"/>'
    "</svg>"
)
SVG_CHECK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="9"/>'
    '<polyline points="8 12 11 15 16 9"/>'
    "</svg>"
)
SVG_REFRESH = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M21 12a9 9 0 1 1-3-6.7"/>'
    '<polyline points="21 3 21 9 15 9"/>'
    "</svg>"
)
SVG_SEARCH = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<circle cx="11" cy="11" r="7"/>'
    '<path d="m20 20-3.5-3.5"/>'
    "</svg>"
)
SVG_FILTER = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M4 5h16l-6 7.2V19l-4 2v-8.8L4 5Z"/>'
    "</svg>"
)
SVG_EXPORT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
    '<polyline points="7 10 12 15 17 10"/>'
    '<line x1="12" y1="15" x2="12" y2="3"/>'
    "</svg>"
)
SVG_PDF = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/>'
    '<polyline points="14 2 14 8 20 8"/>'
    '<line x1="8" y1="13" x2="16" y2="13"/>'
    "</svg>"
)
SVG_EXCEL = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="3" y="3" width="18" height="18" rx="2"/>'
    '<line x1="3" y1="9" x2="21" y2="9"/>'
    '<line x1="3" y1="15" x2="21" y2="15"/>'
    '<line x1="9" y1="3" x2="9" y2="21"/>'
    "</svg>"
)
SVG_CALENDAR = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="3" y="4" width="18" height="18" rx="2"/>'
    '<line x1="16" y1="2" x2="16" y2="6"/>'
    '<line x1="8" y1="2" x2="8" y2="6"/>'
    '<line x1="3" y1="10" x2="21" y2="10"/>'
    "</svg>"
)
SVG_CHEVRON_LEFT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="15 18 9 12 15 6"/>'
    "</svg>"
)
SVG_CHEVRON_RIGHT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="9 18 15 12 9 6"/>'
    "</svg>"
)
SVG_CLOCK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="9"/>'
    '<polyline points="12 7 12 12 15.5 14"/>'
    "</svg>"
)
SVG_EMPTY = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="1.6" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="3" y="3" width="18" height="18" rx="3"/>'
    '<path d="M7 15l3-3 3 2 4-5"/>'
    '<line x1="7" y1="18" x2="17" y2="18"/>'
    "</svg>"
)
SVG_DOT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12">'
    '<circle cx="6" cy="6" r="5" fill="{color}"/>'
    "</svg>"
)


def _color_with_alpha(hex_color: str, alpha: int) -> QColor:
    """Membuat warna baru dari kode heksadesimal dengan alpha tertentu.

    Args:
        hex_color: Kode warna heksadesimal seperti #10B981.
        alpha: Nilai transparansi antara 0 hingga 255.

    Returns:
        Objek QColor dengan alpha yang telah dibatasi.
    """
    color = QColor(hex_color)
    color.setAlpha(max(0, min(255, alpha)))
    return color


def _label_for_source(source_type: str) -> str:
    """Mengubah nilai sumber transaksi menjadi label tampilan.

    Args:
        source_type: Nilai sumber seperti SALE, PURCHASE, atau MANUAL.

    Returns:
        Label bahasa Indonesia yang sesuai.
    """
    return SOURCE_LABELS.get(source_type, source_type.replace("_", " ").title())


def _label_for_direction(direction: str) -> str:
    """Mengubah nilai arah arus kas menjadi label tampilan.

    Args:
        direction: Nilai arah seperti IN atau OUT.

    Returns:
        Label bahasa Indonesia yang sesuai.
    """
    return DIRECTION_LABELS.get(direction, direction.replace("_", " ").title())


def _label_for_activity(activity_type: str) -> str:
    """Mengubah nilai jenis aktivitas menjadi label tampilan.

    Args:
        activity_type: Nilai aktivitas seperti OPERATIONAL.

    Returns:
        Label bahasa Indonesia yang sesuai.
    """
    return ACTIVITY_LABELS.get(activity_type, activity_type.replace("_", " ").title())


def _format_datetime_text(value: str) -> str:
    """Memformat teks tanggal transaksi agar ringkas dan mudah dibaca.

    Args:
        value: Teks tanggal sumber berformat yyyy-MM-dd HH:mm:ss.

    Returns:
        Teks tanggal terformat, atau teks asli bila tidak dapat diurai.
    """
    parsed = QDateTime.fromString(value, "yyyy-MM-dd HH:mm:ss")
    if parsed.isValid():
        return parsed.toString("dd/MM/yyyy HH:mm")
    return value


def _combo_value(combo: QComboBox, fallback: str) -> str:
    """Mengambil nilai data aktif dari QComboBox secara tipe-aman.

    Args:
        combo: Komponen dropdown yang dibaca.
        fallback: Nilai cadangan bila data bukan string.

    Returns:
        Nilai string aktif atau nilai cadangan.
    """
    data = combo.currentData()
    return data if isinstance(data, str) else fallback


def _format_compact_rupiah(amount: float) -> str:
    """Memformat nominal menjadi teks ringkas untuk label sumbu grafik.

    Args:
        amount: Nominal yang akan diringkas.

    Returns:
        Teks ringkas seperti Rp 1,5 jt atau Rp 500 rb.
    """
    abs_val = abs(amount)
    sign = "-" if amount < 0 else ""
    if abs_val >= 1_000_000_000:
        text = f"{abs_val / 1_000_000_000:.1f}".rstrip("0").rstrip(".")
        return f"{sign}Rp {text.replace('.', ',')} M"
    if abs_val >= 1_000_000:
        text = f"{abs_val / 1_000_000:.1f}".rstrip("0").rstrip(".")
        return f"{sign}Rp {text.replace('.', ',')} jt"
    if abs_val >= 1_000:
        value = abs_val / 1_000
        if value >= 10:
            text = format_ribuan(round(value))
        else:
            text = f"{value:.1f}".rstrip("0").rstrip(".").replace(".", ",")
        return f"{sign}Rp {text} rb"
    return f"{sign}Rp {format_ribuan(abs_val)}"


def _compute_axis_bounds(
    values: list[float], tick_count: int = 4
) -> tuple[float, float, list[float]]:
    """Menghitung batas dan tick sumbu Y yang mendukung nilai negatif.

    Args:
        values: Seluruh nilai yang akan ditampilkan pada grafik.
        tick_count: Jumlah interval tick yang diinginkan.

    Returns:
        Tuple berisi batas bawah, batas atas, dan daftar nilai tick.
    """
    if not values:
        return 0.0, 100.0, [0.0, 25.0, 50.0, 75.0, 100.0]
    lower = min(0.0, min(values))
    upper = max(0.0, max(values))
    if upper - lower <= 0.0:
        upper = lower + 100.0
    raw_step = (upper - lower) / max(tick_count, 1)
    magnitude = 10 ** math.floor(math.log10(max(raw_step, 1.0)))
    residual = raw_step / magnitude
    if residual <= 1.0:
        factor = 1.0
    elif residual <= 2.0:
        factor = 2.0
    elif residual <= 2.5:
        factor = 2.5
    elif residual <= 5.0:
        factor = 5.0
    else:
        factor = 10.0
    step = factor * magnitude
    nice_lower = math.floor(lower / step) * step
    nice_upper = math.ceil(upper / step) * step
    if nice_upper - nice_lower < step:
        nice_upper = nice_lower + step
    total_steps = int(round((nice_upper - nice_lower) / step))
    ticks = [nice_lower + step * index for index in range(total_steps + 1)]
    return nice_lower, nice_upper, ticks


def _build_top_rounded_rect_path(rect: QRectF, radius: float) -> QPainterPath:
    """Membangun path persegi dengan sudut membulat hanya pada sisi atas.

    Args:
        rect: Area batang yang akan digambar.
        radius: Radius lengkungan sudut atas.

    Returns:
        Objek QPainterPath siap digambar.
    """
    effective = min(radius, rect.width() / 2.0, max(rect.height(), 0.0))
    path = QPainterPath()
    if effective <= 0.5:
        path.addRect(rect)
        return path
    left = rect.left()
    top = rect.top()
    right = rect.right()
    bottom = rect.bottom()
    path.moveTo(left, bottom)
    path.lineTo(left, top + effective)
    path.quadTo(left, top, left + effective, top)
    path.lineTo(right - effective, top)
    path.quadTo(right, top, right, top + effective)
    path.lineTo(right, bottom)
    path.closeSubpath()
    return path


def _build_smooth_curve_path(
    coords: list[QPointF], y_min: float, y_max: float
) -> QPainterPath:
    """Membangun kurva halus dari deret koordinat tanpa overshoot.

    Args:
        coords: Daftar koordinat berurutan dari kiri ke kanan.
        y_min: Batas atas area plot pada koordinat layar.
        y_max: Batas bawah area plot pada koordinat layar.

    Returns:
        Objek QPainterPath berisi kurva halus.
    """
    path = QPainterPath()
    if not coords:
        return path
    path.moveTo(coords[0])
    if len(coords) == 1:
        return path
    for index in range(len(coords) - 1):
        first = coords[index]
        second = coords[index + 1]
        mid_x = (first.x() + second.x()) / 2.0
        first_y = max(y_min, min(y_max, first.y()))
        second_y = max(y_min, min(y_max, second.y()))
        path.cubicTo(
            QPointF(mid_x, first_y),
            QPointF(mid_x, second_y),
            second,
        )
    return path


def _draw_canvas_empty_state(painter: QPainter, rect: QRectF, message: str) -> None:
    """Menggambar ilustrasi dan teks ketika kanvas grafik tidak memiliki data.

    Args:
        painter: Instance QPainter aktif.
        rect: Area kanvas yang tersedia.
        message: Pesan keadaan kosong yang ditampilkan.
    """
    painter.save()
    center_y = rect.center().y()
    icon_rect = QRectF(rect.center().x() - 22.0, center_y - 40.0, 44.0, 44.0)
    badge = QRadialGradient(icon_rect.center(), 28.0)
    badge.setColorAt(0.0, _color_with_alpha(C_NET, 38))
    badge.setColorAt(1.0, _color_with_alpha(C_NET, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(badge))
    painter.drawEllipse(icon_rect.adjusted(-6.0, -6.0, 6.0, 6.0))
    paint_centered_svg(
        painter,
        icon_rect,
        SVG_EMPTY.replace("{color}", "#64748B"),
        28.0,
    )
    text_font = QFont()
    text_font.setPointSize(9)
    text_font.setWeight(QFont.Weight.Medium)
    painter.setFont(text_font)
    painter.setPen(QColor(C_MUTED))
    painter.drawText(
        QRectF(rect.left() + 16.0, center_y + 10.0, rect.width() - 32.0, 30.0),
        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
        message,
    )
    painter.restore()


def _draw_floating_tooltip(
    painter: QPainter,
    bounds: QRectF,
    anchor: QPointF,
    title: str,
    rows: list[tuple[str, str, str]],
) -> None:
    """Menggambar tooltip melayang gelap dengan baris nilai berwarna.

    Args:
        painter: Instance QPainter aktif.
        bounds: Batas kanvas agar tooltip tidak terpotong.
        anchor: Titik acuan kemunculan tooltip.
        title: Judul singkat tooltip.
        rows: Daftar tuple label, nilai, dan warna aksen.
    """
    painter.save()
    title_font = QFont()
    title_font.setPointSize(9)
    title_font.setWeight(QFont.Weight.Bold)
    body_font = QFont()
    body_font.setPointSize(8)
    body_font.setWeight(QFont.Weight.Medium)
    title_metrics = QFontMetrics(title_font)
    body_metrics = QFontMetrics(body_font)
    max_width = float(title_metrics.horizontalAdvance(title))
    for label_text, value_text, _accent in rows:
        row_width = (
            14.0
            + float(body_metrics.horizontalAdvance(label_text))
            + 16.0
            + float(body_metrics.horizontalAdvance(value_text))
        )
        max_width = max(max_width, row_width)
    pad_x = 12.0
    pad_y = 9.0
    line_height = 18.0
    box_width = max_width + pad_x * 2.0
    box_height = pad_y * 2.0 + 20.0 + len(rows) * line_height
    box_x = anchor.x() + 14.0
    if box_x + box_width > bounds.right() - 6.0:
        box_x = anchor.x() - box_width - 14.0
    box_x = max(
        bounds.left() + 6.0,
        min(box_x, bounds.right() - box_width - 6.0),
    )
    box_y = anchor.y() - box_height / 2.0
    box_y = max(
        bounds.top() + 6.0,
        min(box_y, bounds.bottom() - box_height - 6.0),
    )
    tooltip_rect = QRectF(box_x, box_y, box_width, box_height)
    background = QLinearGradient(tooltip_rect.topLeft(), tooltip_rect.bottomRight())
    background.setColorAt(0.0, _color_with_alpha("#0F172A", 242))
    background.setColorAt(1.0, _color_with_alpha("#1E293B", 242))
    painter.setPen(QPen(_color_with_alpha(C_NET, 160), 1.1))
    painter.setBrush(QBrush(background))
    painter.drawRoundedRect(tooltip_rect, 9.0, 9.0)
    painter.setFont(title_font)
    painter.setPen(QColor("#F8FAFC"))
    painter.drawText(
        QRectF(box_x + pad_x, box_y + pad_y, box_width - pad_x * 2.0, 18.0),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        title,
    )
    current_y = box_y + pad_y + 21.0
    painter.setFont(body_font)
    for label_text, value_text, accent_hex in rows:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(accent_hex))
        painter.drawEllipse(
            QPointF(box_x + pad_x + 4.0, current_y + line_height / 2.0),
            3.2,
            3.2,
        )
        painter.setPen(QColor("#CBD5E1"))
        painter.drawText(
            QRectF(
                box_x + pad_x + 13.0,
                current_y,
                box_width - pad_x * 2.0 - 13.0,
                line_height,
            ),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            label_text,
        )
        painter.setPen(QColor("#F8FAFC"))
        painter.drawText(
            QRectF(
                box_x + pad_x,
                current_y,
                box_width - pad_x * 2.0,
                line_height,
            ),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            value_text,
        )
        current_y += line_height
    painter.restore()


def _normalize_granularity(value: str) -> str:
    """Menormalkan nilai granularitas grafik tren.

    Args:
        value: Nilai granularitas dari kontrol atau backend.

    Returns:
        Nilai DAILY atau MONTHLY yang valid.
    """
    if value == GRANULARITY_MONTHLY:
        return GRANULARITY_MONTHLY
    return GRANULARITY_DAILY


def _normalize_view_mode(value: str) -> str:
    """Menormalkan mode tampilan komposisi kategori.

    Args:
        value: Nilai mode tampilan yang diminta.

    Returns:
        Nilai IN, OUT, atau METHOD yang valid.
    """
    if value == VIEW_MODE_OUT:
        return VIEW_MODE_OUT
    if value == VIEW_MODE_METHOD:
        return VIEW_MODE_METHOD
    return VIEW_MODE_IN


class FinanceFilterState(TypedDict):
    """Menyimpan seluruh parameter filter laporan keuangan.

    Attributes:
        preset: Kunci preset periode aktif.
        start_date: Tanggal awal berformat yyyy-MM-dd.
        end_date: Tanggal akhir berformat yyyy-MM-dd.
        direction: Arah arus kas ALL, IN, atau OUT.
        activity_type: Jenis aktivitas ALL, OPERATIONAL, atau NON_OPERATIONAL.
        source_type: Sumber transaksi ALL, SALE, PURCHASE, atau MANUAL.
        payment_method: Metode pembayaran aktif atau ALL.
        search_query: Kata kunci pencarian teks.
        granularity: Granularitas tren DAILY atau MONTHLY.
    """

    preset: str
    start_date: str
    end_date: str
    direction: str
    activity_type: str
    source_type: str
    payment_method: str
    search_query: str
    granularity: str


class CashFlowRowData(TypedDict):
    """Menyimpan satu baris mutasi arus kas untuk tabel rincian.

    Attributes:
        source_type: Sumber transaksi SALE, PURCHASE, atau MANUAL.
        source_id: Identitas transaksi pada tabel sumber.
        transaction_date: Waktu transaksi berformat yyyy-MM-dd HH:mm:ss.
        direction: Arah arus kas IN atau OUT.
        activity_type: Jenis aktivitas OPERATIONAL atau NON_OPERATIONAL.
        category_name: Nama kategori transaksi.
        reference_number: Nomor referensi transaksi.
        party_name: Nama pelanggan atau supplier terkait.
        payment_method: Metode pembayaran yang digunakan.
        amount_in: Nominal kas masuk.
        amount_out: Nominal kas keluar.
        description: Keterangan tambahan transaksi.
    """

    source_type: str
    source_id: int
    transaction_date: str
    direction: str
    activity_type: str
    category_name: str
    reference_number: str
    party_name: str
    payment_method: str
    amount_in: int
    amount_out: int
    description: str


class CategorySummaryData(TypedDict):
    """Menyimpan ringkasan agregat per kategori arus kas.

    Attributes:
        category_name: Nama kategori transaksi.
        direction: Arah arus kas IN atau OUT.
        activity_type: Jenis aktivitas OPERATIONAL atau NON_OPERATIONAL.
        transaction_count: Jumlah transaksi pada kategori tersebut.
        total_amount: Total nominal kategori.
        percentage: Persentase terhadap total pada arah yang sama.
    """

    category_name: str
    direction: str
    activity_type: str
    transaction_count: int
    total_amount: int
    percentage: float


class PaymentMethodSummaryData(TypedDict):
    """Menyimpan ringkasan agregat per metode pembayaran.

    Attributes:
        payment_method: Nama metode pembayaran.
        total_in: Total kas masuk melalui metode tersebut.
        total_out: Total kas keluar melalui metode tersebut.
        net_amount: Selisih kas masuk dan kas keluar.
        transaction_count: Jumlah transaksi terkait metode tersebut.
    """

    payment_method: str
    total_in: int
    total_out: int
    net_amount: int
    transaction_count: int


class PaymentMismatchRowData(TypedDict):
    """Menyimpan satu baris temuan selisih pembayaran untuk audit.

    Attributes:
        source_type: Sumber transaksi SALE atau PURCHASE.
        source_id: Identitas transaksi pada tabel sumber.
        invoice_number: Nomor invoice atau referensi transaksi.
        amount_paid: Nominal yang tercatat dibayar di header.
        recorded_payments: Nominal yang tercatat pada rincian pembayaran.
        difference: Selisih antara header dan rincian.
    """

    source_type: str
    source_id: int
    invoice_number: str
    amount_paid: int
    recorded_payments: int
    difference: int


@dataclass(frozen=True)
class FinanceSummaryData:
    """Menyimpan seluruh ringkasan metrik keuangan halaman laporan.

    Attributes:
        total_in: Total kas masuk pada periode terpilih.
        total_out: Total kas keluar pada periode terpilih.
        net_cash_flow: Selisih total kas masuk dan keluar.
        operational_in: Kas masuk dari aktivitas operasional.
        operational_out: Kas keluar untuk aktivitas operasional.
        operational_net: Selisih kas operasional.
        non_operational_in: Kas masuk non-operasional.
        non_operational_out: Kas keluar non-operasional.
        non_operational_net: Selisih kas non-operasional.
        opening_balance: Saldo awal periode.
        closing_balance: Proyeksi saldo akhir periode.
        in_count: Jumlah transaksi kas masuk.
        out_count: Jumlah transaksi kas keluar.
        net_margin_percent: Persentase margin arus kas bersih.
        mismatch_count: Jumlah temuan selisih pembayaran.
    """

    total_in: int
    total_out: int
    net_cash_flow: int
    operational_in: int
    operational_out: int
    operational_net: int
    non_operational_in: int
    non_operational_out: int
    non_operational_net: int
    opening_balance: int
    closing_balance: int
    in_count: int
    out_count: int
    net_margin_percent: float
    mismatch_count: int


@dataclass(frozen=True)
class CashFlowTrendPoint:
    """Menyimpan satu titik deret waktu tren arus kas.

    Attributes:
        period_label: Label periode pada sumbu X.
        total_in: Total kas masuk pada periode tersebut.
        total_out: Total kas keluar pada periode tersebut.
        net_amount: Selisih kas masuk dan kas keluar.
    """

    period_label: str
    total_in: int
    total_out: int
    net_amount: int


class _NeonDateEdit(QDateEdit):
    """Input tanggal bertema gelap dengan kalender popup dan ikon SVG."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi input tanggal dan kalender popup kustom.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setCalendarPopup(True)
        self.setDisplayFormat("dd/MM/yyyy")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_styles()
        self._configure_calendar_popup()

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS gelap pada bidang input tanggal."""
        self.setStyleSheet(
            """
            _NeonDateEdit {
                background-color: #181825;
                color: #CDD6F4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 6px 30px 6px 10px;
                font-size: 12px;
                font-weight: 600;
                min-width: 112px;
            }
            _NeonDateEdit:hover {
                border-color: #22D3EE;
                background-color: #1E1E2E;
            }
            _NeonDateEdit:focus {
                border: 1.5px solid #06B6D4;
                background-color: #1E1E2E;
            }
            _NeonDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 26px;
                border: none;
                background: transparent;
            }
            _NeonDateEdit::down-arrow {
                image: none;
                width: 0px;
                height: 0px;
            }
            """
        )

    def _configure_calendar_popup(self) -> None:
        """Menyesuaikan QCalendarWidget agar selaras dengan tema gelap."""
        calendar = self.calendarWidget()
        if calendar is None:
            return
        calendar.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader
        )
        calendar.setGridVisible(False)
        calendar.setStyleSheet(
            """
            QCalendarWidget QWidget {
                background-color: #181825;
                color: #CDD6F4;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background-color: #1E1E2E;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }
            QCalendarWidget QToolButton {
                color: #F8FAFC;
                background: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px 8px;
                font-weight: 700;
            }
            QCalendarWidget QToolButton:hover {
                background-color: rgba(255, 255, 255, 0.12);
            }
            QCalendarWidget QToolButton::menu-indicator {
                image: none;
            }
            QCalendarWidget QAbstractItemView:enabled {
                background-color: #11111B;
                color: #CDD6F4;
                selection-background-color: #06B6D4;
                selection-color: #11111B;
                outline: none;
                font-weight: 600;
            }
            QCalendarWidget QAbstractItemView:disabled {
                color: #475569;
            }
            """
        )
        previous_button = calendar.findChild(QToolButton, "qt_calendar_prevmonth")
        if isinstance(previous_button, QToolButton):
            previous_button.setIcon(
                build_svg_icon(SVG_CHEVRON_LEFT, color="#F8FAFC", size=14)
            )
        next_button = calendar.findChild(QToolButton, "qt_calendar_nextmonth")
        if isinstance(next_button, QToolButton):
            next_button.setIcon(
                build_svg_icon(SVG_CHEVRON_RIGHT, color="#F8FAFC", size=14)
            )

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar input tanggal beserta ikon kalender di sisi kanan.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            icon_box = QRectF(
                float(self.width() - 27),
                0.0,
                22.0,
                float(self.height()),
            )
            active = self.hasFocus() or self.underMouse()
            icon_color = C_IN_ALT if active else C_MUTED
            paint_centered_svg(
                painter,
                icon_box,
                SVG_CALENDAR.replace("{color}", icon_color),
                13.0,
            )
        finally:
            painter.end()


class FinanceMetricCard(QFrame):
    """Kartu KPI keuangan dengan aksen neon dan indikator QPainter."""

    def __init__(
        self,
        title: str,
        icon_svg: str,
        accent_start: str,
        accent_end: str,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi kartu metrik keuangan.

        Args:
            title: Judul metrik yang ditampilkan.
            icon_svg: Template SVG ikon metrik.
            accent_start: Warna awal gradasi aksen.
            accent_end: Warna akhir gradasi aksen.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._accent_start = accent_start
        self._accent_end = accent_end
        self._is_hovered = False
        self.setObjectName("FinanceMetricCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(120)
        self.setMouseTracking(True)
        self.setStyleSheet(
            "QFrame#FinanceMetricCard { background: transparent; border: none; }"
        )
        self._title_label = QLabel(title, self)
        self._value_label = QLabel("Rp 0", self)
        self._primary_label = QLabel("", self)
        self._secondary_label = QLabel("", self)
        self._build_layout(icon_svg)
        self._set_value_tone(C_TEXT)
        self._tooltip: TooltipController = attach_tooltip(
            self,
            title,
            TooltipPosition.RIGHT,
            TooltipStyle(accent_color=accent_start, max_width=360),
        )

    def _build_layout(self, icon_svg: str) -> None:
        """Menyusun judul, ikon, nominal, dan dua baris subteks.

        Label anak dibuat transparan terhadap event mouse agar kartu selalu
        menerima hover untuk tooltip dan sorotan visual.

        Args:
            icon_svg: Template SVG ikon metrik.
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 10, 14, 12)
        layout.setSpacing(3)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)
        title_font = QFont()
        title_font.setPointSize(9)
        title_font.setWeight(QFont.Weight.DemiBold)
        self._title_label.setFont(title_font)
        self._title_label.setStyleSheet(
            "color: #94A3B8; border: none; background: transparent;"
        )
        self._title_label.setWordWrap(True)
        header.addWidget(self._title_label, 1)
        icon_label = QLabel(self)
        icon_label.setFixedSize(26, 26)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setPixmap(
            render_svg_pixmap(
                icon_svg.replace("{color}", self._accent_start),
                size=14,
            )
        )
        icon_label.setStyleSheet(
            "background-color: rgba(30, 30, 46, 190);"
            f"border: 1px solid {self._accent_start};"
            "border-radius: 7px;"
        )
        header.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)
        value_font = QFont()
        value_font.setPointSize(17)
        value_font.setWeight(QFont.Weight.Bold)
        self._value_label.setFont(value_font)
        layout.addWidget(self._value_label)
        primary_font = QFont()
        primary_font.setPointSize(8)
        primary_font.setWeight(QFont.Weight.DemiBold)
        self._primary_label.setFont(primary_font)
        self._primary_label.setStyleSheet(
            "color: #CBD5E1; border: none; background: transparent;"
        )
        self._primary_label.setWordWrap(True)
        layout.addWidget(self._primary_label)
        secondary_font = QFont()
        secondary_font.setPointSize(8)
        self._secondary_label.setFont(secondary_font)
        self._secondary_label.setStyleSheet(
            "color: #64748B; border: none; background: transparent;"
        )
        self._secondary_label.setWordWrap(True)
        layout.addWidget(self._secondary_label)
        for label in (
            self._title_label,
            self._value_label,
            self._primary_label,
            self._secondary_label,
            icon_label,
        ):
            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                True,
            )
        layout.addStretch(1)

    def _set_value_tone(self, color_hex: str) -> None:
        """Menerapkan warna teks pada nilai utama kartu.

        Args:
            color_hex: Kode warna teks nilai utama.
        """
        self._value_label.setStyleSheet(
            f"color: {color_hex}; border: none; background: transparent;"
        )

    def set_metric(
        self,
        formatted_value: str,
        primary_subtext: str,
        secondary_subtext: str,
        show_secondary: bool = False,
    ) -> None:
        """Memperbarui nilai utama, dua baris informasi, dan teks tooltip.

        Args:
            formatted_value: Nominal utama yang sudah diformat.
            primary_subtext: Baris informasi pertama.
            secondary_subtext: Baris informasi kedua.
            show_secondary: Menampilkan baris informasi kedua pada kartu,
                sedangkan teksnya tetap disertakan pada tooltip.
        """
        self._value_label.setText(formatted_value)
        self._primary_label.setText(primary_subtext)
        self._secondary_label.setText(secondary_subtext)
        self._secondary_label.setVisible(show_secondary)
        self._tooltip.set_text(
            f"{formatted_value}\n{primary_subtext}\n{secondary_subtext}"
        )

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        """Mengaktifkan sorotan saat kursor masuk kartu.

        Args:
            event: Objek QEnterEvent dari Qt.
        """
        self._is_hovered = True
        self.update()
        super().enterEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        """Menonaktifkan sorotan saat kursor keluar kartu.

        Args:
            event: Objek QEvent dari Qt.
        """
        self._is_hovered = False
        self.update()
        super().leaveEvent(event)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar kartu, glow, aksen kiri, dan garis bawah.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            card_path = QPainterPath()
            card_path.addRoundedRect(rect, 13.0, 13.0)
            background = QLinearGradient(rect.topLeft(), rect.bottomRight())
            background.setColorAt(0.0, QColor("#1B1B2B"))
            background.setColorAt(1.0, QColor("#141420"))
            painter.fillPath(card_path, QBrush(background))
            painter.save()
            painter.setClipPath(card_path)
            glow_alpha = 66 if self._is_hovered else 42
            glow = QRadialGradient(
                QPointF(rect.right() - 22.0, rect.top() + 22.0),
                max(rect.width() * 0.62, 110.0),
            )
            glow.setColorAt(0.0, _color_with_alpha(self._accent_start, glow_alpha))
            glow.setColorAt(0.55, _color_with_alpha(self._accent_end, glow_alpha // 3))
            glow.setColorAt(1.0, _color_with_alpha(self._accent_end, 0))
            painter.fillRect(rect, QBrush(glow))
            accent_rect = QRectF(
                rect.left() + 2.5,
                rect.top() + 14.0,
                3.5,
                max(rect.height() - 28.0, 12.0),
            )
            accent_gradient = QLinearGradient(
                accent_rect.topLeft(), accent_rect.bottomLeft()
            )
            accent_gradient.setColorAt(0.0, QColor(self._accent_start))
            accent_gradient.setColorAt(1.0, QColor(self._accent_end))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(accent_gradient))
            painter.drawRoundedRect(accent_rect, 2.0, 2.0)
            bar_rect = QRectF(
                rect.left() + 18.0,
                rect.bottom() - 10.0,
                54.0,
                3.0,
            )
            painter.setBrush(QBrush(accent_gradient))
            painter.drawRoundedRect(bar_rect, 1.5, 1.5)
            painter.restore()
            border = QLinearGradient(rect.topLeft(), rect.bottomRight())
            border_alpha = 210 if self._is_hovered else 120
            border.setColorAt(0.0, _color_with_alpha(self._accent_start, border_alpha))
            border.setColorAt(1.0, _color_with_alpha(self._accent_end, border_alpha))
            painter.setPen(QPen(QBrush(border), 1.2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(card_path)
        finally:
            painter.end()


class FinanceSummaryCardsWidget(QWidget):
    """Kontainer empat kartu ringkasan KPI keuangan."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi empat kartu metrik keuangan sejajar.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setStyleSheet("background: transparent; border: none;")
        self.card_total_in = FinanceMetricCard(
            "Total Kas Masuk",
            SVG_INCOME,
            C_IN,
            C_IN_ALT,
            self,
        )
        self.card_total_out = FinanceMetricCard(
            "Total Kas Keluar",
            SVG_OUTCOME,
            C_OUT,
            C_OUT_ALT,
            self,
        )
        self.card_net = FinanceMetricCard(
            "Arus Kas Bersih",
            SVG_NET,
            C_NET,
            C_IN_ALT,
            self,
        )
        self.card_operational = FinanceMetricCard(
            "Kinerja Operasional & Saldo",
            SVG_OPERATIONAL,
            C_OPERATIONAL,
            "#EC4899",
            self,
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(self.card_total_in, 1)
        layout.addWidget(self.card_total_out, 1)
        layout.addWidget(self.card_net, 1)
        layout.addWidget(self.card_operational, 1)

    def set_summary_data(self, data: FinanceSummaryData) -> None:
        """Memperbarui seluruh kartu dari ringkasan keuangan.

        Args:
            data: Objek FinanceSummaryData dari backend.
        """
        in_primary = (
            f"Operasional {format_rupiah(data.operational_in)}  •  "
            f"Non-Op {format_rupiah(data.non_operational_in)}"
        )
        out_primary = (
            f"Operasional {format_rupiah(data.operational_out)}  •  "
            f"Non-Op {format_rupiah(data.non_operational_out)}"
        )
        self.card_total_in.set_metric(
            format_rupiah(data.total_in),
            in_primary,
            f"{data.in_count} transaksi masuk",
        )
        self.card_total_out.set_metric(
            format_rupiah(data.total_out),
            out_primary,
            f"{data.out_count} transaksi keluar",
        )
        is_surplus = data.net_cash_flow >= 0
        net_state = "Surplus" if is_surplus else "Defisit"
        net_primary = f"{net_state}  •  Margin {data.net_margin_percent:.1f}%"
        self.card_net.set_metric(
            format_rupiah(data.net_cash_flow, show_sign=True),
            net_primary,
            "Selisih kas masuk dan kas keluar",
        )
        self.card_net._set_value_tone(C_IN if is_surplus else C_OUT)
        operational_primary = (
            f"Non-Op Bersih {format_rupiah(data.non_operational_net, show_sign=True)}"
        )
        operational_secondary = (
            f"Saldo Awal {format_rupiah(data.opening_balance)}  →  "
            f"Proyeksi Akhir {format_rupiah(data.closing_balance)}"
        )
        self.card_operational.set_metric(
            format_rupiah(data.operational_net, show_sign=True),
            operational_primary,
            operational_secondary,
            show_secondary=False,
        )
        self.card_operational._set_value_tone(
            C_IN if data.operational_net >= 0 else C_OUT
        )

    def reset_display(self) -> None:
        """Mengembalikan seluruh kartu ke tampilan awal kosong."""
        self.card_total_in.set_metric(
            "Rp 0",
            "Operasional Rp 0  •  Non-Op Rp 0",
            "0 transaksi masuk",
            show_secondary=False,
        )
        self.card_total_out.set_metric(
            "Rp 0",
            "Operasional Rp 0  •  Non-Op Rp 0",
            "0 transaksi keluar",
            show_secondary=False,
        )
        self.card_net.set_metric(
            "Rp 0",
            "Surplus  •  Margin 0,0%",
            "Selisih kas masuk dan kas keluar",
            show_secondary=False,
        )
        self.card_net._set_value_tone(C_TEXT)
        self.card_operational.set_metric(
            "Rp 0",
            "Non-Op Bersih Rp 0",
            "Saldo Awal Rp 0  →  Proyeksi Akhir Rp 0",
            show_secondary=False,
        )
        self.card_operational._set_value_tone(C_TEXT)


def _rgba_css(hex_color: str, alpha: float) -> str:
    """Mengubah warna heksadesimal menjadi notasi rgba CSS untuk QSS.

    Args:
        hex_color: Kode warna heksadesimal sumber.
        alpha: Nilai transparansi antara 0.0 hingga 1.0.

    Returns:
        String rgba yang siap dipakai pada QSS.
    """
    color = QColor(hex_color)
    bounded = max(0.0, min(1.0, alpha))
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {bounded:.2f})"


def _create_chip_button(
    text: str,
    accent: str,
    parent: QWidget | None = None,
) -> QPushButton:
    """Membuat tombol chip checkable bertema gelap dengan aksen tertentu.

    Args:
        text: Teks tombol yang ditampilkan.
        accent: Kode warna aksen saat tombol aktif.
        parent: Widget induk opsional.

    Returns:
        Tombol QPushButton yang sudah bergaya chip.
    """
    button = QPushButton(text, parent)
    button.setCheckable(True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setStyleSheet(
        "QPushButton { background-color: #1E1E2E; color: #94A3B8; "
        "border: 1px solid #313244; border-radius: 9px; "
        "padding: 5px 11px; font-size: 11px; font-weight: 600; }"
        f"QPushButton:hover {{ color: #CDD6F4; border-color: {accent}; }}"
        f"QPushButton:checked {{ color: {accent}; border-color: {accent}; "
        f"background-color: {_rgba_css(accent, 0.16)}; }}"
        "QPushButton:disabled { color: #4B5563; border-color: #2A2A3C; "
        "background-color: #181825; }"
    )
    return button


HEADER_QSS = (
    "QFrame#FinanceFilterHeaderWidget { background-color: #181825; "
    "border: 1px solid #2A2A3C; border-radius: 16px; }"
    "QLabel#HeaderTitle { color: #F8FAFC; font-size: 19px; "
    "font-weight: 800; background: transparent; }"
    "QLabel#HeaderSubtitle { color: #94A3B8; font-size: 11px; "
    "background: transparent; }"
    "QLabel#FilterCaption { color: #64748B; font-size: 10px; "
    "font-weight: 700; }"
    "QLabel#DateSeparator { color: #64748B; font-size: 11px; }"
    "QLabel#UpdatedBadge { color: #94A3B8; font-size: 10px; }"
    "QComboBox { background-color: #1E1E2E; color: #CDD6F4; "
    "border: 1px solid #313244; border-radius: 8px; "
    "padding: 5px 10px; font-size: 11px; font-weight: 600; }"
    "QComboBox:hover { border-color: #22D3EE; }"
    "QComboBox:focus { border-color: #06B6D4; }"
    "QComboBox:disabled { color: #4B5563; border-color: #2A2A3C; }"
    "QComboBox::drop-down { border: none; width: 22px; }"
    "QComboBox QAbstractItemView { background-color: #1E1E2E; "
    "color: #CDD6F4; border: 1px solid #313244; "
    "selection-background-color: #06B6D4; selection-color: #11111B; "
    "outline: none; }"
    "QLineEdit { background-color: #1E1E2E; color: #CDD6F4; "
    "border: 1px solid #313244; border-radius: 8px; "
    "padding: 6px 10px; font-size: 11px; }"
    "QLineEdit:focus { border-color: #06B6D4; }"
    "QLineEdit:disabled { color: #4B5563; border-color: #2A2A3C; }"
)

FILTER_POPOVER_QSS = HEADER_QSS + (
    "QFrame#FinanceFilterPopover { background-color: #181825; "
    "border: 1px solid #2A2A3C; border-radius: 16px; }"
)


class _FinanceFilterPopover(QFrame):
    """Panel filter mengambang yang tidak menggeser tata letak header."""

    popover_closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi panel popup filter bergaya gelap.

        Args:
            parent: Widget induk opsional sebagai pemilik popup.
        """
        super().__init__(parent)
        self.setObjectName("FinanceFilterPopover")
        self.setWindowFlags(
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoMouseReplay, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(FILTER_POPOVER_QSS)
        self.setMinimumWidth(1120)

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        """Memberitahukan header bahwa panel filter telah ditutup.

        Args:
            event: Objek QHideEvent dari Qt.
        """
        super().hideEvent(event)
        self.popover_closed.emit()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar solid membulat dan garis tepi panel filter.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            path = QPainterPath()
            path.addRoundedRect(rect, 16.0, 16.0)
            painter.fillPath(path, QColor(C_SURFACE))
            painter.setPen(QPen(QColor("#2A2A3C"), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
        finally:
            painter.end()

    def show_below(self, anchor: QWidget, gap: int = 8) -> None:
        """Menampilkan panel tepat di bawah jangkar tanpa menggeser tata letak.

        Args:
            anchor: Widget pemicu yang menjadi acuan posisi popup.
            gap: Jarak vertikal antara jangkar dan panel.
        """
        self.adjustSize()
        size = self.size()
        origin = anchor.mapToGlobal(QPoint(anchor.width(), anchor.height() + gap))
        target_x = origin.x() - size.width()
        target_y = origin.y()
        screen = anchor.screen() or QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            target_x = max(
                available.left() + 8,
                min(target_x, available.right() - size.width() - 8),
            )
            if target_y + size.height() > available.bottom() - 8:
                target_y = max(
                    available.top() + 8,
                    origin.y() - anchor.height() - size.height() - gap * 2,
                )
        self.move(target_x, target_y)
        self.show()
        self.raise_()


class FinanceFilterHeaderWidget(QFrame):
    """Header laporan keuangan berisi judul, filter, dan aksi utama.

    Signals:
        filter_changed: Dipancarkan saat filter berubah membawa
            FinanceFilterState terbaru.
        refresh_requested: Dipancarkan saat pengguna menekan muat ulang.
        export_requested: Dipancarkan saat pengguna memilih format ekspor.
        audit_badge_clicked: Dipancarkan saat badge audit ditekan.
    """

    filter_changed = Signal(object)
    refresh_requested = Signal()
    export_requested = Signal(str)
    audit_badge_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi header dan seluruh kontrol filternya.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("FinanceFilterHeaderWidget")
        self.setStyleSheet(HEADER_QSS)
        self._granularity = GRANULARITY_DAILY
        self._preset_key = PRESET_MONTH
        self._updating_dates = False
        self._preset_buttons: dict[str, QPushButton] = {}
        self._tooltips: list[TooltipController] = []
        self.setMinimumHeight(70)
        self._build_ui()
        self._connect_signals()
        self._apply_preset(PRESET_MONTH)
        self.set_mismatch_count(0)

    def _build_ui(self) -> None:
        """Menyusun baris judul dan panel filter mengambang."""
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 10, 18, 10)
        root.setSpacing(8)
        root.addLayout(self._build_title_row())
        self._build_filter_popover()

    def _build_filter_popover(self) -> None:
        """Membangun panel popup berisi seluruh kontrol filter laporan."""
        self._filter_popover = _FinanceFilterPopover(self)
        layout = QVBoxLayout(self._filter_popover)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        layout.addLayout(self._build_toolbar_row())
        layout.addLayout(self._build_filter_row())
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(8)
        footer.addStretch(1)
        self._updated_label = QLabel(self._filter_popover)
        self._updated_label.setObjectName("UpdatedBadge")
        self._updated_label.setVisible(False)
        footer.addWidget(self._updated_label)
        layout.addLayout(footer)

    def _build_title_row(self) -> QHBoxLayout:
        """Membangun baris judul beserta badge audit dan tombol filter.

        Returns:
            Layout horizontal baris judul.
        """
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        icon_label = QLabel(self)
        icon_label.setFixedSize(38, 38)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setPixmap(
            render_svg_pixmap(
                SVG_FINANCE.replace("{color}", C_IN_ALT),
                size=20,
            )
        )
        icon_label.setStyleSheet(
            f"background-color: {_rgba_css(C_IN_ALT, 0.14)}; "
            f"border: 1px solid {_rgba_css(C_IN_ALT, 0.45)}; "
            "border-radius: 10px;"
        )
        row.addWidget(icon_label)
        title_column = QVBoxLayout()
        title_column.setContentsMargins(0, 0, 0, 0)
        title_column.setSpacing(2)
        title_label = QLabel("Laporan Keuangan", self)
        title_label.setObjectName("HeaderTitle")
        subtitle = QLabel(
            "Arus kas, komposisi kategori, dan audit pembayaran",
            self,
        )
        subtitle.setObjectName("HeaderSubtitle")
        title_column.addWidget(title_label)
        title_column.addWidget(subtitle)
        row.addLayout(title_column)
        row.addStretch(1)
        self._audit_button = QPushButton(self)
        self._audit_button.setObjectName("AuditBadge")
        self._audit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._audit_button.setMinimumHeight(30)
        self._audit_tooltip: TooltipController = attach_tooltip(
            self._audit_button,
            "Status audit pembayaran",
            TooltipPosition.BOTTOM,
            TooltipStyle(accent_color=C_AUDIT, max_width=340),
        )
        self._tooltips.append(self._audit_tooltip)
        row.addWidget(self._audit_button)
        self._filter_button = QPushButton("Filter", self)
        self._filter_button.setObjectName("FilterToggleButton")
        self._filter_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._filter_button.setMinimumHeight(30)
        self._filter_button.setCheckable(True)
        self._filter_button.setIcon(build_svg_icon(SVG_FILTER, color=C_IN_ALT, size=14))
        self._filter_button.setStyleSheet(
            "QPushButton { color: #67E8F9; background-color: "
            f"{_rgba_css(C_IN_ALT, 0.14)}; border: 1px solid {C_IN_ALT}; "
            "border-radius: 9px; padding: 5px 12px; font-size: 11px; "
            "font-weight: 700; }"
            "QPushButton:hover { background-color: "
            f"{_rgba_css(C_IN_ALT, 0.26)}; }}"
            "QPushButton:checked { background-color: "
            f"{_rgba_css(C_IN_ALT, 0.32)}; color: #F8FAFC; }}"
        )
        self._filter_tooltip: TooltipController = attach_tooltip(
            self._filter_button,
            "Buka panel filter laporan",
            TooltipPosition.BOTTOM,
            TooltipStyle(accent_color=C_IN_ALT, max_width=320),
        )
        self._tooltips.append(self._filter_tooltip)
        row.addWidget(self._filter_button)
        return row

    def _build_toolbar_row(self) -> QHBoxLayout:
        """Membangun baris preset periode, pemilih tanggal, dan aksi ekspor.

        Returns:
            Layout horizontal baris aksi.
        """
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self._preset_group = QButtonGroup(self._filter_popover)
        self._preset_group.setExclusive(True)
        presets: tuple[tuple[str, str], ...] = (
            (PRESET_TODAY, "Hari Ini"),
            (PRESET_7D, "7 Hari"),
            (PRESET_MONTH, "Bulan Ini"),
            (PRESET_YEAR, "Tahun Ini"),
            (PRESET_CUSTOM, "Kustom"),
        )
        for key, label in presets:
            button = _create_chip_button(label, C_IN_ALT, self._filter_popover)
            self._preset_group.addButton(button)
            self._preset_buttons[key] = button
            button.clicked.connect(
                lambda checked=False, preset=key: self._on_preset_clicked(preset)
            )
            row.addWidget(button)
        row.addSpacing(4)
        self._start_edit = _NeonDateEdit(self._filter_popover)
        self._end_edit = _NeonDateEdit(self._filter_popover)
        separator = QLabel("s/d", self._filter_popover)
        separator.setObjectName("DateSeparator")
        row.addWidget(self._start_edit)
        row.addWidget(separator)
        row.addWidget(self._end_edit)
        row.addStretch(1)
        self._refresh_button = QPushButton("Muat Ulang", self._filter_popover)
        self._refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_button.setIcon(
            build_svg_icon(SVG_REFRESH, color=C_IN_ALT, size=14)
        )
        self._refresh_button.setStyleSheet(
            "QPushButton { background-color: "
            f"{_rgba_css(C_IN_ALT, 0.16)}; color: {C_IN_ALT}; "
            f"border: 1px solid {C_IN_ALT}; border-radius: 9px; "
            "padding: 6px 12px; font-size: 11px; font-weight: 700; }"
            f"QPushButton:hover {{ background-color: "
            f"{_rgba_css(C_IN_ALT, 0.28)}; }}"
            "QPushButton:disabled { color: #4B5563; "
            "border-color: #2A2A3C; background-color: #181825; }"
        )
        row.addWidget(self._refresh_button)
        self._export_button = QToolButton(self._filter_popover)
        self._export_button.setText("Ekspor")
        self._export_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._export_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._export_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        self._export_button.setIcon(
            build_svg_icon(SVG_EXPORT, color=C_OPERATIONAL, size=14)
        )
        self._export_button.setStyleSheet(
            "QToolButton { background-color: "
            f"{_rgba_css(C_OPERATIONAL, 0.16)}; color: #C4B5FD; "
            f"border: 1px solid {C_OPERATIONAL}; border-radius: 9px; "
            "padding: 6px 12px; font-size: 11px; font-weight: 700; }"
            "QToolButton:hover { background-color: "
            f"{_rgba_css(C_OPERATIONAL, 0.28)}; }}"
            "QToolButton:disabled { color: #4B5563; "
            "border-color: #2A2A3C; background-color: #181825; }"
            "QToolButton::menu-indicator { image: none; }"
        )
        export_menu = QMenu(self._export_button)
        export_menu.setStyleSheet(
            "QMenu { background-color: #1E1E2E; color: #CDD6F4; "
            "border: 1px solid #313244; border-radius: 8px; "
            "padding: 6px; }"
            "QMenu::item { padding: 6px 18px; border-radius: 6px; }"
            "QMenu::item:selected { background-color: #06B6D4; "
            "color: #11111B; }"
        )
        pdf_action = QAction(
            build_svg_icon(SVG_PDF, color=C_OUT_ALT, size=14),
            "Ekspor PDF",
            export_menu,
        )
        excel_action = QAction(
            build_svg_icon(SVG_EXCEL, color=C_IN, size=14),
            "Ekspor Excel",
            export_menu,
        )
        export_menu.addAction(pdf_action)
        export_menu.addAction(excel_action)
        self._export_button.setMenu(export_menu)
        pdf_action.triggered.connect(
            lambda checked=False: self.export_requested.emit("PDF")
        )
        excel_action.triggered.connect(
            lambda checked=False: self.export_requested.emit("EXCEL")
        )
        row.addWidget(self._export_button)
        return row

    def _build_filter_row(self) -> QHBoxLayout:
        """Membangun baris filter arah, aktivitas, sumber, metode, dan cari.

        Returns:
            Layout horizontal baris filter.
        """
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        self._direction_combo = self._add_filter_combo(
            row,
            "Arah",
            (
                ("Semua Arah", DIRECTION_ALL),
                ("Kas Masuk", DIRECTION_IN),
                ("Kas Keluar", DIRECTION_OUT),
            ),
        )
        self._activity_combo = self._add_filter_combo(
            row,
            "Aktivitas",
            (
                ("Semua Aktivitas", ACTIVITY_ALL),
                ("Operasional", ACTIVITY_OPERATIONAL),
                ("Non-Operasional", ACTIVITY_NON_OPERATIONAL),
            ),
        )
        self._source_combo = self._add_filter_combo(
            row,
            "Sumber",
            (
                ("Semua Sumber", SOURCE_ALL),
                ("Penjualan", SOURCE_SALE),
                ("Pembelian", SOURCE_PURCHASE),
                ("Kas Manual", SOURCE_MANUAL),
            ),
        )
        self._payment_combo = self._add_filter_combo(
            row,
            "Metode Bayar",
            (("Semua Metode", PAYMENT_METHOD_ALL),),
        )
        row.addStretch(1)
        search_column = QVBoxLayout()
        search_column.setContentsMargins(0, 0, 0, 0)
        search_column.setSpacing(3)
        search_caption = QLabel("Pencarian", self._filter_popover)
        search_caption.setObjectName("FilterCaption")
        self._search_edit = QLineEdit(self._filter_popover)
        self._search_edit.setPlaceholderText("Cari referensi, pihak, keterangan")
        self._search_edit.setClearButtonEnabled(True)
        self._search_edit.setMinimumWidth(230)
        self._search_edit.addAction(
            build_svg_icon(SVG_SEARCH, color=C_MUTED, size=13),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        search_column.addWidget(search_caption)
        search_column.addWidget(self._search_edit)
        row.addLayout(search_column)
        return row

    def _add_filter_combo(
        self,
        row: QHBoxLayout,
        caption: str,
        options: tuple[tuple[str, str], ...],
    ) -> QComboBox:
        """Menambahkan satu dropdown filter berlabel ke dalam baris.

        Args:
            row: Layout horizontal tempat dropdown diletakkan.
            caption: Teks label kecil di atas dropdown.
            options: Pasangan teks tampilan dan nilai data dropdown.

        Returns:
            Dropdown yang telah dibuat dan dipasang.
        """
        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(3)
        label = QLabel(caption, self._filter_popover)
        label.setObjectName("FilterCaption")
        combo = QComboBox(self._filter_popover)
        combo.setCursor(Qt.CursorShape.PointingHandCursor)
        combo.setMinimumWidth(122)
        for text, value in options:
            combo.addItem(text, value)
        column.addWidget(label)
        column.addWidget(combo)
        row.addLayout(column)
        return combo

    def _connect_signals(self) -> None:
        """Menghubungkan seluruh kontrol ke handler internal header."""
        self._start_edit.dateChanged.connect(self._on_date_changed)
        self._end_edit.dateChanged.connect(self._on_date_changed)
        self._direction_combo.currentIndexChanged.connect(
            self._on_filter_control_changed
        )
        self._activity_combo.currentIndexChanged.connect(
            self._on_filter_control_changed
        )
        self._source_combo.currentIndexChanged.connect(self._on_filter_control_changed)
        self._payment_combo.currentIndexChanged.connect(self._on_filter_control_changed)
        self._search_edit.textChanged.connect(self._on_search_changed)
        self._refresh_button.clicked.connect(self.refresh_requested.emit)
        self._audit_button.clicked.connect(self.audit_badge_clicked.emit)
        self._filter_button.clicked.connect(self._toggle_filter_popover)
        self._filter_popover.popover_closed.connect(self._on_filter_popover_closed)
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(300)
        self._search_timer.timeout.connect(self._emit_filter_changed)

    def _toggle_filter_popover(self) -> None:
        """Menampilkan atau menyembunyikan panel filter mengambang."""
        if self._filter_popover.isVisible():
            self._filter_popover.hide()
            return
        self._filter_popover.show_below(self._filter_button)
        self._filter_button.setChecked(True)

    def _on_filter_popover_closed(self) -> None:
        """Menyinkronkan status tombol filter saat panel popup ditutup."""
        self._filter_button.setChecked(False)

    def _on_preset_clicked(self, preset: str) -> None:
        """Menangani pemilihan preset periode pada header.

        Args:
            preset: Kunci preset yang dipilih pengguna.
        """
        self._apply_preset(preset)
        self._emit_filter_changed()

    def _on_date_changed(self, _value: QDate) -> None:
        """Menandai filter sebagai kustom saat tanggal diubah manual.

        Args:
            _value: Tanggal baru dari kontrol tanggal.
        """
        if self._updating_dates:
            return
        self._preset_key = PRESET_CUSTOM
        custom_button = self._preset_buttons.get(PRESET_CUSTOM)
        if custom_button is not None:
            custom_button.setChecked(True)
        if self._start_edit.date() > self._end_edit.date():
            self._updating_dates = True
            if self.sender() is self._start_edit:
                self._end_edit.setDate(self._start_edit.date())
            else:
                self._start_edit.setDate(self._end_edit.date())
            self._updating_dates = False
        self._emit_filter_changed()

    def _on_filter_control_changed(self, _index: int) -> None:
        """Memancarkan perubahan filter saat dropdown berubah.

        Args:
            _index: Indeks baru dropdown yang berubah.
        """
        self._emit_filter_changed()

    def _on_search_changed(self, _text: str) -> None:
        """Menjadwalkan pencarian setelah jeda debounce singkat.

        Args:
            _text: Teks pencarian terbaru.
        """
        self._search_timer.start()

    def _apply_preset(self, preset: str) -> None:
        """Menerapkan rentang tanggal sesuai preset yang dipilih.

        Args:
            preset: Kunci preset periode yang akan diterapkan.
        """
        today = QDate.currentDate()
        if preset == PRESET_CUSTOM:
            self._preset_key = PRESET_CUSTOM
            return
        if preset == PRESET_TODAY:
            start = today
            end = today
        elif preset == PRESET_7D:
            start = today.addDays(-6)
            end = today
        elif preset == PRESET_YEAR:
            start = QDate(today.year(), 1, 1)
            end = today
        else:
            start = QDate(today.year(), today.month(), 1)
            end = today
        self._preset_key = preset
        self._updating_dates = True
        self._start_edit.setDate(start)
        self._end_edit.setDate(end)
        self._updating_dates = False
        button = self._preset_buttons.get(preset)
        if button is not None:
            button.setChecked(True)

    def _emit_filter_changed(self) -> None:
        """Memancarkan state filter terbaru ke lapisan halaman."""
        self.filter_changed.emit(self.get_filter_state())

    def get_filter_state(self) -> FinanceFilterState:
        """Mengambil seluruh parameter filter yang aktif saat ini.

        Returns:
            FinanceFilterState berisi tanggal, pilihan dropdown, pencarian,
            dan granularitas grafik tren.
        """
        return FinanceFilterState(
            preset=self._preset_key,
            start_date=self._start_edit.date().toString("yyyy-MM-dd"),
            end_date=self._end_edit.date().toString("yyyy-MM-dd"),
            direction=_combo_value(self._direction_combo, DIRECTION_ALL),
            activity_type=_combo_value(self._activity_combo, ACTIVITY_ALL),
            source_type=_combo_value(self._source_combo, SOURCE_ALL),
            payment_method=_combo_value(self._payment_combo, PAYMENT_METHOD_ALL),
            search_query=self._search_edit.text().strip(),
            granularity=self._granularity,
        )

    def set_payment_methods(self, methods: list[str]) -> None:
        """Memperbarui daftar metode pembayaran pada dropdown filter.

        Args:
            methods: Nama metode pembayaran yang tersedia dari data.
        """
        current = _combo_value(self._payment_combo, PAYMENT_METHOD_ALL)
        self._payment_combo.blockSignals(True)
        self._payment_combo.clear()
        self._payment_combo.addItem("Semua Metode", PAYMENT_METHOD_ALL)
        seen: set[str] = set()
        for method in methods:
            trimmed = method.strip()
            if not trimmed or trimmed in seen:
                continue
            seen.add(trimmed)
            self._payment_combo.addItem(trimmed, trimmed)
        index = self._payment_combo.findData(current)
        self._payment_combo.setCurrentIndex(index if index >= 0 else 0)
        self._payment_combo.blockSignals(False)

    def set_last_updated(self, text: str) -> None:
        """Menampilkan waktu pembaruan data terakhir pada panel filter.

        Args:
            text: Teks waktu pembaruan yang sudah diformat.
        """
        if not text:
            self._updated_label.setVisible(False)
            return
        self._updated_label.setText(f"•  Diperbarui {text}")
        self._updated_label.setVisible(True)

    def set_mismatch_count(self, count: int) -> None:
        """Memperbarui badge audit sesuai jumlah temuan selisih.

        Args:
            count: Jumlah temuan selisih pembayaran.
        """
        self._mismatch_count = max(0, count)
        if count > 0:
            self._audit_button.setText(f"Audit: {count} selisih")
            self._audit_button.setIcon(
                build_svg_icon(SVG_AUDIT, color=C_AUDIT, size=14)
            )
            self._audit_button.setStyleSheet(
                "QPushButton { color: #FCD34D; background-color: "
                f"{_rgba_css(C_AUDIT, 0.14)}; border: 1px solid {C_AUDIT}; "
                "border-radius: 9px; padding: 5px 12px; font-size: 11px; "
                "font-weight: 700; }"
                "QPushButton:hover { background-color: "
                f"{_rgba_css(C_AUDIT, 0.26)}; }}"
            )
            self._audit_tooltip.set_text(
                "Terdapat selisih antara nominal dibayar dan rincian "
                "pembayaran. Klik untuk membuka tab audit."
            )
            return
        self._audit_button.setText("Audit bersih")
        self._audit_button.setIcon(build_svg_icon(SVG_CHECK, color=C_AUDIT_OK, size=14))
        self._audit_button.setStyleSheet(
            "QPushButton { color: #6EE7B7; background-color: "
            f"{_rgba_css(C_AUDIT_OK, 0.14)}; "
            f"border: 1px solid {C_AUDIT_OK}; border-radius: 9px; "
            "padding: 5px 12px; font-size: 11px; font-weight: 700; }"
            "QPushButton:hover { background-color: "
            f"{_rgba_css(C_AUDIT_OK, 0.26)}; }}"
        )
        self._audit_tooltip.set_text(
            "Semua nominal pembayaran konsisten dengan rincian transaksi."
        )

    def set_busy(self, is_busy: bool) -> None:
        """Mengaktifkan atau menonaktifkan kontrol selama pemuatan data.

        Args:
            is_busy: Status sibuk yang akan diterapkan.
        """
        controls: list[QWidget] = [
            self._refresh_button,
            self._export_button,
            self._start_edit,
            self._end_edit,
            self._direction_combo,
            self._activity_combo,
            self._source_combo,
            self._payment_combo,
            self._search_edit,
        ]
        controls.extend(self._preset_buttons.values())
        for control in controls:
            control.setEnabled(not is_busy)
        self._refresh_button.setText("Memuat..." if is_busy else "Muat Ulang")
        self._refresh_button.setIcon(
            build_svg_icon(
                SVG_REFRESH,
                color=C_MUTED if is_busy else C_IN_ALT,
                size=14,
            )
        )

    def set_granularity(self, value: str) -> None:
        """Menyinkronkan granularitas internal header dengan grafik tren.

        Args:
            value: Nilai granularitas DAILY atau MONTHLY.
        """
        self._granularity = _normalize_granularity(value)


class BaseFinanceChartCard(QFrame):
    """Kartu grafik gelap dengan judul, subjudul, dan slot toolbar."""

    def __init__(
        self,
        title: str,
        subtitle: str,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi kerangka kartu grafik.

        Args:
            title: Judul grafik yang ditampilkan.
            subtitle: Deskripsi singkat di bawah judul.
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("FinanceChartCard")
        self.setMinimumHeight(320)
        self._title_label = QLabel(title, self)
        title_font = QFont()
        title_font.setPointSize(11)
        title_font.setWeight(QFont.Weight.Bold)
        self._title_label.setFont(title_font)
        self._title_label.setStyleSheet(
            "color: #F8FAFC; border: none; background: transparent;"
        )
        self._subtitle_label = QLabel(subtitle, self)
        subtitle_font = QFont()
        subtitle_font.setPointSize(8)
        self._subtitle_label.setFont(subtitle_font)
        self._subtitle_label.setStyleSheet(
            "color: #64748B; border: none; background: transparent;"
        )
        self._toolbar_layout = QHBoxLayout()
        self._toolbar_layout.setContentsMargins(0, 0, 0, 0)
        self._toolbar_layout.setSpacing(6)
        self._body_layout = QVBoxLayout()
        self._body_layout.setContentsMargins(0, 0, 0, 0)
        self._body_layout.setSpacing(4)
        self._build_layout()

    def _build_layout(self) -> None:
        """Menyusun header teks, slot toolbar, dan area isi kartu."""
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 12, 18, 12)
        root.setSpacing(8)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(2)
        text_column.addWidget(self._title_label)
        text_column.addWidget(self._subtitle_label)
        header.addLayout(text_column, 1)
        header.addLayout(self._toolbar_layout)
        root.addLayout(header)
        root.addLayout(self._body_layout, 1)

    def add_toolbar_widget(self, widget: QWidget) -> None:
        """Menambahkan kontrol ke slot toolbar kanan atas kartu.

        Args:
            widget: Widget kontrol yang akan ditambahkan.
        """
        self._toolbar_layout.addWidget(widget)

    def add_body_widget(self, widget: QWidget, stretch: int = 1) -> None:
        """Menambahkan widget ke area isi utama kartu.

        Args:
            widget: Widget yang akan ditambahkan.
            stretch: Faktor peregangan tata letak.
        """
        self._body_layout.addWidget(widget, stretch)

    def set_subtitle(self, text: str) -> None:
        """Memperbarui teks deskripsi singkat kartu.

        Args:
            text: Teks subjudul terbaru.
        """
        self._subtitle_label.setText(text)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar kaca gelap, garis tepi, dan aksen atas kartu.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            path = QPainterPath()
            path.addRoundedRect(rect, 15.0, 15.0)
            background = QLinearGradient(rect.topLeft(), rect.bottomRight())
            background.setColorAt(0.0, QColor("#1A1A2A"))
            background.setColorAt(1.0, QColor("#131320"))
            painter.fillPath(path, QBrush(background))
            painter.setPen(QPen(_color_with_alpha("#313244", 190), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            accent = QLinearGradient(rect.topLeft(), rect.topRight())
            accent.setColorAt(0.0, _color_with_alpha(C_IN_ALT, 0))
            accent.setColorAt(0.35, _color_with_alpha(C_IN_ALT, 210))
            accent.setColorAt(0.65, _color_with_alpha(C_OPERATIONAL, 200))
            accent.setColorAt(1.0, _color_with_alpha(C_OPERATIONAL, 0))
            painter.setPen(QPen(QBrush(accent), 1.6))
            painter.drawLine(
                QPointF(rect.left() + 18.0, rect.top() + 1.0),
                QPointF(rect.right() - 18.0, rect.top() + 1.0),
            )
        finally:
            painter.end()


class CashFlowTrendCanvas(QWidget):
    """Kanvas QPainter tren arus kas dengan batang, kurva, dan tooltip."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kanvas tren arus kas.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._points: list[CashFlowTrendPoint] = []
        self._hovered_index = -1
        self._show_in = True
        self._show_out = True
        self._show_net = True
        self._x_positions: list[float] = []
        self._group_width = 0.0
        self._plot_rect = QRectF()
        self._lower = 0.0
        self._span = 1.0
        self._base_y = 0.0
        self.setMinimumHeight(288)
        self.setMouseTracking(True)

    @override
    def sizeHint(self) -> QSize:
        """Memberikan ukuran ideal kanvas tren arus kas.

        Returns:
            Ukuran QSize yang disarankan.
        """
        return QSize(640, 300)

    def set_points(self, points: list[CashFlowTrendPoint]) -> None:
        """Mengganti seluruh titik deret waktu yang ditampilkan.

        Args:
            points: Daftar titik tren arus kas terbaru.
        """
        self._points = list(points)
        self._hovered_index = -1
        self.update()

    def set_series_visibility(
        self,
        show_in: bool,
        show_out: bool,
        show_net: bool,
    ) -> None:
        """Mengatur seri mana saja yang digambar pada kanvas.

        Args:
            show_in: Menampilkan batang kas masuk.
            show_out: Menampilkan batang kas keluar.
            show_net: Menampilkan kurva arus kas bersih.
        """
        self._show_in = show_in
        self._show_out = show_out
        self._show_net = show_net
        self.update()

    def _value_to_y(self, value: float) -> float:
        """Mengubah nilai data menjadi koordinat Y pada area plot.

        Args:
            value: Nilai nominal yang akan dipetakan.

        Returns:
            Koordinat Y dalam sistem koordinat widget.
        """
        ratio = (value - self._lower) / self._span
        return self._plot_rect.bottom() - ratio * self._plot_rect.height()

    def _paint_grid(
        self,
        painter: QPainter,
        full: QRectF,
        ticks: list[float],
    ) -> None:
        """Menggambar garis kisi horizontal beserta label sumbu Y.

        Args:
            painter: Instance QPainter aktif.
            full: Area penuh kanvas untuk perataan label.
            ticks: Nilai tick sumbu Y yang akan digambar.
        """
        grid_pen = QPen(_color_with_alpha("#313244", 150), 1.0)
        grid_pen.setStyle(Qt.PenStyle.DashLine)
        label_font = QFont()
        label_font.setPointSize(8)
        label_font.setWeight(QFont.Weight.Medium)
        for tick in ticks:
            y_pos = self._value_to_y(tick)
            painter.setPen(grid_pen)
            painter.drawLine(
                QPointF(self._plot_rect.left(), y_pos),
                QPointF(self._plot_rect.right(), y_pos),
            )
            painter.setFont(label_font)
            painter.setPen(QColor(C_MUTED))
            painter.drawText(
                QRectF(full.left(), y_pos - 8.0, 58.0, 16.0),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                _format_compact_rupiah(tick),
            )
        painter.setPen(QPen(_color_with_alpha("#313244", 220), 1.2))
        painter.drawLine(
            QPointF(self._plot_rect.left(), self._plot_rect.bottom()),
            QPointF(self._plot_rect.right(), self._plot_rect.bottom()),
        )

    def _paint_bars(self, painter: QPainter, plot: QRectF) -> None:
        """Menggambar batang kas masuk dan kas keluar per periode.

        Args:
            painter: Instance QPainter aktif.
            plot: Area plot tempat batang digambar.
        """
        count = len(self._points)
        group_width = plot.width() / max(count, 1)
        self._group_width = group_width
        self._x_positions = []
        bar_width = max(min(group_width * 0.28, 22.0), 1.0)
        gap = min(2.0, group_width * 0.04)
        for index, point in enumerate(self._points):
            center = plot.left() + group_width * (index + 0.5)
            self._x_positions.append(center)
            if self._show_in and point.total_in > 0:
                top = self._value_to_y(float(point.total_in))
                rect = QRectF(
                    center - bar_width - gap / 2.0,
                    max(top, plot.top()),
                    bar_width,
                    max(self._base_y - max(top, plot.top()), 0.0),
                )
                if rect.height() >= 1.0:
                    gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                    gradient.setColorAt(0.0, QColor(C_IN_ALT))
                    gradient.setColorAt(1.0, QColor(C_IN))
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QBrush(gradient))
                    painter.drawPath(_build_top_rounded_rect_path(rect, 4.0))
            if self._show_out and point.total_out > 0:
                top = self._value_to_y(float(point.total_out))
                rect = QRectF(
                    center + gap / 2.0,
                    max(top, plot.top()),
                    bar_width,
                    max(self._base_y - max(top, plot.top()), 0.0),
                )
                if rect.height() >= 1.0:
                    gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                    gradient.setColorAt(0.0, QColor(C_OUT_ALT))
                    gradient.setColorAt(1.0, QColor(C_OUT))
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QBrush(gradient))
                    painter.drawPath(_build_top_rounded_rect_path(rect, 4.0))

    def _paint_net_line(self, painter: QPainter, plot: QRectF) -> None:
        """Menggambar kurva halus arus kas bersih beserta node nilainya.

        Args:
            painter: Instance QPainter aktif.
            plot: Area plot tempat kurva digambar.
        """
        coords = [
            QPointF(
                self._x_positions[index],
                self._value_to_y(float(point.net_amount)),
            )
            for index, point in enumerate(self._points)
            if index < len(self._x_positions)
        ]
        if not coords:
            return
        curve = _build_smooth_curve_path(coords, plot.top(), plot.bottom())
        pen = QPen(
            _color_with_alpha(C_AUDIT, 230),
            2.2,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(curve)
        painter.setPen(QPen(QColor("#181825"), 2.0))
        painter.setBrush(QColor(C_AUDIT))
        for coord in coords:
            painter.drawEllipse(coord, 3.4, 3.4)

    def _paint_axis_labels(self, painter: QPainter, plot: QRectF) -> None:
        """Menggambar label periode pada sumbu X secara adaptif.

        Args:
            painter: Instance QPainter aktif.
            plot: Area plot yang menjadi acuan posisi label.
        """
        count = len(self._points)
        label_font = QFont()
        label_font.setPointSize(8)
        label_font.setWeight(QFont.Weight.Medium)
        painter.setFont(label_font)
        painter.setPen(QColor(C_MUTED))
        step = max(1, math.ceil(count / 8))
        for index in range(0, count, step):
            center = self._x_positions[index]
            painter.drawText(
                QRectF(
                    center - self._group_width / 2.0,
                    plot.bottom() + 6.0,
                    self._group_width,
                    18.0,
                ),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                self._points[index].period_label,
            )

    def _paint_hover(
        self,
        painter: QPainter,
        full: QRectF,
        plot: QRectF,
    ) -> None:
        """Menggambar garis bantu dan tooltip pada titik yang disorot.

        Args:
            painter: Instance QPainter aktif.
            full: Area penuh kanvas untuk batas tooltip.
            plot: Area plot tempat garis bantu digambar.
        """
        if not 0 <= self._hovered_index < len(self._points):
            return
        point = self._points[self._hovered_index]
        x_pos = self._x_positions[self._hovered_index]
        painter.setPen(
            QPen(
                _color_with_alpha(C_IN_ALT, 120),
                1.0,
                Qt.PenStyle.DashLine,
            )
        )
        painter.drawLine(
            QPointF(x_pos, plot.top()),
            QPointF(x_pos, plot.bottom()),
        )
        rows: list[tuple[str, str, str]] = [
            ("Kas Masuk", format_rupiah(point.total_in), C_IN),
            ("Kas Keluar", format_rupiah(point.total_out), C_OUT),
            (
                "Arus Bersih",
                format_rupiah(point.net_amount, show_sign=True),
                C_AUDIT,
            ),
        ]
        _draw_floating_tooltip(
            painter,
            full,
            QPointF(x_pos, plot.top() + 28.0),
            point.period_label,
            rows,
        )

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar seluruh elemen grafik tren arus kas.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            full = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            if not self._points:
                self._x_positions = []
                _draw_canvas_empty_state(
                    painter,
                    full,
                    "Belum ada data arus kas pada periode ini",
                )
                return
            plot = QRectF(
                full.left() + 66.0,
                full.top() + 12.0,
                full.width() - 84.0,
                full.height() - 56.0,
            )
            self._plot_rect = plot
            values: list[float] = [0.0]
            for point in self._points:
                if self._show_in:
                    values.append(float(point.total_in))
                if self._show_out:
                    values.append(float(point.total_out))
                if self._show_net:
                    values.append(float(point.net_amount))
            lower, upper, ticks = _compute_axis_bounds(values, 4)
            self._lower = lower
            self._span = max(upper - lower, 1.0)
            self._base_y = max(
                plot.top(),
                min(plot.bottom(), self._value_to_y(0.0)),
            )
            self._paint_grid(painter, full, ticks)
            self._paint_bars(painter, plot)
            if self._show_net:
                self._paint_net_line(painter, plot)
            self._paint_axis_labels(painter, plot)
            self._paint_hover(painter, full, plot)
        finally:
            painter.end()

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Melacak titik tren terdekat saat kursor bergerak di atas kanvas.

        Args:
            event: Objek QMouseEvent dari Qt.
        """
        if not self._points or not self._x_positions:
            super().mouseMoveEvent(event)
            return
        position = event.position()
        nearest = -1
        best_distance = float("inf")
        for index, x_pos in enumerate(self._x_positions):
            distance = abs(position.x() - x_pos)
            if distance < best_distance:
                best_distance = distance
                nearest = index
        threshold = max(self._group_width * 0.5, 16.0)
        new_index = nearest if best_distance <= threshold else -1
        if new_index != self._hovered_index:
            self._hovered_index = new_index
            self.update()
        super().mouseMoveEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        """Menghilangkan sorotan saat kursor meninggalkan kanvas.

        Args:
            event: Objek QEvent dari Qt.
        """
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.update()
        super().leaveEvent(event)


class CashFlowTrendChartWidget(BaseFinanceChartCard):
    """Kartu grafik tren arus kas dengan kontrol granularitas dan legenda.

    Signals:
        granularity_changed: Dipancarkan saat granularitas deret berubah.
    """

    granularity_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kartu grafik tren beserta kontrolnya.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(
            "Tren Arus Kas",
            "Perbandingan kas masuk, kas keluar, dan arus bersih",
            parent,
        )
        self._granularity = GRANULARITY_DAILY
        self._granularity_buttons: dict[str, QPushButton] = {}
        granularity_group = QButtonGroup(self)
        granularity_group.setExclusive(True)
        toggles: tuple[tuple[str, str], ...] = (
            (GRANULARITY_DAILY, "Harian"),
            (GRANULARITY_MONTHLY, "Bulanan"),
        )
        for value, label in toggles:
            button = _create_chip_button(label, C_IN_ALT, self)
            granularity_group.addButton(button)
            self._granularity_buttons[value] = button
            button.clicked.connect(
                lambda checked=False, mode=value: self._on_granularity_clicked(mode)
            )
            self.add_toolbar_widget(button)
        legend_bar = QWidget(self)
        legend_bar.setObjectName("LegendBar")
        legend_bar.setStyleSheet(
            "QWidget#LegendBar { background: transparent; border: none; }"
        )
        legend_bar.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        legend_layout = QHBoxLayout(legend_bar)
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_layout.setSpacing(6)
        legend_layout.addStretch(1)
        self._legend_buttons: dict[str, QPushButton] = {}
        legends: tuple[tuple[str, str, str], ...] = (
            ("IN", "Masuk", C_IN),
            ("OUT", "Keluar", C_OUT),
            ("NET", "Bersih", C_AUDIT),
        )
        for key, label, color in legends:
            button = _create_chip_button(label, color, legend_bar)
            button.setChecked(True)
            button.toggled.connect(self._on_legend_toggled)
            self._legend_buttons[key] = button
            legend_layout.addWidget(button)
        self._canvas = CashFlowTrendCanvas(self)
        self.add_body_widget(legend_bar, 0)
        self.add_body_widget(self._canvas, 1)
        self.set_granularity(GRANULARITY_DAILY)

    def _on_granularity_clicked(self, value: str) -> None:
        """Memancarkan perubahan granularitas yang dipilih pengguna.

        Args:
            value: Nilai granularitas dari tombol yang ditekan.
        """
        normalized = _normalize_granularity(value)
        if normalized == self._granularity:
            return
        self._granularity = normalized
        self.granularity_changed.emit(normalized)

    def _on_legend_toggled(self, _checked: bool) -> None:
        """Menyinkronkan visibilitas seri kanvas dengan tombol legenda.

        Args:
            _checked: Status centang tombol yang berubah.
        """
        self._canvas.set_series_visibility(
            self._legend_buttons["IN"].isChecked(),
            self._legend_buttons["OUT"].isChecked(),
            self._legend_buttons["NET"].isChecked(),
        )

    def set_trend_data(self, points: list[CashFlowTrendPoint]) -> None:
        """Mengganti data deret waktu yang ditampilkan grafik tren.

        Args:
            points: Daftar titik tren arus kas terbaru.
        """
        self._canvas.set_points(points)

    def set_granularity(self, value: str) -> None:
        """Mengatur granularitas aktif tanpa memancarkan sinyal.

        Args:
            value: Nilai granularitas DAILY atau MONTHLY.
        """
        normalized = _normalize_granularity(value)
        self._granularity = normalized
        button = self._granularity_buttons.get(normalized)
        if button is not None:
            button.setChecked(True)


class CategoryBreakdownCanvas(QWidget):
    """Kanvas komposisi kategori donat dan peringkat metode pembayaran."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kanvas komposisi kategori.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._mode = VIEW_MODE_IN
        self._categories: list[CategorySummaryData] = []
        self._payments: list[PaymentMethodSummaryData] = []
        self._hovered_slice = -1
        self._hovered_method = -1
        self._donut_center = QPointF()
        self._donut_radius = 0.0
        self._donut_inner = 0.0
        self._slice_fractions: list[float] = []
        self._method_rects: list[QRectF] = []
        self._legend_rects: list[QRectF] = []
        self.setMinimumHeight(288)
        self.setMouseTracking(True)

    @override
    def sizeHint(self) -> QSize:
        """Memberikan ukuran ideal kanvas komposisi kategori.

        Returns:
            Ukuran QSize yang disarankan.
        """
        return QSize(460, 300)

    def set_category_data(self, items: list[CategorySummaryData]) -> None:
        """Mengganti data ringkasan kategori yang ditampilkan.

        Args:
            items: Daftar ringkasan kategori terbaru.
        """
        self._categories = list(items)
        self._hovered_slice = -1
        self._hovered_method = -1
        self.update()

    def set_payment_data(self, items: list[PaymentMethodSummaryData]) -> None:
        """Mengganti data ringkasan metode pembayaran.

        Args:
            items: Daftar ringkasan metode pembayaran terbaru.
        """
        self._payments = list(items)
        self._hovered_slice = -1
        self._hovered_method = -1
        self.update()

    def set_mode(self, mode: str) -> None:
        """Mengatur mode tampilan kanvas.

        Args:
            mode: Nilai IN, OUT, atau METHOD.
        """
        self._mode = _normalize_view_mode(mode)
        self._hovered_slice = -1
        self._hovered_method = -1
        self.update()

    def _empty_message(self) -> str:
        """Menentukan pesan keadaan kosong sesuai mode tampilan aktif.

        Returns:
            Teks pesan yang sesuai untuk mode saat ini.
        """
        if self._mode == VIEW_MODE_METHOD:
            return "Belum ada data metode pembayaran"
        if self._mode == VIEW_MODE_OUT:
            return "Belum ada kas keluar pada periode ini"
        return "Belum ada kas masuk pada periode ini"

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar donat kategori atau peringkat metode pembayaran.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            full = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            if self._mode == VIEW_MODE_METHOD:
                self._paint_methods(painter, full)
            else:
                self._paint_donut(painter, full)
        finally:
            painter.end()

    def _paint_methods(self, painter: QPainter, full: QRectF) -> None:
        """Menggambar peringkat metode pembayaran sebagai batang bertumpuk.

        Args:
            painter: Instance QPainter aktif.
            full: Area penuh kanvas yang tersedia.
        """
        payments = sorted(
            self._payments,
            key=lambda item: item["total_in"] + item["total_out"],
            reverse=True,
        )[:7]
        self._method_rects = []
        totals = [max(item["total_in"] + item["total_out"], 0) for item in payments]
        if not payments or max(totals) <= 0:
            _draw_canvas_empty_state(painter, full, self._empty_message())
            return
        max_total = float(max(totals))
        row_height = min((full.height() - 12.0) / len(payments), 40.0)
        label_width = min(118.0, full.width() * 0.30)
        value_width = 88.0
        bar_left = full.left() + label_width + 12.0
        bar_width = max(
            full.width() - label_width - value_width - 34.0,
            40.0,
        )
        label_font = QFont()
        label_font.setPointSize(8)
        label_font.setWeight(QFont.Weight.DemiBold)
        value_font = QFont()
        value_font.setPointSize(8)
        value_font.setWeight(QFont.Weight.Bold)
        metrics = QFontMetrics(label_font)
        for index, item in enumerate(payments):
            top = full.top() + index * row_height
            row_rect = QRectF(
                full.left() + 2.0,
                top,
                full.width() - 4.0,
                row_height - 4.0,
            )
            self._method_rects.append(row_rect)
            if index == self._hovered_method:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(_color_with_alpha(C_IN_ALT, 24)))
                painter.drawRoundedRect(row_rect, 6.0, 6.0)
            track = QRectF(
                bar_left,
                top + (row_height - 4.0) / 2.0 - 7.0,
                bar_width,
                14.0,
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(_color_with_alpha("#FFFFFF", 14)))
            painter.drawRoundedRect(track, 7.0, 7.0)
            total = float(max(item["total_in"] + item["total_out"], 0))
            in_width = track.width() * max(item["total_in"], 0) / max_total
            out_width = track.width() * max(item["total_out"], 0) / max_total
            if in_width >= 1.0:
                in_rect = QRectF(
                    track.left(),
                    track.top(),
                    max(in_width, 2.0),
                    track.height(),
                )
                gradient = QLinearGradient(in_rect.topLeft(), in_rect.topRight())
                gradient.setColorAt(0.0, QColor(C_IN))
                gradient.setColorAt(1.0, QColor(C_IN_ALT))
                painter.setBrush(QBrush(gradient))
                painter.drawRoundedRect(in_rect, 7.0, 7.0)
            if out_width >= 1.0:
                out_rect = QRectF(
                    track.left() + in_width,
                    track.top(),
                    max(out_width, 2.0),
                    track.height(),
                )
                painter.setBrush(QColor(C_OUT))
                painter.drawRoundedRect(out_rect, 7.0, 7.0)
            painter.setFont(label_font)
            painter.setPen(QColor(C_TEXT))
            painter.drawText(
                QRectF(
                    full.left() + 2.0,
                    top,
                    label_width,
                    row_height - 4.0,
                ),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                metrics.elidedText(
                    item["payment_method"],
                    Qt.TextElideMode.ElideRight,
                    int(label_width),
                ),
            )
            painter.setFont(value_font)
            painter.setPen(QColor(C_TEXT))
            painter.drawText(
                QRectF(
                    full.right() - value_width,
                    top,
                    value_width,
                    row_height - 4.0,
                ),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                _format_compact_rupiah(total),
            )

    def _paint_donut(self, painter: QPainter, full: QRectF) -> None:
        """Menggambar donat komposisi kategori beserta legenda nominalnya.

        Args:
            painter: Instance QPainter aktif.
            full: Area penuh kanvas yang tersedia.
        """
        items = [item for item in self._categories if item["direction"] == self._mode]
        items.sort(key=lambda item: item["total_amount"], reverse=True)
        self._slice_fractions = []
        total = sum(max(item["total_amount"], 0) for item in items)
        if not items or total <= 0:
            self._donut_radius = 0.0
            _draw_canvas_empty_state(painter, full, self._empty_message())
            return
        radius = min(
            full.height() * 0.36,
            full.width() * 0.23,
            132.0,
        )
        center = QPointF(
            full.left() + full.width() * 0.30,
            full.center().y(),
        )
        inner = radius * 0.62
        self._donut_center = center
        self._donut_radius = radius
        self._donut_inner = inner
        pie_rect = QRectF(
            center.x() - radius,
            center.y() - radius,
            radius * 2.0,
            radius * 2.0,
        )
        start_angle = 90.0
        percentage_font = QFont()
        percentage_font.setPointSize(8)
        percentage_font.setWeight(QFont.Weight.Bold)
        for index, item in enumerate(items):
            fraction = max(item["total_amount"], 0) / float(total)
            self._slice_fractions.append(fraction)
            span = -fraction * 360.0
            color = QColor(CHART_PALETTE[index % len(CHART_PALETTE)])
            if index == self._hovered_slice:
                color = color.lighter(120)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawPie(
                pie_rect,
                round(start_angle * 16.0),
                round(span * 16.0),
            )
            if fraction >= 0.06:
                middle = math.radians(start_angle + span / 2.0)
                label_radius = (radius + inner) / 2.0
                label_center = QPointF(
                    center.x() + math.cos(middle) * label_radius,
                    center.y() - math.sin(middle) * label_radius,
                )
                painter.setFont(percentage_font)
                painter.setPen(QColor("#F8FAFC"))
                painter.drawText(
                    QRectF(
                        label_center.x() - 24.0,
                        label_center.y() - 9.0,
                        48.0,
                        18.0,
                    ),
                    Qt.AlignmentFlag.AlignCenter,
                    f"{fraction * 100.0:.0f}%",
                )
            start_angle += span
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#181825"))
        painter.drawEllipse(center, inner, inner)
        value_font = QFont()
        value_font.setPointSize(12)
        value_font.setWeight(QFont.Weight.Bold)
        caption_font = QFont()
        caption_font.setPointSize(8)
        caption_font.setWeight(QFont.Weight.Medium)
        painter.setFont(value_font)
        painter.setPen(QColor(C_IN if self._mode == VIEW_MODE_IN else C_OUT))
        total_text = (
            format_rupiah(total) if inner >= 58.0 else _format_compact_rupiah(total)
        )
        painter.drawText(
            QRectF(
                center.x() - inner * 0.92,
                center.y() - 16.0,
                inner * 1.84,
                20.0,
            ),
            Qt.AlignmentFlag.AlignCenter,
            total_text,
        )
        painter.setFont(caption_font)
        painter.setPen(QColor(C_MUTED))
        painter.drawText(
            QRectF(
                center.x() - inner * 0.92,
                center.y() + 5.0,
                inner * 1.84,
                16.0,
            ),
            Qt.AlignmentFlag.AlignCenter,
            "Kas Masuk" if self._mode == VIEW_MODE_IN else "Kas Keluar",
        )
        legend_left = center.x() + radius + 26.0
        legend_width = full.right() - legend_left - 4.0
        if legend_width >= 130.0:
            self._paint_donut_legend(
                painter,
                items,
                total,
                legend_left,
                legend_width,
                center.y() - radius * 0.72,
            )

    def _paint_donut_legend(
        self,
        painter: QPainter,
        items: list[CategorySummaryData],
        total: int,
        left: float,
        width: float,
        top: float,
    ) -> None:
        """Menggambar legenda donat berisi nama kategori dan persentase.

        Args:
            painter: Instance QPainter aktif.
            items: Kategori terurut yang ditampilkan pada donat.
            total: Total nominal seluruh kategori aktif.
            left: Koordinat X awal area legenda.
            width: Lebar area legenda.
            top: Koordinat Y awal area legenda.
        """
        entries: list[tuple[str, float, str]] = []
        extra_amount = 0
        for index, item in enumerate(items):
            if index < 6:
                entries.append(
                    (
                        item["category_name"],
                        float(item["percentage"]),
                        CHART_PALETTE[index % len(CHART_PALETTE)],
                    )
                )
            else:
                extra_amount += item["total_amount"]
        if extra_amount > 0 and total > 0:
            entries.append(
                (
                    "Lainnya",
                    extra_amount / float(total) * 100.0,
                    C_MUTED,
                )
            )
        label_font = QFont()
        label_font.setPointSize(8)
        label_font.setWeight(QFont.Weight.Medium)
        value_font = QFont()
        value_font.setPointSize(8)
        value_font.setWeight(QFont.Weight.Bold)
        metrics = QFontMetrics(label_font)
        row_height = 25.0
        for index, (label, percentage, color_hex) in enumerate(entries):
            row_top = top + index * row_height
            if row_top + row_height > self.height() - 4.0:
                break
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color_hex))
            painter.drawEllipse(
                QPointF(left + 5.0, row_top + 10.0),
                4.0,
                4.0,
            )
            painter.setFont(label_font)
            painter.setPen(QColor(C_TEXT))
            painter.drawText(
                QRectF(left + 16.0, row_top, width - 62.0, 20.0),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                metrics.elidedText(
                    label,
                    Qt.TextElideMode.ElideRight,
                    int(width - 64.0),
                ),
            )
            painter.setFont(value_font)
            painter.setPen(QColor(color_hex))
            painter.drawText(
                QRectF(
                    left + width - 46.0,
                    row_top,
                    46.0,
                    20.0,
                ),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                f"{percentage:.1f}%",
            )

    def _slice_at(self, position: QPointF) -> int:
        """Menentukan indeks irisan donat pada posisi kursor tertentu.

        Args:
            position: Koordinat kursor dalam sistem koordinat widget.

        Returns:
            Indeks irisan yang disorot, atau -1 bila di luar donat.
        """
        if self._donut_radius <= 0.0:
            return -1
        dx = position.x() - self._donut_center.x()
        dy = position.y() - self._donut_center.y()
        distance = math.hypot(dx, dy)
        if distance < self._donut_inner or distance > self._donut_radius:
            return -1
        angle = (90.0 - math.degrees(math.atan2(-dy, dx))) % 360.0
        accumulated = 0.0
        for index, fraction in enumerate(self._slice_fractions):
            accumulated += fraction * 360.0
            if angle <= accumulated:
                return index
        return -1

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Melacak irisan donat atau baris metode yang sedang disorot.

        Args:
            event: Objek QMouseEvent dari Qt.
        """
        position = event.position()
        new_slice = -1
        new_method = -1
        if self._mode == VIEW_MODE_METHOD:
            for index, rect in enumerate(self._method_rects):
                if rect.contains(position):
                    new_method = index
                    break
        else:
            new_slice = self._slice_at(position)
        if new_slice != self._hovered_slice or new_method != self._hovered_method:
            self._hovered_slice = new_slice
            self._hovered_method = new_method
            self.update()
        super().mouseMoveEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        """Menghilangkan sorotan saat kursor meninggalkan kanvas.

        Args:
            event: Objek QEvent dari Qt.
        """
        if self._hovered_slice != -1 or self._hovered_method != -1:
            self._hovered_slice = -1
            self._hovered_method = -1
            self.update()
        super().leaveEvent(event)


class CategoryBreakdownChartWidget(BaseFinanceChartCard):
    """Kartu komposisi kategori dengan mode masuk, keluar, dan metode.

    Signals:
        mode_changed: Dipancarkan saat mode tampilan komposisi berubah.
    """

    mode_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kartu komposisi kategori.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(
            "Komposisi Kategori",
            "Distribusi kas dan metode pembayaran",
            parent,
        )
        self._mode = VIEW_MODE_IN
        self._mode_buttons: dict[str, QPushButton] = {}
        mode_group = QButtonGroup(self)
        mode_group.setExclusive(True)
        toggles: tuple[tuple[str, str], ...] = (
            (VIEW_MODE_IN, "Kas Masuk"),
            (VIEW_MODE_OUT, "Kas Keluar"),
            (VIEW_MODE_METHOD, "Metode Bayar"),
        )
        for value, label in toggles:
            button = _create_chip_button(label, C_OPERATIONAL, self)
            mode_group.addButton(button)
            self._mode_buttons[value] = button
            button.clicked.connect(
                lambda checked=False, mode=value: self._on_mode_clicked(mode)
            )
            self.add_toolbar_widget(button)
        self._canvas = CategoryBreakdownCanvas(self)
        self.add_body_widget(self._canvas, 1)
        self._mode_buttons[VIEW_MODE_IN].setChecked(True)
        self._canvas.set_mode(VIEW_MODE_IN)

    def _on_mode_clicked(self, mode: str) -> None:
        """Memancarkan perubahan mode komposisi yang dipilih pengguna.

        Args:
            mode: Nilai mode dari tombol yang ditekan.
        """
        normalized = _normalize_view_mode(mode)
        if normalized == self._mode:
            return
        self._mode = normalized
        self._canvas.set_mode(normalized)
        self.mode_changed.emit(normalized)

    def set_category_data(self, items: list[CategorySummaryData]) -> None:
        """Mengganti data kategori pada kanvas komposisi.

        Args:
            items: Daftar ringkasan kategori terbaru.
        """
        self._canvas.set_category_data(items)

    def set_payment_data(self, items: list[PaymentMethodSummaryData]) -> None:
        """Mengganti data metode pembayaran pada kanvas komposisi.

        Args:
            items: Daftar ringkasan metode pembayaran terbaru.
        """
        self._canvas.set_payment_data(items)

    def set_mode(self, mode: str) -> None:
        """Mengatur mode tampilan komposisi tanpa memancarkan sinyal.

        Args:
            mode: Nilai mode IN, OUT, atau METHOD.
        """
        normalized = _normalize_view_mode(mode)
        self._mode = normalized
        button = self._mode_buttons.get(normalized)
        if button is not None:
            button.setChecked(True)
        self._canvas.set_mode(normalized)


class CashFlowTableModel(QAbstractTableModel):
    """Model tabel mutasi arus kas dengan sebelas kolom informasi."""

    HEADERS: tuple[str, ...] = (
        "Tanggal",
        "Arah",
        "Sumber",
        "Referensi",
        "Pihak",
        "Kategori",
        "Aktivitas",
        "Metode",
        "Kas Masuk",
        "Kas Keluar",
        "Keterangan",
    )

    def __init__(self, parent: QObject | None = None) -> None:
        """Menginisialisasi model tabel mutasi arus kas.

        Args:
            parent: Objek induk opsional.
        """
        super().__init__(parent)
        self._rows: list[CashFlowRowData] = []

    @override
    def rowCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah baris mutasi yang tersedia.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah baris, atau nol bila indeks induk valid.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self._rows)

    @override
    def columnCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah kolom tabel mutasi.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah kolom tabel mutasi.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self.HEADERS)

    @override
    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan data tampilan, perataan, dan payload baris.

        Args:
            index: Indeks sel yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Nilai sesuai peran, atau None bila tidak relevan.
        """
        if not index.isValid() or not 0 <= index.row() < len(self._rows):
            return None
        row = self._rows[index.row()]
        column = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            return self._display_value(row, column)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if 8 <= column <= 9:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.UserRole:
            return row
        if role == CUSTOM_TOOLTIP_ROLE:
            description = row["description"] or "-"
            return f"{row['reference_number']}\nKeterangan: {description}"
        return None

    def _display_value(self, row: CashFlowRowData, column: int) -> str:
        """Mengubah satu baris data menjadi teks tampilan per kolom.

        Args:
            row: Baris mutasi arus kas sumber.
            column: Indeks kolom yang diminta.

        Returns:
            Teks tampilan yang sesuai untuk kolom tersebut.
        """
        if column == 0:
            return _format_datetime_text(row["transaction_date"])
        if column == 1:
            return _label_for_direction(row["direction"])
        if column == 2:
            return _label_for_source(row["source_type"])
        if column == 3:
            return row["reference_number"] or "-"
        if column == 4:
            return row["party_name"] or "-"
        if column == 5:
            return row["category_name"] or "-"
        if column == 6:
            return _label_for_activity(row["activity_type"])
        if column == 7:
            return row["payment_method"] or "-"
        if column == 8:
            if row["amount_in"] > 0:
                return format_rupiah(row["amount_in"])
            return "-"
        if column == 9:
            if row["amount_out"] > 0:
                return format_rupiah(row["amount_out"])
            return "-"
        return row["description"] or "-"

    @override
    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan teks judul kolom tabel mutasi.

        Args:
            section: Indeks kolom atau baris yang diminta.
            orientation: Orientasi header yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Teks judul kolom, atau None untuk header vertikal.
        """
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
            and 0 <= section < len(self.HEADERS)
        ):
            return self.HEADERS[section]
        return None

    @override
    def flags(self, index: QModelIndex | QPersistentModelIndex) -> Qt.ItemFlag:
        """Menandai sel tabel sebagai aktif dan dapat dipilih.

        Args:
            index: Indeks sel yang diminta Qt.

        Returns:
            Kombinasi flag item untuk sel tersebut.
        """
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def set_rows(self, rows: list[CashFlowRowData]) -> None:
        """Mengganti seluruh baris mutasi yang ditampilkan.

        Args:
            rows: Daftar baris mutasi terbaru.
        """
        self.beginResetModel()
        self._rows = list(rows)
        self.endResetModel()

    def get_row(self, index: QModelIndex) -> CashFlowRowData | None:
        """Mengambil payload baris pada indeks tertentu.

        Args:
            index: Indeks sel yang dipilih.

        Returns:
            Baris mutasi terkait, atau None bila indeks tidak valid.
        """
        if 0 <= index.row() < len(self._rows):
            return self._rows[index.row()]
        return None

    def totals(self) -> tuple[int, int, int]:
        """Menghitung total masuk, keluar, dan selisih baris aktif.

        Returns:
            Tuple berisi total kas masuk, total kas keluar, dan selisihnya.
        """
        total_in = sum(row["amount_in"] for row in self._rows)
        total_out = sum(row["amount_out"] for row in self._rows)
        return total_in, total_out, total_in - total_out


class CategorySummaryTableModel(QAbstractTableModel):
    """Model tabel rekap kategori arus kas per arah transaksi."""

    HEADERS: tuple[str, ...] = (
        "Kategori",
        "Arah",
        "Aktivitas",
        "Transaksi",
        "Total",
        "Porsi",
    )

    def __init__(self, parent: QObject | None = None) -> None:
        """Menginisialisasi model tabel rekap kategori.

        Args:
            parent: Objek induk opsional.
        """
        super().__init__(parent)
        self._items: list[CategorySummaryData] = []

    @override
    def rowCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah baris rekap kategori.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah baris rekap kategori.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self._items)

    @override
    def columnCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah kolom tabel rekap kategori.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah kolom tabel rekap kategori.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self.HEADERS)

    @override
    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan data tampilan rekap kategori.

        Args:
            index: Indeks sel yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Nilai sesuai peran, atau None bila tidak relevan.
        """
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        item = self._items[index.row()]
        column = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            if column == 0:
                return item["category_name"]
            if column == 1:
                return _label_for_direction(item["direction"])
            if column == 2:
                return _label_for_activity(item["activity_type"])
            if column == 3:
                return format_ribuan(item["transaction_count"])
            if column == 4:
                return format_rupiah(item["total_amount"])
            return f"{item['percentage']:.1f}%"
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if column >= 3:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.UserRole:
            return item
        return None

    @override
    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan teks judul kolom rekap kategori.

        Args:
            section: Indeks kolom atau baris yang diminta.
            orientation: Orientasi header yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Teks judul kolom, atau None untuk header vertikal.
        """
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
            and 0 <= section < len(self.HEADERS)
        ):
            return self.HEADERS[section]
        return None

    def set_items(self, items: list[CategorySummaryData]) -> None:
        """Mengganti seluruh baris rekap kategori.

        Args:
            items: Daftar ringkasan kategori terbaru.
        """
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()


class PaymentMethodSummaryTableModel(QAbstractTableModel):
    """Model tabel rekap arus kas per metode pembayaran."""

    HEADERS: tuple[str, ...] = (
        "Metode",
        "Total Masuk",
        "Total Keluar",
        "Selisih",
    )

    def __init__(self, parent: QObject | None = None) -> None:
        """Menginisialisasi model tabel rekap metode pembayaran.

        Args:
            parent: Objek induk opsional.
        """
        super().__init__(parent)
        self._items: list[PaymentMethodSummaryData] = []

    @override
    def rowCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah baris rekap metode pembayaran.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah baris rekap metode pembayaran.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self._items)

    @override
    def columnCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah kolom tabel rekap metode pembayaran.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah kolom tabel rekap metode pembayaran.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self.HEADERS)

    @override
    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan data tampilan rekap metode pembayaran.

        Args:
            index: Indeks sel yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Nilai sesuai peran, atau None bila tidak relevan.
        """
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        item = self._items[index.row()]
        column = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            if column == 0:
                return item["payment_method"]
            if column == 1:
                return format_rupiah(item["total_in"])
            if column == 2:
                return format_rupiah(item["total_out"])
            return format_rupiah(item["net_amount"], show_sign=True)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if column >= 1:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.ForegroundRole and column == 3:
            return QColor(C_IN if item["net_amount"] >= 0 else C_OUT)
        if role == Qt.ItemDataRole.UserRole:
            return item
        return None

    @override
    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan teks judul kolom rekap metode pembayaran.

        Args:
            section: Indeks kolom atau baris yang diminta.
            orientation: Orientasi header yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Teks judul kolom, atau None untuk header vertikal.
        """
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
            and 0 <= section < len(self.HEADERS)
        ):
            return self.HEADERS[section]
        return None

    def set_items(self, items: list[PaymentMethodSummaryData]) -> None:
        """Mengganti seluruh baris rekap metode pembayaran.

        Args:
            items: Daftar ringkasan metode pembayaran terbaru.
        """
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()


class PaymentMismatchTableModel(QAbstractTableModel):
    """Model tabel audit selisih antara nominal dibayar dan rinciannya."""

    HEADERS: tuple[str, ...] = (
        "Sumber",
        "Invoice",
        "Dibayar",
        "Tercatat",
        "Selisih",
    )

    def __init__(self, parent: QObject | None = None) -> None:
        """Menginisialisasi model tabel audit selisih pembayaran.

        Args:
            parent: Objek induk opsional.
        """
        super().__init__(parent)
        self._items: list[PaymentMismatchRowData] = []

    @override
    def rowCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah baris temuan selisih.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah baris temuan selisih.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self._items)

    @override
    def columnCount(
        self,
        parent: QModelIndex | QPersistentModelIndex | None = None,
    ) -> int:
        """Menghitung jumlah kolom tabel audit selisih.

        Args:
            parent: Indeks induk yang diminta Qt.

        Returns:
            Jumlah kolom tabel audit selisih.
        """
        if parent is not None and parent.isValid():
            return 0
        return len(self.HEADERS)

    @override
    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan data tampilan temuan selisih pembayaran.

        Args:
            index: Indeks sel yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Nilai sesuai peran, atau None bila tidak relevan.
        """
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        item = self._items[index.row()]
        column = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            if column == 0:
                return _label_for_source(item["source_type"])
            if column == 1:
                return item["invoice_number"] or "-"
            if column == 2:
                return format_rupiah(item["amount_paid"])
            if column == 3:
                return format_rupiah(item["recorded_payments"])
            return format_rupiah(item["difference"], show_sign=True)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if column >= 2:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.ForegroundRole and column == 4:
            return QColor(C_AUDIT)
        if role == Qt.ItemDataRole.UserRole:
            return item
        return None

    @override
    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object:
        """Menyediakan teks judul kolom tabel audit selisih.

        Args:
            section: Indeks kolom atau baris yang diminta.
            orientation: Orientasi header yang diminta Qt.
            role: Peran data Qt yang diminta.

        Returns:
            Teks judul kolom, atau None untuk header vertikal.
        """
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
            and 0 <= section < len(self.HEADERS)
        ):
            return self.HEADERS[section]
        return None

    def set_items(self, items: list[PaymentMismatchRowData]) -> None:
        """Mengganti seluruh baris temuan selisih pembayaran.

        Args:
            items: Daftar temuan selisih terbaru.
        """
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()


class CashFlowItemDelegate(QStyledItemDelegate):
    """Delegate tabel mutasi dengan badge status dan pewarnaan nominal."""

    def __init__(self, parent: QObject | None = None) -> None:
        """Menginisialisasi delegate beserta font yang dipakai.

        Args:
            parent: Objek induk opsional.
        """
        super().__init__(parent)
        base_font = QFont()
        base_font.setPointSize(8)
        self._font = base_font
        self._bold_font = QFont(base_font)
        self._bold_font.setWeight(QFont.Weight.DemiBold)

    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        """Menggambar sel tabel dengan badge dan warna nominal khusus.

        Args:
            painter: Instance QPainter aktif.
            option: Opsi gaya sel dari Qt.
            index: Indeks sel yang akan digambar.
        """
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        state = cast(QStyle.StateFlag, option.state)
        if state & QStyle.StateFlag.State_Selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(_color_with_alpha(C_IN_ALT, 24)))
            painter.drawRoundedRect(
                QRectF(cast(QRect, option.rect)).adjusted(1.0, 1.0, -1.0, -1.0),
                6.0,
                6.0,
            )
        payload = index.data(Qt.ItemDataRole.UserRole)
        row = cast(CashFlowRowData, payload) if isinstance(payload, dict) else None
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        rect = QRectF(cast(QRect, option.rect)).adjusted(8.0, 2.0, -8.0, -2.0)
        column = index.column()
        if row is not None and column in (1, 2, 6):
            self._paint_pill(painter, rect, column, row)
        elif column in (8, 9):
            color = C_MUTED if text == "-" else (C_IN if column == 8 else C_OUT)
            self._paint_text(
                painter,
                rect,
                text,
                color,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                self._bold_font,
            )
        elif column in (3, 10):
            self._paint_text(
                painter,
                rect,
                text,
                C_MUTED,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                self._font,
            )
        else:
            self._paint_text(
                painter,
                rect,
                text,
                C_TEXT,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                self._font,
            )
        painter.restore()

    def _paint_text(
        self,
        painter: QPainter,
        rect: QRectF,
        text: str,
        color: str,
        alignment: Qt.AlignmentFlag,
        font: QFont,
    ) -> None:
        """Menggambar teks sel dengan pemotongan elipsis bila perlu.

        Args:
            painter: Instance QPainter aktif.
            rect: Area gambar teks.
            text: Teks yang akan digambar.
            color: Kode warna teks.
            alignment: Perataan teks pada area.
            font: Font yang digunakan untuk teks.
        """
        painter.setFont(font)
        painter.setPen(QColor(color))
        metrics = QFontMetrics(font)
        elided = metrics.elidedText(
            text,
            Qt.TextElideMode.ElideRight,
            max(int(rect.width()), 0),
        )
        painter.drawText(rect, alignment, elided)

    def _pill_style(
        self,
        column: int,
        row: CashFlowRowData,
    ) -> tuple[str, str]:
        """Menentukan label dan warna badge untuk kolom status tertentu.

        Args:
            column: Indeks kolom badge.
            row: Baris mutasi arus kas sumber.

        Returns:
            Tuple berisi label badge dan kode warnanya.
        """
        if column == 1:
            if row["direction"] == DIRECTION_IN:
                return _label_for_direction(DIRECTION_IN), C_IN
            return _label_for_direction(DIRECTION_OUT), C_OUT
        if column == 2:
            colors = {
                SOURCE_SALE: C_IN_ALT,
                SOURCE_PURCHASE: C_OUT_ALT,
                SOURCE_MANUAL: C_OPERATIONAL,
            }
            return (
                _label_for_source(row["source_type"]),
                colors.get(row["source_type"], C_MUTED),
            )
        if row["activity_type"] == ACTIVITY_OPERATIONAL:
            return _label_for_activity(ACTIVITY_OPERATIONAL), C_OPERATIONAL
        return _label_for_activity(ACTIVITY_NON_OPERATIONAL), C_MUTED

    def _paint_pill(
        self,
        painter: QPainter,
        rect: QRectF,
        column: int,
        row: CashFlowRowData,
    ) -> None:
        """Menggambar badge berwarna pada sel status.

        Args:
            painter: Instance QPainter aktif.
            rect: Area sel yang tersedia.
            column: Indeks kolom badge.
            row: Baris mutasi arus kas sumber.
        """
        label, color_hex = self._pill_style(column, row)
        metrics = QFontMetrics(self._bold_font)
        width = min(
            float(metrics.horizontalAdvance(label)) + 18.0,
            rect.width(),
        )
        pill_rect = QRectF(
            rect.left(),
            rect.center().y() - 9.0,
            max(width, 18.0),
            18.0,
        )
        painter.setPen(QPen(_color_with_alpha(color_hex, 160), 1.0))
        painter.setBrush(QBrush(_color_with_alpha(color_hex, 38)))
        painter.drawRoundedRect(pill_rect, 9.0, 9.0)
        painter.setFont(self._bold_font)
        painter.setPen(QColor(color_hex))
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, label)


class _TableCellTooltipController(QObject):
    """Menampilkan tooltip kustom saat kursor berhenti di atas sel tabel."""

    def __init__(
        self,
        view: QTableView,
        accent_color: str,
    ) -> None:
        """Menginisialisasi pengendali tooltip untuk sel tabel.

        Args:
            view: Tabel yang sel-selnya akan diberi tooltip kustom.
            accent_color: Kode warna aksen pada badan tooltip.
        """
        super().__init__(view)
        self._view = view
        self._pending_index = QPersistentModelIndex()
        self._tooltip = CustomTooltip(
            "",
            TooltipPosition.RIGHT,
            TooltipStyle(accent_color=accent_color, max_width=420),
        )
        self._delay_timer = QTimer(self)
        self._delay_timer.setSingleShot(True)
        self._delay_timer.setInterval(220)
        self._delay_timer.timeout.connect(self._show_tooltip)
        viewport = view.viewport()
        viewport.setMouseTracking(True)
        viewport.installEventFilter(self)
        view.destroyed.connect(self._on_view_destroyed)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Memantau pergerakan kursor dan visibilitas pada viewport tabel.

        Args:
            watched: Objek Qt yang sedang dipantau.
            event: Event Qt yang sedang diproses.

        Returns:
            True untuk menekan tooltip bawaan Qt, selain itu hasil kelas induk.
        """
        if watched is self._view.viewport():
            event_type = event.type()
            if event_type == QEvent.Type.ToolTip:
                return True
            if event_type == QEvent.Type.MouseMove:
                mouse_event = cast(QMouseEvent, event)
                position = mouse_event.position().toPoint()
                self._schedule(self._view.indexAt(position))
                return False
            if event_type in (
                QEvent.Type.Leave,
                QEvent.Type.Wheel,
                QEvent.Type.Hide,
                QEvent.Type.MouseButtonPress,
            ):
                self._cancel()
        return super().eventFilter(watched, event)

    def _schedule(self, index: QModelIndex) -> None:
        """Menjadwalkan tooltip untuk sel yang sedang disorot.

        Args:
            index: Indeks sel di bawah kursor.
        """
        persistent = (
            QPersistentModelIndex(index) if index.isValid() else QPersistentModelIndex()
        )
        if persistent == self._pending_index:
            return
        self._pending_index = persistent
        self._delay_timer.stop()
        self._tooltip.hide_animated()
        if persistent.isValid():
            self._delay_timer.start()

    def _show_tooltip(self) -> None:
        """Menampilkan tooltip kustom untuk sel yang sedang disorot."""
        index = self._pending_index
        if not index.isValid():
            return
        viewport = self._view.viewport()
        if not viewport.underMouse():
            return
        text = index.data(CUSTOM_TOOLTIP_ROLE)
        if not isinstance(text, str) or not text.strip():
            return
        cell_rect = self._view.visualRect(index)
        if cell_rect.isEmpty() or not viewport.rect().contains(cell_rect.center()):
            return
        self._tooltip.set_text(text)
        global_rect = QRect(viewport.mapToGlobal(cell_rect.topLeft()), cell_rect.size())
        self._tooltip.show_for_rect(global_rect, self._view.screen())

    def _cancel(self) -> None:
        """Menyembunyikan tooltip dan membatalkan jadwal tampil."""
        self._delay_timer.stop()
        self._pending_index = QPersistentModelIndex()
        self._tooltip.hide_animated()

    def _on_view_destroyed(self) -> None:
        """Membersihkan timer dan widget tooltip saat tabel dihancurkan."""
        self._delay_timer.stop()
        with contextlib.suppress(RuntimeError):
            self._tooltip.deleteLater()


TABLE_QSS = (
    "QTableView { background-color: #181825; color: #CDD6F4; "
    "alternate-background-color: #1B1B2B; border: 1px solid #2A2A3C; "
    "border-radius: 10px; gridline-color: transparent; "
    f"selection-background-color: {_rgba_css(C_IN_ALT, 0.16)}; "
    "selection-color: #F8FAFC; outline: none; }"
    "QTableView::item { padding: 4px; border: none; }"
    "QHeaderView::section { background-color: #1E1E2E; color: #94A3B8; "
    "border: none; border-bottom: 1px solid #313244; padding: 8px 6px; "
    "font-size: 9px; font-weight: 700; }"
    "QTableView QTableCornerButton::section { background-color: #1E1E2E; "
    "border: none; }"
)


class LaporanKeuanganPage(QWidget):
    """Halaman laporan keuangan murni frontend tanpa akses basis data.

    Signals:
        filter_changed: Dipancarkan saat filter halaman berubah.
        refresh_requested: Dipancarkan saat data perlu dimuat ulang.
        export_requested: Dipancarkan saat ekspor diminta, membawa format.
        granularity_changed: Dipancarkan saat granularitas tren berubah.
        row_detail_requested: Dipancarkan saat baris mutasi dibuka.
        audit_tab_requested: Dipancarkan saat badge audit ditekan.
    """

    filter_changed = Signal(object)
    refresh_requested = Signal()
    export_requested = Signal(str)
    granularity_changed = Signal(str)
    row_detail_requested = Signal(object)
    audit_tab_requested = Signal()

    _laporan_keuangan_helper: LaporanKeuanganHelper

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi halaman laporan keuangan lengkap.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("LaporanKeuanganPage")
        self.setStyleSheet("QWidget#LaporanKeuanganPage { background-color: #11111B; }")
        self._tooltips: list[TooltipController] = []
        self._build_ui()
        self._connect_signals()
        self.set_empty_state()

    def _build_ui(self) -> None:
        """Menyusun header, kartu KPI, serta halaman grafik dan tabel."""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
        )
        content = QWidget(scroll)
        content.setMinimumWidth(1024)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 18, 20, 0)
        content_layout.setSpacing(14)
        self.header = FinanceFilterHeaderWidget(content)
        self.summary_cards = FinanceSummaryCardsWidget(content)
        self.main_stack = QStackedWidget(content)
        self.chart_page = QWidget(self.main_stack)
        chart_page_layout = QVBoxLayout(self.chart_page)
        chart_page_layout.setContentsMargins(0, 0, 0, 0)
        chart_page_layout.setSpacing(0)
        chart_row = QHBoxLayout()
        chart_row.setContentsMargins(0, 0, 0, 0)
        chart_row.setSpacing(12)
        self.trend_chart = CashFlowTrendChartWidget(self.chart_page)
        self.trend_chart.setMinimumWidth(560)
        self.category_chart = CategoryBreakdownChartWidget(self.chart_page)
        self.category_chart.setMinimumWidth(400)
        chart_row.addWidget(self.trend_chart, 3)
        chart_row.addWidget(self.category_chart, 2)
        chart_page_layout.addLayout(chart_row)
        chart_page_layout.addStretch(1)
        self.table_page = QWidget(self.main_stack)
        table_page_layout = QVBoxLayout(self.table_page)
        table_page_layout.setContentsMargins(0, 0, 0, 0)
        table_page_layout.setSpacing(14)
        self.stack = QStackedWidget(self.table_page)
        self.stack.setMinimumHeight(350)
        self.stack.addWidget(self._build_flow_tab())
        self.stack.addWidget(self._build_summary_tab())
        self.stack.addWidget(self._build_audit_tab())
        table_page_layout.addLayout(self._build_tab_bar())
        table_page_layout.addWidget(self.stack, 1)
        self.main_stack.addWidget(self.chart_page)
        self.main_stack.addWidget(self.table_page)
        page_navigation = QHBoxLayout()
        page_navigation.setContentsMargins(0, 0, 0, 0)
        page_navigation.setSpacing(8)
        self.page_switch_button = _create_chip_button(
            "Lihat Tabel",
            C_IN_ALT,
            content,
        )
        self.page_switch_button.setMinimumHeight(32)
        self._page_switch_tooltip: TooltipController = attach_tooltip(
            self.page_switch_button,
            "Buka laporan dalam bentuk tabel",
            TooltipPosition.BOTTOM,
        )
        self._tooltips.append(self._page_switch_tooltip)
        page_navigation.addStretch(1)
        page_navigation.addWidget(self.page_switch_button)
        content_layout.addWidget(self.header)
        content_layout.addWidget(self.summary_cards)
        content_layout.addLayout(page_navigation)
        content_layout.addWidget(self.main_stack, 1)
        content_layout.addStretch(1)
        scroll.setWidget(content)
        root.addWidget(scroll)
        self._content = content
        self._scroll = scroll

    def _toggle_main_page(self) -> None:
        """Berpindah antara halaman grafik dan halaman tabel."""
        target_index = 1 if self.main_stack.currentIndex() == 0 else 0
        self.main_stack.setCurrentIndex(target_index)

    def _on_main_page_changed(self, index: int) -> None:
        """Menyesuaikan tombol navigasi dengan halaman utama yang aktif.

        Args:
            index: Indeks halaman utama yang baru ditampilkan.
        """
        is_table_page = index == 1
        button_text = "Lihat Grafik" if is_table_page else "Lihat Tabel"
        tooltip_text = (
            "Kembali ke laporan dalam bentuk grafik"
            if is_table_page
            else "Buka laporan dalam bentuk tabel"
        )
        self.page_switch_button.setText(button_text)
        self._page_switch_tooltip.set_text(tooltip_text)
        self.page_switch_button.setChecked(is_table_page)

    def _create_section_card(
        self,
        title: str,
        subtitle: str,
    ) -> tuple[QFrame, QVBoxLayout]:
        """Membuat kartu panel berjudul untuk area tabel.

        Args:
            title: Judul panel yang ditampilkan.
            subtitle: Deskripsi singkat di bawah judul.

        Returns:
            Tuple berisi kartu panel dan layout isi vertikalnya.
        """
        card = QFrame(self)
        card.setObjectName("FinancePanelCard")
        card.setStyleSheet(
            "QFrame#FinancePanelCard { background-color: #181825; "
            "border: 1px solid #2A2A3C; border-radius: 14px; }"
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(6)
        title_label = QLabel(title, card)
        title_font = QFont()
        title_font.setPointSize(10)
        title_font.setWeight(QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet(
            "color: #F8FAFC; background: transparent; border: none;"
        )
        subtitle_label = QLabel(subtitle, card)
        subtitle_font = QFont()
        subtitle_font.setPointSize(8)
        subtitle_label.setFont(subtitle_font)
        subtitle_label.setStyleSheet(
            "color: #64748B; background: transparent; border: none;"
        )
        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)
        return card, layout

    def _create_table_view(self) -> QTableView:
        """Membuat tabel gelap terstandar untuk seluruh tab detail.

        Returns:
            Instance QTableView yang sudah dikonfigurasi.
        """
        view = QTableView(self)
        view.setStyleSheet(TABLE_QSS)
        view.setAlternatingRowColors(True)
        view.setShowGrid(False)
        view.setWordWrap(False)
        view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.verticalHeader().setVisible(False)
        view.verticalHeader().setDefaultSectionSize(38)
        horizontal = view.horizontalHeader()
        horizontal.setHighlightSections(False)
        horizontal.setStretchLastSection(True)
        horizontal.setMinimumSectionSize(60)
        horizontal.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        view.setFrameShape(QFrame.Shape.NoFrame)
        view.setMinimumHeight(260)
        return view

    def _build_flow_tab(self) -> QWidget:
        """Membangun tab mutasi arus kas beserta footer totalnya.

        Returns:
            Widget tab mutasi arus kas.
        """
        widget = QWidget(self)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        card, body = self._create_section_card(
            "Mutasi Arus Kas",
            "Klik dua kali baris untuk membuka detail transaksi",
        )
        self.flow_model = CashFlowTableModel(self)
        self.flow_table = self._create_table_view()
        self.flow_table.setModel(self.flow_model)
        self.flow_table.setItemDelegate(CashFlowItemDelegate(self))
        self._flow_table_tooltip: _TableCellTooltipController = (
            _TableCellTooltipController(self.flow_table, C_IN_ALT)
        )
        header = self.flow_table.horizontalHeader()
        widths: tuple[int, ...] = (
            128,
            86,
            100,
            128,
            128,
            128,
            116,
            108,
            118,
            118,
            180,
        )
        for index, width in enumerate(widths):
            header.resizeSection(index, width)
        body.addWidget(self.flow_table, 1)
        footer = QHBoxLayout()
        footer.setContentsMargins(4, 2, 4, 0)
        footer.setSpacing(18)
        self.flow_rows_label = QLabel("0 baris", card)
        self.flow_rows_label.setStyleSheet(
            "color: #94A3B8; background: transparent; border: none; font-size: 10px;"
        )
        self.flow_in_label = QLabel("Masuk Rp 0", card)
        self.flow_in_label.setStyleSheet(
            "color: #10B981; background: transparent; border: none; "
            "font-size: 10px; font-weight: 700;"
        )
        self.flow_out_label = QLabel("Keluar Rp 0", card)
        self.flow_out_label.setStyleSheet(
            "color: #F43F5E; background: transparent; border: none; "
            "font-size: 10px; font-weight: 700;"
        )
        self.flow_net_label = QLabel("Selisih Rp 0", card)
        self.flow_net_label.setStyleSheet(
            "color: #22D3EE; background: transparent; border: none; "
            "font-size: 10px; font-weight: 700;"
        )
        footer.addWidget(self.flow_rows_label)
        footer.addStretch(1)
        footer.addWidget(self.flow_in_label)
        footer.addWidget(self.flow_out_label)
        footer.addWidget(self.flow_net_label)
        body.addLayout(footer)
        layout.addWidget(card, 1)
        return widget

    def _build_summary_tab(self) -> QWidget:
        """Membangun tab rekap kategori dan metode pembayaran.

        Returns:
            Widget tab rekap kategori dan metode pembayaran.
        """
        widget = QWidget(self)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        category_card, category_body = self._create_section_card(
            "Rekap Kategori",
            "Total nominal dan porsi tiap kategori arus kas",
        )
        self.category_model = CategorySummaryTableModel(self)
        self.category_table = self._create_table_view()
        self.category_table.setModel(self.category_model)
        category_header = self.category_table.horizontalHeader()
        for index, width in enumerate((170, 86, 130, 90, 130, 76)):
            category_header.resizeSection(index, width)
        category_body.addWidget(self.category_table, 1)
        payment_card, payment_body = self._create_section_card(
            "Rekap Metode Pembayaran",
            "Komposisi kas masuk dan keluar per metode",
        )
        self.payment_model = PaymentMethodSummaryTableModel(self)
        self.payment_table = self._create_table_view()
        self.payment_table.setModel(self.payment_model)
        payment_header = self.payment_table.horizontalHeader()
        for index, width in enumerate((130, 114, 114, 114)):
            payment_header.resizeSection(index, width)
        payment_body.addWidget(self.payment_table, 1)
        layout.addWidget(category_card, 3)
        layout.addWidget(payment_card, 2)
        return widget

    def _build_audit_tab(self) -> QWidget:
        """Membangun tab audit selisih pembayaran dan panel bersihnya.

        Returns:
            Widget tab audit selisih pembayaran.
        """
        widget = QWidget(self)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        card, body = self._create_section_card(
            "Audit Pembayaran",
            "Perbandingan nominal dibayar pada header dan rincian",
        )
        self.audit_stack = QStackedWidget(card)
        self.mismatch_model = PaymentMismatchTableModel(self)
        self.mismatch_table = self._create_table_view()
        self.mismatch_table.setModel(self.mismatch_model)
        audit_header = self.mismatch_table.horizontalHeader()
        for index, width in enumerate((110, 180, 150, 150, 150)):
            audit_header.resizeSection(index, width)
        clean_panel = QWidget(card)
        clean_layout = QVBoxLayout(clean_panel)
        clean_layout.setContentsMargins(24, 24, 24, 24)
        clean_layout.setSpacing(10)
        icon_label = QLabel(clean_panel)
        icon_label.setFixedSize(66, 66)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setPixmap(
            render_svg_pixmap(
                SVG_CHECK.replace("{color}", C_AUDIT_OK),
                size=38,
            )
        )
        icon_label.setStyleSheet(
            f"background-color: {_rgba_css(C_AUDIT_OK, 0.12)}; "
            f"border: 1px solid {_rgba_css(C_AUDIT_OK, 0.45)}; "
            "border-radius: 20px;"
        )
        clean_title = QLabel("Tidak ada selisih pembayaran", clean_panel)
        title_font = QFont()
        title_font.setPointSize(11)
        title_font.setWeight(QFont.Weight.Bold)
        clean_title.setFont(title_font)
        clean_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        clean_title.setStyleSheet(
            "color: #6EE7B7; background: transparent; border: none;"
        )
        clean_text = QLabel(
            "Seluruh nominal header transaksi konsisten dengan rincian "
            "pembayaran yang tercatat.",
            clean_panel,
        )
        clean_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        clean_text.setWordWrap(True)
        clean_text.setStyleSheet(
            "color: #94A3B8; background: transparent; border: none; font-size: 10px;"
        )
        clean_layout.addStretch(1)
        clean_layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignHCenter)
        clean_layout.addWidget(clean_title)
        clean_layout.addWidget(clean_text)
        clean_layout.addStretch(1)
        self.audit_stack.addWidget(self.mismatch_table)
        self.audit_stack.addWidget(clean_panel)
        self.audit_stack.setCurrentIndex(1)
        body.addWidget(self.audit_stack, 1)
        layout.addWidget(card, 1)
        return widget

    def _build_tab_bar(self) -> QHBoxLayout:
        """Membangun deretan tombol pemilih tab detail.

        Returns:
            Layout horizontal tombol tab.
        """
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(8)
        self._tab_group = QButtonGroup(self)
        self._tab_group.setExclusive(True)
        self._tab_buttons: list[QPushButton] = []
        definitions: tuple[tuple[str, str, str], ...] = (
            ("Arus Kas", C_IN_ALT, "Tabel mutasi arus kas"),
            (
                "Rekap Kategori & Metode",
                C_OPERATIONAL,
                "Rekap kategori dan metode pembayaran",
            ),
            ("Audit Pembayaran", C_AUDIT, "Temuan selisih pembayaran"),
        )
        for index, definition in enumerate(definitions):
            label, accent, tooltip_text = definition
            button = _create_chip_button(label, accent, self)
            button.setMinimumHeight(32)
            self._tab_group.addButton(button)
            button.clicked.connect(
                lambda checked=False, target=index: self._set_tab_index(target)
            )
            self._tab_buttons.append(button)
            self._tooltips.append(
                attach_tooltip(
                    button,
                    tooltip_text,
                    TooltipPosition.BOTTOM,
                )
            )
            bar.addWidget(button)
        bar.addStretch(1)
        self._tab_buttons[0].setChecked(True)
        return bar

    def _connect_signals(self) -> None:
        """Meneruskan sinyal seluruh komponen anak ke sinyal halaman."""
        self.header.filter_changed.connect(self.filter_changed.emit)
        self.header.refresh_requested.connect(self.refresh_requested.emit)
        self.header.export_requested.connect(self.export_requested.emit)
        self.header.audit_badge_clicked.connect(self._on_audit_badge_clicked)
        self.trend_chart.granularity_changed.connect(self._on_granularity_changed)
        self.flow_table.doubleClicked.connect(self._on_row_double_clicked)
        self.page_switch_button.clicked.connect(self._toggle_main_page)
        self.main_stack.currentChanged.connect(self._on_main_page_changed)

    def _on_audit_badge_clicked(self) -> None:
        """Membuka tab audit lalu memancarkan sinyal permintaan audit."""
        self.switch_to_audit_tab()
        self.audit_tab_requested.emit()

    def _on_granularity_changed(self, value: str) -> None:
        """Menyinkronkan header dan meneruskan perubahan granularitas.

        Args:
            value: Nilai granularitas DAILY atau MONTHLY.
        """
        self.header.set_granularity(value)
        self.granularity_changed.emit(value)

    def _on_row_double_clicked(self, index: QModelIndex) -> None:
        """Meneruskan baris mutasi yang dibuka pengguna ke helper.

        Args:
            index: Indeks sel yang diklik dua kali.
        """
        row = self.flow_model.get_row(index)
        if row is not None:
            self.row_detail_requested.emit(row)

    def _set_tab_index(self, index: int) -> None:
        """Mengaktifkan tab detail pada indeks tertentu.

        Args:
            index: Indeks tab yang akan ditampilkan.
        """
        if not 0 <= index < len(self._tab_buttons):
            return
        self._tab_buttons[index].setChecked(True)
        self.stack.setCurrentIndex(index)

    def _update_flow_footer(self) -> None:
        """Menghitung ulang footer total dari baris mutasi yang tampil."""
        total_in, total_out, net_amount = self.flow_model.totals()
        count = self.flow_model.rowCount()
        self.flow_rows_label.setText(f"{count} baris")
        self.flow_in_label.setText(f"Masuk {format_rupiah(total_in)}")
        self.flow_out_label.setText(f"Keluar {format_rupiah(total_out)}")
        self.flow_net_label.setText(
            f"Selisih {format_rupiah(net_amount, show_sign=True)}"
        )
        net_color = C_IN if net_amount >= 0 else C_OUT
        self.flow_net_label.setStyleSheet(
            f"color: {net_color}; background: transparent; border: none; "
            "font-size: 10px; font-weight: 700;"
        )

    def set_summary_data(self, data: FinanceSummaryData) -> None:
        """Memperbarui kartu KPI dan badge audit dari ringkasan keuangan.

        Args:
            data: Ringkasan keuangan terbaru.
        """
        self.summary_cards.set_summary_data(data)
        self.header.set_mismatch_count(data.mismatch_count)

    def set_trend_data(self, points: list[CashFlowTrendPoint]) -> None:
        """Memperbarui grafik tren arus kas.

        Args:
            points: Daftar titik deret waktu terbaru.
        """
        self.trend_chart.set_trend_data(points)

    def set_category_data(self, items: list[CategorySummaryData]) -> None:
        """Memperbarui tabel dan grafik rekap kategori.

        Args:
            items: Daftar ringkasan kategori terbaru.
        """
        self.category_model.set_items(items)
        self.category_chart.set_category_data(items)

    def set_payment_method_data(self, items: list[PaymentMethodSummaryData]) -> None:
        """Memperbarui tabel, grafik, dan filter metode pembayaran.

        Args:
            items: Daftar ringkasan metode pembayaran terbaru.
        """
        self.payment_model.set_items(items)
        self.category_chart.set_payment_data(items)
        self.header.set_payment_methods([item["payment_method"] for item in items])

    def set_cash_flow_rows(self, rows: list[CashFlowRowData]) -> None:
        """Memperbarui tabel mutasi arus kas dan footer totalnya.

        Args:
            rows: Daftar baris mutasi terbaru.
        """
        self.flow_model.set_rows(rows)
        self._update_flow_footer()

    def set_mismatch_data(self, items: list[PaymentMismatchRowData]) -> None:
        """Memperbarui tabel audit dan status bersih halaman.

        Args:
            items: Daftar temuan selisih pembayaran terbaru.
        """
        self.mismatch_model.set_items(items)
        self.header.set_mismatch_count(len(items))
        self.audit_stack.setCurrentIndex(1 if not items else 0)

    def set_last_updated(self, text: str) -> None:
        """Menampilkan waktu pembaruan data terakhir pada header.

        Args:
            text: Teks waktu pembaruan yang sudah diformat.
        """
        self.header.set_last_updated(text)

    def request_initial_data(self) -> None:
        """Meminta helper memuat data awal melalui sinyal refresh."""
        self.refresh_requested.emit()

    def get_filter_state(self) -> FinanceFilterState:
        """Mengambil state filter halaman yang sedang aktif.

        Returns:
            FinanceFilterState terbaru dari header.
        """
        return self.header.get_filter_state()

    def set_empty_state(self) -> None:
        """Mengosongkan seluruh tampilan data pada halaman."""
        self.summary_cards.reset_display()
        self.trend_chart.set_trend_data([])
        self.category_model.set_items([])
        self.category_chart.set_category_data([])
        self.payment_model.set_items([])
        self.category_chart.set_payment_data([])
        self.flow_model.set_rows([])
        self._update_flow_footer()
        self.mismatch_model.set_items([])
        self.header.set_mismatch_count(0)
        self.header.set_last_updated("")
        self.audit_stack.setCurrentIndex(1)

    def set_busy(self, is_busy: bool) -> None:
        """Mengatur status sibuk pada kontrol header halaman.

        Args:
            is_busy: Status sibuk yang akan diterapkan.
        """
        self.header.set_busy(is_busy)

    def switch_to_audit_tab(self) -> None:
        """Membuka halaman tabel pada tab audit tanpa memancarkan sinyal."""
        self.main_stack.setCurrentIndex(1)
        self._set_tab_index(2)


class LaporanKeuanganWindow(FramelessMainWindow):
    """Jendela frameless mandiri yang membungkus LaporanKeuanganPage."""

    def __init__(
        self,
        icon_config: TitleBarIconConfig | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi jendela laporan keuangan dan halaman di dalamnya.

        Args:
            icon_config: Konfigurasi ikon title bar opsional.
            parent: Widget induk opsional.
        """
        config = (
            icon_config
            if icon_config is not None
            else TitleBarIconConfig.from_dict(ICON_PATHS)
        )
        super().__init__(
            icon_config=config,
            page_title="Laporan Keuangan",
            parent=parent,
        )
        self.resize(1360, 880)
        self.setMinimumSize(1024, 720)
        self.page = LaporanKeuanganPage(self)
        self.set_content_widget(self.page)
