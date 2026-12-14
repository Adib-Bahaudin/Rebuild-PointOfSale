"""Modul untuk inisialisasi akun super user pertama.

Modul ini digunakan secara eksklusif untuk membuat akun master
pada saat pengaturan awal sistem. Skrip akan menolak eksekusi
jika sudah terdapat pengguna di dalam basis data.
"""

from __future__ import annotations

import ctypes
import getpass
import hashlib
import logging
import os
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path
from typing import TextIO

from sqlcipher3 import dbapi2 as sqlite3

_CURRENT_FILE = Path(__file__).resolve()
if len(_CURRENT_FILE.parents) > 4:
    _PROJECT_ROOT = _CURRENT_FILE.parents[4]
    if str(_PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(_PROJECT_ROOT))

from config import APP_NAME, DEFAULT_DB_PATH, IS_PRODUCTION, PROJECT_ROOT
from database.db_connection import create_sqlite_connection

logger = logging.getLogger(__name__)


def _replace_sys_stream(attribute: str, stream: TextIO | None) -> None:
    """Mengganti atribut aliran standar pada modul sys.

    Args:
        attribute: Nama atribut modul sys yang akan diganti, misalnya ``__stdin__``.
        stream: Objek aliran pengganti, atau None untuk mengosongkan atribut.
    """
    setattr(sys, attribute, stream)


class SuperUserInitializer:
    """Kelas untuk menangani pembuatan akun super user secara aman.

    Attributes:
        db_path: Lokasi path file database SQLCipher.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Menginisialisasi instance SuperUserInitializer.

        Args:
            db_path: Path file database. Default menggunakan DEFAULT_DB_PATH.
        """
        self.db_path: Path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    def _generate_crypto_materials(self, raw_key: str) -> tuple[bytes, bytes]:
        """Menghasilkan salt acak dan hash aman dari kunci yang diberikan.

        Args:
            raw_key: Kunci akses murni (plaintext).

        Returns:
            Tuple yang berisi (key_hash, key_salt).
        """
        salt = os.urandom(32)
        key_hash = hashlib.pbkdf2_hmac(
            "sha256",
            raw_key.encode("utf-8"),
            salt,
            100000,
        )
        return key_hash, salt

    def _is_database_empty(self, conn: sqlite3.Connection) -> bool:
        """Memeriksa apakah tabel users masih kosong.

        Args:
            conn: Objek koneksi database aktif.

        Returns:
            True jika tabel kosong, False jika sudah ada data.
        """
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        row = cursor.fetchone()
        count = int(row[0]) if row is not None else 0
        return count == 0

    def create_superuser(self) -> None:
        """Menjalankan alur interaktif untuk membuat super user.

        Memvalidasi eksistensi database, mengecek apakah tabel pengguna
        kosong, dan meminta input kunci secara aman tersembunyi.
        """
        if not self.db_path.exists():
            message = (
                f"Database {self.db_path} tidak ditemukan. "
                "Jalankan inituserdatabase.py terlebih dahulu."
            )
            logger.error("%s", message)
            print(f"[ERROR] {message}")
            sys.exit(1)

        try:
            with closing(
                create_sqlite_connection(
                    self.db_path,
                    require_exists=True,
                    row_factory=False,
                    foreign_keys=True,
                )
            ) as conn:
                if not self._is_database_empty(conn):
                    message = (
                        "Tindakan ditolak. Basis data sudah memiliki pengguna "
                        "(tidak kosong)."
                    )
                    logger.warning("%s", message)
                    print(f"[PERINGATAN] {message}")
                    sys.exit(1)

                print("\n=== INISIALISASI SUPER USER (MASTER AKUN) ===")
                print(
                    "Peringatan: Input kunci menggunakan mode rahasia "
                    "(teks tidak akan muncul di layar saat diketik).\n"
                )

                name = input("Masukkan Nama Super User: ").strip()
                if not name:
                    logger.error("Nama tidak boleh kosong.")
                    print("[ERROR] Nama tidak boleh kosong.")
                    sys.exit(1)

                key = getpass.getpass("Masukkan Kunci Akses Baru: ").strip()
                if len(key) < 6:
                    logger.error("Kunci akses terlalu pendek (Minimal 6 karakter).")
                    print("[ERROR] Kunci akses terlalu pendek (Minimal 6 karakter).")
                    sys.exit(1)

                key_confirm = getpass.getpass("Konfirmasi Kunci Akses: ").strip()
                if key != key_confirm:
                    logger.error("Konfirmasi kunci gagal. Kunci tidak cocok.")
                    print("[ERROR] Konfirmasi kunci gagal. Kunci tidak cocok.")
                    sys.exit(1)

                key_hash, key_salt = self._generate_crypto_materials(key)

                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO users (name, role, key_hash, key_salt, is_active)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (name, "SUPERUSER", key_hash, key_salt, 1),
                )

                conn.commit()
                print("")
                print(f"Super User '{name}' berhasil dibuat dan disimpan dengan aman.")
                print("=============================================\n")

        except sqlite3.Error:
            logger.exception("Kesalahan pada basis data")
            print("[ERROR] Terjadi kesalahan pada basis data.")
            sys.exit(1)
        except SystemExit:
            raise
        except Exception:
            logger.exception("Kesalahan sistem tidak terduga")
            print("[ERROR] Terjadi kesalahan sistem tidak terduga.")
            sys.exit(1)


def _pause_before_close(prompt: str) -> None:
    """Menunggu penekanan tombol Enter sebelum menutup jendela konsol.

    Args:
        prompt: Pesan instruksi yang ditampilkan kepada pengguna.
    """
    try:
        input(prompt)
    except (EOFError, OSError, KeyboardInterrupt):
        return


def _run_superuser_session(resolved_db_path: Path) -> int:
    """Menjalankan sesi interaktif pendaftaran Super User dan mengembalikan exit code.

    Args:
        resolved_db_path: Path absolut menuju file database SQLCipher.

    Returns:
        Kode status keluar (0 jika berhasil, selain 0 jika gagal atau dibatalkan).
    """
    try:
        su_initializer = SuperUserInitializer(resolved_db_path)
        su_initializer.create_superuser()

        print("\nProses pendaftaran berhasil. Jendela akan menutup secara otomatis...")
        time.sleep(3)
        return 0
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
        if code != 0:
            print("\n[!] PROSES GAGAL ATAU DIBATALKAN.")
            _pause_before_close(
                "Tekan Enter untuk menutup jendela ini dan keluar dari aplikasi..."
            )
        return code
    except (Exception, KeyboardInterrupt):
        logger.exception("Kesalahan sistem tidak terduga saat inisialisasi Super User")
        print("\n[ERROR] Terjadi kesalahan sistem atau proses dibatalkan.")
        _pause_before_close(
            "Tekan Enter untuk menutup jendela ini dan keluar dari aplikasi..."
        )
        return 1


def run_superuser_cli_process(db_path: str | Path | None = None) -> int:
    """Menjalankan inisialisasi Super User dalam proses anak terpisah.

    Pada aplikasi terkompilasi tanpa konsol (Nuitka ``--windows-console-mode=disable``),
    fungsi ini mengalokasikan jendela CMD sementara menggunakan ``AllocConsole()``
    lalu mengembalikan kode keluar agar proses anak segera berhenti dan Windows
    otomatis menutup jendela CMD.

    Args:
        db_path: Path absolut atau relatif menuju file database SQLCipher.

    Returns:
        Kode status keluar (0 jika berhasil, selain 0 jika gagal atau dibatalkan).
    """
    resolved_db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return _run_superuser_session(resolved_db_path)

    kernel32 = windll.kernel32
    has_console = bool(kernel32.GetConsoleWindow())
    if has_console:
        return _run_superuser_session(resolved_db_path)

    if not kernel32.AllocConsole():
        logger.error("Gagal mengalokasikan jendela konsol baru untuk Super User.")
        return 1

    kernel32.SetConsoleTitleW("Inisialisasi Super User - BarokahPOS")

    old_stdin = sys.stdin
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    old_orig_stdin = sys.__stdin__
    old_orig_stdout = sys.__stdout__
    old_orig_stderr = sys.__stderr__

    con_in: TextIO | None = None
    con_out: TextIO | None = None
    try:
        con_in = open("CONIN$", encoding="utf-8", errors="replace")
        con_out = open("CONOUT$", "w", encoding="utf-8", errors="replace", buffering=1)

        sys.stdin = con_in
        sys.stdout = con_out
        sys.stderr = con_out
        _replace_sys_stream("__stdin__", con_in)
        _replace_sys_stream("__stdout__", con_out)
        _replace_sys_stream("__stderr__", con_out)

        return _run_superuser_session(resolved_db_path)
    finally:
        sys.stdin = old_stdin
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        _replace_sys_stream("__stdin__", old_orig_stdin)
        _replace_sys_stream("__stdout__", old_orig_stdout)
        _replace_sys_stream("__stderr__", old_orig_stderr)

        if con_in is not None:
            con_in.close()
        if con_out is not None:
            con_out.close()


def _verify_superuser_created(resolved_db_path: Path) -> str:
    """Memverifikasi keberadaan akun SUPERUSER di dalam basis data.

    Args:
        resolved_db_path: Path menuju file database SQLCipher.

    Returns:
        Nama akun SUPERUSER yang terverifikasi, atau string kosong jika tidak ada.
    """
    with closing(
        create_sqlite_connection(
            resolved_db_path,
            require_exists=True,
            row_factory=False,
            foreign_keys=True,
        )
    ) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM users WHERE role = 'SUPERUSER' LIMIT 1")
        row = cursor.fetchone()

    if not row or not row[0]:
        return ""
    return str(row[0])


def _resolve_compiled_executable() -> Path:
    """Menentukan path absolut executable aplikasi terkompilasi yang sedang berjalan.

    Pada distribusi Nuitka standalone, ``sys.executable`` dapat menunjuk ke jalur
    ``python.exe`` virtual yang tidak tersedia di direktori distribusi. Fungsi ini
    memprioritaskan ``GetModuleFileNameW`` milik Win32 agar selalu memperoleh path
    binary ``.exe`` yang benar-benar dijalankan sistem operasi.

    Returns:
        Path absolut file executable yang tervalidasi ada di disk.

    Raises:
        FileNotFoundError: Jika tidak ada kandidat executable yang ditemukan di disk.
    """
    candidates: list[Path] = []
    fallback_python: Path | None = None

    windll = getattr(ctypes, "windll", None)
    if windll is not None:
        buffer = ctypes.create_unicode_buffer(32768)
        length = windll.kernel32.GetModuleFileNameW(None, buffer, len(buffer))
        if 0 < length < len(buffer) and buffer.value:
            module_path = Path(buffer.value).resolve()
            if module_path.stem.lower() in {"python", "pythonw"}:
                fallback_python = module_path
            else:
                candidates.append(module_path)

    compiled_meta = globals().get("__compiled__")
    containing_dir = getattr(compiled_meta, "containing_dir", None)
    if containing_dir:
        base_dir = Path(str(containing_dir)).resolve()
        if sys.argv and sys.argv[0]:
            candidates.append(base_dir / Path(sys.argv[0]).name)
        candidates.append(base_dir / f"{APP_NAME}.exe")

    if sys.argv and sys.argv[0]:
        argv0_path = Path(sys.argv[0]).resolve()
        if argv0_path.suffix.lower() == ".exe":
            candidates.append(argv0_path)

    if sys.executable:
        sys_exe_path = Path(sys.executable).resolve()
        candidates.append(sys_exe_path.parent / f"{APP_NAME}.exe")
        candidates.append(sys_exe_path)

    candidates.append(PROJECT_ROOT / f"{APP_NAME}.exe")

    if fallback_python is not None:
        candidates.append(fallback_python)

    seen: set[Path] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.is_file():
            return candidate

    raise FileNotFoundError(
        f"Executable aplikasi terkompilasi tidak ditemukan (sys.executable={sys.executable!r})."
    )


def run_superuser_in_cmd(db_path: str | Path | None = None) -> None:
    """Membuka jendela CMD terpisah untuk inisialisasi Super User.

    Pada mode Production terkompilasi (Nuitka/PyInstaller), menjalankan executable
    aplikasi sebagai proses anak terpisah dengan flag ``--init-superuser`` agar
    jendela CMD tertutup otomatis saat proses anak selesai.
    Pada mode Development, menjalankan ``main.py --init-superuser`` pada proses
    CMD terpisah agar rantai pemanggilan tetap melewati entry point aplikasi.
    Jika jendela ditutup paksa atau proses gagal, aplikasi utama akan dihentikan.

    Args:
        db_path: Path absolut atau relatif dari file database. Default DEFAULT_DB_PATH.
    """
    resolved_db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    try:
        logger.info("Membuka jendela CMD untuk inisialisasi Super User")

        is_compiled = bool(getattr(sys, "frozen", False) or "__compiled__" in globals())
        if IS_PRODUCTION and is_compiled:
            exe_path = _resolve_compiled_executable()
            result = subprocess.run(
                [str(exe_path), "--init-superuser", str(resolved_db_path)],
                cwd=str(exe_path.parent),
                check=False,
            )
            return_code = result.returncode
        else:
            script_path = Path(__file__).resolve()
            proj_root = script_path.parents[4]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(proj_root) + os.pathsep + env.get("PYTHONPATH", "")

            result = subprocess.run(
                [
                    sys.executable,
                    str(proj_root / "main.py"),
                    "--init-superuser",
                    str(resolved_db_path),
                ],
                cwd=str(proj_root),
                env=env,
                creationflags=subprocess.CREATE_NEW_CONSOLE,
                check=False,
            )
            return_code = result.returncode

        if return_code != 0:
            logger.error(
                "Pendaftaran Super User gagal dengan kode keluar: %d",
                return_code,
            )
            sys.exit(1)

        verified_username = _verify_superuser_created(resolved_db_path)
        if not verified_username:
            logger.error("Verifikasi gagal: Super User tidak ditemukan di basis data.")
            sys.exit(1)

        logger.info(
            "Super User '%s' berhasil dibuat dan disimpan dengan aman.",
            verified_username,
        )
        logger.info("Proses inisialisasi Super User di CMD selesai")

    except SystemExit:
        raise
    except Exception:
        logger.exception("Gagal menjalankan jendela CMD untuk Super User")
        sys.exit(1)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    target_db = sys.argv[1] if len(sys.argv) > 1 else str(DEFAULT_DB_PATH)

    try:
        initializer = SuperUserInitializer(target_db)
        initializer.create_superuser()

        print("\nProses pendaftaran berhasil. Jendela akan menutup secara otomatis...")
        time.sleep(4)

    except SystemExit as exc:
        if exc.code != 0:
            print("\n[!] PROSES GAGAL ATAU DIBATALKAN.")
            _pause_before_close(
                "Tekan Enter untuk menutup jendela ini dan kembali ke aplikasi..."
            )
        sys.exit(exc.code)

    except (Exception, KeyboardInterrupt):
        logger.exception("Kesalahan sistem tidak terduga saat inisialisasi Super User")
        print("\n[ERROR] Terjadi kesalahan sistem atau proses dibatalkan.")
        _pause_before_close(
            "Tekan Enter untuk menutup jendela ini dan kembali ke aplikasi..."
        )
        sys.exit(1)
