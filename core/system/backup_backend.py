"""Layanan backend untuk backup dan restore database SQLCipher terenkripsi.

Modul ini menyediakan mekanisme ekspor database lokal (yang terkunci pada
Random DEK dan Windows DPAPI) menjadi file backup portabel yang dienkripsi
dengan password superuser, serta pemulihan (restore) secara atomik lintas mesin.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import sqlite3
import tempfile
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from sqlcipher3 import dbapi2 as sqlcipher

from config import DEFAULT_DB_PATH, VAULT_KEY_PATH
from core.system.system_config import SystemConfigStore
from database.db_connection import create_sqlite_connection
from database.db_vault import (
    export_connection_to_local_db,
    open_encrypted_connection,
)

logger = logging.getLogger(__name__)

_PBKDF2_ITERATIONS: Final[int] = 100000
_WAL_SIDEKICK_SUFFIXES: Final[tuple[str, ...]] = ("-wal", "-shm")


@dataclass(frozen=True)
class BackupRestoreResult:
    """Representasi hasil operasi backup atau restore database.

    Attributes:
        is_success: Status keberhasilan proses.
        message: Pesan informasi atau alasan kegagalan untuk ditampilkan ke UI.
        target_path: Lokasi file backup atau database target hasil operasi.
    """

    is_success: bool
    message: str
    target_path: Path | None = None


def _escape_sql_literal(value: str) -> str:
    """Mengamankan tanda kutip tunggal untuk literal string PRAGMA atau ATTACH.

    Args:
        value: String mentah yang akan disisipkan ke dalam literal SQL.

    Returns:
        String dengan seluruh tanda kutip tunggal digandakan.
    """
    return value.replace("'", "''")


def _verify_password_hash(
    provided_password: str,
    stored_hash: bytes,
    stored_salt: bytes,
) -> bool:
    """Memverifikasi kecocokan password dengan hash PBKDF2-HMAC-SHA256 secara aman.

    Args:
        provided_password: Password plaintext yang dimasukkan pengguna.
        stored_hash: Nilai hash biner yang tersimpan di tabel users.
        stored_salt: Nilai salt biner yang tersimpan di tabel users.

    Returns:
        True jika password cocok, False jika tidak cocok.
    """
    computed_hash = hashlib.pbkdf2_hmac(
        "sha256",
        provided_password.encode("utf-8"),
        stored_salt,
        _PBKDF2_ITERATIONS,
    )
    return hmac.compare_digest(computed_hash, stored_hash)


def _open_passphrase_connection(
    db_path: Path,
    passphrase: str,
) -> sqlcipher.Connection:
    """Membuka koneksi file backup SQLCipher menggunakan passphrase plaintext.

    Args:
        db_path: Lokasi file backup SQLCipher target.
        passphrase: Password superuser yang digunakan saat enkripsi backup.

    Returns:
        Objek koneksi SQLCipher terverifikasi.

    Raises:
        RuntimeError: Jika password salah, file korup, atau bukan file SQLCipher.
    """
    escaped_key = _escape_sql_literal(passphrase)
    conn: sqlcipher.Connection = sqlcipher.connect(str(db_path))
    try:
        conn.execute(f"PRAGMA key = '{escaped_key}';")
        conn.execute("PRAGMA cipher_compatibility = 4;")
        conn.execute("SELECT count(*) FROM sqlite_master;").fetchone()
    except sqlcipher.DatabaseError as exc:
        conn.close()
        raise RuntimeError(
            "Password backup salah atau file backup tidak valid."
        ) from exc
    return conn


def _verify_integrity(conn: sqlcipher.Connection) -> bool:
    """Memeriksa integritas internal database menggunakan PRAGMA integrity_check.

    Args:
        conn: Objek koneksi SQLCipher yang aktif.

    Returns:
        True jika seluruh halaman database dinyatakan 'ok', False jika korup.
    """
    row = conn.execute("PRAGMA integrity_check;").fetchone()
    return bool(row and str(row[0]).lower() == "ok")


def _has_matching_superuser(
    conn: sqlcipher.Connection,
    password: str,
) -> bool:
    """Memastikan password cocok dengan minimal satu akun SUPERUSER aktif.

    Args:
        conn: Koneksi database SQLCipher aktif.
        password: Password plaintext untuk diverifikasi.

    Returns:
        True jika cocok dengan salah satu superuser aktif, False jika tidak.
    """
    cursor = conn.execute(
        """
        SELECT key_hash, key_salt
        FROM users
        WHERE role = 'SUPERUSER' AND is_active = 1
        """
    )
    rows = cursor.fetchall()
    for row in rows:
        stored_hash = bytes(row[0])
        stored_salt = bytes(row[1])
        if _verify_password_hash(password, stored_hash, stored_salt):
            return True
    return False


def _verify_plaintext_sqlite_integrity(db_path: Path) -> bool:
    """Memeriksa bahwa file merupakan SQLite tanpa enkripsi yang utuh dan valid.

    Args:
        db_path: Path file SQLite plaintext target.

    Returns:
        True jika file dapat dibaca oleh SQLite standar dan lolos integrity_check.
    """
    try:
        with closing(sqlite3.connect(str(db_path))) as plain_conn:
            plain_conn.execute("SELECT count(*) FROM sqlite_master;").fetchone()
            row = plain_conn.execute("PRAGMA integrity_check;").fetchone()
            return bool(row and str(row[0]).lower() == "ok")
    except sqlite3.Error:
        return False


def _write_json_atomic(target_path: Path, payload: dict[str, Any]) -> None:
    """Menulis objek JSON ke disk secara atomik dengan fsync dan replace.

    Args:
        target_path: Lokasi file JSON tujuan.
        payload: Dictionary data yang akan diserialisasi ke JSON.
    """
    target_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, ensure_ascii=False)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.",
        suffix=".tmp",
        dir=str(target_path.parent),
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
            temp_file.write(serialized)
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, target_path)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def _remove_wal_sidekicks(db_path: Path) -> None:
    """Menghapus file pendamping WAL dan SHM agar tidak bentrok pasca-restore.

    Args:
        db_path: Path file database SQLite utama.
    """
    for suffix in _WAL_SIDEKICK_SUFFIXES:
        sidekick = Path(f"{db_path}{suffix}")
        sidekick.unlink(missing_ok=True)


def _create_temp_path(directory: Path, prefix: str) -> Path:
    """Menghasilkan path file sementara unik yang belum ada di disk.

    Args:
        directory: Direktori penampung file sementara.
        prefix: Awalan nama file sementara.

    Returns:
        Objek Path menuju file sementara yang belum dibuat.
    """
    directory.mkdir(parents=True, exist_ok=True)
    token = secrets.token_hex(8)
    return directory / f".{prefix}_{token}.tmp"


class DatabaseBackupService:
    """Layanan terpusat untuk membuat dan memulihkan backup database terenkripsi.

    Attributes:
        db_path: Lokasi file database utama aplikasi.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi layanan backup dan restore database.

        Args:
            db_path: Path file database aktif. Default menggunakan DEFAULT_DB_PATH.
        """
        self.db_path: Path = (
            Path(db_path).resolve()
            if db_path is not None
            else DEFAULT_DB_PATH.resolve()
        )

    def verify_superuser_password(self, password: str) -> bool:
        """Memvalidasi password superuser terhadap database lokal yang sedang aktif.

        Args:
            password: Password plaintext yang dimasukkan oleh pengguna.

        Returns:
            True jika password cocok dengan superuser aktif, False jika gagal.
        """
        if not password or not password.strip():
            return False
        try:
            with closing(
                create_sqlite_connection(
                    self.db_path,
                    require_exists=True,
                    row_factory=False,
                    foreign_keys=False,
                )
            ) as conn:
                return _has_matching_superuser(conn, password)
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal memverifikasi password superuser.")
            return False

    def create_encrypted_backup(
        self,
        backup_path: str | Path,
        superuser_password: str,
    ) -> BackupRestoreResult:
        """Membuat file backup terenkripsi menggunakan password akun superuser.

        Args:
            backup_path: Lokasi file tujuan backup (misalnya .bak atau .db).
            superuser_password: Password akun superuser aktif untuk otorisasi
                sekaligus kunci enkripsi file backup.

        Returns:
            BackupRestoreResult yang memuat status, pesan, dan path file backup.
        """
        if not superuser_password or not superuser_password.strip():
            return BackupRestoreResult(
                is_success=False,
                message="Password superuser tidak boleh kosong.",
            )

        target_path = Path(backup_path).resolve()
        if target_path == self.db_path:
            return BackupRestoreResult(
                is_success=False,
                message="Lokasi file backup tidak boleh menimpa database aktif.",
            )

        temp_backup_path = _create_temp_path(target_path.parent, "backup")
        try:
            with closing(
                create_sqlite_connection(
                    self.db_path,
                    require_exists=True,
                    row_factory=False,
                    foreign_keys=False,
                )
            ) as conn:
                if not _has_matching_superuser(conn, superuser_password):
                    return BackupRestoreResult(
                        is_success=False,
                        message="Password superuser tidak valid.",
                    )

                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                conn.commit()

                escaped_key = _escape_sql_literal(superuser_password)
                conn.execute(
                    f"ATTACH DATABASE ? AS backup_db KEY '{escaped_key}';",
                    (str(temp_backup_path),),
                )
                try:
                    conn.execute("SELECT sqlcipher_export('backup_db');")
                    conn.commit()
                finally:
                    conn.execute("DETACH DATABASE backup_db;")

            with closing(
                _open_passphrase_connection(temp_backup_path, superuser_password)
            ) as verify_conn:
                if not _verify_integrity(verify_conn):
                    temp_backup_path.unlink(missing_ok=True)
                    return BackupRestoreResult(
                        is_success=False,
                        message="Verifikasi integritas file backup gagal.",
                    )

            os.replace(temp_backup_path, target_path)
            logger.info("Backup terenkripsi berhasil dibuat di: %s", target_path)
            return BackupRestoreResult(
                is_success=True,
                message="Backup database terenkripsi berhasil dibuat.",
                target_path=target_path,
            )
        except FileNotFoundError:
            temp_backup_path.unlink(missing_ok=True)
            return BackupRestoreResult(
                is_success=False,
                message="File database aktif tidak ditemukan.",
            )
        except (RuntimeError, OSError, sqlcipher.Error) as exc:
            temp_backup_path.unlink(missing_ok=True)
            _remove_wal_sidekicks(temp_backup_path)
            logger.exception("Gagal membuat backup terenkripsi.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal membuat backup database: {exc}",
            )

    def create_unencrypted_backup(
        self,
        backup_path: str | Path,
    ) -> BackupRestoreResult:
        """Membuat salinan backup database SQLite tanpa enkripsi secara atomik.

        Digunakan terutama sebelum prosedur pembaruan aplikasi agar data dapat
        dipulihkan dan dienkripsi ulang secara otomatis pasca-pembaruan.

        Args:
            backup_path: Lokasi file tujuan backup SQLite tanpa enkripsi.

        Returns:
            BackupRestoreResult yang memuat status, pesan, dan path file backup.
        """
        target_path = Path(backup_path).resolve()
        if target_path == self.db_path:
            return BackupRestoreResult(
                is_success=False,
                message="Lokasi file backup tidak boleh menimpa database aktif.",
            )

        temp_backup_path = _create_temp_path(target_path.parent, "plain_backup")
        try:
            with closing(
                create_sqlite_connection(
                    self.db_path,
                    require_exists=True,
                    row_factory=False,
                    foreign_keys=False,
                )
            ) as conn:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                conn.commit()

                conn.execute(
                    "ATTACH DATABASE ? AS plaintext_db KEY '';",
                    (str(temp_backup_path),),
                )
                try:
                    conn.execute("SELECT sqlcipher_export('plaintext_db');")
                    conn.commit()
                finally:
                    conn.execute("DETACH DATABASE plaintext_db;")

            if not _verify_plaintext_sqlite_integrity(temp_backup_path):
                temp_backup_path.unlink(missing_ok=True)
                _remove_wal_sidekicks(temp_backup_path)
                return BackupRestoreResult(
                    is_success=False,
                    message="Verifikasi integritas file backup tanpa enkripsi gagal.",
                )

            _remove_wal_sidekicks(target_path)
            os.replace(temp_backup_path, target_path)
            _remove_wal_sidekicks(temp_backup_path)
            logger.info("Backup tanpa enkripsi berhasil dibuat di: %s", target_path)
            return BackupRestoreResult(
                is_success=True,
                message="Backup database tanpa enkripsi berhasil dibuat.",
                target_path=target_path,
            )
        except FileNotFoundError:
            temp_backup_path.unlink(missing_ok=True)
            _remove_wal_sidekicks(temp_backup_path)
            return BackupRestoreResult(
                is_success=False,
                message="File database aktif tidak ditemukan.",
            )
        except (RuntimeError, OSError, sqlcipher.Error, sqlite3.Error) as exc:
            temp_backup_path.unlink(missing_ok=True)
            _remove_wal_sidekicks(temp_backup_path)
            logger.exception("Gagal membuat backup tanpa enkripsi.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal membuat backup tanpa enkripsi: {exc}",
            )

    def _export_verify_and_swap_db(
        self,
        source_conn: sqlcipher.Connection,
        *,
        vault_path: Path | None = None,
        allow_vault_rotation: bool = False,
        success_message: str,
    ) -> BackupRestoreResult:
        """Mengekspor koneksi sumber ke database lokal terenkripsi DEK dan menukarnya secara atomik.

        Args:
            source_conn: Koneksi SQLCipher sumber yang sudah terverifikasi integritasnya.
            vault_path: Lokasi file vault.bin opsional.
            allow_vault_rotation: Jika True dan file vault lama gagal didekripsi,
                membuat vault.bin baru dan mengenkripsi ulang database dengan DEK baru.
            success_message: Pesan sukses yang dikembalikan jika operasi berhasil.

        Returns:
            BackupRestoreResult yang menyatakan status pemulihan.
        """
        staging_path = _create_temp_path(self.db_path.parent, "restore")
        rollback_path = _create_temp_path(self.db_path.parent, "rollback")
        rollback_created = False

        effective_vault = (
            vault_path.resolve() if vault_path is not None else VAULT_KEY_PATH.resolve()
        )
        vault_rollback_path: Path | None = None

        try:
            try:
                export_connection_to_local_db(
                    source_conn,
                    staging_path,
                    vault_path=vault_path,
                    allow_create_key=True,
                )
            except RuntimeError:
                if (
                    allow_vault_rotation
                    and effective_vault.exists()
                    and effective_vault.is_file()
                ):
                    logger.warning(
                        "Kunci vault lama tidak dapat didekripsi; merotasi vault.bin saat restore."
                    )
                    vault_rollback_path = _create_temp_path(
                        effective_vault.parent,
                        "vault_rollback",
                    )
                    os.replace(effective_vault, vault_rollback_path)
                    staging_path.unlink(missing_ok=True)
                    _remove_wal_sidekicks(staging_path)
                    export_connection_to_local_db(
                        source_conn,
                        staging_path,
                        vault_path=vault_path,
                        allow_create_key=True,
                    )
                else:
                    raise

            with closing(
                open_encrypted_connection(
                    staging_path,
                    vault_path=vault_path,
                    allow_create_key=False,
                )
            ) as verify_conn:
                if not _verify_integrity(verify_conn):
                    staging_path.unlink(missing_ok=True)
                    _remove_wal_sidekicks(staging_path)
                    if vault_rollback_path is not None and vault_rollback_path.exists():
                        os.replace(vault_rollback_path, effective_vault)
                    return BackupRestoreResult(
                        is_success=False,
                        message="Database hasil pemulihan gagal melewati uji integritas.",
                    )

            if self.db_path.exists():
                os.replace(self.db_path, rollback_path)
                rollback_created = True

            _remove_wal_sidekicks(self.db_path)
            os.replace(staging_path, self.db_path)
            _remove_wal_sidekicks(staging_path)

            if rollback_created:
                rollback_path.unlink(missing_ok=True)
            if vault_rollback_path is not None:
                vault_rollback_path.unlink(missing_ok=True)

            return BackupRestoreResult(
                is_success=True,
                message=success_message,
                target_path=self.db_path,
            )
        except PermissionError:
            if (
                rollback_created
                and rollback_path.exists()
                and not self.db_path.exists()
            ):
                os.replace(rollback_path, self.db_path)
            if vault_rollback_path is not None and vault_rollback_path.exists():
                os.replace(vault_rollback_path, effective_vault)
            staging_path.unlink(missing_ok=True)
            _remove_wal_sidekicks(staging_path)
            logger.exception("File database sedang dikunci oleh proses lain.")
            return BackupRestoreResult(
                is_success=False,
                message="Database sedang digunakan. Tutup semua transaksi aktif lalu coba lagi.",
            )
        except (RuntimeError, OSError, sqlcipher.Error) as exc:
            if (
                rollback_created
                and rollback_path.exists()
                and not self.db_path.exists()
            ):
                os.replace(rollback_path, self.db_path)
            if vault_rollback_path is not None and vault_rollback_path.exists():
                os.replace(vault_rollback_path, effective_vault)
            staging_path.unlink(missing_ok=True)
            _remove_wal_sidekicks(staging_path)
            logger.exception("Gagal memulihkan database dari backup.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal memulihkan database: {exc}",
            )

    def restore_encrypted_backup(
        self,
        backup_path: str | Path,
        backup_password: str,
        *,
        vault_path: Path | None = None,
    ) -> BackupRestoreResult:
        """Memulihkan file backup terenkripsi ke database lokal dengan Random DEK.

        Jika dijalankan pada komputer baru yang belum memiliki vault.bin,
        sistem otomatis membangkitkan Random DEK baru yang terikat DPAPI mesin
        tersebut dan mengenkripsi ulang hasil pemulihan dengan DEK lokal.

        Args:
            backup_path: Lokasi file backup terenkripsi yang akan dipulihkan.
            backup_password: Password superuser yang digunakan saat backup dibuat.
            vault_path: Lokasi file vault.bin opsional (untuk kebutuhan pengujian).

        Returns:
            BackupRestoreResult yang memuat status, pesan, dan path database aktif.
        """
        if not backup_password or not backup_password.strip():
            return BackupRestoreResult(
                is_success=False,
                message="Password backup tidak boleh kosong.",
            )

        source_backup = Path(backup_path).resolve()
        if not source_backup.exists() or not source_backup.is_file():
            return BackupRestoreResult(
                is_success=False,
                message="File backup tidak ditemukan.",
            )

        try:
            with closing(
                _open_passphrase_connection(source_backup, backup_password)
            ) as backup_conn:
                if not _verify_integrity(backup_conn):
                    return BackupRestoreResult(
                        is_success=False,
                        message="File backup rusak dan gagal melewati uji integritas.",
                    )

                if not _has_matching_superuser(backup_conn, backup_password):
                    return BackupRestoreResult(
                        is_success=False,
                        message="File backup tidak valid atau password superuser tidak cocok.",
                    )

                result = self._export_verify_and_swap_db(
                    backup_conn,
                    vault_path=vault_path,
                    allow_vault_rotation=False,
                    success_message="Database berhasil dipulihkan. Mulai ulang aplikasi untuk memuat data terbaru.",
                )
        except (RuntimeError, OSError, sqlcipher.Error) as exc:
            logger.exception("Gagal memulihkan database dari backup.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal memulihkan database: {exc}",
            )

        if result.is_success:
            logger.info("Restore database berhasil dari: %s", source_backup)
        return result

    def restore_unencrypted_backup(
        self,
        backup_path: str | Path,
        *,
        vault_path: Path | None = None,
        delete_backup_on_success: bool = False,
    ) -> BackupRestoreResult:
        """Memulihkan file backup SQLite tanpa enkripsi lalu menguncinya kembali dengan SQLCipher DEK.

        Args:
            backup_path: Lokasi file backup SQLite tanpa enkripsi.
            vault_path: Lokasi file vault.bin opsional (untuk kebutuhan pengujian).
            delete_backup_on_success: Jika True, file backup tanpa enkripsi
                akan dihapus otomatis setelah restore dan enkripsi ulang berhasil.

        Returns:
            BackupRestoreResult yang memuat status, pesan, dan path database aktif.
        """
        source_backup = Path(backup_path).resolve()
        if not source_backup.exists() or not source_backup.is_file():
            return BackupRestoreResult(
                is_success=False,
                message="File backup tanpa enkripsi tidak ditemukan.",
            )
        if source_backup == self.db_path:
            return BackupRestoreResult(
                is_success=False,
                message="File backup tidak boleh sama dengan database aktif.",
            )

        if not _verify_plaintext_sqlite_integrity(source_backup):
            return BackupRestoreResult(
                is_success=False,
                message="File backup tanpa enkripsi rusak atau tidak valid.",
            )

        try:
            with closing(sqlcipher.connect(str(source_backup))) as backup_conn:
                table_count_row = backup_conn.execute(
                    "SELECT count(*) FROM sqlite_master WHERE type='table';"
                ).fetchone()
                if not table_count_row or int(table_count_row[0]) <= 0:
                    return BackupRestoreResult(
                        is_success=False,
                        message="File backup tanpa enkripsi kosong dan tidak memiliki tabel.",
                    )

                if not _verify_integrity(backup_conn):
                    return BackupRestoreResult(
                        is_success=False,
                        message="File backup tanpa enkripsi gagal melewati uji integritas.",
                    )

                result = self._export_verify_and_swap_db(
                    backup_conn,
                    vault_path=vault_path,
                    allow_vault_rotation=True,
                    success_message="Database berhasil dipulihkan dan dikunci kembali.",
                )
        except (RuntimeError, OSError, sqlcipher.Error, sqlite3.Error) as exc:
            logger.exception("Gagal memulihkan database dari backup tanpa enkripsi.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal memulihkan database tanpa enkripsi: {exc}",
            )

        if result.is_success:
            logger.info(
                "Restore & penguncian ulang database berhasil dari: %s",
                source_backup,
            )
            if delete_backup_on_success:
                try:
                    source_backup.unlink(missing_ok=True)
                    _remove_wal_sidekicks(source_backup)
                    logger.info(
                        "File backup tanpa enkripsi berhasil dihapus: %s",
                        source_backup,
                    )
                except OSError as exc:
                    logger.warning(
                        "Restore sukses, namun gagal menghapus file backup %s: %s",
                        source_backup,
                        exc,
                    )

        return result


class AutoUpdateBackupManager:
    """Orkestrator auto-backup sebelum update dan auto-restore sebelum halaman login.

    Attributes:
        db_path: Path file database SQLCipher aktif aplikasi.
        backup_path: Path file backup sementara tanpa enkripsi selama proses update.
        state_path: Path file manifest JSON penanda status pending auto-restore.
    """

    DEFAULT_BACKUP_FILENAME: Final[str] = "auto_update_backup_plain.db"
    DEFAULT_STATE_FILENAME: Final[str] = "auto_update_restore_state.json"

    def __init__(
        self,
        db_path: str | Path | None = None,
        *,
        backup_path: str | Path | None = None,
        state_path: str | Path | None = None,
        vault_path: Path | None = None,
        config_store: SystemConfigStore | None = None,
    ) -> None:
        """Menginisialisasi pengelola auto-backup & auto-restore saat update.

        Args:
            db_path: Lokasi file database utama. Default menggunakan DEFAULT_DB_PATH.
            backup_path: Lokasi file backup tanpa enkripsi opsional.
            state_path: Lokasi file manifest status restore pasca-update opsional.
            vault_path: Lokasi file vault.bin opsional (untuk pengujian).
            config_store: Penyimpan konfigurasi sistem opsional.
        """
        self.db_path: Path = (
            Path(db_path).resolve()
            if db_path is not None
            else DEFAULT_DB_PATH.resolve()
        )
        self.backup_path: Path = (
            Path(backup_path).resolve()
            if backup_path is not None
            else (self.db_path.parent / self.DEFAULT_BACKUP_FILENAME).resolve()
        )
        self.state_path: Path = (
            Path(state_path).resolve()
            if state_path is not None
            else (self.db_path.parent / self.DEFAULT_STATE_FILENAME).resolve()
        )
        self._vault_path: Path | None = vault_path
        self._config_store: SystemConfigStore = (
            config_store if config_store is not None else SystemConfigStore()
        )
        self.backup_service = DatabaseBackupService(self.db_path)

    def is_enabled(self) -> bool:
        """Memeriksa apakah fitur Auto Backup & Restore saat update diaktifkan pengguna.

        Returns:
            True jika fitur diaktifkan di pengaturan sistem, False jika dimatikan.
        """
        return self._config_store.load().auto_backup_restore_on_update

    def prepare_backup_before_update(
        self,
        current_version: str,
        target_version: str,
    ) -> BackupRestoreResult:
        """Membuat backup database tanpa enkripsi sebelum prosedur update dijalankan.

        Args:
            current_version: Versi aplikasi sebelum update.
            target_version: Versi target pembaruan aplikasi.

        Returns:
            BackupRestoreResult yang menyatakan status kesiapan backup pra-update.
        """
        if not self.is_enabled():
            logger.info(
                "Auto Backup & Restore saat update dinonaktifkan; langkah backup dilewati."
            )
            return BackupRestoreResult(
                is_success=True,
                message="Auto Backup & Restore saat update dinonaktifkan.",
            )

        if not self.db_path.exists() or not self.db_path.is_file():
            logger.info(
                "Database belum tersedia di %s; backup pra-update dilewati.",
                self.db_path,
            )
            return BackupRestoreResult(
                is_success=True,
                message="Database belum tersedia; tidak ada data untuk di-backup.",
            )

        result = self.backup_service.create_unencrypted_backup(self.backup_path)
        if not result.is_success:
            self.cancel_pending_backup()
            return result

        try:
            _write_json_atomic(
                self.state_path,
                {
                    "backup_path": str(self.backup_path),
                    "from_version": current_version.strip(),
                    "target_version": target_version.strip(),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            )
        except OSError as exc:
            self.cancel_pending_backup()
            logger.exception("Gagal menulis manifest status auto-restore.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal menyimpan status pemulihan pra-update: {exc}",
            )

        logger.info(
            "Backup tanpa enkripsi pra-update siap (%s -> %s): %s",
            current_version,
            target_version,
            self.backup_path,
        )
        return result

    def cancel_pending_backup(self) -> None:
        """Menghapus file backup tanpa enkripsi dan manifest apabila update batal dijalankan."""
        self.state_path.unlink(missing_ok=True)
        self.backup_path.unlink(missing_ok=True)
        _remove_wal_sidekicks(self.backup_path)

    def _cleanup_backup_files(self, backup_file: Path) -> None:
        """Menghapus file backup tanpa enkripsi, sidekick WAL/SHM, dan manifest state.

        Args:
            backup_file: Path file backup tanpa enkripsi yang akan dibersihkan.
        """
        backup_file.unlink(missing_ok=True)
        _remove_wal_sidekicks(backup_file)
        if backup_file != self.backup_path:
            self.backup_path.unlink(missing_ok=True)
            _remove_wal_sidekicks(self.backup_path)
        self.state_path.unlink(missing_ok=True)

    def process_post_update_restore(
        self,
        current_app_version: str,
    ) -> BackupRestoreResult | None:
        """Menjalankan auto-restore dan penguncian ulang database setelah update berhasil.

        Fungsi ini dipanggil pada startup aplikasi sebelum inisialisasi database
        maupun tampilan halaman login. Setelah restore sukses, file backup tanpa
        enkripsi dihapus otomatis.

        Args:
            current_app_version: Versi aplikasi yang sedang berjalan saat startup.

        Returns:
            None jika tidak ada proses pemulihan tertunda atau update batal, atau
            BackupRestoreResult jika restore dijalankan atau mengalami kegagalan.
        """
        if not self.state_path.exists():
            return None

        try:
            raw_state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.exception("Manifest status auto-restore rusak atau gagal dibaca.")
            self.state_path.unlink(missing_ok=True)
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal membaca status pemulihan pasca-update: {exc}",
            )

        if not isinstance(raw_state, dict):
            self.state_path.unlink(missing_ok=True)
            return BackupRestoreResult(
                is_success=False,
                message="Format manifest status pemulihan pasca-update tidak valid.",
            )

        raw_backup = str(raw_state.get("backup_path", "")).strip()
        backup_file = Path(raw_backup).resolve() if raw_backup else self.backup_path
        from_version = str(raw_state.get("from_version", "")).strip()
        target_version = str(raw_state.get("target_version", "")).strip()
        current_ver = current_app_version.strip()

        if not backup_file.exists() or not backup_file.is_file():
            self.state_path.unlink(missing_ok=True)
            logger.error(
                "Manifest auto-restore ditemukan, tetapi file backup hilang: %s",
                backup_file,
            )
            return BackupRestoreResult(
                is_success=False,
                message=f"File backup pra-update tidak ditemukan di: {backup_file}",
                target_path=backup_file,
            )

        version_changed = bool(
            from_version and current_ver and current_ver != from_version
        )
        matched_target = bool(target_version and current_ver == target_version)
        update_succeeded = version_changed or (matched_target and not from_version)

        if not update_succeeded:
            if self.db_path.exists() and self.db_path.is_file():
                logger.warning(
                    "Versi aplikasi belum berubah (%s -> target %s); membersihkan backup sementara tanpa menimpa database.",
                    from_version,
                    target_version,
                )
                self._cleanup_backup_files(backup_file)
                return None

            logger.warning(
                "Versi aplikasi belum berubah namun database lokal hilang; memulihkan dari backup sementara."
            )

        logger.info(
            "Menjalankan auto-restore pasca-update (%s -> %s) dari: %s",
            from_version or "?",
            current_ver,
            backup_file,
        )
        result = self.backup_service.restore_unencrypted_backup(
            backup_file,
            vault_path=self._vault_path,
            delete_backup_on_success=True,
        )
        if result.is_success:
            self._cleanup_backup_files(backup_file)
            logger.info(
                "Auto-restore pasca-update selesai dan file backup tanpa enkripsi telah dihapus."
            )
        else:
            logger.critical(
                "Auto-restore pasca-update GAGAL (%s). File backup dipertahankan di: %s",
                result.message,
                backup_file,
            )
        return result
