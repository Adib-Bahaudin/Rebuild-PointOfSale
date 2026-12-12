"""Penghubung antara PemasukanPage dan PemasukanRepository.

Modul ini menerjemahkan sinyal halaman menjadi operasi backend, menerapkan hasil
backend ke komponen halaman, serta menyampaikan status keberhasilan dan galat.
Seluruh logika bisnis dan akses database tetap berada pada ``pemasukan_backend``.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget
from sqlcipher3 import dbapi2 as sqlite3

from config import DEFAULT_DB_PATH
from core.pemasukan_backend import (
    DEFAULT_CREATED_BY,
    IncomeCategoryItem,
    IncomeRow,
    IncomeSummary,
    PemasukanPageData,
    PemasukanRepository,
)
from ui.customwindowtitlebar import ICON_PATHS, TitleBarIconConfig
from ui.pemasukan_page import IncomeCategoryItem as UIIncomeCategoryItem
from ui.pemasukan_page import (
    IncomeFilter,
    IncomeInput,
    PemasukanPage,
    PemasukanWindow,
)
from ui.pemasukan_page import IncomeRow as UIIncomeRow
from ui.pemasukan_page import IncomeSummary as UIIncomeSummary
from util.helper.toast_helper import show_toast

logger = logging.getLogger(__name__)


def _to_ui_category(item: IncomeCategoryItem) -> UIIncomeCategoryItem:
    """Menerjemahkan struktur kategori backend ke struktur halaman.

    Args:
        item: Data kategori dari repository.

    Returns:
        Data kategori yang sesuai dengan kontrak PemasukanPage.
    """
    return UIIncomeCategoryItem(
        id=item["id"],
        name=item["name"],
        activity_type=item["activity_type"],
        is_active=item["is_active"],
    )


def _to_ui_income_row(row: IncomeRow) -> UIIncomeRow:
    """Menerjemahkan struktur transaksi backend ke struktur tabel halaman.

    Args:
        row: Data transaksi kas masuk dari repository.

    Returns:
        Data transaksi yang sesuai dengan kontrak model tabel halaman.
    """
    return UIIncomeRow(
        id=row["id"],
        transaction_date=row["transaction_date"],
        category_name=row["category_name"],
        activity_type=row["activity_type"],
        description=row["description"],
        reference_number=row["reference_number"],
        payment_method=row["payment_method"],
        amount=row["amount"],
        created_by=row["created_by"],
        is_void=row["is_void"],
        void_reason=row["void_reason"],
    )


def _to_ui_summary(summary: IncomeSummary) -> UIIncomeSummary:
    """Menerjemahkan struktur ringkasan backend ke struktur kartu halaman.

    Args:
        summary: Ringkasan kas masuk dari repository.

    Returns:
        Ringkasan yang sesuai dengan kontrak kartu statistik halaman.
    """
    return UIIncomeSummary(
        total=summary["total"],
        operational=summary["operational"],
        non_operational=summary["non_operational"],
        count=summary["count"],
    )


def _map_validation_field_errors(message: str) -> dict[str, str]:
    """Memetakan pesan validasi backend ke field form pemasukan.

    Args:
        message: Pesan kesalahan validasi dari repository.

    Returns:
        Peta nama field halaman ke pesan kesalahan yang akan ditampilkan.
    """
    lowered = message.casefold()
    if "kategori" in lowered:
        return {"category": message}
    if "nominal" in lowered or "rp 0" in lowered:
        return {"amount": message}
    if "keterangan" in lowered:
        return {"description": message}
    return {"general": message}


class PemasukanHelper(QObject):
    """Orkestrator yang menghubungkan PemasukanPage dengan repository.

    Signals:
        data_loaded: Dipancarkan setelah paket data berhasil diterapkan ke UI.
        income_saved: Dipancarkan setelah transaksi kas masuk baru tersimpan.
        income_voided: Dipancarkan setelah transaksi kas masuk dibatalkan.
        error_occurred: Dipancarkan saat galat dengan membawa judul dan pesan.
    """

    data_loaded = Signal(object)
    income_saved = Signal(object)
    income_voided = Signal(object)
    error_occurred = Signal(str, str)

    def __init__(
        self,
        page: PemasukanPage,
        db_path: str | Path | None = None,
        cashier_name: str = DEFAULT_CREATED_BY,
        enable_notifications: bool = True,
        auto_load: bool = True,
        parent: QObject | None = None,
    ) -> None:
        """Menginisialisasi helper dan menghubungkan seluruh sinyal halaman.

        Args:
            page: Halaman pemasukan yang akan dihubungkan ke backend.
            db_path: Lokasi database, atau None untuk DEFAULT_DB_PATH.
            cashier_name: Nama pengguna pencatat transaksi.
            enable_notifications: Menentukan apakah toast status ditampilkan.
            auto_load: Menentukan apakah data awal langsung dimuat.
            parent: Objek induk QObject opsional.
        """
        super().__init__(parent or page)
        self.page = page
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.cashier_name = cashier_name.strip() or DEFAULT_CREATED_BY
        self.enable_notifications = enable_notifications
        self.repository = PemasukanRepository(db_path=self.db_path)

        self.page.set_created_by(self.cashier_name)
        self.page.refresh_requested.connect(self.refresh)
        self.page.filter_changed.connect(self._on_filter_changed)
        self.page.save_requested.connect(self._on_save_requested)
        self.page.void_requested.connect(self._on_void_requested)

        if auto_load:
            self.refresh()

    def refresh(self) -> PemasukanPageData | None:
        """Memuat ulang data berdasarkan filter yang aktif pada halaman.

        Returns:
            Paket data halaman hasil pemuatan, atau None jika terjadi galat.
        """
        return self._load_with_filter(self.page.get_filter())

    def _on_filter_changed(self, filter_data: IncomeFilter) -> None:
        """Menangani perubahan filter yang dipancarkan halaman.

        Args:
            filter_data: Kriteria filter terbaru dari widget filter.
        """
        self._load_with_filter(filter_data)

    def _apply_page_data(self, data: PemasukanPageData) -> None:
        """Menerapkan seluruh paket data backend ke komponen halaman.

        Args:
            data: Paket kategori, metode, riwayat, dan ringkasan dari backend.
        """
        categories = [_to_ui_category(item) for item in data["categories"]]
        rows = [_to_ui_income_row(row) for row in data["rows"]]
        self.page.set_categories(categories)
        self.page.set_payment_methods(data["payment_methods"])
        self.page.set_incomes(rows)
        self.page.set_summary(_to_ui_summary(data["summary"]))

    def _load_with_filter(
        self,
        filter_data: IncomeFilter,
    ) -> PemasukanPageData | None:
        """Memuat data halaman dengan pengelolaan status sibuk dan galat.

        Args:
            filter_data: Kriteria filter yang akan digunakan repository.

        Returns:
            Paket data hasil pemuatan, atau None jika pemuatan gagal.
        """
        self.page.set_busy(True)
        try:
            if not self.repository.is_ready():
                self.page.set_empty_state()
                self._handle_error(
                    "Database Belum Siap",
                    "Tabel keuangan belum tersedia pada database.",
                )
                return None

            data = self.repository.load_page_data(filter_data)
            self._apply_page_data(data)
            self.data_loaded.emit(data)
            return data
        except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
            logger.exception("Gagal memuat data halaman pemasukan")
            self._handle_error("Gagal Memuat Pemasukan", str(error))
            return None
        finally:
            self.page.set_busy(False)

    def _reload_after_mutation(self) -> PemasukanPageData | None:
        """Memuat ulang data setelah transaksi berhasil diubah.

        Kegagalan pemuatan ulang tidak membatalkan transaksi yang sudah
        tersimpan. Pengguna menerima pesan khusus agar dapat memuat ulang lagi.

        Returns:
            Paket data terbaru, atau None jika pemuatan ulang gagal.
        """
        try:
            data = self.repository.load_page_data(self.page.get_filter())
        except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
            logger.exception("Gagal memuat ulang pemasukan setelah perubahan")
            self._handle_error(
                "Gagal Memuat Ulang",
                "Perubahan sudah tersimpan, tetapi data halaman gagal "
                f"dimuat ulang: {error}",
            )
            return None
        self._apply_page_data(data)
        self.data_loaded.emit(data)
        return data

    def _on_save_requested(self, data: IncomeInput) -> None:
        """Menyimpan transaksi baru lalu menyegarkan data halaman.

        Args:
            data: Data kas masuk yang telah divalidasi oleh form.
        """
        try:
            saved_row = self.repository.create_income(
                data,
                created_by=self.cashier_name,
            )
        except ValueError as error:
            self.page.set_field_errors(_map_validation_field_errors(str(error)))
            self._handle_error("Validasi Pemasukan", str(error))
        except (OSError, RuntimeError, sqlite3.Error) as error:
            logger.exception("Gagal menyimpan transaksi pemasukan")
            self._handle_error("Gagal Menyimpan Pemasukan", str(error))
        else:
            self.page.clear_form()
            self.page.set_created_by(self.cashier_name)

            success_message = (
                f"Pemasukan '{saved_row['description']}' berhasil disimpan."
            )
            self.page.show_success(success_message)
            if self.enable_notifications:
                show_toast(
                    parent=self.page,
                    title="Pemasukan Tersimpan",
                    message=success_message,
                    is_success=True,
                    duration_ms=3500,
                )
            self.income_saved.emit(saved_row)
            self._reload_after_mutation()
        finally:
            self.page.set_busy(False)

    def _on_void_requested(self, transaction_id: int, reason: str) -> None:
        """Membatalkan transaksi aktif lalu menyegarkan data halaman.

        Args:
            transaction_id: ID transaksi yang akan dibatalkan.
            reason: Alasan pembatalan dari pengguna.
        """
        try:
            voided_row = self.repository.void_income(transaction_id, reason)
        except ValueError as error:
            self._handle_error("Pembatalan Ditolak", str(error))
        except (OSError, RuntimeError, sqlite3.Error) as error:
            logger.exception("Gagal membatalkan transaksi pemasukan")
            self._handle_error("Gagal Membatalkan Transaksi", str(error))
        else:
            success_message = (
                f"Transaksi '{voided_row['description']}' berhasil dibatalkan."
            )
            self.page.show_success(success_message)
            if self.enable_notifications:
                show_toast(
                    parent=self.page,
                    title="Transaksi Dibatalkan",
                    message=success_message,
                    is_success=True,
                    duration_ms=3500,
                )
            self.income_voided.emit(voided_row)
            self._reload_after_mutation()
        finally:
            self.page.set_busy(False)

    def _handle_error(self, title: str, message: str) -> None:
        """Menyampaikan galat melalui status halaman, toast, dan sinyal.

        Args:
            title: Judul galat untuk toast dan sinyal.
            message: Penjelasan galat yang ditampilkan kepada pengguna.
        """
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


def bind_pemasukan_backend(
    page: PemasukanPage,
    db_path: str | Path | None = None,
    cashier_name: str = DEFAULT_CREATED_BY,
    enable_notifications: bool = True,
    auto_load: bool = True,
) -> PemasukanHelper:
    """Mengikat halaman pemasukan ke repository yang siap digunakan.

    Args:
        page: Halaman pemasukan yang akan dihubungkan ke database.
        db_path: Lokasi database, atau None untuk DEFAULT_DB_PATH.
        cashier_name: Nama pengguna pencatat transaksi.
        enable_notifications: Menentukan apakah toast otomatis ditampilkan.
        auto_load: Menentukan apakah data awal langsung dimuat setelah binding.

    Returns:
        Helper yang telah terhubung ke seluruh sinyal halaman.
    """
    helper = PemasukanHelper(
        page=page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=auto_load,
        parent=page,
    )
    page.__dict__["_pemasukan_helper"] = helper
    logger.info("PemasukanHelper terhubung ke database: %s", helper.db_path)
    return helper


def create_connected_pemasukan_page(
    db_path: str | Path | None = None,
    cashier_name: str = DEFAULT_CREATED_BY,
    enable_notifications: bool = True,
    parent: QWidget | None = None,
) -> PemasukanPage:
    """Membuat halaman pemasukan baru yang sudah terhubung ke backend.

    Args:
        db_path: Lokasi database, atau None untuk DEFAULT_DB_PATH.
        cashier_name: Nama pengguna pencatat transaksi.
        enable_notifications: Menentukan apakah toast otomatis ditampilkan.
        parent: Widget induk opsional.

    Returns:
        Halaman PemasukanPage yang siap didaftarkan ke MainShell atau KasPage.
    """
    page = PemasukanPage(parent=parent)
    bind_pemasukan_backend(
        page=page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return page


def create_connected_pemasukan_window(
    db_path: str | Path | None = None,
    cashier_name: str = DEFAULT_CREATED_BY,
    icon_config: TitleBarIconConfig | None = None,
    enable_notifications: bool = True,
    parent: QWidget | None = None,
) -> PemasukanWindow:
    """Membuat jendela pemasukan mandiri yang terhubung ke backend.

    Args:
        db_path: Lokasi database, atau None untuk DEFAULT_DB_PATH.
        cashier_name: Nama pengguna pencatat transaksi.
        icon_config: Konfigurasi ikon title bar, atau None untuk ICON_PATHS.
        enable_notifications: Menentukan apakah toast otomatis ditampilkan.
        parent: Widget induk opsional.

    Returns:
        Jendela PemasukanWindow yang siap ditampilkan dengan data database.
    """
    from util.core.pengeluaran_helper import bind_pengeluaran_backend

    resolved_icons = (
        icon_config
        if icon_config is not None
        else TitleBarIconConfig.from_dict(ICON_PATHS)
    )
    window = PemasukanWindow(icon_config=resolved_icons, parent=parent)
    bind_pemasukan_backend(
        page=window.page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    bind_pengeluaran_backend(
        page=window.kas_page.pengeluaran_page,
        db_path=db_path,
        cashier_name=cashier_name,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return window
