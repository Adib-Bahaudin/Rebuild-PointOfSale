"""Paket utilitas koneksi dan inisialisasi database SQLite aplikasi POS."""

from __future__ import annotations

from typing import TYPE_CHECKING

from database.db_connection import create_sqlite_connection

if TYPE_CHECKING:
    from database.initdatabase import InitDatabase

__all__ = [
    "InitDatabase",
    "create_sqlite_connection",
]


def __getattr__(name: str) -> object:
    """Memuat orkestrator database hanya saat atributnya diakses.

    Args:
        name: Nama atribut paket yang diminta.

    Returns:
        Kelas InitDatabase jika nama atribut sesuai.

    Raises:
        AttributeError: Jika nama atribut tidak tersedia pada paket.
    """
    if name == "InitDatabase":
        from database.initdatabase import InitDatabase

        return InitDatabase
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
