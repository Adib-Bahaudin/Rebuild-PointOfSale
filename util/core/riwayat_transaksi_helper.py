"""Modul helper untuk menghubungkan antarmuka RiwayatTransaksiPage dan backend transaksi.

Modul ini bertindak sebagai jembatan (bridge/binder) antara UI RiwayatTransaksiPage
(ui/riwayat_transaksi.py) dan backend pemrosesan query serta laporan transaksi
(core/riwayat_backend.py).
Fasilitas yang disediakan meliputi:
    - Pengikatan (binding) controller RiwayatBackend ke RiwayatTransaksiPage.
    - Dialog detail transaksi interaktif (TransactionDetailDialog) saat tombol 'Detail' diklik.
    - Penanganan tombol Sisipkan Transaksi beserta verifikasi peran dan otorisasi kunci akses.
    - Penanganan pencetakan struk dan notifikasi Toast terintegrasi.
    - Penanganan notifikasi ekspor Excel berhasil atau gagal.
    - Fungsi pabrik (factory functions) untuk inisialisasi instan dan pendaftaran di MainShell.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QLineEdit, QWidget

from config import DEFAULT_DB_PATH
from core.riwayat_backend import (
    DEFAULT_PAGE_SIZE,
    PaginatedTransactionsResult,
    RiwayatBackend,
    RiwayatExporter,
    RiwayatRepository,
    TransactionFullDetail,
)
from core.system.printer import (
    AsyncReceiptPrinter,
    PrintJobResult,
    ReceiptData,
)
from core.user_backend import UserBackendService
from ui.dialog.dialogdetailtransaksi import TransactionDetailDialog
from ui.dialog.dialogsisipkantransaksi import DialogSisipkanTransaksi
from ui.riwayat_transaksi import (
    FilterCriteria,
    RiwayatTransaksiPage,
    RiwayatTransaksiWindow,
)
from util.custominputdialog import CustomInputDialog
from util.custommessagebox import CustomMessageBox
from util.helper.formatrupiah import format_rupiah
from util.helper.toast_helper import show_toast as display_toast

logger = logging.getLogger(__name__)

PRIVILEGED_ROLES: frozenset[str] = frozenset({"SUPERUSER", "ADMIN"})


def is_privileged_role(user_role: str) -> bool:
    """Memeriksa apakah peran pengguna termasuk Super User atau Admin.

    Args:
        user_role: String peran pengguna yang sedang login.

    Returns:
        True jika peran bernilai SUPERUSER atau ADMIN, False jika lainnya.
    """
    normalized = user_role.strip().upper().replace(" ", "").replace("_", "")
    return normalized in PRIVILEGED_ROLES


class RiwayatTransaksiHelper(QObject):
    """Helper orkestrator yang mengikat RiwayatTransaksiPage dengan RiwayatBackend.

    Signals:
        data_loaded: Dipancarkan saat data halaman transaksi berhasil dimuat (PaginatedTransactionsResult).
        detail_loaded: Dipancarkan saat detail faktur berhasil diambil (TransactionFullDetail).
        print_data_ready: Dipancarkan saat data faktur siap dicetak (TransactionFullDetail).
        receipt_printed: Dipancarkan membawa PrintJobResult saat nota berhasil dicetak atau disimulasikan.
        receipt_print_failed: Dipancarkan membawa PrintJobResult saat pencetakan nota gagal.
        export_succeeded: Dipancarkan saat ekspor Excel berhasil membawa format dan path (str, str).
        transaction_inserted: Dipancarkan saat transaksi sisipan berhasil disimpan membawa TransactionResult.
        error_occurred: Dipancarkan saat terjadi kesalahan pada backend membawa judul dan pesan (str, str).
    """

    data_loaded = Signal(object)
    detail_loaded = Signal(object)
    print_data_ready = Signal(object)
    receipt_printed = Signal(object)
    receipt_print_failed = Signal(object)
    export_succeeded = Signal(str, str)
    transaction_inserted = Signal(object)
    error_occurred = Signal(str, str)

    def __init__(
        self,
        page: RiwayatTransaksiPage,
        db_path: str | Path | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        enable_notifications: bool = True,
        auto_show_detail_dialog: bool = True,
        cashier_name: str | None = None,
        user_role: str = "KASIR",
        parent: QObject | None = None,
        async_printer: AsyncReceiptPrinter | None = None,
    ) -> None:
        """Menginisialisasi helper dan menghubungkan halaman riwayat ke backend.

        Args:
            page: Instance antarmuka RiwayatTransaksiPage yang akan dihubungkan.
            db_path: Lokasi file database SQLite transaksi. Default DEFAULT_DB_PATH.
            page_size: Jumlah baris data per halaman tabel.
            enable_notifications: Aktifkan popup notifikasi toast otomatis.
            auto_show_detail_dialog: Tampilkan TransactionDetailDialog otomatis saat tombol Detail diklik.
            cashier_name: Nama kasir yang sedang login saat ini.
            user_role: Peran pengguna aktif (SUPERUSER, ADMIN, atau KASIR).
            parent: Objek QObject induk opsional.
            async_printer: Orkestrator cetak nota asinkron opsional untuk injeksi pengujian.
        """
        super().__init__(parent or page)
        self.page: RiwayatTransaksiPage = page
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.enable_notifications: bool = enable_notifications
        self.auto_show_detail_dialog: bool = auto_show_detail_dialog
        self.cashier_name: str = (cashier_name or "").strip() or "KASIR"
        self.user_role: str = user_role.strip().upper() or "KASIR"

        self.backend: RiwayatBackend = RiwayatBackend(
            page=self.page,
            db_path=self.db_path,
            page_size=page_size,
            show_dialogs=not enable_notifications,
        )

        self.repository: RiwayatRepository = self.backend._repository
        self.exporter: RiwayatExporter = self.backend._exporter
        self.user_service: UserBackendService = UserBackendService(db_path=self.db_path)
        self.async_printer: AsyncReceiptPrinter = (
            async_printer
            if async_printer is not None
            else AsyncReceiptPrinter(parent=self)
        )

        self._on_data_loaded_callbacks: list[
            Callable[[PaginatedTransactionsResult], None]
        ] = []
        self._on_detail_callbacks: list[Callable[[TransactionFullDetail], None]] = []
        self._on_print_callbacks: list[Callable[[TransactionFullDetail], None]] = []
        self._on_export_callbacks: list[Callable[[str, str], None]] = []

        self._attach_references()
        self._setup_connections()

        logger.info(
            "RiwayatTransaksiHelper berhasil diinisialisasi (DB: %s | Role: %s)",
            self.db_path,
            self.user_role,
        )

    def _attach_references(self) -> None:
        """Menyimpan referensi helper dan backend pada atribut instance page."""
        self.page._riwayat_helper = self
        self.page._riwayat_backend = self.backend

    def _setup_connections(self) -> None:
        """Menghubungkan sinyal-sinyal RiwayatBackend, halaman, dan printer asinkron ke handler."""
        self.backend.data_loaded.connect(self._handle_data_loaded)
        self.backend.detail_loaded.connect(self._handle_detail_loaded)
        self.backend.print_data_ready.connect(self._handle_print_data_ready)
        self.backend.export_succeeded.connect(self._handle_export_succeeded)
        self.backend.error_occurred.connect(self._handle_error_occurred)
        self.page.insert_transaction_requested.connect(
            self._handle_insert_transaction_requested
        )
        self.async_printer.print_succeeded.connect(self._handle_receipt_printed)
        self.async_printer.print_failed.connect(self._handle_receipt_print_failed)

    def _get_dialog_parent(self) -> QWidget:
        """Mengembalikan widget induk yang aman untuk menampilkan dialog modal.

        Returns:
            Widget jendela utama atau instance RiwayatTransaksiPage.
        """
        return self.page.window() or self.page

    def _authorize_insert_transaction(self) -> bool:
        """Memverifikasi hak akses pengguna sebelum membuka dialog Sisipkan Transaksi.

        Pengguna dengan peran SUPERUSER atau ADMIN langsung diberi izin.
        Pengguna dengan peran KASIR wajib memasukkan kunci akses milik akun
        SUPERUSER atau ADMIN yang aktif melalui CustomInputDialog.

        Returns:
            True jika pengguna berwenang atau kunci akses valid, False jika ditolak/batal.
        """
        if is_privileged_role(self.user_role):
            return True

        access_key, accepted = CustomInputDialog.getText(
            self._get_dialog_parent(),
            "Verifikasi Otorisasi",
            "Masukkan kunci akses Super User atau Admin untuk menyisipkan transaksi:",
            echo=QLineEdit.EchoMode.Password,
        )
        if not accepted:
            return False

        if not self.user_service.verify_admin_or_superuser_key(access_key):
            warning_title = "Otorisasi Ditolak"
            warning_message = (
                "Kunci akses tidak valid. Hanya Super User atau Admin "
                "yang dapat membuka fitur Sisipkan Transaksi."
            )
            if self.enable_notifications:
                self.show_toast(
                    title=warning_title,
                    message=warning_message,
                    is_success=False,
                )
            else:
                CustomMessageBox.warning(
                    self._get_dialog_parent(),
                    warning_title,
                    warning_message,
                )
            return False

        return True

    def _handle_insert_transaction_requested(self) -> None:
        """Menangani klik tombol Sisipkan Transaksi beserta alur verifikasi dan dialog."""
        if not self._authorize_insert_transaction():
            return

        dialog = DialogSisipkanTransaksi(
            cashier_name=self.cashier_name,
            user_role=self.user_role,
            db_path=self.db_path,
            enable_notifications=self.enable_notifications,
            async_printer=self.async_printer,
            parent=self._get_dialog_parent(),
        )
        dialog.transaction_inserted.connect(self._handle_transaction_inserted)
        dialog.exec()

    def _handle_transaction_inserted(self, result: object) -> None:
        """Memuat ulang data riwayat dan meneruskan sinyal setelah transaksi disisipkan.

        Args:
            result: Objek TransactionResult yang baru disimpan melalui dialog sisipan.
        """
        self.refresh()
        self.transaction_inserted.emit(result)

    def _handle_data_loaded(self, result: PaginatedTransactionsResult) -> None:
        """Menangani event pemuatan data berhasil dari backend.

        Args:
            result: Objek PaginatedTransactionsResult dari backend.
        """
        self.data_loaded.emit(result)
        for callback in self._on_data_loaded_callbacks:
            try:
                callback(result)
            except Exception:
                logger.exception("Kesalahan pada callback data_loaded")

    def _handle_detail_loaded(self, detail: TransactionFullDetail) -> None:
        """Menangani event pembacaan detail transaksi dan menampilkan dialog jika diaktifkan.

        Args:
            detail: Objek TransactionFullDetail rincian transaksi.
        """
        self.detail_loaded.emit(detail)

        for callback in self._on_detail_callbacks:
            try:
                callback(detail)
            except Exception:
                logger.exception("Kesalahan pada callback detail_loaded")

        if self.auto_show_detail_dialog:
            dialog = TransactionDetailDialog(
                detail=detail,
                parent=self.page,
                payment_handler=self._handle_debt_payment,
                async_printer=self.async_printer,
                print_handler=self._handle_print_data_ready,
                enable_notifications=self.enable_notifications,
            )
            dialog.exec()

    def _handle_debt_payment(
        self,
        invoice_number: str,
        amount: int,
        payment_method: str,
        notes: str = "",
    ) -> TransactionFullDetail | None:
        """Memproses pembayaran hutang dari dialog detail transaksi.

        Args:
            invoice_number: Nomor faktur transaksi yang dibayar.
            amount: Nominal pembayaran yang dimasukkan pengguna.
            payment_method: Metode pembayaran yang dipilih.
            notes: Catatan tambahan pembayaran dari pengguna.

        Returns:
            Objek TransactionFullDetail terbaru jika pembayaran berhasil dicatat.
        """
        updated_detail = self.backend.record_debt_payment(
            invoice_number=invoice_number,
            tendered_amount=amount,
            payment_method=payment_method,
            cashier_name=self.cashier_name,
            notes=notes,
        )
        if updated_detail is not None and self.enable_notifications:
            self.show_toast(
                title="Pembayaran Dicatat",
                message=(
                    f"Pembayaran {format_rupiah(amount)} ({payment_method}) "
                    f"untuk {invoice_number} berhasil disimpan."
                ),
                is_success=True,
            )
        return updated_detail

    def print_transaction_receipt(
        self,
        detail: TransactionFullDetail,
    ) -> bool:
        """Menjadwalkan pencetakan nota transaksi secara asinkron via core/system/printer.

        Args:
            detail: Objek TransactionFullDetail rincian faktur yang akan dicetak.

        Returns:
            True jika pekerjaan cetak berhasil dikirim ke worker asinkron.
        """
        active_config = self.async_printer.service.reload_config()
        receipt_data = ReceiptData.from_transaction_detail(detail)
        self.async_printer.print_receipt_async(
            receipt=receipt_data,
            config_override=active_config,
            reload_config=False,
        )
        return True

    def _handle_print_data_ready(self, detail: TransactionFullDetail) -> None:
        """Menangani permintaan cetak struk dari baris tabel atau dialog detail.

        Args:
            detail: Objek TransactionFullDetail rincian faktur yang akan dicetak.
        """
        self.print_data_ready.emit(detail)
        self.print_transaction_receipt(detail)

        for callback in self._on_print_callbacks:
            try:
                callback(detail)
            except Exception:
                logger.exception("Kesalahan pada callback print_data_ready")

    def _handle_receipt_printed(self, job_result: object) -> None:
        """Menangani sinyal keberhasilan pencetakan nota dari worker asinkron.

        Args:
            job_result: Objek PrintJobResult berisi rincian eksekusi cetak.
        """
        if not isinstance(job_result, PrintJobResult):
            return

        logger.info(
            "Nota %s selesai dicetak [Mode: %s | Printer: %s]",
            job_result.invoice_number,
            job_result.mode,
            job_result.printer_name,
        )
        self.receipt_printed.emit(job_result)

        if self.enable_notifications:
            title = (
                "Simulasi Nota Tersimpan"
                if job_result.mode == "simulator"
                else "Pencetakan Struk Berhasil"
            )
            self.show_toast(
                title=title,
                message=job_result.message,
                is_success=True,
            )

    def _handle_receipt_print_failed(self, job_result: object) -> None:
        """Menangani sinyal kegagalan pencetakan nota dari worker asinkron.

        Args:
            job_result: Objek PrintJobResult berisi rincian penyebab kegagalan.
        """
        if not isinstance(job_result, PrintJobResult):
            return

        logger.warning(
            "Pencetakan nota %s gagal: %s",
            job_result.invoice_number,
            job_result.message,
        )
        self.receipt_print_failed.emit(job_result)

        if self.enable_notifications:
            self.show_toast(
                title="Cetak Nota Gagal",
                message=job_result.message,
                is_success=False,
            )

    def _handle_export_succeeded(self, export_format: str, file_path: str) -> None:
        """Menangani notifikasi ekspor laporan berhasil.

        Args:
            export_format: Format file hasil ekspor ('excel').
            file_path: Lokasi file laporan tersimpan.
        """
        self.export_succeeded.emit(export_format, file_path)

        if self.enable_notifications:
            filename = Path(file_path).name
            self.show_toast(
                title="Ekspor Berhasil",
                message=f"Laporan {export_format.upper()} tersimpan: {filename}",
                is_success=True,
            )

        for callback in self._on_export_callbacks:
            try:
                callback(export_format, file_path)
            except Exception:
                logger.exception("Kesalahan pada callback export_succeeded")

    def _handle_error_occurred(self, title: str, message: str) -> None:
        """Menangani kesalahan yang dilaporkan oleh backend.

        Args:
            title: Judul kesalahan.
            message: Rincian pesan kesalahan.
        """
        self.error_occurred.emit(title, message)

        if self.enable_notifications:
            self.show_toast(
                title=title,
                message=message,
                is_success=False,
            )

    def show_toast(self, title: str, message: str, is_success: bool = True) -> None:
        """Menampilkan notifikasi popup Toast elegan pada halaman.

        Args:
            title: Judul notifikasi.
            message: Isi pesan notifikasi.
            is_success: True untuk gaya sukses (hijau), False untuk kesalahan (merah).
        """
        target_parent: QWidget = self.page.window() or self.page
        display_toast(
            parent=target_parent,
            title=title,
            message=message,
            is_success=is_success,
            duration_ms=4000,
            border_radius=6,
        )

    def refresh(self) -> None:
        """Memuat ulang transaksi pada halaman aktif."""
        self.backend.refresh()

    def load_transactions(
        self,
        criteria: FilterCriteria | None = None,
        page: int = 1,
    ) -> PaginatedTransactionsResult | None:
        """Mengambil data transaksi dari backend secara manual.

        Args:
            criteria: Kriteria filter opsional.
            page: Nomor halaman.

        Returns:
            Objek PaginatedTransactionsResult jika sukses.
        """
        return self.backend.load_transactions(criteria=criteria, page=page)

    def get_transaction_detail(
        self, invoice_number: str
    ) -> TransactionFullDetail | None:
        """Mengambil detail transaksi lengkap berdasarkan nomor faktur.

        Args:
            invoice_number: Nomor faktur transaksi.

        Returns:
            Objek TransactionFullDetail jika ditemukan.
        """
        return self.backend.get_transaction_detail(invoice_number)

    def export_excel(self, output_path: Path | None = None) -> Path | None:
        """Mengekspor data transaksi saat ini ke format Excel.

        Args:
            output_path: Path file tujuan opsional.

        Returns:
            Path file Excel hasil ekspor, atau None jika dibatalkan atau gagal.
        """
        return self.backend.export_excel(output_path=output_path)

    def add_on_data_loaded_callback(
        self,
        callback: Callable[[PaginatedTransactionsResult], None],
    ) -> None:
        """Mendaftarkan callback saat data transaksi berhasil dimuat.

        Args:
            callback: Fungsi yang menerima objek PaginatedTransactionsResult.
        """
        if callback not in self._on_data_loaded_callbacks:
            self._on_data_loaded_callbacks.append(callback)

    def add_on_detail_callback(
        self,
        callback: Callable[[TransactionFullDetail], None],
    ) -> None:
        """Mendaftarkan callback saat detail transaksi berhasil diambil.

        Args:
            callback: Fungsi yang menerima objek TransactionFullDetail.
        """
        if callback not in self._on_detail_callbacks:
            self._on_detail_callbacks.append(callback)

    def add_on_print_callback(
        self,
        callback: Callable[[TransactionFullDetail], None],
    ) -> None:
        """Mendaftarkan callback saat transaksi siap dicetak.

        Args:
            callback: Fungsi yang menerima objek TransactionFullDetail.
        """
        if callback not in self._on_print_callbacks:
            self._on_print_callbacks.append(callback)

    def add_on_export_callback(
        self,
        callback: Callable[[str, str], None],
    ) -> None:
        """Mendaftarkan callback saat ekspor laporan selesai.

        Args:
            callback: Fungsi yang menerima format ekspor dan path file.
        """
        if callback not in self._on_export_callbacks:
            self._on_export_callbacks.append(callback)


def bind_riwayat_to_backend(
    page: RiwayatTransaksiPage,
    db_path: str | Path | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    enable_notifications: bool = True,
    auto_show_detail_dialog: bool = True,
    cashier_name: str | None = None,
    user_role: str = "KASIR",
    async_printer: AsyncReceiptPrinter | None = None,
) -> RiwayatTransaksiHelper:
    """Menghubungkan instance RiwayatTransaksiPage yang ada ke backend transaksi.

    Args:
        page: Instance RiwayatTransaksiPage yang sudah diinstansiasi.
        db_path: Lokasi file database SQLite transaksi. Default DEFAULT_DB_PATH.
        page_size: Jumlah baris data per halaman.
        enable_notifications: Status aktifkan popup notifikasi toast.
        auto_show_detail_dialog: Status tampilkan dialog modal detail otomatis saat tombol Detail diklik.
        cashier_name: Nama kasir yang sedang login saat ini.
        user_role: Peran pengguna aktif (SUPERUSER, ADMIN, atau KASIR).
        async_printer: Orkestrator cetak nota asinkron opsional.

    Returns:
        Instance RiwayatTransaksiHelper yang telah terhubung.
    """
    return RiwayatTransaksiHelper(
        page=page,
        db_path=db_path,
        page_size=page_size,
        enable_notifications=enable_notifications,
        auto_show_detail_dialog=auto_show_detail_dialog,
        cashier_name=cashier_name,
        user_role=user_role,
        async_printer=async_printer,
    )


def create_connected_riwayat_page(
    db_path: str | Path | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    parent: QWidget | None = None,
    enable_notifications: bool = True,
    auto_show_detail_dialog: bool = True,
    cashier_name: str | None = None,
    user_role: str = "KASIR",
    async_printer: AsyncReceiptPrinter | None = None,
) -> RiwayatTransaksiPage:
    """Membuat instance RiwayatTransaksiPage baru sekaligus mengikatnya dengan backend transaksi.

    Args:
        db_path: Lokasi file database SQLite transaksi. Default DEFAULT_DB_PATH.
        page_size: Jumlah baris data per halaman.
        parent: Widget induk opsional.
        enable_notifications: Status aktifkan popup notifikasi toast.
        auto_show_detail_dialog: Status tampilkan dialog modal detail otomatis saat tombol Detail diklik.
        cashier_name: Nama kasir yang sedang login saat ini.
        user_role: Peran pengguna aktif (SUPERUSER, ADMIN, atau KASIR).
        async_printer: Orkestrator cetak nota asinkron opsional.

    Returns:
        RiwayatTransaksiPage: Instance halaman riwayat yang telah terhubung ke database.
    """
    page = RiwayatTransaksiPage(parent=parent)
    bind_riwayat_to_backend(
        page=page,
        db_path=db_path,
        page_size=page_size,
        enable_notifications=enable_notifications,
        auto_show_detail_dialog=auto_show_detail_dialog,
        cashier_name=cashier_name,
        user_role=user_role,
        async_printer=async_printer,
    )
    return page


def create_connected_riwayat_window(
    db_path: str | Path | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    parent: QWidget | None = None,
    enable_notifications: bool = True,
    auto_show_detail_dialog: bool = True,
    cashier_name: str | None = None,
    user_role: str = "KASIR",
    async_printer: AsyncReceiptPrinter | None = None,
) -> RiwayatTransaksiWindow:
    """Membuat jendela standalone RiwayatTransaksiWindow yang telah terhubung ke backend.

    Args:
        db_path: Lokasi file database SQLite transaksi. Default DEFAULT_DB_PATH.
        page_size: Jumlah baris data per halaman.
        parent: Widget induk opsional.
        enable_notifications: Status aktifkan popup notifikasi toast.
        auto_show_detail_dialog: Status tampilkan dialog modal detail otomatis saat tombol Detail diklik.
        cashier_name: Nama kasir yang sedang login saat ini.
        user_role: Peran pengguna aktif (SUPERUSER, ADMIN, atau KASIR).
        async_printer: Orkestrator cetak nota asinkron opsional.

    Returns:
        RiwayatTransaksiWindow: Jendela mandiri riwayat yang siap ditampilkan.
    """
    window = RiwayatTransaksiWindow(parent=parent)
    bind_riwayat_to_backend(
        page=window.page,
        db_path=db_path,
        page_size=page_size,
        enable_notifications=enable_notifications,
        auto_show_detail_dialog=auto_show_detail_dialog,
        cashier_name=cashier_name,
        user_role=user_role,
        async_printer=async_printer,
    )
    window.page.on_page_entered()
    return window
