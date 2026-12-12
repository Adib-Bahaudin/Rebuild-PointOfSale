"""Modul model data untuk sistem deteksi dan pencetakan nota thermal POS."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from core.riwayat_backend import TransactionFullDetail
    from core.transaksi_backend import TransactionResult

PrinterCategory = Literal["Thermal", "Standar", "Virtual"]
PaperWidthMm = Literal[58, 80]
PrinterMode = Literal["win32", "simulator"]


@dataclass(frozen=True)
class PrinterInfo:
    """Menyimpan informasi detail dari satu printer yang terdeteksi di sistem.

    Attributes:
        name: Nama printer yang terdaftar pada sistem operasi.
        driver_name: Nama driver yang digunakan oleh printer.
        port_name: Port koneksi printer seperti USB001, COM3, atau alamat IP.
        category: Kategori hasil klasifikasi berupa Thermal, Standar, atau Virtual.
        is_thermal: Bernilai True jika printer teridentifikasi sebagai thermal kasir.
        is_default: Bernilai True jika merupakan printer default sistem operasi.
        paper_width_mm: Lebar kertas bawaan dalam milimeter jika tersedia dari driver.
    """

    name: str
    driver_name: str
    port_name: str
    category: PrinterCategory
    is_thermal: bool
    is_default: bool
    paper_width_mm: float | None = None


@dataclass(frozen=True)
class ReceiptItem:
    """Merepresentasikan satu baris item produk atau jasa pada nota penjualan.

    Attributes:
        sku: Kode SKU produk atau jasa.
        name: Nama tampilan item termasuk varian satuan.
        item_type: Tipe item seperti Satuan, Paket, atau Jasa.
        qty: Jumlah kuantitas pembelian.
        unit_price: Harga jual satuan dalam rupiah.
        subtotal: Subtotal harga baris dalam rupiah.
    """

    sku: str
    name: str
    item_type: str
    qty: int | float
    unit_price: int
    subtotal: int

    @classmethod
    def from_ui_dict(cls, raw_item: dict[str, Any]) -> ReceiptItem:
        """Membentuk instance ReceiptItem dari dictionary item milik TransactionResult.

        Args:
            raw_item: Dictionary item dengan kunci sku, name, item_type, qty, price, dan subtotal.

        Returns:
            Instance ReceiptItem yang telah dinormalisasi tipenya.
        """
        return cls(
            sku=str(raw_item.get("sku", "")),
            name=str(raw_item.get("name", "")),
            item_type=str(raw_item.get("item_type", "")),
            qty=int(raw_item.get("qty", 0)),
            unit_price=int(raw_item.get("price", 0)),
            subtotal=int(raw_item.get("subtotal", 0)),
        )


@dataclass(frozen=True)
class ReceiptData:
    """Menyimpan seluruh data transaksi yang dibutuhkan untuk mencetak nota.

    Attributes:
        invoice_number: Nomor faktur unik transaksi.
        sale_date: Tanggal dan waktu transaksi dalam format string.
        customer_name: Nama pelanggan atau 'Umum'.
        cashier_name: Nama kasir yang memproses transaksi.
        payment_method: Metode pembayaran yang digunakan.
        payment_status: Status pembayaran berupa 'PAID', 'PARTIAL', atau 'UNPAID'.
        subtotal: Total kotor seluruh item sebelum penyesuaian.
        discount: Nominal diskon transaksi.
        rounding: Nominal pembulatan tagihan.
        tip: Nominal tip atau bonus.
        total: Total tagihan akhir transaksi.
        amount_paid: Nominal uang yang dibayarkan pelanggan.
        change_amount: Nominal kembalian untuk pelanggan.
        remaining_amount: Sisa piutang yang belum terbayar jika PARTIAL atau UNPAID.
        due_date: Tanggal jatuh tempo pelunasan piutang jika ada.
        items: Tuple item yang dibeli pada transaksi ini.
        note: Catatan tambahan transaksi jika tersedia.
    """

    invoice_number: str
    sale_date: str
    customer_name: str
    cashier_name: str
    payment_method: str
    payment_status: str
    subtotal: int
    discount: int
    rounding: int
    tip: int
    total: int
    amount_paid: int
    change_amount: int
    remaining_amount: int
    due_date: str | None
    items: tuple[ReceiptItem, ...]
    note: str = ""

    @classmethod
    def from_transaction_result(
        cls,
        result: TransactionResult,
        note: str = "",
    ) -> ReceiptData:
        """Mengonversi objek TransactionResult dari backend menjadi ReceiptData.

        Args:
            result: Objek hasil transaksi yang dikembalikan oleh TransactionRepository.
            note: Catatan transaksi opsional jika ingin ditampilkan pada nota.

        Returns:
            Instance ReceiptData yang siap diproses oleh formatter nota.
        """
        receipt_items = tuple(
            ReceiptItem.from_ui_dict(item) for item in result.items
        )
        return cls(
            invoice_number=result.invoice_number,
            sale_date=result.sale_date,
            customer_name=result.customer_name,
            cashier_name=result.cashier_name,
            payment_method=result.payment_method,
            payment_status=result.payment_status,
            subtotal=result.subtotal,
            discount=result.discount,
            rounding=result.rounding,
            tip=result.tip,
            total=result.total,
            amount_paid=result.amount_paid,
            change_amount=result.change_amount,
            remaining_amount=result.remaining_amount,
            due_date=result.due_date,
            items=receipt_items,
            note=note.strip(),
        )

    @classmethod
    def from_transaction_detail(cls, detail: TransactionFullDetail) -> ReceiptData:
        """Mengonversi objek TransactionFullDetail dari riwayat menjadi ReceiptData.

        Args:
            detail: Objek detail transaksi lengkap hasil query RiwayatRepository.

        Returns:
            Instance ReceiptData yang siap diproses oleh formatter nota.
        """
        receipt_items: list[ReceiptItem] = []
        for item in detail.items:
            raw_qty = float(item.quantity)
            normalized_qty: int | float = (
                int(raw_qty) if raw_qty.is_integer() else round(raw_qty, 2)
            )
            receipt_items.append(
                ReceiptItem(
                    sku="",
                    name=str(item.description),
                    item_type=str(item.line_type),
                    qty=normalized_qty,
                    unit_price=int(item.unit_price),
                    subtotal=int(item.subtotal),
                )
            )

        due_date = detail.payment.due_date.strip() or None
        return cls(
            invoice_number=detail.metadata.invoice_number,
            sale_date=detail.metadata.sale_date,
            customer_name=detail.metadata.customer_name,
            cashier_name=detail.metadata.cashier_name,
            payment_method=detail.payment.payment_method,
            payment_status=detail.payment.payment_status,
            subtotal=detail.amounts.subtotal,
            discount=detail.amounts.discount,
            rounding=detail.amounts.rounding,
            tip=detail.amounts.tip,
            total=detail.amounts.total,
            amount_paid=detail.payment.amount_paid,
            change_amount=detail.payment.change_amount,
            remaining_amount=detail.payment.remaining_amount,
            due_date=due_date,
            items=tuple(receipt_items),
            note=detail.metadata.notes.strip(),
        )


@dataclass
class PrinterConfig:
    """Menyimpan konfigurasi printer thermal dan identitas toko pada nota.

    Attributes:
        printer_name: Nama printer target pada Windows Print Spooler.
        mode: Mode eksekusi cetak berupa 'win32' untuk printer fisik atau 'simulator' untuk pengujian.
        paper_width_mm: Lebar kertas thermal dalam milimeter (58 atau 80).
        auto_print: Aktifkan pencetakan otomatis saat invoice berhasil disimpan.
        default_print_receipt: Status bawaan toggle cetak nota di kasir (True untuk cetak setiap transaksi, False untuk tanpa nota).
        auto_cut: Kirim perintah potong kertas otomatis ESC/POS di akhir nota.
        open_cash_drawer: Kirim sinyal pembuka laci kasir (RJ11) saat mencetak.
        copies: Jumlah salinan nota yang dicetak per transaksi.
        store_name: Nama toko pada bagian header nota.
        store_address: Alamat toko pada bagian header nota.
        store_phone: Nomor telepon atau WhatsApp toko pada header nota.
        footer_message: Pesan penutup pada bagian bawah nota.
        extra_thermal_keywords: Daftar kata kunci tambahan untuk deteksi printer thermal OEM.
    """

    printer_name: str = ""
    mode: PrinterMode = "simulator"
    paper_width_mm: PaperWidthMm = 58
    auto_print: bool = True
    default_print_receipt: bool = False
    auto_cut: bool = True
    open_cash_drawer: bool = False
    copies: int = 1
    store_name: str = "BAROKAH COPY & PRINTING"
    store_address: str = "Muntilan, Magelang"
    store_phone: str = ""
    footer_message: str = "Terima kasih atas kunjungan Anda!"
    extra_thermal_keywords: list[str] = field(default_factory=list)

    @property
    def chars_per_line(self) -> int:
        """Menghitung jumlah karakter maksimum per baris berdasarkan lebar kertas.

        Returns:
            32 karakter untuk kertas 58mm dan 48 karakter untuk kertas 80mm.
        """
        return 48 if self.paper_width_mm == 80 else 32

    def to_dict(self) -> dict[str, Any]:
        """Mengonversi konfigurasi printer ke dictionary agar dapat diserialisasi ke JSON.

        Returns:
            Dictionary berisi seluruh field konfigurasi printer.
        """
        return {
            "printer_name": self.printer_name,
            "mode": self.mode,
            "paper_width_mm": self.paper_width_mm,
            "auto_print": self.auto_print,
            "default_print_receipt": self.default_print_receipt,
            "auto_cut": self.auto_cut,
            "open_cash_drawer": self.open_cash_drawer,
            "copies": self.copies,
            "store_name": self.store_name,
            "store_address": self.store_address,
            "store_phone": self.store_phone,
            "footer_message": self.footer_message,
            "extra_thermal_keywords": list(self.extra_thermal_keywords),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PrinterConfig:
        """Membentuk PrinterConfig dari dictionary JSON dengan validasi nilai bawaan.

        Args:
            data: Dictionary hasil pembacaan file JSON konfigurasi.

        Returns:
            Instance PrinterConfig yang valid dan aman digunakan.
        """
        raw_mode = str(data.get("mode", "simulator")).strip().lower()
        mode: PrinterMode = "win32" if raw_mode == "win32" else "simulator"

        raw_width = data.get("paper_width_mm", 58)
        paper_width_mm: PaperWidthMm = 80 if int(raw_width) == 80 else 58

        raw_copies = data.get("copies", 1)
        copies = max(1, min(5, int(raw_copies)))

        raw_keywords = data.get("extra_thermal_keywords", [])
        keywords = (
            [str(item).strip() for item in raw_keywords if str(item).strip()]
            if isinstance(raw_keywords, list)
            else []
        )

        return cls(
            printer_name=str(data.get("printer_name", "")).strip(),
            mode=mode,
            paper_width_mm=paper_width_mm,
            auto_print=bool(data.get("auto_print", True)),
            default_print_receipt=bool(data.get("default_print_receipt", False)),
            auto_cut=bool(data.get("auto_cut", True)),
            open_cash_drawer=bool(data.get("open_cash_drawer", False)),
            copies=copies,
            store_name=str(data.get("store_name", "BAROKAH COPY & PRINTING")).strip(),
            store_address=str(data.get("store_address", "Muntilan, Magelang")).strip(),
            store_phone=str(data.get("store_phone", "")).strip(),
            footer_message=str(
                data.get("footer_message", "Terima kasih atas kunjungan Anda!")
            ).strip(),
            extra_thermal_keywords=keywords,
        )
