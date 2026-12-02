"""Unit test untuk Step 1: model nota, penyimpanan konfigurasi, dan detektor printer."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from core.system.printer import (
    PrinterConfig,
    PrinterConfigStore,
    PrinterDetector,
    ReceiptData,
)
from core.transaksi_backend import TransactionResult


class TestPrinterStep1(unittest.TestCase):
    """Menguji seluruh komponen Step 1 tanpa memerlukan printer thermal fisik."""

    def _build_mock_printers(self) -> list[dict[str, Any]]:
        """Membuat daftar printer simulasi mencakup Thermal, Inkjet/Laser, dan Virtual.

        Returns:
            Daftar dictionary metadata printer menyerupai hasil win32print level 2.
        """
        return [
            {
                "pPrinterName": "Brother DCP-T420W Printer",
                "pDriverName": "Brother DCP-T420W",
                "pPortName": "USB002",
                "pDevMode": SimpleNamespace(PaperWidth=2100),
            },
            {
                "pPrinterName": "EPSON L3210 Series",
                "pDriverName": "EPSON L3210 Series",
                "pPortName": "USB003",
                "pDevMode": SimpleNamespace(PaperWidth=2100),
            },
            {
                "pPrinterName": "Microsoft Print to PDF",
                "pDriverName": "Microsoft Print To PDF",
                "pPortName": "PORTPROMPT:",
                "pDevMode": SimpleNamespace(PaperWidth=2100),
            },
            {
                "pPrinterName": "POS-58",
                "pDriverName": "POS-58-Series",
                "pPortName": "USB001",
                "pDevMode": SimpleNamespace(PaperWidth=580),
            },
            {
                "pPrinterName": "Printer Kasir Tanpa Merek",
                "pDriverName": "OEM Mini Driver",
                "pPortName": "COM4",
                "pDevMode": SimpleNamespace(PaperWidth=800),
            },
        ]

    def test_detect_and_prioritize_thermal_printers(self) -> None:
        """Memastikan printer thermal terdeteksi dan diurutkan sebelum laser/inkjet."""
        detector = PrinterDetector(
            enum_printers_fn=self._build_mock_printers,
            default_printer_fn=lambda: "POS-58",
        )

        all_physical = detector.get_all_printers(include_virtual=False)
        thermal_only = detector.get_thermal_printers()
        standard_only = detector.get_standard_printers()

        self.assertEqual(len(all_physical), 4)
        self.assertEqual(len(thermal_only), 2)
        self.assertEqual(len(standard_only), 2)

        self.assertTrue(all_physical[0].is_thermal)
        self.assertTrue(all_physical[1].is_thermal)
        self.assertEqual(all_physical[0].name, "POS-58")
        self.assertTrue(all_physical[0].is_default)
        self.assertEqual(all_physical[1].name, "Printer Kasir Tanpa Merek")
        self.assertEqual(all_physical[1].paper_width_mm, 80.0)

        standard_names = {printer.name for printer in standard_only}
        self.assertEqual(
            standard_names,
            {"Brother DCP-T420W Printer", "EPSON L3210 Series"},
        )

    def test_detect_with_virtual_printers_included(self) -> None:
        """Memastikan printer virtual hanya muncul saat include_virtual bernilai True."""
        detector = PrinterDetector(
            enum_printers_fn=self._build_mock_printers,
            default_printer_fn=lambda: "",
        )

        with_virtual = detector.get_all_printers(include_virtual=True)
        self.assertEqual(len(with_virtual), 5)
        self.assertEqual(with_virtual[-1].category, "Virtual")
        self.assertEqual(with_virtual[-1].name, "Microsoft Print to PDF")

    def test_config_store_save_load_and_corrupted_fallback(self) -> None:
        """Memastikan konfigurasi printer tersimpan, terbaca, dan aman saat file rusak."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_file = Path(tmp_dir) / "printer_settings.json"
            store = PrinterConfigStore(config_path=config_file)

            default_cfg = store.load()
            self.assertEqual(default_cfg.mode, "simulator")
            self.assertEqual(default_cfg.paper_width_mm, 58)
            self.assertEqual(default_cfg.chars_per_line, 32)

            custom_cfg = PrinterConfig(
                printer_name="POS-58",
                mode="win32",
                paper_width_mm=80,
                auto_print=True,
                copies=2,
                store_name="Barokah Copy & Printing",
                store_phone="0812-3456-7890",
                extra_thermal_keywords=["custom-mini"],
            )
            store.save(custom_cfg)

            loaded_cfg = store.load()
            self.assertEqual(loaded_cfg.printer_name, "POS-58")
            self.assertEqual(loaded_cfg.mode, "win32")
            self.assertEqual(loaded_cfg.paper_width_mm, 80)
            self.assertEqual(loaded_cfg.chars_per_line, 48)
            self.assertEqual(loaded_cfg.copies, 2)
            self.assertEqual(loaded_cfg.extra_thermal_keywords, ["custom-mini"])

            config_file.write_text("{corrupted-json", encoding="utf-8")
            fallback_cfg = store.load()
            self.assertEqual(fallback_cfg.mode, "simulator")
            self.assertEqual(fallback_cfg.paper_width_mm, 58)

    def test_receipt_data_mapping_from_transaction_result(self) -> None:
        """Memastikan pemetaan TransactionResult ke ReceiptData berjalan akurat."""
        trx_result = TransactionResult(
            sale_id=101,
            invoice_number="INV-20261202-0001",
            sale_date="2026-12-02 08:30:00",
            customer_name="Budi Santoso",
            cashier_name="Adib",
            payment_method="Cicilan",
            subtotal=25000,
            discount=2000,
            rounding=0,
            tip=0,
            total=23000,
            amount_paid=10000,
            change_amount=0,
            print_receipt=True,
            items=[
                {
                    "id": 1,
                    "sku": "FC-A4",
                    "name": "Fotokopi A4",
                    "item_type": "Jasa",
                    "price": 500,
                    "qty": 30,
                    "subtotal": 15000,
                },
                {
                    "id": 2,
                    "sku": "JLD-01",
                    "name": "Jilid Lakban",
                    "item_type": "Jasa",
                    "price": 10000,
                    "qty": 1,
                    "subtotal": 10000,
                },
            ],
            payment_status="PARTIAL",
            remaining_amount=13000,
            due_date="2026-12-14",
        )

        receipt = ReceiptData.from_transaction_result(
            trx_result,
            note="Ambil sore jam 16.00",
        )

        self.assertEqual(receipt.invoice_number, "INV-20261202-0001")
        self.assertEqual(receipt.payment_status, "PARTIAL")
        self.assertEqual(receipt.remaining_amount, 13000)
        self.assertEqual(receipt.due_date, "2026-12-14")
        self.assertEqual(len(receipt.items), 2)
        self.assertEqual(receipt.items[0].name, "Fotokopi A4")
        self.assertEqual(receipt.items[0].subtotal, 15000)
        self.assertEqual(receipt.note, "Ambil sore jam 16.00")


if __name__ == "__main__":
    unittest.main()