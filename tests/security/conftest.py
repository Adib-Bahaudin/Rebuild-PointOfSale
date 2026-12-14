"""Konfigurasi bersama untuk pengujian keamanan BarokahPOS."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT: Path = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def repo_root() -> Path:
    """Mengembalikan lokasi akar repositori.

    Returns:
        Path absolut menuju akar repositori.
    """
    return REPO_ROOT


@pytest.fixture(scope="session")
def app_env() -> dict[str, str]:
    """Menyusun environment subprocess untuk eksekusi dari akar repositori.

    Returns:
        Salinan environment dengan PYTHONPATH dan encoding yang sesuai.
    """
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    env.pop("APP_ENV", None)
    return env


@pytest.fixture(scope="session")
def python_executable() -> str:
    """Mengembalikan path interpreter Python virtual environment proyek.

    Returns:
        Path absolut executable Python yang dipakai pengujian.
    """
    return sys.executable
