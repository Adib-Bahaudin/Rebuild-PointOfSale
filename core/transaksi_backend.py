"""Modul backend pemrosesan transaksi penjualan POS dan alokasi stok FIFO.

Modul ini menyediakan lapisan akses database (repository) serta controller
PySide6 yang menghubungkan antarmuka DashboardPOS ke database SQLite sesuai
skema transaksi dan inventaris FIFO pada inittransaksidatabase.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QWidget
from sqlcipher3 import dbapi2 as sqlite3

from ui.dialog.dialogbonus import DialogBonus
from ui.dialog.dialogtip import DialogTip
from util.custominputdialog import CustomInputDialog
from util.custommessagebox import CustomMessageBox

if TYPE_CHECKING:
    from ui.dashboard_ui import DashboardPOS


from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection
from util.helper.formatrupiah import format_rupiah

logger = logging.getLogger(__name__)


class TransactionError(Exception):
    """Pengecualian dasar untuk seluruh kesalahan pemrosesan transaksi."""


class EmptyCartError(TransactionError):
    """Pengecualian saat proses pembayaran dijalankan dengan keranjang kosong."""


class InsufficientPaymentError(TransactionError):
    """Pengecualian saat nominal pembayaran kurang dari total tagihan."""


class InsufficientStockError(TransactionError):
    """Pengecualian saat stok layer FIFO tidak mencukupi kebutuhan transaksi."""


@dataclass(frozen=True)
class CatalogProduct:
    """Merepresentasikan satu entri produk barang atau jasa dari katalog database.

    Attributes:
        line_type: Jenis baris transaksi, bernilai 'ITEM' atau 'SERVICE'.
        sku: Kode SKU unik milik barang atau jasa.
        name: Nama tampilan produk atau jasa.
        category_name: Nama kategori produk atau label 'Jasa'.
        selling_price: Harga jual satuan dalam rupiah.
        item_id: ID barang pada tabel items jika line_type adalah 'ITEM'.
        service_id: ID jasa pada tabel services jika line_type adalah 'SERVICE'.
        item_unit_id: ID satuan jual pada tabel item_units untuk barang.
        variant_name: Nama varian satuan jual seperti Pcs, Rim, atau Box.
        conversion_qty: Faktor konversi satuan jual terhadap satuan dasar.
        available_stock: Estimasi sisa stok dalam satuan dasar untuk barang.
    """

    line_type: str
    sku: str
    name: str
    category_name: str
    selling_price: int
    item_id: int | None = None
    service_id: int | None = None
    item_unit_id: int | None = None
    variant_name: str = ""
    conversion_qty: float = 1.0
    available_stock: float = 0.0

    @property
    def display_type(self) -> str:
        """Menghasilkan label tipe singkat untuk ditampilkan pada tabel keranjang.

        Returns:
            String tipe item berupa 'Jasa', 'Paket', atau 'Satuan'.
        """
        if self.line_type == "SERVICE":
            return "Jasa"
        if self.conversion_qty > 1:
            return f"Paket ({self.variant_name})" if self.variant_name else "Paket"
        return self.variant_name if self.variant_name else "Satuan"

    @property
    def display_name(self) -> str:
        """Menghasilkan nama produk lengkap beserta varian satuan bila relevan.

        Returns:
            Nama tampilan produk atau jasa untuk keranjang dan detail nota.
        """
        if self.line_type == "ITEM" and self.variant_name:
            return f"{self.name} ({self.variant_name})"
        return self.name


@dataclass
class CartLineItem:
    """Merepresentasikan satu baris item yang sedang berada di keranjang belanja.

    Attributes:
        line_id: Pengenal sementara unik untuk baris keranjang pada sesi aktif.
        product: Objek CatalogProduct yang dipilih oleh kasir.
        quantity: Jumlah pembelian dalam satuan jual atau satuan jasa.
    """

    line_id: int
    product: CatalogProduct
    quantity: int = 1

    @property
    def subtotal(self) -> int:
        """Menghitung subtotal harga jual untuk baris keranjang ini.

        Returns:
            Nilai subtotal hasil perkalian harga jual dan kuantitas.
        """
        return self.product.selling_price * self.quantity

    @property
    def base_quantity(self) -> float | None:
        """Menghitung kebutuhan kuantitas dalam satuan dasar untuk produk barang.

        Returns:
            Total kuantitas satuan dasar jika bertipe 'ITEM', atau None jika 'SERVICE'.
        """
        if self.product.line_type != "ITEM":
            return None
        return float(self.quantity) * float(self.product.conversion_qty)

    def to_ui_dict(self) -> dict[str, Any]:
        """Mengonversi baris keranjang ke format dictionary milik CartPanel.

        Returns:
            Dictionary dengan kunci id, sku, name, item_type, price, qty, dan subtotal.
        """
        return {
            "id": self.line_id,
            "sku": self.product.sku,
            "name": self.product.display_name,
            "item_type": self.product.display_type,
            "price": self.product.selling_price,
            "qty": self.quantity,
            "subtotal": self.subtotal,
        }


@dataclass(frozen=True)
class TransactionResult:
    """Menyimpan ringkasan hasil transaksi penjualan yang berhasil disimpan.

    Attributes:
        sale_id: Primary key transaksi pada tabel sales.
        invoice_number: Nomor faktur unik yang dihasilkan sistem.
        sale_date: Tanggal dan waktu transaksi dalam format ISO SQLite.
        customer_name: Nama pelanggan atau 'Umum' jika kosong.
        cashier_name: Nama kasir yang memproses transaksi.
        payment_method: Metode pembayaran yang dipilih.
        subtotal: Total kotor seluruh item sebelum penyesuaian.
        discount: Nominal diskon transaksi.
        rounding: Nominal pembulatan transaksi.
        tip: Nominal tip atau bonus kasir.
        total: Total tagihan akhir transaksi.
        amount_paid: Nominal pembayaran yang diterima dari pelanggan.
        change_amount: Nominal kembalian yang diberikan ke pelanggan.
        print_receipt: Status apakah kasir memilih opsi cetak nota.
        items: Daftar salinan dictionary item yang dibeli.
        payment_status: Status pelunasan ('PAID', 'PARTIAL', 'UNPAID').
        remaining_amount: Sisa piutang/tagihan yang belum terbayar.
        due_date: Tanggal jatuh tempo pelunasan piutang.
    """

    sale_id: int
    invoice_number: str
    sale_date: str
    customer_name: str
    cashier_name: str
    payment_method: str
    subtotal: int
    discount: int
    rounding: int
    tip: int
    total: int
    amount_paid: int
    change_amount: int
    print_receipt: bool
    items: list[dict[str, Any]]
    payment_status: str = "PAID"
    remaining_amount: int = 0
    due_date: str | None = None
    note: str = ""


@dataclass(frozen=True)
class _FifoLayer:
    """Representasi internal satu layer persediaan untuk simulasi ulang FIFO."""

    id: int
    received_qty: float
    remaining_qty: float
    unit_cost: float
    received_dt: datetime


@dataclass(frozen=True)
class _FifoMovement:
    """Representasi internal satu mutasi keluar stok untuk simulasi ulang FIFO."""

    id: int
    quantity_out: float
    movement_date: str
    movement_dt: datetime


class TransactionRepository:
    """Mengelola operasi pembacaan katalog dan penyimpanan transaksi FIFO ke SQLite.

    Attributes:
        db_path: Path menuju file database SQLite transaksi.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi repository dengan lokasi database target.

        Args:
            db_path: Lokasi file database SQLite. Nilai default diambil dari
                konfigurasi sistem.
        """
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    def _connect(self) -> sqlite3.Connection:
        """Membuka koneksi SQLite dengan integritas foreign key dan row factory aktif.

        Returns:
            Objek koneksi sqlite3 siap pakai.

        Raises:
            FileNotFoundError: Jika file database tidak ditemukan di disk.
        """
        return create_sqlite_connection(self.db_path)

    def fetch_active_categories(self) -> list[str]:
        """Membaca daftar nama kategori aktif dari database secara urut alfabet.

        Returns:
            Daftar nama kategori aktif, atau list kosong jika tabel belum tersedia.
        """
        if not self.db_path.exists() or not self.db_path.is_file():
            return []

        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    SELECT name
                    FROM categories
                    WHERE is_active = 1
                    ORDER BY name COLLATE NOCASE ASC;
                    """
                )
                return [str(row[0]) for row in cursor.fetchall() if row[0]]
        except sqlite3.Error:
            logger.debug(
                "Tabel categories belum tersedia atau gagal dibaca pada %s",
                self.db_path,
            )
            return []

    def fetch_active_customers(self) -> list[dict[str, Any]]:
        """Membaca daftar pelanggan aktif dari database secara urut alfabet.

        Returns:
            Daftar dictionary berisi id, name, dan phone pelanggan aktif.
        """
        if not self.db_path.exists() or not self.db_path.is_file():
            return []

        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    SELECT id, name, COALESCE(phone, '') AS phone
                    FROM customers
                    WHERE is_active = 1
                    ORDER BY name COLLATE NOCASE ASC;
                    """
                )
                return [
                    {
                        "id": int(row["id"]),
                        "name": str(row["name"]),
                        "phone": str(row["phone"] or ""),
                    }
                    for row in cursor.fetchall()
                    if row["name"]
                ]
        except sqlite3.Error:
            logger.debug(
                "Tabel customers belum tersedia atau gagal dibaca pada %s", self.db_path
            )
            return []

    def _require_lastrowid(self, cursor: sqlite3.Cursor, table_name: str) -> int:
        """Memastikan nilai lastrowid dari cursor INSERT bertipe integer valid.

        Args:
            cursor: Objek cursor SQLite hasil eksekusi perintah INSERT.
            table_name: Nama tabel tujuan untuk konteks pesan kesalahan.

        Returns:
            Nilai primary key baris baru dalam tipe integer.

        Raises:
            TransactionError: Jika SQLite tidak mengembalikan lastrowid.
        """
        lastrowid = cursor.lastrowid
        if lastrowid is None:
            raise TransactionError(
                f"Gagal mendapatkan ID baris baru dari tabel '{table_name}'."
            )
        return lastrowid

    def fetch_active_catalog(self) -> list[CatalogProduct]:
        """Mengambil seluruh produk barang dan jasa aktif dalam satu query koneksi.

        Digunakan untuk mengisi cache autocomplete in-memory agar pencarian kasir
        berjalan instan tanpa membuka ulang koneksi SQLCipher pada setiap ketikan.

        Returns:
            Daftar objek CatalogProduct terurut berdasarkan nama dan konversi satuan.
        """
        results: list[CatalogProduct] = []
        with self._connect() as conn:
            stock_rows = conn.execute(
                """
                SELECT item_id, COALESCE(SUM(remaining_qty), 0) AS total_stock
                FROM inventory_layers
                WHERE remaining_qty > 0
                GROUP BY item_id;
                """
            ).fetchall()
            stock_by_item: dict[int, float] = {
                int(row["item_id"]): float(row["total_stock"]) for row in stock_rows
            }

            item_rows = conn.execute(
                """
                SELECT
                    i.id AS item_id,
                    i.sku AS sku,
                    i.name AS item_name,
                    c.name AS category_name,
                    iu.id AS item_unit_id,
                    iu.variant_name AS variant_name,
                    iu.conversion_qty AS conversion_qty,
                    iu.selling_price AS selling_price
                FROM items i
                INNER JOIN item_units iu ON iu.item_id = i.id
                INNER JOIN categories c ON c.id = i.category_id
                WHERE i.is_active = 1
                  AND iu.is_active = 1
                ORDER BY iu.is_default DESC, i.name ASC, iu.conversion_qty ASC;
                """
            ).fetchall()

            for row in item_rows:
                item_id = int(row["item_id"])
                results.append(
                    CatalogProduct(
                        line_type="ITEM",
                        sku=str(row["sku"]),
                        name=str(row["item_name"]),
                        category_name=str(row["category_name"]),
                        selling_price=int(row["selling_price"]),
                        item_id=item_id,
                        item_unit_id=int(row["item_unit_id"]),
                        variant_name=str(row["variant_name"]),
                        conversion_qty=float(row["conversion_qty"]),
                        available_stock=stock_by_item.get(item_id, 0.0),
                    )
                )

            service_rows = conn.execute(
                """
                SELECT
                    s.id AS service_id,
                    s.sku AS sku,
                    s.name AS service_name,
                    s.selling_price AS selling_price
                FROM services s
                WHERE s.is_active = 1
                ORDER BY s.name ASC;
                """
            ).fetchall()

            for row in service_rows:
                results.append(
                    CatalogProduct(
                        line_type="SERVICE",
                        sku=str(row["sku"]),
                        name=str(row["service_name"]),
                        category_name="Jasa",
                        selling_price=int(row["selling_price"]),
                        service_id=int(row["service_id"]),
                        variant_name="Jasa",
                        conversion_qty=1.0,
                        available_stock=0.0,
                    )
                )

        results.sort(key=lambda prod: (prod.name.lower(), prod.conversion_qty))
        return results

    def search_catalog(
        self,
        query: str,
        category_filter: str = "Semua Produk",
    ) -> list[CatalogProduct]:
        """Mencari produk aktif berdasarkan SKU, nama, dan filter kategori.

        Args:
            query: Kata kunci pencarian berupa SKU atau sebagian nama produk/jasa.
            category_filter: Filter dropdown seperti 'Semua Produk', 'Produk Satuan',
                'Produk Paket', 'Jasa', atau nama kategori spesifik pada database.

        Returns:
            Daftar objek CatalogProduct yang cocok dengan kriteria pencarian.
        """
        cleaned_query = query.strip()
        if not cleaned_query:
            return []

        like_pattern = f"%{cleaned_query}%"
        results: list[CatalogProduct] = []

        with self._connect() as conn:
            include_items = category_filter != "Jasa"
            include_services = category_filter in ("Semua Produk", "Jasa", "")

            if include_items:
                results.extend(
                    self._search_items(
                        conn, cleaned_query, like_pattern, category_filter
                    )
                )

            if include_services:
                results.extend(self._search_services(conn, cleaned_query, like_pattern))

        results.sort(
            key=lambda prod: (
                0 if prod.sku.lower() == cleaned_query.lower() else 1,
                prod.name.lower(),
                prod.conversion_qty,
            )
        )
        return results

    def _search_items(
        self,
        conn: sqlite3.Connection,
        exact_query: str,
        like_pattern: str,
        category_filter: str,
    ) -> list[CatalogProduct]:
        """Menjalankan query pencarian pada tabel items dan item_units.

        Args:
            conn: Koneksi aktif database SQLite.
            exact_query: Kata kunci asli untuk pencocokan SKU persis.
            like_pattern: Pola wildcard LIKE untuk pencarian parsial.
            category_filter: Filter kategori atau tipe satuan dari antarmuka.

        Returns:
            Daftar CatalogProduct bertipe 'ITEM'.
        """
        extra_clause = ""
        params: list[Any] = [exact_query, like_pattern, like_pattern, like_pattern]

        if category_filter == "Produk Satuan":
            extra_clause = "AND iu.conversion_qty = 1"
        elif category_filter == "Produk Paket":
            extra_clause = "AND iu.conversion_qty > 1"
        elif category_filter not in ("Semua Produk", ""):
            extra_clause = "AND LOWER(c.name) = LOWER(?)"
            params.append(category_filter)

        sql = f"""
            SELECT
                i.id AS item_id,
                i.sku AS sku,
                i.name AS item_name,
                c.name AS category_name,
                iu.id AS item_unit_id,
                iu.variant_name AS variant_name,
                iu.conversion_qty AS conversion_qty,
                iu.selling_price AS selling_price,
                COALESCE(
                    (
                        SELECT SUM(il.remaining_qty)
                        FROM inventory_layers il
                        WHERE il.item_id = i.id AND il.remaining_qty > 0
                    ),
                    0
                ) AS available_stock
            FROM items i
            INNER JOIN item_units iu ON iu.item_id = i.id
            INNER JOIN categories c ON c.id = i.category_id
            WHERE i.is_active = 1
              AND iu.is_active = 1
              AND (
                  LOWER(i.sku) = LOWER(?)
                  OR LOWER(i.sku) LIKE LOWER(?)
                  OR LOWER(i.name) LIKE LOWER(?)
                  OR LOWER(iu.variant_name) LIKE LOWER(?)
              )
              {extra_clause}
            ORDER BY iu.is_default DESC, i.name ASC, iu.conversion_qty ASC
            LIMIT 50;
        """

        rows = conn.execute(sql, params).fetchall()
        return [
            CatalogProduct(
                line_type="ITEM",
                sku=str(row["sku"]),
                name=str(row["item_name"]),
                category_name=str(row["category_name"]),
                selling_price=int(row["selling_price"]),
                item_id=int(row["item_id"]),
                item_unit_id=int(row["item_unit_id"]),
                variant_name=str(row["variant_name"]),
                conversion_qty=float(row["conversion_qty"]),
                available_stock=float(row["available_stock"]),
            )
            for row in rows
        ]

    def _search_services(
        self,
        conn: sqlite3.Connection,
        exact_query: str,
        like_pattern: str,
    ) -> list[CatalogProduct]:
        """Menjalankan query pencarian pada tabel services.

        Args:
            conn: Koneksi aktif database SQLite.
            exact_query: Kata kunci asli untuk pencocokan SKU persis.
            like_pattern: Pola wildcard LIKE untuk pencarian parsial.

        Returns:
            Daftar CatalogProduct bertipe 'SERVICE'.
        """
        sql = """
            SELECT
                s.id AS service_id,
                s.sku AS sku,
                s.name AS service_name,
                s.selling_price AS selling_price
            FROM services s
            WHERE s.is_active = 1
              AND (
                  LOWER(s.sku) = LOWER(?)
                  OR LOWER(s.sku) LIKE LOWER(?)
                  OR LOWER(s.name) LIKE LOWER(?)
              )
            ORDER BY s.name ASC
            LIMIT 50;
        """
        rows = conn.execute(sql, (exact_query, like_pattern, like_pattern)).fetchall()
        return [
            CatalogProduct(
                line_type="SERVICE",
                sku=str(row["sku"]),
                name=str(row["service_name"]),
                category_name="Jasa",
                selling_price=int(row["selling_price"]),
                service_id=int(row["service_id"]),
                variant_name="Jasa",
                conversion_qty=1.0,
                available_stock=0.0,
            )
            for row in rows
        ]

    def get_available_stock(self, conn: sqlite3.Connection, item_id: int) -> float:
        """Menghitung total sisa stok satuan dasar dari seluruh layer FIFO aktif.

        Args:
            conn: Koneksi aktif database SQLite.
            item_id: ID barang pada tabel items.

        Returns:
            Total kuantitas stok tersedia dalam satuan dasar.
        """
        row = conn.execute(
            """
            SELECT COALESCE(SUM(remaining_qty), 0) AS total_stock
            FROM inventory_layers
            WHERE item_id = ? AND remaining_qty > 0;
            """,
            (item_id,),
        ).fetchone()
        return float(row["total_stock"]) if row else 0.0

    def _resolve_or_create_customer(
        self,
        conn: sqlite3.Connection,
        customer_name: str,
    ) -> int | None:
        """Mencari ID pelanggan berdasarkan nama atau membuat entri pelanggan baru.

        Args:
            conn: Koneksi aktif database SQLite.
            customer_name: Nama pelanggan dari formulir pembayaran.

        Returns:
            ID pelanggan dari tabel customers, atau None jika nama pelanggan kosong.
        """
        cleaned_name = customer_name.strip()
        if not cleaned_name:
            return None

        existing = conn.execute(
            """
            SELECT id
            FROM customers
            WHERE LOWER(name) = LOWER(?)
            ORDER BY id ASC
            LIMIT 1;
            """,
            (cleaned_name,),
        ).fetchone()

        if existing is not None:
            return int(existing["id"])

        cursor = conn.execute(
            """
            INSERT INTO customers (name, is_active)
            VALUES (?, 1);
            """,
            (cleaned_name,),
        )
        return self._require_lastrowid(cursor, "customers")

    def _generate_invoice_number(
        self,
        conn: sqlite3.Connection,
        sale_dt: datetime,
    ) -> str:
        """Membuat nomor faktur dengan format INV-{timestamp}-BC{counter}.

        Args:
            conn: Koneksi aktif database SQLite.
            sale_dt: Timestamp terjadinya transaksi.

        Returns:
            String nomor invoice unik yang belum digunakan pada tabel sales.
        """
        local_dt = sale_dt.astimezone() if sale_dt.tzinfo is not None else sale_dt
        timestamp = str(int(sale_dt.timestamp()))

        start_of_day = local_dt.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)

        start_str = start_of_day.strftime("%Y-%m-%d %H:%M:%S")
        end_str = end_of_day.strftime("%Y-%m-%d %H:%M:%S")

        prefix = f"INV-{timestamp}-BC"
        rows = conn.execute(
            """
            SELECT invoice_number
            FROM sales
            WHERE created_at >= ? AND created_at < ?;
            """,
            (start_str, end_str),
        ).fetchall()

        max_sequence = 0
        marker = "-BC"
        for row in rows:
            invoice_number = str(row["invoice_number"])
            marker_idx = invoice_number.rfind(marker)
            if marker_idx == -1:
                continue

            suffix = invoice_number[marker_idx + len(marker) :]
            if suffix.isascii() and suffix.isdigit():
                max_sequence = max(max_sequence, int(suffix))

        return f"{prefix}{max_sequence + 1:02d}"

    def _build_sale_notes(
        self,
        user_note: str,
    ) -> str | None:
        """Menyusun catatan transaksi murni untuk kolom sales.notes.

        Dengan tersedianya kolom dedicated pada tabel sales (payment_method,
        amount_paid, change_amount, rounding, tip, dan cashier_name), kolom notes
        kini berfungsi secara murni untuk menyimpan catatan atau memo transaksi
        dari kasir/pelanggan.

        Args:
            user_note: Catatan bebas yang ditulis kasir pada form pembayaran.

        Returns:
            String catatan transaksi yang bersih, atau None jika tidak ada catatan.
        """
        cleaned_note = user_note.strip()
        return cleaned_note if cleaned_note else None

    @staticmethod
    def _parse_movement_datetime(raw_value: str) -> datetime:
        """Mengurai string timestamp database menjadi objek datetime naive.

        Args:
            raw_value: Nilai tanggal dari kolom database dalam format ISO atau
                format tanggal umum SQLite.

        Returns:
            Objek datetime tanpa zona waktu untuk pembandingan kronologis.
            String yang tidak terbaca menghasilkan datetime.min.
        """
        cleaned = raw_value.strip()
        try:
            parsed = datetime.fromisoformat(cleaned)
            return parsed.replace(tzinfo=None) if parsed.tzinfo is not None else parsed
        except ValueError:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
                try:
                    return datetime.strptime(cleaned, fmt)
                except ValueError:
                    continue
        return datetime.min

    @staticmethod
    def _get_item_label(conn: sqlite3.Connection, item_id: int) -> str:
        """Mengambil label nama dan SKU barang untuk pesan error stok.

        Args:
            conn: Koneksi aktif database SQLite.
            item_id: ID barang pada tabel items.

        Returns:
            Label berisi nama dan SKU jika barang ditemukan, atau label ID
            barang jika tidak ditemukan.
        """
        item_row = conn.execute(
            "SELECT sku, name FROM items WHERE id = ?;",
            (item_id,),
        ).fetchone()
        if item_row is not None:
            return f"{item_row['name']} ({item_row['sku']})"
        return f"Item ID {item_id}"

    def _has_subsequent_fifo_events(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        target_dt: datetime,
    ) -> bool:
        """Memeriksa apakah ada layer masuk atau mutasi keluar setelah target_dt.

        Args:
            conn: Koneksi aktif database SQLite.
            item_id: ID barang pada tabel items.
            target_dt: Batas waktu pembanding untuk mendeteksi peristiwa FIFO
                yang lebih baru.

        Returns:
            True jika terdapat layer atau mutasi keluar setelah target_dt.
        """
        layer_rows = conn.execute(
            "SELECT received_at FROM inventory_layers WHERE item_id = ?;",
            (item_id,),
        ).fetchall()
        for row in layer_rows:
            if self._parse_movement_datetime(str(row["received_at"])) > target_dt:
                return True

        movement_rows = conn.execute(
            """
            SELECT movement_date
            FROM stock_movements
            WHERE item_id = ? AND quantity_out > 0;
            """,
            (item_id,),
        ).fetchall()
        for row in movement_rows:
            if self._parse_movement_datetime(str(row["movement_date"])) > target_dt:
                return True

        return False

    def _insert_stock_out_movement(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        required_qty: float,
        movement_type: str,
        movement_date: str,
        notes: str,
        sale_detail_id: int | None = None,
        sale_detail_material_id: int | None = None,
    ) -> int:
        """Menyisipkan baris mutasi stok keluar dan mengembalikan ID barunya.

        Args:
            conn: Koneksi aktif database SQLite dalam transaksi berjalan.
            item_id: ID barang yang mengalami pengurangan stok.
            required_qty: Jumlah kuantitas keluar dalam satuan dasar.
            movement_type: Jenis pergerakan stok, misalnya 'SALE'.
            movement_date: Tanggal dan waktu pergerakan stok.
            notes: Catatan referensi pergerakan stok.
            sale_detail_id: ID referensi sale_details jika berasal dari penjualan.
            sale_detail_material_id: ID referensi sale_detail_materials jika
                berasal dari pemakaian bahan jasa.

        Returns:
            ID baris baru pada tabel stock_movements.

        Raises:
            TransactionError: Jika SQLite tidak mengembalikan lastrowid.
        """
        movement_cursor = conn.execute(
            """
            INSERT INTO stock_movements (
                item_id,
                movement_type,
                purchase_detail_id,
                sale_detail_id,
                sale_detail_material_id,
                quantity_in,
                quantity_out,
                movement_date,
                notes
            )
            VALUES (?, ?, NULL, ?, ?, 0, ?, ?, ?);
            """,
            (
                item_id,
                movement_type,
                sale_detail_id,
                sale_detail_material_id,
                required_qty,
                movement_date,
                notes,
            ),
        )
        return self._require_lastrowid(movement_cursor, "stock_movements")

    def _replay_item_fifo_allocations(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        new_movement_id: int,
        new_movement_date: str,
    ) -> None:
        """Menghitung ulang seluruh alokasi FIFO item secara kronologis.

        Args:
            conn: Koneksi aktif database SQLite dalam transaksi berjalan.
            item_id: ID barang yang alokasi FIFO-nya dihitung ulang.
            new_movement_id: ID mutasi keluar baru yang memicu perhitungan ulang.
            new_movement_date: Tanggal mutasi baru untuk pesan kesalahan stok.

        Raises:
            InsufficientStockError: Jika stok layer tidak mencukupi pada salah
                satu titik waktu mutasi keluar.
        """
        raw_layers = conn.execute(
            """
            SELECT id, received_qty, remaining_qty, unit_cost, received_at
            FROM inventory_layers
            WHERE item_id = ?
            ORDER BY received_at ASC, id ASC;
            """,
            (item_id,),
        ).fetchall()

        sorted_layers = sorted(
            [
                _FifoLayer(
                    id=int(layer["id"]),
                    received_qty=float(layer["received_qty"]),
                    remaining_qty=float(layer["remaining_qty"]),
                    unit_cost=float(layer["unit_cost"]),
                    received_dt=self._parse_movement_datetime(
                        str(layer["received_at"])
                    ),
                )
                for layer in raw_layers
            ],
            key=lambda layer: (layer.received_dt, layer.id),
        )

        allocated_rows = conn.execute(
            """
            SELECT
                sia.inventory_layer_id,
                COALESCE(SUM(sia.quantity), 0) AS allocated_qty
            FROM stock_issue_allocations sia
            JOIN stock_movements sm ON sm.id = sia.stock_movement_id
            WHERE sm.item_id = ? AND sm.quantity_out > 0
            GROUP BY sia.inventory_layer_id;
            """,
            (item_id,),
        ).fetchall()
        allocated_map: dict[int, float] = {
            int(row["inventory_layer_id"]): float(row["allocated_qty"])
            for row in allocated_rows
        }

        layer_available: dict[int, float] = {}
        for layer in sorted_layers:
            layer_id = layer.id
            received_qty = layer.received_qty
            tracked_allocated = allocated_map.get(layer_id, 0.0)
            untracked_used = max(
                0.0,
                received_qty - layer.remaining_qty - tracked_allocated,
            )
            if untracked_used <= 1e-9:
                untracked_used = 0.0
            layer_available[layer_id] = max(0.0, received_qty - untracked_used)

        raw_movements = conn.execute(
            """
            SELECT id, quantity_out, movement_date
            FROM stock_movements
            WHERE item_id = ? AND quantity_out > 0
            ORDER BY movement_date ASC, id ASC;
            """,
            (item_id,),
        ).fetchall()
        sorted_movements = sorted(
            [
                _FifoMovement(
                    id=int(mov["id"]),
                    quantity_out=float(mov["quantity_out"]),
                    movement_date=str(mov["movement_date"]),
                    movement_dt=self._parse_movement_datetime(
                        str(mov["movement_date"])
                    ),
                )
                for mov in raw_movements
            ],
            key=lambda mov: (mov.movement_dt, mov.id),
        )

        new_allocations: list[tuple[int, int, float, float, float]] = []
        for mov in sorted_movements:
            mov_id = mov.id
            needed = mov.quantity_out
            mov_dt = mov.movement_dt

            eligible_layers = [
                layer
                for layer in sorted_layers
                if layer.received_dt <= mov_dt and layer_available[layer.id] > 1e-9
            ]
            total_available = sum(
                layer_available[layer.id] for layer in eligible_layers
            )
            if total_available + 1e-9 < needed:
                item_label = self._get_item_label(conn, item_id)
                if mov_id == new_movement_id:
                    raise InsufficientStockError(
                        f"Stok '{item_label}' pada {new_movement_date} "
                        f"tidak mencukupi. Dibutuhkan: {needed:g}, "
                        f"tersedia hingga tanggal tersebut: {total_available:g}."
                    )
                raise InsufficientStockError(
                    f"Transaksi historis menyebabkan stok '{item_label}' "
                    f"tidak mencukupi untuk mutasi keluar pada "
                    f"{mov.movement_date} (dibutuhkan: {needed:g}, "
                    f"tersedia: {total_available:g})."
                )

            remaining_to_issue = needed
            for layer in eligible_layers:
                if remaining_to_issue <= 1e-9:
                    break
                layer_id = layer.id
                avail = layer_available[layer_id]
                take_qty = min(avail, remaining_to_issue)
                new_rem = max(0.0, avail - take_qty)
                if new_rem <= 1e-9:
                    new_rem = 0.0
                layer_available[layer_id] = new_rem

                unit_cost = layer.unit_cost
                new_allocations.append(
                    (mov_id, layer_id, take_qty, unit_cost, take_qty * unit_cost)
                )
                remaining_to_issue -= take_qty

        conn.execute(
            """
            DELETE FROM stock_issue_allocations
            WHERE stock_movement_id IN (
                SELECT id
                FROM stock_movements
                WHERE item_id = ? AND quantity_out > 0
            );
            """,
            (item_id,),
        )
        conn.executemany(
            """
            INSERT INTO stock_issue_allocations (
                stock_movement_id,
                inventory_layer_id,
                quantity,
                unit_cost,
                subtotal_cost
            )
            VALUES (?, ?, ?, ?, ?);
            """,
            new_allocations,
        )
        conn.executemany(
            """
            UPDATE inventory_layers
            SET remaining_qty = ?
            WHERE id = ?;
            """,
            [(layer_available[layer.id], layer.id) for layer in sorted_layers],
        )

    def _allocate_fifo_stock(
        self,
        conn: sqlite3.Connection,
        item_id: int,
        required_qty: float,
        movement_type: str,
        movement_date: str,
        notes: str,
        sale_detail_id: int | None = None,
        sale_detail_material_id: int | None = None,
    ) -> None:
        """Memotong stok FIFO dan mencatat pergerakan serta alokasi biaya.

        Jika transaksi dimasukkan dengan tanggal historis sebelum layer stok atau mutasi
        keluar lain yang sudah tercatat, seluruh alokasi FIFO untuk item tersebut akan
        dihitung ulang secara kronologis agar HPP historis tetap akurat.

        Args:
            conn: Koneksi aktif database SQLite dalam transaksi berjalan.
            item_id: ID barang yang stoknya akan dikurangi.
            required_qty: Jumlah pengurangan stok dalam satuan dasar.
            movement_type: Jenis pergerakan stok, misalnya 'SALE' atau
                'SERVICE_MATERIAL'.
            movement_date: Tanggal dan waktu pergerakan stok.
            notes: Catatan referensi pergerakan stok.
            sale_detail_id: ID referensi sale_details jika pengurangan berasal
                dari penjualan barang.
            sale_detail_material_id: ID referensi sale_detail_materials jika
                berasal dari bahan jasa.

        Raises:
            InsufficientStockError: Jika total sisa stok pada layer FIFO yang
                tersedia secara kronologis tidak mencukupi.
        """
        target_dt = self._parse_movement_datetime(movement_date)
        if self._has_subsequent_fifo_events(conn, item_id, target_dt):
            stock_movement_id = self._insert_stock_out_movement(
                conn=conn,
                item_id=item_id,
                required_qty=required_qty,
                movement_type=movement_type,
                movement_date=movement_date,
                notes=notes,
                sale_detail_id=sale_detail_id,
                sale_detail_material_id=sale_detail_material_id,
            )
            self._replay_item_fifo_allocations(
                conn=conn,
                item_id=item_id,
                new_movement_id=stock_movement_id,
                new_movement_date=movement_date,
            )
            return

        layers = conn.execute(
            """
            SELECT id, remaining_qty, unit_cost
            FROM inventory_layers
            WHERE item_id = ? AND remaining_qty > 0
            ORDER BY received_at ASC, id ASC;
            """,
            (item_id,),
        ).fetchall()

        total_available = sum(float(layer["remaining_qty"]) for layer in layers)
        if total_available + 1e-9 < required_qty:
            item_label = self._get_item_label(conn, item_id)
            raise InsufficientStockError(
                f"Stok '{item_label}' tidak mencukupi. "
                f"Dibutuhkan: {required_qty:g}, tersedia: {total_available:g}."
            )

        stock_movement_id = self._insert_stock_out_movement(
            conn=conn,
            item_id=item_id,
            required_qty=required_qty,
            movement_type=movement_type,
            movement_date=movement_date,
            notes=notes,
            sale_detail_id=sale_detail_id,
            sale_detail_material_id=sale_detail_material_id,
        )

        remaining_to_issue = required_qty
        for layer in layers:
            if remaining_to_issue <= 1e-9:
                break

            layer_id = int(layer["id"])
            layer_available = float(layer["remaining_qty"])
            layer_unit_cost = float(layer["unit_cost"])

            take_qty = min(layer_available, remaining_to_issue)
            new_remaining = max(0.0, layer_available - take_qty)
            subtotal_cost = take_qty * layer_unit_cost

            conn.execute(
                """
                UPDATE inventory_layers
                SET remaining_qty = ?
                WHERE id = ?;
                """,
                (new_remaining, layer_id),
            )

            conn.execute(
                """
                INSERT INTO stock_issue_allocations (
                    stock_movement_id,
                    inventory_layer_id,
                    quantity,
                    unit_cost,
                    subtotal_cost
                )
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    stock_movement_id,
                    layer_id,
                    take_qty,
                    layer_unit_cost,
                    subtotal_cost,
                ),
            )

            remaining_to_issue -= take_qty

    def process_sale(
        self,
        cart_items: list[CartLineItem],
        discount: int,
        rounding: int,
        tip: int,
        payment_method: str,
        amount_paid: int,
        customer_name: str,
        cashier_name: str,
        note: str,
        print_receipt: bool,
        due_date: str | None = None,
        payment_status: str | None = None,
        dp_payment_method: str | None = None,
        sale_datetime: datetime | None = None,
    ) -> TransactionResult:
        """Memvalidasi dan menyimpan satu transaksi penjualan secara atomik.

        Mendukung skenario pelunasan penuh (PAID), transaksi belum lunas
        (UNPAID / Tempo), serta transaksi dengan uang muka / DP (PARTIAL).
        Alur penyimpanan mencakup insert header sales, pencatatan pembayaran
        lunas atau DP ke sale_payments sesuai status, insert sale_details,
        ekspansi bahan baku jasa ke sale_detail_materials, pencatatan
        stock_movements, serta pemotongan layer FIFO dan stock_issue_allocations.

        Args:
            cart_items: Daftar objek CartLineItem yang akan dibayar.
            discount: Nominal diskon potongan harga.
            rounding: Nominal pembulatan tagihan.
            tip: Nominal tip atau bonus.
            payment_method: Metode pembayaran yang digunakan.
            amount_paid: Nominal uang yang dibayarkan pelanggan (atau DP jika PARTIAL).
            customer_name: Nama pelanggan, wajib diisi jika payment_status bukan PAID.
            cashier_name: Nama kasir yang bertugas.
            note: Catatan transaksi tambahan dari kasir.
            print_receipt: Penanda apakah nota perlu dicetak.
            due_date: Tanggal jatuh tempo pelunasan piutang (YYYY-MM-DD).
                Nilai default adalah 12 hari setelah tanggal transaksi.
            payment_status: Status pembayaran eksplisit ('PAID', 'PARTIAL',
                'UNPAID') jika ada.
            dp_payment_method: Metode pembayaran uang muka (DP) untuk kolom
                payment_method pada tabel sale_payments saat status PARTIAL.
            sale_datetime: Tanggal dan waktu transaksi kustom opsional. Jika None,
                menggunakan waktu saat transaksi diproses.

        Returns:
            Objek TransactionResult berisi detail faktur yang tersimpan.

        Raises:
            EmptyCartError: Jika keranjang belanja kosong.
            InsufficientPaymentError: Jika nominal bayar lebih kecil dari total
                tagihan pada transaksi PAID.
            TransactionError: Jika validasi pembayaran DP, customer tempo, atau
                produk gagal.
            InsufficientStockError: Jika stok barang atau bahan baku jasa tidak cukup.
            sqlite3.Error: Jika terjadi kegagalan pada tingkat database SQLite.
        """
        if not cart_items:
            raise EmptyCartError("Keranjang belanja masih kosong.")

        subtotal = sum(line.subtotal for line in cart_items)
        safe_discount = max(0, discount)
        total = max(0, subtotal - safe_discount + rounding + tip)

        if payment_status:
            effective_payment_status = payment_status.strip().upper()
        elif payment_method == "Belum Lunas":
            if amount_paid > 1000:
                effective_payment_status = "PARTIAL"
            elif amount_paid == 0:
                effective_payment_status = "UNPAID"
            else:
                raise TransactionError(
                    "Untuk metode 'Belum Lunas', nominal pembayaran harus "
                    "Rp 0 (tempo/UNPAID) atau lebih dari Rp 1.000 "
                    "(uang muka / DP)."
                )
        else:
            effective_payment_status = "PAID"

        sale_dt = sale_datetime if sale_datetime is not None else datetime.now()
        sale_date_str = sale_dt.strftime("%Y-%m-%d %H:%M:%S")

        if effective_payment_status != "PAID" and not customer_name.strip():
            raise TransactionError(
                "Nama Customer wajib diisi untuk transaksi belum lunas "
                "(UNPAID atau PARTIAL) agar piutang jelas tertagih ke "
                "pelanggan tertentu."
            )

        dp_amount = 0
        if effective_payment_status == "UNPAID":
            amount_paid = 0
            change_amount = 0
            header_payment_method = (
                "Hutang"
                if payment_method.strip().lower() in ("", "belum lunas", "hutang")
                else payment_method.strip()
            )
            initial_amount_paid = 0
            if not due_date:
                due_date = (sale_dt + timedelta(days=12)).strftime("%Y-%m-%d")

        elif effective_payment_status == "PARTIAL":
            if amount_paid <= 1000:
                raise TransactionError(
                    "Nominal pembayaran uang muka (DP) harus lebih dari Rp 1.000."
                )
            if total > 0 and amount_paid >= total:
                raise TransactionError(
                    f"Nominal DP ({format_rupiah(amount_paid)}) tidak boleh "
                    f"melebihi atau sama dengan total tagihan "
                    f"({format_rupiah(total)}). Silakan gunakan metode bayar lunas."
                )
            dp_amount = amount_paid
            change_amount = 0
            header_payment_method = (
                "Cicilan"
                if payment_method.strip().lower() in ("", "belum lunas", "cicilan")
                else payment_method.strip()
            )
            initial_amount_paid = 0
            if not due_date:
                due_date = (sale_dt + timedelta(days=12)).strftime("%Y-%m-%d")

        else:
            if amount_paid < total:
                raise InsufficientPaymentError(
                    f"Nominal pembayaran ({format_rupiah(amount_paid)}) kurang dari "
                    f"total tagihan ({format_rupiah(total)})."
                )
            change_amount = amount_paid - total
            header_payment_method = payment_method
            initial_amount_paid = amount_paid
            due_date = due_date or None

        with self._connect() as conn:
            invoice_number = self._generate_invoice_number(conn, sale_dt)
            customer_id = self._resolve_or_create_customer(conn, customer_name)
            sale_notes = self._build_sale_notes(
                user_note=note,
            )

            sale_cursor = conn.execute(
                """
                INSERT INTO sales (
                    invoice_number,
                    customer_id,
                    sale_date,
                    subtotal,
                    discount,
                    rounding,
                    tip,
                    total,
                    payment_method,
                    amount_paid,
                    change_amount,
                    due_date,
                    cashier_name,
                    status,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'COMPLETED', ?);
                """,
                (
                    invoice_number,
                    customer_id,
                    sale_date_str,
                    subtotal,
                    safe_discount,
                    rounding,
                    tip,
                    total,
                    header_payment_method,
                    initial_amount_paid,
                    change_amount,
                    due_date,
                    cashier_name,
                    sale_notes,
                ),
            )
            sale_id = self._require_lastrowid(sale_cursor, "sales")

            if effective_payment_status == "PAID" and total > 0:
                conn.execute(
                    """
                    INSERT INTO sale_payments (
                        sale_id,
                        payment_date,
                        amount,
                        tendered_amount,
                        change_given,
                        payment_method,
                        reference_number,
                        cashier_name,
                        notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?);
                    """,
                    (
                        sale_id,
                        sale_date_str,
                        total,
                        initial_amount_paid,
                        change_amount,
                        header_payment_method,
                        cashier_name,
                        "Pembayaran lunas saat transaksi",
                    ),
                )
                conn.execute(
                    """
                    UPDATE sales
                    SET amount_paid = ?
                    WHERE id = ?;
                    """,
                    (initial_amount_paid, sale_id),
                )

            if effective_payment_status == "PARTIAL":
                resolved_dp_method = (
                    dp_payment_method.strip()
                    if dp_payment_method is not None and dp_payment_method.strip()
                    else (
                        "Tunai"
                        if payment_method.strip().lower()
                        in ("", "belum lunas", "cicilan", "hutang")
                        else payment_method.strip()
                    )
                )
                conn.execute(
                    """
                    INSERT INTO sale_payments (
                        sale_id,
                        payment_date,
                        amount,
                        tendered_amount,
                        change_given,
                        payment_method,
                        reference_number,
                        cashier_name,
                        notes
                    )
                    VALUES (?, ?, ?, ?, 0, ?, NULL, ?, ?);
                    """,
                    (
                        sale_id,
                        sale_date_str,
                        dp_amount,
                        dp_amount,
                        resolved_dp_method,
                        cashier_name,
                        "Pembayaran Uang Muka (DP)",
                    ),
                )

            for line in cart_items:
                product = line.product
                if product.line_type == "ITEM":
                    item_id = product.item_id
                    item_unit_id = product.item_unit_id
                    if item_id is None or item_unit_id is None:
                        raise TransactionError(
                            f"Produk '{product.display_name}' tidak memiliki "
                            f"ID barang atau satuan yang valid."
                        )

                    base_qty = line.base_quantity or float(line.quantity)
                    detail_cursor = conn.execute(
                        """
                        INSERT INTO sale_details (
                            sale_id,
                            line_type,
                            item_id,
                            service_id,
                            item_unit_id,
                            description,
                            quantity,
                            conversion_qty,
                            base_quantity,
                            unit_price,
                            subtotal
                        )
                        VALUES (?, 'ITEM', ?, NULL, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            sale_id,
                            item_id,
                            item_unit_id,
                            product.display_name,
                            float(line.quantity),
                            float(product.conversion_qty),
                            base_qty,
                            product.selling_price,
                            line.subtotal,
                        ),
                    )
                    sale_detail_id = self._require_lastrowid(
                        detail_cursor, "sale_details"
                    )

                    self._allocate_fifo_stock(
                        conn=conn,
                        item_id=item_id,
                        required_qty=base_qty,
                        movement_type="SALE",
                        movement_date=sale_date_str,
                        notes=f"Penjualan {invoice_number} - {product.display_name}",
                        sale_detail_id=sale_detail_id,
                    )
                else:
                    detail_cursor = conn.execute(
                        """
                        INSERT INTO sale_details (
                            sale_id,
                            line_type,
                            item_id,
                            service_id,
                            item_unit_id,
                            description,
                            quantity,
                            conversion_qty,
                            base_quantity,
                            unit_price,
                            subtotal
                        )
                        VALUES (?, 'SERVICE', NULL, ?, NULL, ?, ?, NULL, NULL, ?, ?);
                        """,
                        (
                            sale_id,
                            product.service_id,
                            product.display_name,
                            float(line.quantity),
                            product.selling_price,
                            line.subtotal,
                        ),
                    )
                    sale_detail_id = self._require_lastrowid(
                        detail_cursor, "sale_details"
                    )

                    materials = conn.execute(
                        """
                        SELECT item_id, quantity
                        FROM service_materials
                        WHERE service_id = ?;
                        """,
                        (product.service_id,),
                    ).fetchall()

                    for mat in materials:
                        mat_item_id = int(mat["item_id"])
                        qty_per_service = float(mat["quantity"])
                        service_qty = float(line.quantity)
                        total_mat_qty = qty_per_service * service_qty

                        mat_cursor = conn.execute(
                            """
                            INSERT INTO sale_detail_materials (
                                sale_detail_id,
                                item_id,
                                quantity_per_service,
                                service_quantity,
                                total_quantity
                            )
                            VALUES (?, ?, ?, ?, ?);
                            """,
                            (
                                sale_detail_id,
                                mat_item_id,
                                qty_per_service,
                                service_qty,
                                total_mat_qty,
                            ),
                        )
                        sale_detail_material_id = self._require_lastrowid(
                            mat_cursor,
                            "sale_detail_materials",
                        )

                        self._allocate_fifo_stock(
                            conn=conn,
                            item_id=mat_item_id,
                            required_qty=total_mat_qty,
                            movement_type="SERVICE_MATERIAL",
                            movement_date=sale_date_str,
                            notes=(
                                f"Bahan Jasa {invoice_number} - {product.display_name}"
                            ),
                            sale_detail_material_id=sale_detail_material_id,
                        )

            conn.commit()

            sale_record = conn.execute(
                """
                SELECT
                    amount_paid,
                    remaining_amount,
                    payment_status,
                    due_date,
                    payment_method
                FROM sales
                WHERE id = ?;
                """,
                (sale_id,),
            ).fetchone()

        final_amount_paid = (
            int(sale_record["amount_paid"]) if sale_record else amount_paid
        )
        final_remaining = int(sale_record["remaining_amount"]) if sale_record else 0
        final_status = (
            str(sale_record["payment_status"])
            if sale_record
            else effective_payment_status
        )
        final_due_date = sale_record["due_date"] if sale_record else due_date
        final_payment_method = (
            str(sale_record["payment_method"]) if sale_record else header_payment_method
        )

        logger.info(
            "Transaksi %s berhasil disimpan dengan total Rp %s "
            "(status: %s, dibayar: Rp %s, sisa: Rp %s)",
            invoice_number,
            f"{total:,}",
            final_status,
            f"{final_amount_paid:,}",
            f"{final_remaining:,}",
        )

        return TransactionResult(
            sale_id=sale_id,
            invoice_number=invoice_number,
            sale_date=sale_date_str,
            customer_name=customer_name.strip() or "Umum",
            cashier_name=cashier_name,
            payment_method=final_payment_method,
            subtotal=subtotal,
            discount=safe_discount,
            rounding=rounding,
            tip=tip,
            total=total,
            amount_paid=final_amount_paid,
            change_amount=change_amount,
            print_receipt=print_receipt,
            items=[line.to_ui_dict() for line in cart_items],
            payment_status=final_status,
            remaining_amount=final_remaining,
            due_date=final_due_date,
            note=sale_notes or "",
        )


def auto_fill_digital_payment_amount(
    dashboard: Any,
    method: str | None = None,
    total: int | None = None,
) -> bool:
    """Mengisi nominal pembayaran otomatis untuk metode QRIS atau Transfer.

    Memeriksa nilai metode pembayaran. Apabila metode adalah 'QRIS' atau 'Transfer'
    (tidak sensitif huruf besar/kecil), kolom nominal pembayaran (amount_input)
    akan diisi dengan nilai total tagihan transaksi.

    Args:
        dashboard: Instance antarmuka DashboardPOS atau objek yang memiliki
            payment_panel.
        method: Nama metode pembayaran opsional. Jika None, membaca dari
            method_combo pada payment_panel.
        total: Nominal total tagihan opsional. Jika None, membaca dari ringkasan
            atau bernilai 0.

    Returns:
        True jika metode adalah QRIS/Transfer dan form berhasil diisi, False
        jika sebaliknya.
    """
    if dashboard is None:
        return False

    if method is None:
        if hasattr(dashboard, "payment_panel") and hasattr(
            dashboard.payment_panel, "method_combo"
        ):
            method = dashboard.payment_panel.method_combo.currentText()
        else:
            return False

    if not isinstance(method, str):
        return False

    method_normalized = method.strip().lower()
    if method_normalized in ("qris", "transfer"):
        if total is None:
            total = 0
            if hasattr(dashboard, "summary_panel") and hasattr(
                dashboard.summary_panel, "total_val"
            ):
                raw_text = dashboard.summary_panel.total_val.text()
                digits = "".join(filter(str.isdigit, raw_text))
                total = int(digits) if digits else 0

        amount_str = str(total)
        if hasattr(dashboard, "set_payment_amount"):
            dashboard.set_payment_amount(amount_str)
        elif hasattr(dashboard, "payment_panel") and hasattr(
            dashboard.payment_panel, "amount_input"
        ):
            dashboard.payment_panel.amount_input.setText(amount_str)
        return True

    return False


def calculate_auto_rounding(base_total: int) -> int:
    """Menghitung nilai penyesuaian pembulatan otomatis ke kelipatan 500 terdekat.

    Logika pembulatan:
        - Jika sisa total tagihan terhadap kelipatan 500 lebih dari 250:
          dibulatkan ke atas menjadi 500 (penyesuaian bernilai positif).
        - Jika sisa total tagihan terhadap kelipatan 500 kurang dari atau sama
          dengan 250: dibulatkan ke bawah menjadi 0 (penyesuaian bernilai
          negatif atau nol).

    Examples:
        - Total 2300 -> sisa 300 (> 250) -> rounding +200 -> total menjadi 2500.
        - Total 2250 -> sisa 250 (<= 250) -> rounding -250 -> total menjadi 2000.

    Args:
        base_total: Nominal total tagihan sebelum pembulatan
            (subtotal - diskon + tip).

    Returns:
        Nilai pembulatan yang ditambahkan ke total (positif, negatif, atau 0).
    """
    if base_total <= 0:
        return 0

    remainder = base_total % 500
    if remainder == 0:
        return 0
    elif remainder > 250:
        return 500 - remainder
    else:
        return -remainder


class TransactionController(QObject):
    """Controller yang menghubungkan seluruh event DashboardPOS ke backend database.

    Signals:
        transaction_completed: Dipancarkan membawa objek TransactionResult setelah
            transaksi berhasil disimpan ke database.
        transaction_failed: Dipancarkan membawa pesan kesalahan saat transaksi gagal.
    """

    transaction_completed = Signal(object)
    transaction_failed = Signal(str)

    def __init__(
        self,
        dashboard: DashboardPOS,
        db_path: str | Path | None = None,
        cashier_name: str = "KASIR",
        parent: QObject | None = None,
        auto_connect_checkout: bool = True,
    ) -> None:
        """Menginisialisasi controller, repository database, dan koneksi sinyal UI.

        Args:
            dashboard: Instance DashboardPOS yang akan dikendalikan.
            db_path: Lokasi file database SQLite transaksi. Nilai default
                mengikuti konfigurasi sistem.
            cashier_name: Nama kasir aktif untuk pencatatan transaksi.
            parent: Objek QObject induk opsional.
            auto_connect_checkout: Jika True, langsung menghubungkan sinyal
                checkout_requested ke slot _handle_checkout milik controller.
        """
        super().__init__(parent or dashboard)
        self.dashboard = dashboard
        self.repository = TransactionRepository(db_path=db_path)
        self.cashier_name = cashier_name
        self._auto_connect_checkout: bool = auto_connect_checkout

        self._cart_items: list[CartLineItem] = []
        self._next_line_id: int = 1
        self._discount: int = 0
        self._discount_percent: float = 0.0
        self._discount_type: str = "none"
        self._rounding: int = 0
        self._tip: int = 0

        self._connect_dashboard_signals()

        from util.core.product_completer import ProductSearchCompleter

        self._search_completer = ProductSearchCompleter(
            search_input=self.dashboard.search_panel.search_input,
            category_combo=self.dashboard.search_panel.category_combo,
            repository=self.repository,
            max_items=20,
            parent=self,
        )
        self._search_completer.product_selected.connect(
            self._handle_autocomplete_selected
        )
        self._refresh_ui_state()

    def set_cashier_name(self, cashier_name: str) -> None:
        """Memperbarui nama kasir yang tercatat pada transaksi berikutnya.

        Args:
            cashier_name: Nama kasir baru yang sedang bertugas.
        """
        self.cashier_name = cashier_name

    def refresh_search_catalog(self) -> None:
        """Menyegarkan cache katalog produk autocomplete dari database."""
        self._search_completer.refresh_catalog()

    def _connect_dashboard_signals(self) -> None:
        """Menghubungkan seluruh sinyal publik DashboardPOS ke slot controller."""
        self.dashboard.search_requested.connect(self._handle_search_and_add)
        self.dashboard.add_to_cart_requested.connect(self._handle_add_button_clicked)
        self.dashboard.clear_cart_requested.connect(self._handle_clear_cart)
        self.dashboard.item_removed.connect(self._handle_remove_item)
        self.dashboard.item_quantity_changed.connect(self._handle_quantity_changed)
        self.dashboard.discount_requested.connect(self._handle_discount_clicked)
        self.dashboard.rounding_requested.connect(self._handle_rounding_clicked)
        self.dashboard.tip_requested.connect(self._handle_tip_clicked)
        self.dashboard.payment_amount_changed.connect(
            self._handle_payment_amount_changed
        )
        if hasattr(self.dashboard, "payment_method_changed"):
            self.dashboard.payment_method_changed.connect(
                self._handle_payment_method_changed
            )
        elif hasattr(self.dashboard, "payment_panel") and hasattr(
            self.dashboard.payment_panel, "method_changed"
        ):
            self.dashboard.payment_panel.method_changed.connect(
                self._handle_payment_method_changed
            )
        if self._auto_connect_checkout:
            self.dashboard.checkout_requested.connect(self._handle_checkout)

    def _handle_checkout(self) -> None:
        """Meneruskan sinyal checkout bawaan ke metode eksekusi checkout publik."""
        self.execute_checkout()

    def _handle_autocomplete_selected(self, product: CatalogProduct) -> None:
        """Menambahkan produk terpilih dari autocomplete langsung ke keranjang.

        Args:
            product: Produk yang dipilih dari dropdown autocomplete.
        """
        self._add_product_to_cart(product)
        QTimer.singleShot(0, self.dashboard.search_panel.clear_search)
        QTimer.singleShot(
            0,
            lambda: self.dashboard.search_panel.set_helper_text(
                f"Ditambahkan: {product.display_name} "
                f"({format_rupiah(product.selling_price)})",
                is_error=False,
            ),
        )

    def _calculate_subtotal(self) -> int:
        """Menghitung total harga kotor seluruh item di dalam keranjang.

        Returns:
            Jumlah subtotal dalam rupiah.
        """
        return sum(line.subtotal for line in self._cart_items)

    def _calculate_total(self) -> int:
        """Menghitung total tagihan akhir setelah diskon, pembulatan, dan tip.

        Returns:
            Total tagihan akhir bernilai minimal nol.
        """
        subtotal = self._calculate_subtotal()
        return max(0, subtotal - self._discount + self._rounding + self._tip)

    def _refresh_ui_state(self) -> None:
        """Menyelaraskan keranjang, ringkasan nominal, kembalian, dan tombol Bayar."""
        ui_items = [line.to_ui_dict() for line in self._cart_items]
        self.dashboard.set_cart_items(ui_items)

        subtotal = self._calculate_subtotal()
        if self._discount_type == "percent" and self._discount_percent > 0.0:
            self._discount = round(subtotal * (self._discount_percent / 100.0))

        if self._discount > subtotal:
            self._discount = subtotal

        total = self._calculate_total()
        self.dashboard.update_summary(
            subtotal=subtotal,
            diskon=self._discount,
            pembulatan=self._rounding,
            tip=self._tip,
            total=total,
        )

        self._update_change_display()
        self.dashboard.action_panel.set_pay_enabled(len(self._cart_items) > 0)
        self.auto_fill_payment_amount()

    def _update_change_display(self) -> None:
        """Menghitung ulang dan memperbarui nominal kembalian pada panel pembayaran."""
        payment_data = self.dashboard.get_payment_data()
        amount_paid = int(payment_data.get("amount_paid", 0))
        total = self._calculate_total()
        change = max(0, amount_paid - total)
        self.dashboard.set_change_amount(change)

    def _handle_add_button_clicked(self) -> None:
        """Memproses klik tombol Tambah ke Keranjang dari input pencarian saat ini."""
        query = self.dashboard.search_panel.get_search_query()
        category = self.dashboard.search_panel.get_selected_category()
        self._handle_search_and_add(query, category)

    def _handle_search_and_add(self, query: str, category: str) -> None:
        """Mencari produk pada database lalu menambahkannya ke keranjang belanja.

        Args:
            query: Teks SKU atau nama produk dari panel pencarian.
            category: Kategori yang dipilih pada dropdown pencarian.
        """
        cleaned_query = query.strip()
        if not cleaned_query:
            self.dashboard.search_panel.set_helper_text(
                "Masukkan SKU atau nama produk terlebih dahulu.",
                is_error=True,
            )
            return

        direct_match = self._search_completer.resolve_by_label(cleaned_query)
        if direct_match is not None:
            matches = [direct_match]
        else:
            matches = self._search_completer.find_matching_products(
                cleaned_query,
                category,
            )
            if not matches:
                try:
                    matches = self.repository.search_catalog(cleaned_query, category)
                except Exception as exc:
                    logger.exception("Gagal mencari produk di database")
                    self.dashboard.search_panel.set_helper_text(
                        f"Gagal membaca database: {exc}",
                        is_error=True,
                    )
                    return

        if not matches:
            self.dashboard.search_panel.set_helper_text(
                f"Produk '{cleaned_query}' tidak ditemukan pada kategori '{category}'.",
                is_error=True,
            )
            return

        selected_product = self._select_product_from_matches(matches, cleaned_query)
        if selected_product is None:
            return

        self._add_product_to_cart(selected_product)
        self.dashboard.search_panel.clear_search()
        self.dashboard.search_panel.set_helper_text(
            f"Ditambahkan: {selected_product.display_name} "
            f"({format_rupiah(selected_product.selling_price)})",
            is_error=False,
        )

    def _select_product_from_matches(
        self,
        matches: list[CatalogProduct],
        query: str,
    ) -> CatalogProduct | None:
        """Menentukan produk terpilih jika hasil pencarian lebih dari satu entri.

        Args:
            matches: Daftar produk hasil pencarian dari database.
            query: Kata kunci pencarian asli.

        Returns:
            Objek CatalogProduct yang dipilih, atau None jika kasir membatalkan dialog.
        """
        if len(matches) == 1:
            return matches[0]

        exact_sku_matches = [
            prod for prod in matches if prod.sku.lower() == query.lower()
        ]
        if len(exact_sku_matches) == 1:
            return exact_sku_matches[0]

        options = [
            (
                f"[{prod.sku}] {prod.display_name} - "
                f"{format_rupiah(prod.selling_price)}"
                + (
                    f" (Stok: {prod.available_stock:g})"
                    if prod.line_type == "ITEM"
                    else " (Jasa)"
                )
            )
            for prod in matches
        ]

        chosen_text, accepted = CustomInputDialog.getItem(
            parent=self._get_dialog_parent(),
            title="Pilih Produk / Jasa",
            label="Ditemukan beberapa hasil yang cocok:",
            items=options,
            current=0,
            editable=False,
        )
        if not accepted:
            return None

        chosen_index = options.index(chosen_text)
        return matches[chosen_index]

    def _add_product_to_cart(self, product: CatalogProduct) -> None:
        """Menambahkan produk baru ke keranjang atau menaikkan kuantitas jika sudah ada.

        Args:
            product: Objek CatalogProduct yang akan dimasukkan ke keranjang.
        """
        for line in self._cart_items:
            same_item = (
                line.product.line_type == "ITEM"
                and product.line_type == "ITEM"
                and line.product.item_id == product.item_id
                and line.product.item_unit_id == product.item_unit_id
            )
            same_service = (
                line.product.line_type == "SERVICE"
                and product.line_type == "SERVICE"
                and line.product.service_id == product.service_id
            )
            if same_item or same_service:
                line.quantity += 1
                self._refresh_ui_state()
                return

        new_line = CartLineItem(
            line_id=self._next_line_id,
            product=product,
            quantity=1,
        )
        self._next_line_id += 1
        self._cart_items.append(new_line)
        self._refresh_ui_state()

    def _handle_remove_item(self, line_id: int) -> None:
        """Menghapus satu baris item dari keranjang berdasarkan ID baris.

        Args:
            line_id: Pengenal baris item yang dikirim oleh sinyal item_removed.
        """
        self._cart_items = [
            line for line in self._cart_items if line.line_id != line_id
        ]
        self._refresh_ui_state()

    def _handle_quantity_changed(self, line_id: int, new_qty: int) -> None:
        """Memperbarui kuantitas item di keranjang saat sinyal qty dipancarkan.

        Args:
            line_id: Pengenal baris item pada keranjang.
            new_qty: Kuantitas baru; jika kurang dari atau sama dengan nol,
                item dihapus dari keranjang.
        """
        if new_qty <= 0:
            self._handle_remove_item(line_id)
            return

        for line in self._cart_items:
            if line.line_id == line_id:
                line.quantity = new_qty
                break
        self._refresh_ui_state()

    def _handle_clear_cart(self) -> None:
        """Mengosongkan seluruh isi keranjang beserta nilai penyesuaian transaksi."""
        self._cart_items.clear()
        self._discount = 0
        self._discount_percent = 0.0
        self._discount_type = "none"
        self._rounding = 0
        self._tip = 0
        self.dashboard.clear_transaction()
        self._refresh_ui_state()

    def _get_dialog_parent(self) -> QWidget:
        """Mengembalikan widget induk yang aman untuk modal dialog.

        Returns:
            Widget jendela utama dashboard, atau dashboard itu sendiri jika
            jendela utama tidak tersedia.
        """
        try:
            return self.dashboard.window() or self.dashboard
        except Exception:
            return self.dashboard

    def _handle_discount_clicked(self) -> None:
        """Membuka dialog input nominal atau persentase diskon transaksi."""
        subtotal = self._calculate_subtotal()
        if subtotal <= 0:
            CustomMessageBox.information(
                self._get_dialog_parent(),
                "Diskon",
                "Tambahkan produk ke keranjang terlebih dahulu.",
            )
            return

        initial_nominal = self._discount if self._discount_type == "nominal" else 0
        initial_percent = (
            self._discount_percent if self._discount_type == "percent" else 0.0
        )
        if self._discount_type == "none" and self._discount > 0:
            initial_nominal = self._discount

        discount_type, value, accepted = DialogBonus.get_bonus(
            parent=self._get_dialog_parent(),
            initial_nominal=initial_nominal,
            initial_percent=initial_percent,
        )
        if accepted:
            if discount_type == "percent":
                self._discount_type = "percent"
                self._discount_percent = value
                self._discount = round(subtotal * (value / 100.0))
                self._discount = max(0, min(self._discount, subtotal))
            elif discount_type == "nominal":
                self._discount_type = "nominal"
                self._discount_percent = 0.0
                self._discount = max(0, min(int(value), subtotal))
            else:
                self._discount_type = "none"
                self._discount_percent = 0.0
                self._discount = 0

            self._refresh_ui_state()

    def _handle_rounding_clicked(self) -> None:
        """Menerapkan atau membatalkan pembulatan otomatis ke kelipatan 500.

        Aturan pembulatan:
            - Jika sisa total tagihan terhadap kelipatan 500 > 250: dibulatkan
              ke atas menjadi 500.
            - Jika sisa total tagihan terhadap kelipatan 500 <= 250: dibulatkan
              ke bawah menjadi 0.

        Examples:
            - Total tagihan 2300 -> sisa 300 (> 250) -> pembulatan +200 -> 2500.
            - Total tagihan 2250 -> sisa 250 (<= 250) -> pembulatan -250 -> 2000.

        Jika tombol ditekan kembali saat pembulatan otomatis sudah aktif,
        pembulatan di-reset ke 0.
        """
        subtotal = self._calculate_subtotal()
        if subtotal <= 0:
            CustomMessageBox.information(
                self._get_dialog_parent(),
                "Pembulatan",
                "Tambahkan produk ke keranjang terlebih dahulu.",
            )
            return

        base_total = max(0, subtotal - self._discount + self._tip)
        auto_val = calculate_auto_rounding(base_total)

        if self._rounding != 0 and self._rounding == auto_val:
            self._rounding = 0
        else:
            self._rounding = auto_val

        self._refresh_ui_state()

    calculate_auto_rounding = staticmethod(calculate_auto_rounding)

    def _handle_tip_clicked(self) -> None:
        """Membuka dialog input tip atau bonus kasir dengan opsi nilai cepat."""
        subtotal = self._calculate_subtotal()
        if subtotal <= 0:
            CustomMessageBox.information(
                self._get_dialog_parent(),
                "Tip / Bonus",
                "Tambahkan produk ke keranjang terlebih dahulu.",
            )
            return

        payment_data = self.dashboard.get_payment_data()
        amount_paid = int(payment_data.get("amount_paid", 0))
        total = self._calculate_total()
        current_change = max(0, amount_paid - total)

        value, accepted = DialogTip.get_tip(
            parent=self._get_dialog_parent(),
            initial_tip=self._tip,
            change_amount=current_change,
        )
        if accepted:
            self._tip = value
            self._refresh_ui_state()

    def _handle_payment_amount_changed(self, _raw_text: str) -> None:
        """Memperbarui tampilan kembalian setiap kali kasir mengetik nominal bayar.

        Args:
            _raw_text: Teks mentah dari kolom input nominal pembayaran.
        """
        self._update_change_display()

    def auto_fill_payment_amount(self, method: str | None = None) -> bool:
        """Mengisi nominal pembayaran otomatis untuk metode QRIS atau Transfer.

        Jika metode pembayaran yang aktif adalah QRIS atau Transfer, kolom nominal
        bayar (amount_input) pada panel pembayaran dashboard akan diisi sebesar
        total tagihan transaksi.

        Args:
            method: Nama metode pembayaran opsional. Jika None, membaca metode
                terpilih dari dashboard.

        Returns:
            True jika metode adalah QRIS atau Transfer dan pengisian berhasil,
            False jika sebaliknya.
        """
        total = self._calculate_total()
        return auto_fill_digital_payment_amount(
            self.dashboard, method=method, total=total
        )

    def _handle_payment_method_changed(self, method: str) -> None:
        """Menangani pergantian metode pembayaran dari antarmuka pengguna.

        Secara otomatis mengisi nominal pembayaran jika metode yang dipilih adalah
        QRIS atau Transfer. Jika metode yang dipilih adalah 'Belum Lunas',
        mengosongkan nominal agar kasir dapat menentukan pembayaran tempo (Rp 0)
        atau uang muka / DP (> Rp 1.000).

        Args:
            method: Nama metode pembayaran yang baru dipilih kasir.
        """
        if method.strip().lower() == "belum lunas":
            if hasattr(self.dashboard, "set_payment_amount"):
                self.dashboard.set_payment_amount("")
            elif hasattr(self.dashboard, "payment_panel") and hasattr(
                self.dashboard.payment_panel, "amount_input"
            ):
                self.dashboard.payment_panel.amount_input.clear()
            self._update_change_display()
        else:
            self.auto_fill_payment_amount(method)

    def execute_checkout(self, dp_payment_method: str | None = None) -> None:
        """Mengeksekusi penyimpanan transaksi dari DashboardPOS ke database SQLite.

        Args:
            dp_payment_method: Metode pembayaran khusus uang muka (DP) yang akan
                disimpan ke kolom payment_method pada tabel sale_payments apabila
                status pembayaran bernilai PARTIAL.
        """
        if hasattr(self.dashboard, "validate_payment"):
            is_valid, val_err = self.dashboard.validate_payment()
            if not is_valid:
                CustomMessageBox.warning(
                    self._get_dialog_parent(),
                    "Validasi Pembayaran",
                    val_err,
                )
                self.transaction_failed.emit(val_err)
                return
        elif hasattr(self.dashboard, "payment_panel") and hasattr(
            self.dashboard.payment_panel, "validate_payment"
        ):
            is_valid, val_err = self.dashboard.payment_panel.validate_payment()
            if not is_valid:
                CustomMessageBox.warning(
                    self._get_dialog_parent(),
                    "Validasi Pembayaran",
                    val_err,
                )
                self.transaction_failed.emit(val_err)
                return

        payment_data = self.dashboard.get_payment_data()
        custom_sale_datetime = (
            self.dashboard.get_custom_sale_datetime()
            if hasattr(self.dashboard, "get_custom_sale_datetime")
            else None
        )

        try:
            result = self.repository.process_sale(
                cart_items=self._cart_items,
                discount=self._discount,
                rounding=self._rounding,
                tip=self._tip,
                payment_method=str(payment_data["payment_method"]),
                amount_paid=int(payment_data["amount_paid"]),
                customer_name=str(payment_data["customer_name"]),
                cashier_name=self.cashier_name,
                note=str(payment_data["note"]),
                print_receipt=bool(payment_data["print_receipt"]),
                due_date=payment_data.get("due_date"),
                payment_status=payment_data.get("payment_status"),
                dp_payment_method=dp_payment_method,
                sale_datetime=custom_sale_datetime,
            )
        except TransactionError as exc:
            logger.warning("Validasi transaksi ditolak: %s", exc)
            CustomMessageBox.warning(
                self._get_dialog_parent(), "Transaksi Gagal", str(exc)
            )
            self.transaction_failed.emit(str(exc))
            return
        except Exception as exc:
            logger.exception("Terjadi kesalahan saat menyimpan transaksi")
            error_msg = f"Terjadi kesalahan sistem saat menyimpan transaksi:\n{exc}"
            CustomMessageBox.critical(
                self._get_dialog_parent(),
                "Kesalahan Database",
                error_msg,
            )
            self.transaction_failed.emit(error_msg)
            return

        self._handle_clear_cart()
        self.transaction_completed.emit(result)

    def get_current_total(self) -> int:
        """Mengembalikan total tagihan akhir transaksi aktif saat ini.

        Returns:
            Total tagihan akhir dalam rupiah.
        """
        return self._calculate_total()
