"""Modul dialog mandiri untuk fitur Sisipkan Transaksi dengan tanggal manual.

Modul ini membungkus antarmuka DashboardPOS dalam mode tanggal transaksi manual
di dalam CustomDialog agar pengguna berwenang dapat menyisipkan transaksi
penjualan dengan tanggal dan waktu yang diatur secara manual tanpa mengganggu
sesi keranjang kasir pada halaman Dashboard utama.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from config import DEFAULT_DB_PATH
from util.core.dashboard_transaksi_helper import (
    DashboardTransaksiHelper,
    create_connected_dashboard,
)
from util.customdialog import CustomDialog, DialogTitleBarConfig

if TYPE_CHECKING:
    from core.system.printer import AsyncReceiptPrinter
    from core.transaksi_backend import TransactionResult
    from ui.dashboard_ui import DashboardPOS


class DialogSisipkanTransaksi(CustomDialog):
    """Dialog modal untuk menyisipkan transaksi penjualan dengan tanggal manual.

    Dialog ini memuat DashboardPOS yang terhubung penuh ke backend transaksi
    FIFO dan printer nota, namun tanpa sidebar serta dilengkapi pemilih
    tanggal dan waktu transaksi manual.

    Signals:
        transaction_inserted: Dipancarkan membawa objek TransactionResult setiap
            kali transaksi sisipan berhasil disimpan ke database.
    """

    transaction_inserted = Signal(object)

    def __init__(
        self,
        cashier_name: str = "KASIR",
        user_role: str = "ADMIN",
        db_path: str | Path | None = None,
        enable_notifications: bool = True,
        async_printer: AsyncReceiptPrinter | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi dialog Sisipkan Transaksi beserta dashboard terhubung.

        Args:
            cashier_name: Nama kasir atau pengguna aktif yang mencatat transaksi.
            user_role: Peran pengguna aktif untuk ditampilkan pada header transaksi.
            db_path: Path file database SQLite target. Default DEFAULT_DB_PATH.
            enable_notifications: Aktifkan popup notifikasi toast pada dashboard.
            async_printer: Orkestrator cetak nota asinkron opsional.
            parent: Widget induk opsional untuk pemusatan dialog.
        """
        titlebar_config = DialogTitleBarConfig(
            titlebar_color="#0F172A",
            title_text_color="#F8FAFC",
            border_color="#334155",
            background_color="#090D18",
            height=38,
        )
        super().__init__(parent=parent, titlebar_config=titlebar_config)
        self.setWindowTitle("Sisipkan Transaksi")
        self.setModal(True)

        self._db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.dashboard: DashboardPOS = create_connected_dashboard(
            user_name=cashier_name,
            user_role=user_role,
            db_path=self._db_path,
            parent=self.content_widget,
            enable_notifications=enable_notifications,
            async_printer=async_printer,
            allow_custom_date=True,
            show_sidebar=False,
        )
        self.helper: DashboardTransaksiHelper | None = getattr(
            self.dashboard,
            "_transaksi_helper",
            None,
        )

        self._setup_ui()
        self._connect_signals()
        self._configure_dimensions()

    def _setup_ui(self) -> None:
        """Menyusun tata letak dashboard sisipkan transaksi di dalam area konten dialog."""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.dashboard)
        self.setLayout(layout)

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal keberhasilan transaksi dari helper dashboard ke dialog."""
        if self.helper is not None:
            self.helper.sale_succeeded.connect(self._on_sale_succeeded)

    def _configure_dimensions(self) -> None:
        """Menetapkan ukuran dialog proporsional sesuai luas layar aktif."""
        target_width = 1240
        target_height = 740
        parent = self.parentWidget()
        screen = parent.screen() if parent is not None else QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            target_width = min(target_width, int(available.width() * 0.92))
            target_height = min(target_height, int(available.height() * 0.90))
        self.setMinimumSize(960, 700)
        self.resize(target_width, target_height)

    def _on_sale_succeeded(self, result: TransactionResult) -> None:
        """Meneruskan objek hasil transaksi ke pemanggil melalui sinyal transaction_inserted.

        Args:
            result: Objek TransactionResult yang baru saja tersimpan ke database.
        """
        self.transaction_inserted.emit(result)
