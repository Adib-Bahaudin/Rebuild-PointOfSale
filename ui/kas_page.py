"""Pembungkus tampilan Pengeluaran dan Pemasukan Kas berbasis QStackedWidget."""

from __future__ import annotations

from PySide6.QtWidgets import QStackedWidget, QWidget

from ui.pemasukan_page import PemasukanPage
from ui.pengeluaran_page import PengeluaranPage


class KasPage(QStackedWidget):
    """Menampilkan halaman pengeluaran dan pemasukan dalam satu stack.

    Kedua halaman tetap menjadi widget independen. Tombol navigasi pada setiap
    halaman dihubungkan ke stack tanpa memindahkan logika form maupun backend.

    Attributes:
        pengeluaran_page: Halaman pencatatan dan riwayat pengeluaran kas.
        pemasukan_page: Halaman pencatatan dan riwayat pemasukan kas.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        pengeluaran_page: PengeluaranPage | None = None,
        pemasukan_page: PemasukanPage | None = None,
    ) -> None:
        """Menyusun stack dengan halaman pengeluaran sebagai tampilan awal.

        Args:
            parent: Widget induk opsional.
            pengeluaran_page: Instance pengeluaran yang sudah disiapkan, atau
                None untuk membuat instance baru.
            pemasukan_page: Instance pemasukan yang sudah disiapkan, atau None
                untuk membuat instance baru.
        """
        super().__init__(parent)
        self.setObjectName("KasPage")

        self.pengeluaran_page = (
            pengeluaran_page if pengeluaran_page is not None else PengeluaranPage()
        )
        self.pemasukan_page = (
            pemasukan_page if pemasukan_page is not None else PemasukanPage()
        )

        self.addWidget(self.pengeluaran_page)
        self.addWidget(self.pemasukan_page)

        self.pengeluaran_page.add_income_requested.connect(self.show_pemasukan)
        self.pemasukan_page.add_expense_requested.connect(self.show_pengeluaran)
        self.currentChanged.connect(self._on_current_changed)

        self.setCurrentWidget(self.pengeluaran_page)
        self._on_current_changed(self.currentIndex())

    def show_pengeluaran(self) -> None:
        """Menampilkan stack halaman pengeluaran kas."""
        self.setCurrentWidget(self.pengeluaran_page)

    def show_pemasukan(self) -> None:
        """Menampilkan stack halaman pemasukan kas."""
        self.setCurrentWidget(self.pemasukan_page)

    def _on_current_changed(self, index: int) -> None:
        """Mengaktifkan pintasan keyboard hanya untuk halaman yang terlihat.

        Args:
            index: Indeks halaman stack yang baru menjadi aktif.
        """
        current_page = self.widget(index)
        self.pengeluaran_page.set_shortcuts_enabled(
            current_page is self.pengeluaran_page
        )
        self.pemasukan_page.set_shortcuts_enabled(current_page is self.pemasukan_page)
