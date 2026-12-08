"""Modul backend logika bisnis dan akses database halaman Laporan Keuangan.

Modul ini menangani pembacaan rekap arus kas, ringkasan KPI, tren periode,
rekap kategori, rekap metode pembayaran, audit selisih pembayaran, serta
ekspor laporan ke format PDF dan Excel. Seluruh pembacaan data memakai view
rekap ``v_cash_flow`` dan ``v_payment_mismatch`` yang dibuat oleh modul
``initkeuangandatabase`` sehingga mutasi penjualan, pembelian, dan kas manual
selalu konsisten dengan sumber transaksinya.

Konvensi perhitungan pada modul ini:

- Seluruh agregat mengikuti filter aktif secara konsisten: rentang tanggal,
  arah arus kas, jenis aktivitas, sumber transaksi, metode pembayaran, dan
  kata kunci pencarian.
- Saldo awal dan proyeksi saldo akhir adalah posisi kas kumulatif. Keduanya
  dihitung dari seluruh arus kas pada rentang tanggal tanpa dipengaruhi filter
  arah, aktivitas, sumber, metode, maupun pencarian.
- Persentase rekap kategori dihitung terhadap total kategori pada arah yang
  sama, sehingga total porsi arah masuk dan arah keluar masing-masing 100%.
- Transaksi penjualan yang tidak memiliki baris rincian pembayaran dibaca
  dari header penjualan oleh view ``v_cash_flow`` dengan penanda sumber
  ``SALE_HEADER``. Backend menormalkan penanda tersebut menjadi ``SALE``
  agar konsisten dengan pilihan sumber pada antarmuka.

Modul ini murni berisi logika bisnis dan akses database. Modul ini tidak
memuat penghubung sinyal Qt maupun pemanggilan komponen antarmuka, sehingga
lapisan penghubung dapat dibuat terpisah tanpa mengubah isi modul ini.
"""

from __future__ import annotations

import html
import importlib
import logging
import xml.sax.saxutils as xml_utils
import zipfile
from contextlib import closing
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Final, TypedDict

from PySide6.QtCore import QMarginsF, QObject, Signal
from PySide6.QtGui import QGuiApplication, QPageLayout, QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrinter
from sqlcipher3 import dbapi2 as sqlite3

from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection
from ui.laporan_keuangan import (
    ACTIVITY_NON_OPERATIONAL,
    ACTIVITY_OPERATIONAL,
    DIRECTION_IN,
    DIRECTION_OUT,
    GRANULARITY_DAILY,
    GRANULARITY_MONTHLY,
    PAYMENT_METHOD_ALL,
    SOURCE_MANUAL,
    SOURCE_PURCHASE,
    SOURCE_SALE,
    CashFlowRowData,
    CashFlowTrendPoint,
    CategorySummaryData,
    FinanceFilterState,
    FinanceSummaryData,
    PaymentMethodSummaryData,
    PaymentMismatchRowData,
)
from util.helper.formatrupiah import format_rupiah

logger = logging.getLogger(__name__)

SOURCE_SALE_HEADER: Final[str] = "SALE_HEADER"
MAX_TREND_BUCKETS: Final[int] = 400
MAX_EXPORTED_ROWS: Final[int] = 500

_MONTH_ABBR_ID: Final[dict[int, str]] = {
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


class KeuanganPageData(TypedDict):
    """Paket data lengkap untuk memuat ulang halaman Laporan Keuangan.

    Attributes:
        summary: Ringkasan metrik KPI periode terpilih.
        trend_points: Deret titik tren arus kas sesuai granularitas aktif.
        category_summaries: Rekap agregat per kategori arus kas.
        payment_method_summaries: Rekap agregat per metode pembayaran.
        cash_flow_rows: Daftar baris mutasi arus kas yang terfilter.
        payment_mismatches: Daftar temuan selisih pembayaran pada periode.
        payment_methods: Daftar seluruh metode pembayaran yang tersedia.
        generated_at_text: Teks waktu pemuatan data terformat.
        has_transactions: Penanda apakah periode memuat transaksi arus kas.
    """

    summary: FinanceSummaryData
    trend_points: list[CashFlowTrendPoint]
    category_summaries: list[CategorySummaryData]
    payment_method_summaries: list[PaymentMethodSummaryData]
    cash_flow_rows: list[CashFlowRowData]
    payment_mismatches: list[PaymentMismatchRowData]
    payment_methods: list[str]
    generated_at_text: str
    has_transactions: bool


def _format_daily_label(target_date: date) -> str:
    """Memformat tanggal menjadi label harian berbahasa Indonesia.

    Args:
        target_date: Tanggal sumber periode harian.

    Returns:
        Label seperti "01 Des".
    """
    month_name = _MONTH_ABBR_ID.get(target_date.month, str(target_date.month))
    return f"{target_date.day:02d} {month_name}"


def _format_monthly_label(year: int, month: int) -> str:
    """Memformat tahun dan bulan menjadi label bulanan berbahasa Indonesia.

    Args:
        year: Tahun periode bulanan.
        month: Nomor bulan periode bulanan.

    Returns:
        Label seperti "Des 2026".
    """
    month_name = _MONTH_ABBR_ID.get(month, str(month))
    return f"{month_name} {year}"


def _parse_iso_date(raw_value: str, field_label: str) -> date:
    """Mengurai tanggal berformat ISO menjadi objek tanggal.

    Args:
        raw_value: Nilai tanggal mentah berformat ``YYYY-MM-DD``.
        field_label: Nama field untuk menyusun pesan kesalahan.

    Returns:
        Objek tanggal hasil parsing.

    Raises:
        ValueError: Jika nilai tanggal kosong atau formatnya tidak valid.
    """
    cleaned = raw_value.strip()
    if not cleaned:
        raise ValueError(f"{field_label} tidak boleh kosong.")
    try:
        return date.fromisoformat(cleaned)
    except ValueError as error:
        raise ValueError(f"{field_label} tidak valid: {raw_value!r}.") from error


def _resolve_period(filter_state: FinanceFilterState) -> tuple[date, date]:
    """Menentukan rentang tanggal aktif dari state filter antarmuka.

    Args:
        filter_state: State filter lengkap dari halaman laporan keuangan.

    Returns:
        Tuple berisi tanggal awal dan tanggal akhir periode aktif.

    Raises:
        ValueError: Jika tanggal awal atau tanggal akhir tidak valid.
    """
    start_date = _parse_iso_date(filter_state["start_date"], "Tanggal awal")
    end_date = _parse_iso_date(filter_state["end_date"], "Tanggal akhir")
    if end_date < start_date:
        start_date, end_date = end_date, start_date
    return start_date, end_date


def _normalize_granularity(raw_value: str) -> str:
    """Menormalkan nilai granularitas tren menjadi nilai yang valid.

    Args:
        raw_value: Nilai granularitas dari filter antarmuka.

    Returns:
        Nilai ``DAILY`` atau ``MONTHLY``.
    """
    if raw_value == GRANULARITY_MONTHLY:
        return GRANULARITY_MONTHLY
    return GRANULARITY_DAILY


class KeuanganRepository:
    """Lapisan akses database untuk seluruh data halaman Laporan Keuangan.

    Repository ini hanya berkomunikasi dengan view rekap ``v_cash_flow`` dan
    ``v_payment_mismatch``. View tersebut sudah menggabungkan pembayaran
    penjualan, pembayaran pembelian, serta transaksi kas manual sehingga
    backend tidak perlu menggabungkan tabel transaksi secara langsung.

    Attributes:
        db_path: Lokasi file database SQLCipher aplikasi.
    """

    REQUIRED_VIEWS: Final[tuple[str, ...]] = (
        "v_cash_flow",
        "v_payment_mismatch",
    )

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi repository dengan lokasi database target.

        Args:
            db_path: Path file database opsional. Jika None, memakai
                ``DEFAULT_DB_PATH`` dari modul config.
        """
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    def _connect(self) -> sqlite3.Connection:
        """Membuka koneksi SQLCipher baru dengan row factory aktif.

        Returns:
            Koneksi database siap dipakai untuk operasi baca.

        Raises:
            FileNotFoundError: Jika file database belum tersedia.
        """
        return create_sqlite_connection(
            self.db_path,
            require_exists=True,
            row_factory=True,
            foreign_keys=True,
            wal_mode=True,
        )

    def is_ready(self) -> bool:
        """Memeriksa ketersediaan view rekap keuangan yang dibutuhkan halaman.

        Returns:
            True jika seluruh view rekap tersedia, False jika sebaliknya.
        """
        if not self.db_path.exists() or not self.db_path.is_file():
            return False
        try:
            with closing(self._connect()) as conn:
                rows = conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'view'
                        AND name IN ('v_cash_flow', 'v_payment_mismatch');
                    """
                ).fetchall()
                available = {str(row["name"]) for row in rows}
                return set(self.REQUIRED_VIEWS).issubset(available)
        except sqlite3.Error:
            logger.exception("Gagal memverifikasi view rekap keuangan")
            return False

    def _ensure_views(self, conn: sqlite3.Connection) -> None:
        """Memastikan view rekap keuangan tersedia pada koneksi aktif.

        Args:
            conn: Koneksi database aktif.

        Raises:
            RuntimeError: Jika view rekap keuangan belum diinisialisasi.
        """
        rows = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'view'
                AND name IN ('v_cash_flow', 'v_payment_mismatch');
            """
        ).fetchall()
        available = {str(row["name"]) for row in rows}
        missing = [view for view in self.REQUIRED_VIEWS if view not in available]
        if missing:
            raise RuntimeError(
                "Skema rekap keuangan belum tersedia: " + ", ".join(missing)
            )

    @staticmethod
    def _escape_like_pattern(raw_text: str) -> str:
        """Melindungi karakter khusus pada pola pencarian LIKE.

        Args:
            raw_text: Kata kunci pencarian mentah.

        Returns:
            Kata kunci yang aman dipakai pada klausa LIKE.
        """
        escaped = raw_text.replace("\\", "\\\\")
        escaped = escaped.replace("%", "\\%")
        return escaped.replace("_", "\\_")

    def _build_filter_clause(
        self,
        filter_state: FinanceFilterState,
    ) -> tuple[str, list[str]]:
        """Menyusun klausa WHERE dan parameter terikat dari filter antarmuka.

        Args:
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Tuple berisi klausa WHERE dan daftar nilai parameter SQL.

        Raises:
            ValueError: Jika tanggal filter awal atau akhir tidak valid.
        """
        start_date, end_date = _resolve_period(filter_state)
        conditions: list[str] = ["date(transaction_date) BETWEEN ? AND ?"]
        params: list[str] = [start_date.isoformat(), end_date.isoformat()]

        direction = filter_state["direction"]
        if direction in (DIRECTION_IN, DIRECTION_OUT):
            conditions.append("direction = ?")
            params.append(direction)

        activity_type = filter_state["activity_type"]
        if activity_type in (ACTIVITY_OPERATIONAL, ACTIVITY_NON_OPERATIONAL):
            conditions.append("activity_type = ?")
            params.append(activity_type)

        source_type = filter_state["source_type"]
        if source_type == SOURCE_SALE:
            conditions.append(
                f"source_type IN ('{SOURCE_SALE}', '{SOURCE_SALE_HEADER}')"
            )
        elif source_type in (SOURCE_PURCHASE, SOURCE_MANUAL):
            conditions.append("source_type = ?")
            params.append(source_type)

        payment_method = filter_state["payment_method"].strip()
        if payment_method and payment_method != PAYMENT_METHOD_ALL:
            conditions.append("payment_method = ?")
            params.append(payment_method)

        keyword = filter_state["search_query"].strip()
        if keyword:
            pattern = f"%{self._escape_like_pattern(keyword)}%"
            conditions.append(
                "(LOWER(COALESCE(reference_number, '')) LIKE LOWER(?) ESCAPE '\\' "
                "OR LOWER(COALESCE(party_name, '')) LIKE LOWER(?) ESCAPE '\\' "
                "OR LOWER(COALESCE(description, '')) LIKE LOWER(?) ESCAPE '\\')"
            )
            params.extend([pattern, pattern, pattern])

        return " AND ".join(conditions), params

    def _build_mismatch_clause(
        self,
        filter_state: FinanceFilterState,
    ) -> tuple[str, list[str]]:
        """Menyusun klausa WHERE untuk audit selisih pembayaran.

        Args:
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Tuple berisi klausa WHERE dan daftar nilai parameter SQL.

        Raises:
            ValueError: Jika tanggal filter awal atau akhir tidak valid.
        """
        start_date, end_date = _resolve_period(filter_state)
        conditions: list[str] = [
            "date(COALESCE(s.sale_date, p.purchase_date)) BETWEEN ? AND ?"
        ]
        params: list[str] = [start_date.isoformat(), end_date.isoformat()]

        source_type = filter_state["source_type"]
        if source_type == SOURCE_SALE:
            conditions.append("vm.source_type = 'SALE'")
        elif source_type == SOURCE_PURCHASE:
            conditions.append("vm.source_type = 'PURCHASE'")
        elif source_type == SOURCE_MANUAL:
            conditions.append("1 = 0")

        direction = filter_state["direction"]
        if direction == DIRECTION_IN:
            conditions.append("vm.source_type = 'SALE'")
        elif direction == DIRECTION_OUT:
            conditions.append("vm.source_type = 'PURCHASE'")

        payment_method = filter_state["payment_method"].strip()
        if payment_method and payment_method != PAYMENT_METHOD_ALL:
            conditions.append(
                "("
                "(vm.source_type = 'SALE' AND ("
                "s.payment_method = ? "
                "OR EXISTS ("
                "SELECT 1 FROM sale_payments AS sp "
                "WHERE sp.sale_id = s.id AND sp.payment_method = ?"
                ")"
                ")) "
                "OR "
                "(vm.source_type = 'PURCHASE' AND ("
                "p.payment_method = ? "
                "OR EXISTS ("
                "SELECT 1 FROM purchase_payments AS pp "
                "WHERE pp.purchase_id = p.id AND pp.payment_method = ?"
                ")"
                "))"
                ")"
            )
            params.extend(
                [payment_method, payment_method, payment_method, payment_method]
            )

        keyword = filter_state["search_query"].strip()
        if keyword:
            pattern = f"%{self._escape_like_pattern(keyword)}%"
            conditions.append(
                "LOWER(COALESCE(vm.invoice_number, '')) LIKE LOWER(?) ESCAPE '\\'"
            )
            params.append(pattern)

        return " AND ".join(conditions), params

    @staticmethod
    def _fetch_balance(
        conn: sqlite3.Connection,
        start_date: date,
        end_date: date | None,
    ) -> int:
        """Menghitung saldo kas kumulatif pada batas periode tertentu.

        Args:
            conn: Koneksi database aktif.
            start_date: Tanggal awal perhitungan.
            end_date: Tanggal akhir perhitungan, atau None untuk saldo sebelum
                tanggal awal.

        Returns:
            Saldo kas bersih kumulatif dalam satuan Rupiah.
        """
        if end_date is None:
            sql = """
                SELECT COALESCE(SUM(amount_in - amount_out), 0) AS balance
                FROM v_cash_flow
                WHERE date(transaction_date) < ?;
                """
            params: tuple[str, ...] = (start_date.isoformat(),)
        else:
            sql = """
                SELECT COALESCE(SUM(amount_in - amount_out), 0) AS balance
                FROM v_cash_flow
                WHERE date(transaction_date) BETWEEN ? AND ?;
                """
            params = (start_date.isoformat(), end_date.isoformat())
        row = conn.execute(sql, params).fetchone()
        return int(row["balance"]) if row is not None else 0

    def _fetch_summary(
        self,
        conn: sqlite3.Connection,
        filter_state: FinanceFilterState,
    ) -> FinanceSummaryData:
        """Menghitung ringkasan KPI arus kas untuk periode terpilih.

        Args:
            conn: Koneksi database aktif.
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Objek FinanceSummaryData berisi seluruh metrik ringkasan.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
        """
        where_sql, params = self._build_filter_clause(filter_state)
        start_date, end_date = _resolve_period(filter_state)
        row = conn.execute(
            f"""
            SELECT
                COALESCE(SUM(amount_in), 0) AS total_in,
                COALESCE(SUM(amount_out), 0) AS total_out,
                COALESCE(
                    SUM(
                        CASE WHEN activity_type = 'OPERATIONAL'
                            THEN amount_in ELSE 0 END
                    ),
                    0
                ) AS operational_in,
                COALESCE(
                    SUM(
                        CASE WHEN activity_type = 'OPERATIONAL'
                            THEN amount_out ELSE 0 END
                    ),
                    0
                ) AS operational_out,
                COALESCE(
                    SUM(
                        CASE WHEN activity_type = 'NON_OPERATIONAL'
                            THEN amount_in ELSE 0 END
                    ),
                    0
                ) AS non_operational_in,
                COALESCE(
                    SUM(
                        CASE WHEN activity_type = 'NON_OPERATIONAL'
                            THEN amount_out ELSE 0 END
                    ),
                    0
                ) AS non_operational_out,
                COALESCE(
                    SUM(CASE WHEN direction = 'IN' THEN 1 ELSE 0 END),
                    0
                ) AS in_count,
                COALESCE(
                    SUM(CASE WHEN direction = 'OUT' THEN 1 ELSE 0 END),
                    0
                ) AS out_count
            FROM v_cash_flow
            WHERE {where_sql};
            """,
            params,
        ).fetchone()

        total_in = int(row["total_in"]) if row is not None else 0
        total_out = int(row["total_out"]) if row is not None else 0
        operational_in = int(row["operational_in"]) if row is not None else 0
        operational_out = int(row["operational_out"]) if row is not None else 0
        non_operational_in = int(row["non_operational_in"]) if row is not None else 0
        non_operational_out = int(row["non_operational_out"]) if row is not None else 0
        in_count = int(row["in_count"]) if row is not None else 0
        out_count = int(row["out_count"]) if row is not None else 0

        net_cash_flow = total_in - total_out
        opening_balance = self._fetch_balance(conn, start_date, None)
        period_balance = self._fetch_balance(conn, start_date, end_date)
        closing_balance = opening_balance + period_balance
        net_margin_percent = (net_cash_flow / total_in) * 100.0 if total_in > 0 else 0.0

        return FinanceSummaryData(
            total_in=total_in,
            total_out=total_out,
            net_cash_flow=net_cash_flow,
            operational_in=operational_in,
            operational_out=operational_out,
            operational_net=operational_in - operational_out,
            non_operational_in=non_operational_in,
            non_operational_out=non_operational_out,
            non_operational_net=non_operational_in - non_operational_out,
            opening_balance=opening_balance,
            closing_balance=closing_balance,
            in_count=in_count,
            out_count=out_count,
            net_margin_percent=net_margin_percent,
            mismatch_count=0,
        )

    def _fetch_trend_points(
        self,
        conn: sqlite3.Connection,
        filter_state: FinanceFilterState,
    ) -> list[CashFlowTrendPoint]:
        """Mengambil titik tren arus kas sesuai granularitas aktif.

        Args:
            conn: Koneksi database aktif.
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Daftar titik tren yang terurut dari periode terlama ke terbaru.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
        """
        granularity = _normalize_granularity(filter_state["granularity"])
        bucket_expr = (
            "strftime('%Y-%m', transaction_date)"
            if granularity == GRANULARITY_MONTHLY
            else "date(transaction_date)"
        )
        where_sql, params = self._build_filter_clause(filter_state)
        rows = conn.execute(
            f"""
            SELECT
                {bucket_expr} AS period_key,
                COALESCE(SUM(amount_in), 0) AS total_in,
                COALESCE(SUM(amount_out), 0) AS total_out
            FROM v_cash_flow
            WHERE {where_sql}
            GROUP BY period_key
            ORDER BY period_key ASC;
            """,
            params,
        ).fetchall()

        totals: dict[str, tuple[int, int]] = {
            str(row["period_key"]): (int(row["total_in"]), int(row["total_out"]))
            for row in rows
        }
        return self._build_trend_series(
            totals,
            filter_state,
            granularity,
        )

    def _build_trend_series(
        self,
        totals: dict[str, tuple[int, int]],
        filter_state: FinanceFilterState,
        granularity: str,
    ) -> list[CashFlowTrendPoint]:
        """Menyusun deret tren lengkap beserta periode tanpa transaksi.

        Args:
            totals: Peta total kas masuk dan keluar per kunci periode.
            filter_state: State filter lengkap dari halaman laporan keuangan.
            granularity: Granularitas tren aktif.

        Returns:
            Daftar titik tren sesuai urutan periode.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
        """
        start_date, end_date = _resolve_period(filter_state)
        bucket_count = self._count_buckets(start_date, end_date, granularity)
        if bucket_count <= MAX_TREND_BUCKETS:
            return self._fill_empty_buckets(
                totals,
                start_date,
                end_date,
                granularity,
            )

        points: list[CashFlowTrendPoint] = []
        for period_key, (total_in, total_out) in sorted(totals.items()):
            points.append(
                CashFlowTrendPoint(
                    period_label=self._format_period_label(period_key, granularity),
                    total_in=total_in,
                    total_out=total_out,
                    net_amount=total_in - total_out,
                )
            )
        return points

    @staticmethod
    def _count_buckets(
        start_date: date,
        end_date: date,
        granularity: str,
    ) -> int:
        """Menghitung jumlah bucket periode pada rentang tanggal aktif.

        Args:
            start_date: Tanggal awal periode.
            end_date: Tanggal akhir periode.
            granularity: Granularitas tren aktif.

        Returns:
            Jumlah bucket harian atau bulanan pada rentang tersebut.
        """
        if granularity == GRANULARITY_MONTHLY:
            months = (end_date.year - start_date.year) * 12
            months += end_date.month - start_date.month
            return months + 1
        return (end_date - start_date).days + 1

    @staticmethod
    def _format_period_label(period_key: str, granularity: str) -> str:
        """Mengubah kunci bucket SQL menjadi label sumbu yang mudah dibaca.

        Args:
            period_key: Kunci periode hasil agregasi SQL.
            granularity: Granularitas tren aktif.

        Returns:
            Label periode berbahasa Indonesia.
        """
        if granularity == GRANULARITY_MONTHLY:
            parts = period_key.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                return _format_monthly_label(int(parts[0]), int(parts[1]))
            return period_key
        try:
            return _format_daily_label(date.fromisoformat(period_key))
        except ValueError:
            return period_key

    def _fill_empty_buckets(
        self,
        totals: dict[str, tuple[int, int]],
        start_date: date,
        end_date: date,
        granularity: str,
    ) -> list[CashFlowTrendPoint]:
        """Melengkapi deret tren dengan periode tanpa transaksi bernilai nol.

        Args:
            totals: Peta total kas masuk dan keluar per kunci periode.
            start_date: Tanggal awal periode.
            end_date: Tanggal akhir periode.
            granularity: Granularitas tren aktif.

        Returns:
            Deret tren lengkap tanpa celah periode.
        """
        filled: list[CashFlowTrendPoint] = []
        if granularity == GRANULARITY_MONTHLY:
            cursor = start_date.replace(day=1)
            while cursor <= end_date:
                period_key = f"{cursor.year:04d}-{cursor.month:02d}"
                total_in, total_out = totals.get(period_key, (0, 0))
                filled.append(
                    CashFlowTrendPoint(
                        period_label=_format_monthly_label(
                            cursor.year,
                            cursor.month,
                        ),
                        total_in=total_in,
                        total_out=total_out,
                        net_amount=total_in - total_out,
                    )
                )
                cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
            return filled

        cursor = start_date
        while cursor <= end_date:
            period_key = cursor.isoformat()
            total_in, total_out = totals.get(period_key, (0, 0))
            filled.append(
                CashFlowTrendPoint(
                    period_label=_format_daily_label(cursor),
                    total_in=total_in,
                    total_out=total_out,
                    net_amount=total_in - total_out,
                )
            )
            cursor += timedelta(days=1)
        return filled

    def _fetch_category_summaries(
        self,
        conn: sqlite3.Connection,
        filter_state: FinanceFilterState,
    ) -> list[CategorySummaryData]:
        """Mengambil rekap agregat per kategori arus kas.

        Args:
            conn: Koneksi database aktif.
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Daftar rekap kategori dengan porsi terhadap arah yang sama.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
        """
        where_sql, params = self._build_filter_clause(filter_state)
        rows = conn.execute(
            f"""
            SELECT
                category_name,
                direction,
                activity_type,
                COUNT(*) AS transaction_count,
                COALESCE(SUM(amount_in + amount_out), 0) AS total_amount
            FROM v_cash_flow
            WHERE {where_sql}
            GROUP BY category_name, direction, activity_type
            ORDER BY
                CASE direction WHEN 'IN' THEN 0 ELSE 1 END ASC,
                total_amount DESC,
                category_name COLLATE NOCASE ASC;
            """,
            params,
        ).fetchall()

        direction_totals: dict[str, int] = {}
        for row in rows:
            direction = str(row["direction"])
            direction_totals[direction] = direction_totals.get(direction, 0) + int(
                row["total_amount"]
            )

        summaries: list[CategorySummaryData] = []
        for row in rows:
            direction = str(row["direction"])
            total_amount = int(row["total_amount"])
            direction_total = direction_totals.get(direction, 0)
            percentage = (
                (total_amount / direction_total) * 100.0 if direction_total > 0 else 0.0
            )
            summaries.append(
                CategorySummaryData(
                    category_name=str(row["category_name"]),
                    direction=direction,
                    activity_type=str(row["activity_type"]),
                    transaction_count=int(row["transaction_count"]),
                    total_amount=total_amount,
                    percentage=percentage,
                )
            )
        return summaries

    def _fetch_payment_method_summaries(
        self,
        conn: sqlite3.Connection,
        filter_state: FinanceFilterState,
    ) -> list[PaymentMethodSummaryData]:
        """Mengambil rekap agregat per metode pembayaran.

        Args:
            conn: Koneksi database aktif.
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Daftar rekap metode pembayaran terurut dari nominal terbesar.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
        """
        where_sql, params = self._build_filter_clause(filter_state)
        rows = conn.execute(
            f"""
            SELECT
                payment_method,
                COALESCE(SUM(amount_in), 0) AS total_in,
                COALESCE(SUM(amount_out), 0) AS total_out,
                COUNT(*) AS transaction_count
            FROM v_cash_flow
            WHERE {where_sql}
            GROUP BY payment_method
            ORDER BY (total_in + total_out) DESC, payment_method COLLATE NOCASE ASC;
            """,
            params,
        ).fetchall()

        summaries: list[PaymentMethodSummaryData] = []
        for row in rows:
            total_in = int(row["total_in"])
            total_out = int(row["total_out"])
            summaries.append(
                PaymentMethodSummaryData(
                    payment_method=str(row["payment_method"]),
                    total_in=total_in,
                    total_out=total_out,
                    net_amount=total_in - total_out,
                    transaction_count=int(row["transaction_count"]),
                )
            )
        return summaries

    def _fetch_cash_flow_rows(
        self,
        conn: sqlite3.Connection,
        filter_state: FinanceFilterState,
    ) -> list[CashFlowRowData]:
        """Mengambil baris mutasi arus kas sesuai filter aktif.

        Args:
            conn: Koneksi database aktif.
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Daftar baris mutasi terbaru lebih dahulu.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
        """
        where_sql, params = self._build_filter_clause(filter_state)
        rows = conn.execute(
            f"""
            SELECT
                source_type,
                source_id,
                transaction_date,
                direction,
                activity_type,
                category_name,
                reference_number,
                party_name,
                payment_method,
                amount_in,
                amount_out,
                description
            FROM v_cash_flow
            WHERE {where_sql}
            ORDER BY transaction_date DESC, source_id DESC;
            """,
            params,
        ).fetchall()

        return [self._map_cash_flow_row(row) for row in rows]

    @staticmethod
    def _map_cash_flow_row(row: sqlite3.Row) -> CashFlowRowData:
        """Mengonversi satu baris view rekap menjadi baris mutasi antarmuka.

        Args:
            row: Baris hasil query dari view ``v_cash_flow``.

        Returns:
            Objek CashFlowRowData siap dipakai oleh model tabel antarmuka.
        """
        source_type = str(row["source_type"])
        if source_type == SOURCE_SALE_HEADER:
            source_type = SOURCE_SALE
        return CashFlowRowData(
            source_type=source_type,
            source_id=int(row["source_id"]),
            transaction_date=str(row["transaction_date"]),
            direction=str(row["direction"]),
            activity_type=str(row["activity_type"]),
            category_name=str(row["category_name"] or ""),
            reference_number=str(row["reference_number"] or ""),
            party_name=str(row["party_name"] or ""),
            payment_method=str(row["payment_method"] or ""),
            amount_in=int(row["amount_in"]),
            amount_out=int(row["amount_out"]),
            description=str(row["description"] or ""),
        )

    def _fetch_payment_mismatches(
        self,
        conn: sqlite3.Connection,
        filter_state: FinanceFilterState,
    ) -> list[PaymentMismatchRowData]:
        """Mengambil temuan selisih pembayaran pada periode terpilih.

        Args:
            conn: Koneksi database aktif.
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Daftar temuan selisih antara header dan rincian pembayaran.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
        """
        where_sql, params = self._build_mismatch_clause(filter_state)
        rows = conn.execute(
            f"""
            SELECT
                vm.source_type,
                vm.source_id,
                vm.invoice_number,
                vm.amount_paid,
                vm.recorded_payments,
                COALESCE(s.sale_date, p.purchase_date) AS transaction_date
            FROM v_payment_mismatch AS vm
            LEFT JOIN sales AS s
                ON vm.source_type = 'SALE' AND s.id = vm.source_id
            LEFT JOIN purchases AS p
                ON vm.source_type = 'PURCHASE' AND p.id = vm.source_id
            WHERE {where_sql}
            ORDER BY transaction_date DESC, vm.source_id DESC;
            """,
            params,
        ).fetchall()

        mismatches: list[PaymentMismatchRowData] = []
        for row in rows:
            amount_paid = int(row["amount_paid"])
            recorded_payments = int(row["recorded_payments"])
            mismatches.append(
                PaymentMismatchRowData(
                    source_type=str(row["source_type"]),
                    source_id=int(row["source_id"]),
                    invoice_number=str(row["invoice_number"] or ""),
                    amount_paid=amount_paid,
                    recorded_payments=recorded_payments,
                    difference=amount_paid - recorded_payments,
                )
            )
        return mismatches

    @staticmethod
    def _fetch_payment_methods(conn: sqlite3.Connection) -> list[str]:
        """Mengambil seluruh metode pembayaran yang pernah dipakai.

        Args:
            conn: Koneksi database aktif.

        Returns:
            Daftar metode pembayaran unik terurut berdasarkan nama.
        """
        rows = conn.execute(
            """
            SELECT DISTINCT TRIM(payment_method) AS method
            FROM v_cash_flow
            WHERE payment_method IS NOT NULL AND TRIM(payment_method) <> ''
            ORDER BY method COLLATE NOCASE ASC;
            """
        ).fetchall()
        return [str(row["method"]) for row in rows]

    @staticmethod
    def _fetch_period_transaction_count(
        conn: sqlite3.Connection,
        start_date: date,
        end_date: date,
    ) -> int:
        """Menghitung jumlah mutasi arus kas pada rentang tanggal aktif.

        Args:
            conn: Koneksi database aktif.
            start_date: Tanggal awal periode.
            end_date: Tanggal akhir periode.

        Returns:
            Jumlah baris mutasi pada periode tersebut.
        """
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM v_cash_flow
            WHERE date(transaction_date) BETWEEN ? AND ?;
            """,
            (start_date.isoformat(), end_date.isoformat()),
        ).fetchone()
        return int(row["total"]) if row is not None else 0

    def load_page_data(self, filter_state: FinanceFilterState) -> KeuanganPageData:
        """Memuat seluruh data yang dibutuhkan halaman dalam satu koneksi.

        Args:
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Paket data berisi ringkasan, tren, rekap, mutasi, dan audit.

        Raises:
            RuntimeError: Jika view rekap keuangan belum tersedia.
            ValueError: Jika tanggal filter tidak valid.
            sqlite3.Error: Jika operasi database gagal.
        """
        start_date, end_date = _resolve_period(filter_state)
        with closing(self._connect()) as conn:
            self._ensure_views(conn)
            summary = self._fetch_summary(conn, filter_state)
            trend_points = self._fetch_trend_points(conn, filter_state)
            category_summaries = self._fetch_category_summaries(conn, filter_state)
            payment_method_summaries = self._fetch_payment_method_summaries(
                conn,
                filter_state,
            )
            cash_flow_rows = self._fetch_cash_flow_rows(conn, filter_state)
            payment_mismatches = self._fetch_payment_mismatches(conn, filter_state)
            payment_methods = self._fetch_payment_methods(conn)
            transaction_count = self._fetch_period_transaction_count(
                conn,
                start_date,
                end_date,
            )

        summary = replace(summary, mismatch_count=len(payment_mismatches))
        return KeuanganPageData(
            summary=summary,
            trend_points=trend_points,
            category_summaries=category_summaries,
            payment_method_summaries=payment_method_summaries,
            cash_flow_rows=cash_flow_rows,
            payment_mismatches=payment_mismatches,
            payment_methods=payment_methods,
            generated_at_text=datetime.now().strftime("%d/%m/%Y %H:%M"),
            has_transactions=transaction_count > 0,
        )

    def fetch_summary(self, filter_state: FinanceFilterState) -> FinanceSummaryData:
        """Menghitung ringkasan KPI arus kas sesuai filter aktif.

        Args:
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Objek FinanceSummaryData berisi seluruh metrik ringkasan.

        Raises:
            RuntimeError: Jika view rekap keuangan belum tersedia.
            ValueError: Jika tanggal filter tidak valid.
            sqlite3.Error: Jika operasi database gagal.
        """
        with closing(self._connect()) as conn:
            self._ensure_views(conn)
            summary = self._fetch_summary(conn, filter_state)
            mismatches = self._fetch_payment_mismatches(conn, filter_state)
        return replace(summary, mismatch_count=len(mismatches))

    def fetch_cash_flow_rows(
        self,
        filter_state: FinanceFilterState,
    ) -> list[CashFlowRowData]:
        """Mengambil baris mutasi arus kas sesuai filter aktif.

        Args:
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Daftar baris mutasi terbaru lebih dahulu.

        Raises:
            RuntimeError: Jika view rekap keuangan belum tersedia.
            ValueError: Jika tanggal filter tidak valid.
            sqlite3.Error: Jika operasi database gagal.
        """
        with closing(self._connect()) as conn:
            self._ensure_views(conn)
            return self._fetch_cash_flow_rows(conn, filter_state)

    def fetch_trend_points(
        self,
        filter_state: FinanceFilterState,
    ) -> list[CashFlowTrendPoint]:
        """Mengambil titik tren arus kas sesuai filter aktif.

        Args:
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Daftar titik tren sesuai urutan periode.

        Raises:
            RuntimeError: Jika view rekap keuangan belum tersedia.
            ValueError: Jika tanggal filter tidak valid.
            sqlite3.Error: Jika operasi database gagal.
        """
        with closing(self._connect()) as conn:
            self._ensure_views(conn)
            return self._fetch_trend_points(conn, filter_state)


class KeuanganExporter:
    """Pengekspor paket data Laporan Keuangan ke berkas PDF dan Excel.

    Ekspor PDF memakai QPrinter dan QTextDocument agar hasil cetak mengikuti
    tata letak tabel yang mudah dibaca. Ekspor Excel memakai pustaka
    ``openpyxl`` apabila tersedia, dan memakai penulis OpenXML bawaan Python
    sebagai cadangan apabila pustaka tersebut belum terpasang.
    """

    CASH_FLOW_HEADERS: Final[tuple[str, ...]] = (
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

    def export_pdf(self, output_path: Path, page_data: KeuanganPageData) -> Path:
        """Menghasilkan berkas laporan keuangan berformat PDF.

        Args:
            output_path: Lokasi path berkas tujuan penyimpanan.
            page_data: Paket data laporan keuangan yang sudah terfilter.

        Returns:
            Path berkas PDF yang berhasil disimpan.

        Raises:
            RuntimeError: Jika instance aplikasi Qt belum tersedia.
        """
        if QGuiApplication.instance() is None:
            raise RuntimeError(
                "Ekspor PDF memerlukan instance aplikasi Qt yang sudah aktif."
            )

        target_path = output_path.with_suffix(".pdf")
        target_path.parent.mkdir(parents=True, exist_ok=True)

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(target_path))
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Landscape)
        printer.setPageMargins(
            QMarginsF(12.0, 12.0, 12.0, 12.0),
            QPageLayout.Unit.Millimeter,
        )

        document = QTextDocument()
        document.setHtml(self._build_pdf_html(page_data))
        document.print_(printer)
        return target_path

    def export_excel(self, output_path: Path, page_data: KeuanganPageData) -> Path:
        """Menghasilkan berkas laporan keuangan berformat Excel.

        Args:
            output_path: Lokasi path berkas tujuan penyimpanan.
            page_data: Paket data laporan keuangan yang sudah terfilter.

        Returns:
            Path berkas Excel yang berhasil disimpan.
        """
        target_path = output_path.with_suffix(".xlsx")
        target_path.parent.mkdir(parents=True, exist_ok=True)

        rows = self._build_export_rows(page_data)
        try:
            openpyxl_mod = importlib.import_module("openpyxl")
        except ModuleNotFoundError:
            logger.warning("openpyxl tidak tersedia, memakai penulis OpenXML bawaan")
            self._write_minimal_xlsx(target_path, rows)
            return target_path

        workbook = openpyxl_mod.Workbook()
        worksheet = workbook.active
        worksheet.title = "Laporan Keuangan"
        for row in rows:
            worksheet.append(row)
        workbook.save(str(target_path))
        return target_path

    @staticmethod
    def _html_row(cells: list[str], *, numeric: bool = False) -> str:
        """Menyusun satu baris tabel HTML beserta gaya selnya.

        Args:
            cells: Daftar isi sel pada baris tersebut.
            numeric: Jika True, seluruh sel diratakan ke kanan.

        Returns:
            Fragmen HTML untuk satu baris tabel.
        """
        style = ' style="text-align:right;"' if numeric else ""
        rendered = "".join(f"<td{style}>{html.escape(cell)}</td>" for cell in cells)
        return f"<tr>{rendered}</tr>"

    @classmethod
    def _build_summary_rows(cls, summary: FinanceSummaryData) -> str:
        """Menyusun baris HTML untuk tabel ringkasan KPI.

        Args:
            summary: Ringkasan metrik KPI periode terpilih.

        Returns:
            Gabungan baris HTML ringkasan KPI.
        """
        entries: tuple[tuple[str, int], ...] = (
            ("Total Kas Masuk", summary.total_in),
            ("Total Kas Keluar", summary.total_out),
            ("Arus Kas Bersih", summary.net_cash_flow),
            ("Kas Masuk Operasional", summary.operational_in),
            ("Kas Keluar Operasional", summary.operational_out),
            ("Kas Masuk Non-Operasional", summary.non_operational_in),
            ("Kas Keluar Non-Operasional", summary.non_operational_out),
            ("Saldo Awal Periode", summary.opening_balance),
            ("Proyeksi Saldo Akhir", summary.closing_balance),
        )
        rows = [
            cls._html_row([label, format_rupiah(value)], numeric=True)
            for label, value in entries
        ]
        return "".join(rows)

    @classmethod
    def _build_category_rows(cls, items: list[CategorySummaryData]) -> str:
        """Menyusun baris HTML untuk tabel rekap kategori.

        Args:
            items: Daftar rekap kategori aktif.

        Returns:
            Gabungan baris HTML rekap kategori.
        """
        if not items:
            return '<tr><td colspan="6">Tidak ada data kategori</td></tr>'
        rows = [
            cls._html_row(
                [
                    item["category_name"],
                    item["direction"],
                    item["activity_type"],
                    str(item["transaction_count"]),
                    format_rupiah(item["total_amount"]),
                    f"{item['percentage']:.1f}%",
                ],
                numeric=True,
            )
            for item in items
        ]
        return "".join(rows)

    @classmethod
    def _build_payment_rows(cls, items: list[PaymentMethodSummaryData]) -> str:
        """Menyusun baris HTML untuk tabel rekap metode pembayaran.

        Args:
            items: Daftar rekap metode pembayaran aktif.

        Returns:
            Gabungan baris HTML rekap metode pembayaran.
        """
        if not items:
            return '<tr><td colspan="4">Tidak ada data metode pembayaran</td></tr>'
        rows = [
            cls._html_row(
                [
                    item["payment_method"],
                    format_rupiah(item["total_in"]),
                    format_rupiah(item["total_out"]),
                    format_rupiah(item["net_amount"], show_sign=True),
                ],
                numeric=True,
            )
            for item in items
        ]
        return "".join(rows)

    @classmethod
    def _build_flow_rows(cls, rows_data: list[CashFlowRowData]) -> str:
        """Menyusun baris HTML untuk tabel mutasi arus kas.

        Args:
            rows_data: Daftar baris mutasi arus kas terfilter.

        Returns:
            Gabungan baris HTML mutasi arus kas.
        """
        if not rows_data:
            return '<tr><td colspan="9">Tidak ada mutasi arus kas</td></tr>'
        rows = [
            cls._html_row(
                [
                    row["transaction_date"],
                    row["direction"],
                    row["source_type"],
                    row["reference_number"] or "-",
                    row["party_name"] or "-",
                    row["category_name"] or "-",
                    row["payment_method"] or "-",
                    format_rupiah(row["amount_in"]),
                    format_rupiah(row["amount_out"]),
                ],
                numeric=True,
            )
            for row in rows_data[:MAX_EXPORTED_ROWS]
        ]
        return "".join(rows)

    @classmethod
    def _build_mismatch_rows(cls, items: list[PaymentMismatchRowData]) -> str:
        """Menyusun baris HTML untuk tabel audit selisih pembayaran.

        Args:
            items: Daftar temuan selisih pembayaran aktif.

        Returns:
            Gabungan baris HTML audit selisih pembayaran.
        """
        if not items:
            return '<tr><td colspan="5">Tidak ada selisih pembayaran</td></tr>'
        rows = [
            cls._html_row(
                [
                    item["source_type"],
                    item["invoice_number"] or "-",
                    format_rupiah(item["amount_paid"]),
                    format_rupiah(item["recorded_payments"]),
                    format_rupiah(item["difference"], show_sign=True),
                ],
                numeric=True,
            )
            for item in items[:MAX_EXPORTED_ROWS]
        ]
        return "".join(rows)

    @classmethod
    def _build_pdf_html(cls, page_data: KeuanganPageData) -> str:
        """Menyusun dokumen HTML terstruktur untuk dicetak menjadi PDF.

        Args:
            page_data: Paket data laporan keuangan yang sudah terfilter.

        Returns:
            Teks HTML lengkap untuk laporan keuangan.
        """
        summary = page_data["summary"]
        period_text = page_data["generated_at_text"]

        summary_rows = cls._build_summary_rows(summary)
        category_rows = cls._build_category_rows(page_data["category_summaries"])
        payment_rows = cls._build_payment_rows(page_data["payment_method_summaries"])
        flow_rows = cls._build_flow_rows(page_data["cash_flow_rows"])
        mismatch_rows = cls._build_mismatch_rows(page_data["payment_mismatches"])

        return f"""
        <html>
        <head>
            <style>
                body {{
                    font-family: 'Segoe UI', Arial, sans-serif;
                    color: #0F172A;
                    font-size: 9pt;
                }}
                h1 {{ font-size: 16pt; margin: 0 0 4px 0; }}
                .meta {{ color: #475569; font-size: 9pt; margin-bottom: 14px; }}
                h2 {{ font-size: 11.5pt; margin: 14px 0 6px 0; color: #1E293B; }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 8px;
                }}
                th, td {{
                    border: 1px solid #CBD5E1;
                    padding: 4px 6px;
                    font-size: 8.5pt;
                }}
                th {{
                    background-color: #F1F5F9;
                    text-align: left;
                    font-weight: bold;
                }}
            </style>
        </head>
        <body>
            <h1>Laporan Keuangan</h1>
            <div class="meta">Diperbarui: {html.escape(period_text)}</div>

            <h2>Ringkasan KPI</h2>
            <table>
                <tr><th>Metrik</th><th style="text-align:right;">Nilai</th></tr>
                {summary_rows}
            </table>

            <h2>Rekap Kategori</h2>
            <table>
                <tr>
                    <th>Kategori</th>
                    <th>Arah</th>
                    <th>Aktivitas</th>
                    <th style="text-align:right;">Transaksi</th>
                    <th style="text-align:right;">Total</th>
                    <th style="text-align:right;">Porsi</th>
                </tr>
                {category_rows}
            </table>

            <h2>Rekap Metode Pembayaran</h2>
            <table>
                <tr>
                    <th>Metode</th>
                    <th style="text-align:right;">Total Masuk</th>
                    <th style="text-align:right;">Total Keluar</th>
                    <th style="text-align:right;">Selisih</th>
                </tr>
                {payment_rows}
            </table>

            <h2>Mutasi Arus Kas</h2>
            <table>
                <tr>
                    <th>Tanggal</th>
                    <th>Arah</th>
                    <th>Sumber</th>
                    <th>Referensi</th>
                    <th>Pihak</th>
                    <th>Kategori</th>
                    <th>Metode</th>
                    <th style="text-align:right;">Kas Masuk</th>
                    <th style="text-align:right;">Kas Keluar</th>
                </tr>
                {flow_rows}
            </table>

            <h2>Audit Selisih Pembayaran</h2>
            <table>
                <tr>
                    <th>Sumber</th>
                    <th>Invoice</th>
                    <th style="text-align:right;">Dibayar</th>
                    <th style="text-align:right;">Tercatat</th>
                    <th style="text-align:right;">Selisih</th>
                </tr>
                {mismatch_rows}
            </table>
        </body>
        </html>
        """

    @staticmethod
    def _build_export_rows(page_data: KeuanganPageData) -> list[list[Any]]:
        """Menyusun baris-baris tabel datar untuk ekspor spreadsheet.

        Args:
            page_data: Paket data laporan keuangan yang sudah terfilter.

        Returns:
            Daftar baris data siap ditulis ke worksheet Excel.
        """
        summary = page_data["summary"]
        rows: list[list[Any]] = [
            ["LAPORAN KEUANGAN"],
            ["Diperbarui", page_data["generated_at_text"]],
            [],
            ["RINGKASAN KPI", "Nilai (Rp)"],
            ["Total Kas Masuk", summary.total_in],
            ["Total Kas Keluar", summary.total_out],
            ["Arus Kas Bersih", summary.net_cash_flow],
            ["Kas Masuk Operasional", summary.operational_in],
            ["Kas Keluar Operasional", summary.operational_out],
            ["Kas Masuk Non-Operasional", summary.non_operational_in],
            ["Kas Keluar Non-Operasional", summary.non_operational_out],
            ["Saldo Awal Periode", summary.opening_balance],
            ["Proyeksi Saldo Akhir", summary.closing_balance],
            ["Transaksi Masuk", summary.in_count],
            ["Transaksi Keluar", summary.out_count],
            [],
            [
                "REKAP KATEGORI",
                "Arah",
                "Aktivitas",
                "Transaksi",
                "Total (Rp)",
                "Porsi (%)",
            ],
        ]
        for category in page_data["category_summaries"]:
            rows.append(
                [
                    category["category_name"],
                    category["direction"],
                    category["activity_type"],
                    category["transaction_count"],
                    category["total_amount"],
                    round(category["percentage"], 1),
                ]
            )

        rows.extend(
            [
                [],
                [
                    "REKAP METODE PEMBAYARAN",
                    "Total Masuk (Rp)",
                    "Total Keluar (Rp)",
                    "Selisih (Rp)",
                ],
            ]
        )
        for payment in page_data["payment_method_summaries"]:
            rows.append(
                [
                    payment["payment_method"],
                    payment["total_in"],
                    payment["total_out"],
                    payment["net_amount"],
                ]
            )

        rows.extend(
            [
                [],
                list(KeuanganExporter.CASH_FLOW_HEADERS),
            ]
        )
        for row in page_data["cash_flow_rows"][:MAX_EXPORTED_ROWS]:
            rows.append(
                [
                    row["transaction_date"],
                    row["direction"],
                    row["source_type"],
                    row["reference_number"],
                    row["party_name"],
                    row["category_name"],
                    row["activity_type"],
                    row["payment_method"],
                    row["amount_in"],
                    row["amount_out"],
                    row["description"],
                ]
            )

        rows.extend(
            [
                [],
                [
                    "AUDIT SELISIH PEMBAYARAN",
                    "Invoice",
                    "Dibayar (Rp)",
                    "Tercatat (Rp)",
                    "Selisih (Rp)",
                ],
            ]
        )
        for mismatch in page_data["payment_mismatches"][:MAX_EXPORTED_ROWS]:
            rows.append(
                [
                    mismatch["source_type"],
                    mismatch["invoice_number"],
                    mismatch["amount_paid"],
                    mismatch["recorded_payments"],
                    mismatch["difference"],
                ]
            )
        return rows

    @staticmethod
    def _column_index_to_letter(index: int) -> str:
        """Mengonversi indeks kolom berbasis 1 menjadi huruf kolom Excel.

        Args:
            index: Indeks kolom berbasis satu.

        Returns:
            Huruf kolom Excel, misalnya "A" atau "AB".
        """
        letters: list[str] = []
        current = index
        while current > 0:
            current, remainder = divmod(current - 1, 26)
            letters.append(chr(65 + remainder))
        return "".join(reversed(letters))

    def _write_minimal_xlsx(
        self,
        target_path: Path,
        rows: list[list[Any]],
    ) -> None:
        """Menulis berkas .xlsx standar OpenXML tanpa pustaka tambahan.

        Args:
            target_path: Lokasi path berkas .xlsx tujuan.
            rows: Daftar baris data yang akan ditulis.
        """
        sheet_rows_xml: list[str] = []
        for row_idx, values in enumerate(rows, start=1):
            cells_xml: list[str] = []
            for col_idx, value in enumerate(values, start=1):
                col_ref = f"{self._column_index_to_letter(col_idx)}{row_idx}"
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    cells_xml.append(f'<c r="{col_ref}"><v>{value}</v></c>')
                else:
                    escaped = xml_utils.escape(str(value))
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
            "<workbook "
            'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships">'
            '<sheets><sheet name="Laporan Keuangan" sheetId="1" r:id="rId1"/>'
            "</sheets>"
            "</workbook>"
        )
        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            "<Types "
            'xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.worksheet+xml"/>'
            "</Types>"
        )
        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            "<Relationships "
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/officeDocument" '
            'Target="xl/workbook.xml"/>'
            "</Relationships>"
        )
        workbook_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            "<Relationships "
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/>'
            "</Relationships>"
        )

        with zipfile.ZipFile(
            target_path, "w", compression=zipfile.ZIP_DEFLATED
        ) as archive:
            archive.writestr("[Content_Types].xml", content_types_xml)
            archive.writestr("_rels/.rels", root_rels_xml)
            archive.writestr("xl/workbook.xml", workbook_xml)
            archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml)
            archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)


class KeuanganBackend(QObject):
    """Pengendali backend halaman Laporan Keuangan.

    Pengendali ini menjadi pintu masuk tunggal bagi lapisan penghubung. Kelas
    ini hanya menyediakan pemuatan data, akses state terakhir, serta ekspor
    berkas. Pengendali tidak terhubung langsung ke komponen antarmuka.

    Signals:
        report_loaded: Dipancarkan saat paket data laporan berhasil dimuat.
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
        """Menginisialisasi layanan backend laporan keuangan.

        Args:
            db_path: Lokasi file database opsional. Jika None, memakai
                ``DEFAULT_DB_PATH`` dari modul config.
            parent: Objek induk QObject opsional.
        """
        super().__init__(parent)
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self._repository: KeuanganRepository = KeuanganRepository(self.db_path)
        self._exporter: KeuanganExporter = KeuanganExporter()
        self._last_page_data: KeuanganPageData | None = None

    @property
    def repository(self) -> KeuanganRepository:
        """Menyediakan repository yang dipakai pengendali.

        Returns:
            Instance KeuanganRepository aktif.
        """
        return self._repository

    @property
    def last_page_data(self) -> KeuanganPageData | None:
        """Menyediakan paket data laporan terakhir yang berhasil dimuat.

        Returns:
            Paket data terakhir, atau None jika belum ada data termuat.
        """
        return self._last_page_data

    def is_ready(self) -> bool:
        """Memeriksa apakah skema rekap keuangan siap digunakan.

        Returns:
            True jika view rekap keuangan tersedia, False jika sebaliknya.
        """
        return self._repository.is_ready()

    def load_report(self, filter_state: FinanceFilterState) -> KeuanganPageData | None:
        """Memuat seluruh data laporan keuangan sesuai filter aktif.

        Args:
            filter_state: State filter lengkap dari halaman laporan keuangan.

        Returns:
            Paket data laporan jika berhasil, atau None jika terjadi galat.
        """
        try:
            page_data = self._repository.load_page_data(filter_state)
        except RuntimeError as error:
            logger.exception("Skema rekap keuangan belum siap: %s", error)
            self.error_occurred.emit(
                "Skema Keuangan Belum Siap",
                "Rekap keuangan belum diinisialisasi. Jalankan inisialisasi "
                "database keuangan sebelum membuka laporan.",
            )
            return None
        except ValueError as error:
            logger.warning("Filter laporan keuangan tidak valid: %s", error)
            self.error_occurred.emit(
                "Filter Tidak Valid",
                str(error),
            )
            return None
        except (sqlite3.Error, FileNotFoundError, OSError) as error:
            logger.exception("Gagal memuat laporan keuangan: %s", error)
            self.error_occurred.emit(
                "Gagal Memuat Laporan Keuangan",
                f"Terjadi kesalahan saat membaca data keuangan: {error}",
            )
            return None

        self._last_page_data = page_data
        self.report_loaded.emit(page_data)
        return page_data

    def export_report(self, export_format: str, output_path: Path) -> Path | None:
        """Mengekspor paket data laporan terakhir ke berkas PDF atau Excel.

        Args:
            export_format: Format ekspor tujuan, yaitu ``PDF`` atau ``EXCEL``.
            output_path: Lokasi berkas tujuan penyimpanan.

        Returns:
            Path berkas hasil ekspor jika berhasil, atau None jika gagal.
        """
        if self._last_page_data is None:
            self.error_occurred.emit(
                "Data Laporan Kosong",
                "Muat laporan keuangan terlebih dahulu sebelum mengekspor berkas.",
            )
            return None

        normalized = export_format.strip().lower()
        try:
            if normalized == "pdf":
                saved_path = self._exporter.export_pdf(
                    output_path, self._last_page_data
                )
            elif normalized in ("excel", "xlsx"):
                saved_path = self._exporter.export_excel(
                    output_path, self._last_page_data
                )
            else:
                self.error_occurred.emit(
                    "Format Tidak Didukung",
                    f"Format ekspor '{export_format}' tidak dikenali.",
                )
                return None
        except RuntimeError as error:
            logger.exception("Ekspor laporan keuangan gagal dijalankan: %s", error)
            self.error_occurred.emit(
                "Ekspor Gagal",
                str(error),
            )
            return None
        except OSError as error:
            logger.exception("Gagal mengekspor laporan keuangan: %s", error)
            self.error_occurred.emit(
                "Ekspor Gagal",
                f"Tidak dapat menyimpan berkas laporan: {error}",
            )
            return None

        self.export_completed.emit(normalized, str(saved_path))
        return saved_path
