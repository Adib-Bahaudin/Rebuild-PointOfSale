"""Unit test untuk Step 2: formatter nota thermal 58mm/80mm dan byte ESC/POS."""

from __future__ import annotations

import unittest

from core.system.printer import (
    PrinterConfig,
    ReceiptData,
    ReceiptFormatter,
    ReceiptItem,
)
from core.system.printer.receipt_formatter import (
    BOLD_ON,
    CUT_PARTIAL,
    ESC_INIT,
    OPEN_CASH_DRAWER,
)


class TestPrinterStep2(unittest.TestCase):
    """Menguji pemformatan nota 58mm, 80mm, status pembayaran, dan payload ESC/POS."""

    def _sample_paid_receipt(self) -> ReceiptData:
        """Membuat contoh ReceiptData berstatus PAID dengan diskon, pembulatan, dan tip.

        Returns:
            Objek ReceiptData lunas lengkap untuk pengujian.
        """
        return ReceiptData(
            invoice_number="INV-20261202-0001",
            sale_date="2026-12-02 09:15:00",
            customer_name="Umum",
            cashier_name="Adib",
            payment_method="Tunai",
            payment_status="PAID",
            subtotal=32300,
            discount=2000,
            rounding=200,
            tip=500,
            total=31000,
            amount_paid=50000,
            change_amount=19000,
            remaining_amount=0,
            due_date=None,
            items=(
                ReceiptItem(
                    sku="FC-A4",
                    name="Fotokopi A4 Hitam Putih Bolak Balik Kualitas Tinggi",
                    item_type="Jasa",
                    qty=40,
                    unit_price=500,
                    subtotal=20000,
                ),
                ReceiptItem(
                    sku="KRT-F4",
                    name="Kertas HVS F4 75gr (Rim)",
                    item_type="Satuan",
                    qty=1,
                    unit_price=12300,
                    subtotal=12300,
                ),
            ),
            note="Sudah termasuk jilid spiral plastik",
        )

    def _sample_partial_receipt(self) -> ReceiptData:
        """Membuat contoh ReceiptData berstatus PARTIAL (DP / Cicilan).

        Returns:
            Objek ReceiptData dengan uang muka dan jatuh tempo.
        """
        return ReceiptData(
            invoice_number="INV-20261202-0002",
            sale_date="2026-12-02 10:00:00",
            customer_name="Budi Santoso",
            cashier_name="Adib",
            payment_method="Cicilan",
            payment_status="PARTIAL",
            subtotal=150000,
            discount=0,
            rounding=0,
            tip=0,
            total=150000,
            amount_paid=50000,
            change_amount=0,
            remaining_amount=100000,
            due_date="2026-12-14",
            items=(
                ReceiptItem(
                    sku="BNR-01",
                    name="Cetak Spanduk Flexi 280gr (3x1m)",
                    item_type="Jasa",
                    qty=1,
                    unit_price=150000,
                    subtotal=150000,
                ),
            ),
            note="Ambil besok pagi",
        )

    def test_format_58mm_paid_receipt_line_limits_and_escpos(self) -> None:
        """Memastikan nota 58mm tidak melebihi 32 karakter per baris dan memuat byte ESC/POS."""
        config = PrinterConfig(
            paper_width_mm=58,
            auto_cut=True,
            open_cash_drawer=False,
            store_name="BAROKAH COPY & PRINTING",
            store_address="Jl. Pemuda No. 10, Muntilan, Magelang",
            store_phone="0812-3456-7890",
        )
        formatter = ReceiptFormatter(config)
        formatted = formatter.build_receipt(self._sample_paid_receipt())

        self.assertEqual(formatted.chars_per_line, 32)
        for line in formatted.plain_text.splitlines():
            self.assertLessEqual(
                len(line),
                32,
                f"Baris melebihi 32 karakter: '{line}' ({len(line)})",
            )

        self.assertIn("INV-20261202-0001", formatted.plain_text)
        self.assertIn("-Rp 2.000", formatted.plain_text)
        self.assertIn("+Rp 200", formatted.plain_text)
        self.assertIn("Rp 31.000", formatted.plain_text)
        self.assertIn("Rp 19.000", formatted.plain_text)
        self.assertIn("PREVIEW 58mm (32 char)", formatted.preview_box)

        self.assertTrue(formatted.escpos_bytes.startswith(ESC_INIT))
        self.assertIn(BOLD_ON, formatted.escpos_bytes)
        self.assertIn(CUT_PARTIAL, formatted.escpos_bytes)
        self.assertNotIn(OPEN_CASH_DRAWER, formatted.escpos_bytes)

    def test_format_80mm_partial_receipt_with_cash_drawer(self) -> None:
        """Memastikan nota 80mm menampilkan DP, sisa tagihan, jatuh tempo, dan sinyal laci."""
        config = PrinterConfig(
            paper_width_mm=80,
            auto_cut=True,
            open_cash_drawer=True,
        )
        formatter = ReceiptFormatter(config)
        formatted = formatter.build_receipt(self._sample_partial_receipt())

        self.assertEqual(formatted.chars_per_line, 48)
        for line in formatted.plain_text.splitlines():
            self.assertLessEqual(
                len(line),
                48,
                f"Baris melebihi 48 karakter: '{line}' ({len(line)})",
            )

        self.assertIn("DP / CICILAN", formatted.plain_text)
        self.assertIn("DP / Bayar", formatted.plain_text)
        self.assertIn("Sisa Tagihan", formatted.plain_text)
        self.assertIn("Rp 100.000", formatted.plain_text)
        self.assertIn("14/12/2026", formatted.plain_text)
        self.assertIn(OPEN_CASH_DRAWER, formatted.escpos_bytes)

    def test_format_unpaid_receipt_without_cut(self) -> None:
        """Memastikan nota UNPAID menampilkan status belum lunas dan menghormati auto_cut=False."""
        config = PrinterConfig(paper_width_mm=58, auto_cut=False)
        formatter = ReceiptFormatter(config)
        unpaid_receipt = ReceiptData(
            invoice_number="INV-20261202-0003",
            sale_date="2026-12-02 11:00:00",
            customer_name="Kantor Desa",
            cashier_name="Adib",
            payment_method="Hutang",
            payment_status="UNPAID",
            subtotal=75000,
            discount=0,
            rounding=-500,
            tip=0,
            total=74500,
            amount_paid=0,
            change_amount=0,
            remaining_amount=74500,
            due_date="2026-12-14",
            items=(
                ReceiptItem(
                    sku="ATK-01",
                    name="Map Snellhecter Plastik",
                    item_type="Satuan",
                    qty=15,
                    unit_price=5000,
                    subtotal=75000,
                ),
            ),
        )

        formatted = formatter.build_receipt(unpaid_receipt)
        self.assertIn("BELUM LUNAS", formatted.plain_text)
        self.assertIn("-Rp 500", formatted.plain_text)
        self.assertIn("Rp 74.500", formatted.plain_text)
        self.assertNotIn(CUT_PARTIAL, formatted.escpos_bytes)

    def test_build_test_receipt(self) -> None:
        """Memastikan nota uji cetak memiliki penggaris karakter selebar kertas."""
        config = PrinterConfig(
            printer_name="POS-58",
            mode="simulator",
            paper_width_mm=58,
        )
        formatter = ReceiptFormatter(config)
        formatted = formatter.build_test_receipt()

        self.assertIn("TEST CETAK PRINTER", formatted.plain_text)
        self.assertIn("12345678901234567890123456789012", formatted.plain_text)
        self.assertIn("POS-58", formatted.plain_text)


if __name__ == "__main__":
    unittest.main()