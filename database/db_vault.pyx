"""Templat modul brankas kunci dan koneksi database untuk repositori Git.

Salin file ini menjadi util/helper/database/db_vault.pyx, ganti seluruh nilai
byte dengan hasil dari util/helper/database/init/generate_vault_bytes.py, ubah
konstanta, fungsi internal, dan variabel sensitif menjadi cdef, lalu kompilasi
menggunakan setup_vault.py.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import hashlib
import logging
import os
from pathlib import Path
import secrets
import sys
import tempfile
from typing import Any, Final, cast

from sqlcipher3 import dbapi2 as sqlcipher

from config import VAULT_KEY_PATH

logger = logging.getLogger(__name__)

cdef int _MASK = 0x4E
cdef bytes _PART_A = bytes([0xF7, 0xB3, 0x98, 0x64, 0x1C, 0x25, 0x13, 0x72])
cdef bytes _PART_B = bytes([0x11, 0xEC, 0x32, 0xEB, 0x66, 0xA9, 0x1A, 0x0E])
cdef bytes _SALT_MASKED = bytes([
    0x29, 0xB7, 0x79, 0x0B, 0xDC, 0x93, 0x27, 0x25,
    0xDF, 0x18, 0xC7, 0x9F, 0x9A, 0x55, 0x3E, 0xF2
])

cdef int _DEK_BYTE_LENGTH = 32
cdef int _CRYPTPROTECT_UI_FORBIDDEN = 0x01
cdef int _PBKDF2_ITERATIONS = 256000

__all__ = [
    "export_connection_to_local_db",
    "has_vault_key",
    "open_encrypted_connection",
]


class _DataBlob(ctypes.Structure):
    """Representasi struktur Win32 DATA_BLOB untuk operasi DPAPI."""

    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


cdef object _ensure_windows_platform():
    """Memastikan modul dijalankan pada sistem operasi Windows.

    Raises:
        RuntimeError: Jika sistem operasi saat ini bukan Windows.
    """
    if sys.platform != "win32":
        raise RuntimeError(
            "Proteksi kunci DPAPI hanya didukung pada sistem operasi Windows."
        )


cdef tuple _bytes_to_blob(bytes data):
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


cdef object _zero_ctypes_buffer(object buffer, Py_ssize_t length):
    """Menghapus isi buffer ctypes sensitif di memori dengan angka nol.

    Args:
        buffer: Buffer array karakter ctypes yang akan dibersihkan.
        length: Panjang byte yang akan dinolkan.
    """
    if length > 0:
        ctypes.memset(ctypes.addressof(buffer), 0, length)


cdef object _free_dpapi_buffer(object blob, bint wipe_memory=False):
    """Membebaskan memori yang dialokasikan oleh Windows DPAPI dengan LocalFree.

    Args:
        blob: Struktur _DataBlob keluaran CryptProtectData atau CryptUnprotectData.
        wipe_memory: Jika True, memori buffer dinolkan terlebih dahulu sebelum
            dibebaskan dari sistem.
    """
    if sys.platform != "win32" or not bool(blob.pbData):
        return
    if wipe_memory and blob.cbData > 0:
        ptr_addr = ctypes.cast(blob.pbData, ctypes.c_void_p).value
        if ptr_addr is not None:
            ctypes.memset(ptr_addr, 0, blob.cbData)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL
    kernel32.LocalFree(ctypes.cast(blob.pbData, ctypes.c_void_p))


cdef bytes _assemble_entropy_bytes():
    """Merakit bahan rahasia ter-XOR dan menurunkannya menjadi 32-byte entropy.

    Returns:
        Bytes sepanjang 32 byte sebagai entropy tambahan untuk Windows DPAPI.
    """
    cdef bytes seed = bytes(byte ^ _MASK for byte in (_PART_A + _PART_B))
    cdef bytes salt = bytes(byte ^ _MASK for byte in _SALT_MASKED)
    return hashlib.pbkdf2_hmac(
        hash_name="sha512",
        password=seed,
        salt=salt,
        iterations=_PBKDF2_ITERATIONS,
        dklen=_DEK_BYTE_LENGTH,
    )


cdef bytes _protect_bytes(bytes plaintext, bytes entropy):
    """Mengenkripsi data biner secara internal memakai Windows DPAPI.

    Args:
        plaintext: Data mentah yang akan dilindungi.
        entropy: Nilai rahasia tambahan untuk memperkuat enkripsi DPAPI.

    Returns:
        Data biner terenkripsi yang terikat pada profil pengguna Windows aktif.

    Raises:
        ValueError: Jika plaintext atau entropy kosong.
        RuntimeError: Jika dijalankan di luar Windows atau enkripsi DPAPI gagal.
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

    data_in, in_buf = _bytes_to_blob(plaintext)
    entropy_blob, entropy_buf = _bytes_to_blob(entropy)
    data_out = _DataBlob()

    try:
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
        return ctypes.string_at(data_out.pbData, data_out.cbData)
    finally:
        _zero_ctypes_buffer(in_buf, len(plaintext))
        _zero_ctypes_buffer(entropy_buf, len(entropy))
        _free_dpapi_buffer(data_out, False)


cdef bytes _unprotect_bytes(bytes ciphertext, bytes entropy):
    """Mendekripsi data biner DPAPI secara internal dengan pembersihan memori.

    Args:
        ciphertext: Data terenkripsi hasil dari fungsi _protect_bytes.
        entropy: Nilai entropy yang sama dengan saat enkripsi dilakukan.

    Returns:
        Data biner asli hasil dekripsi.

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

    data_in, in_buf = _bytes_to_blob(ciphertext)
    entropy_blob, entropy_buf = _bytes_to_blob(entropy)
    data_out = _DataBlob()

    try:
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
        return ctypes.string_at(data_out.pbData, data_out.cbData)
    finally:
        _zero_ctypes_buffer(in_buf, len(ciphertext))
        _zero_ctypes_buffer(entropy_buf, len(entropy))
        _free_dpapi_buffer(data_out, True)


cdef object _write_bytes_atomic(object target_path, bytes data):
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


cdef str _get_or_create_database_key(object vault_path, bint allow_create):
    """Mengambil atau membuat kunci SQLCipher 256-bit hanya untuk pemakaian internal.

    Args:
        vault_path: Lokasi file vault opsional. Default menggunakan VAULT_KEY_PATH.
        allow_create: Jika True, otomatis membuat Random DEK baru saat file belum ada.

    Returns:
        String heksadesimal 64 karakter khusus untuk PRAGMA key internal.

    Raises:
        FileNotFoundError: Jika file vault belum ada dan allow_create bernilai False.
        RuntimeError: Jika dekripsi gagal atau panjang kunci tidak sesuai 32 byte.
    """
    target = vault_path if vault_path is not None else VAULT_KEY_PATH
    cdef bytes entropy = _assemble_entropy_bytes()
    cdef bytes encrypted_dek
    cdef bytes raw_dek
    cdef str hex_key

    if target.exists() and target.is_file():
        encrypted_dek = target.read_bytes()
        raw_dek = _unprotect_bytes(encrypted_dek, entropy)
        del entropy
        if len(raw_dek) != _DEK_BYTE_LENGTH:
            del raw_dek
            raise RuntimeError(
                "Ukuran kunci hasil dekripsi tidak valid (bukan 32 byte)."
            )
        hex_key = raw_dek.hex()
        del raw_dek
        return hex_key

    if not allow_create:
        del entropy
        raise FileNotFoundError(
            f"File brankas kunci tidak ditemukan di: {target.resolve()}"
        )

    raw_dek = secrets.token_bytes(_DEK_BYTE_LENGTH)
    encrypted_dek = _protect_bytes(raw_dek, entropy)
    del entropy
    _write_bytes_atomic(target, encrypted_dek)
    logger.info("Kunci enkripsi database unik berhasil dibuat di: %s", target)
    hex_key = raw_dek.hex()
    del raw_dek
    return hex_key


def has_vault_key(vault_path: Path | None = None) -> bool:
    """Memeriksa apakah file brankas kunci lokal sudah tersedia di disk.

    Args:
        vault_path: Lokasi file vault opsional. Default menggunakan VAULT_KEY_PATH.

    Returns:
        True jika file brankas ada dan merupakan file valid, False jika belum.
    """
    target = vault_path if vault_path is not None else VAULT_KEY_PATH
    return target.exists() and target.is_file()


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

    Raises:
        FileNotFoundError: Jika file vault.bin tidak ditemukan saat
            allow_create_key bernilai False.
        RuntimeError: Jika dekripsi DPAPI atau validasi skema database gagal.
    """
    cdef str hex_key = _get_or_create_database_key(vault_path, allow_create_key)
    cdef str pragma_sql = f"PRAGMA key = \"x'{hex_key}'\";"
    del hex_key

    conn: Any = sqlcipher.connect(str(db_path))
    try:
        conn.execute(pragma_sql)
        del pragma_sql
        conn.execute("PRAGMA cipher_compatibility = 4;")
        conn.execute("SELECT count(*) FROM sqlite_master;").fetchone()
    except sqlcipher.DatabaseError as exc:
        conn.close()
        raise RuntimeError(
            "Gagal membuka koneksi database terenkripsi."
        ) from exc
    return cast(sqlcipher.Connection, conn)


def export_connection_to_local_db(
    source_conn: sqlcipher.Connection,
    target_db_path: Path,
    *,
    vault_path: Path | None = None,
    allow_create_key: bool = True,
) -> None:
    """Mengekspor koneksi sumber ke database lokal terenkripsi DEK tanpa ekspos kunci.

    Args:
        source_conn: Koneksi SQLCipher sumber yang sudah terbuka (misalnya file backup).
        target_db_path: Lokasi file database tujuan staging hasil ekspor.
        vault_path: Lokasi file vault.bin opsional. Default menggunakan VAULT_KEY_PATH.
        allow_create_key: Jika True, otomatis membangkitkan vault.bin baru jika
            belum tersedia pada mesin saat ini.

    Raises:
        FileNotFoundError: Jika file vault.bin belum ada dan allow_create_key False.
        RuntimeError: Jika proses DPAPI atau pembuatan DEK gagal.
        sqlcipher.Error: Jika operasi ATTACH, sqlcipher_export, atau DETACH gagal.
    """
    cdef str local_hex_key = _get_or_create_database_key(vault_path, allow_create_key)
    cdef str attach_sql = f"ATTACH DATABASE ? AS restored_db KEY \"x'{local_hex_key}'\";"
    del local_hex_key

    source_conn.commit()
    source_conn.execute(attach_sql, (str(target_db_path),))
    del attach_sql
    try:
        source_conn.execute("SELECT sqlcipher_export('restored_db');")
        source_conn.commit()
    finally:
        source_conn.execute("DETACH DATABASE restored_db;")