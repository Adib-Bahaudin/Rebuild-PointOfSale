"""Verifikasi integritas modul brankas sebelum aplikasi BarokahPOS diimpor.

Modul ini hanya bergantung pada pustaka standar dan, bila tersedia, pustaka
``cryptography`` untuk memeriksa tanda tangan Ed25519. Modul ini tidak boleh
mengimpor ``config``, ``database``, atau modul aplikasi lain karena paket
``database`` memuat modul brankas secara eager saat diimpor.
"""

from __future__ import annotations

import base64
import ctypes
import hashlib
import json
import logging
import sys
from ctypes import wintypes
from pathlib import Path
from typing import Final, NoReturn

logger = logging.getLogger(__name__)

_ED25519_PUBLIC_KEY_B64: Final[str] = ""
_EXPECTED_EXE_STEM: Final[str] = "BarokahPOS"
_DEV_EXE_STEMS: Final[tuple[str, ...]] = ("python", "pythonw")
_MANIFEST_NAME: Final[str] = "vault_manifest.json"
_REQUIRED_FIELDS: Final[tuple[str, ...]] = (
    "pyd_name",
    "size",
    "sha256",
    "signature",
    "app_version",
    "require_authenticode",
)
_WTD_UI_NONE: Final[int] = 2
_WTD_REVOKE_NONE: Final[int] = 0
_WTD_CHOICE_FILE: Final[int] = 1
_WTD_STATEACTION_VERIFY: Final[int] = 1
_WTD_STATEACTION_CLOSE: Final[int] = 2
_WTD_CACHE_ONLY_URL_RETRIEVAL: Final[int] = 0x00001000


class _Guid(ctypes.Structure):
    """Representasi struktur GUID Win32 untuk WinVerifyTrust."""

    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _WinTrustFileInfo(ctypes.Structure):
    """Representasi struktur WINTRUST_FILE_INFO untuk verifikasi Authenticode."""

    _fields_ = [
        ("cbStruct", wintypes.DWORD),
        ("pcwszFilePath", wintypes.LPCWSTR),
        ("hFile", wintypes.HANDLE),
        ("pgKnownSubject", ctypes.POINTER(_Guid)),
    ]


class _WinTrustData(ctypes.Structure):
    """Representasi struktur WINTRUST_DATA untuk verifikasi Authenticode."""

    _fields_ = [
        ("cbStruct", wintypes.DWORD),
        ("pPolicyCallbackData", ctypes.c_void_p),
        ("pSIPClientData", ctypes.c_void_p),
        ("dwUIChoice", wintypes.DWORD),
        ("fdwRevocationChecks", wintypes.DWORD),
        ("dwUnionChoice", wintypes.DWORD),
        ("pFile", ctypes.POINTER(_WinTrustFileInfo)),
        ("dwStateAction", wintypes.DWORD),
        ("hWVTStateData", wintypes.HANDLE),
        ("pwszURLReference", wintypes.LPWSTR),
        ("dwProvFlags", wintypes.DWORD),
        ("dwUIContext", wintypes.DWORD),
        ("pSignatureSettings", ctypes.c_void_p),
    ]


def _generic_verify_guid() -> _Guid:
    """Membangun GUID WINTRUST_ACTION_GENERIC_VERIFY_V2.

    Returns:
        Struktur GUID yang menandakan verifikasi Authenticode generik.
    """
    return _Guid(
        Data1=0x00AAC56B,
        Data2=0xCD44,
        Data3=0x11D0,
        Data4=(ctypes.c_ubyte * 8)(0x8C, 0xC2, 0x00, 0xC0, 0x4F, 0xC2, 0x95, 0xEE),
    )


def _verify_authenticode(path: Path) -> bool:
    """Memeriksa tanda tangan Authenticode sebuah berkas melalui WinVerifyTrust.

    Args:
        path: Berkas yang akan diperiksa tanda tangan Authenticode-nya.

    Returns:
        True jika tanda tangan valid dan tepercaya, False jika tidak bertanda
        tangan atau tidak valid.
    """
    if sys.platform != "win32" or not path.is_file():
        return False
    wintrust = ctypes.WinDLL("wintrust", use_last_error=True)
    wintrust.WinVerifyTrust.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(_Guid),
        ctypes.c_void_p,
    ]
    wintrust.WinVerifyTrust.restype = ctypes.c_long
    file_info = _WinTrustFileInfo(
        cbStruct=ctypes.sizeof(_WinTrustFileInfo),
        pcwszFilePath=str(path),
        hFile=None,
        pgKnownSubject=None,
    )
    trust_data = _WinTrustData(
        cbStruct=ctypes.sizeof(_WinTrustData),
        pPolicyCallbackData=None,
        pSIPClientData=None,
        dwUIChoice=_WTD_UI_NONE,
        fdwRevocationChecks=_WTD_REVOKE_NONE,
        dwUnionChoice=_WTD_CHOICE_FILE,
        pFile=ctypes.pointer(file_info),
        dwStateAction=_WTD_STATEACTION_VERIFY,
        hWVTStateData=None,
        pwszURLReference=None,
        dwProvFlags=_WTD_CACHE_ONLY_URL_RETRIEVAL,
        dwUIContext=0,
        pSignatureSettings=None,
    )
    action = _generic_verify_guid()
    result = wintrust.WinVerifyTrust(
        None,
        ctypes.byref(action),
        ctypes.byref(trust_data),
    )
    trust_data.dwStateAction = _WTD_STATEACTION_CLOSE
    wintrust.WinVerifyTrust(None, ctypes.byref(action), ctypes.byref(trust_data))
    return int(result) == 0


def _native_host_executable() -> Path:
    """Membaca path executable host melalui Win32 GetModuleFileNameW.

    Returns:
        Path absolut executable yang sedang menjalankan proses.

    Raises:
        OSError: Jika platform bukan Windows atau path gagal dibaca.
    """
    if sys.platform != "win32":
        raise OSError("Identitas host hanya dapat diperiksa pada Windows.")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetModuleFileNameW.argtypes = [
        wintypes.HMODULE,
        wintypes.LPWSTR,
        wintypes.DWORD,
    ]
    kernel32.GetModuleFileNameW.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)
    length = int(kernel32.GetModuleFileNameW(None, buffer, 32768))
    if length <= 0 or length >= 32768 or not buffer.value:
        raise OSError("Gagal membaca path executable host.")
    return Path(buffer.value).resolve()


def _is_dev_host(host_path: Path) -> bool:
    """Memeriksa apakah host merupakan interpreter Python pengembangan.

    Args:
        host_path: Path executable host.

    Returns:
        True jika nama executable adalah python atau pythonw.
    """
    return host_path.stem.lower() in _DEV_EXE_STEMS


def _resolve_bundle_root(host_path: Path, is_dev: bool) -> Path:
    """Menentukan direktori akar bundle yang memuat modul brankas.

    Args:
        host_path: Path executable host.
        is_dev: Status apakah proses berjalan sebagai eksekusi sumber.

    Returns:
        Direktori proyek pada mode pengembangan, atau direktori executable pada
        mode produksi.
    """
    if is_dev:
        return Path(__file__).resolve().parent
    return host_path.parent


def _read_manifest(manifest_path: Path) -> dict[str, object]:
    """Membaca dan memvalidasi struktur dasar manifest brankas.

    Args:
        manifest_path: Lokasi berkas manifest JSON.

    Returns:
        Isi manifest sebagai kamus.

    Raises:
        ValueError: Jika manifest tidak dapat dibaca atau kekurangan field wajib.
    """
    try:
        raw_value = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Manifest brankas tidak dapat dibaca.") from exc
    if not isinstance(raw_value, dict):
        raise ValueError("Struktur manifest brankas tidak valid.")
    missing = [field for field in _REQUIRED_FIELDS if field not in raw_value]
    if missing:
        raise ValueError(
            "Manifest brankas kekurangan field wajib: " + ", ".join(missing)
        )
    return raw_value


def _canonical_payload(manifest: dict[str, object]) -> bytes:
    """Menyusun byte kanonis yang ditandatangani oleh manifest.

    Args:
        manifest: Isi manifest yang sudah dibaca.

    Returns:
        Byte kanonis berurutan pyd_name, size, sha256, dan app_version.
    """
    payload = (
        f"{manifest['pyd_name']}\n"
        f"{manifest['size']}\n"
        f"{manifest['sha256']}\n"
        f"{manifest['app_version']}"
    )
    return payload.encode("utf-8")


def _sha256_file(path: Path) -> str:
    """Menghitung digest SHA-256 sebuah berkas.

    Args:
        path: Berkas yang akan dihitung digest-nya.

    Returns:
        String heksadesimal SHA-256 sepanjang 64 karakter.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_pyd_digest(manifest: dict[str, object], pyd_path: Path) -> None:
    """Memverifikasi ukuran dan digest SHA-256 modul brankas.

    Args:
        manifest: Isi manifest yang sudah dibaca.
        pyd_path: Berkas modul brankas yang akan diverifikasi.

    Raises:
        ValueError: Jika berkas tidak ada, ukuran berbeda, atau digest berbeda.
    """
    if not pyd_path.is_file():
        raise ValueError("Modul brankas tidak ditemukan pada bundle.")
    expected_size = manifest["size"]
    if not isinstance(expected_size, int):
        raise ValueError("Ukuran modul brankas pada manifest tidak valid.")
    actual_size = pyd_path.stat().st_size
    if actual_size != expected_size:
        raise ValueError("Ukuran modul brankas tidak sesuai dengan manifest.")
    expected_digest = str(manifest["sha256"]).lower()
    if _sha256_file(pyd_path) != expected_digest:
        raise ValueError("Digest modul brankas tidak sesuai dengan manifest.")


def _verify_manifest_signature(
    manifest: dict[str, object],
    public_key_b64: str,
) -> None:
    """Memverifikasi tanda tangan Ed25519 atas manifest brankas.

    Args:
        manifest: Isi manifest yang sudah dibaca.
        public_key_b64: Kunci publik Ed25519 mentah dalam bentuk base64.

    Raises:
        ValueError: Jika kunci publik, tanda tangan, atau pustaka tidak tersedia,
            atau tanda tangan tidak valid.
    """
    signature_b64 = str(manifest.get("signature", "")).strip()
    if not public_key_b64:
        raise ValueError("Kunci publik verifikasi manifest belum dikonfigurasi.")
    if not signature_b64:
        raise ValueError("Manifest brankas tidak memiliki tanda tangan digital.")
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PublicKey,
        )
    except ImportError as exc:
        raise ValueError(
            "Pustaka cryptography tidak tersedia untuk verifikasi manifest."
        ) from exc
    try:
        raw_key = base64.b64decode(public_key_b64, validate=True)
        signature = base64.b64decode(signature_b64, validate=True)
        public_key = Ed25519PublicKey.from_public_bytes(raw_key)
        public_key.verify(signature, _canonical_payload(manifest))
    except (InvalidSignature, ValueError) as exc:
        raise ValueError("Tanda tangan manifest brankas tidak valid.") from exc


def _fail(message: str) -> NoReturn:
    """Menghentikan proses setelah mencatat kegagalan integritas.

    Args:
        message: Pesan kegagalan generik yang aman ditampilkan ke pengguna.
    """
    logger.critical(message)
    print(message, file=sys.stderr)
    sys.exit(1)


def enforce_vault_integrity() -> None:
    """Memverifikasi integritas modul brankas sebelum aplikasi diimpor.

    Pada mode produksi seluruh kegagalan bersifat fatal. Pada mode pengembangan,
    manifest yang belum tersedia hanya menghasilkan peringatan, sedangkan
    ketidakcocokan digest atau tanda tangan tetap menghentikan proses.
    """
    try:
        host_path = _native_host_executable()
    except OSError:
        host_path = Path(sys.executable).resolve()
    is_dev = _is_dev_host(host_path)
    bundle_root = _resolve_bundle_root(host_path, is_dev)
    database_dir = bundle_root / "database"
    manifest_path = database_dir / _MANIFEST_NAME
    if not manifest_path.is_file():
        if is_dev:
            logger.warning(
                "Manifest brankas belum tersedia; verifikasi integritas dilewati."
            )
            return
        _fail("Verifikasi integritas aplikasi gagal dijalankan.")
    try:
        manifest = _read_manifest(manifest_path)
        pyd_name = str(manifest["pyd_name"])
        if Path(pyd_name).name != pyd_name:
            raise ValueError("Nama modul brankas pada manifest tidak valid.")
        pyd_path = database_dir / pyd_name
        _verify_pyd_digest(manifest, pyd_path)
        signature_b64 = str(manifest.get("signature", "")).strip()
        if not signature_b64 or not _ED25519_PUBLIC_KEY_B64:
            if is_dev:
                logger.warning(
                    "Tanda tangan manifest belum tersedia; verifikasi tanda "
                    "tangan dilewati pada mode pengembangan."
                )
            else:
                raise ValueError(
                    "Manifest brankas belum ditandatangani secara digital."
                )
        else:
            _verify_manifest_signature(manifest, _ED25519_PUBLIC_KEY_B64)
        require_authenticode = manifest["require_authenticode"]
        if not isinstance(require_authenticode, bool):
            raise ValueError("Nilai require_authenticode pada manifest tidak valid.")
        if require_authenticode:
            if not _verify_authenticode(host_path):
                raise ValueError(
                    "Executable aplikasi tidak memiliki tanda tangan Authenticode "
                    "yang valid."
                )
            if not _verify_authenticode(pyd_path):
                raise ValueError(
                    "Modul brankas tidak memiliki tanda tangan Authenticode yang valid."
                )
    except ValueError:
        if is_dev:
            _fail("Verifikasi integritas modul brankas gagal.")
        _fail("Verifikasi integritas aplikasi gagal dijalankan.")
