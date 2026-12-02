"""Modul bridging antara frontend PengaturanUserPage dan layanan backend pengguna.

Modul ini menyediakan controller penghubung sinyal-slot, pemetaan DTO backend
ke model tampilan UI, otorisasi akses Super User, serta worker QThread untuk
operasi backup dan restore database terenkripsi.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal

from PySide6.QtCore import QObject, QThread, Qt, Signal, Slot
from PySide6.QtWidgets import QDialog, QWidget

from config import DEFAULT_DB_PATH
from core.system.backup_backend import BackupRestoreResult, DatabaseBackupService
from core.user_backend import (
    LockoutStatusData,
    LoginLogData,
    SecuritySettingsData,
    UserBackendService,
    UserData,
)
from ui.pengaturan_user import (
    LockoutStatusRecord,
    LoginLogRecord,
    PengaturanUserPage,
    SecuritySettingsRecord,
    UserRecord,
)
from util.helper.toast_helper import show_toast
from ui.dialog.dialogbackuprestore import DialogBackupRestore
from ui.dialog.dialogkonfirmasihapus import DialogKonfirmasiHapus
from ui.dialog.dialogtambahedituser import DialogTambahEditUser
from ui.dialog.dialogubahkunciuser import (
    DialogUbahKunciUser,
    DialogVerifikasiSuperUser,
)

logger = logging.getLogger(__name__)


def _to_user_record(data: UserData) -> UserRecord:
    """Mengonversi DTO UserData backend menjadi UserRecord untuk tabel UI.

    Args:
        data: Objek UserData dari UserBackendService.

    Returns:
        Objek UserRecord siap pakai untuk PengaturanUserPage.
    """
    return UserRecord(
        user_id=data.user_id,
        name=data.name,
        role=data.role,
        is_active=data.is_active,
        created_at=data.created_at,
        updated_at=data.updated_at,
    )


def _to_security_record(data: SecuritySettingsData) -> SecuritySettingsRecord:
    """Mengonversi DTO SecuritySettingsData menjadi SecuritySettingsRecord UI.

    Args:
        data: Objek SecuritySettingsData dari UserBackendService.

    Returns:
        Objek SecuritySettingsRecord siap pakai untuk panel keamanan.
    """
    return SecuritySettingsRecord(
        max_failed_attempts=data.max_failed_attempts,
        base_lockout_seconds=data.base_lockout_seconds,
    )


def _to_lockout_record(data: LockoutStatusData) -> LockoutStatusRecord:
    """Mengonversi DTO LockoutStatusData menjadi LockoutStatusRecord UI.

    Args:
        data: Objek LockoutStatusData dari UserBackendService.

    Returns:
        Objek LockoutStatusRecord siap pakai untuk panel keamanan.
    """
    return LockoutStatusRecord(
        failed_attempts=data.failed_attempts,
        lock_count=data.lock_count,
        locked_until=data.locked_until,
        last_failed_at=data.last_failed_at,
    )


def _to_login_log_record(data: LoginLogData) -> LoginLogRecord:
    """Mengonversi DTO LoginLogData menjadi LoginLogRecord untuk tabel log UI.

    Args:
        data: Objek LoginLogData dari UserBackendService.

    Returns:
        Objek LoginLogRecord siap pakai untuk panel riwayat login.
    """
    return LoginLogRecord(
        log_id=data.log_id,
        user_id=data.user_id,
        user_name=data.user_name,
        status=data.status,
        created_at=data.created_at,
    )


class _BackupRestoreWorker(QObject):
    """Worker latar belakang untuk menjalankan backup atau restore tanpa memblokir UI.

    Attributes:
        completed: Sinyal yang memancarkan nama operasi dan objek BackupRestoreResult.
    """

    completed = Signal(str, object)

    def __init__(
        self,
        backup_service: DatabaseBackupService,
        operation: Literal["backup", "restore"],
        file_path: Path,
        password: str,
    ) -> None:
        """Menginisialisasi instance _BackupRestoreWorker.

        Args:
            backup_service: Instance layanan DatabaseBackupService.
            operation: Jenis operasi ('backup' atau 'restore').
            file_path: Path file tujuan backup atau sumber restore.
            password: Password superuser untuk enkripsi atau dekripsi.
        """
        super().__init__()
        self._backup_service = backup_service
        self._operation = operation
        self._file_path = file_path
        self._password = password

    @Slot()
    def run(self) -> None:
        """Menjalankan proses backup atau restore pada thread terpisah."""
        if self._operation == "backup":
            result = self._backup_service.create_encrypted_backup(
                self._file_path,
                self._password,
            )
        else:
            result = self._backup_service.restore_encrypted_backup(
                self._file_path,
                self._password,
            )
        self.completed.emit(self._operation, result)


class PengaturanUserController(QObject):
    """Controller bridging antara PengaturanUserPage, UserBackendService, dan Backup.

    Attributes:
        database_restored: Sinyal dipancarkan setelah restore database sukses
            agar aplikasi induk dapat memicu muat ulang atau restart sesi.
    """

    database_restored = Signal()

    def __init__(
        self,
        page: PengaturanUserPage,
        user_backend: UserBackendService,
        backup_backend: DatabaseBackupService,
        current_user_id: int | None = None,
        current_user_role: str = "",
    ) -> None:
        """Menginisialisasi controller dan menghubungkan seluruh sinyal halaman.

        Args:
            page: Instance frontend PengaturanUserPage.
            user_backend: Instance layanan backend manajemen pengguna.
            backup_backend: Instance layanan backend backup dan restore database.
            current_user_id: ID pengguna yang sedang login.
            current_user_role: Peran pengguna yang sedang login.
        """
        super().__init__(page)
        self._page = page
        self._user_backend = user_backend
        self._backup_backend = backup_backend
        self._current_user_id = current_user_id
        self._is_authorized = current_user_role.strip().upper() == "SUPERUSER"

        self._worker_thread: QThread | None = None
        self._worker: _BackupRestoreWorker | None = None

        self._connect_page_signals()
        self._apply_access_state()

    def _connect_page_signals(self) -> None:
        """Menghubungkan seluruh sinyal UI dari PengaturanUserPage ke slot controller."""
        self._page.add_user_requested.connect(self._handle_add_user_requested)
        self._page.edit_user_requested.connect(self._handle_edit_user_requested)
        self._page.reset_user_key_requested.connect(
            self._handle_reset_user_key_requested
        )
        self._page.toggle_user_status_requested.connect(
            self.submit_toggle_user_status
        )
        self._page.delete_user_requested.connect(
            self._handle_delete_user_requested
        )
        self._page.refresh_users_requested.connect(self.refresh_users)

        self._page.backup_database_requested.connect(
            self._handle_backup_database_requested
        )
        self._page.restore_database_requested.connect(
            self._handle_restore_database_requested
        )

        self._page.save_security_settings_requested.connect(
            self.submit_save_security_settings
        )
        self._page.reset_lockout_requested.connect(self.submit_reset_lockout)

        self._page.refresh_logs_requested.connect(self.refresh_logs)
        self._page.clear_logs_requested.connect(self._handle_clear_logs_requested)
        self._page.superuser_reauth_requested.connect(
            self._handle_superuser_reauth_requested
        )

    def _resolve_toast_parent(self) -> QWidget:
        """Menentukan jendela induk yang tepat untuk menampilkan notifikasi toast.

        Returns:
            Widget jendela utama tempat halaman berada.
        """
        top_window = self._page.window()
        return top_window if top_window is not None else self._page

    def _notify(
        self,
        title: str,
        message: str,
        *,
        is_success: bool = True,
        duration_ms: int = 3500,
    ) -> None:
        """Menampilkan notifikasi toast standar aplikasi di atas jendela aktif.

        Args:
            title: Judul notifikasi toast.
            message: Pesan isi notifikasi.
            is_success: True untuk tampilan sukses, False untuk peringatan atau eror.
            duration_ms: Durasi tampilan toast dalam milidetik.
        """
        show_toast(
            parent=self._resolve_toast_parent(),
            title=title,
            message=message,
            is_success=is_success,
            duration_ms=duration_ms,
            border_radius=5,
        )

    def _apply_access_state(self) -> None:
        """Menerapkan status kunci halaman dan memuat data jika otorisasi valid."""
        self._page.set_superuser_access(self._is_authorized)
        if self._is_authorized:
            self.refresh_all()

    def _ensure_authorized(self) -> bool:
        """Memastikan aksi hanya dapat dieksekusi oleh sesi SUPERUSER terotorisasi.

        Returns:
            True jika terotorisasi, False sambil menampilkan peringatan jika tidak.
        """
        if self._is_authorized:
            return True
        self._notify(
            "Akses Ditolak",
            "Tindakan ini hanya diizinkan untuk akun SUPERUSER.",
            is_success=False,
        )
        return False

    def refresh_all(self) -> None:
        """Memuat ulang seluruh data pengguna, kebijakan keamanan, lockout, dan log."""
        if not self._is_authorized:
            return
        self.refresh_users()
        self.refresh_security_and_lockout()
        self.refresh_logs()

    def refresh_users(self) -> None:
        """Mengambil daftar pengguna terbaru dari backend dan mengirimnya ke UI."""
        if not self._is_authorized:
            return
        users = [_to_user_record(item) for item in self._user_backend.get_all_users()]
        self._page.set_users_data(users)

    def refresh_security_and_lockout(self) -> None:
        """Mengambil pengaturan keamanan serta status lockout terbaru untuk UI."""
        if not self._is_authorized:
            return
        settings = _to_security_record(self._user_backend.get_security_settings())
        lockout = _to_lockout_record(self._user_backend.get_lockout_status())
        self._page.set_security_settings(settings)
        self._page.set_lockout_status(lockout)

    def refresh_logs(self) -> None:
        """Mengambil catatan riwayat login terbaru dari backend dan mengirimnya ke UI."""
        if not self._is_authorized:
            return
        logs = [
            _to_login_log_record(item)
            for item in self._user_backend.get_login_logs()
        ]
        self._page.set_login_logs(logs)

    def submit_create_user(
        self,
        name: str,
        role: str,
        access_key: str,
    ) -> bool:
        """Meneruskan permintaan pembuatan pengguna baru dari dialog ke backend.

        Args:
            name: Nama akun pengguna baru.
            role: Peran pengguna baru.
            access_key: Kunci akses login plaintext.

        Returns:
            True jika pengguna berhasil dibuat, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.create_user(name, role, access_key)
        self._notify(
            "Tambah Pengguna" if result.is_success else "Gagal Menambah Pengguna",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_users()
        return result.is_success

    def submit_update_user(
        self,
        user_id: int,
        name: str,
        role: str,
    ) -> bool:
        """Meneruskan permintaan pembaruan data pengguna dari dialog ke backend.

        Args:
            user_id: Identitas unik pengguna target.
            name: Nama pengguna terbaru.
            role: Peran pengguna terbaru.

        Returns:
            True jika pembaruan berhasil, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.update_user(user_id, name, role)
        self._notify(
            "Perbarui Pengguna" if result.is_success else "Gagal Memperbarui",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_users()
        return result.is_success

    def submit_reset_user_key(self, user_id: int, new_access_key: str) -> bool:
        """Meneruskan permintaan perubahan kunci akses pengguna ke backend.

        Args:
            user_id: Identitas unik pengguna target.
            new_access_key: Kunci akses baru plaintext.

        Returns:
            True jika kunci berhasil diubah, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.reset_user_key(user_id, new_access_key)
        self._notify(
            "Ubah Kunci Akses" if result.is_success else "Gagal Mengubah Kunci",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_users()
        return result.is_success

    def submit_toggle_user_status(self, user_id: int, is_active: bool) -> bool:
        """Mengubah status aktif pengguna dan langsung menyegarkan tabel UI.

        Args:
            user_id: Identitas unik pengguna target.
            is_active: Status aktif baru yang diinginkan.

        Returns:
            True jika status berhasil diperbarui, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.set_user_active_status(
            user_id,
            is_active,
            actor_user_id=self._current_user_id,
        )
        self._notify(
            "Status Pengguna" if result.is_success else "Gagal Mengubah Status",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_users()
        return result.is_success

    def submit_delete_user(self, user_id: int) -> bool:
        """Menghapus pengguna setelah dikonfirmasi melalui dialog.

        Args:
            user_id: Identitas unik pengguna yang akan dihapus.

        Returns:
            True jika pengguna berhasil dihapus, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.delete_user(
            user_id,
            actor_user_id=self._current_user_id,
        )
        self._notify(
            "Hapus Pengguna" if result.is_success else "Gagal Menghapus",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_users()
            self.refresh_logs()
        return result.is_success

    def submit_save_security_settings(
        self,
        max_failed_attempts: int,
        base_lockout_seconds: int,
    ) -> bool:
        """Menyimpan kebijakan penguncian login baru dari tab Keamanan ke backend.

        Args:
            max_failed_attempts: Batas maksimum kegagalan login.
            base_lockout_seconds: Durasi dasar penguncian dalam detik.

        Returns:
            True jika berhasil disimpan, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.update_security_settings(
            max_failed_attempts,
            base_lockout_seconds,
        )
        self._notify(
            "Pengaturan Keamanan" if result.is_success else "Gagal Menyimpan",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_security_and_lockout()
        return result.is_success

    def submit_reset_lockout(self) -> bool:
        """Mereset status penguncian global dan menyegarkan tampilan kartu keamanan.

        Returns:
            True jika reset berhasil, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.reset_lockout()
        self._notify(
            "Reset Penguncian" if result.is_success else "Gagal Mereset",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_security_and_lockout()
        return result.is_success

    def submit_clear_logs(self) -> bool:
        """Menghapus seluruh catatan riwayat login setelah konfirmasi dialog.

        Returns:
            True jika riwayat berhasil dibersihkan, False jika gagal.
        """
        if not self._ensure_authorized():
            return False
        result = self._user_backend.clear_login_logs()
        self._notify(
            "Riwayat Login" if result.is_success else "Gagal Membersihkan Log",
            result.message,
            is_success=result.is_success,
        )
        if result.is_success:
            self.refresh_logs()
        return result.is_success

    def submit_superuser_reauth(self, access_key: str) -> bool:
        """Memverifikasi kunci akses Super User untuk membuka halaman terkunci.

        Args:
            access_key: Kunci akses plaintext yang dimasukkan melalui dialog verifikasi.

        Returns:
            True jika verifikasi berhasil dan halaman dibuka, False jika gagal.
        """
        if self._user_backend.verify_superuser_key(access_key):
            self._is_authorized = True
            self._apply_access_state()
            self._notify(
                "Akses Dibuka",
                "Verifikasi Super User berhasil.",
                is_success=True,
            )
            return True

        self._notify(
            "Verifikasi Gagal",
            "Kunci akses Super User tidak valid.",
            is_success=False,
        )
        return False

    def execute_backup(
        self,
        backup_path: str | Path,
        superuser_password: str,
    ) -> None:
        """Menjalankan proses backup database terenkripsi di thread latar belakang.

        Args:
            backup_path: Lokasi file tujuan backup.
            superuser_password: Password superuser untuk otorisasi dan enkripsi.
        """
        if not self._ensure_authorized():
            return
        self._start_backup_worker("backup", Path(backup_path), superuser_password)

    def execute_restore(
        self,
        backup_path: str | Path,
        backup_password: str,
    ) -> None:
        """Menjalankan proses restore database terenkripsi di thread latar belakang.

        Args:
            backup_path: Lokasi file backup terenkripsi yang akan dipulihkan.
            backup_password: Password superuser yang digunakan saat backup dibuat.
        """
        if not self._ensure_authorized():
            return
        self._start_backup_worker("restore", Path(backup_path), backup_password)

    def _start_backup_worker(
        self,
        operation: Literal["backup", "restore"],
        file_path: Path,
        password: str,
    ) -> None:
        """Membuat QThread dan menjalankan worker backup atau restore secara aman.

        Args:
            operation: Jenis operasi ('backup' atau 'restore').
            file_path: Lokasi file backup terkait.
            password: Password superuser untuk proses kriptografi.
        """
        if self._worker_thread is not None:
            self._notify(
                "Proses Berjalan",
                "Operasi backup atau restore lain sedang diproses.",
                is_success=False,
            )
            return

        self._page.set_backup_busy(True)
        thread = QThread(self)
        worker = _BackupRestoreWorker(
            self._backup_backend,
            operation,
            file_path,
            password,
        )
        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        worker.completed.connect(
            self._on_backup_worker_completed,
            Qt.ConnectionType.QueuedConnection,
        )
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_worker_references)

        self._worker_thread = thread
        self._worker = worker
        thread.start()

    @Slot(str, object)
    def _on_backup_worker_completed(
        self,
        operation: str,
        result: object,
    ) -> None:
        """Menangani hasil eksekusi worker backup atau restore pada thread UI utama.

        Args:
            operation: Jenis operasi yang baru selesai dijalankan ('backup' atau 'restore').
            result: Objek hasil BackupRestoreResult dari worker.
        """
        if self._worker_thread is not None:
            self._worker_thread.quit()
        self._page.set_backup_busy(False)

        if not isinstance(result, BackupRestoreResult):
            return

        title = (
            "Backup Database"
            if operation == "backup"
            else "Restore Database"
        )
        self._notify(title, result.message, is_success=result.is_success)

        if operation == "restore" and result.is_success:
            self.refresh_all()
            self.database_restored.emit()

    @Slot()
    def _clear_worker_references(self) -> None:
        """Membersihkan referensi internal thread dan worker setelah selesai."""
        self._worker_thread = None
        self._worker = None

    def _handle_add_user_requested(self) -> None:
        """Membuka dialog tambah pengguna lalu mengirim hasil input ke backend."""
        if not self._ensure_authorized():
            return
        dialog = DialogTambahEditUser(parent=self._resolve_toast_parent())
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            payload = dialog.get_payload()
            if payload is not None:
                self.submit_create_user(
                    payload.name,
                    payload.role,
                    payload.access_key,
                )

    def _handle_edit_user_requested(self, user_id: int) -> None:
        """Membuka dialog edit profil pengguna berdasarkan ID terpilih.

        Args:
            user_id: Identitas unik pengguna yang akan diubah.
        """
        if not self._ensure_authorized():
            return
        user_data = self._user_backend.get_user_by_id(user_id)
        if user_data is None:
            self._notify(
                "Pengguna Tidak Ditemukan",
                "Data pengguna tidak tersedia atau sudah dihapus.",
                is_success=False,
            )
            self.refresh_users()
            return

        dialog = DialogTambahEditUser(
            existing_user=_to_user_record(user_data),
            parent=self._resolve_toast_parent(),
        )
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            payload = dialog.get_payload()
            if payload is not None:
                self.submit_update_user(user_id, payload.name, payload.role)

    def _handle_reset_user_key_requested(self, user_id: int) -> None:
        """Membuka dialog ubah kunci akses untuk pengguna terpilih.

        Args:
            user_id: Identitas unik pengguna target.
        """
        if not self._ensure_authorized():
            return
        user_data = self._user_backend.get_user_by_id(user_id)
        if user_data is None:
            self._notify(
                "Pengguna Tidak Ditemukan",
                "Data pengguna tidak tersedia atau sudah dihapus.",
                is_success=False,
            )
            self.refresh_users()
            return

        dialog = DialogUbahKunciUser(
            user_name=user_data.name,
            user_role=user_data.role,
            parent=self._resolve_toast_parent(),
        )
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            self.submit_reset_user_key(user_id, dialog.get_new_key())

    def _handle_delete_user_requested(self, user_id: int) -> None:
        """Membuka dialog konfirmasi sebelum menghapus akun pengguna permanen.

        Args:
            user_id: Identitas unik pengguna yang akan dihapus.
        """
        if not self._ensure_authorized():
            return
        user_data = self._user_backend.get_user_by_id(user_id)
        if user_data is None:
            self._notify(
                "Pengguna Tidak Ditemukan",
                "Data pengguna tidak tersedia atau sudah dihapus.",
                is_success=False,
            )
            self.refresh_users()
            return

        dialog = DialogKonfirmasiHapus(
            title="Konfirmasi Hapus Pengguna",
            headline=f"Hapus akun '{user_data.name}' ({user_data.role})?",
            description=(
                "Akun ini akan dihapus permanen dari database dan tidak dapat "
                "digunakan lagi untuk masuk ke aplikasi."
            ),
            confirm_button_text="Ya, Hapus Akun",
            parent=self._resolve_toast_parent(),
        )
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            self.submit_delete_user(user_id)

    def _handle_clear_logs_requested(self) -> None:
        """Membuka dialog konfirmasi sebelum membersihkan seluruh riwayat login."""
        if not self._ensure_authorized():
            return
        dialog = DialogKonfirmasiHapus(
            title="Konfirmasi Bersihkan Riwayat Login",
            headline="Hapus seluruh catatan riwayat login?",
            description=(
                "Seluruh catatan keberhasilan dan kegagalan login pada tabel "
                "login_logs akan dikosongkan secara permanen."
            ),
            confirm_button_text="Ya, Bersihkan Log",
            parent=self._resolve_toast_parent(),
        )
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            self.submit_clear_logs()

    def _handle_backup_database_requested(self) -> None:
        """Membuka dialog backup terenkripsi lalu memulai worker backup."""
        if not self._ensure_authorized():
            return
        dialog = DialogBackupRestore(
            mode="backup",
            parent=self._resolve_toast_parent(),
        )
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            payload = dialog.get_payload()
            if payload is not None:
                self.execute_backup(payload.file_path, payload.password)

    def _handle_restore_database_requested(self) -> None:
        """Membuka dialog restore terenkripsi lalu memulai worker restore."""
        if not self._ensure_authorized():
            return
        dialog = DialogBackupRestore(
            mode="restore",
            parent=self._resolve_toast_parent(),
        )
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            payload = dialog.get_payload()
            if payload is not None:
                self.execute_restore(payload.file_path, payload.password)

    def _handle_superuser_reauth_requested(self) -> None:
        """Membuka dialog verifikasi kunci Super User untuk membuka layar terkunci."""
        dialog = DialogVerifikasiSuperUser(parent=self._resolve_toast_parent())
        if dialog.exec() == int(QDialog.DialogCode.Accepted):
            self.submit_superuser_reauth(dialog.get_access_key())


def create_connected_pengaturan_user_page(
    db_path: str | Path | None = None,
    current_user_id: int | None = None,
    current_user_role: str = "",
) -> PengaturanUserPage:
    """Membuat halaman PengaturanUserPage yang telah terhubung ke backend.

    Args:
        db_path: Path file database SQLCipher. Default menggunakan DEFAULT_DB_PATH.
        current_user_id: ID pengguna yang sedang login untuk proteksi diri sendiri.
        current_user_role: Peran pengguna yang sedang login untuk otorisasi halaman.

    Returns:
        Instance PengaturanUserPage yang telah terhubung penuh ke controller.
    """
    resolved_db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    page = PengaturanUserPage()
    user_backend = UserBackendService(resolved_db_path)
    backup_backend = DatabaseBackupService(resolved_db_path)
    controller = PengaturanUserController(
        page=page,
        user_backend=user_backend,
        backup_backend=backup_backend,
        current_user_id=current_user_id,
        current_user_role=current_user_role,
    )
    setattr(page, "controller", controller)
    return page