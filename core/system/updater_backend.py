"""Layanan backend pembaruan aplikasi berbasis Velopack dan kebijakan SemVer.

Modul ini menyediakan utilitas pembandingan versi semantik, pemformatan ukuran
data unduhan, worker QThread untuk pengecekan serta pengunduhan pembaruan di
latar belakang dengan pelacakan byte real-time, dan eksekusi penerapan
pembaruan menggunakan SDK Velopack.
"""

from __future__ import annotations

import importlib
import logging
import os
import re
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from urllib.parse import urlparse

from PySide6.QtCore import QObject, QThread, Signal

from config import (
    APP_ID,
    APP_VERSION,
    IS_PRODUCTION,
    MANUAL_RELEASE_URL,
    MAX_AUTO_UPDATE_MAJOR_GAP,
    MAX_AUTO_UPDATE_MINOR_GAP,
    UPDATE_FEED_URL,
)

logger = logging.getLogger(__name__)

_SEMVER_PATTERN = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)")
_MONITOR_POLL_INTERVAL_SEC = 0.12
_DOWNLOAD_PHASE_END_PERCENT = 70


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


@dataclass(frozen=True, slots=True)
class DownloadProgress:
    """Snapshot progres pengunduhan paket pembaruan secara real-time.

    Attributes:
        percent: Persentase progres unduhan dari 0 hingga 100.
        downloaded_bytes: Jumlah byte yang telah berhasil diunduh.
        total_bytes: Total ukuran byte paket yang sedang diunduh.
        phase: Fase proses saat ini ('connecting', 'downloading', 'patching',
            'preparing', 'verifying', 'finished').
        speed_bytes_per_sec: Perkiraan kecepatan unduhan saat ini dalam byte per detik.
    """

    percent: int
    downloaded_bytes: int
    total_bytes: int
    phase: str = "downloading"
    speed_bytes_per_sec: float = 0.0


@dataclass(frozen=True, slots=True)
class _AssetSpec:
    """Spesifikasi ringkas berkas aset rilis Velopack.

    Attributes:
        filename: Nama berkas aman di dalam direktori packages Velopack.
        size_bytes: Ukuran berkas dalam byte sesuai metadata feed rilis.
    """

    filename: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class _DownloadPlan:
    """Rencana aset yang akan diunduh oleh Velopack beserta cadangan paket penuh.

    Attributes:
        primary_assets: Daftar aset utama yang diperkirakan akan diunduh (delta atau penuh).
        primary_total_bytes: Total ukuran byte dari primary_assets.
        full_asset: Aset paket penuh sebagai rujukan jika Velopack fallback dari delta.
        uses_delta: True apabila rencana utama menggunakan paket delta.
    """

    primary_assets: tuple[_AssetSpec, ...]
    primary_total_bytes: int
    full_asset: _AssetSpec | None
    uses_delta: bool


def format_bytes(num_bytes: int | float) -> str:
    """Memformat jumlah byte menjadi string yang mudah dibaca (B, KB, MB, GB).

    Args:
        num_bytes: Jumlah ukuran data dalam satuan byte.

    Returns:
        String ukuran data terformat dengan satuan yang sesuai.
    """
    value = max(0.0, float(num_bytes))
    if value < 1024.0:
        return f"{int(value)} B"
    if value < 1024.0**2:
        return f"{value / 1024.0:.1f} KB"
    if value < 1024.0**3:
        return f"{value / (1024.0**2):.2f} MB"
    return f"{value / (1024.0**3):.2f} GB"


def _local_partial_name(filename: str) -> str:
    """Menentukan nama berkas sementara (.partial) yang ditulis Velopack.

    Velopack mengganti ekstensi berkas paket menjadi '.partial', sehingga
    'Aplikasi-2.0.0-full.nupkg' menjadi 'Aplikasi-2.0.0-full.partial'.

    Args:
        filename: Nama berkas paket aset rilis.

    Returns:
        Nama berkas sementara yang dipakai Velopack selama pengunduhan.
    """
    path = Path(filename)
    if path.suffix:
        return str(path.with_suffix(".partial"))
    return f"{filename}.partial"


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


def _get_delta_releases(update_info: object) -> list[object]:
    """Mengambil daftar objek DeltasToTarget dari UpdateInfo Velopack.

    Args:
        update_info: Objek UpdateInfo hasil check_for_updates.

    Returns:
        Daftar objek aset delta jika tersedia, atau daftar kosong.
    """
    deltas = getattr(update_info, "DeltasToTarget", None)
    if deltas is None:
        deltas = getattr(update_info, "deltas_to_target", None)
    if isinstance(deltas, (list, tuple)):
        return list(deltas)
    return []


def _extract_asset_spec(asset: object | None) -> _AssetSpec | None:
    """Mengekstrak nama berkas aman dan ukuran byte dari objek VelopackAsset.

    Args:
        asset: Objek VelopackAsset dari SDK Velopack.

    Returns:
        Objek _AssetSpec atau None apabila aset tidak valid.
    """
    if asset is None:
        return None

    raw_name = getattr(asset, "FileName", None)
    if not raw_name:
        raw_name = getattr(asset, "file_name", "")
    safe_name = Path(str(raw_name)).name if raw_name else ""

    raw_size = getattr(asset, "Size", None)
    if raw_size is None:
        raw_size = getattr(asset, "size", 0)
    try:
        size_bytes = max(0, int(raw_size))
    except (TypeError, ValueError):
        size_bytes = 0

    if not safe_name and size_bytes <= 0:
        return None
    return _AssetSpec(filename=safe_name, size_bytes=size_bytes)


def _build_download_plan(update_info: object) -> _DownloadPlan:
    """Menyusun rencana unduhan berdasarkan strategi delta atau paket penuh Velopack.

    Args:
        update_info: Objek UpdateInfo hasil pemeriksaan Velopack.

    Returns:
        Objek _DownloadPlan berisi daftar aset target dan total ukuran byte.
    """
    full_spec = _extract_asset_spec(_get_target_release(update_info))
    delta_specs = [
        spec
        for asset in _get_delta_releases(update_info)
        if (spec := _extract_asset_spec(asset)) is not None
    ]

    full_size = full_spec.size_bytes if full_spec is not None else 0
    delta_size = sum(spec.size_bytes for spec in delta_specs)

    if delta_specs and (full_size == 0 or delta_size < full_size):
        return _DownloadPlan(
            primary_assets=tuple(delta_specs),
            primary_total_bytes=delta_size,
            full_asset=full_spec,
            uses_delta=True,
        )

    if full_spec is not None:
        return _DownloadPlan(
            primary_assets=(full_spec,),
            primary_total_bytes=full_spec.size_bytes,
            full_asset=full_spec,
            uses_delta=False,
        )

    return _DownloadPlan(
        primary_assets=(),
        primary_total_bytes=0,
        full_asset=None,
        uses_delta=False,
    )


def get_expected_download_size(update_info: object | None) -> int:
    """Mengambil perkiraan total ukuran unduhan dalam byte dari UpdateInfo.

    Args:
        update_info: Objek UpdateInfo dari hasil check_for_updates.

    Returns:
        Total ukuran unduhan dalam byte, atau 0 jika metadata tidak tersedia.
    """
    if update_info is None:
        return 0
    return _build_download_plan(update_info).primary_total_bytes


def _find_velopack_packages_dir(manager: object) -> Path | None:
    """Mencari direktori packages lokal tempat Velopack menulis berkas unduhan.

    Args:
        manager: Instance UpdateManager Velopack.

    Returns:
        Path direktori packages yang ditemukan, atau None jika tidak tersedia.
    """
    locator = getattr(manager, "locator", None)
    if locator is None:
        locator = getattr(manager, "Locator", None)
    if locator is not None:
        raw_dir = getattr(locator, "packages_dir", None)
        if not raw_dir:
            raw_dir = getattr(locator, "PackagesDir", None)
        if raw_dir:
            candidate = Path(str(raw_dir))
            if candidate.exists() and candidate.is_dir():
                return candidate

    candidates: list[Path] = []
    exe_dir = Path(sys.executable).resolve().parent
    candidates.append(exe_dir.parent / "packages")
    candidates.append(exe_dir / "packages")

    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app_data:
        candidates.append(Path(local_app_data) / APP_ID / "packages")

    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            return candidate
    return None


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
    """Worker thread untuk mengunduh paket pembaruan Velopack dengan progres byte nyata.

    Attributes:
        progress_changed: Sinyal persentase progres unduhan (0 hingga 100).
        download_progress: Sinyal objek DownloadProgress berisi persentase, byte,
            fase proses, serta kecepatan unduhan.
        download_finished: Sinyal yang dipancarkan setelah unduhan selesai.
        download_failed: Sinyal yang dipancarkan membawa pesan kesalahan unduhan.
    """

    progress_changed = Signal(int)
    download_progress = Signal(object)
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
        self._plan = _build_download_plan(update_info)
        self._state_lock = threading.Lock()
        self._stop_monitor = threading.Event()

        self._active_assets: tuple[_AssetSpec, ...] = self._plan.primary_assets
        self._active_total_bytes: int = self._plan.primary_total_bytes
        self._using_delta_plan: bool = self._plan.uses_delta
        self._observed_disk_progress: bool = False
        self._download_phase_complete: bool = False
        self._last_raw_velopack_percent: int = 0
        self._last_emitted_percent: int = 0
        self._last_emitted_bytes: int = 0
        self._last_emitted_phase: str = "connecting"
        self._last_sample_time: float = 0.0
        self._last_sample_bytes: int = 0
        self._smoothed_speed: float = 0.0
        self._initial_file_sizes: dict[str, tuple[int, float]] = {}

    def _snapshot_existing_files(self, packages_dir: Path) -> None:
        """Mencatat ukuran dan waktu modifikasi awal berkas target sebelum unduhan dimulai.

        Args:
            packages_dir: Direktori packages lokal Velopack.
        """
        filenames: set[str] = {
            asset.filename for asset in self._plan.primary_assets if asset.filename
        }
        if self._plan.full_asset is not None and self._plan.full_asset.filename:
            filenames.add(self._plan.full_asset.filename)

        snapshot: dict[str, tuple[int, float]] = {}
        for name in filenames:
            for candidate_name in (name, _local_partial_name(name)):
                path = packages_dir / candidate_name
                if path.exists() and path.is_file():
                    try:
                        stat_info = path.stat()
                        snapshot[candidate_name] = (
                            stat_info.st_size,
                            float(stat_info.st_mtime),
                        )
                    except OSError:
                        continue
        self._initial_file_sizes = snapshot

    def _read_asset_bytes(self, packages_dir: Path, asset: _AssetSpec) -> int:
        """Membaca jumlah byte terbaru di disk untuk satu aset rilis Velopack.

        Args:
            packages_dir: Direktori packages lokal Velopack.
            asset: Spesifikasi aset yang sedang dipantau.

        Returns:
            Jumlah byte saat ini pada disk untuk aset tersebut.
        """
        if not asset.filename:
            return 0

        final_path = packages_dir / asset.filename
        if final_path.exists() and final_path.is_file():
            try:
                stat_info = final_path.stat()
                initial = self._initial_file_sizes.get(asset.filename)
                if initial is None or stat_info.st_mtime != initial[1]:
                    return stat_info.st_size
            except OSError:
                return 0

        partial_name = _local_partial_name(asset.filename)
        partial_path = packages_dir / partial_name
        if partial_path.exists() and partial_path.is_file():
            try:
                stat_info = partial_path.stat()
                initial = self._initial_file_sizes.get(partial_name)
                if (
                    initial is None
                    or stat_info.st_size != initial[0]
                    or stat_info.st_mtime != initial[1]
                ):
                    return stat_info.st_size
            except OSError:
                return 0

        return 0

    def _compute_speed_locked(self, downloaded_bytes: int, now: float) -> float:
        """Menghitung kecepatan unduhan terhalus menggunakan rata-rata bergerak.

        Args:
            downloaded_bytes: Total byte yang sudah diunduh saat ini.
            now: Timestamp monotonic saat ini dalam detik.

        Returns:
            Kecepatan unduhan dalam byte per detik.
        """
        if self._last_sample_time <= 0.0:
            self._last_sample_time = now
            self._last_sample_bytes = downloaded_bytes
            return 0.0

        elapsed = now - self._last_sample_time
        if elapsed < 0.25:
            return self._smoothed_speed

        delta_bytes = max(0, downloaded_bytes - self._last_sample_bytes)
        instant_speed = delta_bytes / elapsed
        if self._smoothed_speed <= 0.0:
            self._smoothed_speed = instant_speed
        else:
            self._smoothed_speed = (0.35 * instant_speed) + (0.65 * self._smoothed_speed)

        self._last_sample_time = now
        self._last_sample_bytes = downloaded_bytes
        return self._smoothed_speed

    def _emit_snapshot_locked(
        self,
        percent: int,
        downloaded_bytes: int,
        total_bytes: int,
        phase: str,
        speed_bytes_per_sec: float = 0.0,
        force: bool = False,
    ) -> None:
        """Memancarkan sinyal progres apabila terjadi perubahan bermakna.

        Args:
            percent: Persentase progres 0 sampai 100.
            downloaded_bytes: Jumlah byte yang telah diunduh.
            total_bytes: Total ukuran byte paket.
            phase: Nama fase proses saat ini.
            speed_bytes_per_sec: Kecepatan unduhan dalam byte per detik.
            force: Jika True, selalu pancarkan meskipun nilainya sama.
        """
        clamped_percent = max(0, min(100, percent))
        safe_downloaded = max(0, downloaded_bytes)
        safe_total = max(0, total_bytes)
        if safe_total > 0:
            safe_downloaded = min(safe_downloaded, safe_total)

        if (
            not force
            and clamped_percent == self._last_emitted_percent
            and safe_downloaded == self._last_emitted_bytes
            and phase == self._last_emitted_phase
        ):
            return

        self._last_emitted_percent = clamped_percent
        self._last_emitted_bytes = safe_downloaded
        self._last_emitted_phase = phase

        snapshot = DownloadProgress(
            percent=clamped_percent,
            downloaded_bytes=safe_downloaded,
            total_bytes=safe_total,
            phase=phase,
            speed_bytes_per_sec=max(0.0, float(speed_bytes_per_sec)),
        )
        self.progress_changed.emit(clamped_percent)
        self.download_progress.emit(snapshot)

    def _monitor_download_files(self, packages_dir: Path) -> None:
        """Memantau pertumbuhan berkas unduhan di disk secara berkala.

        Args:
            packages_dir: Direktori packages lokal Velopack yang dipantau.
        """
        while not self._stop_monitor.wait(_MONITOR_POLL_INTERVAL_SEC):
            with self._state_lock:
                if self._using_delta_plan:
                    self._poll_delta_progress_locked(packages_dir)
                else:
                    self._poll_full_progress_locked(packages_dir)

    def _poll_delta_progress_locked(self, packages_dir: Path) -> None:
        """Memantau fase unduh delta lalu fase patch menjadi paket penuh.

        Args:
            packages_dir: Direktori packages lokal Velopack.
        """
        asset_bytes = [
            self._read_asset_bytes(packages_dir, asset)
            for asset in self._active_assets
        ]
        downloaded = sum(asset_bytes)
        total = self._active_total_bytes
        has_sizes = any(asset.size_bytes > 0 for asset in self._active_assets)
        assets_complete = has_sizes and all(
            asset.size_bytes <= 0 or value >= asset.size_bytes
            for asset, value in zip(self._active_assets, asset_bytes, strict=True)
        )

        full_asset = self._plan.full_asset
        if (
            not self._download_phase_complete
            and not assets_complete
            and full_asset is not None
            and self._last_raw_velopack_percent < _DOWNLOAD_PHASE_END_PERCENT
        ):
            fallback_bytes = self._read_asset_bytes(packages_dir, full_asset)
            if fallback_bytes > 0:
                self._switch_to_full_plan_locked(full_asset)
                self._poll_full_progress_locked(packages_dir)
                return

        if self._download_phase_complete or assets_complete:
            self._download_phase_complete = True
            self._emit_patch_progress_locked(packages_dir)
            return

        if downloaded <= 0 or total <= 0:
            return

        self._observed_disk_progress = True
        speed = self._compute_speed_locked(downloaded, time.monotonic())

        if downloaded >= total:
            self._download_phase_complete = True
            self._emit_patch_progress_locked(packages_dir)
            return

        real_percent = int((downloaded * _DOWNLOAD_PHASE_END_PERCENT) / total)
        monotonic_percent = max(
            self._last_emitted_percent,
            min(_DOWNLOAD_PHASE_END_PERCENT - 1, real_percent),
        )
        self._emit_snapshot_locked(
            percent=monotonic_percent,
            downloaded_bytes=downloaded,
            total_bytes=total,
            phase="downloading",
            speed_bytes_per_sec=speed,
        )

    def _emit_patch_progress_locked(self, packages_dir: Path) -> None:
        """Memancarkan progres fase patch delta menjadi paket penuh.

        Args:
            packages_dir: Direktori packages lokal Velopack.
        """
        full_asset = self._plan.full_asset
        if full_asset is None:
            self._emit_snapshot_locked(
                percent=max(
                    self._last_emitted_percent, _DOWNLOAD_PHASE_END_PERCENT
                ),
                downloaded_bytes=self._last_emitted_bytes,
                total_bytes=self._active_total_bytes,
                phase="patching",
                speed_bytes_per_sec=0.0,
            )
            return

        total = full_asset.size_bytes
        downloaded = self._read_asset_bytes(packages_dir, full_asset)

        if total > 0:
            fraction = min(1.0, downloaded / total)
            percent = _DOWNLOAD_PHASE_END_PERCENT + int(
                fraction * (100 - _DOWNLOAD_PHASE_END_PERCENT - 1)
            )
            percent = min(99, percent)
            total_bytes = total
        else:
            percent = max(
                self._last_emitted_percent, _DOWNLOAD_PHASE_END_PERCENT + 1
            )
            total_bytes = self._active_total_bytes

        self._observed_disk_progress = True
        self._emit_snapshot_locked(
            percent=max(self._last_emitted_percent, percent),
            downloaded_bytes=downloaded,
            total_bytes=total_bytes,
            phase="patching",
            speed_bytes_per_sec=0.0,
        )

    def _poll_full_progress_locked(self, packages_dir: Path) -> None:
        """Memantau progres unduhan paket penuh tanpa delta.

        Args:
            packages_dir: Direktori packages lokal Velopack.
        """
        full_asset = self._plan.full_asset
        if full_asset is None:
            if not self._active_assets:
                return
            full_asset = self._active_assets[0]

        total = full_asset.size_bytes or self._active_total_bytes
        downloaded = self._read_asset_bytes(packages_dir, full_asset)
        if downloaded <= 0:
            return

        self._observed_disk_progress = True
        if total > 0 and downloaded >= total:
            self._download_phase_complete = True
            self._emit_snapshot_locked(
                percent=99,
                downloaded_bytes=total,
                total_bytes=total,
                phase="verifying",
                speed_bytes_per_sec=0.0,
            )
            return

        speed = self._compute_speed_locked(downloaded, time.monotonic())
        if total > 0:
            real_percent = int((downloaded * 100) / total)
            monotonic_percent = max(self._last_emitted_percent, min(99, real_percent))
            total_bytes = total
        else:
            monotonic_percent = max(
                self._last_emitted_percent,
                min(99, self._last_raw_velopack_percent),
            )
            total_bytes = 0

        self._emit_snapshot_locked(
            percent=monotonic_percent,
            downloaded_bytes=downloaded,
            total_bytes=total_bytes,
            phase="downloading",
            speed_bytes_per_sec=speed,
        )

    def _switch_to_full_plan_locked(self, full_asset: _AssetSpec) -> None:
        """Beralih ke paket penuh ketika Velopack gagal memakai delta.

        Args:
            full_asset: Aset paket penuh target yang mulai diunduh.
        """
        logger.info(
            "Velopack beralih ke paket penuh; memantau %s.",
            full_asset.filename,
        )
        self._using_delta_plan = False
        self._download_phase_complete = False
        self._active_assets = (full_asset,)
        self._active_total_bytes = full_asset.size_bytes
        self._last_emitted_percent = 0
        self._last_emitted_bytes = 0
        self._last_sample_time = 0.0
        self._last_sample_bytes = 0
        self._smoothed_speed = 0.0

    def _emit_progress(self, percent: int) -> None:
        """Memproses callback persentase 0 sampai 100 dari Velopack.

        Saat pelacakan byte di disk aktif, callback hanya dipakai untuk
        menandai selesainya seluruh proses. Apabila pemantauan disk tidak
        tersedia, nilai callback dipetakan langsung: unduhan delta 0 sampai 70
        persen dan fase patch 70 sampai 99 persen.

        Args:
            percent: Nilai persentase progres dari callback Velopack (0 sampai 100).
        """
        raw_clamped = max(0, min(100, percent))
        with self._state_lock:
            self._last_raw_velopack_percent = raw_clamped
            total = self._active_total_bytes

            if raw_clamped >= 100:
                full_asset = self._plan.full_asset
                final_total = (
                    full_asset.size_bytes if full_asset is not None else total
                )
                final_downloaded = (
                    final_total if final_total > 0 else self._last_emitted_bytes
                )
                self._emit_snapshot_locked(
                    percent=100,
                    downloaded_bytes=final_downloaded,
                    total_bytes=final_total,
                    phase="verifying",
                    speed_bytes_per_sec=0.0,
                )
                return

            if self._observed_disk_progress:
                return

            phase = (
                "patching"
                if self._plan.uses_delta
                and raw_clamped >= _DOWNLOAD_PHASE_END_PERCENT
                else "downloading"
            )
            monotonic_percent = max(self._last_emitted_percent, raw_clamped)
            estimated_bytes = (
                int((total * monotonic_percent) / 100) if total > 0 else 0
            )
            speed = (
                self._compute_speed_locked(estimated_bytes, time.monotonic())
                if estimated_bytes > 0 and phase == "downloading"
                else 0.0
            )
            self._emit_snapshot_locked(
                percent=monotonic_percent,
                downloaded_bytes=estimated_bytes,
                total_bytes=total,
                phase=phase,
                speed_bytes_per_sec=speed,
            )

    def run(self) -> None:
        """Mengunduh paket pembaruan melalui Velopack UpdateManager."""
        monitor_thread: threading.Thread | None = None
        try:
            manager = _create_update_manager(self._feed_url)
            download_method = getattr(manager, "download_updates", None)
            if not callable(download_method):
                raise RuntimeError("Metode download_updates tidak tersedia.")

            with self._state_lock:
                self._emit_snapshot_locked(
                    percent=0,
                    downloaded_bytes=0,
                    total_bytes=self._active_total_bytes,
                    phase="connecting",
                    speed_bytes_per_sec=0.0,
                    force=True,
                )

            packages_dir = _find_velopack_packages_dir(manager)
            full_asset = self._plan.full_asset
            already_downloaded = (
                packages_dir is not None
                and full_asset is not None
                and bool(full_asset.filename)
                and (packages_dir / full_asset.filename).is_file()
            )

            if already_downloaded and full_asset is not None:
                with self._state_lock:
                    full_size = full_asset.size_bytes
                    self._emit_snapshot_locked(
                        percent=100,
                        downloaded_bytes=full_size,
                        total_bytes=full_size,
                        phase="preparing",
                        speed_bytes_per_sec=0.0,
                        force=True,
                    )
            elif packages_dir is not None and self._active_assets:
                self._snapshot_existing_files(packages_dir)
                self._stop_monitor.clear()
                monitor_thread = threading.Thread(
                    target=self._monitor_download_files,
                    args=(packages_dir,),
                    name="VelopackDownloadMonitor",
                    daemon=True,
                )
                monitor_thread.start()

            callback: Callable[[int], None] = self._emit_progress
            try:
                download_method(self._update_info, callback)
            except TypeError:
                download_method(self._update_info)

            self._stop_monitor.set()
            if monitor_thread is not None:
                monitor_thread.join(timeout=1.0)

            with self._state_lock:
                final_total = (
                    full_asset.size_bytes
                    if full_asset is not None
                    else self._active_total_bytes
                )
                final_downloaded = (
                    final_total if final_total > 0 else self._last_emitted_bytes
                )
                self._emit_snapshot_locked(
                    percent=100,
                    downloaded_bytes=final_downloaded,
                    total_bytes=final_total,
                    phase="finished",
                    speed_bytes_per_sec=0.0,
                    force=True,
                )

            self.download_finished.emit()
        except Exception as exc:
            self._stop_monitor.set()
            if monitor_thread is not None:
                monitor_thread.join(timeout=1.0)
            logger.exception("Gagal mengunduh pembaruan Velopack.")
            self.download_failed.emit(str(exc))
