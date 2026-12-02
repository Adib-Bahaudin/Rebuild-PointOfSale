"""Unit test untuk Step 4: halaman Pengaturan Aplikasi dan helper konfigurasi printer."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from core.system.printer import (
    AsyncReceiptPrinter,
    PrinterConfig,
    PrinterConfigStore,
    PrinterDetector,
    PrintJobResult,
    ReceiptPrinterService,
    SimulatorFilePrinterBackend,
)
from ui.pengaturan_aplikasi import PengaturanAplikasiPage
from util.core.pengaturan_aplikasi_helper import PengaturanAplikasiHelper


class TestPrinterStep4(unittest.TestCase):
    """Menguji integrasi UI PengaturanAplikasiPage dengan konfigurasi dan simulator cetak."""

    @classmethod
    def setUpClass(cls) -> None:
        """Memastikan QApplication tersedia untuk instansiasi widget PySide6."""
        cls._app = QApplication.instance() or QApplication([])

    def _build_mock_printers(self) -> list[dict[str, Any]]:
        """Membuat daftar printer simulasi berisi printer thermal dan standar.

        Returns:
            Daftar dictionary metadata printer menyerupai hasil win32print level 2.
        """
        return [
            {
                "pPrinterName": "EPSON L3210 Series",
                "pDriverName": "EPSON L3210 Series",
                "pPortName": "USB001",
                "pDevMode": SimpleNamespace(PaperWidth=2159),
            },
            {
                "pPrinterName": "POS-58 Thermal",
                "pDriverName": "POS-58-Series",
                "pPortName": "USB002",
                "pDevMode": SimpleNamespace(PaperWidth=580),
            },
        ]

    def test_helper_loads_config_and_printers_into_page(self) -> None:
        """Memastikan konfigurasi tersimpan dan hasil deteksi printer dimuat ke form UI."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = PrinterConfigStore(config_path=Path(tmp_dir) / "printer.json")
            store.save(
                PrinterConfig(
                    printer_name="POS-58 Thermal",
                    mode="simulator",
                    paper_width_mm=80,
                    copies=2,
                    store_name="Barokah Muntilan",
                    store_phone="0812-0000-1111",
                )
            )
            detector = PrinterDetector(
                enum_printers_fn=self._build_mock_printers,
                default_printer_fn=lambda: "EPSON L3210 Series",
            )
            page = PengaturanAplikasiPage()
            _helper = PengaturanAplikasiHelper(
                page=page,
                config_store=store,
                detector=detector,
                enable_notifications=False,
            )

            loaded_from_ui = page.get_config()
            self.assertEqual(loaded_from_ui.printer_name, "POS-58 Thermal")
            self.assertEqual(loaded_from_ui.mode, "simulator")
            self.assertEqual(loaded_from_ui.paper_width_mm, 80)
            self.assertEqual(loaded_from_ui.copies, 2)
            self.assertEqual(loaded_from_ui.store_name, "Barokah Muntilan")
            self.assertEqual(loaded_from_ui.store_phone, "0812-0000-1111")

    def test_save_config_from_ui_persists_to_json(self) -> None:
        """Memastikan sinyal simpan dari halaman menulis konfigurasi baru ke file JSON."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_path = Path(tmp_dir) / "printer.json"
            store = PrinterConfigStore(config_path=config_path)
            detector = PrinterDetector(
                enum_printers_fn=self._build_mock_printers,
                default_printer_fn=lambda: "",
            )
            page = PengaturanAplikasiPage()
            _helper = PengaturanAplikasiHelper(
                page=page,
                config_store=store,
                detector=detector,
                enable_notifications=False,
            )

            updated = PrinterConfig(
                printer_name="POS-58 Thermal",
                mode="win32",
                paper_width_mm=58,
                auto_print=False,
                auto_cut=True,
                open_cash_drawer=True,
                copies=3,
                store_name="BAROKAH COPY",
                store_address="Jl. Pemuda Muntilan",
                store_phone="0899-1234-5678",
                footer_message="Simpan nota ini sebagai bukti transaksi.",
            )
            page.set_config(updated)
            page.save_config_requested.emit(page.get_config())

            reloaded = store.load()
            self.assertEqual(reloaded.printer_name, "POS-58 Thermal")
            self.assertEqual(reloaded.mode, "win32")
            self.assertFalse(reloaded.auto_print)
            self.assertTrue(reloaded.open_cash_drawer)
            self.assertEqual(reloaded.copies, 3)
            self.assertEqual(reloaded.store_name, "BAROKAH COPY")
            self.assertEqual(
                reloaded.footer_message,
                "Simpan nota ini sebagai bukti transaksi.",
            )

    def test_test_print_updates_preview_and_creates_simulator_files(self) -> None:
        """Memastikan aksi Test Cetak mengisi kotak pratinjau dan membuat file simulator."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            store = PrinterConfigStore(config_path=tmp_path / "printer.json")
            service = ReceiptPrinterService(
                config=PrinterConfig(mode="simulator", paper_width_mm=58),
                config_store=store,
                simulator_backend=SimulatorFilePrinterBackend(
                    output_dir=tmp_path / "previews"
                ),
            )
            async_printer = AsyncReceiptPrinter(service=service)
            detector = PrinterDetector(
                enum_printers_fn=self._build_mock_printers,
                default_printer_fn=lambda: "",
            )

            page = PengaturanAplikasiPage()
            helper = PengaturanAplikasiHelper(
                page=page,
                config_store=store,
                detector=detector,
                async_printer=async_printer,
                enable_notifications=False,
            )

            captured: list[PrintJobResult] = []
            loop = QEventLoop()

            def _on_finished(res: PrintJobResult) -> None:
                captured.append(res)
                loop.quit()

            helper.test_print_finished.connect(_on_finished)
            QTimer.singleShot(3000, loop.quit)

            page.test_print_requested.emit(page.get_config())
            loop.exec()

            self.assertEqual(len(captured), 1)
            self.assertTrue(captured[0].success)
            self.assertIn("TEST CETAK PRINTER", captured[0].preview_text)
            assert captured[0].preview_file_path is not None
            self.assertTrue(captured[0].preview_file_path.exists())


if __name__ == "__main__":
    unittest.main()