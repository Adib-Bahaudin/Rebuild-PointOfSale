"""Manajer kunci enkripsi database berbasis Random DEK dan Windows DPAPI.

Modul ini menghasilkan kunci acak 256-bit yang unik untuk setiap instalasi,
melindunginya menggunakan Windows DPAPI bersama entropy dari db_vault, serta
menyimpannya secara atomik ke file brankas lokal.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import logging
import os
from pathlib import Path
import secrets
import sys
import tempfile
from typing import Final

from config import VAULT_KEY_PATH
from util.helper.database.db_vault import get_dpapi_entropy

logger = logging.getLogger(__name__)

_DEK_BYTE_LENGTH: Final[int] = 32
_CRYPTPROTECT_UI_FORBIDDEN: Final[int] = 0x01


class _DataBlob(ctypes.Structure):
    """Representasi struktur Win32 DATA_BLOB untuk operasi DPAPI."""

    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _ensure_windows_platform() -> None:
    """Memastikan modul dijalankan pada sistem operasi Windows.

    Raises:
        RuntimeError: Jika sistem operasi saat ini bukan Windows.
    """
    if sys.platform != "win32":
        raise RuntimeError(
            "Proteksi kunci DPAPI hanya didukung pada sistem operasi Windows."
        )


def _bytes_to_blob(data: bytes) -> tuple[_DataBlob, ctypes.Array[ctypes.c_char]]:
    """Mengonversi objek bytes menjadi struktur _DataBlob beserta buffer-nya.

    Args:
        data: Data biner yang akan dibungkus ke dalam struktur Win32 DATA_BLOB.

    Returns:
        Tuple berisi objek _DataBlob dan buffer ctypes agar memori tetap hidup
        selama pemanggilan API Windows berlangsung.
    """
    buffer = ctypes.create_string_buffer(data, len(data))
    blob = _DataBlob(
        cbData=len(data),
        pbData=ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)),
    )
    return blob, buffer


def _free_dpapi_buffer(blob: _DataBlob) -> None:
    """Membebaskan memori yang dialokasikan oleh Windows DPAPI menggunakan LocalFree.

    Args:
        blob: Struktur _DataBlob keluaran dari CryptProtectData atau CryptUnprotectData.
    """
    if sys.platform != "win32" or not bool(blob.pbData):
        return
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL
    kernel32.LocalFree(ctypes.cast(blob.pbData, ctypes.c_void_p))


def protect_bytes(plaintext: bytes, entropy: bytes) -> bytes:
    """Mengenkripsi data biner menggunakan Windows DPAPI dan entropy tambahan.

    Args:
        plaintext: Data mentah yang akan dilindungi.
        entropy: Nilai rahasia tambahan (entropy) untuk memperkuat enkripsi DPAPI.

    Returns:
        Data biner terenkripsi yang terikat pada profil pengguna Windows saat ini.

    Raises:
        ValueError: Jika plaintext atau entropy kosong.
        RuntimeError: Jika dijalankan di luar Windows atau pemanggilan DPAPI gagal.
    """
    _ensure_windows_platform()
    if not plaintext:
        raise ValueError("Data plaintext tidak boleh kosong.")
    if not entropy:
        raise ValueError("Nilai entropy tidak boleh kosong.")

    if sys.platform != "win32":
        raise RuntimeError("DPAPI hanya tersedia di Windows.")

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DataBlob),
        wintypes.LPCWSTR,
        ctypes.POINTER(_DataBlob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DataBlob),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL

    data_in, _in_buf = _bytes_to_blob(plaintext)
    entropy_blob, _entropy_buf = _bytes_to_blob(entropy)
    data_out = _DataBlob()

    success = crypt32.CryptProtectData(
        ctypes.byref(data_in),
        None,
        ctypes.byref(entropy_blob),
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(data_out),
    )
    if not success:
        error_code = ctypes.get_last_error()
        raise RuntimeError(
            f"Gagal mengenkripsi kunci menggunakan Windows DPAPI (kode: {error_code})."
        )

    try:
        return ctypes.string_at(data_out.pbData, data_out.cbData)
    finally:
        _free_dpapi_buffer(data_out)


def unprotect_bytes(ciphertext: bytes, entropy: bytes) -> bytes:
    """Mendekripsi data biner yang dilindungi Windows DPAPI dan entropy tambahan.

    Args:
        ciphertext: Data terenkripsi hasil dari fungsi protect_bytes.
        entropy: Nilai entropy yang sama dengan saat enkripsi dilakukan.

    Returns:
        Data biner asli (plaintext) hasil dekripsi.

    Raises:
        ValueError: Jika ciphertext atau entropy kosong.
        RuntimeError: Jika dijalankan di luar Windows atau dekripsi DPAPI gagal.
    """
    _ensure_windows_platform()
    if not ciphertext:
        raise ValueError("Data ciphertext tidak boleh kosong.")
    if not entropy:
        raise ValueError("Nilai entropy tidak boleh kosong.")

    if sys.platform != "win32":
        raise RuntimeError("DPAPI hanya tersedia di Windows.")

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DataBlob),
        ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(_DataBlob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DataBlob),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL

    data_in, _in_buf = _bytes_to_blob(ciphertext)
    entropy_blob, _entropy_buf = _bytes_to_blob(entropy)
    data_out = _DataBlob()

    success = crypt32.CryptUnprotectData(
        ctypes.byref(data_in),
        None,
        ctypes.byref(entropy_blob),
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(data_out),
    )
    if not success:
        error_code = ctypes.get_last_error()
        raise RuntimeError(
            f"Gagal mendekripsi kunci menggunakan Windows DPAPI (kode: {error_code})."
        )

    try:
        return ctypes.string_at(data_out.pbData, data_out.cbData)
    finally:
        _free_dpapi_buffer(data_out)


def _write_bytes_atomic(target_path: Path, data: bytes) -> None:
    """Menulis data biner secara atomik agar file tidak korup saat terjadi gangguan.

    Args:
        target_path: Lokasi file tujuan akhir.
        data: Data biner yang akan ditulis ke disk.
    """
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.",
        suffix=".tmp",
        dir=str(target_path.parent),
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as temp_file:
            temp_file.write(data)
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.replace(temp_path, target_path)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def has_vault_key(vault_path: Path | None = None) -> bool:
    """Memeriksa apakah file brankas kunci lokal sudah tersedia.

    Args:
        vault_path: Lokasi file vault opsional. Default menggunakan VAULT_KEY_PATH.

    Returns:
        True jika file brankas ada dan merupakan file valid, False jika belum.
    """
    target = vault_path if vault_path is not None else VAULT_KEY_PATH
    return target.exists() and target.is_file()


def get_or_create_database_key(
    vault_path: Path | None = None,
    *,
    allow_create: bool = True,
) -> str:
    """Mengambil kunci SQLCipher lokal atau membuat kunci acak baru jika belum ada.

    Args:
        vault_path: Lokasi file vault opsional. Default menggunakan VAULT_KEY_PATH.
        allow_create: Jika True, otomatis membuat Random DEK baru saat file belum ada.

    Returns:
        String heksadesimal 64 karakter (256-bit) untuk PRAGMA key SQLCipher.

    Raises:
        FileNotFoundError: Jika file vault belum ada dan allow_create bernilai False.
        RuntimeError: Jika dekripsi gagal atau panjang kunci tidak sesuai 32 byte.
    """
    target = vault_path if vault_path is not None else VAULT_KEY_PATH
    entropy = get_dpapi_entropy()

    if target.exists() and target.is_file():
        encrypted_dek = target.read_bytes()
        raw_dek = unprotect_bytes(encrypted_dek, entropy)
        if len(raw_dek) != _DEK_BYTE_LENGTH:
            raise RuntimeError(
                "Ukuran kunci hasil dekripsi tidak valid (bukan 32 byte)."
            )
        return raw_dek.hex()

    if not allow_create:
        raise FileNotFoundError(
            f"File brankas kunci tidak ditemukan di: {target.resolve()}"
        )

    raw_dek = secrets.token_bytes(_DEK_BYTE_LENGTH)
    encrypted_dek = protect_bytes(raw_dek, entropy)
    _write_bytes_atomic(target, encrypted_dek)
    logger.info("Kunci enkripsi database unik berhasil dibuat di: %s", target)
    return raw_dek.hex()