"""Modul deteksi dan klasifikasi printer fisik serta thermal pada sistem Windows."""

from __future__ import annotations

import importlib
import logging
from collections.abc import Callable
from typing import Any

from core.system.printer.models import PrinterCategory, PrinterInfo

logger = logging.getLogger(__name__)

EnumPrintersCallable = Callable[[], list[dict[str, Any]]]
DefaultPrinterCallable = Callable[[], str]


def _load_win32print() -> Any | None:
    """Memuat modul win32print secara dinamis jika tersedia di lingkungan Windows.

    Returns:
        Objek modul win32print jika terpasang, atau None jika tidak tersedia.
    """
    try:
        return importlib.import_module("win32print")
    except ImportError:
        return None


def _default_enum_printers() -> list[dict[str, Any]]:
    """Mengambil daftar mentah seluruh printer dari Windows Print Spooler level 2.

    Returns:
        Daftar dictionary metadata printer, atau list kosong jika win32print tidak tersedia.
    """
    win32print = _load_win32print()
    if win32print is None:
        logger.warning(
            "Modul pywin32 (win32print) belum terpasang. Deteksi printer dilewati."
        )
        return []

    try:
        flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
        raw_printers = win32print.EnumPrinters(flags, None, 2)
        return [dict(item) for item in raw_printers]
    except Exception as exc:
        logger.warning("Gagal membaca daftar printer dari Windows: %s", exc)
        return []


def _default_get_default_printer() -> str:
    """Mengambil nama printer bawaan sistem operasi secara aman.

    Returns:
        Nama printer default, atau string kosong jika tidak tersedia.
    """
    win32print = _load_win32print()
    if win32print is None:
        return ""

    try:
        return str(win32print.GetDefaultPrinter())
    except Exception:
        return ""


class PrinterDetector:
    """Mendeteksi seluruh printer di komputer dan memprioritaskan printer thermal kasir."""

    THERMAL_KEYWORDS: tuple[str, ...] = (
        "pos",
        "thermal",
        "receipt",
        "struk",
        "kasir",
        "58",
        "80",
        "xprinter",
        "xp-",
        "tm-t",
        "tm-u",
        "epson tm",
        "kassen",
        "panda",
        "vsc",
        "rongta",
        "bixolon",
        "star tsp",
        "eppos",
        "blueprint",
        "codeshop",
        "generic / text only",
    )

    VIRTUAL_KEYWORDS: tuple[str, ...] = (
        "microsoft print to pdf",
        "microsoft xps",
        "onenote",
        "fax",
        "anydesk",
        "pdf",
        "snagit",
        "send to",
        "evernote",
    )

    MIN_THERMAL_WIDTH_MM: float = 40.0
    MAX_THERMAL_WIDTH_MM: float = 90.0

    def __init__(
        self,
        extra_thermal_keywords: list[str] | None = None,
        enum_printers_fn: EnumPrintersCallable | None = None,
        default_printer_fn: DefaultPrinterCallable | None = None,
    ) -> None:
        """Menginisialisasi detektor printer dengan dukungan injeksi fungsi untuk pengujian.

        Args:
            extra_thermal_keywords: Daftar kata kunci merek atau model thermal tambahan.
            enum_printers_fn: Fungsi kustom pengambil daftar printer mentah untuk unit test.
            default_printer_fn: Fungsi kustom pengambil nama printer default untuk unit test.
        """
        custom = tuple(
            keyword.strip().lower()
            for keyword in (extra_thermal_keywords or [])
            if keyword.strip()
        )
        self._thermal_keywords: tuple[str, ...] = self.THERMAL_KEYWORDS + custom
        self._enum_printers_fn: EnumPrintersCallable = (
            enum_printers_fn if enum_printers_fn is not None else _default_enum_printers
        )
        self._default_printer_fn: DefaultPrinterCallable = (
            default_printer_fn
            if default_printer_fn is not None
            else _default_get_default_printer
        )

    def _extract_paper_width_mm(self, raw_printer: dict[str, Any]) -> float | None:
        """Membaca lebar kertas bawaan dalam milimeter dari metadata DEVMODE printer.

        Args:
            raw_printer: Dictionary metadata printer dari Windows atau sumber mock.

        Returns:
            Lebar kertas dalam milimeter, atau None jika informasi tidak tersedia.
        """
        direct_width = raw_printer.get("paper_width_mm")
        if isinstance(direct_width, (int, float)) and direct_width > 0:
            return round(float(direct_width), 1)

        devmode = raw_printer.get("pDevMode")
        if devmode is None:
            return None

        raw_width = getattr(devmode, "PaperWidth", 0)
        if isinstance(raw_width, (int, float)) and raw_width > 0:
            return round(float(raw_width) / 10.0, 1)
        return None

    def _classify_printer(
        self,
        name: str,
        driver_name: str,
        paper_width_mm: float | None,
    ) -> PrinterCategory:
        """Mengklasifikasikan printer ke kategori Thermal, Standar, atau Virtual.

        Args:
            name: Nama printer.
            driver_name: Nama driver printer.
            paper_width_mm: Lebar kertas bawaan dalam milimeter.

        Returns:
            Kategori printer hasil evaluasi heuristik.
        """
        combined_text = f"{name} {driver_name}".lower()

        if any(keyword in combined_text for keyword in self.VIRTUAL_KEYWORDS):
            return "Virtual"

        is_keyword_match = any(
            keyword in combined_text for keyword in self._thermal_keywords
        )
        is_width_match = (
            paper_width_mm is not None
            and self.MIN_THERMAL_WIDTH_MM <= paper_width_mm <= self.MAX_THERMAL_WIDTH_MM
        )

        if is_keyword_match or is_width_match:
            return "Thermal"

        return "Standar"

    def get_all_printers(self, include_virtual: bool = False) -> list[PrinterInfo]:
        """Mengambil semua printer terdeteksi dengan urutan prioritas Thermal di awal.

        Args:
            include_virtual: Jika True, printer virtual seperti PDF tetap disertakan.

        Returns:
            Daftar objek PrinterInfo yang terurut dari Thermal, Standar, lalu Virtual.
        """
        raw_printers = self._enum_printers_fn()
        default_name = self._default_printer_fn()
        detected: list[PrinterInfo] = []

        for raw in raw_printers:
            name = str(raw.get("pPrinterName", "")).strip()
            if not name:
                continue

            driver_name = str(raw.get("pDriverName", "")).strip()
            port_name = str(raw.get("pPortName", "")).strip()
            paper_width_mm = self._extract_paper_width_mm(raw)
            category = self._classify_printer(name, driver_name, paper_width_mm)

            if category == "Virtual" and not include_virtual:
                continue

            detected.append(
                PrinterInfo(
                    name=name,
                    driver_name=driver_name,
                    port_name=port_name,
                    category=category,
                    is_thermal=category == "Thermal",
                    is_default=name == default_name,
                    paper_width_mm=paper_width_mm,
                )
            )

        priority_order: dict[PrinterCategory, int] = {
            "Thermal": 0,
            "Standar": 1,
            "Virtual": 2,
        }
        detected.sort(
            key=lambda item: (priority_order[item.category], item.name.lower())
        )
        return detected

    def get_thermal_printers(self) -> list[PrinterInfo]:
        """Mengambil khusus daftar printer yang terdeteksi sebagai thermal kasir.

        Returns:
            Daftar objek PrinterInfo dengan kategori Thermal.
        """
        return [
            printer
            for printer in self.get_all_printers(include_virtual=False)
            if printer.is_thermal
        ]

    def get_standard_printers(self) -> list[PrinterInfo]:
        """Mengambil daftar printer non-thermal (laser/inkjet) sebagai referensi.

        Returns:
            Daftar objek PrinterInfo dengan kategori Standar.
        """
        return [
            printer
            for printer in self.get_all_printers(include_virtual=False)
            if printer.category == "Standar"
        ]

    def find_printer_by_name(self, printer_name: str) -> PrinterInfo | None:
        """Mencari informasi printer spesifik berdasarkan namanya.

        Args:
            printer_name: Nama printer yang dicari.

        Returns:
            Objek PrinterInfo jika ditemukan, atau None jika tidak terdaftar.
        """
        target = printer_name.strip().lower()
        if not target:
            return None

        for printer in self.get_all_printers(include_virtual=True):
            if printer.name.lower() == target:
                return printer
        return None
