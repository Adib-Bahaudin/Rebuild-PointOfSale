"""Unit test End-to-End Step 5: trigger cetak nota otomatis saat checkout dashboard berhasil."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from core.system.printer import (
    AsyncReceiptPrinter,
    PrinterConfig,
    PrinterConfigStore,
    PrintJobResult,
    ReceiptPrinterService,
    SimulatorFilePrinterBackend,
    Win32RawPrinterBackend,
)
from core.system.printer.receipt_formatter import ESC_INIT
from core.transaksi_backend import CatalogProduct, TransactionResult
from ui.dashboard_ui import DashboardPOS
from util.core.dashboard_transaksi_helper import DashboardTransaksiHelper


class _FailingWin32Print:
    """Modul tiruan win32print yang selalu gagal membuka printer untuk menguji penanganan error."""

    def OpenPrinter(self, printer_name: str) -> str:
        """Memicu RuntimeError untuk mensimulasikan printer tidak terhubung atau offline.

        Args:
            printer_name: Nama printer target.

        Raises:
            RuntimeError: Selalu memicu error simulasi printer offline.
        """
        raise RuntimeError(f"Printer '{printer_name}' tidak ditemukan atau offline")


class TestPrinterStep5EndToEnd(unittest.TestCase):
    """Menguji alur penuh checkout dashboard hingga cetak nota otomatis tanpa printer fisik."""

    @classmethod
    def setUpClass(cls) -> None:
        """Memastikan QApplication tersedia untuk instansiasi DashboardPOS dan sinyal Qt."""
        cls._app = QApplication.instance() or QApplication([])

    def _build_sample_product(self) -> CatalogProduct:
        """Membuat satu produk jasa contoh untuk dimasukkan ke keranjang dashboard.

        Returns:
            Instance CatalogProduct bertipe SERVICE.
        """
        return CatalogProduct(
            line_type="SERVICE",
            sku="FC-A4",
            name="Fotokopi A4",
            category_name="Jasa",
            selling_price=500,
            service_id=1,
            variant_name="Jasa",
            conversion_qty=1.0,
            available_stock=0.0,
        )

    def _build_transaction_result(
        self,
        print_receipt: bool = True,
        note: str = "Jilid lakban hitam",
    ) -> TransactionResult:
        """Membuat objek TransactionResult simulasi hasil penyimpanan database.

        Args:
            print_receipt: Status centang cetak nota dari form pembayaran dashboard.
            note: Catatan transaksi dari kasir.

        Returns:
            Instance TransactionResult siap dikembalikan oleh process_sale tiruan.
        """
        return TransactionResult(
            sale_id=501,
            invoice_number="INV-20261202-0055",
            sale_date="2026-12-02 11:10:00",
            customer_name="Umum",
            cashier_name="Adib",
            payment_method="Tunai",
            subtotal=15000,
            discount=0,
            rounding=0,
            tip=0,
            total=15000,
            amount_paid=50000,
            change_amount=35000,
            print_receipt=print_receipt,
            items=[
                {
                    "id": 1,
                    "sku": "FC-A4",
                    "name": "Fotokopi A4",
                    "item_type": "Jasa",
                    "price": 500,
                    "qty": 30,
                    "subtotal": 15000,
                }
            ],
            payment_status="PAID",
            remaining_amount=0,
            due_date=None,
            note=note,
        )

    def _create_dashboard_env(
        self,
        tmp_dir: str,
        config: PrinterConfig,
        win32_backend: Win32RawPrinterBackend | None = None,
    ) -> tuple[DashboardPOS, DashboardTransaksiHelper, Path]:
        """Menyiapkan DashboardPOS, PrinterConfigStore, dan DashboardTransaksiHelper terisolasi.

        Args:
            tmp_dir: Direktori sementara untuk menyimpan file konfigurasi dan preview struk.
            config: Konfigurasi printer yang akan ditulis ke file JSON pengujian.
            win32_backend: Backend win32 tiruan opsional untuk skenario uji error fisik.

        Returns:
            Tuple berisi (dashboard, helper, preview_dir).
        """
        tmp_path = Path(tmp_dir)
        config_store = PrinterConfigStore(config_path=tmp_path / "printer_settings.json")
        config_store.save(config)

        preview_dir = tmp_path / "receipt_previews"
        service = ReceiptPrinterService(
            config_store=config_store,
            simulator_backend=SimulatorFilePrinterBackend(output_dir=preview_dir),
            win32_backend=win32_backend,
        )
        async_printer = AsyncReceiptPrinter(service=service)

        dashboard = DashboardPOS(user_name="Adib", user_role="USER")
        helper = DashboardTransaksiHelper(
            dashboard=dashboard,
            db_path=tmp_path / "test_nonexistent.db",
            cashier_name="Adib",
            enable_notifications=False,
            async_printer=async_printer,
        )
        return dashboard, helper, preview_dir

    def test_e2e_checkout_triggers_auto_print_and_writes_receipt_files(self) -> None:
        """Memastikan klik Bayar memicu cetak nota otomatis ke file simulator .txt dan .bin."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = PrinterConfig(
                mode="simulator",
                paper_width_mm=58,
                auto_print=True,
                copies=1,
                store_name="BAROKAH COPY & PRINTING",
                store_phone="0812-3456-7890",
            )
            dashboard, helper, preview_dir = self._create_dashboard_env(tmp_dir, config)
            helper.controller._add_product_to_cart(self._build_sample_product())

            trx_result = self._build_transaction_result(
                print_receipt=True,
                note="Jilid lakban hitam",
            )
            payment_payload: dict[str, Any] = {
                "payment_method": "Tunai",
                "amount_paid": 50000,
                "customer_name": "Umum",
                "note": "Jilid lakban hitam",
                "print_receipt": True,
                "due_date": None,
                "payment_status": "PAID",
            }

            sales_captured: list[TransactionResult] = []
            prints_captured: list[PrintJobResult] = []
            loop = QEventLoop()

            def _on_sale(res: TransactionResult) -> None:
                sales_captured.append(res)

            def _on_printed(job_res: PrintJobResult) -> None:
                prints_captured.append(job_res)
                loop.quit()

            helper.sale_succeeded.connect(_on_sale)
            helper.receipt_printed.connect(_on_printed)
            QTimer.singleShot(3000, loop.quit)

            with (
                patch.object(dashboard, "validate_payment", return_value=(True, "")),
                patch.object(dashboard, "get_payment_data", return_value=payment_payload),
                patch.object(helper.repository, "process_sale", return_value=trx_result),
            ):
                dashboard.checkout_requested.emit()
                loop.exec()

            self.assertEqual(len(sales_captured), 1)
            self.assertEqual(sales_captured[0].invoice_number, "INV-20261202-0055")
            self.assertEqual(len(prints_captured), 1)

            job = prints_captured[0]
            self.assertTrue(job.success)
            self.assertEqual(job.mode, "simulator")
            self.assertEqual(job.invoice_number, "INV-20261202-0055")
            assert job.preview_file_path is not None
            assert job.raw_file_path is not None
            self.assertTrue(job.preview_file_path.exists())
            self.assertTrue(job.raw_file_path.exists())
            self.assertEqual(job.preview_file_path.parent, preview_dir.resolve())

            txt_content = job.preview_file_path.read_text(encoding="utf-8")
            self.assertIn("INV-20261202-0055", txt_content)
            self.assertIn("Fotokopi A4", txt_content)
            self.assertIn("Rp 15.000", txt_content)
            self.assertIn("Rp 35.000", txt_content)
            self.assertIn("Jilid lakban hitam", txt_content)

            bin_content = job.raw_file_path.read_bytes()
            self.assertTrue(bin_content.startswith(ESC_INIT))

    def test_e2e_skips_print_when_dashboard_checkbox_disabled(self) -> None:
        """Memastikan cetak nota dilewati saat kasir mematikan opsi cetak nota di dashboard."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = PrinterConfig(mode="simulator", auto_print=True)
            dashboard, helper, preview_dir = self._create_dashboard_env(tmp_dir, config)
            helper.controller._add_product_to_cart(self._build_sample_product())

            trx_result = self._build_transaction_result(print_receipt=False)
            payment_payload: dict[str, Any] = {
                "payment_method": "Tunai",
                "amount_paid": 50000,
                "customer_name": "Umum",
                "note": "",
                "print_receipt": False,
                "due_date": None,
                "payment_status": "PAID",
            }

            sales_captured: list[TransactionResult] = []
            prints_captured: list[PrintJobResult] = []
            helper.sale_succeeded.connect(sales_captured.append)
            helper.receipt_printed.connect(prints_captured.append)

            with (
                patch.object(dashboard, "validate_payment", return_value=(True, "")),
                patch.object(dashboard, "get_payment_data", return_value=payment_payload),
                patch.object(helper.repository, "process_sale", return_value=trx_result),
            ):
                dashboard.checkout_requested.emit()

            self.assertEqual(len(sales_captured), 1)
            self.assertEqual(len(prints_captured), 0)
            self.assertFalse(preview_dir.exists())

    def test_e2e_respects_auto_print_disabled_and_allows_force_reprint(self) -> None:
        """Memastikan auto_print=False menahan cetak otomatis namun tetap mengizinkan cetak paksa."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = PrinterConfig(mode="simulator", auto_print=False)
            _dashboard, helper, preview_dir = self._create_dashboard_env(tmp_dir, config)

            trx_result = self._build_transaction_result(print_receipt=True)
            dispatched_auto = helper.print_transaction_receipt(trx_result, force=False)
            self.assertFalse(dispatched_auto)
            self.assertFalse(preview_dir.exists())

            prints_captured: list[PrintJobResult] = []
            loop = QEventLoop()

            def _on_printed(job_res: PrintJobResult) -> None:
                prints_captured.append(job_res)
                loop.quit()

            helper.receipt_printed.connect(_on_printed)
            QTimer.singleShot(3000, loop.quit)

            dispatched_force = helper.print_transaction_receipt(trx_result, force=True)
            self.assertTrue(dispatched_force)
            loop.exec()

            self.assertEqual(len(prints_captured), 1)
            self.assertTrue(prints_captured[0].success)

    def test_e2e_printer_failure_does_not_fail_saved_transaction(self) -> None:
        """Memastikan error printer fisik tidak menggagalkan transaksi dan memancarkan sinyal gagal."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = PrinterConfig(
                printer_name="POS-58 Offline",
                mode="win32",
                auto_print=True,
            )
            failing_backend = Win32RawPrinterBackend(
                win32print_module=_FailingWin32Print()
            )
            dashboard, helper, _preview_dir = self._create_dashboard_env(
                tmp_dir,
                config,
                win32_backend=failing_backend,
            )
            helper.controller._add_product_to_cart(self._build_sample_product())

            trx_result = self._build_transaction_result(print_receipt=True)
            payment_payload: dict[str, Any] = {
                "payment_method": "Tunai",
                "amount_paid": 50000,
                "customer_name": "Umum",
                "note": "",
                "print_receipt": True,
                "due_date": None,
                "payment_status": "PAID",
            }

            sales_captured: list[TransactionResult] = []
            failures_captured: list[PrintJobResult] = []
            loop = QEventLoop()

            def _on_failed(job_res: PrintJobResult) -> None:
                failures_captured.append(job_res)
                loop.quit()

            helper.sale_succeeded.connect(sales_captured.append)
            helper.receipt_print_failed.connect(_on_failed)
            QTimer.singleShot(3000, loop.quit)

            with (
                patch.object(dashboard, "validate_payment", return_value=(True, "")),
                patch.object(dashboard, "get_payment_data", return_value=payment_payload),
                patch.object(helper.repository, "process_sale", return_value=trx_result),
            ):
                dashboard.checkout_requested.emit()
                loop.exec()

            self.assertEqual(len(sales_captured), 1)
            self.assertEqual(len(failures_captured), 1)
            self.assertFalse(failures_captured[0].success)
            self.assertIn("POS-58 Offline", failures_captured[0].message)


if __name__ == "__main__":
    unittest.main()