"""Bridge penghubung halaman PengeluaranPage dengan backend PengeluaranRepository.

Modul ini menyediakan kelas orkestrator PengeluaranHelper serta fungsi pabrik
untuk menghubungkan antarmuka Pengeluaran Kas (ui/pengeluaran_page.py) ke
PengeluaranRepository (core/pengeluaran_backend.py) tanpa mencampurkan logika
basis data ke dalam lapisan UI.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

from config import DEFAULT_DB_PATH
from core.pengeluaran_backend import (
    DEFAULT_CREATED_BY,
    PengeluaranPageData,
    PengeluaranRepository,
)
from ui.customwindowtitlebar import ICON_PATHS, TitleBarIconConfig
from ui.pengeluaran_page import (
    ExpenseFilter,
    ExpenseInput,
    PengeluaranPage,
    PengeluaranWindow,
)
from util.helper.toast_helper import show_toast

logger = logging.getLogger(__name__)


def _map_validation_field_errors(message: str) -> dict[str, str]:
    """Memetakan pesan validasi backend ke kunci field pada ExpenseFormWidget."""
    lowered = message.casefold()
    if "kategori" in lowered:
        return {"category": message}
    if "nominal" in lowered or "rp 0" in lowered:
        return {"nominal": message}
    if "keterangan" in lowered:
        return {"description": message}
    return {}


class PengeluaranHelper(QObject):
    """Menghubungkan PengeluaranPage dengan PengeluaranRepository.

    Signals:
        data_loaded: Dipancarkan setelah paket data halaman selesai dimuat ke UI.
        expense_saved: Dipancarkan setelah transaksi pengeluaran baru tersimpan.
        expense_voided: Dipancarkan setelah transaksi pengeluaran dibatalkan.
        error_occurred: Dipancarkan saat terjadi galat membawa (judul, pesan).
    """

    data_loaded = Signal(object)
    expense_saved = Signal(object)
    expense_voided = Signal(object)
    error_occurred = Signal(str, str)

    def __init__(
        self,
        page: PengeluaranPage,
        db_path: str | Path | None = None,
        cashier_name: str = DEFAULT_CREATED_BY,
        enable_notifications: bool = True,
        auto_load: bool = True,
        parent: QObject | None = None,
    ) -> None:
        """Menginisialisasi helper dan mengikat seluruh sinyal UI ke repository.

        Args:
            page: Instance PengeluaranPage yang akan dihubungkan.
            db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
            cashier_name: Nama pengguna/kasir pencatat transaksi pengeluaran.
            enable_notifications: Aktifkan notifikasi toast untuk status dan galat.
            auto_load: Jika True, langsung memuat data awal sesuai filter aktif UI.
            parent: Objek induk QObject opsional.
        """
        super().__init__(parent or page)
        self.page: PengeluaranPage = page
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.cashier_name: str = cashier_name.strip() or DEFAULT_CREATED_BY
        self.enable_notifications: bool = enable_notifications
        self.repository: PengeluaranRepository = PengeluaranRepository(
            db_path=self.db_path
        )

        self.page.set_created_by(self.cashier_name)

        self.page.refresh_requested.connect(self.refresh)
        self.page.filter_changed.connect(self._on_filter_changed)
        self.page.save_requested.connect(self._on_save_requested)
        self.page.void_requested.connect(self._on_void_requested)

        if auto_load:
            self.refresh()

    def refresh(self) -> PengeluaranPageData | None:
        """Memuat ulang data halaman sesuai filter yang sedang aktif di UI.

        Returns:
            Paket PengeluaranPageData hasil pemuatan, atau None jika gagal.
        """
        return self._load_with_filter(self.page.get_filter())

    def _on_filter_changed(self, filter_data: ExpenseFilter) -> None:
        """Meneruskan perubahan filter dari UI ke repository."""
        self._load_with_filter(filter_data)

    def _apply_page_data(self, data: PengeluaranPageData) -> None:
        """Menerapkan paket data dari repository ke komponen widget halaman."""
        self.page.set_categories(data["categories"])
        self.page.set_payment_methods(data["payment_methods"])
        self.page.set_expenses(data["rows"])
        self.page.set_summary(data["summary"])

    def _load_with_filter(
        self,
        filter_data: ExpenseFilter,
    ) -> PengeluaranPageData | None:
        """Memuat kategori, metode bayar, riwayat, dan ringkasan sesuai filter."""
        self.page.set_busy(True)
        try:
            if not self.repository.is_ready():
                self._handle_error(
                    "Database Belum Siap",
                    "Tabel keuangan belum tersedia pada database.",
                )
                return None

            data = self.repository.load_page_data(filter_data)
            self._apply_page_data(data)
            self.data_loaded.emit(data)
            return data
        except Exception as error:
            logger.exception("Gagal memuat data halaman pengeluaran")
            self._handle_error("Gagal Memuat Pengeluaran", str(error))
            return None
        finally:
            self.page.set_busy(False)

    def _on_save_requested(self, data: ExpenseInput) -> None:
        """Menyimpan transaksi pengeluaran baru dan menyegarkan tampilan halaman."""
        try:
            saved_row = self.repository.create_expense(
                data,
                created_by=self.cashier_name,
            )
            self.page.clear_form()
            self.page.set_created_by(self.cashier_name)

            refreshed = self.repository.load_page_data(self.page.get_filter())
            self._apply_page_data(refreshed)

            success_msg = (
                f"Pengeluaran '{saved_row['description']}' berhasil disimpan."
            )
            self.page.show_success(success_msg)
            if self.enable_notifications:
                show_toast(
                    parent=self.page,
                    title="Pengeluaran Tersimpan",
                    message=success_msg,
                    is_success=True,
                    duration_ms=3500,
                )
            self.expense_saved.emit(saved_row)
        except ValueError as error:
            field_errors = _map_validation_field_errors(str(error))
            if field_errors:
                self.page.set_field_errors(field_errors)
            self._handle_error("Validasi Pengeluaran", str(error))
        except Exception as error:
            logger.exception("Gagal menyimpan transaksi pengeluaran")
            self._handle_error("Gagal Menyimpan Pengeluaran", str(error))
        finally:
            self.page.set_busy(False)

    def _on_void_requested(self, transaction_id: int, reason: str) -> None:
        """Membatalkan transaksi pengeluaran aktif dan menyegarkan tampilan halaman."""
        try:
            voided_row = self.repository.void_expense(transaction_id, reason)

            refreshed = self.repository.load_page_data(self.page.get_filter())
            self._apply_page_data(refreshed)

            success_msg = (
                f"Transaksi '{voided_row['description']}' berhasil dibatalkan."
            )
            self.page.show_success(success_msg)
            if self.enable_notifications:
                show_toast(
                    parent=self.page,
                    title="Transaksi Dibatalkan",
                    message=success_msg,
                    is_success=True,
                    duration_ms=3500,
                )
            self.expense_voided.emit(voided_row)
        except ValueError as error:
            self._handle_error("Pembatalan Ditolak", str(error))
        except Exception as error:
            logger.exception("Gagal membatalkan transaksi pengeluaran")
            self._handle_error("Gagal Membatalkan Transaksi", str(error))
        finally:
            self.page.set_busy(False)

    def _handle_error(self, title: str, message: str) -> None:
        """Menampilkan pesan galat pada status halaman, toast, dan sinyal."""
        self.page.show_error(message)
        if self.enable_notifications:
            show_toast(
                parent=self.page,
                title=title,
                message=message,
                is_success=False,
                duration_ms=4500,
            )
        self.error_occurred.emit(title, message)


def bind_pengeluaran_backend(
    page: PengeluaranPage,
    db_path: str | Path | None = None,
    cashier_name: str = DEFAULT_CREATED_BY,
    enable_notifications: bool = True,
    auto_load: bool = True,
) -> PengeluaranHelper:
    """Mengikat instance PengeluaranPage ke PengeluaranRepository siap pakai.

    Args:
        page: Widget PengeluaranPage yang akan dihubungkan ke basis data.
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        cashier_name: Nama pengguna/kasir pencatat transaksi pengeluaran.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        auto_load: Muat data pengeluaran awal secara otomatis setelah binding.

    Returns:
        Instance PengeluaranHelper yang sudah terhubung ke seluruh sinyal halaman.
    """
    helper = PengeluaranHelper(
        page=page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=auto_load,
        parent=page,
    )
    page.__dict__["_pengeluaran_helper"] = helper
    logger.info("PengeluaranHelper terhubung ke database: %s", helper.db_path)
    return helper


def create_connected_pengeluaran_page(
    db_path: str | Path | None = None,
    cashier_name: str = DEFAULT_CREATED_BY,
    enable_notifications: bool = True,
    parent: QWidget | None = None,
) -> PengeluaranPage:
    """Membuat PengeluaranPage baru sekaligus menghubungkannya ke backend.

    Args:
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        cashier_name: Nama pengguna/kasir pencatat transaksi pengeluaran.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        parent: Widget induk opsional.

    Returns:
        Instance PengeluaranPage siap didaftarkan ke MainShell.
    """
    page = PengeluaranPage(parent=parent)
    bind_pengeluaran_backend(
        page=page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return page


def create_connected_pengeluaran_window(
    db_path: str | Path | None = None,
    cashier_name: str = DEFAULT_CREATED_BY,
    icon_config: TitleBarIconConfig | None = None,
    enable_notifications: bool = True,
    parent: QWidget | None = None,
) -> PengeluaranWindow:
    """Membuat jendela mandiri PengeluaranWindow yang terhubung ke backend.

    Args:
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        cashier_name: Nama pengguna/kasir pencatat transaksi pengeluaran.
        icon_config: Konfigurasi ikon custom title bar. Jika None, memakai ICON_PATHS.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        parent: Widget induk opsional.

    Returns:
        Instance PengeluaranWindow siap ditampilkan dengan data database asli.
    """
    from util.core.pemasukan_helper import bind_pemasukan_backend

    resolved_icons = (
        icon_config
        if icon_config is not None
        else TitleBarIconConfig.from_dict(ICON_PATHS)
    )
    window = PengeluaranWindow(icon_config=resolved_icons, parent=parent)
    bind_pengeluaran_backend(
        page=window.page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    bind_pemasukan_backend(
        page=window.kas_page.pemasukan_page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return window
