"""Modul autocomplete pencarian produk instan berbasis memori untuk panel kasir DashboardPOS."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QStringListModel, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QComboBox, QCompleter, QLineEdit, QListView
from shiboken6 import isValid

from ui.dashboard_ui import SCROLLBAR_STYLE
from util.helper.formatrupiah import format_rupiah

if TYPE_CHECKING:
    from core.transaksi_backend import CatalogProduct, TransactionRepository

logger = logging.getLogger(__name__)


class ProductSearchCompleter(QObject):
    """Mengelola dropdown autocomplete pencarian produk instan berbasis cache katalog.

    Katalog produk aktif dimuat ke memori agar pemfilteran berjalan seketika
    tanpa query database berulang saat kasir mengetik, dengan batas maksimum
    item pada dropdown sesuai ``max_items``.

    Signals:
        product_selected: Dipancarkan ketika pengguna memilih salah satu item saran.
    """

    product_selected = Signal(object)

    def __init__(
        self,
        search_input: QLineEdit,
        category_combo: QComboBox,
        repository: TransactionRepository,
        max_items: int = 20,
        parent: Optional[QObject] = None,
    ) -> None:
        """Menginisialisasi completer pencarian produk berbasis katalog in-memory.

        Args:
            search_input: Widget QLineEdit target input pencarian.
            category_combo: Widget QComboBox filter kategori aktif.
            repository: Repository transaksi untuk memuat katalog produk.
            max_items: Jumlah maksimum saran yang ditampilkan pada dropdown.
            parent: Objek QObject induk opsional.
        """
        super().__init__(parent or search_input)
        self._search_input = search_input
        self._category_combo = category_combo
        self._repository = repository
        self._max_items = max(1, int(max_items))

        self._all_products: list[CatalogProduct] = []
        self._filtered_products: list[CatalogProduct] = []
        self._label_to_product: dict[str, CatalogProduct] = {}
        self._label_lower_to_product: dict[str, CatalogProduct] = {}

        self._model = QStringListModel(self)
        self._completer = QCompleter(self._model, self._search_input)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.setCompletionMode(
            QCompleter.CompletionMode.UnfilteredPopupCompletion
        )
        self._completer.setMaxVisibleItems(self._max_items)

        self._configure_popup()
        self._search_input.setCompleter(self._completer)

        popup = self._completer.popup()
        if popup is not None:
            popup.installEventFilter(self)

        self._search_input.textEdited.connect(self._on_text_edited)
        self._search_input.textChanged.connect(self._on_text_changed)
        self._category_combo.currentTextChanged.connect(self._on_category_changed)
        self._completer.activated.connect(self._on_item_activated)

        self.refresh_catalog()

    def _hide_popup(self) -> None:
        """Menyembunyikan popup daftar saran autocomplete jika sedang terbuka."""
        popup = self._completer.popup()
        if popup is not None:
            popup.hide()

    def _schedule_popup_adjust(self, *_args: object) -> None:
        """Menjadwalkan penyesuaian ukuran popup setelah model completer diperbarui."""
        QTimer.singleShot(0, self._adjust_popup_geometry)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Menyesuaikan tinggi dan lebar popup setiap kali dropdown saran dibuka."""
        try:
            if not isValid(self._completer):
                return False
            popup = self._completer.popup()
            if popup is not None and watched is popup and event.type() == QEvent.Type.Show:
                self._schedule_popup_adjust()
        except RuntimeError:
            return False
        return super().eventFilter(watched, event)

    def _adjust_popup_geometry(self) -> None:
        """Mengatur tinggi dropdown secara fleksibel sesuai jumlah item dan ruang layar."""
        popup = self._completer.popup()
        if popup is None or not popup.isVisible():
            return

        count = min(self._model.rowCount(), self._max_items)
        if count <= 0:
            return

        popup.ensurePolished()
        row_h = max(24, popup.sizeHintForRow(0))
        spacing = popup.spacing() if isinstance(popup, QListView) else 0
        margins = popup.contentsMargins()
        frame = popup.frameWidth() * 2
        chrome_h = margins.top() + margins.bottom() + frame + 4

        screen = self._search_input.screen() or QApplication.primaryScreen()
        avail: QRect | None = None
        input_top = 0
        input_bottom = 0
        if screen is not None:
            avail = screen.availableGeometry()
            input_top = self._search_input.mapToGlobal(QPoint(0, 0)).y()
            input_bottom = self._search_input.mapToGlobal(
                QPoint(0, self._search_input.height())
            ).y()
            space_below = avail.bottom() - input_bottom - 12
            space_above = input_top - avail.top() - 12
            max_avail_h = (
                space_below
                if space_below >= 220
                else max(space_below, space_above, 220)
            )
            max_avail_w = max(300, avail.width() - 24)
        else:
            max_avail_h = 480
            max_avail_w = 900

        per_row = row_h + spacing
        max_fit_rows = max(1, (max_avail_h - chrome_h + spacing) // per_row)
        visible_rows = min(count, max_fit_rows, self._max_items)

        target_h = (
            (visible_rows * row_h)
            + (max(0, visible_rows - 1) * spacing)
            + chrome_h
        )
        target_w = min(
            max_avail_w,
            max(self._search_input.width(), popup.sizeHintForColumn(0) + 36),
        )

        popup.resize(target_w, target_h)
        if avail is not None and popup.y() >= input_bottom - 2:
            if popup.y() + target_h > avail.bottom() - 8:
                popup.move(popup.x(), max(avail.top() + 8, input_top - target_h - 4))

    def _configure_popup(self) -> None:
        """Menata tampilan visual popup dropdown saran agar lega, jelas, dan modern."""
        popup = self._completer.popup()
        if popup is None:
            return

        popup.setObjectName("searchCompleterPopup")
        if isinstance(popup, QListView):
            popup.setUniformItemSizes(True)
            popup.setSpacing(2)

        popup.setStyleSheet(
            f"""
            QListView#searchCompleterPopup {{
                background-color: #13192D;
                color: #E2E8F0;
                border: 1.5px solid #06B6D4;
                border-radius: 8px;
                padding: 5px;
                outline: none;
                font-size: 13px;
            }}
            QListView#searchCompleterPopup::item {{
                padding: 8px 12px;
                border-radius: 6px;
            }}
            QListView#searchCompleterPopup::item:selected {{
                background-color: rgba(14, 165, 233, 0.25);
                color: #67E8F9;
                font-weight: 600;
            }}
            QListView#searchCompleterPopup::item:hover {{
                background-color: rgba(56, 189, 248, 0.14);
            }}
            {SCROLLBAR_STYLE}
            """
        )

    @staticmethod
    def _format_product_label(product: CatalogProduct) -> str:
        """Menyusun teks baris saran autocomplete dalam format SKU | Nama Barang - Harga."""
        price_str = format_rupiah(product.selling_price)
        return f"{product.sku} | {product.display_name} - {price_str}"

    @staticmethod
    def _matches_category(product: CatalogProduct, category_filter: str) -> bool:
        """Memeriksa apakah produk sesuai dengan filter kategori dropdown saat ini."""
        cleaned = category_filter.strip()
        if not cleaned or cleaned == "Semua Produk":
            return True
        if cleaned == "Produk Satuan":
            return product.line_type == "ITEM" and product.conversion_qty == 1
        if cleaned == "Produk Paket":
            return product.line_type == "ITEM" and product.conversion_qty > 1
        if cleaned == "Jasa":
            return product.line_type == "SERVICE"
        return (
            product.line_type == "ITEM"
            and product.category_name.strip().lower() == cleaned.lower()
        )

    def refresh_catalog(self) -> None:
        """Memuat ulang daftar katalog aktif dari repository ke cache in-memory."""
        if not hasattr(self._repository, "fetch_active_catalog"):
            return

        try:
            self._all_products = list(self._repository.fetch_active_catalog())
        except Exception as exc:
            logger.warning("Gagal memuat katalog autocomplete produk: %s", exc)
            return

        self._apply_category_filter()
        query = self._search_input.text().strip()
        if query:
            self._update_suggestions(query, show_popup=self._search_input.hasFocus())

    def _apply_category_filter(self) -> None:
        """Menyaring katalog in-memory sesuai kategori aktif."""
        category = self._category_combo.currentText()
        filtered: list[CatalogProduct] = []
        self._label_to_product.clear()
        self._label_lower_to_product.clear()

        for product in self._all_products:
            if not self._matches_category(product, category):
                continue
            label = self._format_product_label(product)
            filtered.append(product)
            self._label_to_product[label] = product
            self._label_lower_to_product[label.lower()] = product

        self._filtered_products = filtered

    def _update_suggestions(self, query: str, *, show_popup: bool = True) -> None:
        """Menyaring produk dari cache in-memory hingga max_items dan memperbarui popup."""
        cleaned = query.strip()
        if not cleaned:
            self._model.setStringList([])
            self._hide_popup()
            return

        category = self._category_combo.currentText()
        matches = self.find_matching_products(
            cleaned,
            category_filter=category,
            limit=self._max_items,
        )
        labels = [self._format_product_label(product) for product in matches]
        self._model.setStringList(labels)

        if show_popup:
            if labels:
                self._completer.complete()
                self._schedule_popup_adjust()
            else:
                self._hide_popup()

    def _on_text_edited(self, text: str) -> None:
        """Memperbarui daftar saran instan saat pengguna mengetik pada input pencarian."""
        self._update_suggestions(text, show_popup=True)

    def _on_text_changed(self, text: str) -> None:
        """Membersihkan daftar saran dan menutup popup saat input dikosongkan."""
        if not text.strip():
            self._model.setStringList([])
            self._hide_popup()

    def _on_category_changed(self, _category: str) -> None:
        """Memperbarui daftar saran instan ketika kategori filter diubah."""
        self._apply_category_filter()
        query = self._search_input.text().strip()
        if query:
            self._update_suggestions(query, show_popup=self._search_input.hasFocus())
        else:
            self._model.setStringList([])
            self._hide_popup()

    def resolve_by_label(self, label_text: str) -> Optional[CatalogProduct]:
        """Mencari produk berdasarkan teks label dropdown persis."""
        cleaned = label_text.strip()
        if not cleaned:
            return None
        return (
            self._label_to_product.get(cleaned)
            or self._label_lower_to_product.get(cleaned.lower())
        )

    def find_matching_products(
        self,
        query: str,
        category_filter: str = "Semua Produk",
        limit: int = 50,
    ) -> list[CatalogProduct]:
        """Mencari produk dari cache in-memory sesuai kata kunci, kategori, dan batas jumlah."""
        cleaned = query.strip().lower()
        if not cleaned or not self._all_products:
            return []

        exact_or_partial: list[CatalogProduct] = []
        for product in self._all_products:
            if not self._matches_category(product, category_filter):
                continue
            if (
                cleaned in product.sku.lower()
                or cleaned in product.name.lower()
                or cleaned in product.variant_name.lower()
            ):
                exact_or_partial.append(product)

        exact_or_partial.sort(
            key=lambda prod: (
                0 if prod.sku.lower() == cleaned else 1,
                prod.name.lower(),
                prod.conversion_qty,
            )
        )
        return exact_or_partial[: max(1, int(limit))]

    def _on_item_activated(self, text: str) -> None:
        """Memancarkan sinyal product_selected saat pengguna memilih item saran."""
        selected = self.resolve_by_label(text)
        if selected is not None:
            self.product_selected.emit(selected)
