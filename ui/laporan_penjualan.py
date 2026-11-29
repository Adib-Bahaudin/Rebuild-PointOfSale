"""Modul halaman antarmuka Laporan Penjualan dan Aliran FIFO berbasis PySide6.

Menyediakan komponen UI modular bertema gelap modern dengan aksen neon, gradien,
ikon SVG vektor, widget filter kustom, serta grafik interaktif berbasis QPainter
tanpa ketergantungan logika backend atau basis data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math
import sys

from PySide6.QtCore import QDate, QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QEnterEvent,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCalendarWidget,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ui.customwindowtitlebar import (
    FramelessMainWindow,
    ICON_PATHS,
    TitleBarIconConfig,
)
from util.helper.svg_helper import (
    build_svg_icon,
    paint_centered_svg,
    render_svg_pixmap,
)

SVG_REPORT_HEADER = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M3 3v18h18"/>'
    '<path d="m7 14 4-4 3 3 5-6"/>'
    '<circle cx="19" cy="7" r="1.5" fill="{color}"/>'
    "</svg>"
)

SVG_REVENUE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M12 2v20"/>'
    '<path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'
    "</svg>"
)

SVG_FIFO_LAYERS = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
    '<polyline points="2 12 12 17 22 12"/>'
    '<polyline points="2 17 12 22 22 17"/>'
    "</svg>"
)

SVG_GROSS_PROFIT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/>'
    '<polyline points="16 7 22 7 22 13"/>'
    "</svg>"
)

SVG_STOCK_CUBE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8'
    'a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/>'
    '<path d="m3.3 7 8.7 5 8.7-5"/>'
    '<path d="M12 22V12"/>'
    "</svg>"
)

SVG_LIVE_PULSE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
    '<circle cx="8" cy="8" r="6" fill="{color}" fill-opacity="0.28"/>'
    '<circle cx="8" cy="8" r="3" fill="{color}"/>'
    "</svg>"
)

SVG_TOP_TROPHY = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/>'
    '<path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/>'
    '<path d="M4 22h16"/>'
    '<path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/>'
    '<path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/>'
    '<path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>'
    "</svg>"
)

SVG_SERVICE_COMPARE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="3" y="10" width="4" height="11" rx="1"/>'
    '<rect x="10" y="6" width="4" height="15" rx="1"/>'
    '<rect x="17" y="3" width="4" height="18" rx="1"/>'
    "</svg>"
)

SVG_TREND_WAVE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M3 17c3-6 6-6 9 0s6 6 9 0"/>'
    '<path d="M3 11c3-5 6-5 9 0s6 5 9 0" stroke-opacity="0.55"/>'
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

SVG_PDF_DOC = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/>'
    '<polyline points="14 2 14 8 20 8"/>'
    '<line x1="8" y1="13" x2="16" y2="13"/>'
    '<line x1="8" y1="17" x2="13" y2="17"/>'
    "</svg>"
)

SVG_EXCEL_SHEET = (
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

SVG_EMPTY_CHART = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="1.6" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="3" y="3" width="18" height="18" rx="3"/>'
    '<path d="M7 15l3-3 3 2 4-5"/>'
    '<line x1="7" y1="18" x2="17" y2="18"/>'
    "</svg>"
)

BAR_NEON_PALETTE: tuple[tuple[str, str], ...] = (
    ("#06B6D4", "#3B82F6"),
    ("#A855F7", "#EC4899"),
    ("#10B981", "#00F5D4"),
    ("#F59E0B", "#F97316"),
    ("#38BDF8", "#6366F1"),
    ("#F43F5E", "#FB7185"),
)


@dataclass(frozen=True)
class SummaryReportData:
    """Menyimpan data ringkasan metrik keuangan dan nilai stok FIFO.

    Attributes:
        total_penjualan: Nominal total penjualan pada periode terpilih.
        hpp_fifo: Nominal Harga Pokok Penjualan berdasarkan metode FIFO.
        laba_kotor: Nominal laba kotor hasil pengurangan penjualan dan HPP.
        nilai_stok_realtime: Nilai total persediaan barang saat ini (FIFO).
    """

    total_penjualan: float
    hpp_fifo: float
    laba_kotor: float
    nilai_stok_realtime: float


@dataclass(frozen=True)
class TopItemData:
    """Menyimpan data satu item pada daftar produk paling laris.

    Attributes:
        nama_item: Nama produk atau barang yang terjual.
        total_omzet: Total nilai omzet dalam Rupiah untuk item terkait.
        total_qty: Jumlah kuantitas terjual pada periode terpilih.
        satuan_dasar: Satuan dasar item secara eksplisit, misalnya lbr atau pcs.
    """

    nama_item: str
    total_omzet: float
    total_qty: int | float
    satuan_dasar: str


@dataclass(frozen=True)
class ServiceComparisonData:
    """Menyimpan data perbandingan pendapatan jasa antarperiode (PoP).

    Attributes:
        nama_jasa: Nama kategori atau layanan jasa.
        pendapatan_periode_ini: Nominal pendapatan pada periode aktif.
        pendapatan_periode_lalu: Nominal pendapatan pada periode pembanding.
        persen_perubahan: Persentase pertumbuhan atau penurunan nilai pendapatan.
    """

    nama_jasa: str
    pendapatan_periode_ini: float
    pendapatan_periode_lalu: float
    persen_perubahan: float


@dataclass(frozen=True)
class TrendPointData:
    """Menyimpan satu titik data deret waktu untuk tren pendapatan dan laba kotor.

    Attributes:
        label_periode: Label sumbu X adaptif, misalnya tanggal atau nama bulan.
        pendapatan: Nominal pendapatan pada titik periode terkait.
        laba_kotor: Nominal laba kotor pada titik periode terkait.
    """

    label_periode: str
    pendapatan: float
    laba_kotor: float


def format_rupiah(amount: float) -> str:
    """Memformat angka numerik menjadi string mata uang Rupiah standar Indonesia.

    Args:
        amount: Nilai nominal uang yang akan diformat.

    Returns:
        String terformat dengan awalan Rp dan pemisah ribuan titik.
    """
    rounded = round(amount)
    sign = "-" if rounded < 0 else ""
    formatted_digits = f"{abs(rounded):,}".replace(",", ".")
    return f"{sign}Rp {formatted_digits}"


def format_compact_rupiah(amount: float) -> str:
    """Memformat angka nominal besar menjadi bentuk ringkas untuk sumbu grafik.

    Args:
        amount: Nilai nominal uang yang akan diringkas.

    Returns:
        String ringkas seperti Rp 1,5 jt atau Rp 500 rb.
    """
    abs_val = abs(amount)
    sign = "-" if amount < 0 else ""
    if abs_val >= 1_000_000_000:
        return f"{sign}Rp {abs_val / 1_000_000_000:.1f} M".replace(".", ",")
    if abs_val >= 1_000_000:
        value = abs_val / 1_000_000
        text = f"{value:.1f}".rstrip("0").rstrip(".")
        return f"{sign}Rp {text} jt".replace(".", ",")
    if abs_val >= 1_000:
        value = abs_val / 1_000
        text = f"{value:.0f}"
        return f"{sign}Rp {text} rb"
    return f"{sign}Rp {abs_val:.0f}"


def format_quantity(qty: int | float, unit: str) -> str:
    """Memformat jumlah kuantitas terjual beserta satuan dasarnya.

    Args:
        qty: Angka kuantitas terjual.
        unit: Satuan dasar barang, misalnya lbr, pcs, atau rim.

    Returns:
        String kuantitas terformat lengkap dengan satuannya.
    """
    if isinstance(qty, float) and not qty.is_integer():
        qty_text = f"{qty:,.1f}".replace(",", ".")
    else:
        qty_text = f"{int(round(qty)):,}".replace(",", ".")
    return f"{qty_text} {unit}"


def compute_nice_scale(max_value: float, tick_count: int = 4) -> tuple[float, list[float]]:
    """Menghitung batas atas dan daftar nilai garis bantu sumbu yang proporsional.

    Args:
        max_value: Nilai maksimum data yang akan ditampilkan pada grafik.
        tick_count: Jumlah pembagian interval sumbu yang diinginkan.

    Returns:
        Tuple berisi nilai maksimum sumbu dan daftar nilai tick dari 0 hingga puncak.
    """
    if max_value <= 0:
        return 100.0, [0.0, 25.0, 50.0, 75.0, 100.0]

    raw_step = max_value / tick_count
    magnitude = 10 ** math.floor(math.log10(raw_step))
    residual = raw_step / magnitude

    if residual <= 1.0:
        nice_factor = 1.0
    elif residual <= 2.0:
        nice_factor = 2.0
    elif residual <= 2.5:
        nice_factor = 2.5
    elif residual <= 5.0:
        nice_factor = 5.0
    else:
        nice_factor = 10.0

    step = nice_factor * magnitude
    nice_max = step * tick_count
    ticks = [step * idx for idx in range(tick_count + 1)]
    return nice_max, ticks


def _color_with_alpha(hex_color: str, alpha: int) -> QColor:
    """Membuat salinan QColor dari kode heksadesimal dengan tingkat transparansi tertentu.

    Args:
        hex_color: Kode warna heksadesimal seperti #38BDF8.
        alpha: Nilai alpha antara 0 hingga 255.

    Returns:
        Objek QColor baru dengan nilai alpha yang telah diterapkan.
    """
    color = QColor(hex_color)
    color.setAlpha(max(0, min(255, alpha)))
    return color


def _build_top_rounded_rect_path(rect: QRectF, radius: float) -> QPainterPath:
    """Membangun path persegi panjang dengan sudut membulat hanya di bagian atas.

    Args:
        rect: Persegi panjang target batang vertikal.
        radius: Radius kelengkungan sudut atas dalam piksel.

    Returns:
        Objek QPainterPath siap digambar oleh QPainter.
    """
    eff_r = min(radius, rect.width() / 2.0, rect.height())
    path = QPainterPath()
    if eff_r <= 0.5:
        path.addRect(rect)
        return path

    left = rect.left()
    top = rect.top()
    right = rect.right()
    bottom = rect.bottom()

    path.moveTo(left, bottom)
    path.lineTo(left, top + eff_r)
    path.quadTo(left, top, left + eff_r, top)
    path.lineTo(right - eff_r, top)
    path.quadTo(right, top, right, top + eff_r)
    path.lineTo(right, bottom)
    path.closeSubpath()
    return path


def _build_smooth_curve_path(
    coords: list[QPointF],
    y_min: float,
    y_max: float,
) -> QPainterPath:
    """Membangun kurva halus berbasis cubic Bezier yang aman dari overshoot batas sumbu.

    Args:
        coords: Daftar titik koordinat berurutan dari kiri ke kanan.
        y_min: Batas atas area plot (nilai Y minimum pada koordinat layar).
        y_max: Batas bawah area plot (nilai Y maksimum pada koordinat layar).

    Returns:
        Objek QPainterPath berisi lintasan kurva halus.
    """
    path = QPainterPath()
    if not coords:
        return path
    path.moveTo(coords[0])
    if len(coords) == 1:
        return path

    for idx in range(len(coords) - 1):
        p0 = coords[idx]
        p1 = coords[idx + 1]
        mid_x = (p0.x() + p1.x()) / 2.0
        c1_y = max(y_min, min(y_max, p0.y()))
        c2_y = max(y_min, min(y_max, p1.y()))
        path.cubicTo(QPointF(mid_x, c1_y), QPointF(mid_x, c2_y), p1)
    return path


def _draw_canvas_empty_state(
    painter: QPainter,
    rect: QRectF,
    message: str,
) -> None:
    """Menggambar ilustrasi SVG dan teks informatif saat data grafik kosong.

    Args:
        painter: Instance QPainter aktif.
        rect: Area kanvas yang tersedia.
        message: Pesan status kosong yang ditampilkan.
    """
    painter.save()
    center_y = rect.center().y()
    icon_rect = QRectF(rect.center().x() - 22.0, center_y - 38.0, 44.0, 44.0)

    badge_bg = QRadialGradient(icon_rect.center(), 26.0)
    badge_bg.setColorAt(0.0, _color_with_alpha("#38BDF8", 38))
    badge_bg.setColorAt(1.0, _color_with_alpha("#38BDF8", 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(badge_bg))
    painter.drawEllipse(icon_rect.adjusted(-6.0, -6.0, 6.0, 6.0))

    paint_centered_svg(
        painter,
        icon_rect,
        SVG_EMPTY_CHART.replace("{color}", "#64748B"),
        28.0,
    )

    text_font = QFont()
    text_font.setPointSize(9)
    text_font.setWeight(QFont.Weight.Medium)
    painter.setFont(text_font)
    painter.setPen(QColor("#94A3B8"))
    painter.drawText(
        QRectF(rect.left() + 16.0, center_y + 12.0, rect.width() - 32.0, 28.0),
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
    """Menggambar tooltip melayang bergaya kaca gelap neon di dalam batas kanvas.

    Args:
        painter: Instance QPainter aktif.
        bounds: Area batas kanvas agar tooltip tidak terpotong di tepi.
        anchor: Titik referensi kursor atau data yang sedang disorot.
        title: Judul singkat di bagian atas tooltip.
        rows: Daftar tuple (label, nilai, kode_warna_aksen) untuk isi tooltip.
    """
    painter.save()
    title_font = QFont()
    title_font.setPointSize(9)
    title_font.setWeight(QFont.Weight.Bold)
    body_font = QFont()
    body_font.setPointSize(8)
    body_font.setWeight(QFont.Weight.Medium)

    title_fm = QFontMetrics(title_font)
    body_fm = QFontMetrics(body_font)

    max_row_w = float(title_fm.horizontalAdvance(title))
    for label_text, value_text, _color in rows:
        row_w = (
            14.0
            + float(body_fm.horizontalAdvance(label_text))
            + 16.0
            + float(body_fm.horizontalAdvance(value_text))
        )
        max_row_w = max(max_row_w, row_w)

    pad_x = 12.0
    pad_y = 9.0
    line_h = 18.0
    box_w = max_row_w + pad_x * 2.0
    box_h = pad_y * 2.0 + 20.0 + len(rows) * line_h

    box_x = anchor.x() + 14.0
    if box_x + box_w > bounds.right() - 6.0:
        box_x = anchor.x() - box_w - 14.0
    box_x = max(bounds.left() + 6.0, min(box_x, bounds.right() - box_w - 6.0))

    box_y = anchor.y() - box_h / 2.0
    box_y = max(bounds.top() + 6.0, min(box_y, bounds.bottom() - box_h - 6.0))

    tooltip_rect = QRectF(box_x, box_y, box_w, box_h)

    bg_grad = QLinearGradient(tooltip_rect.topLeft(), tooltip_rect.bottomRight())
    bg_grad.setColorAt(0.0, _color_with_alpha("#0F172A", 242))
    bg_grad.setColorAt(1.0, _color_with_alpha("#1E293B", 242))

    painter.setPen(QPen(_color_with_alpha("#38BDF8", 160), 1.1))
    painter.setBrush(QBrush(bg_grad))
    painter.drawRoundedRect(tooltip_rect, 9.0, 9.0)

    painter.setFont(title_font)
    painter.setPen(QColor("#F8FAFC"))
    painter.drawText(
        QRectF(box_x + pad_x, box_y + pad_y, box_w - pad_x * 2.0, 18.0),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        title,
    )

    cur_y = box_y + pad_y + 21.0
    painter.setFont(body_font)
    for label_text, value_text, accent_hex in rows:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(accent_hex))
        painter.drawEllipse(QPointF(box_x + pad_x + 4.0, cur_y + line_h / 2.0), 3.2, 3.2)

        painter.setPen(QColor("#CBD5E1"))
        painter.drawText(
            QRectF(box_x + pad_x + 13.0, cur_y, box_w - pad_x * 2.0 - 13.0, line_h),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            label_text,
        )

        painter.setPen(QColor("#F8FAFC"))
        painter.drawText(
            QRectF(box_x + pad_x, cur_y, box_w - pad_x * 2.0, line_h),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            value_text,
        )
        cur_y += line_h

    painter.restore()


class StyledDateEdit(QDateEdit):
    """Widget QDateEdit dengan tampilan kustom gelap neon dan ikon kalender SVG."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi input tanggal dengan kalender popup bergaya kustom.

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
        """Menerapkan lembar gaya QSS kustom pada bidang input tanggal."""
        self.setStyleSheet(
            """
            StyledDateEdit {
                background-color: #0B1224;
                color: #F1F5F9;
                border: 1px solid #26354F;
                border-radius: 8px;
                padding: 6px 32px 6px 10px;
                font-size: 12px;
                font-weight: 600;
                min-width: 118px;
            }
            StyledDateEdit:hover {
                border-color: #38BDF8;
                background-color: #0F1A32;
            }
            StyledDateEdit:focus {
                border: 1.5px solid #06B6D4;
                background-color: #0F1A32;
            }
            StyledDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 28px;
                border: none;
                background: transparent;
            }
            StyledDateEdit::down-arrow {
                image: none;
                width: 0px;
                height: 0px;
            }
            """
        )

    def _configure_calendar_popup(self) -> None:
        """Menyesuaikan tampilan QCalendarWidget bawaan agar selaras dengan tema gelap."""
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
                background-color: #0F172A;
                color: #E2E8F0;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1E1B4B, stop:1 #0E7490
                );
                padding: 6px 8px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }
            QCalendarWidget QToolButton {
                color: #F8FAFC;
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 4px 8px;
                font-weight: 700;
                font-size: 12px;
            }
            QCalendarWidget QToolButton:hover {
                background-color: rgba(255, 255, 255, 0.14);
            }
            QCalendarWidget QToolButton::menu-indicator {
                image: none;
            }
            QCalendarWidget QMenu {
                background-color: #0F172A;
                color: #E2E8F0;
                border: 1px solid #334155;
            }
            QCalendarWidget QSpinBox {
                background-color: #0B1224;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 2px 6px;
            }
            QCalendarWidget QAbstractItemView:enabled {
                background-color: #0B1224;
                color: #E2E8F0;
                selection-background-color: #06B6D4;
                selection-color: #090F1E;
                outline: none;
                font-weight: 600;
            }
            QCalendarWidget QAbstractItemView:disabled {
                color: #475569;
            }
            """
        )

        prev_btn = calendar.findChild(QToolButton, "qt_calendar_prevmonth")
        if isinstance(prev_btn, QToolButton):
            prev_btn.setIcon(build_svg_icon(SVG_CHEVRON_LEFT, color="#F8FAFC", size=14))

        next_btn = calendar.findChild(QToolButton, "qt_calendar_nextmonth")
        if isinstance(next_btn, QToolButton):
            next_btn.setIcon(build_svg_icon(SVG_CHEVRON_RIGHT, color="#F8FAFC", size=14))

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar bidang input tanggal beserta ikon kalender SVG kustom di sisi kanan.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            icon_box = QRectF(
                float(self.width() - 28),
                0.0,
                24.0,
                float(self.height()),
            )
            icon_color = "#38BDF8" if self.hasFocus() or self.underMouse() else "#94A3B8"
            paint_centered_svg(
                painter,
                icon_box,
                SVG_CALENDAR.replace("{color}", icon_color),
                14.0,
            )
        finally:
            painter.end()


class MetricCardWidget(QFrame):
    """Kartu ringkasan KPI tunggal dengan aksen neon gradien, ikon SVG, dan efek hover.

    Attributes:
        title_label: Label judul metrik.
        value_label: Label angka nominal utama.
        badge_label: Label penanda khusus untuk status real-time jika diaktifkan.
    """

    def __init__(
        self,
        title: str,
        badge_text: str | None = None,
        is_realtime_accent: bool = False,
        parent: QWidget | None = None,
        accent_start: str = "#06B6D4",
        accent_end: str = "#3B82F6",
        icon_svg: str = SVG_REVENUE,
    ) -> None:
        """Menginisialisasi kartu metrik KPI.

        Args:
            title: Judul metrik yang ditampilkan di bagian atas kartu.
            badge_text: Teks penanda tambahan di bawah nominal jika ada.
            is_realtime_accent: Menandai kartu dengan aksen neon khusus untuk
                metrik stok real-time yang tidak terpengaruh filter tanggal.
            parent: Widget induk opsional.
            accent_start: Warna awal gradien neon pada kartu.
            accent_end: Warna akhir gradien neon pada kartu.
            icon_svg: Template markup SVG ikon metrik dengan placeholder '{color}'.
        """
        super().__init__(parent)
        self._is_realtime_accent = is_realtime_accent
        self._accent_start = accent_start
        self._accent_end = accent_end
        self._icon_svg = icon_svg
        self._is_hovered = False

        self.setObjectName("MetricCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(106)
        self.setMouseTracking(True)
        self.setStyleSheet("QFrame#MetricCard { background: transparent; border: none; }")

        self.title_label = QLabel(title, self)
        self.value_label = QLabel("Rp 0", self)
        self.badge_label: QLabel | None = None
        self._build_layout(badge_text)

    def _build_layout(self, badge_text: str | None) -> None:
        """Menyusun komponen judul, ikon SVG, nominal utama, dan lencana status.

        Args:
            badge_text: Teks penanda opsional di bawah nilai nominal.
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 14, 16, 14)
        layout.setSpacing(6)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(10)

        title_font = QFont()
        title_font.setPointSize(10)
        title_font.setWeight(QFont.Weight.DemiBold)
        self.title_label.setFont(title_font)
        self.title_label.setStyleSheet(
            "color: #94A3B8; border: none; background: transparent;"
        )
        self.title_label.setWordWrap(True)
        header_row.addWidget(self.title_label, 1)

        icon_holder = QLabel(self)
        icon_holder.setFixedSize(34, 34)
        icon_holder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_holder.setPixmap(
            render_svg_pixmap(
                self._icon_svg.replace("{color}", self._accent_start),
                size=18,
            )
        )
        icon_holder.setStyleSheet(
            f"""
            background-color: rgba(15, 23, 42, 185);
            border: 1px solid {self._accent_start};
            border-radius: 9px;
            """
        )
        header_row.addWidget(icon_holder, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header_row)

        value_font = QFont()
        value_font.setPointSize(17)
        value_font.setWeight(QFont.Weight.Bold)
        self.value_label.setFont(value_font)
        self.value_label.setStyleSheet(
            "color: #F8FAFC; border: none; background: transparent;"
        )
        layout.addWidget(self.value_label)

        if badge_text is not None:
            badge_row = QHBoxLayout()
            badge_row.setContentsMargins(0, 2, 0, 0)
            badge_row.setSpacing(0)

            badge_pill = QFrame(self)
            badge_pill.setStyleSheet(
                f"""
                QFrame {{
                    background-color: rgba(168, 85, 247, 36);
                    border: 1px solid {self._accent_end};
                    border-radius: 10px;
                }}
                """
            )
            pill_layout = QHBoxLayout(badge_pill)
            pill_layout.setContentsMargins(8, 3, 10, 3)
            pill_layout.setSpacing(5)

            dot_label = QLabel(badge_pill)
            dot_label.setFixedSize(12, 12)
            dot_label.setStyleSheet("border: none; background: transparent;")
            dot_label.setPixmap(
                render_svg_pixmap(
                    SVG_LIVE_PULSE.replace("{color}", self._accent_end),
                    size=12,
                )
            )
            pill_layout.addWidget(dot_label)

            self.badge_label = QLabel(badge_text, badge_pill)
            badge_font = QFont()
            badge_font.setPointSize(8)
            badge_font.setWeight(QFont.Weight.DemiBold)
            self.badge_label.setFont(badge_font)
            self.badge_label.setStyleSheet(
                "color: #F5D0FE; border: none; background: transparent;"
            )
            pill_layout.addWidget(self.badge_label)

            badge_row.addWidget(badge_pill)
            badge_row.addStretch(1)
            layout.addLayout(badge_row)

        layout.addStretch(1)

    def set_value(self, formatted_value: str) -> None:
        """Memperbarui teks angka nominal utama pada kartu.

        Args:
            formatted_value: Teks nilai nominal yang sudah diformat.
        """
        self.value_label.setText(formatted_value)

    def enterEvent(self, event: QEnterEvent) -> None:
        """Mengaktifkan sorotan visual saat kursor memasuki area kartu.

        Args:
            event: Objek QEnterEvent dari Qt.
        """
        self._is_hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        """Menonaktifkan sorotan visual saat kursor meninggalkan area kartu.

        Args:
            event: Objek QEvent dari Qt.
        """
        self._is_hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar kartu gelap gradien, pendaran neon, dan garis aksen kiri.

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

            bg_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            if self._is_realtime_accent:
                bg_grad.setColorAt(0.0, QColor("#1A1536"))
                bg_grad.setColorAt(1.0, QColor("#131C31"))
            else:
                bg_grad.setColorAt(0.0, QColor("#152036"))
                bg_grad.setColorAt(1.0, QColor("#0F172A"))

            painter.fillPath(card_path, QBrush(bg_grad))

            painter.save()
            painter.setClipPath(card_path)
            glow_alpha = 68 if self._is_hovered else 42
            if self._is_realtime_accent:
                glow_alpha += 16
            glow_center = QPointF(rect.right() - 24.0, rect.top() + 24.0)
            radial = QRadialGradient(glow_center, max(rect.width() * 0.62, 110.0))
            radial.setColorAt(0.0, _color_with_alpha(self._accent_start, glow_alpha))
            radial.setColorAt(0.55, _color_with_alpha(self._accent_end, glow_alpha // 3))
            radial.setColorAt(1.0, _color_with_alpha(self._accent_end, 0))
            painter.fillRect(rect, QBrush(radial))

            accent_bar_rect = QRectF(
                rect.left() + 2.5,
                rect.top() + 14.0,
                3.5,
                max(rect.height() - 28.0, 12.0),
            )
            accent_grad = QLinearGradient(
                accent_bar_rect.topLeft(), accent_bar_rect.bottomLeft()
            )
            accent_grad.setColorAt(0.0, QColor(self._accent_start))
            accent_grad.setColorAt(1.0, QColor(self._accent_end))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(accent_grad))
            painter.drawRoundedRect(accent_bar_rect, 2.0, 2.0)
            painter.restore()

            if self._is_realtime_accent or self._is_hovered:
                border_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
                border_alpha = 215 if self._is_hovered else 165
                border_grad.setColorAt(
                    0.0, _color_with_alpha(self._accent_start, border_alpha)
                )
                border_grad.setColorAt(
                    1.0, _color_with_alpha(self._accent_end, border_alpha)
                )
                painter.setPen(QPen(QBrush(border_grad), 1.4))
            else:
                painter.setPen(QPen(QColor("#22324F"), 1.0))

            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(card_path)
        finally:
            painter.end()


class FilterHeaderWidget(QFrame):
    """Bagian header atas berisi judul halaman, ikon SVG, filter periode, dan aksi ekspor.

    Signals:
        filter_changed: Dipancarkan saat preset periode atau tanggal kustom berubah,
            membawa argumen (preset_key, start_date, end_date).
        export_requested: Dipancarkan saat format ekspor dipilih, membawa argumen format.
    """

    filter_changed = Signal(str, object, object)
    export_requested = Signal(str)

    PRESETS: tuple[tuple[str, str], ...] = (
        ("today", "Hari Ini"),
        ("7d", "7 Hari"),
        ("month", "Bulan Ini"),
        ("custom", "Kustom"),
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi bilah header dan kontrol filter periode.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._preset_buttons: dict[str, QPushButton] = {}
        self._current_preset: str = "7d"
        self.setObjectName("FilterHeaderBar")
        self.setStyleSheet(
            """
            QFrame#FilterHeaderBar {
                background-color: #111B30;
                border: 1px solid #1E2E4A;
                border-radius: 14px;
            }
            """
        )

        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(16, 12, 16, 12)
        root_layout.setSpacing(14)

        root_layout.addLayout(self._build_brand_section())
        root_layout.addStretch(1)

        controls_layout = QHBoxLayout()
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(10)

        self._button_group = QButtonGroup(self)
        self._button_group.setExclusive(True)
        self._button_group.idClicked.connect(self._on_preset_id_clicked)
        controls_layout.addWidget(self._build_preset_segmented_control())

        self._custom_date_container = QWidget(self)
        self.start_date_edit = StyledDateEdit(self._custom_date_container)
        self.end_date_edit = StyledDateEdit(self._custom_date_container)
        self._setup_custom_date_controls()
        controls_layout.addWidget(self._custom_date_container)

        self.export_button = self._build_export_button()
        controls_layout.addWidget(self.export_button)

        root_layout.addLayout(controls_layout)

    def _build_brand_section(self) -> QHBoxLayout:
        """Menyusun ikon lencana SVG dan judul utama laporan di sisi kiri header.

        Returns:
            QHBoxLayout berisi ikon lencana dan teks judul laporan.
        """
        brand_layout = QHBoxLayout()
        brand_layout.setContentsMargins(0, 0, 0, 0)
        brand_layout.setSpacing(12)

        icon_badge = QLabel(self)
        icon_badge.setFixedSize(40, 40)
        icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_badge.setPixmap(
            render_svg_pixmap(
                SVG_REPORT_HEADER.replace("{color}", "#FFFFFF"),
                size=22,
            )
        )
        icon_badge.setStyleSheet(
            """
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 #06B6D4, stop:0.55 #6366F1, stop:1 #A855F7
            );
            border-radius: 11px;
            border: 1px solid rgba(255, 255, 255, 0.25);
            """
        )
        brand_layout.addWidget(icon_badge)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)

        title_label = QLabel("Laporan Penjualan & Aliran FIFO", self)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setWeight(QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet(
            "color: #F8FAFC; border: none; background: transparent;"
        )
        text_col.addWidget(title_label)

        subtitle_label = QLabel("Ringkasan Omzet, Margin & Valuasi Stok FIFO", self)
        sub_font = QFont()
        sub_font.setPointSize(8)
        sub_font.setWeight(QFont.Weight.Medium)
        subtitle_label.setFont(sub_font)
        subtitle_label.setStyleSheet(
            "color: #38BDF8; border: none; background: transparent;"
        )
        text_col.addWidget(subtitle_label)

        brand_layout.addLayout(text_col)
        return brand_layout

    def _build_preset_segmented_control(self) -> QFrame:
        """Membuat kontrol pilihan cepat periode berbentuk pil neon terpadu.

        Returns:
            Objek QFrame berisi tombol preset eksklusif.
        """
        segmented_container = QFrame(self)
        segmented_container.setObjectName("SegmentedControl")
        segmented_container.setStyleSheet(
            """
            QFrame#SegmentedControl {
                background-color: #090F1E;
                border: 1px solid #1E2E4A;
                border-radius: 10px;
            }
            QPushButton {
                background-color: transparent;
                color: #94A3B8;
                border: none;
                border-radius: 8px;
                padding: 7px 14px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover {
                color: #F8FAFC;
                background-color: rgba(56, 189, 248, 0.10);
            }
            QPushButton:checked {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #06B6D4, stop:1 #6366F1
                );
                color: #FFFFFF;
            }
            """
        )
        segmented_layout = QHBoxLayout(segmented_container)
        segmented_layout.setContentsMargins(3, 3, 3, 3)
        segmented_layout.setSpacing(3)

        for idx, (key, label) in enumerate(self.PRESETS):
            button = QPushButton(label, segmented_container)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            if key == self._current_preset:
                button.setChecked(True)
            self._button_group.addButton(button, idx)
            segmented_layout.addWidget(button)
            self._preset_buttons[key] = button

        return segmented_container

    def _setup_custom_date_controls(self) -> None:
        """Menyusun pasangan input tanggal kustom yang tampil saat preset Kustom aktif."""
        self._custom_date_container.setStyleSheet("background: transparent; border: none;")
        custom_date_layout = QHBoxLayout(self._custom_date_container)
        custom_date_layout.setContentsMargins(0, 0, 0, 0)
        custom_date_layout.setSpacing(6)

        from_label = QLabel("Dari", self._custom_date_container)
        from_label.setStyleSheet(
            "color: #94A3B8; font-size: 11px; font-weight: 600; background: transparent;"
        )
        custom_date_layout.addWidget(from_label)

        today_qdate = QDate.currentDate()
        self.start_date_edit.setDate(today_qdate.addDays(-6))
        self.start_date_edit.dateChanged.connect(self._on_custom_date_changed)
        custom_date_layout.addWidget(self.start_date_edit)

        to_label = QLabel("s/d", self._custom_date_container)
        to_label.setStyleSheet(
            "color: #94A3B8; font-size: 11px; font-weight: 600; background: transparent;"
        )
        custom_date_layout.addWidget(to_label)

        self.end_date_edit.setDate(today_qdate)
        self.end_date_edit.dateChanged.connect(self._on_custom_date_changed)
        custom_date_layout.addWidget(self.end_date_edit)

        self._custom_date_container.setVisible(False)
        self._custom_date_container.setEnabled(False)

    def _build_export_button(self) -> QPushButton:
        """Membuat tombol aksi ekspor laporan dengan ikon SVG dan menu dropdown kustom.

        Returns:
            Objek QPushButton lengkap dengan QMenu PDF dan Excel.
        """
        export_btn = QPushButton(" Ekspor Laporan ▾", self)
        export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        export_btn.setIcon(build_svg_icon(SVG_EXPORT, color="#FFFFFF", size=15))
        export_btn.setIconSize(QSize(15, 15))
        export_btn.setStyleSheet(
            """
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7C3AED, stop:1 #EC4899
                );
                color: #FFFFFF;
                border: 1px solid rgba(244, 114, 182, 0.45);
                border-radius: 9px;
                padding: 8px 14px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #8B5CF6, stop:1 #F472B6
                );
                border-color: #F9A8D4;
            }
            QPushButton:pressed {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6D28D9, stop:1 #DB2777
                );
            }
            QPushButton::menu-indicator {
                width: 0px;
            }
            """
        )

        export_menu = QMenu(export_btn)
        export_menu.setStyleSheet(
            """
            QMenu {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 6px;
                color: #F1F5F9;
            }
            QMenu::item {
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 600;
            }
            QMenu::item:selected {
                background-color: #1E293B;
                color: #38BDF8;
            }
            """
        )
        pdf_action = QAction(
            build_svg_icon(SVG_PDF_DOC, color="#FB7185", size=15),
            "Ekspor sebagai PDF",
            export_menu,
        )
        pdf_action.triggered.connect(self._emit_export_pdf)

        excel_action = QAction(
            build_svg_icon(SVG_EXCEL_SHEET, color="#34D399", size=15),
            "Ekspor sebagai Excel (.xlsx)",
            export_menu,
        )
        excel_action.triggered.connect(self._emit_export_excel)

        export_menu.addAction(pdf_action)
        export_menu.addAction(excel_action)
        export_btn.setMenu(export_menu)
        return export_btn

    def _emit_export_pdf(self) -> None:
        """Memancarkan sinyal permintaan ekspor laporan dalam format PDF."""
        self.export_requested.emit("pdf")

    def _emit_export_excel(self) -> None:
        """Memancarkan sinyal permintaan ekspor laporan dalam format Excel."""
        self.export_requested.emit("excel")

    def current_preset(self) -> str:
        """Mengembalikan kunci preset periode yang sedang aktif.

        Returns:
            String kunci preset seperti today, 7d, month, atau custom.
        """
        return self._current_preset

    @staticmethod
    def _qdate_to_date(qdate: QDate) -> date:
        """Mengonversi objek QDate menjadi datetime.date Python secara tipe-aman.

        Args:
            qdate: Objek QDate yang akan dikonversi.

        Returns:
            Objek datetime.date yang merepresentasikan tanggal yang sama.
        """
        return date(qdate.year(), qdate.month(), qdate.day())

    def _on_preset_id_clicked(self, button_id: int) -> None:
        """Menerjemahkan indeks tombol preset yang diklik ke kunci preset terkait.

        Args:
            button_id: Indeks tombol pada QButtonGroup.
        """
        if 0 <= button_id < len(self.PRESETS):
            preset_key = self.PRESETS[button_id][0]
            self._on_preset_clicked(preset_key)

    def _on_preset_clicked(self, preset_key: str) -> None:
        """Menangani perubahan preset periode dan memancarkan sinyal filter_changed.

        Args:
            preset_key: Kunci preset yang dipilih oleh pengguna.
        """
        self._current_preset = preset_key
        is_custom = preset_key == "custom"
        self._custom_date_container.setVisible(is_custom)
        self._custom_date_container.setEnabled(is_custom)

        start_py: date | None = None
        end_py: date | None = None
        if is_custom:
            start_py = self._qdate_to_date(self.start_date_edit.date())
            end_py = self._qdate_to_date(self.end_date_edit.date())

        self.filter_changed.emit(preset_key, start_py, end_py)

    def _on_custom_date_changed(self, selected_date: QDate) -> None:
        """Memancarkan sinyal pembaruan filter saat tanggal kustom diubah.

        Args:
            selected_date: Nilai QDate terbaru yang dipilih pada kontrol tanggal.
        """
        if self._current_preset != "custom" or not selected_date.isValid():
            return
        start_py = self._qdate_to_date(self.start_date_edit.date())
        end_py = self._qdate_to_date(self.end_date_edit.date())
        self.filter_changed.emit("custom", start_py, end_py)


class BaseChartCard(QFrame):
    """Kontainer kartu dasar bergaya kaca gelap neon untuk seluruh widget grafik.

    Menyediakan bingkai kartu seragam dengan ikon SVG header, lencana legenda
    berwarna, serta dukungan penggambaran keadaan kosong.
    """

    def __init__(
        self,
        title: str,
        parent: QWidget | None = None,
        icon_svg: str = SVG_REPORT_HEADER,
        accent_color: str = "#38BDF8",
    ) -> None:
        """Menginisialisasi kartu dasar grafik.

        Args:
            title: Judul grafik yang ditampilkan di sudut kiri atas kartu.
            parent: Widget induk opsional.
            icon_svg: Template SVG ikon judul kartu dengan placeholder '{color}'.
            accent_color: Warna aksen neon untuk lencana ikon judul kartu.
        """
        super().__init__(parent)
        self._accent_color = accent_color
        self.setObjectName("ChartCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("QFrame#ChartCard { background: transparent; border: none; }")

        self._outer_layout = QVBoxLayout(self)
        self._outer_layout.setContentsMargins(16, 14, 16, 14)
        self._outer_layout.setSpacing(10)

        self._header_layout = QHBoxLayout()
        self._header_layout.setContentsMargins(0, 0, 0, 0)
        self._header_layout.setSpacing(10)

        icon_badge = QLabel(self)
        icon_badge.setFixedSize(28, 28)
        icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_badge.setPixmap(
            render_svg_pixmap(
                icon_svg.replace("{color}", accent_color),
                size=15,
            )
        )
        icon_badge.setStyleSheet(
            f"""
            background-color: rgba(15, 23, 42, 190);
            border: 1px solid {accent_color};
            border-radius: 8px;
            """
        )
        self._header_layout.addWidget(icon_badge)

        self._title_label = QLabel(title, self)
        title_font = QFont()
        title_font.setPointSize(11)
        title_font.setWeight(QFont.Weight.Bold)
        self._title_label.setFont(title_font)
        self._title_label.setStyleSheet(
            "color: #F8FAFC; border: none; background: transparent;"
        )
        self._header_layout.addWidget(self._title_label)
        self._header_layout.addStretch(1)

        self._legend_layout = QHBoxLayout()
        self._legend_layout.setContentsMargins(0, 0, 0, 0)
        self._legend_layout.setSpacing(8)
        self._header_layout.addLayout(self._legend_layout)

        self._outer_layout.addLayout(self._header_layout)

        self._empty_message: str | None = None

    def add_legend_item(self, color_hex: str, label_text: str) -> None:
        """Menambahkan satu lencana legenda berwarna pada header kartu grafik.

        Args:
            color_hex: Kode warna heksadesimal penanda seri data.
            label_text: Teks nama seri data pada legenda.
        """
        pill = QFrame(self)
        pill.setStyleSheet(
            """
            QFrame {
                background-color: #0B1224;
                border: 1px solid #1E2E4A;
                border-radius: 10px;
            }
            """
        )
        item_layout = QHBoxLayout(pill)
        item_layout.setContentsMargins(8, 3, 10, 3)
        item_layout.setSpacing(6)

        swatch = QFrame(pill)
        swatch.setFixedSize(9, 9)
        swatch.setStyleSheet(
            f"background-color: {color_hex}; border-radius: 4px; border: none;"
        )
        item_layout.addWidget(swatch)

        text_label = QLabel(label_text, pill)
        text_font = QFont()
        text_font.setPointSize(8)
        text_font.setWeight(QFont.Weight.DemiBold)
        text_label.setFont(text_font)
        text_label.setStyleSheet(
            "color: #CBD5E1; border: none; background: transparent;"
        )
        item_layout.addWidget(text_label)

        self._legend_layout.addWidget(pill)

    def set_empty_state(self, message: str) -> None:
        """Mengaktifkan tampilan keadaan kosong dengan pesan informatif.

        Args:
            message: Pesan yang ditampilkan di tengah area grafik.
        """
        self._empty_message = message
        self.update()

    def clear_empty_state(self) -> None:
        """Menghapus pesan keadaan kosong agar grafik dapat digambar kembali."""
        self._empty_message = None
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar permukaan kartu gelap gradien dengan aksen garis kilau di tepi atas.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)

            card_path = QPainterPath()
            card_path.addRoundedRect(rect, 14.0, 14.0)

            bg_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            bg_grad.setColorAt(0.0, QColor("#131E34"))
            bg_grad.setColorAt(1.0, QColor("#0E172A"))
            painter.fillPath(card_path, QBrush(bg_grad))

            painter.save()
            painter.setClipPath(card_path)
            top_shimmer = QLinearGradient(
                QPointF(rect.left(), rect.top()),
                QPointF(rect.right(), rect.top()),
            )
            top_shimmer.setColorAt(0.0, _color_with_alpha(self._accent_color, 130))
            top_shimmer.setColorAt(0.45, _color_with_alpha(self._accent_color, 30))
            top_shimmer.setColorAt(1.0, _color_with_alpha("#FFFFFF", 0))
            painter.setPen(QPen(QBrush(top_shimmer), 1.5))
            painter.drawLine(
                QPointF(rect.left() + 14.0, rect.top() + 1.5),
                QPointF(rect.right() - 14.0, rect.top() + 1.5),
            )
            painter.restore()

            painter.setPen(QPen(QColor("#1E2E4A"), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(card_path)
        finally:
            painter.end()


class TopSellingCanvas(QWidget):
    """Kanvas horizontal bar chart neon interaktif untuk item paling laris."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kanvas grafik batang horizontal.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._items: list[TopItemData] = []
        self._empty_message: str | None = None
        self._hovered_index: int = -1
        self._hover_pos = QPointF()
        self._row_rects: list[QRectF] = []
        self.setMinimumHeight(185)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_items(self, items: list[TopItemData]) -> None:
        """Memperbarui daftar item terlaris dan mengurutkannya berdasarkan omzet.

        Args:
            items: Daftar objek TopItemData yang akan divisualisasikan.
        """
        self._items = sorted(items, key=lambda item: item.total_omzet, reverse=True)
        self._empty_message = (
            None if self._items else "Belum ada penjualan item pada periode ini."
        )
        self._hovered_index = -1
        self.update()

    def set_empty_message(self, message: str) -> None:
        """Menampilkan pesan keadaan kosong pada kanvas.

        Args:
            message: Teks pesan yang ditampilkan saat data kosong.
        """
        self._items = []
        self._empty_message = message
        self._hovered_index = -1
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Mendeteksi baris item yang disorot kursor untuk efek hover dan tooltip.

        Args:
            event: Objek QMouseEvent dari Qt.
        """
        pos = event.position()
        self._hover_pos = pos
        found_idx = -1
        for idx, row_rect in enumerate(self._row_rects):
            if row_rect.contains(pos):
                found_idx = idx
                break
        if found_idx != self._hovered_index or found_idx != -1:
            self._hovered_index = found_idx
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        """Menghapus sorotan hover saat kursor meninggalkan area kanvas.

        Args:
            event: Objek QEvent dari Qt.
        """
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar batang gradien neon, peringkat, omzet, satuan, dan tooltip.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect())
            self._row_rects = []

            if self._empty_message is not None or not self._items:
                msg = self._empty_message or "Belum ada data item."
                _draw_canvas_empty_state(painter, rect, msg)
                return

            display_items = self._items[:6]
            self._draw_item_rows(painter, rect, display_items)

            if 0 <= self._hovered_index < len(display_items):
                active_item = display_items[self._hovered_index]
                color_start, _color_end = BAR_NEON_PALETTE[
                    self._hovered_index % len(BAR_NEON_PALETTE)
                ]
                _draw_floating_tooltip(
                    painter,
                    rect,
                    self._hover_pos,
                    active_item.nama_item,
                    [
                        ("Omzet", format_rupiah(active_item.total_omzet), color_start),
                        (
                            "Terjual",
                            format_quantity(
                                active_item.total_qty, active_item.satuan_dasar
                            ),
                            "#94A3B8",
                        ),
                    ],
                )
        finally:
            painter.end()

    def _draw_item_rows(
        self,
        painter: QPainter,
        rect: QRectF,
        display_items: list[TopItemData],
    ) -> None:
        """Menggambar seluruh baris batang horizontal item terlaris.

        Args:
            painter: Instance QPainter aktif.
            rect: Area kanvas grafik.
            display_items: Daftar item teratas yang ditampilkan.
        """
        count = len(display_items)
        max_omzet = max((item.total_omzet for item in display_items), default=0.0)
        if max_omzet <= 0:
            max_omzet = 1.0

        top_pad = 4.0
        bottom_pad = 4.0
        avail_height = max(rect.height() - top_pad - bottom_pad, 60.0)
        row_height = avail_height / count

        rank_font = QFont()
        rank_font.setPointSize(8)
        rank_font.setWeight(QFont.Weight.Bold)

        name_font = QFont()
        name_font.setPointSize(9)
        name_font.setWeight(QFont.Weight.DemiBold)

        value_font = QFont()
        value_font.setPointSize(9)
        value_font.setWeight(QFont.Weight.Bold)

        qty_font = QFont()
        qty_font.setPointSize(8)
        qty_font.setWeight(QFont.Weight.DemiBold)

        name_fm = QFontMetrics(name_font)
        value_fm = QFontMetrics(value_font)
        qty_fm = QFontMetrics(qty_font)

        for idx, item in enumerate(display_items):
            color_start, color_end = BAR_NEON_PALETTE[idx % len(BAR_NEON_PALETTE)]
            y_top = top_pad + idx * row_height
            row_rect = QRectF(0.0, y_top, rect.width(), row_height - 2.0)
            self._row_rects.append(row_rect)

            is_hovered = idx == self._hovered_index
            if is_hovered:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(_color_with_alpha(color_start, 24))
                painter.drawRoundedRect(row_rect, 8.0, 8.0)

            pad_x = 6.0
            label_y = y_top + 3.0
            label_h = 18.0
            bar_y = label_y + label_h + 4.0
            bar_h = min(11.0, max(7.0, row_height - label_h - 12.0))

            rank_rect = QRectF(pad_x, label_y + 1.0, 22.0, 16.0)
            painter.setPen(QPen(_color_with_alpha(color_start, 160), 1.0))
            painter.setBrush(_color_with_alpha(color_start, 36))
            painter.drawRoundedRect(rank_rect, 5.0, 5.0)
            painter.setFont(rank_font)
            painter.setPen(QColor(color_start))
            painter.drawText(rank_rect, Qt.AlignmentFlag.AlignCenter, f"#{idx + 1}")

            qty_text = format_quantity(item.total_qty, item.satuan_dasar)
            qty_pill_w = float(qty_fm.horizontalAdvance(qty_text)) + 14.0
            qty_pill_rect = QRectF(
                rect.width() - pad_x - qty_pill_w,
                label_y + 1.0,
                qty_pill_w,
                16.0,
            )
            painter.setPen(QPen(_color_with_alpha(color_end, 110), 1.0))
            painter.setBrush(_color_with_alpha(color_end, 28))
            painter.drawRoundedRect(qty_pill_rect, 6.0, 6.0)
            painter.setFont(qty_font)
            painter.setPen(QColor("#E2E8F0"))
            painter.drawText(qty_pill_rect, Qt.AlignmentFlag.AlignCenter, qty_text)

            omzet_text = format_rupiah(item.total_omzet)
            omzet_w = float(value_fm.horizontalAdvance(omzet_text)) + 8.0
            omzet_rect = QRectF(
                qty_pill_rect.left() - omzet_w - 4.0,
                label_y,
                omzet_w,
                label_h,
            )
            painter.setFont(value_font)
            painter.setPen(QColor("#F8FAFC"))
            painter.drawText(
                omzet_rect,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                omzet_text,
            )

            name_left = rank_rect.right() + 8.0
            max_name_w = max(omzet_rect.left() - name_left - 8.0, 48.0)
            elided_name = name_fm.elidedText(
                item.nama_item, Qt.TextElideMode.ElideRight, int(max_name_w)
            )
            painter.setFont(name_font)
            painter.setPen(QColor("#E2E8F0"))
            painter.drawText(
                QRectF(name_left, label_y, max_name_w, label_h),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                elided_name,
            )

            track_w = max(rect.width() - pad_x * 2.0, 20.0)
            track_rect = QRectF(pad_x, bar_y, track_w, bar_h)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#090F1E"))
            painter.drawRoundedRect(track_rect, bar_h / 2.0, bar_h / 2.0)

            ratio = max(0.0, min(1.0, item.total_omzet / max_omzet))
            fill_w = max(bar_h, track_w * ratio) if item.total_omzet > 0 else 0.0
            if fill_w > 0:
                fill_rect = QRectF(pad_x, bar_y, fill_w, bar_h)
                bar_grad = QLinearGradient(fill_rect.topLeft(), fill_rect.topRight())
                bar_grad.setColorAt(0.0, QColor(color_start))
                bar_grad.setColorAt(1.0, QColor(color_end))

                if is_hovered:
                    glow_rect = fill_rect.adjusted(-1.5, -2.0, 1.5, 2.0)
                    painter.setBrush(_color_with_alpha(color_start, 65))
                    painter.drawRoundedRect(
                        glow_rect,
                        glow_rect.height() / 2.0,
                        glow_rect.height() / 2.0,
                    )

                painter.setBrush(QBrush(bar_grad))
                painter.drawRoundedRect(fill_rect, bar_h / 2.0, bar_h / 2.0)


class TopSellingChartWidget(BaseChartCard):
    """Kartu grafik horizontal bar chart untuk menampilkan item paling laris."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kartu grafik Item Paling Laris.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(
            "Item Paling Laris (Top Selling)",
            parent=parent,
            icon_svg=SVG_TOP_TROPHY,
            accent_color="#F59E0B",
        )
        self._canvas = TopSellingCanvas(self)
        self._outer_layout.addWidget(self._canvas, 1)

    def set_data(self, items: list[TopItemData]) -> None:
        """Menyuntikkan daftar data item terlaris ke dalam grafik.

        Args:
            items: Daftar objek TopItemData.
        """
        self._canvas.set_items(items)

    def set_empty_state(self, message: str) -> None:
        """Menampilkan pesan keadaan kosong pada grafik item terlaris.

        Args:
            message: Pesan informatif ketika tidak ada transaksi.
        """
        self._canvas.set_empty_message(message)


class ServiceComparisonCanvas(QWidget):
    """Kanvas grouped vertical bar chart neon interaktif untuk perbandingan jasa PoP."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kanvas grafik batang vertikal berkelompok.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._services: list[ServiceComparisonData] = []
        self._empty_message: str | None = None
        self._hovered_index: int = -1
        self._hover_pos = QPointF()
        self._group_rects: list[QRectF] = []
        self.setMinimumHeight(185)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_services(self, services: list[ServiceComparisonData]) -> None:
        """Memperbarui daftar data perbandingan pendapatan jasa.

        Args:
            services: Daftar objek ServiceComparisonData.
        """
        self._services = list(services)
        self._empty_message = (
            None if self._services else "Belum ada pendapatan jasa pada periode ini."
        )
        self._hovered_index = -1
        self.update()

    def set_empty_message(self, message: str) -> None:
        """Menampilkan pesan keadaan kosong pada kanvas grafik jasa.

        Args:
            message: Teks pesan yang ditampilkan.
        """
        self._services = []
        self._empty_message = message
        self._hovered_index = -1
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Mendeteksi kolom jasa yang disorot kursor untuk menampilkan tooltip.

        Args:
            event: Objek QMouseEvent dari Qt.
        """
        pos = event.position()
        self._hover_pos = pos
        found_idx = -1
        for idx, group_rect in enumerate(self._group_rects):
            if group_rect.contains(pos):
                found_idx = idx
                break
        if found_idx != self._hovered_index or found_idx != -1:
            self._hovered_index = found_idx
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        """Menghapus sorotan kolom jasa saat kursor keluar dari kanvas.

        Args:
            event: Objek QEvent dari Qt.
        """
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar batang berkelompok gradien, garis bantu, lencana persen, dan tooltip.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect())
            self._group_rects = []

            if self._empty_message is not None or not self._services:
                msg = self._empty_message or "Belum ada data jasa."
                _draw_canvas_empty_state(painter, rect, msg)
                return

            left_margin = 66.0
            right_margin = 12.0
            top_margin = 28.0
            bottom_margin = 34.0

            plot_rect = QRectF(
                left_margin,
                top_margin,
                max(rect.width() - left_margin - right_margin, 40.0),
                max(rect.height() - top_margin - bottom_margin, 40.0),
            )

            max_val = max(
                (
                    max(svc.pendapatan_periode_ini, svc.pendapatan_periode_lalu)
                    for svc in self._services
                ),
                default=0.0,
            )
            nice_max, ticks = compute_nice_scale(max_val, tick_count=4)
            self._draw_axes_and_grid(painter, plot_rect, left_margin, nice_max, ticks)
            self._draw_service_bars(painter, plot_rect, nice_max)

            if 0 <= self._hovered_index < len(self._services):
                active_svc = self._services[self._hovered_index]
                pct_sign = "+" if active_svc.persen_perubahan > 0 else ""
                pct_color = (
                    "#34D399"
                    if active_svc.persen_perubahan > 0
                    else "#FB7185"
                    if active_svc.persen_perubahan < 0
                    else "#94A3B8"
                )
                _draw_floating_tooltip(
                    painter,
                    rect,
                    self._hover_pos,
                    active_svc.nama_jasa,
                    [
                        (
                            "Periode Ini",
                            format_rupiah(active_svc.pendapatan_periode_ini),
                            "#00F5D4",
                        ),
                        (
                            "Periode Lalu",
                            format_rupiah(active_svc.pendapatan_periode_lalu),
                            "#64748B",
                        ),
                        (
                            "Perubahan",
                            f"{pct_sign}{active_svc.persen_perubahan:.1f}%",
                            pct_color,
                        ),
                    ],
                )
        finally:
            painter.end()

    def _draw_axes_and_grid(
        self,
        painter: QPainter,
        plot_rect: QRectF,
        left_margin: float,
        nice_max: float,
        ticks: list[float],
    ) -> None:
        """Menggambar garis bantu horizontal dan label nominal sumbu Y.

        Args:
            painter: Instance QPainter aktif.
            plot_rect: Area plot grafik.
            left_margin: Ruang kiri untuk label sumbu Y.
            nice_max: Nilai maksimum skala sumbu Y.
            ticks: Daftar nilai garis bantu sumbu Y.
        """
        axis_font = QFont()
        axis_font.setPointSize(8)
        painter.setFont(axis_font)

        grid_pen = QPen(QColor("#1E2E4A"), 1.0, Qt.PenStyle.DashLine)
        base_pen = QPen(QColor("#334155"), 1.2, Qt.PenStyle.SolidLine)

        for tick in ticks:
            ratio = tick / nice_max if nice_max > 0 else 0.0
            y_pos = plot_rect.bottom() - ratio * plot_rect.height()
            painter.setPen(base_pen if tick == 0 else grid_pen)
            painter.drawLine(
                QPointF(plot_rect.left(), y_pos), QPointF(plot_rect.right(), y_pos)
            )
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(
                QRectF(0.0, y_pos - 8.0, left_margin - 10.0, 16.0),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                format_compact_rupiah(tick),
            )

    def _draw_service_bars(
        self,
        painter: QPainter,
        plot_rect: QRectF,
        nice_max: float,
    ) -> None:
        """Menggambar pasangan batang jasa beserta lencana persentase pertumbuhan.

        Args:
            painter: Instance QPainter aktif.
            plot_rect: Area plot grafik.
            nice_max: Nilai maksimum skala sumbu Y.
        """
        count = len(self._services)
        group_width = plot_rect.width() / count
        bar_gap = 5.0
        bar_width = min(26.0, max(9.0, (group_width * 0.56 - bar_gap) / 2.0))

        label_font = QFont()
        label_font.setPointSize(8)
        label_font.setWeight(QFont.Weight.DemiBold)
        label_fm = QFontMetrics(label_font)

        pct_font = QFont()
        pct_font.setPointSize(7)
        pct_font.setWeight(QFont.Weight.Bold)
        pct_fm = QFontMetrics(pct_font)

        for idx, svc in enumerate(self._services):
            group_left = plot_rect.left() + idx * group_width
            group_rect = QRectF(
                group_left + 2.0,
                plot_rect.top() - 18.0,
                group_width - 4.0,
                plot_rect.height() + 44.0,
            )
            self._group_rects.append(group_rect)

            is_hovered = idx == self._hovered_index
            if is_hovered:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(_color_with_alpha("#38BDF8", 18))
                painter.drawRoundedRect(
                    QRectF(
                        group_left + 4.0,
                        plot_rect.top() - 4.0,
                        group_width - 8.0,
                        plot_rect.height() + 4.0,
                    ),
                    8.0,
                    8.0,
                )

            center_x = plot_rect.left() + (idx + 0.5) * group_width
            prev_x = center_x - bar_width - (bar_gap / 2.0)
            curr_x = center_x + (bar_gap / 2.0)

            prev_h = (
                (svc.pendapatan_periode_lalu / nice_max) * plot_rect.height()
                if nice_max > 0
                else 0.0
            )
            curr_h = (
                (svc.pendapatan_periode_ini / nice_max) * plot_rect.height()
                if nice_max > 0
                else 0.0
            )

            painter.setPen(Qt.PenStyle.NoPen)
            if prev_h > 0:
                prev_rect = QRectF(
                    prev_x, plot_rect.bottom() - prev_h, bar_width, prev_h
                )
                prev_grad = QLinearGradient(prev_rect.topLeft(), prev_rect.bottomLeft())
                prev_grad.setColorAt(0.0, QColor("#64748B"))
                prev_grad.setColorAt(1.0, QColor("#334155"))
                painter.setBrush(QBrush(prev_grad))
                painter.drawPath(_build_top_rounded_rect_path(prev_rect, 5.0))

            if curr_h > 0:
                curr_rect = QRectF(
                    curr_x, plot_rect.bottom() - curr_h, bar_width, curr_h
                )
                if is_hovered:
                    glow_rect = curr_rect.adjusted(-2.5, -2.5, 2.5, 0.0)
                    painter.setBrush(_color_with_alpha("#00F5D4", 55))
                    painter.drawPath(_build_top_rounded_rect_path(glow_rect, 6.0))

                curr_grad = QLinearGradient(curr_rect.topLeft(), curr_rect.bottomLeft())
                curr_grad.setColorAt(0.0, QColor("#00F5D4"))
                curr_grad.setColorAt(0.55, QColor("#06B6D4"))
                curr_grad.setColorAt(1.0, QColor("#3B82F6"))
                painter.setBrush(QBrush(curr_grad))
                painter.drawPath(_build_top_rounded_rect_path(curr_rect, 5.0))

            pct_val = svc.persen_perubahan
            if pct_val > 0:
                pct_text = f"▲ +{pct_val:.0f}%"
                badge_accent = "#10B981"
                badge_text_color = "#34D399"
            elif pct_val < 0:
                pct_text = f"▼ {pct_val:.0f}%"
                badge_accent = "#F43F5E"
                badge_text_color = "#FB7185"
            else:
                pct_text = "0%"
                badge_accent = "#64748B"
                badge_text_color = "#CBD5E1"

            highest_bar_top = plot_rect.bottom() - max(prev_h, curr_h)
            pill_w = min(
                group_width - 6.0,
                float(pct_fm.horizontalAdvance(pct_text)) + 12.0,
            )
            pill_h = 17.0
            pill_y = max(2.0, highest_bar_top - pill_h - 6.0)
            pill_rect = QRectF(center_x - pill_w / 2.0, pill_y, pill_w, pill_h)

            painter.setPen(QPen(_color_with_alpha(badge_accent, 165), 1.0))
            painter.setBrush(_color_with_alpha(badge_accent, 34))
            painter.drawRoundedRect(pill_rect, 8.0, 8.0)

            painter.setFont(pct_font)
            painter.setPen(QColor(badge_text_color))
            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, pct_text)

            painter.setFont(label_font)
            painter.setPen(QColor("#E2E8F0" if is_hovered else "#94A3B8"))
            elided_name = label_fm.elidedText(
                svc.nama_jasa, Qt.TextElideMode.ElideRight, int(group_width - 8.0)
            )
            painter.drawText(
                QRectF(
                    group_left + 4.0,
                    plot_rect.bottom() + 7.0,
                    group_width - 8.0,
                    22.0,
                ),
                Qt.AlignmentFlag.AlignCenter,
                elided_name,
            )


class ServiceComparisonChartWidget(BaseChartCard):
    """Kartu grafik perbandingan pendapatan jasa periode berjalan vs periode lalu."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kartu grafik perbandingan pendapatan jasa.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(
            "Pendapatan Jasa vs Periode Lalu (PoP)",
            parent=parent,
            icon_svg=SVG_SERVICE_COMPARE,
            accent_color="#00F5D4",
        )
        self.add_legend_item("#00F5D4", "Periode Ini")
        self.add_legend_item("#64748B", "Periode Lalu")

        self._canvas = ServiceComparisonCanvas(self)
        self._outer_layout.addWidget(self._canvas, 1)

    def set_data(self, services: list[ServiceComparisonData]) -> None:
        """Menyuntikkan daftar data perbandingan jasa ke dalam grafik.

        Args:
            services: Daftar objek ServiceComparisonData.
        """
        self._canvas.set_services(services)

    def set_empty_state(self, message: str) -> None:
        """Menampilkan pesan keadaan kosong pada grafik perbandingan jasa.

        Args:
            message: Pesan informatif ketika tidak ada transaksi.
        """
        self._canvas.set_empty_message(message)


class RevenueProfitTrendCanvas(QWidget):
    """Kanvas area-line chart neon interaktif untuk tren pendapatan vs laba kotor."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kanvas grafik garis tren pendapatan dan laba kotor.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self._points: list[TrendPointData] = []
        self._empty_message: str | None = None
        self._hovered_index: int = -1
        self._hover_pos = QPointF()
        self._x_positions: list[float] = []
        self._plot_rect = QRectF()
        self.setMinimumHeight(195)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_points(self, points: list[TrendPointData]) -> None:
        """Memperbarui daftar titik deret waktu pada grafik tren.

        Args:
            points: Daftar objek TrendPointData berurutan secara kronologis.
        """
        self._points = list(points)
        self._empty_message = (
            None if self._points else "Belum ada data tren pada periode ini."
        )
        self._hovered_index = -1
        self.update()

    def set_empty_message(self, message: str) -> None:
        """Menampilkan pesan keadaan kosong pada kanvas grafik tren.

        Args:
            message: Teks pesan yang ditampilkan saat data kosong.
        """
        self._points = []
        self._empty_message = message
        self._hovered_index = -1
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Menemukan titik periode terdekat dengan kursor untuk crosshair dan tooltip.

        Args:
            event: Objek QMouseEvent dari Qt.
        """
        pos = event.position()
        self._hover_pos = pos
        if not self._x_positions or not self._plot_rect.contains(pos):
            if self._hovered_index != -1:
                self._hovered_index = -1
                self.update()
            super().mouseMoveEvent(event)
            return

        nearest_idx = min(
            range(len(self._x_positions)),
            key=lambda idx: abs(self._x_positions[idx] - pos.x()),
        )
        if nearest_idx != self._hovered_index or nearest_idx != -1:
            self._hovered_index = nearest_idx
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        """Menghapus crosshair dan tooltip saat kursor keluar dari grafik.

        Args:
            event: Objek QEvent dari Qt.
        """
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar area gradien, kurva neon, titik aktif, crosshair, dan tooltip.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect())

            if self._empty_message is not None or not self._points:
                self._x_positions = []
                msg = self._empty_message or "Belum ada data tren."
                _draw_canvas_empty_state(painter, rect, msg)
                return

            left_margin = 72.0
            right_margin = 22.0
            top_margin = 16.0
            bottom_margin = 32.0

            plot_rect = QRectF(
                left_margin,
                top_margin,
                max(rect.width() - left_margin - right_margin, 60.0),
                max(rect.height() - top_margin - bottom_margin, 50.0),
            )
            self._plot_rect = plot_rect

            max_val = max(
                (max(pt.pendapatan, pt.laba_kotor) for pt in self._points),
                default=0.0,
            )
            nice_max, ticks = compute_nice_scale(max_val, tick_count=4)
            self._draw_grid(painter, plot_rect, left_margin, nice_max, ticks)

            rev_coords, profit_coords = self._compute_series_coords(plot_rect, nice_max)
            self._x_positions = [coord.x() for coord in rev_coords]

            self._draw_area_and_line(
                painter,
                rev_coords,
                plot_rect,
                "#38BDF8",
                "#818CF8",
            )
            self._draw_area_and_line(
                painter,
                profit_coords,
                plot_rect,
                "#00F5D4",
                "#10B981",
            )

            if 0 <= self._hovered_index < len(self._points):
                hover_x = rev_coords[self._hovered_index].x()
                crosshair_pen = QPen(
                    _color_with_alpha("#38BDF8", 145), 1.2, Qt.PenStyle.DashLine
                )
                painter.setPen(crosshair_pen)
                painter.drawLine(
                    QPointF(hover_x, plot_rect.top()),
                    QPointF(hover_x, plot_rect.bottom()),
                )

            self._draw_nodes(painter, rev_coords, "#38BDF8")
            self._draw_nodes(painter, profit_coords, "#00F5D4")
            self._draw_x_labels(painter, plot_rect, rev_coords)

            if 0 <= self._hovered_index < len(self._points):
                active_pt = self._points[self._hovered_index]
                margin_pct = (
                    (active_pt.laba_kotor / active_pt.pendapatan) * 100.0
                    if active_pt.pendapatan > 0
                    else 0.0
                )
                anchor = QPointF(
                    rev_coords[self._hovered_index].x(),
                    min(
                        rev_coords[self._hovered_index].y(),
                        profit_coords[self._hovered_index].y(),
                    ),
                )
                _draw_floating_tooltip(
                    painter,
                    rect,
                    anchor,
                    f"Periode: {active_pt.label_periode}",
                    [
                        ("Pendapatan", format_rupiah(active_pt.pendapatan), "#38BDF8"),
                        ("Laba Kotor", format_rupiah(active_pt.laba_kotor), "#00F5D4"),
                        ("Margin Laba", f"{margin_pct:.1f}%", "#A855F7"),
                    ],
                )
        finally:
            painter.end()

    def _draw_grid(
        self,
        painter: QPainter,
        plot_rect: QRectF,
        left_margin: float,
        nice_max: float,
        ticks: list[float],
    ) -> None:
        """Menggambar garis bantu horizontal dan label nilai pada sumbu Y.

        Args:
            painter: Instance QPainter aktif.
            plot_rect: Area plot grafik.
            left_margin: Ruang margin kiri untuk label nominal.
            nice_max: Nilai maksimum sumbu Y.
            ticks: Daftar angka tick sumbu Y.
        """
        axis_font = QFont()
        axis_font.setPointSize(8)
        painter.setFont(axis_font)

        grid_pen = QPen(QColor("#1E2E4A"), 1.0, Qt.PenStyle.DashLine)
        base_pen = QPen(QColor("#334155"), 1.2, Qt.PenStyle.SolidLine)

        for tick in ticks:
            ratio = tick / nice_max if nice_max > 0 else 0.0
            y_pos = plot_rect.bottom() - ratio * plot_rect.height()
            painter.setPen(base_pen if tick == 0 else grid_pen)
            painter.drawLine(
                QPointF(plot_rect.left(), y_pos), QPointF(plot_rect.right(), y_pos)
            )
            painter.setPen(QColor("#94A3B8"))
            painter.drawText(
                QRectF(0.0, y_pos - 8.0, left_margin - 10.0, 16.0),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                format_compact_rupiah(tick),
            )

    def _compute_series_coords(
        self,
        plot_rect: QRectF,
        nice_max: float,
    ) -> tuple[list[QPointF], list[QPointF]]:
        """Menghitung koordinat layar untuk seri Pendapatan dan seri Laba Kotor.

        Args:
            plot_rect: Area plot grafik.
            nice_max: Nilai maksimum skala sumbu Y.

        Returns:
            Tuple berisi daftar titik koordinat pendapatan dan daftar koordinat laba kotor.
        """
        n_points = len(self._points)
        rev_coords: list[QPointF] = []
        profit_coords: list[QPointF] = []

        for idx, pt in enumerate(self._points):
            if n_points == 1:
                x_pos = plot_rect.center().x()
            else:
                x_pos = plot_rect.left() + (idx / (n_points - 1)) * plot_rect.width()

            rev_y = plot_rect.bottom() - (
                (pt.pendapatan / nice_max) * plot_rect.height()
                if nice_max > 0
                else 0.0
            )
            profit_y = plot_rect.bottom() - (
                (pt.laba_kotor / nice_max) * plot_rect.height()
                if nice_max > 0
                else 0.0
            )
            rev_coords.append(QPointF(x_pos, rev_y))
            profit_coords.append(QPointF(x_pos, profit_y))

        return rev_coords, profit_coords

    def _draw_area_and_line(
        self,
        painter: QPainter,
        coords: list[QPointF],
        plot_rect: QRectF,
        start_hex: str,
        end_hex: str,
    ) -> None:
        """Menggambar area gradien transparan serta garis neon bercahaya untuk satu seri.

        Args:
            painter: Instance QPainter aktif.
            coords: Daftar koordinat titik seri.
            plot_rect: Area plot grafik.
            start_hex: Warna neon utama seri.
            end_hex: Warna gradasi ujung seri.
        """
        if len(coords) <= 1:
            return

        curve_path = _build_smooth_curve_path(
            coords, plot_rect.top(), plot_rect.bottom()
        )

        area_path = QPainterPath(curve_path)
        area_path.lineTo(QPointF(coords[-1].x(), plot_rect.bottom()))
        area_path.lineTo(QPointF(coords[0].x(), plot_rect.bottom()))
        area_path.closeSubpath()

        fill_grad = QLinearGradient(
            QPointF(0.0, plot_rect.top()), QPointF(0.0, plot_rect.bottom())
        )
        fill_grad.setColorAt(0.0, _color_with_alpha(start_hex, 72))
        fill_grad.setColorAt(0.75, _color_with_alpha(end_hex, 18))
        fill_grad.setColorAt(1.0, _color_with_alpha(end_hex, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(fill_grad))
        painter.drawPath(area_path)

        glow_pen = QPen(
            _color_with_alpha(start_hex, 62),
            6.5,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(glow_pen)
        painter.drawPath(curve_path)

        line_grad = QLinearGradient(
            QPointF(plot_rect.left(), 0.0), QPointF(plot_rect.right(), 0.0)
        )
        line_grad.setColorAt(0.0, QColor(start_hex))
        line_grad.setColorAt(1.0, QColor(end_hex))
        stroke_pen = QPen(
            QBrush(line_grad),
            2.6,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(stroke_pen)
        painter.drawPath(curve_path)

    def _draw_nodes(
        self,
        painter: QPainter,
        coords: list[QPointF],
        color_hex: str,
    ) -> None:
        """Menggambar titik penanda data bercahaya beserta penekanan pada titik aktif.

        Args:
            painter: Instance QPainter aktif.
            coords: Daftar koordinat titik seri.
            color_hex: Warna neon penanda seri.
        """
        for idx, coord in enumerate(coords):
            is_active = idx == self._hovered_index
            if is_active:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(_color_with_alpha(color_hex, 70))
                painter.drawEllipse(coord, 9.0, 9.0)
                painter.setPen(QPen(QColor("#F8FAFC"), 2.0))
                painter.setBrush(QColor(color_hex))
                painter.drawEllipse(coord, 5.0, 5.0)
            else:
                painter.setPen(QPen(QColor(color_hex), 2.0))
                painter.setBrush(QColor("#0B1224"))
                painter.drawEllipse(coord, 3.6, 3.6)

    def _draw_x_labels(
        self,
        painter: QPainter,
        plot_rect: QRectF,
        rev_coords: list[QPointF],
    ) -> None:
        """Menggambar label periode adaptif di sepanjang sumbu X.

        Args:
            painter: Instance QPainter aktif.
            plot_rect: Area plot grafik.
            rev_coords: Koordinat X acuan tiap titik periode.
        """
        n_points = len(self._points)
        max_labels = max(2, int(plot_rect.width() // 78))
        step = max(1, math.ceil(n_points / max_labels))

        axis_font = QFont()
        axis_font.setPointSize(8)
        axis_font.setWeight(QFont.Weight.Medium)
        painter.setFont(axis_font)

        for idx, pt in enumerate(self._points):
            is_last = idx == n_points - 1
            is_active = idx == self._hovered_index
            if idx % step != 0 and not is_last and not is_active:
                continue
            x_center = rev_coords[idx].x()
            painter.setPen(QColor("#38BDF8" if is_active else "#94A3B8"))
            label_rect = QRectF(x_center - 38.0, plot_rect.bottom() + 7.0, 76.0, 20.0)
            painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, pt.label_periode)


class RevenueProfitTrendChartWidget(BaseChartCard):
    """Kartu grafik garis untuk membandingkan tren pendapatan dan laba kotor."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kartu grafik Tren Pendapatan vs Laba Kotor.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(
            "Tren Pendapatan vs Laba Kotor",
            parent=parent,
            icon_svg=SVG_TREND_WAVE,
            accent_color="#38BDF8",
        )
        self.add_legend_item("#38BDF8", "Pendapatan")
        self.add_legend_item("#00F5D4", "Laba Kotor")

        self._canvas = RevenueProfitTrendCanvas(self)
        self._outer_layout.addWidget(self._canvas, 1)

    def set_data(self, points: list[TrendPointData]) -> None:
        """Menyuntikkan daftar titik data tren ke dalam grafik.

        Args:
            points: Daftar objek TrendPointData.
        """
        self._canvas.set_points(points)

    def set_empty_state(self, message: str) -> None:
        """Menampilkan pesan keadaan kosong pada grafik tren.

        Args:
            message: Pesan informatif ketika tidak ada transaksi.
        """
        self._canvas.set_empty_message(message)


class LaporanPenjualanWidget(QWidget):
    """Halaman utama Laporan Penjualan dan Aliran FIFO yang modular dan siap integrasi.

    Signals:
        filter_changed: Dipancarkan saat filter periode atau tanggal kustom berubah,
            dengan argumen (preset_key, start_date, end_date).
        export_requested: Dipancarkan saat pengguna memilih opsi ekspor laporan,
            dengan argumen format ekspor (pdf atau excel).
    """

    filter_changed = Signal(str, object, object)
    export_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi struktur layout halaman Laporan Penjualan & Aliran FIFO.

        Args:
            parent: Widget induk opsional.
        """
        super().__init__(parent)
        self.setObjectName("LaporanPenjualanWidget")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "QWidget#LaporanPenjualanWidget { background-color: #080E1D; border: none; }"
        )

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(18, 16, 18, 14)
        root_layout.setSpacing(14)

        self.header_widget = FilterHeaderWidget(self)
        self.header_widget.filter_changed.connect(self.filter_changed.emit)
        self.header_widget.export_requested.connect(self.export_requested.emit)
        root_layout.addWidget(self.header_widget)

        main_content_layout = QHBoxLayout()
        main_content_layout.setContentsMargins(0, 0, 0, 0)
        main_content_layout.setSpacing(14)

        kpi_panel = self._build_kpi_panel()
        charts_panel = self._build_charts_panel()

        main_content_layout.addWidget(kpi_panel, 28)
        main_content_layout.addWidget(charts_panel, 72)
        root_layout.addLayout(main_content_layout, 1)

        footer_frame = self._build_footer_bar()
        root_layout.addWidget(footer_frame)

    def _build_kpi_panel(self) -> QWidget:
        """Menyusun panel kiri berisi 4 kartu KPI berwarna neon dengan ikon SVG.

        Returns:
            Widget kontainer berisi empat kartu ringkasan KPI.
        """
        kpi_panel = QWidget(self)
        kpi_panel.setStyleSheet("background: transparent; border: none;")
        kpi_panel.setMinimumWidth(260)
        kpi_layout = QVBoxLayout(kpi_panel)
        kpi_layout.setContentsMargins(0, 0, 0, 0)
        kpi_layout.setSpacing(12)

        self.card_total_penjualan = MetricCardWidget(
            title="Total Penjualan",
            parent=kpi_panel,
            accent_start="#06B6D4",
            accent_end="#3B82F6",
            icon_svg=SVG_REVENUE,
        )
        self.card_hpp_fifo = MetricCardWidget(
            title="HPP (FIFO)",
            parent=kpi_panel,
            accent_start="#F59E0B",
            accent_end="#F97316",
            icon_svg=SVG_FIFO_LAYERS,
        )
        self.card_laba_kotor = MetricCardWidget(
            title="Laba Kotor",
            parent=kpi_panel,
            accent_start="#10B981",
            accent_end="#00F5D4",
            icon_svg=SVG_GROSS_PROFIT,
        )
        self.card_nilai_stok = MetricCardWidget(
            title="Nilai Item dalam Stok (FIFO)",
            badge_text="Posisi Stok Saat Ini (Real-time)",
            is_realtime_accent=True,
            parent=kpi_panel,
            accent_start="#A855F7",
            accent_end="#EC4899",
            icon_svg=SVG_STOCK_CUBE,
        )

        kpi_layout.addWidget(self.card_total_penjualan, 1)
        kpi_layout.addWidget(self.card_hpp_fifo, 1)
        kpi_layout.addWidget(self.card_laba_kotor, 1)
        kpi_layout.addWidget(self.card_nilai_stok, 1)
        return kpi_panel

    def _build_charts_panel(self) -> QWidget:
        """Menyusun panel kanan berisi grid 2 baris untuk ketiga grafik analitik.

        Returns:
            Widget kontainer berisi grafik Item Terlaris, Jasa PoP, dan Tren Laba.
        """
        charts_panel = QWidget(self)
        charts_panel.setStyleSheet("background: transparent; border: none;")
        charts_layout = QVBoxLayout(charts_panel)
        charts_layout.setContentsMargins(0, 0, 0, 0)
        charts_layout.setSpacing(14)

        top_charts_layout = QHBoxLayout()
        top_charts_layout.setContentsMargins(0, 0, 0, 0)
        top_charts_layout.setSpacing(14)

        self.chart_top_selling = TopSellingChartWidget(charts_panel)
        self.chart_service_comparison = ServiceComparisonChartWidget(charts_panel)

        top_charts_layout.addWidget(self.chart_top_selling, 1)
        top_charts_layout.addWidget(self.chart_service_comparison, 1)

        self.chart_trend = RevenueProfitTrendChartWidget(charts_panel)

        charts_layout.addLayout(top_charts_layout, 1)
        charts_layout.addWidget(self.chart_trend, 1)
        return charts_panel

    def _build_footer_bar(self) -> QFrame:
        """Menyusun bilah status bawah bergaya kapsul gelap dengan ikon SVG.

        Returns:
            Objek QFrame bilah footer berisi mode inventaris dan waktu pembaruan.
        """
        footer_frame = QFrame(self)
        footer_frame.setObjectName("ReportFooter")
        footer_frame.setStyleSheet(
            """
            QFrame#ReportFooter {
                background-color: #101A2E;
                border: 1px solid #1E2E4A;
                border-radius: 10px;
            }
            """
        )
        footer_layout = QHBoxLayout(footer_frame)
        footer_layout.setContentsMargins(14, 8, 14, 8)
        footer_layout.setSpacing(8)

        footer_font = QFont()
        footer_font.setPointSize(8)
        footer_font.setWeight(QFont.Weight.DemiBold)

        fifo_icon = QLabel(footer_frame)
        fifo_icon.setFixedSize(15, 15)
        fifo_icon.setStyleSheet("border: none; background: transparent;")
        fifo_icon.setPixmap(
            render_svg_pixmap(
                SVG_FIFO_LAYERS.replace("{color}", "#00F5D4"),
                size=14,
            )
        )
        footer_layout.addWidget(fifo_icon)

        self.mode_label = QLabel("Mode Inventaris: FIFO", footer_frame)
        self.mode_label.setFont(footer_font)
        self.mode_label.setStyleSheet(
            "color: #CBD5E1; border: none; background: transparent;"
        )
        footer_layout.addWidget(self.mode_label)

        footer_layout.addStretch(1)

        clock_icon = QLabel(footer_frame)
        clock_icon.setFixedSize(15, 15)
        clock_icon.setStyleSheet("border: none; background: transparent;")
        clock_icon.setPixmap(
            render_svg_pixmap(
                SVG_CLOCK.replace("{color}", "#38BDF8"),
                size=14,
            )
        )
        footer_layout.addWidget(clock_icon)

        self.last_updated_label = QLabel("Terakhir Diperbarui: -", footer_frame)
        self.last_updated_label.setFont(footer_font)
        self.last_updated_label.setStyleSheet(
            "color: #94A3B8; border: none; background: transparent;"
        )
        footer_layout.addWidget(self.last_updated_label)

        return footer_frame

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar halaman gelap bergradasi halus dengan pendaran ambien.

        Args:
            event: Objek QPaintEvent dari Qt.
        """
        super().paintEvent(event)
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = QRectF(self.rect())

            base_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            base_grad.setColorAt(0.0, QColor("#080E1D"))
            base_grad.setColorAt(0.55, QColor("#0B1325"))
            base_grad.setColorAt(1.0, QColor("#0F172A"))
            painter.fillRect(rect, QBrush(base_grad))

            top_left_glow = QRadialGradient(
                QPointF(rect.left() + 120.0, rect.top() + 80.0),
                max(rect.width() * 0.35, 220.0),
            )
            top_left_glow.setColorAt(0.0, _color_with_alpha("#06B6D4", 24))
            top_left_glow.setColorAt(1.0, _color_with_alpha("#06B6D4", 0))
            painter.fillRect(rect, QBrush(top_left_glow))

            bottom_right_glow = QRadialGradient(
                QPointF(rect.right() - 140.0, rect.bottom() - 80.0),
                max(rect.width() * 0.35, 220.0),
            )
            bottom_right_glow.setColorAt(0.0, _color_with_alpha("#A855F7", 24))
            bottom_right_glow.setColorAt(1.0, _color_with_alpha("#A855F7", 0))
            painter.fillRect(rect, QBrush(bottom_right_glow))
        finally:
            painter.end()

    def set_summary_data(self, data: SummaryReportData) -> None:
        """Memperbarui seluruh angka ringkasan KPI pada kolom kiri.

        Args:
            data: Objek SummaryReportData berisi total penjualan, HPP, laba kotor,
                dan nilai stok real-time.
        """
        self.card_total_penjualan.set_value(format_rupiah(data.total_penjualan))
        self.card_hpp_fifo.set_value(format_rupiah(data.hpp_fifo))
        self.card_laba_kotor.set_value(format_rupiah(data.laba_kotor))
        self.card_nilai_stok.set_value(format_rupiah(data.nilai_stok_realtime))

    def set_top_items_data(self, items: list[TopItemData]) -> None:
        """Memperbarui grafik horizontal bar chart item paling laris.

        Args:
            items: Daftar objek TopItemData.
        """
        self.chart_top_selling.set_data(items)

    def set_service_comparison_data(self, services: list[ServiceComparisonData]) -> None:
        """Memperbarui grafik perbandingan pendapatan jasa periode ini vs sebelumnya.

        Args:
            services: Daftar objek ServiceComparisonData.
        """
        self.chart_service_comparison.set_data(services)

    def set_trend_data(self, points: list[TrendPointData]) -> None:
        """Memperbarui grafik garis tren pendapatan vs laba kotor.

        Args:
            points: Daftar objek TrendPointData.
        """
        self.chart_trend.set_data(points)

    def set_last_updated(self, timestamp_text: str) -> None:
        """Memperbarui stempel waktu pembaruan terakhir pada footer.

        Args:
            timestamp_text: Teks waktu pembaruan yang siap ditampilkan.
        """
        self.last_updated_label.setText(f"Terakhir Diperbarui: {timestamp_text}")

    def set_empty_state(self, message: str) -> None:
        """Mengatur seluruh grafik ke tampilan kosong saat tidak ada transaksi.

        Args:
            message: Pesan informatif yang ditampilkan di setiap area grafik.
        """
        self.chart_top_selling.set_empty_state(message)
        self.chart_service_comparison.set_empty_state(message)
        self.chart_trend.set_empty_state(message)


class LaporanPenjualanWindow(FramelessMainWindow):
    """Jendela frameless mandiri yang membungkus LaporanPenjualanWidget.

    Mengintegrasikan CustomTitleBar dari customwindowtitlebar.py dengan
    halaman Laporan Penjualan & Aliran FIFO.

    Attributes:
        page: Instance LaporanPenjualanWidget sebagai konten utama jendela.
    """

    def __init__(
        self,
        icon_config: TitleBarIconConfig | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi LaporanPenjualanWindow beserta halaman laporan.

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
            page_title="Laporan Penjualan & Aliran FIFO",
            parent=parent,
        )
        self.resize(1240, 740)
        self.page = LaporanPenjualanWidget(self)
        self.set_content_widget(self.page)


def main() -> int:
    """Menjalankan pratinjau mandiri halaman Laporan Penjualan & Aliran FIFO.

    Returns:
        Kode keluar proses aplikasi Qt.
    """
    app = QApplication(sys.argv)
    window = LaporanPenjualanWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())