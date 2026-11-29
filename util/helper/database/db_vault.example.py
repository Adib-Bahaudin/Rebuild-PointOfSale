"""Templat modul brankas kunci database untuk repositori Git.

Salin file ini menjadi database/db_vault.pyx, ganti seluruh nilai byte dengan hasil
dari tools/generate_vault_bytes.py, ubah def _assemble_raw_hex_key menjadi cdef str,
lalu kompilasi menggunakan setup_vault.py.
"""

import hashlib

_MASK = 0x00
_PART_A = bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
_PART_B = bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
_SALT_MASKED = bytes([
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
])


def _assemble_entropy_bytes() -> bytes:
    """Merakit bahan rahasia ter-XOR dan menurunkannya menjadi 32-byte entropy.

    Returns:
        Bytes sepanjang 32 byte sebagai entropy tambahan untuk Windows DPAPI.
    """
    seed = bytes(byte ^ _MASK for byte in (_PART_A + _PART_B))
    salt = bytes(byte ^ _MASK for byte in _SALT_MASKED)
    return hashlib.pbkdf2_hmac(
        hash_name="sha512",
        password=seed,
        salt=salt,
        iterations=256000,
        dklen=32,
    )

def get_dpapi_entropy() -> bytes:
    """Mengambil nilai entropy biner 32-byte untuk proteksi DPAPI.

    Returns:
        Bytes sepanjang 32 byte hasil derivasi kunci dari brankas terkompilasi.
    """
    return _assemble_entropy_bytes()
