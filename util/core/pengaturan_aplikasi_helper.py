"""Modul helper yang menghubungkan PengaturanAplikasiPage dengan layanan printer POS."""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

from core.system.printer import (
    AsyncReceiptPrinter,
    PrinterConfig,
    PrinterConfigStore,
    PrinterDetector,
    PrintJobResult,
    ReceiptPrinterService,
)
from core.system.system_config import SystemConfig, SystemConfigStore
from ui.pengaturan_aplikasi import PengaturanAplikasiPage
from util.helper.toast_helper import show_toast as display_toast

logger = logging.getLogger(__name__)


class PengaturanAplikasiHelper(QObject):
    """Orkestrator yang mengikat UI PengaturanAplikasiPage ke konfigurasi dan layanan cetak.

    Signals:
        config_saved: Dipancarkan membawa PrinterConfig yang baru berhasil disimpan.
        test_print_finished: Dipancarkan membawa PrintJobResult setelah uji cetak selesai.
    """

    config_saved = Signal(object)
    system_config_saved = Signal(object)
    test_print_finished = Signal(object)

    def __init__(
        self,
        page: PengaturanAplikasiPage,
        config_store: PrinterConfigStore | None = None,
        detector: PrinterDetector | None = None,
        async_printer: AsyncReceiptPrinter | None = None,
        enable_notifications: bool = True,
        parent: QObject | None = None,
        system_config_store: SystemConfigStore | None = None,
    ) -> None:
        """Menginisialisasi helper pengaturan aplikasi dan memuat konfigurasi awal.

        Args:
            page: Instance PengaturanAplikasiPage yang akan dihubungkan.
            config_store: Penyimpan konfigurasi printer JSON opsional.
            detector: Detektor printer opsional untuk injeksi pengujian.
            async_printer: Orkestrator cetak asinkron opsional.
            enable_notifications: Aktifkan notifikasi toast saat simpan dan test cetak.
            parent: Objek QObject induk opsional.
            system_config_store: Penyimpan konfigurasi sistem JSON opsional.
        """
        super().__init__(parent or page)
        self.page: PengaturanAplikasiPage = page
        self.config_store: PrinterConfigStore = (
            config_store if config_store is not None else PrinterConfigStore()
        )
        self.system_config_store: SystemConfigStore = (
            system_config_store
            if system_config_store is not None
            else SystemConfigStore()
        )
        self.enable_notifications: bool = enable_notifications

        initial_config = self.config_store.load()
        self.detector: PrinterDetector = (
            detector
            if detector is not None
            else PrinterDetector(
                extra_thermal_keywords=initial_config.extra_thermal_keywords
            )
        )
        if async_printer is not None:
            self.async_printer: AsyncReceiptPrinter = async_printer
        else:
            service = ReceiptPrinterService(
                config=initial_config,
                config_store=self.config_store,
            )
            self.async_printer = AsyncReceiptPrinter(service=service, parent=self)

        setattr(self.page, "_pengaturan_aplikasi_helper", self)
        self._connect_signals()
        self.reload_state()

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal halaman UI dan sinyal hasil cetak asinkron."""
        self.page.refresh_printers_requested.connect(self.refresh_printers)
        self.page.save_config_requested.connect(self._handle_save_config)
        self.page.save_system_config_requested.connect(self._handle_save_system_config)
        self.page.test_print_requested.connect(self._handle_test_print)
        self.page.page_entered.connect(self.reload_state)

        self.async_printer.print_succeeded.connect(self._handle_test_print_succeeded)
        self.async_printer.print_failed.connect(self._handle_test_print_failed)

    def reload_state(self) -> None:
        """Memuat ulang konfigurasi tersimpan dan daftar printer terdeteksi ke antarmuka."""
        config = self.config_store.load()
        system_config = self.system_config_store.load()
        printers = self.detector.get_all_printers(include_virtual=False)
        self.page.set_printers(printers, selected_name=config.printer_name)
        self.page.set_config(config)
        self.page.set_system_config(system_config)

    def refresh_printers(self) -> None:
        """Memindai ulang printer fisik yang terpasang di sistem dan memperbarui dropdown."""
        printers = self.detector.get_all_printers(include_virtual=False)
        current_cfg = self.page.get_config()
        self.page.set_printers(printers, selected_name=current_cfg.printer_name)

        thermal_count = sum(1 for item in printers if item.is_thermal)
        self._notify(
            title="Pemindaian Printer",
            message=(
                f"Ditemukan {len(printers)} printer fisik ({thermal_count} thermal)."
            ),
            is_success=True,
        )

    def _handle_save_config(self, config_obj: object) -> None:
        """Menyimpan konfigurasi printer baru ke file JSON dan menyegarkan layanan cetak.

        Args:
            config_obj: Objek PrinterConfig yang dikirim oleh sinyal halaman.
        """
        if not isinstance(config_obj, PrinterConfig):
            return

        try:
            self.config_store.save(config_obj)
            self.async_printer.service.reload_config()
            self.config_saved.emit(config_obj)
            self._notify(
                title="Pengaturan Disimpan",
                message="Konfigurasi printer dan nota berhasil diperbarui.",
                is_success=True,
            )
        except Exception as exc:
            logger.exception("Gagal menyimpan konfigurasi printer")
            self._notify(
                title="Gagal Menyimpan",
                message=f"Konfigurasi printer gagal disimpan: {exc}",
                is_success=False,
            )

    def _handle_save_system_config(self, config_obj: object) -> None:
        """Menyimpan konfigurasi sistem baru ke file JSON.

        Args:
            config_obj: Objek SystemConfig yang dikirim oleh sinyal halaman.
        """
        if not isinstance(config_obj, SystemConfig):
            return

        try:
            self.system_config_store.save(config_obj)
            self.system_config_saved.emit(config_obj)
            status_text = (
                "diaktifkan"
                if config_obj.auto_backup_restore_on_update
                else "dinonaktifkan"
            )
            self._notify(
                title="Pengaturan Sistem Disimpan",
                message=f"Auto Backup & Restore saat update telah {status_text}.",
                is_success=True,
            )
        except Exception as exc:
            logger.exception("Gagal menyimpan konfigurasi sistem")
            self._notify(
                title="Gagal Menyimpan",
                message=f"Konfigurasi sistem gagal disimpan: {exc}",
                is_success=False,
            )

    def _handle_test_print(self, config_obj: object) -> None:
        """Menjalankan uji cetak nota secara asinkron menggunakan konfigurasi form aktif.

        Args:
            config_obj: Objek PrinterConfig dari formulir halaman.
        """
        if not isinstance(config_obj, PrinterConfig):
            return

        self.page.set_test_print_busy(True)
        self.async_printer.print_test_page_async(config_override=config_obj)

    def _handle_test_print_succeeded(self, result_obj: object) -> None:
        """Menampilkan hasil pratinjau struk dan notifikasi sukses setelah uji cetak selesai.

        Args:
            result_obj: Objek PrintJobResult dari worker cetak asinkron.
        """
        self.page.set_test_print_busy(False)
        if not isinstance(result_obj, PrintJobResult):
            return

        if result_obj.preview_text:
            self.page.set_preview_text(result_obj.preview_text)

        self.test_print_finished.emit(result_obj)
        self._notify(
            title="Test Cetak Berhasil",
            message=result_obj.message,
            is_success=True,
        )

    def _handle_test_print_failed(self, result_obj: object) -> None:
        """Menampilkan pesan kegagalan apabila uji cetak tidak berhasil diproses.

        Args:
            result_obj: Objek PrintJobResult berisi keterangan kesalahan.
        """
        self.page.set_test_print_busy(False)
        if not isinstance(result_obj, PrintJobResult):
            return

        if result_obj.preview_text:
            self.page.set_preview_text(result_obj.preview_text)

        self.test_print_finished.emit(result_obj)
        self._notify(
            title="Test Cetak Gagal",
            message=result_obj.message,
            is_success=False,
        )

    def _notify(self, title: str, message: str, is_success: bool) -> None:
        """Menampilkan notifikasi toast pada jendela induk jika notifikasi aktif.

        Args:
            title: Judul notifikasi.
            message: Pesan isi notifikasi.
            is_success: True untuk status sukses, False untuk status gagal.
        """
        if not self.enable_notifications:
            return

        target_parent: QWidget = self.page.window() or self.page
        display_toast(
            parent=target_parent,
            title=title,
            message=message,
            is_success=is_success,
            duration_ms=3500,
            border_radius=6,
        )


def create_connected_pengaturan_aplikasi_page(
    config_store: PrinterConfigStore | None = None,
    detector: PrinterDetector | None = None,
    async_printer: AsyncReceiptPrinter | None = None,
    parent: QWidget | None = None,
    enable_notifications: bool = True,
    system_config_store: SystemConfigStore | None = None,
) -> PengaturanAplikasiPage:
    """Membuat instance PengaturanAplikasiPage yang langsung terhubung dengan helpernya.

    Args:
        config_store: Penyimpan konfigurasi printer opsional.
        detector: Detektor printer opsional.
        async_printer: Worker cetak asinkron opsional.
        parent: Widget induk opsional.
        enable_notifications: Aktifkan notifikasi toast.
        system_config_store: Penyimpan konfigurasi sistem opsional.

    Returns:
        Instance PengaturanAplikasiPage siap pakai di dalam MainShell.
    """
    page = PengaturanAplikasiPage(parent=parent)
    PengaturanAplikasiHelper(
        page=page,
        config_store=config_store,
        detector=detector,
        async_printer=async_printer,
        enable_notifications=enable_notifications,
        system_config_store=system_config_store,
    )
    return page