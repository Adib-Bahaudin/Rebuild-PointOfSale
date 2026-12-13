"""Bridge penghubung halaman LaporanKeuanganPage dengan backend KeuanganBackend.

Modul ini menyediakan kelas orkestrator LaporanKeuanganHelper serta fungsi
pabrik untuk menghubungkan antarmuka Laporan Keuangan (ui/laporan_keuangan.py)
ke KeuanganBackend (core/keuangan_backend.py) tanpa mencampurkan logika basis
data ke dalam lapisan UI.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import cast

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFileDialog, QWidget

from config import DEFAULT_DB_PATH
from core.keuangan_backend import KeuanganBackend, KeuanganPageData
from ui.customwindowtitlebar import ICON_PATHS, TitleBarIconConfig
from ui.laporan_keuangan import (
    ACTIVITY_LABELS,
    DIRECTION_IN,
    DIRECTION_LABELS,
    SOURCE_LABELS,
    CashFlowRowData,
    FinanceFilterState,
    LaporanKeuanganPage,
    LaporanKeuanganWindow,
)
from util.custommessagebox import CustomMessageBox
from util.helper.formatrupiah import format_rupiah
from util.helper.toast_helper import show_toast

logger = logging.getLogger(__name__)


class LaporanKeuanganHelper(QObject):
    """Helper orkestrator yang menghubungkan LaporanKeuanganPage dengan KeuanganBackend.

    Signals:
        page_data_applied: Dipancarkan setelah paket data laporan diterapkan ke UI.
        export_succeeded: Dipancarkan saat ekspor berhasil membawa (format, path).
        error_occurred: Dipancarkan saat terjadi galat membawa (judul, pesan).
        row_detail_opened: Dipancarkan saat detail baris mutasi dibuka pengguna.
    """

    page_data_applied = Signal(object)
    export_succeeded = Signal(str, str)
    error_occurred = Signal(str, str)
    row_detail_opened = Signal(object)

    def __init__(
        self,
        page: LaporanKeuanganPage,
        db_path: str | Path | None = None,
        enable_notifications: bool = True,
        auto_load: bool = True,
        parent: QObject | None = None,
    ) -> None:
        """Menginisialisasi helper dan mengikat seluruh sinyal UI ke backend keuangan.

        Args:
            page: Instance LaporanKeuanganPage yang akan dihubungkan.
            db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
            enable_notifications: Aktifkan notifikasi toast untuk status ekspor dan galat.
            auto_load: Jika True, langsung memuat laporan awal sesuai filter aktif UI.
            parent: Objek induk QObject opsional.
        """
        super().__init__(parent or page)
        self.page: LaporanKeuanganPage = page
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.enable_notifications: bool = enable_notifications
        self.backend: KeuanganBackend = KeuanganBackend(
            db_path=self.db_path, parent=self
        )

        self.page.filter_changed.connect(self._on_filter_changed)
        self.page.refresh_requested.connect(self.refresh)
        self.page.granularity_changed.connect(self._on_granularity_changed)
        self.page.export_requested.connect(self._on_export_requested)
        self.page.row_detail_requested.connect(self._on_row_detail_requested)

        self.backend.report_loaded.connect(self._apply_page_data)
        self.backend.export_completed.connect(self._on_export_completed)
        self.backend.error_occurred.connect(self._on_backend_error)

        if auto_load:
            self.refresh()

    def refresh(self) -> KeuanganPageData | None:
        """Memuat ulang seluruh data laporan keuangan sesuai filter aktif di UI.

        Returns:
            Paket KeuanganPageData hasil pemuatan, atau None jika gagal.
        """
        return self._load_with_filter(self.page.get_filter_state())

    def _on_filter_changed(self, filter_state: object) -> None:
        """Meneruskan perubahan filter dari UI ke backend."""
        if isinstance(filter_state, dict):
            self._load_with_filter(cast(FinanceFilterState, filter_state))
            return
        self.refresh()

    def _on_granularity_changed(self, _granularity: str) -> None:
        """Memuat ulang laporan setelah granularitas tren berubah."""
        self.refresh()

    def _load_with_filter(
        self,
        filter_state: FinanceFilterState,
    ) -> KeuanganPageData | None:
        """Menjalankan pemuatan laporan dari backend dengan status sibuk pada UI."""
        self.page.set_busy(True)
        try:
            return self.backend.load_report(filter_state)
        finally:
            self.page.set_busy(False)

    def _apply_page_data(self, page_data: KeuanganPageData) -> None:
        """Menerapkan seluruh paket KeuanganPageData ke komponen widget halaman."""
        self.page.set_summary_data(page_data["summary"])
        self.page.set_last_updated(page_data["generated_at_text"])

        if not page_data["has_transactions"]:
            self.page.set_trend_data([])
            self.page.set_category_data([])
            self.page.set_payment_method_data([])
            self.page.set_cash_flow_rows([])
            self.page.set_mismatch_data(page_data["payment_mismatches"])
        else:
            self.page.set_trend_data(page_data["trend_points"])
            self.page.set_category_data(page_data["category_summaries"])
            self.page.set_payment_method_data(page_data["payment_method_summaries"])
            self.page.set_cash_flow_rows(page_data["cash_flow_rows"])
            self.page.set_mismatch_data(page_data["payment_mismatches"])

        self.page.header.set_payment_methods(page_data["payment_methods"])
        self.page_data_applied.emit(page_data)

    def _on_export_requested(self, export_format: str) -> None:
        """Menampilkan dialog simpan berkas dan memicu ekspor laporan pada backend."""
        fmt = export_format.strip().lower()
        if fmt == "pdf":
            title = "Simpan Laporan Keuangan PDF"
            default_name = "laporan_keuangan.pdf"
            file_filter = "PDF Files (*.pdf)"
        else:
            title = "Simpan Laporan Keuangan Excel"
            default_name = "laporan_keuangan.xlsx"
            file_filter = "Excel Files (*.xlsx)"

        selected_path, _ = QFileDialog.getSaveFileName(
            self.page,
            title,
            default_name,
            file_filter,
        )
        if not selected_path:
            return
        self.backend.export_report(fmt, Path(selected_path))

    def _on_export_completed(self, export_format: str, saved_path: str) -> None:
        """Menangani notifikasi saat ekspor laporan keuangan berhasil disimpan."""
        if self.enable_notifications:
            show_toast(
                parent=self.page,
                title="Ekspor Berhasil",
                message=f"Laporan {export_format.upper()} tersimpan di {Path(saved_path).name}.",
                is_success=True,
                duration_ms=4000,
            )
        self.export_succeeded.emit(export_format, saved_path)

    def _on_backend_error(self, title: str, message: str) -> None:
        """Menangani notifikasi saat backend melaporkan kesalahan."""
        if self.enable_notifications:
            show_toast(
                parent=self.page,
                title=title,
                message=message,
                is_success=False,
                duration_ms=4500,
            )
        self.error_occurred.emit(title, message)

    def _on_row_detail_requested(self, row: object) -> None:
        """Menampilkan ringkasan detail transaksi arus kas saat baris diklik dua kali."""
        if not isinstance(row, dict):
            return
        row_data = cast(CashFlowRowData, row)
        self.row_detail_opened.emit(row_data)

        direction = row_data["direction"]
        amount = (
            row_data["amount_in"]
            if direction == DIRECTION_IN
            else row_data["amount_out"]
        )
        source_label = SOURCE_LABELS.get(
            row_data["source_type"], row_data["source_type"]
        )
        direction_label = DIRECTION_LABELS.get(direction, direction)
        activity_label = ACTIVITY_LABELS.get(
            row_data["activity_type"],
            row_data["activity_type"],
        )

        detail_lines = [
            f"Tanggal: {row_data['transaction_date']}",
            f"Referensi: {row_data['reference_number'] or '-'}",
            f"Sumber: {source_label} (ID #{row_data['source_id']})",
            f"Arah / Aktivitas: {direction_label} - {activity_label}",
            f"Kategori: {row_data['category_name'] or '-'}",
            f"Pihak Terkait: {row_data['party_name'] or '-'}",
            f"Metode Pembayaran: {row_data['payment_method'] or '-'}",
            f"Nominal: {format_rupiah(amount)}",
            f"Keterangan: {row_data['description'] or '-'}",
        ]
        CustomMessageBox.information(
            self.page,
            "Detail Mutasi Arus Kas",
            "\n".join(detail_lines),
        )


def bind_laporan_keuangan_backend(
    page: LaporanKeuanganPage,
    db_path: str | Path | None = None,
    enable_notifications: bool = True,
    auto_load: bool = True,
) -> LaporanKeuanganHelper:
    """Mengikat instance LaporanKeuanganPage ke KeuanganBackend siap pakai.

    Args:
        page: Widget LaporanKeuanganPage yang akan dihubungkan ke basis data.
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        auto_load: Muat data laporan awal secara otomatis setelah binding.

    Returns:
        Instance LaporanKeuanganHelper yang sudah terhubung ke seluruh sinyal halaman.
    """
    helper = LaporanKeuanganHelper(
        page=page,
        db_path=db_path,
        enable_notifications=enable_notifications,
        auto_load=auto_load,
        parent=page,
    )
    page._laporan_keuangan_helper = helper
    logger.info("LaporanKeuanganHelper terhubung ke database: %s", helper.db_path)
    return helper


def create_connected_laporan_keuangan_page(
    db_path: str | Path | None = None,
    enable_notifications: bool = True,
    parent: QWidget | None = None,
) -> LaporanKeuanganPage:
    """Membuat LaporanKeuanganPage baru sekaligus menghubungkannya ke backend.

    Args:
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        parent: Widget induk opsional.

    Returns:
        Instance LaporanKeuanganPage siap didaftarkan ke MainShell.
    """
    page = LaporanKeuanganPage(parent=parent)
    bind_laporan_keuangan_backend(
        page=page,
        db_path=db_path,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return page


def create_connected_laporan_keuangan_window(
    db_path: str | Path | None = None,
    icon_config: TitleBarIconConfig | None = None,
    enable_notifications: bool = True,
    parent: QWidget | None = None,
) -> LaporanKeuanganWindow:
    """Membuat jendela mandiri LaporanKeuanganWindow yang terhubung ke backend.

    Args:
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        icon_config: Konfigurasi ikon custom title bar. Jika None, memakai ICON_PATHS.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        parent: Widget induk opsional.

    Returns:
        Instance LaporanKeuanganWindow siap ditampilkan dengan data database asli.
    """
    resolved_icons = (
        icon_config
        if icon_config is not None
        else TitleBarIconConfig.from_dict(ICON_PATHS)
    )
    window = LaporanKeuanganWindow(icon_config=resolved_icons, parent=parent)
    bind_laporan_keuangan_backend(
        page=window.page,
        db_path=db_path,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return window
