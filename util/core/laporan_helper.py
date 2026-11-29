"""Bridge penghubung halaman LaporanPenjualanWidget dengan backend SQLite FIFO.

Modul ini menyediakan kelas orkestrator LaporanHelper serta fungsi pabrik untuk
menghubungkan antarmuka Laporan Penjualan & Aliran FIFO ke LaporanBackend tanpa
mencampurkan logika basis data ke dalam lapisan UI.
"""

from __future__ import annotations

from datetime import date
import logging
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFileDialog, QWidget

from config import DEFAULT_DB_PATH
from core.laporan_backend import LaporanBackend, LaporanSnapshot
from ui.customwindowtitlebar import ICON_PATHS, TitleBarIconConfig
from ui.laporan_penjualan import LaporanPenjualanWidget, LaporanPenjualanWindow
from util.helper.toast_helper import show_toast

logger = logging.getLogger(__name__)


class LaporanHelper(QObject):
    """Helper orkestrator yang menghubungkan LaporanPenjualanWidget dengan LaporanBackend.

    Signals:
        snapshot_applied: Dipancarkan setelah snapshot laporan diterapkan ke UI.
        export_succeeded: Dipancarkan saat ekspor berhasil membawa (format, path).
        error_occurred: Dipancarkan saat terjadi galat membawa (judul, pesan).
    """

    snapshot_applied = Signal(object)
    export_succeeded = Signal(str, str)
    error_occurred = Signal(str, str)

    def __init__(
        self,
        page: LaporanPenjualanWidget,
        db_path: Optional[str | Path] = None,
        enable_notifications: bool = True,
        auto_load: bool = True,
        parent: Optional[QObject] = None,
    ) -> None:
        """Menginisialisasi helper dan mengikat seluruh sinyal UI ke backend laporan.

        Args:
            page: Instance LaporanPenjualanWidget yang akan dihubungkan.
            db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
            enable_notifications: Aktifkan notifikasi toast untuk status ekspor dan galat.
            auto_load: Jika True, langsung memuat laporan awal sesuai preset aktif UI.
            parent: Objek induk QObject opsional.
        """
        super().__init__(parent or page)
        self.page: LaporanPenjualanWidget = page
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.enable_notifications: bool = enable_notifications
        self.backend: LaporanBackend = LaporanBackend(db_path=self.db_path, parent=self)

        self.page.filter_changed.connect(self._on_filter_changed)
        self.page.export_requested.connect(self._on_export_requested)
        self.backend.report_loaded.connect(self._apply_snapshot)
        self.backend.export_completed.connect(self._on_export_completed)
        self.backend.error_occurred.connect(self._on_backend_error)

        if auto_load:
            self.refresh()

    def refresh(self) -> Optional[LaporanSnapshot]:
        """Memuat ulang data laporan sesuai preset dan tanggal yang aktif pada UI.

        Returns:
            Objek LaporanSnapshot hasil pemuatan, atau None jika gagal.
        """
        preset_key = self.page.header_widget.current_preset()
        start_py: Optional[date] = None
        end_py: Optional[date] = None
        if preset_key == "custom":
            start_qdate = self.page.header_widget.start_date_edit.date()
            end_qdate = self.page.header_widget.end_date_edit.date()
            start_py = date(start_qdate.year(), start_qdate.month(), start_qdate.day())
            end_py = date(end_qdate.year(), end_qdate.month(), end_qdate.day())
        return self.backend.load_report(preset_key, start_py, end_py)

    def _on_filter_changed(
        self,
        preset_key: str,
        start_date: object,
        end_date: object,
    ) -> None:
        """Meneruskan perubahan filter periode dari UI ke backend."""
        start_py = start_date if isinstance(start_date, date) else None
        end_py = end_date if isinstance(end_date, date) else None
        self.backend.load_report(preset_key, start_py, end_py)

    def _apply_snapshot(self, snapshot: LaporanSnapshot) -> None:
        """Menerapkan seluruh data LaporanSnapshot ke komponen widget UI."""
        self.page.set_summary_data(snapshot.summary)
        self.page.set_last_updated(snapshot.generated_at_text)

        if not snapshot.has_transactions:
            self.page.set_empty_state("Tidak ada transaksi pada periode terpilih.")
        else:
            self.page.set_top_items_data(snapshot.top_items)
            self.page.set_service_comparison_data(snapshot.service_comparisons)
            self.page.set_trend_data(snapshot.trend_points)

        self.snapshot_applied.emit(snapshot)

    def _on_export_requested(self, export_format: str) -> None:
        """Menampilkan dialog simpan berkas dan memicu ekspor laporan pada backend."""
        fmt = export_format.strip().lower()
        if fmt == "pdf":
            title = "Simpan Laporan PDF"
            default_name = "laporan_penjualan_fifo.pdf"
            file_filter = "PDF Files (*.pdf)"
        else:
            title = "Simpan Laporan Excel"
            default_name = "laporan_penjualan_fifo.xlsx"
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
        """Menangani notifikasi saat ekspor laporan berhasil disimpan."""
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


def bind_laporan_backend(
    page: LaporanPenjualanWidget,
    db_path: Optional[str | Path] = None,
    enable_notifications: bool = True,
    auto_load: bool = True,
) -> LaporanHelper:
    """Mengikat instance LaporanPenjualanWidget ke LaporanBackend siap pakai.

    Args:
        page: Widget LaporanPenjualanWidget yang akan dihubungkan ke basis data.
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        auto_load: Muat data laporan awal secara otomatis setelah binding.

    Returns:
        Instance LaporanHelper yang sudah terhubung ke seluruh sinyal halaman.
    """
    helper = LaporanHelper(
        page=page,
        db_path=db_path,
        enable_notifications=enable_notifications,
        auto_load=auto_load,
        parent=page,
    )
    setattr(page, "_laporan_helper", helper)
    logger.info("LaporanHelper terhubung ke database: %s", helper.db_path)
    return helper


def create_connected_laporan_page(
    db_path: Optional[str | Path] = None,
    enable_notifications: bool = True,
    parent: Optional[QWidget] = None,
) -> LaporanPenjualanWidget:
    """Membuat LaporanPenjualanWidget baru sekaligus menghubungkannya ke backend.

    Args:
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        parent: Widget induk opsional.

    Returns:
        Instance LaporanPenjualanWidget siap didaftarkan ke MainShell.
    """
    page = LaporanPenjualanWidget(parent=parent)
    bind_laporan_backend(
        page=page,
        db_path=db_path,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return page


def create_connected_laporan_window(
    db_path: Optional[str | Path] = None,
    icon_config: Optional[TitleBarIconConfig] = None,
    enable_notifications: bool = True,
    parent: Optional[QWidget] = None,
) -> LaporanPenjualanWindow:
    """Membuat jendela mandiri LaporanPenjualanWindow yang terhubung ke backend.

    Args:
        db_path: Lokasi file database SQLite. Default memakai DEFAULT_DB_PATH.
        icon_config: Konfigurasi ikon custom title bar. Jika None, memakai ICON_PATHS.
        enable_notifications: Aktifkan notifikasi toast otomatis.
        parent: Widget induk opsional.

    Returns:
        Instance LaporanPenjualanWindow siap ditampilkan dengan data database asli.
    """
    resolved_icons = (
        icon_config
        if icon_config is not None
        else TitleBarIconConfig.from_dict(ICON_PATHS)
    )
    window = LaporanPenjualanWindow(icon_config=resolved_icons, parent=parent)
    bind_laporan_backend(
        page=window.page,
        db_path=db_path,
        enable_notifications=enable_notifications,
        auto_load=True,
    )
    return window
