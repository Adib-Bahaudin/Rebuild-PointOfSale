"""Modul pengelola styling dan perilaku QScrollBar terpusat untuk aplikasi POS.

Modul ini menyediakan GlobalScrollBarManager yang mencegat instansiasi seluruh
QScrollBar di tingkat QApplication melalui event filter, memberikan tampilan modern
bergaya gelap dengan efek hover halus, sudut membulat, serta konfigurasi interaksi
scrolling yang responsif.
"""

from __future__ import annotations

from typing import Final

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication, QScrollBar


class GlobalScrollBarManager(QObject):
    """Pengelola terpusat untuk mencegat, mendesain, dan mengatur perilaku QScrollBar.

    Menggunakan event filter pada QApplication untuk mendeteksi instansiasi
    atau event Polish dari setiap QScrollBar, kemudian menerapkan gaya QSS modern
    yang serasi dengan tema gelap aplikasi tanpa mengubah fungsionalitas.

    Attributes:
        SCROLLBAR_QSS: String QSS styling scrollbar vertikal dan horizontal.
    """

    SCROLLBAR_QSS: Final[str] = """
        QScrollBar:vertical {
            background: transparent;
            width: 8px;
            margin: 2px;
        }
        QScrollBar:horizontal {
            background: transparent;
            height: 8px;
            margin: 2px;
        }
        QScrollBar::handle {
            background: #3B4175;
            border-radius: 2px;
            min-height: 28px;
            min-width: 28px;
        }
        QScrollBar::handle:hover {
            background: #8B5CF6;
        }
        QScrollBar::add-line, QScrollBar::sub-line {
            width: 0px;
            height: 0px;
        }
        QScrollBar::add-page, QScrollBar::sub-page {
            background: transparent;
        }
    """

    def __init__(self, app: QApplication) -> None:
        """Menginisialisasi GlobalScrollBarManager dan memasang filter pada aplikasi.

        Args:
            app: Objek QApplication utama aplikasi.
        """
        super().__init__(app)
        self._app: QApplication = app
        self._app.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Menyaring event pada seluruh komponen untuk menangkap pembuatan QScrollBar.

        Args:
            watched: Objek Qt yang sedang diproses event-nya.
            event: Objek event Qt yang diterima.

        Returns:
            bool: Hasil delegasi event handling ke kelas induk.
        """
        if (
            event.type() == QEvent.Type.Polish
            and isinstance(watched, QScrollBar)
            and not watched.property("_custom_styled")
        ):
            self.configure_scrollbar(watched)
            watched.setProperty("_custom_styled", True)

        return super().eventFilter(watched, event)

    def configure_scrollbar(self, scrollbar: QScrollBar) -> None:
        """Mengatur styling visual dan sensitivitas step pada instance scrollbar.

        Args:
            scrollbar: Objek QScrollBar yang akan dikonfigurasi.
        """
        scrollbar.setStyleSheet(self.SCROLLBAR_QSS)
        scrollbar.setSingleStep(20)
