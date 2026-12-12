"""Modul engine pencetakan nota thermal raw Windows (win32print) dan simulator file."""

from __future__ import annotations

import importlib
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from config import get_data_path
from core.system.printer.config_store import PrinterConfigStore
from core.system.printer.models import PrinterConfig, PrinterMode, ReceiptData
from core.system.printer.receipt_formatter import FormattedReceipt, ReceiptFormatter

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PrintJobResult:
    """Menyimpan hasil akhir dari satu eksekusi pencetakan nota.

    Attributes:
        success: Bernilai True jika seluruh salinan berhasil diproses tanpa error.
        message: Pesan status ringkas untuk ditampilkan pada toast atau log.
        mode: Mode eksekusi cetak yang digunakan ('win32' atau 'simulator').
        printer_name: Nama printer target yang digunakan saat eksekusi.
        copies_printed: Jumlah salinan yang berhasil dicetak.
        invoice_number: Nomor faktur transaksi atau label 'TEST-PRINT'.
        preview_text: Teks preview visual nota berbingkai.
        preview_file_path: Lokasi file .txt hasil simulator jika mode adalah 'simulator'.
        raw_file_path: Lokasi file .bin raw ESC/POS hasil simulator jika mode adalah 'simulator'.
    """

    success: bool
    message: str
    mode: PrinterMode
    printer_name: str
    copies_printed: int
    invoice_number: str
    preview_text: str = ""
    preview_file_path: Path | None = None
    raw_file_path: Path | None = None


def _load_win32print() -> Any | None:
    """Memuat modul win32print secara dinamis apabila pywin32 terpasang.

    Returns:
        Objek modul win32print jika tersedia, atau None jika belum terinstal.
    """
    try:
        return importlib.import_module("win32print")
    except ImportError:
        return None


def _sanitize_filename_token(raw_text: str) -> str:
    """Membersihkan teks agar aman dijadikan bagian nama file pada Windows.

    Args:
        raw_text: String sumber seperti nomor invoice.

    Returns:
        String aman yang hanya berisi huruf, angka, tanda hubung, dan garis bawah.
    """
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", raw_text.strip())
    return cleaned.strip("_") or "RECEIPT"


class Win32RawPrinterBackend:
    """Mengirim payload byte mentah ESC/POS ke Windows Print Spooler."""

    def __init__(self, win32print_module: Any | None = None) -> None:
        """Menginisialisasi backend win32print dengan dukungan injeksi modul untuk pengujian.

        Args:
            win32print_module: Modul win32print tiruan (mock) opsional untuk unit test.
        """
        self._injected_module: Any | None = win32print_module

    def _resolve_module(self) -> Any:
        """Memastikan modul win32print tersedia sebelum membuka antrean cetak.

        Returns:
            Objek modul win32print yang siap digunakan.

        Raises:
            RuntimeError: Jika paket pywin32 belum terpasang di lingkungan Python.
        """
        module = (
            self._injected_module
            if self._injected_module is not None
            else _load_win32print()
        )
        if module is None:
            raise RuntimeError(
                "Library pywin32 (win32print) belum terpasang. "
                "Jalankan 'pip install pywin32' untuk mencetak ke printer fisik Windows."
            )
        return module

    def send_raw_bytes(
        self,
        printer_name: str,
        raw_bytes: bytes,
        document_name: str,
    ) -> None:
        """Mengirim satu pekerjaan cetak raw bytes ke printer Windows target.

        Args:
            printer_name: Nama printer persis seperti terdaftar di Windows.
            raw_bytes: Payload biner ESC/POS yang akan dikirim ke spooler.
            document_name: Judul dokumen yang tampil pada antrean print spooler Windows.

        Raises:
            ValueError: Jika nama printer kosong.
            RuntimeError: Jika pywin32 tidak tersedia atau spooler gagal memproses.
        """
        cleaned_printer = printer_name.strip()
        if not cleaned_printer:
            raise ValueError(
                "Nama printer belum dipilih. Atur printer thermal terlebih dahulu."
            )

        win32print = self._resolve_module()
        handle = win32print.OpenPrinter(cleaned_printer)
        doc_started = False
        page_started = False

        try:
            win32print.StartDocPrinter(handle, 1, (document_name, None, "RAW"))
            doc_started = True
            win32print.StartPagePrinter(handle)
            page_started = True
            win32print.WritePrinter(handle, raw_bytes)
        finally:
            if page_started:
                try:
                    win32print.EndPagePrinter(handle)
                except Exception:
                    logger.debug(
                        "Gagal memanggil EndPagePrinter pada %s", cleaned_printer
                    )
            if doc_started:
                try:
                    win32print.EndDocPrinter(handle)
                except Exception:
                    logger.debug(
                        "Gagal memanggil EndDocPrinter pada %s", cleaned_printer
                    )
            try:
                win32print.ClosePrinter(handle)
            except Exception:
                logger.debug("Gagal menutup handle printer %s", cleaned_printer)


class SimulatorFilePrinterBackend:
    """Menyimpan simulasi hasil cetak nota ke file teks preview dan biner ESC/POS."""

    DEFAULT_RELATIVE_DIR: str = "logs/receipt_previews"

    def __init__(self, output_dir: str | Path | None = None) -> None:
        """Menginisialisasi backend simulator dengan direktori penyimpanan output.

        Args:
            output_dir: Direktori tujuan penyimpanan file .txt dan .bin. Jika None,
                menggunakan folder logs/receipt_previews di bawah APP_DATA_DIR.
        """
        if output_dir is not None:
            self.output_dir: Path = Path(output_dir).resolve()
        else:
            self.output_dir = get_data_path(self.DEFAULT_RELATIVE_DIR)

    def write_simulation(
        self,
        formatted: FormattedReceipt,
        invoice_number: str,
        copies: int = 1,
    ) -> tuple[Path, Path]:
        """Menulis file preview .txt dan file raw ESC/POS .bin ke disk.

        Args:
            formatted: Objek FormattedReceipt hasil pemformatan nota.
            invoice_number: Nomor faktur atau penanda dokumen untuk nama file.
            copies: Jumlah salinan yang diminta pada konfigurasi printer.

        Returns:
            Tuple berisi (preview_file_path, raw_file_path).
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_token = _sanitize_filename_token(invoice_number)
        base_name = f"{timestamp}_{safe_token}"

        preview_path = self.output_dir / f"{base_name}.txt"
        raw_path = self.output_dir / f"{base_name}.bin"

        blocks = [
            f"[Salinan {copy_idx}/{copies}]\n{formatted.preview_box}"
            for copy_idx in range(1, max(1, copies) + 1)
        ]
        preview_content = "\n\n".join(blocks) + "\n"
        preview_path.write_text(preview_content, encoding="utf-8")

        raw_payload = formatted.escpos_bytes * max(1, copies)
        raw_path.write_bytes(raw_payload)

        return preview_path, raw_path


class ReceiptPrinterService:
    """Layanan utama pencetakan nota yang menggabungkan formatter, konfigurasi, dan backend."""

    def __init__(
        self,
        config: PrinterConfig | None = None,
        config_store: PrinterConfigStore | None = None,
        win32_backend: Win32RawPrinterBackend | None = None,
        simulator_backend: SimulatorFilePrinterBackend | None = None,
    ) -> None:
        """Menginisialisasi layanan cetak nota POS.

        Args:
            config: Objek PrinterConfig eksplisit. Jika None, dimuat dari config_store.
            config_store: Penyimpan konfigurasi JSON. Default membuat PrinterConfigStore baru.
            win32_backend: Backend cetak Windows opsional untuk injeksi dependensi.
            simulator_backend: Backend simulator file opsional untuk pengujian.
        """
        self.config_store: PrinterConfigStore = (
            config_store if config_store is not None else PrinterConfigStore()
        )
        self._config: PrinterConfig = (
            config if config is not None else self.config_store.load()
        )
        self.win32_backend: Win32RawPrinterBackend = (
            win32_backend if win32_backend is not None else Win32RawPrinterBackend()
        )
        self.simulator_backend: SimulatorFilePrinterBackend = (
            simulator_backend
            if simulator_backend is not None
            else SimulatorFilePrinterBackend()
        )

    @property
    def config(self) -> PrinterConfig:
        """Mengembalikan konfigurasi printer yang sedang aktif.

        Returns:
            Instance PrinterConfig aktif saat ini.
        """
        return self._config

    def reload_config(self) -> PrinterConfig:
        """Memuat ulang konfigurasi printer terbaru dari file JSON.

        Returns:
            Instance PrinterConfig terbaru hasil pembacaan dari disk.
        """
        self._config = self.config_store.load()
        return self._config

    def print_receipt(
        self,
        receipt: ReceiptData,
        config_override: PrinterConfig | None = None,
    ) -> PrintJobResult:
        """Memformat dan mencetak nota transaksi sesuai mode konfigurasi aktif.

        Args:
            receipt: Objek ReceiptData berisi rincian transaksi penjualan.
            config_override: Konfigurasi sementara opsional tanpa mengubah konfigurasi tersimpan.

        Returns:
            Objek PrintJobResult yang merangkum status keberhasilan atau pesan kesalahan.
        """
        active_config = config_override if config_override is not None else self._config
        formatter = ReceiptFormatter(active_config)
        formatted = formatter.build_receipt(receipt)
        return self._dispatch(
            formatted=formatted,
            document_name=f"Nota {receipt.invoice_number}",
            invoice_number=receipt.invoice_number,
            active_config=active_config,
        )

    def print_test_page(
        self,
        config_override: PrinterConfig | None = None,
    ) -> PrintJobResult:
        """Memformat dan mencetak halaman uji printer untuk memverifikasi koneksi dan kertas.

        Args:
            config_override: Konfigurasi sementara opsional untuk uji coba sebelum disimpan.

        Returns:
            Objek PrintJobResult hasil eksekusi uji cetak.
        """
        active_config = config_override if config_override is not None else self._config
        formatter = ReceiptFormatter(active_config)
        formatted = formatter.build_test_receipt()
        return self._dispatch(
            formatted=formatted,
            document_name="Test Cetak Printer POS",
            invoice_number="TEST-PRINT",
            active_config=active_config,
        )

    def _dispatch(
        self,
        formatted: FormattedReceipt,
        document_name: str,
        invoice_number: str,
        active_config: PrinterConfig,
    ) -> PrintJobResult:
        """Meneruskan payload nota ke backend simulator atau backend win32print.

        Args:
            formatted: Objek FormattedReceipt siap cetak.
            document_name: Nama dokumen untuk Windows Print Spooler.
            invoice_number: Nomor faktur atau penanda dokumen.
            active_config: Konfigurasi printer yang berlaku pada pekerjaan cetak ini.

        Returns:
            Objek PrintJobResult berisi hasil eksekusi lengkap.
        """
        copies = max(1, int(active_config.copies))
        target_name = active_config.printer_name.strip()

        if active_config.mode == "simulator":
            try:
                preview_path, raw_path = self.simulator_backend.write_simulation(
                    formatted=formatted,
                    invoice_number=invoice_number,
                    copies=copies,
                )
                logger.info(
                    "Simulasi cetak nota %s berhasil disimpan ke %s",
                    invoice_number,
                    preview_path,
                )
                return PrintJobResult(
                    success=True,
                    message=f"Simulasi nota {invoice_number} tersimpan ({preview_path.name}).",
                    mode="simulator",
                    printer_name=target_name or "Simulator File",
                    copies_printed=copies,
                    invoice_number=invoice_number,
                    preview_text=formatted.preview_box,
                    preview_file_path=preview_path,
                    raw_file_path=raw_path,
                )
            except Exception as exc:
                logger.exception("Gagal menulis file simulasi nota %s", invoice_number)
                return PrintJobResult(
                    success=False,
                    message=f"Gagal membuat file simulasi nota: {exc}",
                    mode="simulator",
                    printer_name=target_name or "Simulator File",
                    copies_printed=0,
                    invoice_number=invoice_number,
                    preview_text=formatted.preview_box,
                )

        if not target_name:
            return PrintJobResult(
                success=False,
                message="Printer thermal belum dipilih pada pengaturan.",
                mode="win32",
                printer_name="",
                copies_printed=0,
                invoice_number=invoice_number,
                preview_text=formatted.preview_box,
            )

        printed_count = 0
        try:
            for copy_idx in range(1, copies + 1):
                doc_label = (
                    f"{document_name} ({copy_idx}/{copies})"
                    if copies > 1
                    else document_name
                )
                self.win32_backend.send_raw_bytes(
                    printer_name=target_name,
                    raw_bytes=formatted.escpos_bytes,
                    document_name=doc_label,
                )
                printed_count += 1

            logger.info(
                "Nota %s berhasil dikirim ke printer '%s' (%d salinan).",
                invoice_number,
                target_name,
                printed_count,
            )
            return PrintJobResult(
                success=True,
                message=f"Nota {invoice_number} berhasil dicetak ke {target_name}.",
                mode="win32",
                printer_name=target_name,
                copies_printed=printed_count,
                invoice_number=invoice_number,
                preview_text=formatted.preview_box,
            )
        except Exception as exc:
            logger.warning(
                "Gagal mencetak nota %s ke printer '%s': %s",
                invoice_number,
                target_name,
                exc,
            )
            return PrintJobResult(
                success=False,
                message=f"Gagal mencetak ke '{target_name}': {exc}",
                mode="win32",
                printer_name=target_name,
                copies_printed=printed_count,
                invoice_number=invoice_number,
                preview_text=formatted.preview_box,
            )
