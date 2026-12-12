"""Modul background worker PySide6 untuk pencetakan nota secara asinkron."""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from core.system.printer.models import PrinterConfig, ReceiptData
from core.system.printer.printer_service import PrintJobResult, ReceiptPrinterService

logger = logging.getLogger(__name__)


class _PrintWorkerSignals(QObject):
    """Menyediakan sinyal Qt untuk meneruskan hasil eksekusi dari thread worker.

    Signals:
        finished: Dipancarkan membawa objek PrintJobResult setelah pekerjaan cetak selesai.
    """

    finished = Signal(object)


class _ReceiptPrintRunnable(QRunnable):
    """Menjalankan fungsi pencetakan nota pada thread latar belakang QThreadPool."""

    def __init__(
        self,
        task_fn: Callable[[], PrintJobResult],
        signals: _PrintWorkerSignals,
    ) -> None:
        """Menginisialisasi tugas cetak asinkron.

        Args:
            task_fn: Fungsi tanpa argumen yang mengembalikan PrintJobResult.
            signals: Objek sinyal Qt untuk mengirim hasil kembali ke main thread.
        """
        super().__init__()
        self._task_fn: Callable[[], PrintJobResult] = task_fn
        self.signals: _PrintWorkerSignals = signals

    def run(self) -> None:
        """Mengeksekusi pekerjaan cetak di thread worker dan memancarkan hasilnya."""
        try:
            result = self._task_fn()
        except Exception as exc:
            logger.exception("Kesalahan tak terduga pada worker pencetakan nota")
            result = PrintJobResult(
                success=False,
                message=f"Kesalahan internal worker cetak: {exc}",
                mode="simulator",
                printer_name="",
                copies_printed=0,
                invoice_number="UNKNOWN",
            )
        self.signals.finished.emit(result)


class AsyncReceiptPrinter(QObject):
    """Orkestrator cetak nota asinkron agar antarmuka PySide6 tetap responsif.

    Signals:
        print_succeeded: Dipancarkan membawa PrintJobResult ketika pencetakan berhasil.
        print_failed: Dipancarkan membawa PrintJobResult ketika pencetakan gagal.
    """

    print_succeeded = Signal(object)
    print_failed = Signal(object)

    def __init__(
        self,
        service: ReceiptPrinterService | None = None,
        thread_pool: QThreadPool | None = None,
        parent: QObject | None = None,
    ) -> None:
        """Menginisialisasi orkestrator cetak asinkron.

        Args:
            service: Instance ReceiptPrinterService. Jika None, membuat instance default.
            thread_pool: Instance QThreadPool target. Default memakai globalInstance.
            parent: Objek QObject induk opsional.
        """
        super().__init__(parent)
        self.service: ReceiptPrinterService = (
            service if service is not None else ReceiptPrinterService()
        )
        resolved_pool = thread_pool or QThreadPool.globalInstance()
        self._thread_pool: QThreadPool = (
            resolved_pool if resolved_pool is not None else QThreadPool(self)
        )
        self._active_signals: set[_PrintWorkerSignals] = set()

    def _enqueue_task(self, task_fn: Callable[[], PrintJobResult]) -> None:
        """Mendaftarkan tugas cetak ke QThreadPool dengan pengelolaan siklus hidup sinyal.

        Args:
            task_fn: Fungsi pencetakan yang akan dieksekusi di latar belakang.
        """
        signals = _PrintWorkerSignals()
        self._active_signals.add(signals)

        def _handle_finished(result: PrintJobResult) -> None:
            self._active_signals.discard(signals)
            signals.deleteLater()
            if result.success:
                self.print_succeeded.emit(result)
            else:
                self.print_failed.emit(result)

        signals.finished.connect(_handle_finished)
        runnable = _ReceiptPrintRunnable(task_fn=task_fn, signals=signals)
        self._thread_pool.start(runnable)

    def print_receipt_async(
        self,
        receipt: ReceiptData,
        config_override: PrinterConfig | None = None,
        reload_config: bool = True,
    ) -> None:
        """Menjalankan pencetakan nota transaksi secara asinkron di latar belakang.

        Args:
            receipt: Objek ReceiptData hasil transaksi.
            config_override: Konfigurasi sementara opsional.
            reload_config: Jika True dan config_override None, memuat ulang konfigurasi
                terbaru dari disk sebelum mencetak.
        """

        def _task() -> PrintJobResult:
            if config_override is None and reload_config:
                self.service.reload_config()
            return self.service.print_receipt(
                receipt=receipt,
                config_override=config_override,
            )

        self._enqueue_task(_task)

    def print_test_page_async(
        self,
        config_override: PrinterConfig | None = None,
        reload_config: bool = False,
    ) -> None:
        """Menjalankan pencetakan halaman uji printer secara asinkron di latar belakang.

        Args:
            config_override: Konfigurasi sementara opsional untuk uji coba.
            reload_config: Jika True dan config_override None, memuat ulang konfigurasi
                terbaru dari disk sebelum uji cetak.
        """

        def _task() -> PrintJobResult:
            if config_override is None and reload_config:
                self.service.reload_config()
            return self.service.print_test_page(config_override=config_override)

        self._enqueue_task(_task)
