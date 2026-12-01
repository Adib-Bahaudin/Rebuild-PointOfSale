"""Dialog pembaruan wajib (Force Update) untuk aplikasi POS Barokah.

Modul ini menampilkan antarmuka pemblokiran modal saat ditemukan versi baru
yang wajib dipasang, baik melalui pembaruan otomatis Velopack maupun tautan
unduhan manual jika versi terpasang tertinggal terlalu jauh.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QCloseEvent, QDesktopServices, QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.updater_backend import (
    UpdateCheckResult,
    UpdateDownloadWorker,
    UpdateStatus,
    apply_update_and_restart,
)
from util.customdialog import CustomDialog

logger = logging.getLogger(__name__)


class DialogUpdateWajib(CustomDialog):
    """Dialog modal pembaruan wajib yang tidak dapat dilewati oleh pengguna.

    Menangani dua skenario utama:
        1. Auto-update wajib dengan unduhan langsung dan restart otomatis.
        2. Update manual wajib melalui GitHub Releases jika versi tertinggal jauh.
    """

    def __init__(
        self,
        result: UpdateCheckResult,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi dialog pembaruan wajib.

        Args:
            result: Objek UpdateCheckResult berisi informasi versi dan status.
            parent: Widget induk opsional.
        """
        super().__init__(parent=parent)
        self._result = result
        self._allow_close: bool = False
        self._download_worker: UpdateDownloadWorker | None = None
        self._is_manual_mode: bool = (
            result.status == UpdateStatus.MANUAL_UPDATE_REQUIRED
        )

        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setFixedWidth(480)
        self.setWindowTitle(
            "Pembaruan Manual Diperlukan"
            if self._is_manual_mode
            else "Pembaruan Wajib Tersedia"
        )

        self._status_badge: QLabel
        self._title_label: QLabel
        self._desc_label: QLabel
        self._version_box: QFrame
        self._progress_bar: QProgressBar
        self._progress_label: QLabel
        self._primary_btn: QPushButton
        self._exit_btn: QPushButton

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Menyusun tata letak dan komponen antarmuka dialog."""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(24, 22, 24, 22)
        main_layout.setSpacing(14)

        badge_text = (
            "VERSI TERTINGGAL JAUH"
            if self._is_manual_mode
            else "PEMBARUAN WAJIB"
        )
        self._status_badge = QLabel(badge_text, self)
        self._status_badge.setObjectName(
            "manualBadge" if self._is_manual_mode else "autoBadge"
        )
        self._status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_badge.setFixedHeight(26)

        badge_row = QHBoxLayout()
        badge_row.setContentsMargins(0, 0, 0, 0)
        badge_row.addWidget(self._status_badge)
        badge_row.addStretch()

        title_text = (
            "Unduh Ulang Versi Terbaru Secara Manual"
            if self._is_manual_mode
            else "Versi Baru BarokahPOS Siap Dipasang"
        )
        self._title_label = QLabel(title_text, self)
        self._title_label.setObjectName("updateTitle")
        self._title_label.setWordWrap(True)

        desc_text = (
            "Versi aplikasi yang terpasang saat ini sudah tertinggal terlalu jauh "
            "dari rilis terbaru. Demi keamanan data transaksi dan kompatibilitas "
            "database, silakan unduh dan pasang installer terbaru secara manual "
            "melalui halaman GitHub Releases."
            if self._is_manual_mode
            else "Pembaruan ini bersifat wajib agar aplikasi tetap sinkron dan "
            "mendapatkan perbaikan keamanan terbaru. Database serta data transaksi "
            "Anda akan tetap aman selama proses pembaruan berlangsung."
        )
        self._desc_label = QLabel(desc_text, self)
        self._desc_label.setObjectName("updateDescription")
        self._desc_label.setWordWrap(True)

        self._version_box = QFrame(self)
        self._version_box.setObjectName("versionCard")
        version_layout = QHBoxLayout(self._version_box)
        version_layout.setContentsMargins(16, 12, 16, 12)
        version_layout.setSpacing(12)

        current_col = self._build_version_column(
            "Versi Terpasang",
            f"v{self._result.current_version}",
            "currentVersionValue",
        )
        arrow_label = QLabel("→", self._version_box)
        arrow_label.setObjectName("versionArrow")
        arrow_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        target_col = self._build_version_column(
            "Versi Terbaru",
            f"v{self._result.target_version}",
            "targetVersionValue",
        )

        version_layout.addLayout(current_col, 1)
        version_layout.addWidget(arrow_label)
        version_layout.addLayout(target_col, 1)

        self._progress_label = QLabel("", self)
        self._progress_label.setObjectName("progressStatusLabel")
        self._progress_label.setWordWrap(True)
        self._progress_label.hide()

        self._progress_bar = QProgressBar(self)
        self._progress_bar.setObjectName("updateProgressBar")
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFixedHeight(20)
        self._progress_bar.hide()

        button_row = QHBoxLayout()
        button_row.setSpacing(10)

        self._exit_btn = QPushButton("Keluar Aplikasi", self)
        self._exit_btn.setObjectName("exitButton")
        self._exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._exit_btn.setFixedHeight(38)

        primary_text = (
            "Buka Halaman Unduhan"
            if self._is_manual_mode
            else "Unduh & Pasang Sekarang"
        )
        self._primary_btn = QPushButton(primary_text, self)
        self._primary_btn.setObjectName(
            "manualActionButton" if self._is_manual_mode else "primaryActionButton"
        )
        self._primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._primary_btn.setFixedHeight(38)

        button_row.addWidget(self._exit_btn, 1)
        button_row.addWidget(self._primary_btn, 2)

        main_layout.addLayout(badge_row)
        main_layout.addWidget(self._title_label)
        main_layout.addWidget(self._desc_label)
        main_layout.addWidget(self._version_box)
        main_layout.addWidget(self._progress_label)
        main_layout.addWidget(self._progress_bar)
        main_layout.addSpacing(4)
        main_layout.addLayout(button_row)

        self.setLayout(main_layout)

    def _build_version_column(
        self,
        caption: str,
        version_text: str,
        value_object_name: str,
    ) -> QVBoxLayout:
        """Membuat kolom tampilan label dan nomor versi.

        Args:
            caption: Keterangan di atas nomor versi.
            version_text: Teks nomor versi yang ditampilkan.
            value_object_name: Nama objek QSS untuk label nilai versi.

        Returns:
            Objek QVBoxLayout berisi label keterangan dan nilai versi.
        """
        col = QVBoxLayout()
        col.setSpacing(2)

        caption_label = QLabel(caption, self._version_box)
        caption_label.setObjectName("versionCaption")
        caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        value_label = QLabel(version_text, self._version_box)
        value_label.setObjectName(value_object_name)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        col.addWidget(caption_label)
        col.addWidget(value_label)
        return col

    def _apply_styles(self) -> None:
        """Menerapkan lembar gaya QSS konsisten dengan tema gelap aplikasi."""
        self.content_widget.setStyleSheet(
            """
            QWidget#CustomDialogContent {
                background-color: #181825;
            }
            QLabel#autoBadge {
                background-color: rgba(59, 130, 246, 0.18);
                color: #60A5FA;
                border: 1px solid rgba(96, 165, 250, 0.4);
                border-radius: 6px;
                padding: 0px 10px;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }
            QLabel#manualBadge {
                background-color: rgba(243, 139, 168, 0.18);
                color: #F38BA8;
                border: 1px solid rgba(243, 139, 168, 0.45);
                border-radius: 6px;
                padding: 0px 10px;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }
            QLabel#updateTitle {
                color: #CDD6F4;
                font-size: 17px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#updateDescription {
                color: #A6ADC8;
                font-size: 13px;
                line-height: 1.45;
                background: transparent;
            }
            QFrame#versionCard {
                background-color: #11111B;
                border: 1px solid #313244;
                border-radius: 8px;
            }
            QLabel#versionCaption {
                color: #6C7086;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            QLabel#currentVersionValue {
                color: #BAC2DE;
                font-size: 16px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#targetVersionValue {
                color: #A6E3A1;
                font-size: 16px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#versionArrow {
                color: #585B70;
                font-size: 18px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#progressStatusLabel {
                color: #9399B2;
                font-size: 12px;
                background: transparent;
            }
            QProgressBar#updateProgressBar {
                background-color: #11111B;
                border: 1px solid #313244;
                border-radius: 6px;
                color: #CDD6F4;
                font-size: 11px;
                font-weight: 700;
                text-align: center;
            }
            QProgressBar#updateProgressBar::chunk {
                background-color: #3B82F6;
                border-radius: 5px;
            }
            QPushButton#primaryActionButton {
                background-color: #3B82F6;
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 700;
                padding: 0px 16px;
            }
            QPushButton#primaryActionButton:hover {
                background-color: #2563EB;
            }
            QPushButton#primaryActionButton:pressed {
                background-color: #1D4ED8;
            }
            QPushButton#primaryActionButton:disabled {
                background-color: #313244;
                color: #6C7086;
            }
            QPushButton#manualActionButton {
                background-color: #F38BA8;
                color: #11111B;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 700;
                padding: 0px 16px;
            }
            QPushButton#manualActionButton:hover {
                background-color: #EBA0AC;
            }
            QPushButton#manualActionButton:pressed {
                background-color: #D20F39;
                color: #FFFFFF;
            }
            QPushButton#exitButton {
                background-color: #313244;
                color: #CDD6F4;
                border: 1px solid #45475A;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 600;
                padding: 0px 14px;
            }
            QPushButton#exitButton:hover {
                background-color: #45475A;
            }
            QPushButton#exitButton:pressed {
                background-color: #585B70;
            }
            QPushButton#exitButton:disabled {
                background-color: #1E1E2E;
                color: #585B70;
            }
            """
        )

    def _connect_signals(self) -> None:
        """Menghubungkan sinyal tombol ke slot aksi masing-masing."""
        self._exit_btn.clicked.connect(self._handle_exit_application)
        if self._is_manual_mode:
            self._primary_btn.clicked.connect(self._handle_open_manual_download)
        else:
            self._primary_btn.clicked.connect(self._handle_start_auto_update)

    def _handle_open_manual_download(self) -> None:
        """Membuka halaman GitHub Releases di browser bawaan sistem."""
        opened = QDesktopServices.openUrl(QUrl(self._result.manual_url))
        self._progress_label.show()
        if opened:
            self._progress_label.setText(
                "Halaman unduhan telah dibuka di browser. Tutup aplikasi ini "
                "lalu jalankan installer terbaru yang telah diunduh."
            )
        else:
            self._progress_label.setText(
                f"Gagal membuka browser otomatis. Buka tautan ini secara manual: "
                f"{self._result.manual_url}"
            )

    def _handle_start_auto_update(self) -> None:
        """Memulai pengunduhan paket pembaruan Velopack di latar belakang."""
        if self._result.update_info is None:
            self._on_download_failed("Metadata pembaruan Velopack tidak tersedia.")
            return

        self._primary_btn.setEnabled(False)
        self._exit_btn.setEnabled(False)
        self._primary_btn.setText("Mengunduh Pembaruan...")
        self._progress_label.setText("Menghubungkan ke server rilis...")
        self._progress_label.show()
        self._progress_bar.setValue(0)
        self._progress_bar.show()

        worker = UpdateDownloadWorker(
            update_info=self._result.update_info,
            parent=self,
        )
        worker.progress_changed.connect(self._on_download_progress)
        worker.download_finished.connect(self._on_download_finished)
        worker.download_failed.connect(self._on_download_failed)
        worker.finished.connect(worker.deleteLater)
        self._download_worker = worker
        worker.start()

    def _on_download_progress(self, percent: int) -> None:
        """Memperbarui bar progres dan status teks selama pengunduhan.

        Args:
            percent: Persentase progres unduhan dari 0 hingga 100.
        """
        self._progress_bar.setValue(percent)
        self._progress_label.setText(f"Mengunduh paket pembaruan... {percent}%")

    def _on_download_finished(self) -> None:
        """Menerapkan pembaruan dan memulai ulang aplikasi setelah unduhan selesai."""
        self._progress_label.setText(
            "Unduhan selesai. Menerapkan pembaruan dan memulai ulang aplikasi..."
        )
        if self._result.update_info is None:
            self._on_download_failed("Objek pembaruan hilang setelah unduhan.")
            return

        try:
            self._allow_close = True
            apply_update_and_restart(self._result.update_info)
            self.accept()
            app = QApplication.instance()
            if app is not None:
                app.quit()
        except Exception as exc:
            self._allow_close = False
            logger.exception("Gagal menerapkan pembaruan Velopack.")
            self._on_download_failed(f"Gagal memasang pembaruan: {exc}")

    def _on_download_failed(self, error_message: str) -> None:
        """Menampilkan pesan kesalahan unduhan dan mengizinkan percobaan ulang.

        Args:
            error_message: Detail kesalahan yang terjadi selama proses pembaruan.
        """
        self._download_worker = None
        self._progress_label.setText(
            f"Pembaruan gagal: {error_message}. Periksa koneksi internet lalu coba lagi."
        )
        self._progress_label.show()
        self._primary_btn.setText("Coba Unduh Lagi")
        self._primary_btn.setEnabled(True)
        self._exit_btn.setEnabled(True)

    def _handle_exit_application(self) -> None:
        """Menutup dialog dan menghentikan seluruh aplikasi secara bersih."""
        self._allow_close = True
        self.accept()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def reject(self) -> None:
        """Mencegah penutupan dialog melalui tombol tutup title bar."""
        if self._allow_close:
            super().reject()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Mengabaikan tombol Escape agar dialog pembaruan wajib tidak tertutup.

        Args:
            event: Event penekanan tombol papan ketik.
        """
        if event.key() == Qt.Key.Key_Escape:
            event.ignore()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Memblokir event penutupan jendela kecuali diizinkan secara eksplisit.

        Args:
            event: Event penutupan jendela Qt.
        """
        if not self._allow_close:
            event.ignore()
            return
        super().closeEvent(event)