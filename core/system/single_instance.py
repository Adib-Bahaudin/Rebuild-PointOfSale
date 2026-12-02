"""Utilitas penjaga instans tunggal (single-instance) untuk aplikasi POS.

Modul ini memastikan hanya satu instans aplikasi yang dapat berjalan pada waktu
yang bersamaan menggunakan kombinasi QLockFile dan QLocalServer. Jika instans
baru dijalankan saat instans utama sudah aktif, instans baru akan mengirim sinyal
aktivasi agar jendela aplikasi yang sudah terbuka ditampilkan ke depan lalu keluar.
"""

from __future__ import annotations

import ctypes
import logging
import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QObject, Qt, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QWidget

logger = logging.getLogger(__name__)

_ACTIVATE_PAYLOAD = b"ACTIVATE\n"


def bring_window_to_front(window: QWidget) -> None:
    """Menampilkan dan memfokuskan jendela aplikasi ke lapisan paling depan.

    Args:
        window: Objek jendela Qt yang ingin diaktifkan dan difokuskan.
    """
    if window.isMinimized():
        window.showNormal()
    elif not window.isVisible():
        window.show()

    window.setWindowState(
        (window.windowState() & ~Qt.WindowState.WindowMinimized)
        | Qt.WindowState.WindowActive
    )
    window.raise_()
    window.activateWindow()

    if sys.platform == "win32":
        try:
            hwnd = int(window.winId())
            user32 = ctypes.windll.user32
            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
        except (AttributeError, OSError, ValueError):
            pass


class SingleInstanceGuard(QObject):
    """Penjaga agar aplikasi hanya dapat dijalankan dalam satu instans."""

    activation_requested = Signal()

    def __init__(
        self,
        app_key: str,
        lock_dir: Path,
        parent: QObject | None = None,
    ) -> None:
        """Menginisialisasi penjaga instans tunggal.

        Args:
            app_key: Pengidentifikasi unik aplikasi untuk nama server IPC dan lock file.
            lock_dir: Direktori tempat file lock disimpan.
            parent: Objek induk Qt opsional.
        """
        super().__init__(parent)
        self._server_name = f"{app_key}_SingleInstance"
        lock_dir.mkdir(parents=True, exist_ok=True)
        self._lock_file = QLockFile(str(lock_dir / f"{app_key}.lock"))
        self._lock_file.setStaleLockTime(0)
        self._server: QLocalServer | None = None
        self._is_primary = False

    @property
    def is_primary(self) -> bool:
        """Mengembalikan True jika proses ini adalah instans utama yang aktif."""
        return self._is_primary

    def try_acquire(self) -> bool:
        """Mencoba memperoleh kunci instans tunggal.

        Jika instans lain sudah berjalan, fungsi ini akan mengirim permintaan
        aktivasi ke instans yang aktif dan mengembalikan False.

        Returns:
            bool: True jika instans ini berhasil menjadi instans utama,
                False jika instans lain sudah berjalan.
        """
        if not self._lock_file.tryLock(100):
            self._notify_existing_instance()
            return False

        self._server = QLocalServer(self)
        QLocalServer.removeServer(self._server_name)
        if not self._server.listen(self._server_name):
            logger.warning(
                "Gagal memulai QLocalServer '%s': %s",
                self._server_name,
                self._server.errorString(),
            )
        else:
            self._server.newConnection.connect(self._on_new_connection)

        self._is_primary = True
        return True

    def release(self) -> None:
        """Melepaskan server IPC dan lock file saat aplikasi ditutup."""
        if self._server is not None:
            self._server.close()
            self._server = None
        if self._is_primary:
            self._lock_file.unlock()
            self._is_primary = False

    def _notify_existing_instance(self) -> None:
        """Mengirim sinyal aktivasi ke instans aplikasi yang sudah berjalan."""
        if sys.platform == "win32":
            try:
                # Izinkan proses instans utama mengambil fokus foreground Windows.
                ctypes.windll.user32.AllowSetForegroundWindow(-1)
            except (AttributeError, OSError):
                pass

        socket = QLocalSocket(self)
        socket.connectToServer(self._server_name)
        if not socket.waitForConnected(500):
            logger.info(
                "Instans aplikasi sudah berjalan namun server IPC tidak merespons."
            )
            return

        socket.write(_ACTIVATE_PAYLOAD)
        socket.flush()
        socket.waitForBytesWritten(500)
        socket.disconnectFromServer()

    def _on_new_connection(self) -> None:
        """Menangani koneksi masuk dari instans baru yang mencoba dijalankan."""
        if self._server is None:
            return

        while self._server.hasPendingConnections():
            socket = self._server.nextPendingConnection()
            if socket is None:
                continue

            if socket.bytesAvailable() == 0:
                socket.waitForReadyRead(100)
            payload = bytes(socket.readAll().data()).strip()
            socket.disconnectFromServer()
            socket.deleteLater()

            if not payload or payload == _ACTIVATE_PAYLOAD.strip():
                logger.info(
                    "Menerima permintaan aktivasi dari instans baru; memfokuskan jendela."
                )
                self.activation_requested.emit()
