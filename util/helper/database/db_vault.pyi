"""Definisi tipe statis untuk modul biner database.db_vault."""

from pathlib import Path
from typing import Any


def open_secure_connection(db_path: Path) -> Any:
    """Membuka koneksi SQLCipher terverifikasi tanpa mengembalikan nilai kunci.

    Args:
        db_path: Lokasi file database SQLCipher.

    Returns:
        Objek koneksi database SQLCipher yang aktif.
    """

def get_dpapi_entropy() -> bytes:
    """Mengambil nilai entropy biner 32-byte untuk proteksi DPAPI.

    Returns:
        Bytes sepanjang 32 byte hasil derivasi kunci dari brankas terkompilasi.
    """