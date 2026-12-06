"""Modul dialog konfirmasi pembatalan transaksi pengeluaran berbasis CustomDialog."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from util.customdialog import CustomDialog, DialogTitleBarConfig
from util.customtooltip import TooltipPosition, attach_tooltip
from util.helper.formatrupiah import format_rupiah
from util.helper.svg_helper import build_svg_icon

if TYPE_CHECKING:
    from ui.pengeluaran_page import ExpenseRow

_SVG_DELETE = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
    "stroke='{color}' stroke-width='1.9' stroke-linecap='round' "
    "stroke-linejoin='round'>"
    "<path d='M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12' fill='{color}' fill-opacity='0.2'/>"
    "<path d='M4 7h16'/>"
    "<path d='M9 7V4.500h6V7'/>"
    "<path d='M10 11v6M14 11v6'/>"
    "</svg>"
)

_TITLEBAR_CONFIG = DialogTitleBarConfig(
    titlebar_color="#0F1123",
    title_text_color="#EEF0FF",
    close_btn_color="transparent",
    close_btn_text_color="#EEF0FF",
    close_btn_hover_color="#E11D48",
    close_btn_pressed_color="#9F1239",
    border_color="#2D325A",
    background_color="#161830",
)

_DIALOG_QSS = """
QWidget#CustomDialogContent {
    background-color: transparent;
}
QLabel#DialogTitle {
    color: #FFFFFF;
    font-size: 17px;
    font-weight: 800;
    padding: 10px 14px;
    border-radius: 12px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #BE123C, stop:1 #7E22CE);
}
QFrame#DialogInfoFrame {
    background-color: #0F1123;
    border: 1px solid #2D325A;
    border-radius: 12px;
}
QLabel#DialogFieldLabel {
    color: #9AA3C7;
    font-size: 11px;
    font-weight: 600;
    background: transparent;
}
QLabel#DialogFieldValue {
    color: #EEF0FF;
    font-size: 12px;
    font-weight: 600;
    background: transparent;
}
QLabel#FieldLabel {
    color: #B4BBE0;
    font-size: 12px;
    font-weight: 600;
    background: transparent;
}
QLabel#FieldError {
    color: #FF7A93;
    font-size: 11px;
    font-weight: 600;
    background: transparent;
}
QPlainTextEdit {
    background-color: #0F1123;
    color: #EEF0FF;
    border: 1px solid #2D325A;
    border-radius: 10px;
    padding: 6px 8px;
    font-size: 13px;
    selection-background-color: #7C3AED;
    selection-color: #FFFFFF;
}
QPlainTextEdit:hover {
    border-color: #4B5394;
}
QPlainTextEdit:focus {
    border: 1px solid #22D3EE;
    background-color: #121631;
}
QPlainTextEdit:disabled {
    color: #606789;
    background-color: #14162A;
    border-color: #23264A;
}
QPushButton#VoidButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #E11D48, stop:1 #C026D3);
    color: #FFFFFF;
    border: 2px solid transparent;
    border-radius: 10px;
    padding: 7px 18px;
    font-size: 13px;
    font-weight: 700;
    min-width: 120px;
}
QPushButton#VoidButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FB4D6D, stop:1 #D946EF);
}
QPushButton#VoidButton:focus {
    border-color: #FECDD3;
}
QPushButton#VoidButton:pressed {
    background: #9F1239;
}
QPushButton#VoidCancelButton {
    background-color: #23264A;
    color: #D8DCF8;
    border: 1px solid #414780;
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
    min-width: 80px;
}
QPushButton#VoidCancelButton:hover,
QPushButton#VoidCancelButton:focus {
    border-color: #22D3EE;
    color: #FFFFFF;
}
"""


class VoidTransactionDialog(CustomDialog):
    """Dialog konfirmasi pembatalan transaksi dengan input alasan wajib.

    Signals:
        void_confirmed: Dipancarkan saat konfirmasi dibatalkan, membawa (id, alasan).
    """

    void_confirmed = Signal(int, str)

    def __init__(
        self,
        transaction: ExpenseRow,
        parent: QWidget | None = None,
    ) -> None:
        """Menginisialisasi dialog pembatalan dengan ringkasan transaksi.

        Args:
            transaction: Data baris transaksi yang akan dibatalkan.
            parent: Widget induk opsional.
        """
        super().__init__(parent=parent, titlebar_config=_TITLEBAR_CONFIG)
        self.setObjectName("VoidTransactionDialog")
        self.setWindowTitle("Batalkan Transaksi")
        self.setMinimumWidth(420)
        self._transaction = transaction

        self._setup_ui()
        self._apply_styles()
        self._connect_signals()
        self._populate_summary()

    def _setup_ui(self) -> None:
        """Menyusun judul, ringkasan transaksi, input alasan, dan tombol."""
        content = self.content_widget
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        title_label = QLabel("Batalkan Transaksi", content)
        title_label.setObjectName("DialogTitle")
        layout.addWidget(title_label)

        info_frame = QFrame(content)
        info_frame.setObjectName("DialogInfoFrame")
        info_layout = QGridLayout(info_frame)
        info_layout.setContentsMargins(12, 10, 12, 10)
        info_layout.setHorizontalSpacing(10)
        info_layout.setVerticalSpacing(4)

        fields = [
            ("Tanggal", self._transaction["transaction_date"]),
            ("Kategori", self._transaction["category_name"]),
            ("Jenis", self._transaction["activity_type"]),
            ("Nominal", format_rupiah(self._transaction["amount"])),
            ("Keterangan", self._transaction["description"] or "-"),
            (
                "Referensi",
                self._transaction["reference_number"] or "-",
            ),
            ("Metode", self._transaction["payment_method"]),
            ("Pencatat", self._transaction["created_by"]),
        ]

        for row_idx, (label_text, value_text) in enumerate(fields):
            label = QLabel(label_text, info_frame)
            label.setObjectName("DialogFieldLabel")
            value = QLabel(value_text, info_frame)
            value.setObjectName("DialogFieldValue")
            value.setWordWrap(True)
            info_layout.addWidget(label, row_idx, 0)
            info_layout.addWidget(value, row_idx, 1)

        info_layout.setColumnStretch(1, 1)
        layout.addWidget(info_frame)

        reason_label = QLabel("Alasan Pembatalan *", content)
        reason_label.setObjectName("FieldLabel")
        self.reason_input = QPlainTextEdit(content)
        self.reason_input.setObjectName("VoidReasonInput")
        self.reason_input.setPlaceholderText("Masukkan alasan pembatalan transaksi...")
        self.reason_input.setFixedHeight(70)
        attach_tooltip(
            self.reason_input,
            "Alasan pembatalan wajib diisi sebelum transaksi dibatalkan",
            position=TooltipPosition.RIGHT,
        )
        layout.addWidget(reason_label)
        layout.addWidget(self.reason_input)

        self.error_reason = QLabel(content)
        self.error_reason.setObjectName("FieldError")
        self.error_reason.setVisible(False)
        layout.addWidget(self.error_reason)

        self.button_box = QDialogButtonBox(content)
        self.button_box.setObjectName("VoidButtonBox")
        self.void_btn = self.button_box.addButton(
            "Batalkan Transaksi", QDialogButtonBox.ButtonRole.ActionRole
        )
        self.void_btn.setObjectName("VoidButton")
        self.void_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.void_btn.setIcon(build_svg_icon(_SVG_DELETE, "#FFFFFF", 14))
        self.void_btn.setIconSize(QSize(14, 14))

        cancel_btn = self.button_box.addButton(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setObjectName("VoidCancelButton")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        layout.addWidget(self.button_box)
        self.setLayout(layout)

    def _apply_styles(self) -> None:
        """Menerapkan gaya QSS untuk dialog pembatalan."""
        self.content_widget.setStyleSheet(_DIALOG_QSS)

    def _connect_signals(self) -> None:
        """Menghubungkan event tombol aksi dialog."""
        self.void_btn.clicked.connect(self._on_void_clicked)
        self.button_box.rejected.connect(self.reject)

    def _populate_summary(self) -> None:
        """Mengisi ringkasan transaksi pada frame informasi dialog."""
        pass

    def _on_void_clicked(self) -> None:
        """Memvalidasi alasan dan memancarkan sinyal void_confirmed jika valid."""
        reason = self.reason_input.toPlainText().strip()
        if not reason:
            self.error_reason.setText("Alasan pembatalan harus diisi.")
            self.error_reason.setVisible(True)
            self.reason_input.setFocus()
            return
        self.error_reason.setVisible(False)
        self.void_confirmed.emit(self._transaction["id"], reason)
        self.accept()
