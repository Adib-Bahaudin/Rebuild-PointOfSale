"""Definisi tipe statis untuk modul biner database.db_vault."""

def get_dpapi_entropy() -> bytes:
    """Mengambil nilai entropy biner 32-byte untuk proteksi DPAPI.

    Returns:
        Bytes sepanjang 32 byte hasil derivasi kunci dari brankas terkompilasi.
    """