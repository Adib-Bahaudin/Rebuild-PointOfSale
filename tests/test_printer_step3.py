"""Unit test untuk Step 3: engine cetak raw win32print, simulator file, dan worker PySide6."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer

from core.system.printer import (
    AsyncReceiptPrinter,
    PrinterConfig,
    PrintJobResult,
    ReceiptData,
    ReceiptItem,
    ReceiptPrinterService,
    SimulatorFilePrinterBackend,
    Win32RawPrinterBackend,
)
from core.system.printer.receipt_formatter import ESC_INIT


class _FakeWin32Print:
    """Modul tiruan win32print untuk memverifikasi urutan panggilan spooler tanpa hardware."""

    def __init__(self, fail_on_write: bool = False) -> None:
        """Menginisialisasi pencatat panggilan API win32print.

        Args:
            fail_on_write: Jika True, WritePrinter akan memicu RuntimeError untuk uji gagal.
        """
        self.fail_on_write: bool = fail_on_write
        self.calls: list[tuple[str, Any]] = []
        self.written_payloads: list[bytes] = []

    def OpenPrinter(self, printer_name: str) -> str:
        """Mencatat pemanggilan OpenPrinter dan mengembalikan handle tiruan.

        Args:
            printer_name: Nama printer target.

        Returns:
            String handle tiruan.
        """
        self.calls.append(("OpenPrinter", printer_name))
        return f"HANDLE<{printer_name}>"

    def StartDocPrinter(
        self,
        handle: str,
        level: int,
        doc_info: tuple[str, Any, str],
    ) -> int:
        """Mencatat pemanggilan StartDocPrinter.

        Args:
            handle: Handle printer tiruan.
            level: Level struktur dokumen Windows (1).
            doc_info: Tuple (nama_dokumen, output_file, data_type).

        Returns:
            Nomor job tiruan.
        """
        self.calls.append(("StartDocPrinter", (handle, level, doc_info)))
        return 1

    def StartPagePrinter(self, handle: str) -> None:
        """Mencatat pemanggilan StartPagePrinter.

        Args:
            handle: Handle printer tiruan.
        """
        self.calls.append(("StartPagePrinter", handle))

    def WritePrinter(self, handle: str, data: bytes) -> int:
        """Mencatat byte payload yang ditulis atau memicu error jika dikonfigurasi gagal.

        Args:
            handle: Handle printer tiruan.
            data: Byte ESC/POS yang dikirim.

        Returns:
            Jumlah byte yang ditulis.

        Raises:
            RuntimeError: Jika fail_on_write bernilai True.
        """
        self.calls.append(("WritePrinter", len(data)))
        if self.fail_on_write:
            raise RuntimeError("Printer offline atau kertas habis")
        self.written_payloads.append(data)
        return len(data)

    def EndPagePrinter(self, handle: str) -> None:
        """Mencatat pemanggilan EndPagePrinter.

        Args:
            handle: Handle printer tiruan.
        """
        self.calls.append(("EndPagePrinter", handle))

    def EndDocPrinter(self, handle: str) -> None:
        """Mencatat pemanggilan EndDocPrinter.

        Args:
            handle: Handle printer tiruan.
        """
        self.calls.append(("EndDocPrinter", handle))

    def ClosePrinter(self, handle: str) -> None:
        """Mencatat pemanggilan ClosePrinter.

        Args:
            handle: Handle printer tiruan.
        """
        self.calls.append(("ClosePrinter", handle))


class TestPrinterStep3(unittest.TestCase):
    """Menguji seluruh layanan cetak sinkron dan asinkron tanpa printer fisik."""

    @classmethod
    def setUpClass(cls) -> None:
        """Memastikan QCoreApplication tersedia untuk pengujian sinyal QThreadPool."""
        cls._app = QCoreApplication.instance() or QCoreApplication([])

    def _sample_receipt(self) -> ReceiptData:
        """Membuat satu sampel objek ReceiptData untuk keperluan pengujian.

        Returns:
            Objek ReceiptData transaksi lunas.
        """
        return ReceiptData(
            invoice_number="INV-20261202-0009",
            sale_date="2026-12-02 09:20:00",
            customer_name="Umum",
            cashier_name="Adib",
            payment_method="Tunai",
            payment_status="PAID",
            subtotal=15000,
            discount=0,
            rounding=0,
            tip=0,
            total=15000,
            amount_paid=20000,
            change_amount=5000,
            remaining_amount=0,
            due_date=None,
            items=(
                ReceiptItem(
                    sku="PRN-01",
                    name="Print Warna A4",
                    item_type="Jasa",
                    qty=10,
                    unit_price=1500,
                    subtotal=15000,
                ),
            ),
        )

    def test_simulator_mode_writes_txt_and_bin_files(self) -> None:
        """Memastikan mode simulator membuat file preview .txt dan raw .bin dengan isi akurat."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = PrinterConfig(mode="simulator", paper_width_mm=58, copies=2)
            service = ReceiptPrinterService(
                config=config,
                simulator_backend=SimulatorFilePrinterBackend(output_dir=tmp_dir),
            )

            result = service.print_receipt(self._sample_receipt())

            self.assertTrue(result.success)
            self.assertEqual(result.mode, "simulator")
            self.assertEqual(result.copies_printed, 2)
            self.assertIsNotNone(result.preview_file_path)
            self.assertIsNotNone(result.raw_file_path)

            assert result.preview_file_path is not None
            assert result.raw_file_path is not None
            self.assertTrue(result.preview_file_path.exists())
            self.assertTrue(result.raw_file_path.exists())

            txt_content = result.preview_file_path.read_text(encoding="utf-8")
            self.assertIn("[Salinan 1/2]", txt_content)
            self.assertIn("[Salinan 2/2]", txt_content)
            self.assertIn("INV-20261202-0009", txt_content)

            bin_content = result.raw_file_path.read_bytes()
            self.assertTrue(bin_content.startswith(ESC_INIT))
            self.assertGreater(len(bin_content), 50)

    def test_win32_mode_sends_raw_bytes_in_correct_order(self) -> None:
        """Memastikan mode win32 mengirim raw ESC/POS sesuai urutan siklus spooler Windows."""
        fake_win32 = _FakeWin32Print()
        config = PrinterConfig(
            printer_name="POS-58",
            mode="win32",
            paper_width_mm=58,
            copies=2,
        )
        service = ReceiptPrinterService(
            config=config,
            win32_backend=Win32RawPrinterBackend(win32print_module=fake_win32),
        )

        result = service.print_receipt(self._sample_receipt())

        self.assertTrue(result.success)
        self.assertEqual(result.mode, "win32")
        self.assertEqual(result.copies_printed, 2)
        self.assertEqual(len(fake_win32.written_payloads), 2)

        call_names = [entry[0] for entry in fake_win32.calls]
        expected_cycle = [
            "OpenPrinter",
            "StartDocPrinter",
            "StartPagePrinter",
            "WritePrinter",
            "EndPagePrinter",
            "EndDocPrinter",
            "ClosePrinter",
        ]
        self.assertEqual(call_names, expected_cycle * 2)

        first_doc_call = fake_win32.calls[1][1]
        self.assertEqual(first_doc_call[2][2], "RAW")

    def test_win32_mode_handles_empty_printer_and_spooler_error(self) -> None:
        """Memastikan error nama printer kosong dan kegagalan spooler ditutup aman tanpa crash."""
        fake_win32 = _FakeWin32Print(fail_on_write=True)
        backend = Win32RawPrinterBackend(win32print_module=fake_win32)

        empty_service = ReceiptPrinterService(
            config=PrinterConfig(printer_name="", mode="win32"),
            win32_backend=backend,
        )
        empty_res = empty_service.print_test_page()
        self.assertFalse(empty_res.success)
        self.assertIn("belum dipilih", empty_res.message.lower())

        failing_service = ReceiptPrinterService(
            config=PrinterConfig(printer_name="POS-58", mode="win32"),
            win32_backend=backend,
        )
        fail_res = failing_service.print_test_page()
        self.assertFalse(fail_res.success)
        self.assertIn("Printer offline", fail_res.message)

        call_names = [entry[0] for entry in fake_win32.calls]
        self.assertIn("EndPagePrinter", call_names)
        self.assertIn("EndDocPrinter", call_names)
        self.assertEqual(call_names[-1], "ClosePrinter")

    def test_async_worker_emits_succeeded_signal(self) -> None:
        """Memastikan AsyncReceiptPrinter menjalankan cetak di QThreadPool dan memancarkan sinyal."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = PrinterConfig(mode="simulator", paper_width_mm=58, copies=1)
            service = ReceiptPrinterService(
                config=config,
                simulator_backend=SimulatorFilePrinterBackend(output_dir=tmp_dir),
            )
            async_printer = AsyncReceiptPrinter(service=service)

            captured: list[PrintJobResult] = []
            loop = QEventLoop()

            def _on_succeeded(res: PrintJobResult) -> None:
                captured.append(res)
                loop.quit()

            async_printer.print_succeeded.connect(_on_succeeded)
            QTimer.singleShot(3000, loop.quit)

            async_printer.print_receipt_async(
                receipt=self._sample_receipt(),
                reload_config=False,
            )
            loop.exec()

            self.assertEqual(len(captured), 1)
            self.assertTrue(captured[0].success)
            self.assertEqual(captured[0].invoice_number, "INV-20261202-0009")
            assert captured[0].preview_file_path is not None
            self.assertTrue(captured[0].preview_file_path.exists())


if __name__ == "__main__":
    unittest.main()