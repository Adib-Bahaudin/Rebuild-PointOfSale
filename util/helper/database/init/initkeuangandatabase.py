"""Modul inisialisasi skema rekap keuangan masuk dan keluar.

Tabel transaksi yang sudah ada tidak diubah. Pembayaran penjualan dan pembelian
dibaca dari tabel pembayaran masing-masing, sedangkan perpindahan uang lain dicatat
pada tabel keuangan baru. Rekap disediakan sebagai view agar selalu mengikuti data
sumber tanpa menyalin nilainya.

Penjualan lama yang hanya menyimpan nominal pada header ``sales`` dilengkapi baris
``sale_payments`` oleh proses migrasi pada modul transaksi. View
``v_payment_mismatch`` hanya menandai transaksi yang benar-benar tidak konsisten
antara header dan rincian pembayaran, sehingga penjualan lunas langsung tidak lagi
dianggap selisih.

Modul ini dijalankan setelah ``init_transaksi_database``.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TypedDict

from sqlcipher3 import dbapi2 as sqlite3

from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection

logger = logging.getLogger(__name__)


class KeuanganInitializationResult(TypedDict):
    """Ringkasan hasil inisialisasi skema keuangan.

    Attributes:
        db_path: Lokasi absolut file database.
        created_tables: Nama tabel keuangan yang baru dibuat.
        views: Nama view keuangan yang berhasil diverifikasi.
        is_ready: Status kelengkapan seluruh tabel dan view keuangan.
    """

    db_path: str
    created_tables: list[str]
    views: list[str]
    is_ready: bool


class KeuanganDatabaseInitializer:
    """Mengelola inisialisasi tabel dan view rekap keuangan.

    Attributes:
        db_path: Lokasi path file database SQLite.
    """

    REQUIRED_TABLES: tuple[str, ...] = (
        "customers",
        "suppliers",
        "sales",
        "sale_payments",
        "purchases",
        "purchase_payments",
    )

    TABLE_SCHEMAS: dict[str, str] = {
        "finance_categories": """
            CREATE TABLE IF NOT EXISTS finance_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                direction TEXT NOT NULL CHECK (direction IN ('IN', 'OUT')),
                activity_type TEXT NOT NULL DEFAULT 'OPERATIONAL'
                    CHECK (activity_type IN ('OPERATIONAL', 'NON_OPERATIONAL')),
                is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
            );
        """,
        "finance_transactions": """
            CREATE TABLE IF NOT EXISTS finance_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                transaction_date TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
                    CHECK (date(transaction_date) IS NOT NULL),
                amount INTEGER NOT NULL CHECK (amount > 0),
                payment_method TEXT NOT NULL DEFAULT 'Tunai',
                reference_number TEXT NULL,
                description TEXT NOT NULL,
                created_by TEXT NOT NULL DEFAULT 'KASIR',
                is_void INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0, 1)),
                void_reason TEXT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (category_id) REFERENCES finance_categories(id)
                    ON DELETE NO ACTION ON UPDATE NO ACTION
            );
        """,
    }

    DEFAULT_CATEGORIES: tuple[tuple[str, str, str], ...] = (
        ("Pendapatan Lain-lain", "IN", "OPERATIONAL"),
        ("Saldo Awal", "IN", "NON_OPERATIONAL"),
        ("Tambahan Modal", "IN", "NON_OPERATIONAL"),
        ("Penerimaan Pinjaman", "IN", "NON_OPERATIONAL"),
        ("Gaji Karyawan", "OUT", "OPERATIONAL"),
        ("Listrik, Air, dan Internet", "OUT", "OPERATIONAL"),
        ("Sewa Tempat", "OUT", "OPERATIONAL"),
        ("Transportasi", "OUT", "OPERATIONAL"),
        ("Perlengkapan Toko", "OUT", "OPERATIONAL"),
        ("Pengeluaran Lain-lain", "OUT", "OPERATIONAL"),
        ("Pembayaran Pinjaman", "OUT", "NON_OPERATIONAL"),
        ("Pengambilan Pemilik (Prive)", "OUT", "NON_OPERATIONAL"),
    )

    INDEX_STATEMENTS: tuple[str, ...] = (
        """
        CREATE INDEX IF NOT EXISTS idx_finance_transactions_date
        ON finance_transactions (transaction_date)
        WHERE is_void = 0;
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_finance_transactions_category
        ON finance_transactions (category_id);
        """,
    )

    TRIGGER_STATEMENTS: tuple[str, ...] = (
        """
        CREATE TRIGGER IF NOT EXISTS trg_finance_categories_lock_direction
        BEFORE UPDATE OF direction ON finance_categories
        WHEN NEW.direction <> OLD.direction
            AND EXISTS (
                SELECT 1 FROM finance_transactions WHERE category_id = OLD.id
            )
        BEGIN
            SELECT RAISE(
                ABORT,
                'Arah kategori yang sudah dipakai tidak boleh diubah'
            );
        END;
        """,
        """
        CREATE TRIGGER IF NOT EXISTS trg_finance_transactions_no_delete
        BEFORE DELETE ON finance_transactions
        BEGIN
            SELECT RAISE(
                ABORT,
                'Gunakan is_void = 1 untuk membatalkan catatan kas'
            );
        END;
        """,
    )

    VIEW_SCHEMAS: dict[str, str] = {
        "v_cash_flow": """
            CREATE VIEW IF NOT EXISTS v_cash_flow AS
            SELECT
                'SALE' AS source_type,
                sp.id AS source_id,
                sp.payment_date AS transaction_date,
                'IN' AS direction,
                'OPERATIONAL' AS activity_type,
                'Penjualan' AS category_name,
                s.invoice_number AS reference_number,
                COALESCE(c.name, 'Umum') AS party_name,
                sp.payment_method AS payment_method,
                sp.amount AS amount_in,
                0 AS amount_out,
                sp.notes AS description
            FROM sale_payments AS sp
            JOIN sales AS s ON s.id = sp.sale_id
            LEFT JOIN customers AS c ON c.id = s.customer_id
            WHERE s.status = 'COMPLETED'

            UNION ALL

            SELECT
                'SALE_HEADER' AS source_type,
                s.id AS source_id,
                s.sale_date AS transaction_date,
                'IN' AS direction,
                'OPERATIONAL' AS activity_type,
                'Penjualan' AS category_name,
                s.invoice_number AS reference_number,
                COALESCE(c.name, 'Umum') AS party_name,
                s.payment_method AS payment_method,
                s.amount_paid - COALESCE(s.change_amount, 0) AS amount_in,
                0 AS amount_out,
                'Pembayaran dibaca dari header penjualan' AS description
            FROM sales AS s
            LEFT JOIN customers AS c ON c.id = s.customer_id
            WHERE s.status = 'COMPLETED'
                AND s.amount_paid - COALESCE(s.change_amount, 0) > 0
                AND NOT EXISTS (
                    SELECT 1
                    FROM sale_payments AS sp
                    WHERE sp.sale_id = s.id
                )

            UNION ALL

            SELECT
                'PURCHASE' AS source_type,
                pp.id AS source_id,
                pp.payment_date AS transaction_date,
                'OUT' AS direction,
                'OPERATIONAL' AS activity_type,
                'Pembelian Barang' AS category_name,
                p.invoice_number AS reference_number,
                COALESCE(sup.name, 'Umum') AS party_name,
                pp.payment_method AS payment_method,
                0 AS amount_in,
                pp.amount AS amount_out,
                pp.notes AS description
            FROM purchase_payments AS pp
            JOIN purchases AS p ON p.id = pp.purchase_id
            LEFT JOIN suppliers AS sup ON sup.id = p.supplier_id
            WHERE p.status = 'COMPLETED'

            UNION ALL

            SELECT
                'MANUAL' AS source_type,
                ft.id AS source_id,
                ft.transaction_date AS transaction_date,
                fc.direction AS direction,
                fc.activity_type AS activity_type,
                fc.name AS category_name,
                ft.reference_number AS reference_number,
                NULL AS party_name,
                ft.payment_method AS payment_method,
                CASE WHEN fc.direction = 'IN' THEN ft.amount ELSE 0 END AS amount_in,
                CASE WHEN fc.direction = 'OUT' THEN ft.amount ELSE 0 END
                    AS amount_out,
                ft.description AS description
            FROM finance_transactions AS ft
            JOIN finance_categories AS fc ON fc.id = ft.category_id
            WHERE ft.is_void = 0;
        """,
        "v_cash_flow_daily": """
            CREATE VIEW IF NOT EXISTS v_cash_flow_daily AS
            SELECT
                date(transaction_date) AS period,
                SUM(amount_in) AS total_in,
                SUM(amount_out) AS total_out,
                SUM(amount_in) - SUM(amount_out) AS net_amount
            FROM v_cash_flow
            GROUP BY date(transaction_date);
        """,
        "v_cash_flow_monthly": """
            CREATE VIEW IF NOT EXISTS v_cash_flow_monthly AS
            SELECT
                strftime('%Y-%m', transaction_date) AS period,
                SUM(amount_in) AS total_in,
                SUM(amount_out) AS total_out,
                SUM(amount_in) - SUM(amount_out) AS net_amount
            FROM v_cash_flow
            GROUP BY strftime('%Y-%m', transaction_date);
        """,
        "v_payment_mismatch": """
            CREATE VIEW IF NOT EXISTS v_payment_mismatch AS
            SELECT
                'SALE' AS source_type,
                s.id AS source_id,
                s.invoice_number AS invoice_number,
                s.amount_paid AS amount_paid,
                COALESCE(SUM(sp.amount), 0) AS recorded_payments
            FROM sales AS s
            LEFT JOIN sale_payments AS sp ON sp.sale_id = s.id
            WHERE s.status = 'COMPLETED'
            GROUP BY s.id
            HAVING s.amount_paid <> COALESCE(SUM(sp.amount), 0)
                AND s.amount_paid
                    <> COALESCE(SUM(sp.amount), 0)
                        + COALESCE(s.change_amount, 0)

            UNION ALL

            SELECT
                'PURCHASE' AS source_type,
                p.id AS source_id,
                p.invoice_number AS invoice_number,
                p.amount_paid AS amount_paid,
                COALESCE(SUM(pp.amount), 0) AS recorded_payments
            FROM purchases AS p
            LEFT JOIN purchase_payments AS pp ON pp.purchase_id = p.id
            WHERE p.status = 'COMPLETED'
            GROUP BY p.id
            HAVING p.amount_paid <> COALESCE(SUM(pp.amount), 0);
        """,
    }

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi instance KeuanganDatabaseInitializer.

        Args:
            db_path: Path file database atau None untuk memakai DEFAULT_DB_PATH.
        """
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    def _connect(self) -> sqlite3.Connection:
        """Membuka koneksi ke database yang sudah ada.

        Returns:
            Objek koneksi database dengan foreign key dan mode WAL aktif.
        """
        return create_sqlite_connection(
            self.db_path,
            require_exists=True,
            row_factory=False,
            foreign_keys=True,
            wal_mode=True,
        )

    @staticmethod
    def _get_object_names(
        conn: sqlite3.Connection,
        object_type: str,
    ) -> set[str]:
        """Mengambil nama objek database berdasarkan tipenya.

        Args:
            conn: Koneksi database aktif.
            object_type: Jenis objek pada sqlite_master, misalnya table atau view.

        Returns:
            Himpunan nama objek yang ditemukan.
        """
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = ?;",
            (object_type,),
        )
        return {row[0] for row in cursor.fetchall()}

    def _seed_default_categories(self, conn: sqlite3.Connection) -> None:
        """Mengisi kategori bawaan hanya jika tabel kategori masih kosong.

        Args:
            conn: Koneksi database aktif.
        """
        has_category = conn.execute(
            "SELECT 1 FROM finance_categories LIMIT 1;"
        ).fetchone()
        if has_category is not None:
            return

        conn.executemany(
            """
            INSERT INTO finance_categories (name, direction, activity_type)
            VALUES (?, ?, ?);
            """,
            self.DEFAULT_CATEGORIES,
        )

    def initialize(self) -> KeuanganInitializationResult:
        """Membuat dan memverifikasi skema rekap keuangan secara idempoten.

        Returns:
            Ringkasan tabel yang dibuat dan view yang berhasil diverifikasi.

        Raises:
            RuntimeError: Jika tabel transaksi yang dibutuhkan belum lengkap.
            sqlite3.Error: Jika operasi database gagal.
        """
        try:
            with self._connect() as conn:
                tables_before = self._get_object_names(conn, "table")
                missing = [
                    table
                    for table in self.REQUIRED_TABLES
                    if table not in tables_before
                ]
                if missing:
                    raise RuntimeError(
                        "Tabel transaksi belum lengkap: " + ", ".join(missing)
                    )

                for schema_sql in self.TABLE_SCHEMAS.values():
                    conn.execute(schema_sql)

                self._seed_default_categories(conn)

                for statement in (
                    *self.INDEX_STATEMENTS,
                    *self.TRIGGER_STATEMENTS,
                ):
                    conn.execute(statement)

                for view_name in self.VIEW_SCHEMAS:
                    conn.execute(f"DROP VIEW IF EXISTS {view_name};")

                for view_sql in self.VIEW_SCHEMAS.values():
                    conn.execute(view_sql)

                conn.commit()

                created_tables = [
                    table for table in self.TABLE_SCHEMAS if table not in tables_before
                ]
                tables_after = self._get_object_names(conn, "table")
                views_after = self._get_object_names(conn, "view")
                available_views = sorted(
                    view for view in self.VIEW_SCHEMAS if view in views_after
                )
                is_ready = all(
                    table in tables_after for table in self.TABLE_SCHEMAS
                ) and all(view in views_after for view in self.VIEW_SCHEMAS)

            logger.info("Inisialisasi skema keuangan berhasil")
            return {
                "db_path": str(self.db_path.resolve()),
                "created_tables": created_tables,
                "views": available_views,
                "is_ready": is_ready,
            }
        except sqlite3.Error:
            logger.exception("Terjadi kesalahan pada database SQLite")
            raise


def init_keuangan_database(
    db_path: str | Path | None = None,
) -> KeuanganInitializationResult:
    """Menjalankan inisialisasi skema rekap keuangan.

    Args:
        db_path: Path file database atau None untuk memakai DEFAULT_DB_PATH.

    Returns:
        Ringkasan hasil inisialisasi skema keuangan.
    """
    return KeuanganDatabaseInitializer(db_path=db_path).initialize()
