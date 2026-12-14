"""Pengujian penolakan akses database dari eksekusi Python langsung."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

_CODE_OPEN_FACTORY = """
from config import DEFAULT_DB_PATH
from database.db_connection import create_sqlite_connection

create_sqlite_connection(DEFAULT_DB_PATH)
"""


def _run_python(
    python_executable: str,
    arguments: list[str],
    env: dict[str, str],
    cwd: Path,
) -> subprocess.CompletedProcess[str]:
    """Menjalankan interpreter Python sebagai subprocess pengujian.

    Args:
        python_executable: Path interpreter Python yang dipakai.
        arguments: Argumen yang diteruskan setelah nama executable.
        env: Environment subprocess yang sudah disiapkan.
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


def test_python_dash_c_is_rejected(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
) -> None:
    """Memastikan mode python -c tidak dapat membuka database.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
    """
    result = _run_python(
        python_executable,
        ["-c", _CODE_OPEN_FACTORY],
        app_env,
        repo_root,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "Akses database ditolak" in output


def test_temp_script_is_rejected(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
    tmp_path: Path,
) -> None:
    """Memastikan skrip sementara yang mengimpor factory ditolak.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
        tmp_path: Direktori sementara pytest.
    """
    script_path = tmp_path / "probe_open.py"
    script_path.write_text(_CODE_OPEN_FACTORY, encoding="utf-8")
    result = _run_python(
        python_executable,
        [str(script_path)],
        app_env,
        tmp_path,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "Akses database ditolak" in output


def test_python_dash_m_is_rejected(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
    tmp_path: Path,
) -> None:
    """Memastikan mode python -m tidak dapat membuka database.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
        tmp_path: Direktori sementara pytest.
    """
    module_path = tmp_path / "probe_module.py"
    module_path.write_text(_CODE_OPEN_FACTORY, encoding="utf-8")
    env = dict(app_env)
    env["PYTHONPATH"] = str(tmp_path) + os.pathsep + env.get("PYTHONPATH", "")
    result = _run_python(
        python_executable,
        ["-m", "probe_module"],
        env,
        tmp_path,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "Akses database ditolak" in output


def test_runpy_entry_is_rejected(
    python_executable: str,
    app_env: dict[str, str],
    repo_root: Path,
    tmp_path: Path,
) -> None:
    """Memastikan runpy atas main.py tidak dapat mengaktifkan sesi aplikasi.

    Args:
        python_executable: Fixture interpreter Python proyek.
        app_env: Fixture environment subprocess.
        repo_root: Fixture akar repositori.
        tmp_path: Direktori sementara pytest.
    """
    runner_path = tmp_path / "probe_runpy.py"
    runner_path.write_text(
        "import runpy\n"
        f"runpy.run_path({str(repo_root / 'main.py')!r}, run_name='__main__')\n",
        encoding="utf-8",
    )
    result = _run_python(
        python_executable,
        [str(runner_path)],
        app_env,
        repo_root,
    )
    assert result.returncode != 0
