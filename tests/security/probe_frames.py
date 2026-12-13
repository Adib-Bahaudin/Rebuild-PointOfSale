"""Skrip manual untuk mencetak rantai frame Python aktif.

Jalankan dengan ``python tests/security/probe_frames.py`` pada eksekusi sumber.
Untuk memeriksa perilaku Nuitka, panggil fungsi yang sama dari dalam build
standalone melalui menu bantuan atau titik masuk sementara.
"""

from __future__ import annotations

import sys
from types import FrameType


def dump_frames() -> None:
    """Mencetak nama modul, nama kode, dan berkas untuk setiap frame."""
    frame: FrameType | None = sys._getframe(1)
    depth = 0
    while frame is not None and depth < 64:
        module_name = frame.f_globals.get("__name__")
        print(module_name, frame.f_code.co_name, frame.f_code.co_filename)
        frame = frame.f_back
        depth += 1


def main() -> int:
    """Menjalankan pencetakan rantai frame.

    Returns:
        Kode keluar proses.
    """
    dump_frames()
    return 0


if __name__ == "__main__":
    sys.exit(main())
