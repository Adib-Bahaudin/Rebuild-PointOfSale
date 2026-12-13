"""Modul backend untuk halaman Laporan Penjualan dan Aliran FIFO.

Menyediakan layanan query SQLite/SQLCipher untuk metrik penjualan, HPP FIFO,
nilai stok real-time, item terlaris, perbandingan jasa PoP, tren pendapatan,
serta ekspor laporan ke format PDF dan Excel (.xlsx).
"""

from __future__ import annotations

import html
import importlib
import logging
import xml.sax.saxutils as xml_utils
import zipfile
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from PySide6.QtCore import QMarginsF, QObject, Signal
from PySide6.QtGui import QPageLayout, QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrinter
from sqlcipher3 import dbapi2 as sqlite3

from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection
from ui.laporan_penjualan import (
    ServiceComparisonData,
    SummaryReportData,
    TopItemData,
    TrendPointData,
    format_quantity,
    format_rupiah,
)

logger = logging.getLogger(__name__)

_MONTH_ABBR_ID: dict[int, str] = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}


@dataclass(frozen=True)
class LaporanDateRange:
    """Menyimpan rentang tanggal periode aktif dan periode pembanding dinamis.

    Attributes:
        preset_key: Kunci preset filter aktif (today, 7d, month, atau custom).
        start_date: Tanggal awal periode aktif.
        end_date: Tanggal akhir periode aktif.
        previous_start: Tanggal awal periode pembanding berdurasi setara.
        previous_end: Tanggal akhir periode pembanding berdurasi setara.
    """

    preset_key: str
    start_date: date
    end_date: date
    previous_start: date
    previous_end: date


@dataclass(frozen=True)
class LaporanSnapshot:
    """Paket lengkap hasil query laporan untuk satu periode terpilih.

    Attributes:
        date_range: Rentang tanggal periode aktif dan pembanding.
        summary: Data ringkasan KPI penjualan, HPP FIFO, laba kotor, dan stok.
        top_items: Daftar produk terlaris beserta omzet dan satuan dasarnya.
        service_comparisons: Daftar perbandingan pendapatan jasa antarperiode.
        trend_points: Deret titik tren pendapatan dan laba kotor.
        generated_at_text: Stempel waktu pembuatan laporan terformat.
        has_transactions: Penanda apakah terdapat transaksi pada periode aktif.
    """

    date_range: LaporanDateRange
    summary: SummaryReportData
    top_items: list[TopItemData]
    service_comparisons: list[ServiceComparisonData]
    trend_points: list[TrendPointData]
    generated_at_text: str
    has_transactions: bool


def _format_short_date_id(target_date: date) -> str:
    """Memformat objek date menjadi string singkat berbahasa Indonesia.

    Args:
        target_date: Tanggal yang akan diformat.

    Returns:
        String tanggal seperti 29 Nov 2026.
    """
    month_name = _MONTH_ABBR_ID.get(target_date.month, str(target_date.month))
    return f"{target_date.day} {month_name} {target_date.year}"


def _format_timestamp_id(dt: datetime) -> str:
    """Memformat stempel waktu datetime menjadi string tampilan footer laporan.

    Args:
        dt: Objek datetime lokal.

    Returns:
        String waktu terformat seperti 29 Nov 2026, 16:45 WIB.
    """
    month_name = _MONTH_ABBR_ID.get(dt.month, str(dt.month))
    return f"{dt.day} {month_name} {dt.year}, {dt:%H:%M} WIB"


class LaporanRepository:
    """Repositori pembacaan data laporan penjualan dan aliran FIFO dari SQLite."""

    _VALID_SALE_FILTER: str = (
        "UPPER(COALESCE(s.status, 'COMPLETED')) NOT IN ('CANCELLED', 'VOID')"
    )

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi repositori dengan lokasi file database target.

        Args:
            db_path: Path file database SQLite. Default menggunakan DEFAULT_DB_PATH.
        """
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    def _connect(self) -> sqlite3.Connection:
        """Membuka koneksi SQLite/SQLCipher read-friendly untuk query laporan.

        Returns:
            Objek koneksi database aktif dengan row_factory aktif.
        """
        return create_sqlite_connection(
            self.db_path,
            require_exists=True,
            row_factory=True,
            foreign_keys=True,
            wal_mode=True,
        )

    def fetch_snapshot(self, date_range: LaporanDateRange) -> LaporanSnapshot:
        """Mengambil seluruh data laporan penjualan dan FIFO untuk rentang tanggal.

        Args:
            date_range: Rentang tanggal periode aktif dan pembanding.

        Returns:
            Objek LaporanSnapshot lengkap untuk ditampilkan pada UI dan ekspor.
        """
        start_str = date_range.start_date.isoformat()
        end_str = date_range.end_date.isoformat()
        prev_start_str = date_range.previous_start.isoformat()
        prev_end_str = date_range.previous_end.isoformat()

        with closing(self._connect()) as conn:
            tx_count = self._query_transaction_count(conn, start_str, end_str)
            total_sales = self._query_total_sales(conn, start_str, end_str)
            hpp_fifo = self._query_hpp_fifo(conn, start_str, end_str)
            realtime_stock = self._query_realtime_stock_value(conn)

            summary = SummaryReportData(
                total_penjualan=total_sales,
                hpp_fifo=hpp_fifo,
                laba_kotor=total_sales - hpp_fifo,
                nilai_stok_realtime=realtime_stock,
            )

            top_items = self._query_top_items(conn, start_str, end_str)
            service_comparisons = self._query_service_comparisons(
                conn, start_str, end_str, prev_start_str, prev_end_str
            )
            trend_points = self._query_trend_points(conn, date_range)

        now_text = _format_timestamp_id(datetime.now())
        return LaporanSnapshot(
            date_range=date_range,
            summary=summary,
            top_items=top_items,
            service_comparisons=service_comparisons,
            trend_points=trend_points,
            generated_at_text=now_text,
            has_transactions=tx_count > 0,
        )

    def _query_transaction_count(
        self,
        conn: sqlite3.Connection,
        start_str: str,
        end_str: str,
    ) -> int:
        """Menghitung jumlah transaksi penjualan valid dalam rentang tanggal."""
        row = conn.execute(
            f"""
            SELECT COUNT(*) AS cnt
            FROM sales s
            WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
              AND {self._VALID_SALE_FILTER}
            """,
            (start_str, end_str),
        ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def _query_total_sales(
        self,
        conn: sqlite3.Connection,
        start_str: str,
        end_str: str,
    ) -> float:
        """Menghitung total nominal penjualan dalam rentang tanggal."""
        row = conn.execute(
            f"""
            SELECT COALESCE(SUM(s.total), 0) AS total_sales
            FROM sales s
            WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
              AND {self._VALID_SALE_FILTER}
            """,
            (start_str, end_str),
        ).fetchone()
        return float(row["total_sales"]) if row is not None else 0.0

    def _query_hpp_fifo(
        self,
        conn: sqlite3.Connection,
        start_str: str,
        end_str: str,
    ) -> float:
        """Menghitung total Harga Pokok Penjualan dari alokasi layer FIFO."""
        row = conn.execute(
            f"""
            SELECT COALESCE(SUM(sia.subtotal_cost), 0) AS total_hpp
            FROM stock_issue_allocations sia
            JOIN stock_movements sm ON sm.id = sia.stock_movement_id
            LEFT JOIN sale_details sd ON sd.id = sm.sale_detail_id
            LEFT JOIN sale_detail_materials sdm ON sdm.id = sm.sale_detail_material_id
            LEFT JOIN sale_details sd_mat ON sd_mat.id = sdm.sale_detail_id
            JOIN sales s ON s.id = COALESCE(sd.sale_id, sd_mat.sale_id)
            WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
              AND {self._VALID_SALE_FILTER}
            """,
            (start_str, end_str),
        ).fetchone()
        return float(row["total_hpp"]) if row is not None else 0.0

    @staticmethod
    def _query_realtime_stock_value(conn: sqlite3.Connection) -> float:
        """Menghitung nilai total persediaan aktif saat ini berdasarkan layer FIFO."""
        row = conn.execute(
            """
            SELECT COALESCE(SUM(il.remaining_qty * il.unit_cost), 0) AS stock_value
            FROM inventory_layers il
            WHERE il.remaining_qty > 0
            """
        ).fetchone()
        return float(row["stock_value"]) if row is not None else 0.0

    def _query_top_items(
        self,
        conn: sqlite3.Connection,
        start_str: str,
        end_str: str,
    ) -> list[TopItemData]:
        """Mengambil daftar item paling laris diurutkan berdasarkan total omzet."""
        rows = conn.execute(
            f"""
            SELECT
                i.name AS item_name,
                COALESCE(u.symbol, u.name, 'pcs') AS base_unit,
                COALESCE(SUM(sd.subtotal), 0) AS total_omzet,
                COALESCE(
                    SUM(COALESCE(sd.base_quantity, sd.quantity * COALESCE(sd.conversion_qty, 1))),
                    0
                ) AS total_qty
            FROM sale_details sd
            JOIN sales s ON s.id = sd.sale_id
            JOIN items i ON i.id = sd.item_id
            LEFT JOIN units u ON u.id = i.base_unit_id
            WHERE sd.line_type = 'ITEM'
              AND sd.item_id IS NOT NULL
              AND date(s.sale_date) BETWEEN date(?) AND date(?)
              AND {self._VALID_SALE_FILTER}
            GROUP BY i.id, i.name, base_unit
            ORDER BY total_omzet DESC
            LIMIT 6
            """,
            (start_str, end_str),
        ).fetchall()

        return [
            TopItemData(
                nama_item=str(row["item_name"]),
                total_omzet=float(row["total_omzet"]),
                total_qty=float(row["total_qty"]),
                satuan_dasar=str(row["base_unit"]),
            )
            for row in rows
        ]

    def _query_service_comparisons(
        self,
        conn: sqlite3.Connection,
        start_str: str,
        end_str: str,
        prev_start_str: str,
        prev_end_str: str,
    ) -> list[ServiceComparisonData]:
        """Mengambil perbandingan pendapatan jasa periode aktif vs periode lalu."""
        rows = conn.execute(
            f"""
            SELECT
                COALESCE(svc.name, sd.description) AS service_name,
                COALESCE(
                    SUM(
                        CASE
                            WHEN date(s.sale_date) BETWEEN date(?) AND date(?)
                            THEN sd.subtotal
                            ELSE 0
                        END
                    ),
                    0
                ) AS current_rev,
                COALESCE(
                    SUM(
                        CASE
                            WHEN date(s.sale_date) BETWEEN date(?) AND date(?)
                            THEN sd.subtotal
                            ELSE 0
                        END
                    ),
                    0
                ) AS previous_rev
            FROM sale_details sd
            JOIN sales s ON s.id = sd.sale_id
            LEFT JOIN services svc ON svc.id = sd.service_id
            WHERE sd.line_type = 'SERVICE'
              AND date(s.sale_date) BETWEEN date(?) AND date(?)
              AND {self._VALID_SALE_FILTER}
            GROUP BY service_name
            HAVING current_rev > 0 OR previous_rev > 0
            ORDER BY current_rev DESC, previous_rev DESC
            LIMIT 6
            """,
            (
                start_str,
                end_str,
                prev_start_str,
                prev_end_str,
                prev_start_str,
                end_str,
            ),
        ).fetchall()

        results: list[ServiceComparisonData] = []
        for row in rows:
            curr = float(row["current_rev"])
            prev = float(row["previous_rev"])
            if prev > 0:
                pct = ((curr - prev) / prev) * 100.0
            elif curr > 0:
                pct = 100.0
            else:
                pct = 0.0
            results.append(
                ServiceComparisonData(
                    nama_jasa=str(row["service_name"]),
                    pendapatan_periode_ini=curr,
                    pendapatan_periode_lalu=prev,
                    persen_perubahan=pct,
                )
            )
        return results

    def _query_trend_points(
        self,
        conn: sqlite3.Connection,
        date_range: LaporanDateRange,
    ) -> list[TrendPointData]:
        """Mengambil titik tren pendapatan dan laba kotor dengan interval adaptif."""
        start_str = date_range.start_date.isoformat()
        end_str = date_range.end_date.isoformat()
        duration_days = (date_range.end_date - date_range.start_date).days + 1

        if duration_days <= 1:
            bucket_expr = (
                "strftime('%H:00', CASE WHEN length(s.sale_date) > 10 "
                "THEN s.sale_date ELSE s.created_at END)"
            )
            mode = "hourly"
        elif duration_days <= 45:
            bucket_expr = "date(s.sale_date)"
            mode = "daily"
        else:
            bucket_expr = "strftime('%Y-%m', s.sale_date)"
            mode = "monthly"

        sales_rows = conn.execute(
            f"""
            SELECT
                {bucket_expr} AS bucket_key,
                COALESCE(SUM(s.total), 0) AS revenue
            FROM sales s
            WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
              AND {self._VALID_SALE_FILTER}
            GROUP BY bucket_key
            ORDER BY bucket_key ASC
            """,
            (start_str, end_str),
        ).fetchall()

        hpp_rows = conn.execute(
            f"""
            SELECT
                {bucket_expr} AS bucket_key,
                COALESCE(SUM(sia.subtotal_cost), 0) AS hpp
            FROM stock_issue_allocations sia
            JOIN stock_movements sm ON sm.id = sia.stock_movement_id
            LEFT JOIN sale_details sd ON sd.id = sm.sale_detail_id
            LEFT JOIN sale_detail_materials sdm ON sdm.id = sm.sale_detail_material_id
            LEFT JOIN sale_details sd_mat ON sd_mat.id = sdm.sale_detail_id
            JOIN sales s ON s.id = COALESCE(sd.sale_id, sd_mat.sale_id)
            WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
              AND {self._VALID_SALE_FILTER}
            GROUP BY bucket_key
            """,
            (start_str, end_str),
        ).fetchall()

        hpp_map: dict[str, float] = {
            str(row["bucket_key"]): float(row["hpp"])
            for row in hpp_rows
            if row["bucket_key"] is not None
        }

        points: list[TrendPointData] = []
        for row in sales_rows:
            raw_key = row["bucket_key"]
            if raw_key is None:
                continue
            key_str = str(raw_key)
            revenue = float(row["revenue"])
            hpp = hpp_map.get(key_str, 0.0)
            label = self._format_bucket_label(key_str, mode)
            points.append(
                TrendPointData(
                    label_periode=label,
                    pendapatan=revenue,
                    laba_kotor=revenue - hpp,
                )
            )
        return points

    @staticmethod
    def _format_bucket_label(bucket_key: str, mode: str) -> str:
        """Mengubah kunci bucket SQL menjadi label sumbu X yang mudah dibaca."""
        if mode == "daily":
            try:
                parsed = date.fromisoformat(bucket_key)
                month_name = _MONTH_ABBR_ID.get(parsed.month, str(parsed.month))
                return f"{parsed.day} {month_name}"
            except ValueError:
                return bucket_key
        if mode == "monthly":
            parts = bucket_key.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                month_num = int(parts[1])
                month_name = _MONTH_ABBR_ID.get(month_num, parts[1])
                return f"{month_name} {parts[0]}"
            return bucket_key
        return bucket_key


class LaporanExporter:
    """Pengekspor paket data LaporanSnapshot ke berkas PDF dan Excel (.xlsx)."""

    def export_pdf(self, output_path: Path, snapshot: LaporanSnapshot) -> Path:
        """Menghasilkan file laporan penjualan & FIFO berformat PDF.

        Args:
            output_path: Lokasi path berkas .pdf tujuan penyimpanan.
            snapshot: Paket data laporan lengkap.

        Returns:
            Path berkas PDF yang telah berhasil disimpan.
        """
        target_path = output_path.with_suffix(".pdf")
        target_path.parent.mkdir(parents=True, exist_ok=True)

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(target_path))
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Portrait)
        printer.setPageMargins(
            QMarginsF(14.0, 14.0, 14.0, 14.0),
            QPageLayout.Unit.Millimeter,
        )

        document = QTextDocument()
        document.setHtml(self._build_pdf_html(snapshot))
        document.print_(printer)
        return target_path

    def export_excel(self, output_path: Path, snapshot: LaporanSnapshot) -> Path:
        """Menghasilkan file laporan penjualan & FIFO berformat Excel (.xlsx).

        Args:
            output_path: Lokasi path berkas .xlsx tujuan penyimpanan.
            snapshot: Paket data laporan lengkap.

        Returns:
            Path berkas Excel yang telah berhasil disimpan.
        """
        target_path = output_path.with_suffix(".xlsx")
        target_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            openpyxl_mod = importlib.import_module("openpyxl")
            self._write_with_openpyxl(openpyxl_mod, target_path, snapshot)
        except ImportError:
            self._write_minimal_xlsx(target_path, snapshot)
        return target_path

    @staticmethod
    def _build_pdf_html(snapshot: LaporanSnapshot) -> str:
        """Menyusun dokumen HTML terstruktur untuk dicetak menjadi PDF."""
        period_text = (
            f"{_format_short_date_id(snapshot.date_range.start_date)} - "
            f"{_format_short_date_id(snapshot.date_range.end_date)}"
        )

        top_rows = (
            "".join(
                f"""
            <tr>
                <td>{html.escape(item.nama_item)}</td>
                <td style="text-align:right;">{html.escape(format_quantity(item.total_qty, item.satuan_dasar))}</td>
                <td style="text-align:right;">{html.escape(format_rupiah(item.total_omzet))}</td>
            </tr>
            """
                for item in snapshot.top_items
            )
            or '<tr><td colspan="3" style="text-align:center;color:#64748B;">Tidak ada data item</td></tr>'
        )

        svc_rows = (
            "".join(
                f"""
            <tr>
                <td>{html.escape(svc.nama_jasa)}</td>
                <td style="text-align:right;">{html.escape(format_rupiah(svc.pendapatan_periode_ini))}</td>
                <td style="text-align:right;">{html.escape(format_rupiah(svc.pendapatan_periode_lalu))}</td>
                <td style="text-align:right;">{svc.persen_perubahan:+.0f}%</td>
            </tr>
            """
                for svc in snapshot.service_comparisons
            )
            or '<tr><td colspan="4" style="text-align:center;color:#64748B;">Tidak ada data jasa</td></tr>'
        )

        trend_rows = (
            "".join(
                f"""
            <tr>
                <td>{html.escape(pt.label_periode)}</td>
                <td style="text-align:right;">{html.escape(format_rupiah(pt.pendapatan))}</td>
                <td style="text-align:right;">{html.escape(format_rupiah(pt.laba_kotor))}</td>
            </tr>
            """
                for pt in snapshot.trend_points
            )
            or '<tr><td colspan="3" style="text-align:center;color:#64748B;">Tidak ada data tren</td></tr>'
        )

        return f"""
        <html>
        <head>
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #0F172A; font-size: 10pt; }}
                h1 {{ font-size: 16pt; margin: 0 0 4px 0; }}
                .meta {{ color: #475569; font-size: 9pt; margin-bottom: 16px; }}
                h2 {{ font-size: 11.5pt; margin: 16px 0 6px 0; color: #1E293B; }}
                table {{ width: 100%; border-collapse: collapse; margin-bottom: 10px; }}
                th, td {{ border: 1px solid #CBD5E1; padding: 6px 8px; font-size: 9pt; }}
                th {{ background-color: #F1F5F9; text-align: left; font-weight: bold; }}
            </style>
        </head>
        <body>
            <h1>Laporan Penjualan &amp; Aliran FIFO</h1>
            <div class="meta">
                Periode: {html.escape(period_text)} | Diperbarui: {html.escape(snapshot.generated_at_text)}
            </div>

            <h2>Ringkasan KPI</h2>
            <table>
                <tr><th>Metrik</th><th style="text-align:right;">Nilai</th></tr>
                <tr><td>Total Penjualan</td><td style="text-align:right;">{html.escape(format_rupiah(snapshot.summary.total_penjualan))}</td></tr>
                <tr><td>HPP (FIFO)</td><td style="text-align:right;">{html.escape(format_rupiah(snapshot.summary.hpp_fifo))}</td></tr>
                <tr><td>Laba Kotor</td><td style="text-align:right;">{html.escape(format_rupiah(snapshot.summary.laba_kotor))}</td></tr>
                <tr><td>Nilai Item dalam Stok (FIFO - Real-time)</td><td style="text-align:right;">{html.escape(format_rupiah(snapshot.summary.nilai_stok_realtime))}</td></tr>
            </table>

            <h2>Item Paling Laris</h2>
            <table>
                <tr>
                    <th>Nama Item</th>
                    <th style="text-align:right;">Qty Terjual</th>
                    <th style="text-align:right;">Total Omzet</th>
                </tr>
                {top_rows}
            </table>

            <h2>Pendapatan Jasa vs Periode Lalu</h2>
            <table>
                <tr>
                    <th>Nama Jasa</th>
                    <th style="text-align:right;">Periode Ini</th>
                    <th style="text-align:right;">Periode Lalu</th>
                    <th style="text-align:right;">Perubahan</th>
                </tr>
                {svc_rows}
            </table>

            <h2>Tren Pendapatan vs Laba Kotor</h2>
            <table>
                <tr>
                    <th>Periode</th>
                    <th style="text-align:right;">Pendapatan</th>
                    <th style="text-align:right;">Laba Kotor</th>
                </tr>
                {trend_rows}
            </table>
        </body>
        </html>
        """

    @staticmethod
    def _build_export_rows(snapshot: LaporanSnapshot) -> list[list[Any]]:
        """Menyusun baris-baris tabel datar untuk ekspor spreadsheet Excel."""
        period_text = (
            f"{_format_short_date_id(snapshot.date_range.start_date)} - "
            f"{_format_short_date_id(snapshot.date_range.end_date)}"
        )
        rows: list[list[Any]] = [
            ["Laporan Penjualan & Aliran FIFO"],
            ["Periode", period_text],
            ["Diperbarui", snapshot.generated_at_text],
            [],
            ["RINGKASAN KPI", "Nilai (Rp)"],
            ["Total Penjualan", round(snapshot.summary.total_penjualan)],
            ["HPP (FIFO)", round(snapshot.summary.hpp_fifo)],
            ["Laba Kotor", round(snapshot.summary.laba_kotor)],
            [
                "Nilai Item dalam Stok (FIFO Real-time)",
                round(snapshot.summary.nilai_stok_realtime),
            ],
            [],
            ["ITEM PALING LARIS", "Qty Terjual", "Satuan", "Total Omzet (Rp)"],
        ]
        for item in snapshot.top_items:
            rows.append(
                [
                    item.nama_item,
                    item.total_qty,
                    item.satuan_dasar,
                    round(item.total_omzet),
                ]
            )

        rows.extend(
            [
                [],
                [
                    "PENDAPATAN JASA (PoP)",
                    "Periode Ini (Rp)",
                    "Periode Lalu (Rp)",
                    "Perubahan (%)",
                ],
            ]
        )
        for svc in snapshot.service_comparisons:
            rows.append(
                [
                    svc.nama_jasa,
                    round(svc.pendapatan_periode_ini),
                    round(svc.pendapatan_periode_lalu),
                    round(svc.persen_perubahan, 1),
                ]
            )

        rows.extend(
            [
                [],
                ["TREN PENDAPATAN VS LABA KOTOR", "Pendapatan (Rp)", "Laba Kotor (Rp)"],
            ]
        )
        for pt in snapshot.trend_points:
            rows.append(
                [
                    pt.label_periode,
                    round(pt.pendapatan),
                    round(pt.laba_kotor),
                ]
            )
        return rows

    def _write_with_openpyxl(
        self,
        openpyxl_mod: Any,
        target_path: Path,
        snapshot: LaporanSnapshot,
    ) -> None:
        """Menulis laporan Excel menggunakan library openpyxl."""
        workbook = openpyxl_mod.Workbook()
        worksheet = workbook.active
        worksheet.title = "Laporan FIFO"
        for row in self._build_export_rows(snapshot):
            worksheet.append(row)
        workbook.save(str(target_path))

    def _write_minimal_xlsx(
        self,
        target_path: Path,
        snapshot: LaporanSnapshot,
    ) -> None:
        """Menulis berkas .xlsx standar OpenXML menggunakan pustaka bawaan Python."""
        rows = self._build_export_rows(snapshot)
        sheet_rows_xml: list[str] = []

        for row_idx, row in enumerate(rows, start=1):
            cells_xml: list[str] = []
            for col_idx, val in enumerate(row, start=1):
                col_ref = self._column_index_to_letter(col_idx) + str(row_idx)
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    cells_xml.append(f'<c r="{col_ref}"><v>{val}</v></c>')
                else:
                    escaped = xml_utils.escape(str(val))
                    cells_xml.append(
                        f'<c r="{col_ref}" t="inlineStr"><is><t>{escaped}</t></is></c>'
                    )
            sheet_rows_xml.append(f'<row r="{row_idx}">{"".join(cells_xml)}</row>')

        sheet_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f"<sheetData>{''.join(sheet_rows_xml)}</sheetData>"
            "</worksheet>"
        )
        workbook_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Laporan FIFO" sheetId="1" r:id="rId1"/></sheets>'
            "</workbook>"
        )
        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>"
        )
        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/>'
            "</Relationships>"
        )
        wb_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/>'
            "</Relationships>"
        )

        with zipfile.ZipFile(target_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("xl/workbook.xml", workbook_xml)
            zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
            zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)

    @staticmethod
    def _column_index_to_letter(index: int) -> str:
        """Mengonversi indeks kolom berbasis 1 menjadi huruf kolom Excel."""
        letters: list[str] = []
        current = index
        while current > 0:
            current, remainder = divmod(current - 1, 26)
            letters.append(chr(65 + remainder))
        return "".join(reversed(letters))


class LaporanBackend(QObject):
    """Pengendali backend laporan penjualan dan aliran FIFO.

    Signals:
        report_loaded: Dipancarkan saat LaporanSnapshot berhasil dimuat.
        export_completed: Dipancarkan saat ekspor selesai membawa (format, path).
        error_occurred: Dipancarkan saat terjadi galat membawa (judul, pesan).
    """

    report_loaded = Signal(object)
    export_completed = Signal(str, str)
    error_occurred = Signal(str, str)

    def __init__(
        self,
        db_path: str | Path | None = None,
        parent: QObject | None = None,
    ) -> None:
        """Menginisialisasi layanan backend laporan penjualan dan FIFO.

        Args:
            db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
            parent: Objek induk QObject opsional.
        """
        super().__init__(parent)
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self._repository = LaporanRepository(self.db_path)
        self._exporter = LaporanExporter()
        self._last_snapshot: LaporanSnapshot | None = None

    @staticmethod
    def resolve_date_range(
        preset_key: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> LaporanDateRange:
        """Menghitung rentang tanggal periode aktif dan pembanding berdurasi setara.

        Args:
            preset_key: Kunci preset periode (today, 7d, month, atau custom).
            start_date: Tanggal mulai opsional untuk mode kustom.
            end_date: Tanggal akhir opsional untuk mode kustom.

        Returns:
            Objek LaporanDateRange yang siap digunakan untuk query laporan.
        """
        today = date.today()
        if preset_key == "today":
            resolved_start = today
            resolved_end = today
        elif preset_key == "month":
            resolved_start = today.replace(day=1)
            resolved_end = today
        elif preset_key == "custom" and start_date is not None and end_date is not None:
            resolved_start = start_date
            resolved_end = end_date
        else:
            resolved_start = today - timedelta(days=6)
            resolved_end = today

        duration_days = max(1, (resolved_end - resolved_start).days + 1)
        prev_end = resolved_start - timedelta(days=1)
        prev_start = prev_end - timedelta(days=duration_days - 1)

        return LaporanDateRange(
            preset_key=preset_key,
            start_date=resolved_start,
            end_date=resolved_end,
            previous_start=prev_start,
            previous_end=prev_end,
        )

    def load_report(
        self,
        preset_key: str = "7d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> LaporanSnapshot | None:
        """Memuat snapshot laporan dari database sesuai filter periode yang dipilih.

        Args:
            preset_key: Kunci preset periode aktif.
            start_date: Tanggal awal untuk mode kustom.
            end_date: Tanggal akhir untuk mode kustom.

        Returns:
            Objek LaporanSnapshot jika berhasil, atau None jika terjadi galat.
        """
        if preset_key == "custom" and start_date is not None and end_date is not None:
            if start_date > end_date:
                self.error_occurred.emit(
                    "Rentang Tanggal Tidak Valid",
                    "Tanggal awal tidak boleh lebih besar daripada tanggal akhir.",
                )
                return None

        date_range = self.resolve_date_range(preset_key, start_date, end_date)
        try:
            snapshot = self._repository.fetch_snapshot(date_range)
        except (sqlite3.Error, FileNotFoundError, OSError) as exc:
            logger.exception("Gagal memuat laporan penjualan FIFO: %s", exc)
            self.error_occurred.emit(
                "Gagal Memuat Laporan",
                f"Terjadi kesalahan saat membaca data laporan: {exc}",
            )
            return None

        self._last_snapshot = snapshot
        self.report_loaded.emit(snapshot)
        return snapshot

    def export_report(self, export_format: str, output_path: Path) -> Path | None:
        """Mengekspor snapshot laporan terakhir ke berkas PDF atau Excel.

        Args:
            export_format: Format ekspor tujuan ('pdf' atau 'excel').
            output_path: Lokasi berkas tujuan penyimpanan.

        Returns:
            Path berkas hasil ekspor jika berhasil, atau None jika gagal.
        """
        if self._last_snapshot is None:
            self.error_occurred.emit(
                "Data Laporan Kosong",
                "Muat laporan terlebih dahulu sebelum mengekspor berkas.",
            )
            return None

        fmt = export_format.strip().lower()
        try:
            if fmt == "pdf":
                saved_path = self._exporter.export_pdf(output_path, self._last_snapshot)
            elif fmt == "excel":
                saved_path = self._exporter.export_excel(
                    output_path, self._last_snapshot
                )
            else:
                self.error_occurred.emit(
                    "Format Tidak Didukung",
                    f"Format ekspor '{export_format}' tidak dikenali.",
                )
                return None
        except OSError as exc:
            logger.exception("Gagal mengekspor laporan (%s): %s", fmt, exc)
            self.error_occurred.emit(
                "Ekspor Gagal",
                f"Tidak dapat menyimpan berkas laporan: {exc}",
            )
            return None

        self.export_completed.emit(fmt, str(saved_path))
        return saved_path
