"""Logika bisnis dan akses database untuk halaman Pemasukan Kas.

Modul ini mengelola kategori kas masuk, metode pembayaran, penyimpanan dan
pembatalan transaksi, riwayat terfilter, serta ringkasan statistik. Data disimpan
pada tabel ``finance_categories`` dan ``finance_transactions`` yang dibuat oleh
``initkeuangandatabase``.

Modul ini tidak mengimpor komponen antarmuka maupun Qt. Struktur data pada modul
merupakan kontrak backend yang dapat diterjemahkan oleh penghubung ke struktur
data halaman tanpa mencampurkan akses database dengan tampilan.
"""

from __future__ import annotations

import logging
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from typing import Final, TypedDict

from sqlcipher3 import dbapi2 as sqlite3

from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection

logger = logging.getLogger(__name__)

DEFAULT_CREATED_BY: Final[str] = "KASIR"
DEFAULT_PAYMENT_METHODS: Final[tuple[str, ...]] = (
    "Tunai",
    "Transfer Bank",
    "QRIS",
    "E-Wallet",
    "Giro / Cek",
)
SUPPORTED_ACTIVITY_TYPES: Final[tuple[str, ...]] = (
    "OPERATIONAL",
    "NON_OPERATIONAL",
)
TRANSACTION_DATE_FORMATS: Final[tuple[str, ...]] = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)


class IncomeCategoryItem(TypedDict):
    """Data kategori kas masuk yang tersedia bagi halaman.

    Attributes:
        id: ID unik kategori pada tabel finance_categories.
        name: Nama kategori yang ditampilkan kepada pengguna.
        activity_type: Tipe aktivitas OPERATIONAL atau NON_OPERATIONAL.
        is_active: Status keaktifan kategori untuk transaksi baru.
    """

    id: int
    name: str
    activity_type: str
    is_active: bool


class IncomeInput(TypedDict):
    """Data yang diperlukan untuk mencatat satu transaksi kas masuk.

    Attributes:
        category_id: ID kategori terpilih atau None jika belum dipilih.
        transaction_date: Tanggal transaksi dalam format yang didukung backend.
        amount: Nominal kas masuk dalam Rupiah bulat.
        payment_method: Nama metode pembayaran.
        reference_number: Nomor referensi opsional.
        description: Keterangan wajib transaksi.
    """

    category_id: int | None
    transaction_date: str
    amount: int
    payment_method: str
    reference_number: str | None
    description: str


class IncomeRow(TypedDict):
    """Satu baris transaksi kas masuk dari database.

    Attributes:
        id: ID unik transaksi.
        transaction_date: Tanggal dan waktu transaksi.
        category_name: Nama kategori kas masuk.
        activity_type: Tipe aktivitas kategori.
        description: Keterangan transaksi.
        reference_number: Nomor referensi atau None.
        payment_method: Metode pembayaran.
        amount: Nominal dalam Rupiah bulat.
        created_by: Nama pengguna pencatat.
        is_void: Nilai 1 untuk transaksi batal atau 0 untuk aktif.
        void_reason: Alasan pembatalan atau None.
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
    """Kriteria pencarian riwayat dan ringkasan kas masuk.

    Attributes:
        date_from: Tanggal awal dalam format YYYY-MM-DD.
        date_to: Tanggal akhir dalam format YYYY-MM-DD.
        category_id: ID kategori atau None untuk semua kategori.
        activity_type: Tipe aktivitas atau None untuk semua jenis.
        is_void: Status pembatalan atau None untuk semua status.
        keyword: Kata kunci pada keterangan atau nomor referensi.
    """

    date_from: str
    date_to: str
    category_id: int | None
    activity_type: str | None
    is_void: int | None
    keyword: str


class IncomeSummary(TypedDict):
    """Ringkasan transaksi kas masuk aktif sesuai filter.

    Attributes:
        total: Total nominal kas masuk aktif.
        operational: Total nominal kategori operasional.
        non_operational: Total nominal kategori non-operasional.
        count: Jumlah transaksi kas masuk aktif.
    """

    total: int
    operational: int
    non_operational: int
    count: int


class PemasukanPageData(TypedDict):
    """Paket data lengkap untuk memuat halaman Pemasukan Kas.

    Attributes:
        rows: Riwayat kas masuk sesuai filter aktif.
        summary: Ringkasan transaksi aktif sesuai filter.
        categories: Seluruh kategori kas masuk untuk form dan filter.
        payment_methods: Pilihan metode pembayaran untuk form.
    """

    rows: list[IncomeRow]
    summary: IncomeSummary
    categories: list[IncomeCategoryItem]
    payment_methods: list[str]


class PemasukanRepository:
    """Lapisan logika bisnis dan akses database pemasukan kas.

    Seluruh pembacaan dan perubahan dibatasi pada kategori berarah ``IN``.
    Transaksi tidak dihapus secara fisik karena pembatalan harus memakai kolom
    ``is_void`` dan ``void_reason`` sesuai aturan database.

    Attributes:
        db_path: Lokasi file database SQLCipher aplikasi.
    """

    REQUIRED_TABLES: Final[tuple[str, ...]] = (
        "finance_categories",
        "finance_transactions",
    )

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi repository dengan lokasi database target.

        Args:
            db_path: Path database opsional, atau None untuk DEFAULT_DB_PATH.
        """
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    def _connect(self) -> sqlite3.Connection:
        """Membuka koneksi database dengan konfigurasi standar aplikasi.

        Returns:
            Koneksi database dengan row factory dan foreign key aktif.

        Raises:
            FileNotFoundError: Jika file database belum tersedia.
            RuntimeError: Jika database tidak dapat didekripsi.
            sqlite3.Error: Jika koneksi database gagal dibuat.
        """
        return create_sqlite_connection(
            self.db_path,
            require_exists=True,
            row_factory=True,
            foreign_keys=True,
            wal_mode=True,
        )

    def is_ready(self) -> bool:
        """Memeriksa ketersediaan tabel yang diperlukan halaman.

        Returns:
            True jika database dan seluruh tabel keuangan tersedia.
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
                return set(self.REQUIRED_TABLES).issubset(available)
        except sqlite3.Error:
            logger.exception("Gagal memverifikasi tabel keuangan pemasukan")
            return False

    @staticmethod
    def _parse_filter_date(raw_value: str, field_label: str) -> date:
        """Mengurai tanggal filter berformat ISO menjadi objek tanggal.

        Args:
            raw_value: Nilai tanggal mentah berformat YYYY-MM-DD.
            field_label: Nama field untuk pesan kesalahan validasi.

        Returns:
            Objek tanggal hasil parsing.

        Raises:
            ValueError: Jika tanggal kosong atau formatnya tidak valid.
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
        """Menormalkan tanggal transaksi ke format penyimpanan database.

        Args:
            raw_value: Tanggal saja atau tanggal dan waktu dari form.

        Returns:
            Tanggal terformat YYYY-MM-DD HH:MM:SS.

        Raises:
            ValueError: Jika format tanggal transaksi tidak dikenali.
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
        """Menggabungkan metode pembayaran bawaan dan metode tersimpan.

        Args:
            extra_methods: Nama metode yang ditemukan pada database.

        Returns:
            Daftar metode unik dengan metode bawaan di urutan awal.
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

    @staticmethod
    def _escape_like_pattern(raw_text: str) -> str:
        """Melindungi karakter pola LIKE pada kata kunci pengguna.

        Args:
            raw_text: Kata kunci pencarian mentah.

        Returns:
            Kata kunci dengan karakter khusus LIKE yang telah diloloskan.
        """
        escaped = raw_text.replace("\\", "\\\\")
        escaped = escaped.replace("%", "\\%")
        return escaped.replace("_", "\\_")

    def _build_filter_clause(
        self,
        filter_data: IncomeFilter,
        *,
        include_void_filter: bool = True,
    ) -> tuple[str, list[str | int]]:
        """Menyusun klausa filter SQL dan parameter terikatnya.

        Args:
            filter_data: Kriteria filter dari halaman pemasukan.
            include_void_filter: Menentukan apakah status pembatalan ikut
                dimasukkan ke klausa filter.

        Returns:
            Klausa WHERE tanpa kata kunci WHERE dan daftar parameter SQL.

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
            "fc.direction = 'IN'",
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

        is_void = filter_data["is_void"]
        if include_void_filter and is_void in (0, 1):
            conditions.append("ft.is_void = ?")
            params.append(is_void)

        keyword = filter_data["keyword"].strip()
        if keyword:
            pattern = f"%{self._escape_like_pattern(keyword)}%"
            conditions.append(
                "(LOWER(ft.description) LIKE LOWER(?) ESCAPE '\\' "
                "OR LOWER(COALESCE(ft.reference_number, '')) "
                "LIKE LOWER(?) ESCAPE '\\')"
            )
            params.extend([pattern, pattern])

        return " AND ".join(conditions), params

    @staticmethod
    def _map_income_row(row: sqlite3.Row) -> IncomeRow:
        """Mengonversi hasil query menjadi struktur transaksi kas masuk.

        Args:
            row: Baris gabungan finance_transactions dan finance_categories.

        Returns:
            Struktur IncomeRow dengan tipe nilai yang sesuai kontrak.
        """
        reference_value = row["reference_number"]
        void_reason_value = row["void_reason"]
        return IncomeRow(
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

    @staticmethod
    def _fetch_categories(
        conn: sqlite3.Connection,
        *,
        include_inactive: bool,
    ) -> list[IncomeCategoryItem]:
        """Mengambil kategori berarah masuk dari database.

        Args:
            conn: Koneksi database aktif.
            include_inactive: Menentukan apakah kategori nonaktif disertakan.

        Returns:
            Daftar kategori kas masuk yang diurutkan berdasarkan nama.
        """
        query = """
            SELECT id, name, activity_type, is_active
            FROM finance_categories
            WHERE direction = 'IN'
        """
        if not include_inactive:
            query += " AND is_active = 1"
        query += " ORDER BY name COLLATE NOCASE ASC;"

        rows = conn.execute(query).fetchall()
        return [
            IncomeCategoryItem(
                id=int(row["id"]),
                name=str(row["name"]),
                activity_type=str(row["activity_type"]),
                is_active=int(row["is_active"]) == 1,
            )
            for row in rows
        ]

    def _fetch_payment_methods(self, conn: sqlite3.Connection) -> list[str]:
        """Mengambil metode pembayaran yang pernah digunakan pada catatan kas.

        Args:
            conn: Koneksi database aktif.

        Returns:
            Daftar metode bawaan beserta metode tambahan yang tersimpan.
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

    def _fetch_incomes(
        self,
        conn: sqlite3.Connection,
        filter_data: IncomeFilter,
    ) -> list[IncomeRow]:
        """Mengambil riwayat kas masuk sesuai kriteria filter.

        Args:
            conn: Koneksi database aktif.
            filter_data: Kriteria filter riwayat dari halaman.

        Returns:
            Daftar transaksi terbaru lebih dahulu.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
            sqlite3.Error: Jika query riwayat gagal.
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
        return [self._map_income_row(row) for row in rows]

    def _fetch_summary(
        self,
        conn: sqlite3.Connection,
        filter_data: IncomeFilter,
    ) -> IncomeSummary:
        """Menghitung ringkasan kas masuk aktif sesuai filter.

        Transaksi yang dibatalkan selalu dikecualikan dari ringkasan. Pilihan
        status pada filter hanya memengaruhi baris riwayat, sedangkan filter
        lainnya tetap diterapkan pada ringkasan.

        Args:
            conn: Koneksi database aktif.
            filter_data: Kriteria filter yang sedang aktif.

        Returns:
            Total, komposisi aktivitas, dan jumlah transaksi aktif.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
            sqlite3.Error: Jika query ringkasan gagal.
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
            return IncomeSummary(
                total=0,
                operational=0,
                non_operational=0,
                count=0,
            )
        return IncomeSummary(
            total=int(row["total"]),
            operational=int(row["operational"]),
            non_operational=int(row["non_operational"]),
            count=int(row["count"]),
        )

    def _fetch_income_by_id(
        self,
        conn: sqlite3.Connection,
        transaction_id: int,
    ) -> IncomeRow | None:
        """Mengambil satu transaksi kas masuk berdasarkan ID.

        Args:
            conn: Koneksi database aktif.
            transaction_id: ID transaksi pada finance_transactions.

        Returns:
            IncomeRow jika transaksi berarah masuk ditemukan, atau None.

        Raises:
            sqlite3.Error: Jika query transaksi gagal.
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
            WHERE ft.id = ? AND fc.direction = 'IN'
            LIMIT 1;
            """,
            (transaction_id,),
        ).fetchone()
        if row is None:
            return None
        return self._map_income_row(row)

    def fetch_categories(
        self,
        *,
        include_inactive: bool = True,
    ) -> list[IncomeCategoryItem]:
        """Mengambil daftar kategori untuk form dan filter pemasukan.

        Args:
            include_inactive: Jika True, kategori nonaktif ikut dikembalikan
                untuk kebutuhan filter riwayat.

        Returns:
            Daftar kategori kas masuk berdasarkan urutan nama.

        Raises:
            FileNotFoundError: Jika file database tidak tersedia.
            sqlite3.Error: Jika query kategori gagal.
        """
        with closing(self._connect()) as conn:
            return self._fetch_categories(conn, include_inactive=include_inactive)

    def fetch_payment_methods(self) -> list[str]:
        """Mengambil pilihan metode pembayaran untuk form.

        Returns:
            Daftar metode pembayaran bawaan dan metode tersimpan.

        Raises:
            FileNotFoundError: Jika file database tidak tersedia.
            sqlite3.Error: Jika query metode pembayaran gagal.
        """
        with closing(self._connect()) as conn:
            return self._fetch_payment_methods(conn)

    def fetch_incomes(self, filter_data: IncomeFilter) -> list[IncomeRow]:
        """Mengambil riwayat pemasukan sesuai filter halaman.

        Args:
            filter_data: Kriteria filter dari widget filter halaman.

        Returns:
            Daftar transaksi kas masuk terbaru lebih dahulu.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
            FileNotFoundError: Jika file database tidak tersedia.
            sqlite3.Error: Jika query riwayat gagal.
        """
        with closing(self._connect()) as conn:
            return self._fetch_incomes(conn, filter_data)

    def fetch_summary(self, filter_data: IncomeFilter) -> IncomeSummary:
        """Menghitung ringkasan statistik pemasukan aktif.

        Args:
            filter_data: Kriteria filter dari widget filter halaman.

        Returns:
            Objek ringkasan untuk kartu statistik halaman.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
            FileNotFoundError: Jika file database tidak tersedia.
            sqlite3.Error: Jika query ringkasan gagal.
        """
        with closing(self._connect()) as conn:
            return self._fetch_summary(conn, filter_data)

    def load_page_data(self, filter_data: IncomeFilter) -> PemasukanPageData:
        """Memuat seluruh kebutuhan halaman dalam satu koneksi database.

        Args:
            filter_data: Kriteria filter riwayat dan ringkasan.

        Returns:
            Paket riwayat, ringkasan, kategori, dan metode pembayaran.

        Raises:
            ValueError: Jika tanggal filter tidak valid.
            FileNotFoundError: Jika file database tidak tersedia.
            sqlite3.Error: Jika salah satu query pemuatan gagal.
        """
        with closing(self._connect()) as conn:
            categories = self._fetch_categories(conn, include_inactive=True)
            payment_methods = self._fetch_payment_methods(conn)
            rows = self._fetch_incomes(conn, filter_data)
            summary = self._fetch_summary(conn, filter_data)
        return PemasukanPageData(
            rows=rows,
            summary=summary,
            categories=categories,
            payment_methods=payment_methods,
        )

    def create_income(
        self,
        data: IncomeInput,
        created_by: str = DEFAULT_CREATED_BY,
    ) -> IncomeRow:
        """Menyimpan transaksi kas masuk baru setelah validasi bisnis.

        Args:
            data: Data transaksi dari form pemasukan.
            created_by: Nama pengguna yang mencatat transaksi.

        Returns:
            Data transaksi yang baru disimpan dan dibaca kembali.

        Raises:
            ValueError: Jika input tidak memenuhi aturan bisnis.
            RuntimeError: Jika hasil penyimpanan tidak dapat dibaca kembali.
            FileNotFoundError: Jika file database tidak tersedia.
            sqlite3.Error: Jika operasi penyimpanan database gagal.
        """
        category_id = data["category_id"]
        if category_id is None or category_id <= 0:
            raise ValueError("Kategori pemasukan harus dipilih.")

        amount = data["amount"]
        if amount <= 0:
            raise ValueError("Nominal pemasukan harus lebih dari Rp 0.")

        description = data["description"].strip()
        if not description:
            raise ValueError("Keterangan pemasukan tidak boleh kosong.")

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
                WHERE id = ? AND direction = 'IN'
                LIMIT 1;
                """,
                (category_id,),
            ).fetchone()
            if category is None:
                raise ValueError("Kategori pemasukan tidak ditemukan.")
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
                raise RuntimeError("Transaksi pemasukan gagal disimpan.")
            saved_row = self._fetch_income_by_id(conn, new_id)

        if saved_row is None:
            raise RuntimeError("Transaksi pemasukan tersimpan tetapi tidak terbaca.")
        return saved_row

    def void_income(self, transaction_id: int, reason: str) -> IncomeRow:
        """Membatalkan transaksi kas masuk aktif tanpa menghapus datanya.

        Args:
            transaction_id: ID transaksi kas masuk yang akan dibatalkan.
            reason: Alasan pembatalan yang wajib diisi.

        Returns:
            Data transaksi terbaru dengan status dibatalkan.

        Raises:
            ValueError: Jika ID atau alasan tidak valid, transaksi bukan kas
                masuk, transaksi tidak ditemukan, atau sudah dibatalkan.
            RuntimeError: Jika hasil pembatalan tidak dapat dibaca kembali.
            FileNotFoundError: Jika file database tidak tersedia.
            sqlite3.Error: Jika operasi pembatalan database gagal.
        """
        if transaction_id <= 0:
            raise ValueError("ID transaksi pemasukan tidak valid.")

        clean_reason = reason.strip()
        if not clean_reason:
            raise ValueError("Alasan pembatalan harus diisi.")

        with closing(self._connect()) as conn:
            existing = conn.execute(
                """
                SELECT ft.id, ft.is_void
                FROM finance_transactions AS ft
                JOIN finance_categories AS fc ON fc.id = ft.category_id
                WHERE ft.id = ? AND fc.direction = 'IN'
                LIMIT 1;
                """,
                (transaction_id,),
            ).fetchone()
            if existing is None:
                raise ValueError(
                    f"Transaksi pemasukan dengan ID {transaction_id} tidak ditemukan."
                )
            if int(existing["is_void"]) == 1:
                raise ValueError("Transaksi pemasukan tersebut sudah dibatalkan.")

            with conn:
                conn.execute(
                    """
                    UPDATE finance_transactions
                    SET is_void = 1, void_reason = ?
                    WHERE id = ? AND is_void = 0;
                    """,
                    (clean_reason, transaction_id),
                )

            voided_row = self._fetch_income_by_id(conn, transaction_id)

        if voided_row is None:
            raise RuntimeError("Transaksi pemasukan gagal dibatalkan.")
        return voided_row
