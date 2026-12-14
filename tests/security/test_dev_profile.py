"""Pengujian kebijakan profil pengembangan dan pemisahan vault dev."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

_FAKE_CONFIG_TEMPLATE = '''"""Konfigurasi palsu untuk uji kebijakan vault."""

from pathlib import Path

APP_NAME = "BarokahPOS"
DATABASE_NAME = "barokah_database.db"
IS_PRODUCTION = False
PROJECT_ROOT = Path({root!r})
VAULT_KEY_NAME = {vault_name!r}
VAULT_KEY_PATH = Path({root!r}) / {vault_name!r}
'''

_FAKE_MAIN_TEMPLATE = '''"""Entry point palsu untuk menguji kebijakan path brankas."""

from __future__ import annotations

import sys
from pathlib import Path

from database.db_vault import _arm_application_session, open_encrypted_connection


def main() -> int:
    """Mengaktifkan sesi lalu mencoba membuka database pengujian.

    Returns:
        Kode keluar tiga jika akses ditolak, nol jika berhasil.
    """
    _arm_application_session()
    try:
        open_encrypted_connection(
            Path({db_path!r}),
            vault_path=Path({vault_path!r}),
        )
    except RuntimeError as exc:
        print(exc)
        return 3
    print("TERBUKA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def _run(
    python_executable: str,
    arguments: list[str],
    env: dict[str, str],
    cwd: Path,
) -> subprocess.CompletedProcess[str]:
    """Menjalankan subprocess Python untuk pengujian kebijakan.

    Args:
        python_executable: Path interpreter Python proyek.
        arguments: Argumen setelah nama executable.
        env: Environment subprocess.
        cwd: Direktori kerja subprocess.

    Returns:
        Hasil subprocess yang memuat kode keluar dan keluaran teks.
    """
    return subprocess.run(
        [python_executable, *arguments],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )


def _write_fake_app(
    directory: Path,
    *,
    project_root: Path,
    vault_name: str,
    db_path: Path,
    vault_path: Path,
) -> Path:
    """Menulis aplikasi mini dengan config dan main.py palsu.

    Args:
        directory: Direktori tujuan penulisan berkas.
        project_root: Nilai PROJECT_ROOT pada config palsu.
        vault_name: Nama brankas yang dikonfigurasi.
        db_path: Path database yang akan dibuka.
        vault_path: Path brankas yang akan dipakai.

    Returns:
        Path berkas main.py palsu.
    """
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "config.py").write_text(
        _FAKE_CONFIG_TEMPLATE.format(root=str(project_root), vault_name=vault_name),
        encoding="utf-8",
    )
    main_path = directory / "main.py"
    main_path.write_text(
        _FAKE_MAIN_TEMPLATE.format(
            db_path=str(db_path),
            vault_path=str(vault_path),
        ),
        encoding="utf-8",
    )
    return main_path


def test_dev_seed_runs_through_entry_point(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
) -> None:
    """Memastikan seeder pengembangan hanya berjalan lewat main.py.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
    """
    dev_database = (
        repo_root / "tests" / "security" / "_dev_fixture" / "barokah_database.db"
    )
    if not (repo_root / "vault.dev.bin").is_file() or not dev_database.is_file():
        pytest.skip("Database atau vault.dev.bin pengembangan belum tersedia.")
    result = _run(
        python_executable,
        ["main.py", "--dev-seed", str(dev_database)],
        app_env,
        repo_root,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "Seeding selesai" in output


def test_dev_seed_rejects_database_outside_project(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
    tmp_path: Path,
) -> None:
    """Memastikan seeder menolak database di luar direktori proyek.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
        tmp_path: Direktori sementara pytest di luar proyek.
    """
    outside_db = tmp_path / "barokah_database.db"
    outside_db.write_bytes(b"")
    result = _run(
        python_executable,
        ["main.py", "--dev-seed", str(outside_db)],
        app_env,
        repo_root,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "direktori proyek" in output


def test_dev_vault_must_be_vault_dev_bin(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
) -> None:
    """Memastikan vault.bin tidak dapat dipakai pada eksekusi sumber.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
    """
    dev_database = repo_root / "barokah_database.db"
    legacy_vault = repo_root / "vault.bin"
    if not legacy_vault.is_file() or not dev_database.is_file():
        pytest.skip("vault.bin atau database pengembangan belum tersedia.")
    temp_dir = Path(
        tempfile.mkdtemp(prefix="vault_policy_", dir=repo_root / "tests" / "security")
    )
    try:
        main_path = _write_fake_app(
            temp_dir,
            project_root=repo_root,
            vault_name="vault.bin",
            db_path=dev_database,
            vault_path=legacy_vault,
        )
        env = dict(app_env)
        env["PYTHONPATH"] = str(temp_dir) + os.pathsep + env.get("PYTHONPATH", "")
        result = _run(python_executable, [str(main_path)], env, temp_dir)
        output = result.stdout + result.stderr
        assert result.returncode != 0
        assert "vault.dev.bin" in output
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_dev_database_must_stay_inside_project(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
    tmp_path: Path,
) -> None:
    """Memastikan guard menolak database pengembangan di luar proyek.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
        tmp_path: Direktori sementara pytest di luar proyek.
    """
    outside_db = tmp_path / "barokah_database.db"
    outside_db.write_bytes(b"")
    temp_dir = Path(
        tempfile.mkdtemp(prefix="path_policy_", dir=repo_root / "tests" / "security")
    )
    try:
        main_path = _write_fake_app(
            temp_dir,
            project_root=repo_root,
            vault_name="vault.dev.bin",
            db_path=outside_db,
            vault_path=repo_root / "vault.dev.bin",
        )
        env = dict(app_env)
        env["PYTHONPATH"] = str(temp_dir) + os.pathsep + env.get("PYTHONPATH", "")
        result = _run(python_executable, [str(main_path)], env, temp_dir)
        output = result.stdout + result.stderr
        assert result.returncode != 0
        assert "di luar direktori proyek" in output
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
