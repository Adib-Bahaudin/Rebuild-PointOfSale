"""Layanan backend pembaruan aplikasi berbasis Velopack dan kebijakan SemVer.

Modul ini menyediakan utilitas pembandingan versi semantik, worker QThread
untuk pengecekan serta pengunduhan pembaruan di latar belakang, dan eksekusi
penerapan pembaruan menggunakan SDK Velopack.
"""

from __future__ import annotations

import importlib
import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Callable
from urllib.parse import urlparse

from PySide6.QtCore import QObject, QThread, Signal

from config import (
    APP_VERSION,
    IS_PRODUCTION,
    MANUAL_RELEASE_URL,
    MAX_AUTO_UPDATE_MAJOR_GAP,
    MAX_AUTO_UPDATE_MINOR_GAP,
    UPDATE_FEED_URL,
)

logger = logging.getLogger(__name__)

_SEMVER_PATTERN = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)")


class UpdateStatus(Enum):
    """Status hasil pemeriksaan pembaruan aplikasi."""

    UP_TO_DATE = "up_to_date"
    AUTO_UPDATE_REQUIRED = "auto_update_required"
    MANUAL_UPDATE_REQUIRED = "manual_update_required"
    SKIPPED_DEV = "skipped_dev"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class UpdateCheckResult:
    """Data hasil pemeriksaan pembaruan dari Velopack.

    Attributes:
        status: Status keputusan pembaruan berdasarkan jarak versi.
        current_version: Versi aplikasi yang terpasang saat ini.
        target_version: Versi terbaru yang ditemukan pada feed rilis.
        manual_url: Tautan halaman unduhan manual pada GitHub Releases.
        update_info: Objek UpdateInfo mentah dari SDK Velopack jika tersedia.
        error_message: Pesan kesalahan jika proses pemeriksaan gagal.
    """

    status: UpdateStatus
    current_version: str
    target_version: str = ""
    manual_url: str = MANUAL_RELEASE_URL
    update_info: object | None = None
    error_message: str = ""


def parse_semver(version_text: str) -> tuple[int, int, int]:
    """Mengurai string versi SemVer menjadi tuple angka (major, minor, patch).

    Args:
        version_text: Teks versi seperti '2.0.0', 'v2.3.1', atau '2.1.0-beta.1'.

    Returns:
        Tuple tiga bilangan bulat (major, minor, patch). Mengembalikan (0, 0, 0)
        apabila format versi tidak dapat dikenali.
    """
    match = _SEMVER_PATTERN.match(version_text.strip())
    if match is None:
        return (0, 0, 0)
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def is_manual_update_required(current_version: str, target_version: str) -> bool:
    """Menentukan apakah jarak versi terlalu jauh sehingga wajib update manual.

    Args:
        current_version: Versi aplikasi yang sedang terpasang.
        target_version: Versi target terbaru dari server rilis.

    Returns:
        True jika selisih versi major atau minor melebihi ambang batas konfigurasi.
    """
    cur_major, cur_minor, _ = parse_semver(current_version)
    tgt_major, tgt_minor, _ = parse_semver(target_version)

    major_gap = tgt_major - cur_major
    if major_gap > MAX_AUTO_UPDATE_MAJOR_GAP:
        return True

    if major_gap == 0:
        minor_gap = tgt_minor - cur_minor
        if minor_gap > MAX_AUTO_UPDATE_MINOR_GAP:
            return True

    return False


def _create_update_manager(feed_url: str) -> object:
    """Membuat instance Velopack UpdateManager dengan sumber pembaruan yang sesuai.

    Menggunakan GithubSource untuk repositori GitHub agar Velopack mengambil
    feed rilis melalui GitHub Releases API dan bukan HttpSource statis.

    Args:
        feed_url: URL repositori GitHub atau URL direktori feed rilis Velopack.

    Returns:
        Instance UpdateManager dari pustaka velopack.

    Raises:
        RuntimeError: Jika modul atau kelas UpdateManager tidak tersedia.
    """
    velopack_mod = importlib.import_module("velopack")
    manager_cls = getattr(velopack_mod, "UpdateManager", None)
    if not callable(manager_cls):
        raise RuntimeError("Kelas velopack.UpdateManager tidak ditemukan.")

    normalized_url = feed_url.rstrip("/")
    parsed_url = urlparse(normalized_url)
    host = (parsed_url.hostname or "").lower()
    if host == "github.com" or host.endswith(".github.com"):
        repo_url = normalized_url.split("/releases", maxsplit=1)[0]
        github_source_cls = getattr(velopack_mod, "GithubSource", None)
        if callable(github_source_cls):
            try:
                source = github_source_cls(repo_url, None, False)
            except TypeError:
                source = github_source_cls(repo_url)
            return manager_cls(source)
        return manager_cls(repo_url)

    return manager_cls(normalized_url)


def _get_target_release(update_info: object) -> object | None:
    """Mengambil objek TargetFullRelease dari UpdateInfo lintas konvensi penamaan.

    Args:
        update_info: Objek UpdateInfo hasil check_for_updates.

    Returns:
        Objek aset rilis target atau None jika tidak ditemukan.
    """
    target_release = getattr(update_info, "TargetFullRelease", None)
    if target_release is None:
        target_release = getattr(update_info, "target_full_release", None)
    return target_release


def _extract_target_version(update_info: object) -> str:
    """Mengekstrak string versi target dari objek UpdateInfo Velopack.

    Args:
        update_info: Objek UpdateInfo hasil check_for_updates.

    Returns:
        String versi target atau string kosong jika tidak ditemukan.
    """
    target_release = _get_target_release(update_info)
    if target_release is None:
        return ""
    version_value = getattr(target_release, "Version", "")
    if not version_value:
        version_value = getattr(target_release, "version", "")
    return str(version_value) if version_value else ""


def apply_update_and_restart(
    update_info: object,
    feed_url: str = UPDATE_FEED_URL,
) -> None:
    """Menerapkan paket pembaruan yang telah diunduh dan memulai ulang aplikasi.

    Args:
        update_info: Objek UpdateInfo yang sudah berhasil diunduh.
        feed_url: URL repositori atau feed rilis Velopack.

    Raises:
        RuntimeError: Jika metode apply_updates_and_restart gagal dijalankan.
    """
    manager = _create_update_manager(feed_url)
    apply_method = getattr(manager, "apply_updates_and_restart", None)
    if not callable(apply_method):
        raise RuntimeError("Metode apply_updates_and_restart tidak tersedia.")

    try:
        apply_method(update_info)
    except TypeError:
        target_release = _get_target_release(update_info)
        if target_release is None:
            raise
        apply_method(target_release)


class UpdateCheckWorker(QThread):
    """Worker thread untuk memeriksa ketersediaan pembaruan di latar belakang.

    Attributes:
        check_finished: Sinyal yang dipancarkan membawa objek UpdateCheckResult.
    """

    check_finished = Signal(object)

    def __init__(
        self,
        parent: QObject | None = None,
        feed_url: str = UPDATE_FEED_URL,
    ) -> None:
        """Menginisialisasi UpdateCheckWorker.

        Args:
            parent: Objek induk Qt opsional.
            feed_url: URL sumber rilis Velopack.
        """
        super().__init__(parent)
        self._feed_url = feed_url

    def run(self) -> None:
        """Menjalankan pemeriksaan pembaruan ke GitHub Releases tanpa memblokir UI."""
        if not IS_PRODUCTION:
            logger.info("Pemeriksaan pembaruan dilewati pada mode Development.")
            self.check_finished.emit(
                UpdateCheckResult(
                    status=UpdateStatus.SKIPPED_DEV,
                    current_version=APP_VERSION,
                )
            )
            return

        try:
            manager = _create_update_manager(self._feed_url)
            check_method = getattr(manager, "check_for_updates", None)
            if not callable(check_method):
                raise RuntimeError("Metode check_for_updates tidak tersedia.")

            update_info = check_method()
            if update_info is None:
                logger.info("Aplikasi sudah menggunakan versi terbaru (%s).", APP_VERSION)
                self.check_finished.emit(
                    UpdateCheckResult(
                        status=UpdateStatus.UP_TO_DATE,
                        current_version=APP_VERSION,
                    )
                )
                return

            target_version = _extract_target_version(update_info)
            if not target_version:
                self.check_finished.emit(
                    UpdateCheckResult(
                        status=UpdateStatus.UP_TO_DATE,
                        current_version=APP_VERSION,
                    )
                )
                return

            if is_manual_update_required(APP_VERSION, target_version):
                logger.warning(
                    "Versi tertinggal jauh (%s -> %s). Wajib pembaruan manual.",
                    APP_VERSION,
                    target_version,
                )
                self.check_finished.emit(
                    UpdateCheckResult(
                        status=UpdateStatus.MANUAL_UPDATE_REQUIRED,
                        current_version=APP_VERSION,
                        target_version=target_version,
                        manual_url=MANUAL_RELEASE_URL,
                        update_info=update_info,
                    )
                )
                return

            logger.info(
                "Pembaruan wajib tersedia: %s -> %s",
                APP_VERSION,
                target_version,
            )
            self.check_finished.emit(
                UpdateCheckResult(
                    status=UpdateStatus.AUTO_UPDATE_REQUIRED,
                    current_version=APP_VERSION,
                    target_version=target_version,
                    manual_url=MANUAL_RELEASE_URL,
                    update_info=update_info,
                )
            )
        except Exception as exc:
            logger.warning("Gagal memeriksa pembaruan Velopack: %s", exc)
            self.check_finished.emit(
                UpdateCheckResult(
                    status=UpdateStatus.ERROR,
                    current_version=APP_VERSION,
                    error_message=str(exc),
                )
            )


class UpdateDownloadWorker(QThread):
    """Worker thread untuk mengunduh paket pembaruan Velopack beserta progresnya.

    Attributes:
        progress_changed: Sinyal persentase progres unduhan (0 hingga 100).
        download_finished: Sinyal yang dipancarkan setelah unduhan selesai.
        download_failed: Sinyal yang dipancarkan membawa pesan kesalahan unduhan.
    """

    progress_changed = Signal(int)
    download_finished = Signal()
    download_failed = Signal(str)

    def __init__(
        self,
        update_info: object,
        parent: QObject | None = None,
        feed_url: str = UPDATE_FEED_URL,
    ) -> None:
        """Menginisialisasi UpdateDownloadWorker.

        Args:
            update_info: Objek UpdateInfo hasil pemeriksaan Velopack.
            parent: Objek induk Qt opsional.
            feed_url: URL sumber rilis Velopack.
        """
        super().__init__(parent)
        self._update_info = update_info
        self._feed_url = feed_url

    def _emit_progress(self, percent: int) -> None:
        """Meneruskan nilai progres unduhan dalam rentang 0 sampai 100.

        Args:
            percent: Nilai persentase progres dari callback Velopack.
        """
        clamped = max(0, min(100, int(percent)))
        self.progress_changed.emit(clamped)

    def run(self) -> None:
        """Mengunduh paket pembaruan melalui Velopack UpdateManager."""
        try:
            manager = _create_update_manager(self._feed_url)
            download_method = getattr(manager, "download_updates", None)
            if not callable(download_method):
                raise RuntimeError("Metode download_updates tidak tersedia.")

            callback: Callable[[int], None] = self._emit_progress
            try:
                download_method(self._update_info, callback)
            except TypeError:
                download_method(self._update_info)

            self.progress_changed.emit(100)
            self.download_finished.emit()
        except Exception as exc:
            logger.exception("Gagal mengunduh pembaruan Velopack.")
            self.download_failed.emit(str(exc))