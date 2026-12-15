"""Modul backend logika bisnis dan akses database halaman Pengeluaran Kas.

Modul ini menangani pembacaan kategori pengeluaran, daftar metode pembayaran,
pencatatan transaksi kas keluar, pembatalan transaksi, pengambilan riwayat
terfilter, serta perhitungan ringkasan statistik. Seluruh operasi memakai skema
tabel ``finance_categories`` dan ``finance_transactions`` yang dibuat oleh
``initkeuangandatabase``.

Modul ini tidak memuat kode antarmuka maupun penghubung sinyal Qt. Penghubung
antara ``pengeluaran_backend`` dan ``PengeluaranPage`` dibuat pada modul
terpisah.
"""

from __future__ import annotations

import logging
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from typing import TypedDict

from sqlcipher3 import dbapi2 as sqlite3

from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection
from ui.pengeluaran_page import (
    CategoryItem,
    ExpenseFilter,
    ExpenseInput,
    ExpenseRow,
    ExpenseSummary,
)

logger = logging.getLogger(__name__)

DEFAULT_CREATED_BY: str = "KASIR"
DEFAULT_PAYMENT_METHODS: tuple[str, ...] = (
    "Tunai",
    "Transfer Bank",
    "QRIS",
    "E-Wallet",
    "Giro / Cek",
)
SUPPORTED_ACTIVITY_TYPES: tuple[str, ...] = ("OPERATIONAL", "NON_OPERATIONAL")
TRANSACTION_DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)


class PengeluaranPageData(TypedDict):
    """Paket data lengkap untuk memuat ulang halaman Pengeluaran Kas.

    Attributes:
        rows: Daftar riwayat pengeluaran sesuai filter aktif.
        summary: Ringkasan statistik pengeluaran aktif pada rentang filter.
        categories: Kategori kas keluar beserta status aktifnya.
        payment_methods: Pilihan metode pembayaran untuk form input.
    """

    rows: list[ExpenseRow]
    summary: ExpenseSummary
    categories: list[CategoryItem]
    payment_methods: list[str]


class PengeluaranRepository:
    """Lapisan akses database dan logika bisnis pengeluaran kas.

    Repository ini hanya berkomunikasi dengan tabel ``finance_categories`` dan
    ``finance_transactions``. Transaksi tidak pernah dihapus secara fisik karena
    trigger database mewajibkan pembatalan melalui kolom ``is_void``.

    Attributes:
        db_path: Lokasi file database SQLCipher aplikasi.
    """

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
            Koneksi database siap dipakai untuk operasi baca maupun tulis.

        Raises:
            FileNotFoundError: Jika file database belum tersedia.
        """
        return create_sqlite_connection(self.db_path)

    def is_ready(self) -> bool:
        """Memeriksa ketersediaan tabel keuangan yang dibutuhkan halaman.

        Returns:
            True jika file database dan kedua tabel keuangan tersedia,
            False jika sebaliknya.
        """
        if not self.db_path.exists() or not self.db_path.is_file():
            return False
        try:
            with closing(self._connect()) as conn:
                rows = conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                        AND name IN ('finance_categories', 'finance_transactions');
                    """
                ).fetchall()
                available = {str(row["name"]) for row in rows}
                return available == {"finance_categories", "finance_transactions"}
        except sqlite3.Error:
            logger.exception("Gagal memverifikasi tabel keuangan pada database")
            return False

    @staticmethod
    def _parse_filter_date(raw_value: str, field_label: str) -> date:
        """Mengurai tanggal filter berformat ISO menjadi objek date.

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
            raise ValueError(f"{field_label} filter tidak boleh kosong.")
        try:
            return date.fromisoformat(cleaned)
        except ValueError as error:
            raise ValueError(
                f"{field_label} filter tidak valid: {raw_value!r}."
            ) from error

    @staticmethod
    def _normalize_transaction_date(raw_value: str) -> str:
        """Menormalkan tanggal transaksi menjadi format database.

        Args:
            raw_value: Tanggal dari form, mendukung format tanggal saja maupun
                tanggal dan waktu.

        Returns:
            Tanggal terformat ``YYYY-MM-DD HH:MM:SS``.

        Raises:
            ValueError: Jika format tanggal tidak dikenali.
        """
        cleaned = raw_value.strip().replace("T", " ")
        for date_format in TRANSACTION_DATE_FORMATS:
            try:
                parsed = datetime.strptime(cleaned, date_format)
            except ValueError:
                continue
            return parsed.strftime("%Y-%m-%d %H:%M:%S")
        raise ValueError(f"Format tanggal transaksi tidak valid: {raw_value!r}.")

    @staticmethod
    def _compose_payment_methods(extra_methods: list[str]) -> list[str]:
        """Menggabungkan metode pembayaran bawaan dengan metode tersimpan.

        Args:
            extra_methods: Nama metode pembayaran hasil query database.

        Returns:
            Daftar metode unik dengan urutan bawaan dipertahankan lebih dahulu.
        """
        ordered: list[str] = list(DEFAULT_PAYMENT_METHODS)
        seen = {method.casefold() for method in ordered}
        for method in extra_methods:
            cleaned = method.strip()
            if not cleaned or cleaned.casefold() in seen:
                continue
            ordered.append(cleaned)
            seen.add(cleaned.casefold())
        return ordered

    def _build_filter_clause(
        self,
        filter_data: ExpenseFilter,
        *,
        include_void_filter: bool = True,
    ) -> tuple[str, list[str | int]]:
        """Menyusun klausa WHERE dan parameter terikat untuk query riwayat.

        Args:
            filter_data: Kriteria filter dari halaman pengeluaran.
            include_void_filter: Jika True, status pembatalan ikut difilter
                sesuai pilihan pengguna.

        Returns:
            Tuple berisi klausa WHERE dan daftar nilai parameter SQL.

        Raises:
            ValueError: Jika tanggal filter awal atau akhir tidak valid.
        """
        date_from = self._parse_filter_date(
            filter_data["date_from"],
            "Tanggal awal",
        )
        date_to = self._parse_filter_date(
            filter_data["date_to"],
            "Tanggal akhir",
        )
        if date_to < date_from:
            date_from, date_to = date_to, date_from

        conditions: list[str] = [
            "fc.direction = 'OUT'",
            "date(ft.transaction_date) BETWEEN ? AND ?",
        ]
        params: list[str | int] = [date_from.isoformat(), date_to.isoformat()]

        category_id = filter_data["category_id"]
        if category_id is not None:
            conditions.append("ft.category_id = ?")
            params.append(category_id)

        activity_type = filter_data["activity_type"]
        if activity_type in SUPPORTED_ACTIVITY_TYPES:
            conditions.append("fc.activity_type = ?")
            params.append(activity_type)

        if include_void_filter and filter_data["is_void"] is not None:
            conditions.append("ft.is_void = ?")
            params.append(filter_data["is_void"])

        keyword = filter_data["keyword"].strip()
        if keyword:
            pattern = f"%{keyword}%"
            conditions.append(
                "(LOWER(ft.description) LIKE LOWER(?) "
                "OR LOWER(COALESCE(ft.reference_number, '')) LIKE LOWER(?))"
            )
            params.extend([pattern, pattern])

        return " AND ".join(conditions), params

    @staticmethod
    def _map_expense_row(row: sqlite3.Row) -> ExpenseRow:
        """Mengonversi satu baris query database menjadi objek ExpenseRow.

        Args:
            row: Baris hasil query gabungan finance_transactions dan
                finance_categories.

        Returns:
            Objek ExpenseRow siap dipakai oleh model tabel UI.
        """
        reference_value = row["reference_number"]
        void_reason_value = row["void_reason"]
        return ExpenseRow(
            id=int(row["id"]),
            transaction_date=str(row["transaction_date"]),
            category_name=str(row["category_name"]),
            activity_type=str(row["activity_type"]),
            description=str(row["description"]),
            reference_number=(
                str(reference_value) if reference_value is not None else None
            ),
            payment_method=str(row["payment_method"]),
            amount=int(row["amount"]),
            created_by=str(row["created_by"]),
            is_void=int(row["is_void"]),
            void_reason=(
                str(void_reason_value) if void_reason_value is not None else None
            ),
        )

    def _fetch_categories(
        self,
        conn: sqlite3.Connection,
        *,
        include_inactive: bool,
    ) -> list[CategoryItem]:
        """Mengambil kategori kas keluar dari database.

        Args:
            conn: Koneksi database aktif.
            include_inactive: Jika True, kategori nonaktif ikut disertakan.

        Returns:
            Daftar kategori berarah keluar yang diurutkan berdasarkan nama.
        """
        query = """
            SELECT id, name, activity_type, is_active
            FROM finance_categories
            WHERE direction = 'OUT'
        """
        if not include_inactive:
            query += " AND is_active = 1"
        query += " ORDER BY name COLLATE NOCASE ASC;"

        rows = conn.execute(query).fetchall()
        return [
            CategoryItem(
                id=int(row["id"]),
                name=str(row["name"]),
                activity_type=str(row["activity_type"]),
                is_active=int(row["is_active"]) == 1,
            )
            for row in rows
        ]

    def _fetch_payment_methods(self, conn: sqlite3.Connection) -> list[str]:
        """Mengambil metode pembayaran yang pernah dipakai pada catatan kas.

        Args:
            conn: Koneksi database aktif.

        Returns:
            Daftar metode pembayaran unik hasil penggabungan dengan bawaan.
        """
        rows = conn.execute(
            """
            SELECT DISTINCT TRIM(payment_method) AS method
            FROM finance_transactions
            WHERE payment_method IS NOT NULL AND TRIM(payment_method) <> ''
            ORDER BY method COLLATE NOCASE ASC;
            """
        ).fetchall()
        return self._compose_payment_methods([str(row["method"]) for row in rows])

    def _fetch_expenses(
        self,
        conn: sqlite3.Connection,
        filter_data: ExpenseFilter,
    ) -> list[ExpenseRow]:
        """Mengambil riwayat pengeluaran sesuai kriteria filter.

        Args:
            conn: Koneksi database aktif.
            filter_data: Kriteria filter tanggal, kategori, jenis, status,
                dan kata kunci pencarian.

        Returns:
            Daftar transaksi terbaru lebih dahulu.
        """
        where_sql, params = self._build_filter_clause(filter_data)
        rows = conn.execute(
            f"""
            SELECT
                ft.id,
                ft.transaction_date,
                fc.name AS category_name,
                fc.activity_type,
                ft.description,
                ft.reference_number,
                ft.payment_method,
                ft.amount,
                ft.created_by,
                ft.is_void,
                ft.void_reason
            FROM finance_transactions AS ft
            JOIN finance_categories AS fc ON fc.id = ft.category_id
            WHERE {where_sql}
            ORDER BY ft.transaction_date DESC, ft.id DESC;
            """,
            params,
        ).fetchall()
        return [self._map_expense_row(row) for row in rows]

    def _fetch_summary(
        self,
        conn: sqlite3.Connection,
        filter_data: ExpenseFilter,
    ) -> ExpenseSummary:
        """Menghitung ringkasan nominal dan jumlah transaksi aktif.

        Ringkasan selalu mengabaikan transaksi yang dibatalkan agar kartu
        statistik tidak menampilkan pengeluaran yang sudah tidak berlaku.
        Filter tanggal, kategori, jenis aktivitas, dan kata kunci tetap dipakai.

        Args:
            conn: Koneksi database aktif.
            filter_data: Kriteria filter yang sedang aktif di halaman.

        Returns:
            Objek ExpenseSummary berisi total, komposisi, dan jumlah transaksi.
        """
        where_sql, params = self._build_filter_clause(
            filter_data,
            include_void_filter=False,
        )
        row = conn.execute(
            f"""
            SELECT
                COALESCE(SUM(ft.amount), 0) AS total,
                COALESCE(
                    SUM(
                        CASE WHEN fc.activity_type = 'OPERATIONAL'
                            THEN ft.amount ELSE 0 END
                    ),
                    0
                ) AS operational,
                COALESCE(
                    SUM(
                        CASE WHEN fc.activity_type = 'NON_OPERATIONAL'
                            THEN ft.amount ELSE 0 END
                    ),
                    0
                ) AS non_operational,
                COUNT(ft.id) AS count
            FROM finance_transactions AS ft
            JOIN finance_categories AS fc ON fc.id = ft.category_id
            WHERE ft.is_void = 0 AND {where_sql};
            """,
            params,
        ).fetchone()
        if row is None:
            return ExpenseSummary(
                total=0,
                operational=0,
                non_operational=0,
                count=0,
            )
        return ExpenseSummary(
            total=int(row["total"]),
            operational=int(row["operational"]),
            non_operational=int(row["non_operational"]),
            count=int(row["count"]),
        )

    def _fetch_expense_by_id(
        self,
        conn: sqlite3.Connection,
        transaction_id: int,
    ) -> ExpenseRow | None:
        """Mengambil satu transaksi pengeluaran berdasarkan ID.

        Args:
            conn: Koneksi database aktif.
            transaction_id: ID transaksi pada tabel finance_transactions.

        Returns:
            Objek ExpenseRow jika ditemukan, None jika tidak ada.
        """
        row = conn.execute(
            """
            SELECT
                ft.id,
                ft.transaction_date,
                fc.name AS category_name,
                fc.activity_type,
                ft.description,
                ft.reference_number,
                ft.payment_method,
                ft.amount,
                ft.created_by,
                ft.is_void,
                ft.void_reason
            FROM finance_transactions AS ft
            JOIN finance_categories AS fc ON fc.id = ft.category_id
            WHERE ft.id = ? AND fc.direction = 'OUT'
            LIMIT 1;
            """,
            (transaction_id,),
        ).fetchone()
        if row is None:
            return None
        return self._map_expense_row(row)

    def fetch_categories(self, *, include_inactive: bool = True) -> list[CategoryItem]:
        """Mengambil daftar kategori pengeluaran kas untuk form dan filter.

        Args:
            include_inactive: Jika True, kategori nonaktif ikut dikembalikan
                agar tetap dapat dipilih pada filter riwayat.

        Returns:
            Daftar kategori berarah keluar yang diurutkan berdasarkan nama.
        """
        with closing(self._connect()) as conn:
            return self._fetch_categories(conn, include_inactive=include_inactive)

    def fetch_payment_methods(self) -> list[str]:
        """Mengambil daftar metode pembayaran untuk combo box form.

        Returns:
            Daftar metode pembayaran bawaan ditambah metode tersimpan.
        """
        with closing(self._connect()) as conn:
            return self._fetch_payment_methods(conn)

    def fetch_expenses(self, filter_data: ExpenseFilter) -> list[ExpenseRow]:
        """Mengambil riwayat pengeluaran sesuai filter halaman.

        Args:
            filter_data: Kriteria filter dari widget filter halaman.

        Returns:
            Daftar transaksi terbaru lebih dahulu.
        """
        with closing(self._connect()) as conn:
            return self._fetch_expenses(conn, filter_data)

    def fetch_summary(self, filter_data: ExpenseFilter) -> ExpenseSummary:
        """Menghitung ringkasan statistik pengeluaran aktif.

        Args:
            filter_data: Kriteria filter dari widget filter halaman.

        Returns:
            Objek ExpenseSummary untuk kartu ringkasan.
        """
        with closing(self._connect()) as conn:
            return self._fetch_summary(conn, filter_data)

    def load_page_data(self, filter_data: ExpenseFilter) -> PengeluaranPageData:
        """Memuat seluruh data yang dibutuhkan halaman dalam satu koneksi.

        Args:
            filter_data: Kriteria filter dari widget filter halaman.

        Returns:
            Paket data berisi riwayat, ringkasan, kategori, dan metode bayar.
        """
        with closing(self._connect()) as conn:
            categories = self._fetch_categories(conn, include_inactive=True)
            payment_methods = self._fetch_payment_methods(conn)
            rows = self._fetch_expenses(conn, filter_data)
            summary = self._fetch_summary(conn, filter_data)
        return PengeluaranPageData(
            rows=rows,
            summary=summary,
            categories=categories,
            payment_methods=payment_methods,
        )

    def create_expense(
        self,
        data: ExpenseInput,
        created_by: str = DEFAULT_CREATED_BY,
    ) -> ExpenseRow:
        """Menyimpan satu transaksi pengeluaran baru ke database.

        Validasi mencakup keberadaan kategori, status aktif kategori, nominal
        positif, keterangan wajib, metode pembayaran, dan format tanggal.

        Args:
            data: Data input pengeluaran dari form.
            created_by: Nama pengguna yang mencatat transaksi.

        Returns:
            Objek ExpenseRow dari transaksi yang baru disimpan.

        Raises:
            ValueError: Jika data input tidak memenuhi aturan bisnis.
            RuntimeError: Jika baris hasil insert tidak dapat dibaca kembali.
        """
        category_id = data["category_id"]
        if category_id <= 0:
            raise ValueError("Kategori pengeluaran harus dipilih.")

        amount = data["amount"]
        if amount <= 0:
            raise ValueError("Nominal pengeluaran harus lebih dari Rp 0.")

        description = data["description"].strip()
        if not description:
            raise ValueError("Keterangan pengeluaran tidak boleh kosong.")

        transaction_date = self._normalize_transaction_date(data["transaction_date"])
        payment_method = data["payment_method"].strip() or "Tunai"
        reference_value = data["reference_number"]
        reference_number = reference_value.strip() if reference_value else None
        if not reference_number:
            reference_number = None
        clean_created_by = created_by.strip() or DEFAULT_CREATED_BY

        with closing(self._connect()) as conn:
            category = conn.execute(
                """
                SELECT name, is_active
                FROM finance_categories
                WHERE id = ? AND direction = 'OUT'
                LIMIT 1;
                """,
                (category_id,),
            ).fetchone()
            if category is None:
                raise ValueError("Kategori pengeluaran tidak ditemukan.")
            if int(category["is_active"]) != 1:
                raise ValueError(
                    f"Kategori '{category['name']}' sudah nonaktif sehingga "
                    "tidak dapat dipakai untuk transaksi baru."
                )

            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO finance_transactions (
                        category_id,
                        transaction_date,
                        amount,
                        payment_method,
                        reference_number,
                        description,
                        created_by
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        category_id,
                        transaction_date,
                        amount,
                        payment_method,
                        reference_number,
                        description,
                        clean_created_by,
                    ),
                )
                new_id = cursor.lastrowid

            if new_id is None:
                raise RuntimeError("Transaksi pengeluaran gagal disimpan.")

            saved_row = self._fetch_expense_by_id(conn, new_id)

        if saved_row is None:
            raise RuntimeError("Transaksi pengeluaran tersimpan tetapi tidak terbaca.")
        return saved_row

    def void_expense(self, transaction_id: int, reason: str) -> ExpenseRow:
        """Membatalkan transaksi pengeluaran aktif tanpa menghapus datanya.

        Args:
            transaction_id: ID transaksi yang akan dibatalkan.
            reason: Alasan pembatalan yang wajib diisi.

        Returns:
            Objek ExpenseRow terbaru dengan status dibatalkan.

        Raises:
            ValueError: Jika ID tidak valid, transaksi tidak ditemukan,
                transaksi sudah dibatalkan, atau alasan kosong.
            RuntimeError: Jika baris hasil pembaruan tidak dapat dibaca kembali.
        """
        if transaction_id <= 0:
            raise ValueError("ID transaksi pengeluaran tidak valid.")

        clean_reason = reason.strip()
        if not clean_reason:
            raise ValueError("Alasan pembatalan harus diisi.")

        with closing(self._connect()) as conn:
            existing = conn.execute(
                """
                SELECT ft.id, ft.is_void
                FROM finance_transactions AS ft
                JOIN finance_categories AS fc ON fc.id = ft.category_id
                WHERE ft.id = ? AND fc.direction = 'OUT'
                LIMIT 1;
                """,
                (transaction_id,),
            ).fetchone()
            if existing is None:
                raise ValueError(
                    f"Transaksi pengeluaran dengan ID {transaction_id} tidak ditemukan."
                )
            if int(existing["is_void"]) == 1:
                raise ValueError("Transaksi pengeluaran tersebut sudah dibatalkan.")

            with conn:
                conn.execute(
                    """
                    UPDATE finance_transactions
                    SET is_void = 1, void_reason = ?
                    WHERE id = ?;
                    """,
                    (clean_reason, transaction_id),
                )

            voided_row = self._fetch_expense_by_id(conn, transaction_id)

        if voided_row is None:
            raise RuntimeError("Transaksi pengeluaran gagal dibatalkan.")
        return voided_row
