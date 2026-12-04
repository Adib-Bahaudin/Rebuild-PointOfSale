"""Modul penyimpanan persisten konfigurasi sistem aplikasi POS."""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
import os
from pathlib import Path
import tempfile
from typing import Any

from config import get_data_path

logger = logging.getLogger(__name__)


@dataclass
class SystemConfig:
    """Menyimpan konfigurasi sistem aplikasi, termasuk kebijakan pembaruan.

    Attributes:
        auto_backup_restore_on_update: Jika True, aplikasi membuat backup database
            tanpa enkripsi sebelum update, lalu memulihkan, mengunci kembali, dan
            menghapus file backup setelah update berhasil sebelum login.
    """

    auto_backup_restore_on_update: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Mengonversi konfigurasi sistem ke dictionary untuk serialisasi JSON.

        Returns:
            Dictionary berisi seluruh field konfigurasi sistem.
        """
        return {
            "auto_backup_restore_on_update": bool(
                self.auto_backup_restore_on_update
            ),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SystemConfig:
        """Membentuk SystemConfig dari dictionary JSON dengan fallback aman.

        Args:
            data: Dictionary hasil pembacaan file JSON konfigurasi sistem.

        Returns:
            Instance SystemConfig yang valid.
        """
        raw_flag = data.get("auto_backup_restore_on_update", True)
        if isinstance(raw_flag, str):
            enabled = raw_flag.strip().lower() in {"1", "true", "yes", "on"}
        else:
            enabled = bool(raw_flag)
        return cls(auto_backup_restore_on_update=enabled)


class SystemConfigStore:
    """Mengelola operasi baca dan tulis file konfigurasi sistem POS.

    Attributes:
        config_path: Lokasi absolut file JSON penyimpan pengaturan sistem.
    """

    DEFAULT_RELATIVE_PATH: str = "config/system_settings.json"

    def __init__(self, config_path: str | Path | None = None) -> None:
        """Menginisialisasi penyimpanan konfigurasi sistem.

        Args:
            config_path: Path file konfigurasi kustom opsional. Jika None,
                menggunakan jalur default di bawah APP_DATA_DIR melalui get_data_path.
        """
        if config_path is not None:
            self.config_path: Path = Path(config_path).resolve()
        else:
            self.config_path = get_data_path(self.DEFAULT_RELATIVE_PATH)

    def load(self) -> SystemConfig:
        """Membaca konfigurasi sistem dari file JSON atau mengembalikan nilai bawaan.

        Returns:
            Instance SystemConfig hasil pembacaan file, atau konfigurasi default
            apabila file belum tersedia atau mengalami kerusakan format.
        """
        if not self.config_path.exists():
            return SystemConfig()

        try:
            raw_content = self.config_path.read_text(encoding="utf-8")
            parsed = json.loads(raw_content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "Format konfigurasi sistem tidak valid pada %s, menggunakan default.",
                    self.config_path,
                )
                return SystemConfig()
            return SystemConfig.from_dict(parsed)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            logger.warning(
                "Gagal membaca konfigurasi sistem dari %s (%s), menggunakan default.",
                self.config_path,
                exc,
            )
            return SystemConfig()

    def save(self, config: SystemConfig) -> Path:
        """Menyimpan konfigurasi sistem ke disk secara atomik dengan encoding UTF-8.

        Args:
            config: Objek SystemConfig yang akan disimpan.

        Returns:
            Objek Path lokasi file konfigurasi yang berhasil ditulis.
        """
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(config.to_dict(), indent=2, ensure_ascii=False)
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{self.config_path.name}.",
            suffix=".tmp",
            dir=str(self.config_path.parent),
        )
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
                temp_file.write(serialized)
                temp_file.flush()
                os.fsync(temp_file.fileno())
            os.replace(temp_path, self.config_path)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise
        logger.info("Konfigurasi sistem berhasil disimpan ke %s", self.config_path)
        return self.config_path
