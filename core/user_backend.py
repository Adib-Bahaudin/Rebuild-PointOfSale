"""Layanan backend manajemen pengguna, keamanan login, dan audit riwayat.

Modul ini menangani seluruh operasi basis data untuk tabel users, settings,
system_lockout, dan login_logs pada database SQLCipher terenkripsi tanpa
ketergantungan langsung terhadap lapisan antarmuka pengguna.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Final, cast

from sqlcipher3 import dbapi2 as sqlcipher

from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection

logger = logging.getLogger(__name__)

ALLOWED_ROLES: Final[frozenset[str]] = frozenset({"SUPERUSER", "ADMIN", "KASIR"})
MIN_ACCESS_KEY_LENGTH: Final[int] = 6
_PBKDF2_ITERATIONS: Final[int] = 100000
_SALT_BYTE_LENGTH: Final[int] = 32
_DEFAULT_MAX_FAILED_ATTEMPTS: Final[int] = 3
_DEFAULT_BASE_LOCKOUT_SECONDS: Final[int] = 60


@dataclass(frozen=True)
class UserData:
    """Representasi data pengguna dari tabel users untuk lapisan backend.

    Attributes:
        user_id: Identitas unik pengguna dari kolom id.
        name: Nama tampilan atau nama akun pengguna.
        role: Peran pengguna (SUPERUSER, ADMIN, atau KASIR).
        is_active: Status aktif akun pengguna.
        created_at: Waktu pembuatan akun.
        updated_at: Waktu pembaruan terakhir akun.
    """

    user_id: int
    name: str
    role: str
    is_active: bool
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SecuritySettingsData:
    """Representasi konfigurasi keamanan login dari tabel settings.

    Attributes:
        max_failed_attempts: Batas kesalahan login sebelum penguncian aktif.
        base_lockout_seconds: Durasi dasar penguncian dalam satuan detik.
    """

    max_failed_attempts: int
    base_lockout_seconds: int


@dataclass(frozen=True)
class LockoutStatusData:
    """Representasi status penguncian global dari tabel system_lockout.

    Attributes:
        failed_attempts: Jumlah kegagalan login beruntun saat ini.
        lock_count: Total eskalasi penguncian yang pernah terjadi.
        locked_until: Stempel waktu epoch UNIX berakhirnya masa penguncian.
        last_failed_at: Stempel waktu epoch UNIX kegagalan login terakhir.
    """

    failed_attempts: int
    lock_count: int
    locked_until: int
    last_failed_at: int


@dataclass(frozen=True)
class LoginLogData:
    """Representasi baris riwayat autentikasi dari tabel login_logs.

    Attributes:
        log_id: Identitas unik catatan log.
        user_id: Identitas pengguna terkait atau None jika gagal tak dikenal.
        user_name: Nama pengguna hasil relasi tabel users.
        status: Status percobaan login (SUCCESS atau FAILED).
        created_at: Stempel waktu epoch UNIX saat percobaan login terjadi.
    """

    log_id: int
    user_id: int | None
    user_name: str
    status: str
    created_at: int


@dataclass(frozen=True)
class UserOperationResult:
    """Representasi hasil eksekusi operasi tulis pada layanan pengguna.

    Attributes:
        is_success: Status keberhasilan operasi.
        message: Pesan informasi atau alasan kegagalan.
        affected_user_id: Identitas pengguna yang dibuat atau diubah jika relevan.
    """

    is_success: bool
    message: str
    affected_user_id: int | None = None


def _generate_crypto_materials(raw_key: str) -> tuple[bytes, bytes]:
    """Menghasilkan salt acak dan hash PBKDF2-HMAC-SHA256 dari kunci akses.

    Args:
        raw_key: Kunci akses plaintext yang akan di-hash.

    Returns:
        Tuple berisi pasangan (key_hash, key_salt).
    """
    salt = os.urandom(_SALT_BYTE_LENGTH)
    key_hash = hashlib.pbkdf2_hmac(
        "sha256",
        raw_key.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
    )
    return key_hash, salt


def _verify_key_hash(
    provided_key: str,
    stored_hash: bytes,
    stored_salt: bytes,
) -> bool:
    """Memverifikasi kunci plaintext terhadap hash dan salt secara constant-time.

    Args:
        provided_key: Kunci akses plaintext yang dimasukkan pengguna.
        stored_hash: Nilai hash biner yang tersimpan di basis data.
        stored_salt: Nilai salt biner yang tersimpan di basis data.

    Returns:
        True jika kunci cocok, False jika tidak cocok.
    """
    computed_hash = hashlib.pbkdf2_hmac(
        "sha256",
        provided_key.encode("utf-8"),
        stored_salt,
        _PBKDF2_ITERATIONS,
    )
    return hmac.compare_digest(computed_hash, stored_hash)


class UserBackendService:
    """Layanan backend terpusat untuk manajemen pengguna dan keamanan sistem.

    Attributes:
        db_path: Lokasi absolut file database SQLCipher aktif.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi instance UserBackendService.

        Args:
            db_path: Path file database opsional. Default menggunakan DEFAULT_DB_PATH.
        """
        self.db_path: Path = (
            Path(db_path).resolve()
            if db_path is not None
            else DEFAULT_DB_PATH.resolve()
        )

    def _open_connection(self) -> sqlcipher.Connection:
        """Membuka koneksi database SQLCipher standar untuk operasi layanan.

        Returns:
            Objek koneksi database terenkripsi dengan row_factory dan foreign_keys aktif.
        """
        return create_sqlite_connection(
            self.db_path,
            require_exists=True,
            row_factory=True,
            foreign_keys=True,
        )

    def _is_access_key_in_use(
        self,
        conn: sqlcipher.Connection,
        raw_key: str,
        exclude_user_id: int | None = None,
    ) -> bool:
        """Memeriksa apakah kunci akses sudah dipakai oleh akun pengguna lain.

        Args:
            conn: Koneksi database SQLCipher aktif.
            raw_key: Kunci akses plaintext yang akan diperiksa keunikannya.
            exclude_user_id: ID pengguna yang dikecualikan saat pembaruan kunci.

        Returns:
            True jika kunci sudah terdaftar pada akun lain, False jika belum.
        """
        if exclude_user_id is None:
            cursor = conn.execute(
                "SELECT key_hash, key_salt FROM users"
            )
        else:
            cursor = conn.execute(
                "SELECT key_hash, key_salt FROM users WHERE id != ?",
                (exclude_user_id,),
            )

        for row in cursor.fetchall():
            if _verify_key_hash(raw_key, bytes(row["key_hash"]), bytes(row["key_salt"])):
                return True
        return False

    def _count_active_superusers(
        self,
        conn: sqlcipher.Connection,
        exclude_user_id: int | None = None,
    ) -> int:
        """Menghitung jumlah akun SUPERUSER aktif yang tersedia.

        Args:
            conn: Koneksi database SQLCipher aktif.
            exclude_user_id: ID pengguna opsional yang dikecualikan dari hitungan.

        Returns:
            Jumlah akun SUPERUSER aktif sesuai kriteria.
        """
        if exclude_user_id is None:
            cursor = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM users
                WHERE UPPER(role) = 'SUPERUSER' AND is_active = 1
                """
            )
        else:
            cursor = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM users
                WHERE UPPER(role) = 'SUPERUSER' AND is_active = 1 AND id != ?
                """,
                (exclude_user_id,),
            )
        row = cursor.fetchone()
        return int(row["total"]) if row is not None else 0

    def _fetch_user_row(
        self,
        conn: sqlcipher.Connection,
        user_id: int,
    ) -> sqlcipher.Row | None:
        """Mengambil satu baris data pengguna berdasarkan ID.

        Args:
            conn: Koneksi database SQLCipher aktif.
            user_id: Identitas unik pengguna yang dicari.

        Returns:
            Baris sqlcipher.Row jika ditemukan, atau None jika tidak ada.
        """
        cursor = conn.execute(
            """
            SELECT id, name, role, is_active, created_at, updated_at
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        )
        return cast(sqlcipher.Row | None, cursor.fetchone())

    def get_all_users(self) -> list[UserData]:
        """Mengambil seluruh daftar pengguna dari tabel users.

        Returns:
            Daftar objek UserData terurut berdasarkan ID menaik.
        """
        try:
            with closing(self._open_connection()) as conn:
                cursor = conn.execute(
                    """
                    SELECT id, name, role, is_active, created_at, updated_at
                    FROM users
                    ORDER BY id ASC
                    """
                )
                return [
                    UserData(
                        user_id=int(row["id"]),
                        name=str(row["name"]),
                        role=str(row["role"]).upper(),
                        is_active=bool(row["is_active"]),
                        created_at=str(row["created_at"] or ""),
                        updated_at=str(row["updated_at"] or ""),
                    )
                    for row in cursor.fetchall()
                ]
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal mengambil daftar pengguna dari database.")
            return []

    def get_user_by_id(self, user_id: int) -> UserData | None:
        """Mengambil detail satu pengguna berdasarkan ID.

        Args:
            user_id: Identitas unik pengguna yang dicari.

        Returns:
            Objek UserData jika ditemukan, atau None jika tidak tersedia.
        """
        try:
            with closing(self._open_connection()) as conn:
                row = self._fetch_user_row(conn, user_id)
                if row is None:
                    return None
                return UserData(
                    user_id=int(row["id"]),
                    name=str(row["name"]),
                    role=str(row["role"]).upper(),
                    is_active=bool(row["is_active"]),
                    created_at=str(row["created_at"] or ""),
                    updated_at=str(row["updated_at"] or ""),
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal mengambil detail pengguna ID %d.", user_id)
            return None

    def create_user(
        self,
        name: str,
        role: str,
        access_key: str,
    ) -> UserOperationResult:
        """Menambahkan akun pengguna baru ke tabel users dengan kunci ter-hash.

        Args:
            name: Nama akun pengguna baru.
            role: Peran pengguna (SUPERUSER, ADMIN, atau KASIR).
            access_key: Kunci akses login plaintext untuk akun baru.

        Returns:
            UserOperationResult berisi status keberhasilan dan ID akun baru.
        """
        clean_name = name.strip()
        clean_role = role.strip().upper()
        clean_key = access_key.strip()

        if not clean_name:
            return UserOperationResult(False, "Nama pengguna tidak boleh kosong.")
        if clean_role not in ALLOWED_ROLES:
            return UserOperationResult(False, f"Peran '{clean_role}' tidak valid.")
        if len(clean_key) < MIN_ACCESS_KEY_LENGTH:
            return UserOperationResult(
                False,
                f"Kunci akses minimal {MIN_ACCESS_KEY_LENGTH} karakter.",
            )

        try:
            with closing(self._open_connection()) as conn:
                if self._is_access_key_in_use(conn, clean_key):
                    return UserOperationResult(
                        False,
                        "Kunci akses sudah digunakan oleh pengguna lain.",
                    )

                key_hash, key_salt = _generate_crypto_materials(clean_key)
                cursor = conn.execute(
                    """
                    INSERT INTO users (
                        name, role, key_hash, key_salt, is_active, created_at, updated_at
                    )
                    VALUES (
                        ?, ?, ?, ?, 1,
                        datetime('now', 'localtime'),
                        datetime('now', 'localtime')
                    )
                    """,
                    (clean_name, clean_role, key_hash, key_salt),
                )
                conn.commit()
                new_id = cursor.lastrowid if cursor.lastrowid is not None else None
                logger.info("Pengguna baru '%s' (%s) berhasil dibuat.", clean_name, clean_role)
                return UserOperationResult(
                    True,
                    f"Pengguna '{clean_name}' berhasil ditambahkan.",
                    affected_user_id=new_id,
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal menambahkan pengguna baru.")
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat menambahkan pengguna.",
            )

    def update_user(
        self,
        user_id: int,
        name: str,
        role: str,
    ) -> UserOperationResult:
        """Memperbarui nama dan peran pengguna yang sudah terdaftar.

        Args:
            user_id: Identitas unik pengguna target.
            name: Nama pengguna baru.
            role: Peran baru (SUPERUSER, ADMIN, atau KASIR).

        Returns:
            UserOperationResult berisi status keberhasilan dan pesan.
        """
        clean_name = name.strip()
        clean_role = role.strip().upper()

        if not clean_name:
            return UserOperationResult(False, "Nama pengguna tidak boleh kosong.")
        if clean_role not in ALLOWED_ROLES:
            return UserOperationResult(False, f"Peran '{clean_role}' tidak valid.")

        try:
            with closing(self._open_connection()) as conn:
                existing = self._fetch_user_row(conn, user_id)
                if existing is None:
                    return UserOperationResult(False, "Pengguna tidak ditemukan.")

                was_active_superuser = (
                    str(existing["role"]).upper() == "SUPERUSER"
                    and bool(existing["is_active"])
                )
                if was_active_superuser and clean_role != "SUPERUSER":
                    remaining = self._count_active_superusers(
                        conn,
                        exclude_user_id=user_id,
                    )
                    if remaining <= 0:
                        return UserOperationResult(
                            False,
                            "Tidak dapat menurunkan peran SUPERUSER aktif terakhir.",
                        )

                conn.execute(
                    """
                    UPDATE users
                    SET name = ?, role = ?, updated_at = datetime('now', 'localtime')
                    WHERE id = ?
                    """,
                    (clean_name, clean_role, user_id),
                )
                conn.commit()
                logger.info("Data pengguna ID %d diperbarui menjadi '%s'.", user_id, clean_name)
                return UserOperationResult(
                    True,
                    f"Data pengguna '{clean_name}' berhasil diperbarui.",
                    affected_user_id=user_id,
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal memperbarui data pengguna ID %d.", user_id)
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat memperbarui pengguna.",
            )

    def reset_user_key(
        self,
        user_id: int,
        new_access_key: str,
    ) -> UserOperationResult:
        """Mengubah kunci akses login milik pengguna tertentu.

        Args:
            user_id: Identitas unik pengguna target.
            new_access_key: Kunci akses plaintext baru.

        Returns:
            UserOperationResult berisi status keberhasilan perubahan kunci.
        """
        clean_key = new_access_key.strip()
        if len(clean_key) < MIN_ACCESS_KEY_LENGTH:
            return UserOperationResult(
                False,
                f"Kunci akses minimal {MIN_ACCESS_KEY_LENGTH} karakter.",
            )

        try:
            with closing(self._open_connection()) as conn:
                existing = self._fetch_user_row(conn, user_id)
                if existing is None:
                    return UserOperationResult(False, "Pengguna tidak ditemukan.")

                if self._is_access_key_in_use(
                    conn,
                    clean_key,
                    exclude_user_id=user_id,
                ):
                    return UserOperationResult(
                        False,
                        "Kunci akses baru sudah digunakan oleh pengguna lain.",
                    )

                key_hash, key_salt = _generate_crypto_materials(clean_key)
                conn.execute(
                    """
                    UPDATE users
                    SET key_hash = ?,
                        key_salt = ?,
                        updated_at = datetime('now', 'localtime')
                    WHERE id = ?
                    """,
                    (key_hash, key_salt, user_id),
                )
                conn.commit()
                logger.info("Kunci akses pengguna ID %d berhasil diubah.", user_id)
                return UserOperationResult(
                    True,
                    f"Kunci akses untuk '{existing['name']}' berhasil diperbarui.",
                    affected_user_id=user_id,
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal mengubah kunci akses pengguna ID %d.", user_id)
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat mengubah kunci akses.",
            )

    def set_user_active_status(
        self,
        user_id: int,
        is_active: bool,
        *,
        actor_user_id: int | None = None,
    ) -> UserOperationResult:
        """Mengaktifkan atau menonaktifkan akun pengguna.

        Args:
            user_id: Identitas unik pengguna target.
            is_active: True untuk mengaktifkan akun, False untuk menonaktifkan.
            actor_user_id: ID pengguna yang sedang login untuk mencegah penonaktifan diri.

        Returns:
            UserOperationResult berisi status keberhasilan perubahan status.
        """
        if not is_active and actor_user_id is not None and user_id == actor_user_id:
            return UserOperationResult(
                False,
                "Anda tidak dapat menonaktifkan akun yang sedang digunakan.",
            )

        try:
            with closing(self._open_connection()) as conn:
                existing = self._fetch_user_row(conn, user_id)
                if existing is None:
                    return UserOperationResult(False, "Pengguna tidak ditemukan.")

                if (
                    not is_active
                    and str(existing["role"]).upper() == "SUPERUSER"
                    and bool(existing["is_active"])
                ):
                    remaining = self._count_active_superusers(
                        conn,
                        exclude_user_id=user_id,
                    )
                    if remaining <= 0:
                        return UserOperationResult(
                            False,
                            "Tidak dapat menonaktifkan SUPERUSER aktif terakhir.",
                        )

                conn.execute(
                    """
                    UPDATE users
                    SET is_active = ?, updated_at = datetime('now', 'localtime')
                    WHERE id = ?
                    """,
                    (1 if is_active else 0, user_id),
                )
                conn.commit()
                status_text = "diaktifkan" if is_active else "dinonaktifkan"
                logger.info("Pengguna ID %d berhasil %s.", user_id, status_text)
                return UserOperationResult(
                    True,
                    f"Akun '{existing['name']}' berhasil {status_text}.",
                    affected_user_id=user_id,
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal mengubah status aktif pengguna ID %d.", user_id)
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat mengubah status pengguna.",
            )

    def delete_user(
        self,
        user_id: int,
        *,
        actor_user_id: int | None = None,
    ) -> UserOperationResult:
        """Menghapus akun pengguna dari tabel users secara permanen.

        Args:
            user_id: Identitas unik pengguna target.
            actor_user_id: ID pengguna yang sedang login untuk mencegah penghapusan diri.

        Returns:
            UserOperationResult berisi status keberhasilan penghapusan akun.
        """
        if actor_user_id is not None and user_id == actor_user_id:
            return UserOperationResult(
                False,
                "Anda tidak dapat menghapus akun yang sedang digunakan.",
            )

        try:
            with closing(self._open_connection()) as conn:
                existing = self._fetch_user_row(conn, user_id)
                if existing is None:
                    return UserOperationResult(False, "Pengguna tidak ditemukan.")

                if (
                    str(existing["role"]).upper() == "SUPERUSER"
                    and bool(existing["is_active"])
                ):
                    remaining = self._count_active_superusers(
                        conn,
                        exclude_user_id=user_id,
                    )
                    if remaining <= 0:
                        return UserOperationResult(
                            False,
                            "Tidak dapat menghapus SUPERUSER aktif terakhir.",
                        )

                conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
                conn.commit()
                logger.info("Pengguna ID %d ('%s') dihapus.", user_id, existing["name"])
                return UserOperationResult(
                    True,
                    f"Akun '{existing['name']}' berhasil dihapus.",
                    affected_user_id=user_id,
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal menghapus pengguna ID %d.", user_id)
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat menghapus pengguna.",
            )

    def verify_superuser_key(self, access_key: str) -> bool:
        """Memverifikasi apakah kunci akses cocok dengan salah satu SUPERUSER aktif.

        Args:
            access_key: Kunci akses plaintext untuk verifikasi ulang.

        Returns:
            True jika valid milik SUPERUSER aktif, False jika tidak valid.
        """
        clean_key = access_key.strip()
        if not clean_key:
            return False

        try:
            with closing(self._open_connection()) as conn:
                cursor = conn.execute(
                    """
                    SELECT key_hash, key_salt
                    FROM users
                    WHERE UPPER(role) = 'SUPERUSER' AND is_active = 1
                    """
                )
                for row in cursor.fetchall():
                    if _verify_key_hash(
                        clean_key,
                        bytes(row["key_hash"]),
                        bytes(row["key_salt"]),
                    ):
                        return True
                return False
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal memverifikasi kunci akses SUPERUSER.")
            return False

    def verify_admin_or_superuser_key(self, access_key: str) -> bool:
        """Memverifikasi apakah kunci akses cocok dengan SUPERUSER atau ADMIN aktif.

        Args:
            access_key: Kunci akses plaintext untuk verifikasi otorisasi.

        Returns:
            True jika valid milik akun SUPERUSER atau ADMIN aktif, False jika tidak.
        """
        clean_key = access_key.strip()
        if not clean_key:
            return False

        try:
            with closing(self._open_connection()) as conn:
                cursor = conn.execute(
                    """
                    SELECT key_hash, key_salt
                    FROM users
                    WHERE UPPER(REPLACE(TRIM(role), ' ', '')) IN ('SUPERUSER', 'ADMIN')
                      AND is_active = 1
                    """
                )
                for row in cursor.fetchall():
                    if _verify_key_hash(
                        clean_key,
                        bytes(row["key_hash"]),
                        bytes(row["key_salt"]),
                    ):
                        return True
                return False
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal memverifikasi kunci akses SUPERUSER atau ADMIN.")
            return False

    def get_security_settings(self) -> SecuritySettingsData:
        """Mengambil konfigurasi kebijakan penguncian dari tabel settings.

        Returns:
            Objek SecuritySettingsData dengan nilai default jika entri belum ada.
        """
        max_attempts = _DEFAULT_MAX_FAILED_ATTEMPTS
        base_seconds = _DEFAULT_BASE_LOCKOUT_SECONDS

        try:
            with closing(self._open_connection()) as conn:
                cursor = conn.execute("SELECT key, value FROM settings")
                for row in cursor.fetchall():
                    key = str(row["key"])
                    if key == "max_failed_attempts":
                        max_attempts = int(row["value"])
                    elif key == "base_lockout_seconds":
                        base_seconds = int(row["value"])
        except (FileNotFoundError, RuntimeError, ValueError, sqlcipher.Error):
            logger.exception("Gagal membaca pengaturan keamanan dari database.")

        return SecuritySettingsData(
            max_failed_attempts=max_attempts,
            base_lockout_seconds=base_seconds,
        )

    def update_security_settings(
        self,
        max_failed_attempts: int,
        base_lockout_seconds: int,
    ) -> UserOperationResult:
        """Menyimpan kebijakan penguncian login baru ke tabel settings.

        Args:
            max_failed_attempts: Batas percobaan gagal (rentang 1 hingga 20).
            base_lockout_seconds: Durasi dasar penguncian (rentang 10 hingga 3600 detik).

        Returns:
            UserOperationResult berisi status keberhasilan penyimpanan.
        """
        if not 1 <= max_failed_attempts <= 20:
            return UserOperationResult(
                False,
                "Batas percobaan gagal harus di antara 1 sampai 20 kali.",
            )
        if not 10 <= base_lockout_seconds <= 3600:
            return UserOperationResult(
                False,
                "Durasi lockout dasar harus di antara 10 sampai 3600 detik.",
            )

        try:
            with closing(self._open_connection()) as conn:
                entries = [
                    ("max_failed_attempts", str(max_failed_attempts)),
                    ("base_lockout_seconds", str(base_lockout_seconds)),
                ]
                conn.executemany(
                    """
                    INSERT INTO settings (key, value)
                    VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    entries,
                )
                conn.commit()
                logger.info(
                    "Pengaturan keamanan diperbarui: max_failed=%d, base_lockout=%ds",
                    max_failed_attempts,
                    base_lockout_seconds,
                )
                return UserOperationResult(
                    True,
                    "Kebijakan keamanan login berhasil disimpan.",
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal menyimpan pengaturan keamanan.")
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat menyimpan pengaturan keamanan.",
            )

    def get_lockout_status(self) -> LockoutStatusData:
        """Mengambil status penguncian global terkini dari tabel system_lockout.

        Returns:
            Objek LockoutStatusData terkini atau nilai nol jika baris belum ada.
        """
        try:
            with closing(self._open_connection()) as conn:
                cursor = conn.execute(
                    """
                    SELECT failed_attempts, lock_count, locked_until, last_failed_at
                    FROM system_lockout
                    WHERE id = 1
                    """
                )
                row = cursor.fetchone()
                if row is None:
                    return LockoutStatusData(0, 0, 0, 0)
                return LockoutStatusData(
                    failed_attempts=int(row["failed_attempts"]),
                    lock_count=int(row["lock_count"]),
                    locked_until=int(row["locked_until"]),
                    last_failed_at=int(row["last_failed_at"]),
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal membaca status penguncian sistem.")
            return LockoutStatusData(0, 0, 0, 0)

    def reset_lockout(self) -> UserOperationResult:
        """Mereset seluruh penghitung dan waktu penguncian pada tabel system_lockout.

        Returns:
            UserOperationResult berisi status keberhasilan pemulihan penguncian.
        """
        try:
            with closing(self._open_connection()) as conn:
                conn.execute(
                    """
                    INSERT INTO system_lockout (
                        id, failed_attempts, lock_count, locked_until, last_failed_at
                    )
                    VALUES (1, 0, 0, 0, 0)
                    ON CONFLICT(id) DO UPDATE SET
                        failed_attempts = 0,
                        lock_count = 0,
                        locked_until = 0,
                        last_failed_at = 0
                    """
                )
                conn.commit()
                logger.info("Status penguncian global berhasil direset.")
                return UserOperationResult(
                    True,
                    "Status penguncian sistem berhasil direset.",
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal mereset status penguncian sistem.")
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat mereset penguncian sistem.",
            )

    def get_login_logs(self, limit: int = 200) -> list[LoginLogData]:
        """Mengambil riwayat percobaan login terbaru dari tabel login_logs.

        Args:
            limit: Jumlah maksimum catatan log yang diambil.

        Returns:
            Daftar objek LoginLogData terurut dari yang paling baru.
        """
        safe_limit = max(1, min(limit, 1000))
        try:
            with closing(self._open_connection()) as conn:
                cursor = conn.execute(
                    """
                    SELECT
                        l.id,
                        l.user_id,
                        COALESCE(u.name, 'Tidak Dikenal') AS user_name,
                        l.status,
                        l.created_at
                    FROM login_logs AS l
                    LEFT JOIN users AS u ON u.id = l.user_id
                    ORDER BY l.created_at DESC, l.id DESC
                    LIMIT ?
                    """,
                    (safe_limit,),
                )
                return [
                    LoginLogData(
                        log_id=int(row["id"]),
                        user_id=(
                            int(row["user_id"])
                            if row["user_id"] is not None
                            else None
                        ),
                        user_name=str(row["user_name"]),
                        status=str(row["status"]).upper(),
                        created_at=int(row["created_at"]),
                    )
                    for row in cursor.fetchall()
                ]
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal mengambil riwayat login dari database.")
            return []

    def clear_login_logs(self) -> UserOperationResult:
        """Menghapus seluruh catatan riwayat autentikasi dari tabel login_logs.

        Returns:
            UserOperationResult berisi status keberhasilan pembersihan log.
        """
        try:
            with closing(self._open_connection()) as conn:
                conn.execute("DELETE FROM login_logs")
                conn.commit()
                logger.info("Seluruh riwayat login berhasil dibersihkan.")
                return UserOperationResult(
                    True,
                    "Riwayat login berhasil dibersihkan.",
                )
        except (FileNotFoundError, RuntimeError, sqlcipher.Error):
            logger.exception("Gagal membersihkan riwayat login.")
            return UserOperationResult(
                False,
                "Terjadi kesalahan basis data saat membersihkan riwayat login.",
            )
