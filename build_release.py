"""Skrip otomatisasi build Nuitka dan pengemasan rilis Velopack untuk BarokahPOS.

Modul ini menjalankan tiga tahapan rilis secara berurutan:
    1. Kompilasi ekstensi Cython db_vault melalui setup_vault.py.
    2. Kompilasi aplikasi PySide6 ke direktori standalone menggunakan Nuitka.
    3. Pengemasan installer dan paket delta Velopack melalui CLI vpk.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Final

from config import APP_ID, APP_NAME, APP_VERSION, ORGANIZATION_NAME

ROOT_DIR: Final[Path] = Path(__file__).resolve().parent
ENTRY_SCRIPT: Final[Path] = ROOT_DIR / "main.py"
VAULT_SETUP_SCRIPT: Final[Path] = ROOT_DIR / "setup_vault.py"
ICON_FILE: Final[Path] = ROOT_DIR / "assets" / "icons" / "B_Log.ico"
ICONS_SOURCE_DIR: Final[Path] = ROOT_DIR / "assets" / "icons"
NUITKA_OUTPUT_DIR: Final[Path] = ROOT_DIR / "build_nuitka"
VELOPACK_OUTPUT_DIR: Final[Path] = ROOT_DIR / "releases"
MAIN_EXE_NAME: Final[str] = f"{APP_NAME}.exe"


def _run_command(command: list[str], step_name: str) -> None:
    """Menjalankan perintah eksternal dan menghentikan proses jika terjadi kegagalan.

    Args:
        command: Daftar argumen perintah yang akan dieksekusi.
        step_name: Nama tahapan build untuk keperluan pesan log.

    Raises:
        RuntimeError: Jika proses eksternal keluar dengan kode status bukan nol.
    """
    print(f"\n=== [{step_name}] ===")
    print("Perintah:", " ".join(command))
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
    _run_command(command, "1/3 Kompilasi Cython db_vault")

    build_dir = ROOT_DIR / "build"
    if build_dir.exists():
        shutil.rmtree(build_dir, ignore_errors=True)

    vault_c_file = ROOT_DIR / "util" / "helper" / "database" / "db_vault.c"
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
        "--include-module=util.helper.database.db_vault",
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
    _run_command(command, "2/3 Kompilasi Nuitka Standalone")

    dist_dir = NUITKA_OUTPUT_DIR / "main.dist"
    if not dist_dir.exists():
        raise FileNotFoundError(
            f"Direktori hasil build Nuitka tidak ditemukan: {dist_dir}"
        )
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
    _run_command(command, "3/3 Pengemasan Velopack (vpk pack)")


def main() -> int:
    """Menjalankan seluruh alur build rilis BarokahPOS.

    Returns:
        int: 0 jika seluruh tahapan berhasil, 1 jika terjadi kesalahan.
    """
    try:
        vpk_path = _validate_prerequisites()
        _build_cython_vault()
        dist_dir = _build_nuitka_standalone()
        _pack_velopack_release(vpk_path, dist_dir)
    except Exception as exc:
        print(f"\n[GAGAL] {exc}", file=sys.stderr)
        return 1

    print(
        f"\n[BERHASIL] Rilis v{APP_VERSION} selesai dikemas di: "
        f"{VELOPACK_OUTPUT_DIR}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())