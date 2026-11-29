"""Layanan backend untuk backup dan restore database SQLCipher terenkripsi.

Modul ini menyediakan mekanisme ekspor database lokal (yang terkunci pada
Random DEK dan Windows DPAPI) menjadi file backup portabel yang dienkripsi
dengan password superuser, serta pemulihan (restore) secara atomik lintas mesin.
"""

from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import hashlib
import hmac
import logging
import os
from pathlib import Path
import secrets
from typing import Any, Final

from sqlcipher3 import dbapi2 as sqlcipher

from config import DEFAULT_DB_PATH
from util.helper.database.db_connection import create_sqlite_connection
from util.helper.database.key_manager import get_or_create_database_key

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
    conn: Any = sqlcipher.connect(str(db_path))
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
            logger.exception("Gagal membuat backup terenkripsi.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal membuat backup database: {exc}",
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

        staging_path = _create_temp_path(self.db_path.parent, "restore")
        rollback_path = _create_temp_path(self.db_path.parent, "rollback")
        rollback_created = False

        try:
            local_hex_key = get_or_create_database_key(
                vault_path=vault_path,
                allow_create=True,
            )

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

                backup_conn.commit()
                backup_conn.execute(
                    f"ATTACH DATABASE ? AS restored_db KEY \"x'{local_hex_key}'\";",
                    (str(staging_path),),
                )
                try:
                    backup_conn.execute("SELECT sqlcipher_export('restored_db');")
                    backup_conn.commit()
                finally:
                    backup_conn.execute("DETACH DATABASE restored_db;")

            verify_conn: Any = sqlcipher.connect(str(staging_path))
            try:
                verify_conn.execute(f"PRAGMA key = \"x'{local_hex_key}'\";")
                verify_conn.execute("PRAGMA cipher_compatibility = 4;")
                if not _verify_integrity(verify_conn):
                    staging_path.unlink(missing_ok=True)
                    return BackupRestoreResult(
                        is_success=False,
                        message="Database hasil pemulihan gagal melewati uji integritas.",
                    )
            finally:
                verify_conn.close()

            if self.db_path.exists():
                os.replace(self.db_path, rollback_path)
                rollback_created = True

            _remove_wal_sidekicks(self.db_path)
            os.replace(staging_path, self.db_path)

            if rollback_created:
                rollback_path.unlink(missing_ok=True)

            logger.info("Restore database berhasil dari: %s", source_backup)
            return BackupRestoreResult(
                is_success=True,
                message="Database berhasil dipulihkan. Mulai ulang aplikasi untuk memuat data terbaru.",
                target_path=self.db_path,
            )
        except PermissionError:
            if rollback_created and rollback_path.exists() and not self.db_path.exists():
                os.replace(rollback_path, self.db_path)
            staging_path.unlink(missing_ok=True)
            logger.exception("File database sedang dikunci oleh proses lain.")
            return BackupRestoreResult(
                is_success=False,
                message="Database sedang digunakan. Tutup semua transaksi aktif lalu coba lagi.",
            )
        except (RuntimeError, OSError, sqlcipher.Error) as exc:
            if rollback_created and rollback_path.exists() and not self.db_path.exists():
                os.replace(rollback_path, self.db_path)
            staging_path.unlink(missing_ok=True)
            logger.exception("Gagal memulihkan database dari backup.")
            return BackupRestoreResult(
                is_success=False,
                message=f"Gagal memulihkan database: {exc}",
            )