"""Definisi tipe statis untuk modul biner util.helper.database.db_vault."""

from __future__ import annotations

from pathlib import Path

from sqlcipher3 import dbapi2 as sqlcipher

def _arm_application_session() -> None:
    """Mengaktifkan sesi tepercaya aplikasi untuk operasi database.

    Fungsi ini bersifat internal dan bukan bagian dari API publik yang stabil.

    Raises:
        RuntimeError: Jika host, bundle, atau rantai pemanggilan tidak sah.
    """

def _disarm_application_session() -> None:
    """Menonaktifkan sesi dan menghapus token sesi dari memori.

    Fungsi ini bersifat internal dan bukan bagian dari API publik yang stabil.
    """

def _assert_trusted_invocation(
    policy: str,
    db_path: object,
    vault_path: object,
) -> None:
    """Memastikan operasi database dipanggil dari konteks aplikasi tepercaya.

    Fungsi ini bersifat internal dan bukan bagian dari API publik yang stabil.

    Args:
        policy: Nama kebijakan operasi database.
        db_path: Path database yang akan dibuka, atau None.
        vault_path: Path brankas yang akan dipakai, atau None.

    Raises:
        RuntimeError: Jika pemanggilan tidak memenuhi kebijakan keamanan.
    """

def has_vault_key(vault_path: Path | None = None) -> bool:
    """Memeriksa apakah file brankas kunci lokal sudah tersedia di disk.

    Args:
        vault_path: Lokasi file vault opsional. Default menggunakan VAULT_KEY_PATH.

    Returns:
        True jika file brankas ada dan merupakan file valid, False jika belum.
    """

def open_encrypted_connection(
    db_path: Path,
    *,
    vault_path: Path | None = None,
    allow_create_key: bool = False,
) -> sqlcipher.Connection:
    """Membuka koneksi SQLCipher terenkripsi tanpa mengekspos kunci keluar modul.

    Args:
        db_path: Lokasi file database SQLCipher target.
        vault_path: Lokasi file vault.bin opsional. Default menggunakan VAULT_KEY_PATH.
        allow_create_key: Jika True, mengizinkan pembuatan vault.bin baru saat
            belum tersedia.

    Returns:
        Objek koneksi database terenkripsi yang telah terverifikasi.
    """

def export_connection_to_local_db(
    source_conn: sqlcipher.Connection,
    target_db_path: Path,
    *,
    vault_path: Path | None = None,
    allow_create_key: bool = True,
) -> None:
    """Mengekspor koneksi sumber ke database lokal terenkripsi DEK tanpa ekspos kunci.

    Args:
        source_conn: Koneksi SQLCipher sumber yang sudah terbuka.
        target_db_path: Lokasi file database tujuan staging hasil ekspor.
        vault_path: Lokasi file vault.bin opsional. Default menggunakan VAULT_KEY_PATH.
        allow_create_key: Jika True, otomatis membangkitkan vault.bin baru jika
            belum tersedia pada mesin saat ini.
    """
