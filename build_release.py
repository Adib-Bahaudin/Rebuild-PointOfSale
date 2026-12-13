"""Skrip otomatisasi build Nuitka dan pengemasan rilis Velopack untuk BarokahPOS.

Modul ini menjalankan tiga tahapan rilis secara berurutan:
    1. Kompilasi ekstensi Cython db_vault melalui setup_vault.py.
    2. Kompilasi aplikasi PySide6 ke direktori standalone menggunakan Nuitka.
    3. Pengemasan installer dan paket delta Velopack melalui CLI vpk.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Final

from config import APP_ID, APP_NAME, APP_VERSION, ORGANIZATION_NAME

ROOT_DIR: Final[Path] = Path(__file__).resolve().parent
ENTRY_SCRIPT: Final[Path] = ROOT_DIR / "main.py"
VAULT_SETUP_SCRIPT: Final[Path] = ROOT_DIR / "setup_vault.py"
MANIFEST_SCRIPT: Final[Path] = ROOT_DIR / "tools" / "build_vault_manifest.py"
MANIFEST_PATH: Final[Path] = ROOT_DIR / "database" / "vault_manifest.json"
VAULT_PYX_PATH: Final[Path] = ROOT_DIR / "database" / "db_vault.pyx"
ICON_FILE: Final[Path] = ROOT_DIR / "assets" / "icons" / "B_Log.ico"
ICONS_SOURCE_DIR: Final[Path] = ROOT_DIR / "assets" / "icons"
NUITKA_OUTPUT_DIR: Final[Path] = ROOT_DIR / "build_nuitka"
VELOPACK_OUTPUT_DIR: Final[Path] = ROOT_DIR / "releases"
MAIN_EXE_NAME: Final[str] = f"{APP_NAME}.exe"
DEFAULT_TIMESTAMP_URL: Final[str] = "http://timestamp.digicert.com"


def _sha256_file(path: Path) -> str:
    """Menghitung digest SHA-256 sebuah berkas build.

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


def _find_vault_pyd() -> Path:
    """Mencari satu-satunya berkas modul brankas hasil kompilasi Cython.

    Returns:
        Path berkas .pyd modul brankas.

    Raises:
        FileNotFoundError: Jika tidak ada atau terdapat lebih dari satu berkas.
    """
    candidates = sorted((ROOT_DIR / "database").glob("db_vault*.pyd"))
    if len(candidates) != 1:
        raise FileNotFoundError(
            "Harus ada tepat satu database/db_vault*.pyd setelah kompilasi."
        )
    return candidates[0]


def _generate_vault_manifest(pyd_path: Path) -> None:
    """Membuat manifest integritas untuk modul brankas hasil kompilasi.

    Args:
        pyd_path: Berkas modul brankas yang akan dijelaskan manifest.
    """
    command = [
        sys.executable,
        str(MANIFEST_SCRIPT),
        "--pyd",
        str(pyd_path),
        "--version",
        APP_VERSION,
        "--out",
        str(MANIFEST_PATH),
    ]
    key_path = os.environ.get("BPS_MANIFEST_KEY", "").strip()
    if key_path:
        command.extend(["--key", key_path])
    require_authenticode = (
        os.environ.get("BPS_REQUIRE_AUTHENTICODE", "").strip() == "1"
        or bool(os.environ.get("BPS_SIGN_CERT", "").strip())
    )
    if require_authenticode:
        command.append("--require-authenticode")
    _run_command(command, "3/5 Manifest integritas brankas")


def _sign_binary(path: Path, step_name: str) -> None:
    """Menandatangani berkas biner dengan Authenticode bila dikonfigurasi.

    Args:
        path: Berkas biner yang akan ditandatangani.
        step_name: Nama tahapan untuk pesan log.

    Raises:
        FileNotFoundError: Jika sertifikat dikonfigurasi tetapi signtool tidak ada.
    """
    thumbprint = os.environ.get("BPS_SIGN_CERT", "").strip()
    if not thumbprint:
        return
    signtool = os.environ.get("BPS_SIGNTOOL", "").strip() or shutil.which("signtool")
    if signtool is None:
        raise FileNotFoundError(
            "signtool tidak ditemukan di PATH untuk penandatanganan Authenticode."
        )
    timestamp_url = (
        os.environ.get("BPS_TIMESTAMP_URL", "").strip() or DEFAULT_TIMESTAMP_URL
    )
    command = [
        signtool,
        "sign",
        "/sha1",
        thumbprint,
        "/fd",
        "SHA256",
        "/tr",
        timestamp_url,
        "/td",
        "SHA256",
        str(path),
    ]
    _run_command(command, step_name)


def _validate_release_artifacts(dist_dir: Path) -> None:
    """Memastikan guard, manifest, dan digest modul brankas konsisten.

    Args:
        dist_dir: Direktori standalone hasil kompilasi Nuitka.

    Raises:
        RuntimeError: Jika guard tidak ada, manifest hilang, atau digest berbeda.
        FileNotFoundError: Jika berkas wajib tidak ditemukan.
    """
    if not VAULT_PYX_PATH.is_file():
        raise FileNotFoundError(f"Berkas brankas tidak ditemukan: {VAULT_PYX_PATH}")
    pyx_text = VAULT_PYX_PATH.read_text(encoding="utf-8")
    if "_assert_trusted_invocation" not in pyx_text:
        raise RuntimeError("database/db_vault.pyx tidak memuat guard akses database.")
    if not MANIFEST_PATH.is_file():
        raise FileNotFoundError(
            f"Manifest brankas tidak ditemukan: {MANIFEST_PATH}"
        )
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    pyd_path = _find_vault_pyd()
    if manifest.get("size") != pyd_path.stat().st_size:
        raise RuntimeError("Ukuran modul brankas tidak sesuai dengan manifest.")
    if manifest.get("sha256") != _sha256_file(pyd_path):
        raise RuntimeError("Digest modul brankas tidak sesuai dengan manifest.")
    dist_pyd = dist_dir / "database" / str(manifest.get("pyd_name"))
    if not dist_pyd.is_file() or manifest.get("sha256") != _sha256_file(dist_pyd):
        raise RuntimeError("Modul brankas di bundle hilang atau tidak sesuai manifest.")


def _run_command(command: list[str], step_name: str) -> None:
    """Menjalankan perintah eksternal dan menghentikan proses jika terjadi kegagalan.

    Args:
        command: Daftar argumen perintah yang akan dieksekusi.
        step_name: Nama tahapan build untuk keperluan pesan log.

    Raises:
        RuntimeError: Jika proses eksternal keluar dengan kode status bukan nol.
    """
    print(f"\n=== [{step_name}] ===", flush=True)
    print("Perintah:", " ".join(command), flush=True)
    completed = subprocess.run(command, cwd=ROOT_DIR, check=False)
    if completed.returncode != 0:
        raise RuntimeError(
            f"Tahap '{step_name}' gagal dengan kode keluar {completed.returncode}."
        )


def _format_windows_version(semver: str) -> str:
    """Mengonversi versi SemVer tiga segmen menjadi format empat segmen Windows.

    Args:
        semver: String versi aplikasi seperti '2.0.0'.

    Returns:
        String versi empat segmen seperti '2.0.0.0'.
    """
    clean = semver.split("-", maxsplit=1)[0].strip()
    parts = [part for part in clean.split(".") if part.isdigit()]
    while len(parts) < 4:
        parts.append("0")
    return ".".join(parts[:4])


def _validate_prerequisites() -> str:
    """Memvalidasi keberadaan file wajib dan ketersediaan CLI vpk sebelum build.

    Returns:
        Path absolut menuju executable CLI vpk.

    Raises:
        FileNotFoundError: Jika file ikon, entry script, atau CLI vpk tidak ditemukan.
    """
    if not ENTRY_SCRIPT.exists():
        raise FileNotFoundError(f"Entry script tidak ditemukan: {ENTRY_SCRIPT}")

    if not ICON_FILE.exists():
        raise FileNotFoundError(
            f"File ikon tidak ditemukan di {ICON_FILE}. "
            "Salin B_Log.ico ke folder assets/icons terlebih dahulu."
        )

    vpk_path = shutil.which("vpk")
    if vpk_path is None:
        raise FileNotFoundError(
            "Velopack CLI (vpk) tidak ditemukan di PATH. "
            "Jalankan 'dotnet tool install -g vpk' lalu buka ulang terminal."
        )

    return vpk_path


def _build_cython_vault() -> None:
    """Mengompilasi ulang modul Cython db_vault agar biner .pyd selalu mutakhir."""
    if not VAULT_SETUP_SCRIPT.exists():
        return

    command = [
        sys.executable,
        str(VAULT_SETUP_SCRIPT),
        "build_ext",
        "--inplace",
    ]
    _run_command(command, "1/5 Kompilasi Cython db_vault")

    build_dir = ROOT_DIR / "build"
    if build_dir.exists():
        shutil.rmtree(build_dir, ignore_errors=True)

    vault_c_file = ROOT_DIR / "database" / "db_vault.c"
    vault_c_file.unlink(missing_ok=True)


def _build_nuitka_standalone() -> Path:
    """Mengompilasi aplikasi POS ke bundle standalone menggunakan Nuitka.

    Returns:
        Path direktori dist hasil kompilasi Nuitka.

    Raises:
        FileNotFoundError: Jika direktori hasil kompilasi tidak ditemukan.
    """
    if NUITKA_OUTPUT_DIR.exists():
        shutil.rmtree(NUITKA_OUTPUT_DIR)

    win_version = _format_windows_version(APP_VERSION)
    command = [
        sys.executable,
        "-m",
        "nuitka",
        "--standalone",
        "--windows-console-mode=disable",
        "--enable-plugin=pyside6",
        "--include-qt-plugins=iconengines,imageformats,platforms,styles",
        "--include-package=velopack",
        "--include-package=sqlcipher3",
        "--include-package=pyqttoast",
        "--include-package-data=pyqttoast",
        "--include-package=cryptography",
        "--include-module=database.db_vault",
        "--include-module=bootstrap_integrity",
        "--include-module=secrets",
        "--include-module=tempfile",
        "--include-module=hashlib",
        "--include-module=logging",
        "--include-module=ctypes.wintypes",
        f"--include-data-file={MANIFEST_PATH}=database/vault_manifest.json",
        f"--include-data-dir={ICONS_SOURCE_DIR}=assets/icons",
        f"--windows-icon-from-ico={ICON_FILE}",
        f"--company-name={ORGANIZATION_NAME}",
        f"--product-name={APP_NAME}",
        f"--file-version={win_version}",
        f"--product-version={win_version}",
        f"--output-filename={MAIN_EXE_NAME}",
        f"--output-dir={NUITKA_OUTPUT_DIR}",
        "--assume-yes-for-downloads",
        str(ENTRY_SCRIPT),
    ]
    _run_command(command, "4/5 Kompilasi Nuitka Standalone")

    dist_dir = NUITKA_OUTPUT_DIR / "main.dist"
    if not dist_dir.exists():
        raise FileNotFoundError(
            f"Direktori hasil build Nuitka tidak ditemukan: {dist_dir}"
        )
    executable_path = dist_dir / MAIN_EXE_NAME
    if executable_path.is_file():
        _sign_binary(executable_path, "5/5 Authenticode executable")
    return dist_dir


def _pack_velopack_release(vpk_path: str, dist_dir: Path) -> None:
    """Mengemas direktori standalone Nuitka menjadi installer dan paket Velopack.

    Args:
        vpk_path: Lokasi executable CLI vpk.
        dist_dir: Direktori output standalone dari Nuitka.
    """
    VELOPACK_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    command = [
        vpk_path,
        "pack",
        "--packId",
        APP_ID,
        "--packVersion",
        APP_VERSION,
        "--packDir",
        str(dist_dir),
        "--mainExe",
        MAIN_EXE_NAME,
        "--packTitle",
        APP_NAME,
        "--packAuthors",
        ORGANIZATION_NAME,
        "--icon",
        str(ICON_FILE),
        "--outputDir",
        str(VELOPACK_OUTPUT_DIR),
    ]
    thumbprint = os.environ.get("BPS_SIGN_CERT", "").strip()
    if thumbprint:
        timestamp_url = (
            os.environ.get("BPS_TIMESTAMP_URL", "").strip() or DEFAULT_TIMESTAMP_URL
        )
        command.extend([
            "--signParams",
            f"/sha1 {thumbprint} /fd SHA256 /tr {timestamp_url} /td SHA256",
            "--signExclude",
            r"\.pyd$",
        ])
    _run_command(command, "Pengemasan Velopack (vpk pack)")


def main() -> int:
    """Menjalankan seluruh alur build rilis BarokahPOS.

    Returns:
        int: 0 jika seluruh tahapan berhasil, 1 jika terjadi kesalahan.
    """
    try:
        vpk_path = _validate_prerequisites()
        _build_cython_vault()
        pyd_path = _find_vault_pyd()
        _sign_binary(pyd_path, "2/5 Authenticode brankas")
        _generate_vault_manifest(pyd_path)
        dist_dir = _build_nuitka_standalone()
        dist_pyd = next((dist_dir / "database").glob("db_vault*.pyd"))
        _generate_vault_manifest(dist_pyd)
        shutil.copy2(MANIFEST_PATH, dist_dir / "database" / MANIFEST_PATH.name)
        _validate_release_artifacts(dist_dir)
        _pack_velopack_release(vpk_path, dist_dir)
    except Exception as exc:
        print(f"\n[GAGAL] {exc}", file=sys.stderr)
        return 1

    print(
        f"\n[BERHASIL] Rilis v{APP_VERSION} selesai dikemas di: {VELOPACK_OUTPUT_DIR}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
