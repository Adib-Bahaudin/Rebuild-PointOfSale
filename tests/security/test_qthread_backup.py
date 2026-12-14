"""Pengujian dan dokumentasi jalur backup/restore melalui worker QThread."""

from __future__ import annotations

from pathlib import Path

import pytest

from util.core.user_helper import _BackupRestoreWorker


def test_backup_worker_remains_allow_listed(repo_root: Path) -> None:
    """Memastikan worker backup tetap terdaftar sebagai akar thread tepercaya.

    Args:
        repo_root: Fixture akar repositori.
    """
    template = (repo_root / "database" / "db_vault.pyx.example").read_text(
        encoding="utf-8"
    )
    assert '("util.core.user_helper", "run")' in template
    assert _BackupRestoreWorker.__name__ == "_BackupRestoreWorker"
    assert callable(_BackupRestoreWorker.run)


@pytest.mark.skip(
    reason=(
        "Uji manual: buka aplikasi, login SUPERUSER, jalankan Backup lalu Restore "
        "dari halaman Pengaturan Pengguna dan pastikan keduanya berhasil."
    )
)
def test_backup_and_restore_worker_manual() -> None:
    """Menandai uji integrasi manual untuk operasi backup dan restore UI."""
