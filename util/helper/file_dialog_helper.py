"""Utilitas pembantu penentuan direktori bawaan untuk dialog pemilihan berkas."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths


def get_default_downloads_dir() -> Path:
    """Mengembalikan path folder Downloads bawaan sistem operasi.

    Memprioritaskan lokasi resmi dari ``QStandardPaths.DownloadLocation``
    (Folder Downloads Windows), lalu memeriksa ``Path.home() / "Downloads"``,
    dan jatuh kembali ke ``Path.home()`` apabila folder Downloads belum tersedia.

    Returns:
        Objek Path direktori awal yang valid untuk QFileDialog.
    """
    qt_download = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.DownloadLocation
    ).strip()
    if qt_download:
        candidate = Path(qt_download)
        if candidate.is_dir():
            return candidate

    home_downloads = Path.home() / "Downloads"
    if home_downloads.is_dir():
        return home_downloads

    return Path.home()
