"""Modul penyimpanan persisten konfigurasi printer thermal dalam format JSON."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from config import get_data_path
from core.system.printer.models import PrinterConfig

logger = logging.getLogger(__name__)


class PrinterConfigStore:
    """Mengelola operasi baca dan tulis file konfigurasi printer POS.

    Attributes:
        config_path: Lokasi absolut file JSON penyimpan pengaturan printer.
    """

    DEFAULT_RELATIVE_PATH: str = "config/printer_settings.json"

    def __init__(self, config_path: str | Path | None = None) -> None:
        """Menginisialisasi penyimpanan konfigurasi printer.

        Args:
            config_path: Path file konfigurasi kustom opsional. Jika None,
                menggunakan jalur default di bawah APP_DATA_DIR melalui get_data_path.
        """
        if config_path is not None:
            self.config_path: Path = Path(config_path).resolve()
        else:
            self.config_path = get_data_path(self.DEFAULT_RELATIVE_PATH)

    def load(self) -> PrinterConfig:
        """Membaca konfigurasi printer dari file JSON atau mengembalikan nilai bawaan.

        Returns:
            Instance PrinterConfig hasil pembacaan file, atau konfigurasi default
            apabila file belum tersedia atau mengalami kerusakan format.
        """
        if not self.config_path.exists():
            return PrinterConfig()

        try:
            raw_content = self.config_path.read_text(encoding="utf-8")
            parsed = json.loads(raw_content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "Format konfigurasi printer tidak valid pada %s, menggunakan default.",
                    self.config_path,
                )
                return PrinterConfig()
            return PrinterConfig.from_dict(parsed)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            logger.warning(
                "Gagal membaca konfigurasi printer dari %s (%s), menggunakan default.",
                self.config_path,
                exc,
            )
            return PrinterConfig()

    def save(self, config: PrinterConfig) -> Path:
        """Menyimpan konfigurasi printer ke disk secara aman dengan encoding UTF-8.

        Args:
            config: Objek PrinterConfig yang akan disimpan.

        Returns:
            Objek Path lokasi file konfigurasi yang berhasil ditulis.
        """
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(config.to_dict(), indent=2, ensure_ascii=False)
        self.config_path.write_text(serialized, encoding="utf-8")
        logger.info("Konfigurasi printer berhasil disimpan ke %s", self.config_path)
        return self.config_path
