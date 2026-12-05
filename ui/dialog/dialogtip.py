"""Modul dialog input tip kasir kustom berbasis CustomDialog."""

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIntValidator,
    QLinearGradient,
    QPainter,
    QPaintEvent,
    QPalette,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from util.customdialog import CustomDialog, DialogTitleBarConfig
from util.helper.svg_helper import build_svg_icon, render_svg_pixmap

_SVG_TIP_BADGE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
    '<defs><linearGradient id="tip_badge" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#22D3EE"/>'
    '<stop offset="0.55" stop-color="#818CF8"/>'
    '<stop offset="1" stop-color="#F472B6"/>'
    "</linearGradient></defs>"
    '<rect x="1" y="1" width="46" height="46" rx="14" fill="url(#tip_badge)"/>'
    '<g fill="none" stroke="#0B1020" stroke-width="2.3" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="23" cy="25" r="9.5"/>'
    '<path d="M23 18.5v13"/>'
    '<path d="M19.5 21h5.2a2.6 2.6 0 0 1 0 5.2h-3.4a2.6 2.6 0 0 0 0 5.2h5.2"/>'
    "</g>"
    '<path d="M35.5 10l1.1 2.9 2.9 1.1-2.9 1.1-1.1 2.9-1.1-2.9-2.9-1.1 '
    '2.9-1.1Z" fill="#0B1020"/>'
    "</svg>"
)

_SVG_BOLT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M13 2 4.5 13.5H11l-1 8.5L19.5 10H13Z"/>'
    "</svg>"
)

_SVG_SPARKLE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M11 3l1.8 4.8L17.6 9.6l-4.8 1.8L11 16.2 9.2 11.4 4.4 9.6l4.8-1.8Z"/>'
    '<path d="M18.5 14l.9 2.2 2.2.9-2.2.9-.9 2.2-.9-2.2-2.2-.9 2.2-.9Z"/>'
    "</svg>"
)

_SVG_WALLET = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M4 7.5A2.5 2.5 0 0 1 6.5 5H18a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6.5'
    'A2.5 2.5 0 0 1 4 16.5Z"/>'
    '<path d="M4 8h16"/>'
    '<path d="M14.5 12H21v4h-6.5a2 2 0 0 1 0-4Z"/>'
    "</svg>"
)

_SVG_RESET = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M4 10a8 8 0 1 0 2.3-5.7"/>'
    '<path d="M4 5v5h5"/>'
    "</svg>"
)

_SVG_CLOSE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M6 6l12 12M18 6 6 18"/>'
    "</svg>"
)

_SVG_CHECK = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2.6" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M5 12.5l4.5 4.5L19 7.5"/>'
    "</svg>"
)


def _format_rupiah(value: int) -> str:
    """Memformat nominal bilangan bulat dengan pemisah ribuan titik.

    Args:
        value: Nominal yang akan diformat menjadi teks rupiah.

    Returns:
        String nominal tanpa simbol mata uang, misalnya "10.000".
    """
    return f"{max(0, value):,}".replace(",", ".")


def _tint(color: str, alpha: float) -> str:
    """Mengubah kode warna heksadesimal menjadi warna rgba transparan.

    Args:
        color: Kode warna heksadesimal yang menjadi dasar tint.
        alpha: Nilai transparansi antara 0.0 hingga 1.0.

    Returns:
        String warna rgba yang dapat dipakai pada stylesheet Qt.
    """
    accent = QColor(color)
    return (
        f"rgba({accent.red()}, {accent.green()}, {accent.blue()}, "
        f"{max(0.0, min(1.0, alpha)):.2f})"
    )


def _quick_button_style(accent: str) -> str:
    """Menyusun stylesheet tombol nominal cepat dengan aksen neon.

    Args:
        accent: Kode warna aksen untuk border dan status hover.

    Returns:
        String stylesheet siap pakai untuk tombol pilihan cepat.
    """
    return f"""
        QPushButton {{
            background-color: {_tint(accent, 0.08)};
            color: #E2E8F0;
            border: 1px solid {_tint(accent, 0.38)};
            border-radius: 10px;
            padding: 9px 12px;
            font-size: 12px;
            font-weight: 700;
            text-align: left;
        }}
        QPushButton:hover {{
            background-color: {_tint(accent, 0.17)};
            border-color: {accent};
            color: #FFFFFF;
        }}
        QPushButton:pressed {{
            background-color: {_tint(accent, 0.10)};
            border-color: {accent};
        }}
        QPushButton:disabled {{
            background-color: #121523;
            color: #4C5674;
            border-color: #232842;
        }}
    """


class _HeroBanner(QFrame):
    """Panel header bergradasi dengan pendar neon Lembut."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi panel header dialog tip.

        Args:
            parent: Widget induk pemilik panel header.
        """
        super().__init__(parent)
        self.setMinimumHeight(96)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar bergradasi, pendar sudut, dan garis tepi neon.

        Args:
            event: Event penggambaran ulang dari Qt.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)

        background = QLinearGradient(rect.topLeft(), rect.bottomRight())
        background.setColorAt(0.0, QColor("#12152B"))
        background.setColorAt(0.55, QColor("#1A1740"))
        background.setColorAt(1.0, QColor("#102A38"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(background))
        painter.drawRoundedRect(rect, 16.0, 16.0)

        glows = (
            (QPointF(rect.left() + 18.0, rect.top() + 8.0), QColor("#22D3EE"), 95),
            (
                QPointF(rect.right() - 8.0, rect.bottom() + 8.0),
                QColor("#A78BFA"),
                80,
            ),
        )
        for center, glow_color, alpha in glows:
            glow = QRadialGradient(center, rect.width() * 0.62)
            inner = QColor(glow_color)
            inner.setAlpha(alpha)
            outer = QColor(glow_color)
            outer.setAlpha(0)
            glow.setColorAt(0.0, inner)
            glow.setColorAt(1.0, outer)
            painter.setBrush(QBrush(glow))
            painter.drawRoundedRect(rect, 16.0, 16.0)

        border = QLinearGradient(rect.topLeft(), rect.bottomRight())
        border.setColorAt(0.0, QColor("#22D3EE"))
        border.setColorAt(0.5, QColor("#5B5F92"))
        border.setColorAt(1.0, QColor("#A78BFA"))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(border), 1.4))
        painter.drawRoundedRect(rect, 16.0, 16.0)
        painter.end()


class _AmountField(QFrame):
    """Kolom nominal tip dengan bingkai neon yang menyala saat fokus.

    Attributes:
        input: Kolom teks nominal yang dipakai dialog untuk membaca nilai.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi kolom nominal beserta label awalan rupiah.

        Args:
            parent: Widget induk pemilik kolom nominal.
        """
        super().__init__(parent)
        self._focused = False
        self.setMinimumHeight(64)

        self.input = QLineEdit(self)
        self.input.setFrame(False)
        self.input.setMinimumHeight(42)
        self.input.setStyleSheet(
            """
            QLineEdit {
                background-color: transparent;
                border: none;
                color: #F8FAFC;
                font-size: 26px;
                font-weight: 700;
                selection-background-color: #22D3EE;
                selection-color: #0B1020;
                padding: 0px;
            }
            """
        )
        palette = self.input.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#4B5575"))
        self.input.setPalette(palette)
        self.input.installEventFilter(self)

        prefix = QLabel("Rp", self)
        prefix.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        prefix.setStyleSheet(
            """
            QLabel {
                color: #22D3EE;
                font-size: 15px;
                font-weight: 700;
                background: transparent;
                padding-bottom: 3px;
            }
            """
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 8, 18, 8)
        layout.setSpacing(10)
        layout.addWidget(prefix, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.input, 1)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Memperbarui pendar bingkai saat kolom teks memperoleh atau kehilangan fokus.

        Args:
            watched: Objek yang sedang diamati oleh filter event.
            event: Event Qt yang dikirimkan kepada objek tersebut.

        Returns:
            Boolean hasil pemrosesan event filter induk.
        """
        if watched is self.input and event.type() in (
            QEvent.Type.FocusIn,
            QEvent.Type.FocusOut,
        ):
            self._focused = event.type() == QEvent.Type.FocusIn
            self.update()
        return super().eventFilter(watched, event)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar gelap, pendar fokus, dan garis tepi kolom nominal.

        Args:
            event: Event penggambaran ulang dari Qt.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)

        background = QLinearGradient(rect.topLeft(), rect.bottomRight())
        background.setColorAt(0.0, QColor("#0B0E1A"))
        background.setColorAt(1.0, QColor("#151B30"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(background))
        painter.drawRoundedRect(rect, 14.0, 14.0)

        if self._focused:
            glow = QRadialGradient(
                QPointF(rect.left() + rect.width() * 0.15, rect.center().y()),
                rect.width() * 0.8,
            )
            inner = QColor("#22D3EE")
            inner.setAlpha(42)
            outer = QColor("#22D3EE")
            outer.setAlpha(0)
            glow.setColorAt(0.0, inner)
            glow.setColorAt(1.0, outer)
            painter.setBrush(QBrush(glow))
            painter.drawRoundedRect(rect, 14.0, 14.0)

            border = QLinearGradient(rect.topLeft(), rect.topRight())
            border.setColorAt(0.0, QColor("#22D3EE"))
            border.setColorAt(1.0, QColor("#A78BFA"))
            painter.setPen(QPen(QBrush(border), 2.0))
        else:
            painter.setPen(QPen(QColor("#2A3150"), 1.5))

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect, 14.0, 14.0)
        painter.end()


class DialogTip(CustomDialog):
    """Dialog modal untuk menentukan nominal tip atau bonus kasir pada transaksi."""

    def __init__(
        self,
        parent: QWidget | None = None,
        initial_tip: int = 0,
        change_amount: int = 0,
    ) -> None:
        """Menginisialisasi dialog tip kasir dengan opsi nilai cepat dan kembalian.

        Args:
            parent: Widget induk pemilik jendela dialog.
            initial_tip: Nominal tip transaksi yang saat ini sedang aktif.
            change_amount: Nominal kembalian transaksi yang dapat dialihkan menjadi tip.
        """
        super().__init__(
            parent,
            titlebar_config=DialogTitleBarConfig(
                titlebar_color="#12141F",
                title_text_color="#E2E8F0",
                close_btn_hover_color="#FB7185",
                close_btn_pressed_color="#F43F5E",
                border_color="#2A3150",
                background_color="#0E101C",
            ),
        )
        self._initial_tip: int = max(0, initial_tip)
        self._change_amount: int = max(0, change_amount)
        self._result_value: int = self._initial_tip

        self.setWindowTitle("Input Tip / Bonus")
        self.setFixedWidth(430)

        self._init_ui()

    def _init_ui(self) -> None:
        """Menyusun seluruh komponen antarmuka pengguna pada area konten dialog."""
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(20, 18, 20, 18)
        content_layout.setSpacing(14)

        content_layout.addWidget(self._build_hero_banner())

        self._label_nominal = QLabel("Nominal Tip", self)
        self._label_nominal.setStyleSheet(
            """
            QLabel {
                color: #CBD5E1;
                font-size: 12px;
                font-weight: 700;
                background-color: transparent;
                letter-spacing: 0.4px;
            }
            """
        )
        content_layout.addWidget(self._label_nominal)

        self._amount_field = _AmountField(self)
        self._input_nominal = self._amount_field.input
        self._input_nominal.setValidator(QIntValidator(0, 100_000_000, self))
        self._input_nominal.setPlaceholderText("0")
        if self._initial_tip > 0:
            self._input_nominal.setText(str(self._initial_tip))
            self._input_nominal.selectAll()
        self._input_nominal.returnPressed.connect(self._handle_apply_clicked)
        content_layout.addWidget(self._amount_field)

        quick_label = QLabel("Pilihan Cepat", self)
        quick_label.setStyleSheet(
            """
            QLabel {
                color: #7C88AD;
                font-size: 10px;
                font-weight: 700;
                background-color: transparent;
                letter-spacing: 0.8px;
            }
            """
        )
        content_layout.addWidget(quick_label)

        quick_row = QHBoxLayout()
        quick_row.setContentsMargins(0, 0, 0, 0)
        quick_row.setSpacing(10)

        self._btn_5000 = QPushButton("5.000", self)
        self._btn_5000.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_5000.setIcon(build_svg_icon(_SVG_BOLT, "#22D3EE", 14))
        self._btn_5000.setIconSize(QSize(14, 14))
        self._btn_5000.setStyleSheet(_quick_button_style("#22D3EE"))
        self._btn_5000.clicked.connect(lambda: self._select_quick_amount(5000))
        quick_row.addWidget(self._btn_5000, 1)

        self._btn_10000 = QPushButton("10.000", self)
        self._btn_10000.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_10000.setIcon(build_svg_icon(_SVG_SPARKLE, "#A78BFA", 14))
        self._btn_10000.setIconSize(QSize(14, 14))
        self._btn_10000.setStyleSheet(_quick_button_style("#A78BFA"))
        self._btn_10000.clicked.connect(lambda: self._select_quick_amount(10000))
        quick_row.addWidget(self._btn_10000, 1)

        content_layout.addLayout(quick_row)

        change_label = "Ambil Kembalian"
        if self._change_amount > 0:
            change_label = (
                f"Ambil Kembalian  ·  Rp {_format_rupiah(self._change_amount)}"
            )

        self._btn_ambil_kembalian = QPushButton(change_label, self)
        self._btn_ambil_kembalian.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_ambil_kembalian.setIcon(
            build_svg_icon(_SVG_WALLET, "#34D399", 15)
        )
        self._btn_ambil_kembalian.setIconSize(QSize(15, 15))
        self._btn_ambil_kembalian.setStyleSheet(_quick_button_style("#34D399"))
        self._btn_ambil_kembalian.setEnabled(self._change_amount > 0)
        self._btn_ambil_kembalian.clicked.connect(
            lambda: self._select_quick_amount(self._change_amount)
        )
        content_layout.addWidget(self._btn_ambil_kembalian)

        content_layout.addSpacing(4)

        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(8)

        self._btn_reset = QPushButton("Reset", self)
        self._btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_reset.setIcon(build_svg_icon(_SVG_RESET, "#FB7185", 13))
        self._btn_reset.setIconSize(QSize(13, 13))
        self._btn_reset.setMinimumHeight(38)
        self._btn_reset.setStyleSheet(
            """
            QPushButton {
                background-color: transparent;
                color: #CBD5E1;
                border: 1px solid #343B5A;
                border-radius: 10px;
                padding: 8px 14px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: rgba(251, 113, 133, 0.12);
                color: #FB7185;
                border-color: #FB7185;
            }
            QPushButton:pressed {
                background-color: rgba(251, 113, 133, 0.06);
            }
            """
        )
        self._btn_reset.clicked.connect(self._handle_reset_clicked)
        bottom_layout.addWidget(self._btn_reset)

        bottom_layout.addStretch(1)

        self._btn_batal = QPushButton("Batal", self)
        self._btn_batal.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_batal.setIcon(build_svg_icon(_SVG_CLOSE, "#94A3B8", 12))
        self._btn_batal.setIconSize(QSize(12, 12))
        self._btn_batal.setMinimumHeight(38)
        self._btn_batal.setStyleSheet(
            """
            QPushButton {
                background-color: #1B2136;
                color: #E2E8F0;
                border: 1px solid #343B5A;
                border-radius: 10px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #27304D;
                border-color: #4C5A85;
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: #151A2B;
            }
            """
        )
        self._btn_batal.clicked.connect(self.reject)
        bottom_layout.addWidget(self._btn_batal)

        self._btn_terapkan = QPushButton("Terapkan", self)
        self._btn_terapkan.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_terapkan.setIcon(build_svg_icon(_SVG_CHECK, "#04231B", 14))
        self._btn_terapkan.setIconSize(QSize(14, 14))
        self._btn_terapkan.setMinimumHeight(38)
        self._btn_terapkan.setStyleSheet(
            """
            QPushButton {
                background-color: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #22D3EE, stop: 0.55 #34D399, stop: 1 #A3E635
                );
                color: #04231B;
                border: none;
                border-radius: 10px;
                padding: 8px 20px;
                font-size: 12px;
                font-weight: 800;
            }
            QPushButton:hover {
                background-color: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #67E8F9, stop: 0.55 #4ADE80, stop: 1 #BEF264
                );
            }
            QPushButton:pressed {
                background-color: #2BBF9A;
            }
            """
        )
        self._btn_terapkan.clicked.connect(self._handle_apply_clicked)
        bottom_layout.addWidget(self._btn_terapkan)

        content_layout.addLayout(bottom_layout)

        self.setLayout(content_layout)

    def _build_hero_banner(self) -> _HeroBanner:
        """Menyusun panel header berisi badge, judul, dan informasi kembalian.

        Returns:
            Panel header yang siap ditambahkan ke layout konten dialog.
        """
        hero = _HeroBanner(self)
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(16, 14, 16, 14)
        hero_layout.setSpacing(12)

        badge = QLabel(hero)
        badge.setFixedSize(48, 48)
        badge.setStyleSheet("background: transparent;")
        badge.setPixmap(render_svg_pixmap(_SVG_TIP_BADGE, size=48, dpr=2.0))
        hero_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)

        title_label = QLabel("Tip / Bonus Kasir", hero)
        title_label.setStyleSheet(
            """
            QLabel {
                color: #F8FAFC;
                font-size: 17px;
                font-weight: 700;
                background-color: transparent;
            }
            """
        )
        text_layout.addWidget(title_label)

        subtitle_label = QLabel(
            "Tambahkan apresiasi ekstra atau alihkan kembalian menjadi tip.",
            hero,
        )
        subtitle_label.setWordWrap(True)
        subtitle_label.setStyleSheet(
            """
            QLabel {
                color: #A5B4FC;
                font-size: 11px;
                background-color: transparent;
            }
            """
        )
        text_layout.addWidget(subtitle_label)

        info_row = QHBoxLayout()
        info_row.setContentsMargins(0, 0, 0, 0)
        info_row.setSpacing(0)

        if self._change_amount > 0:
            info_text = (
                f"Kembalian Rp {_format_rupiah(self._change_amount)} siap dialihkan"
            )
            info_accent = "#34D399"
        else:
            info_text = "Belum ada kembalian yang bisa dialihkan"
            info_accent = "#94A3B8"

        info_label = QLabel(info_text, hero)
        info_label.setStyleSheet(
            f"""
            QLabel {{
                color: {info_accent};
                background-color: {_tint(info_accent, 0.10)};
                border: 1px solid {_tint(info_accent, 0.30)};
                border-radius: 8px;
                padding: 3px 9px;
                font-size: 10px;
                font-weight: 600;
            }}
            """
        )
        info_row.addWidget(info_label, 0)
        info_row.addStretch(1)
        text_layout.addLayout(info_row)

        hero_layout.addLayout(text_layout, 1)
        return hero

    def _select_quick_amount(self, amount: int) -> None:
        """Menetapkan nominal tip dari tombol opsi cepat dan langsung menyetujui dialog.

        Args:
            amount: Nilai tip nominal dari tombol cepat yang ditekan.
        """
        self._result_value = max(0, amount)
        self.accept()

    def _handle_reset_clicked(self) -> None:
        """Mengosongkan input nominal tip dan mengembalikan fokus kursor ke kolom teks."""
        self._input_nominal.clear()
        self._input_nominal.setFocus()

    def _handle_apply_clicked(self) -> None:
        """Membaca teks nominal input, menyimpannya ke hasil akhir, lalu menyetujui dialog."""
        raw_text = self._input_nominal.text().strip()
        parsed_val = int(raw_text) if raw_text else 0
        self._result_value = max(0, parsed_val)
        self.accept()

    def get_value(self) -> int:
        """Mengembalikan nilai nominal tip yang disepakati pengguna.

        Returns:
            Besaran nilai nominal tip dalam rupiah.
        """
        return self._result_value

    @classmethod
    def get_tip(
        cls,
        parent: QWidget | None = None,
        initial_tip: int = 0,
        change_amount: int = 0,
        title: str = "Input Tip / Bonus",
    ) -> tuple[int, bool]:
        """Membuka dialog tip secara modal dan mengembalikan nilai nominal beserta status dialog.

        Args:
            parent: Widget induk pemilik dialog.
            initial_tip: Nominal tip awal yang ada pada transaksi saat ini.
            change_amount: Nilai kembalian aktif saat ini dari input pembayaran.
            title: Teks judul jendela dialog kustom.

        Returns:
            Tuple yang memuat nominal tip terpilih dan boolean True jika disetujui, False jika dibatalkan.
        """
        dialog = cls(
            parent=parent,
            initial_tip=initial_tip,
            change_amount=change_amount,
        )
        if title:
            dialog.setWindowTitle(title)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        if accepted:
            return dialog.get_value(), True
        return initial_tip, False
