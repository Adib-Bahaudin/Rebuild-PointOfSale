"""Modul dialog input diskon atau bonus kasir kustom berbasis CustomDialog."""

from PySide6.QtCore import (
    QEvent,
    QObject,
    QPointF,
    QRectF,
    QRegularExpression,
    QSize,
    Qt,
)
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
    QRegularExpressionValidator,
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

_SVG_BADGE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
    '<defs><linearGradient id="bonus_badge" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#22D3EE"/>'
    '<stop offset="0.5" stop-color="#A78BFA"/>'
    '<stop offset="1" stop-color="#F472B6"/>'
    "</linearGradient></defs>"
    '<rect x="1" y="1" width="46" height="46" rx="14" '
    'fill="url(#bonus_badge)"/>'
    '<g fill="none" stroke="#0B1020" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="18" cy="18" r="3.8"/>'
    '<circle cx="30" cy="30" r="3.8"/>'
    '<path d="M30.5 17.5 17.5 30.5"/>'
    "</g>"
    '<path d="M35.5 9.5l1 2.7 2.7 1-2.7 1-1 2.7-1-2.7-2.7-1 '
    '2.7-1Z" fill="#0B1020"/>'
    "</svg>"
)

_SVG_MONEY = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/>'
    '<circle cx="12" cy="12" r="3"/>'
    '<path d="M6 9.5h.01M18 14.5h.01"/>'
    "</svg>"
)

_SVG_PERCENT = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round">'
    '<path d="M19 5 5 19"/>'
    '<circle cx="7.5" cy="7.5" r="2.5"/>'
    '<circle cx="16.5" cy="16.5" r="2.5"/>'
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
        value: Nominal yang akan diformat menjadi teks.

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


def _chip_style(accent: str) -> str:
    """Menyusun stylesheet tombol pilihan cepat dengan aksen neon.

    Args:
        accent: Kode warna aksen untuk border dan status hover.

    Returns:
        String stylesheet siap pakai untuk tombol pilihan cepat.
    """
    return f"""
        QPushButton {{
            background-color: {_tint(accent, 0.08)};
            color: #E2E8F0;
            border: 1px solid {_tint(accent, 0.34)};
            border-radius: 9px;
            padding: 7px 10px;
            font-size: 11px;
            font-weight: 700;
        }}
        QPushButton:hover {{
            background-color: {_tint(accent, 0.18)};
            border-color: {accent};
            color: #FFFFFF;
        }}
        QPushButton:pressed {{
            background-color: {_tint(accent, 0.10)};
            border-color: {accent};
        }}
    """


class _HeroBanner(QFrame):
    """Panel header bergradasi dengan pendar neon lembut."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Menginisialisasi panel header dialog bonus.

        Args:
            parent: Widget induk pemilik panel header.
        """
        super().__init__(parent)
        self.setMinimumHeight(98)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar bergradasi, pendar sudut, dan garis tepi neon.

        Args:
            event: Event penggambaran ulang dari Qt.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)

        background = QLinearGradient(rect.topLeft(), rect.bottomRight())
        background.setColorAt(0.0, QColor("#121A2E"))
        background.setColorAt(0.55, QColor("#221443"))
        background.setColorAt(1.0, QColor("#10303A"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(background))
        painter.drawRoundedRect(rect, 16.0, 16.0)

        glows = (
            (QPointF(rect.left() + 18.0, rect.top() + 8.0), QColor("#22D3EE"), 95),
            (
                QPointF(rect.right() - 8.0, rect.bottom() + 8.0),
                QColor("#F472B6"),
                78,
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
        border.setColorAt(0.5, QColor("#6B5F92"))
        border.setColorAt(1.0, QColor("#F472B6"))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(border), 1.4))
        painter.drawRoundedRect(rect, 16.0, 16.0)
        painter.end()


class _DiscountField(QFrame):
    """Kartu kolom diskon dengan bingkai neon yang menyala saat fokus.

    Attributes:
        input: Kolom teks yang dipakai dialog untuk membaca nilai diskon.
    """

    def __init__(
        self,
        title: str,
        icon_svg: str,
        accent: str,
        parent: QWidget | None = None,
        *,
        prefix: str = "",
        suffix: str = "",
    ) -> None:
        """Menginisialisasi kartu kolom diskon beserta ikon dan satuannya.

        Args:
            title: Judul kolom diskon yang ditampilkan pada bagian atas kartu.
            icon_svg: Markup SVG ikon yang mewakili jenis diskon.
            accent: Kode warna aksen untuk pendar dan border kartu.
            parent: Widget induk pemilik kartu kolom.
            prefix: Teks satuan di sisi kiri kolom, misalnya "Rp".
            suffix: Teks satuan di sisi kanan kolom, misalnya "%".
        """
        super().__init__(parent)
        self._accent: str = accent
        self._focused: bool = False
        self.setMinimumHeight(98)

        self.input = QLineEdit(self)
        self.input.setFrame(False)
        self.input.setMinimumHeight(34)
        self.input.setStyleSheet(
            f"""
            QLineEdit {{
                background-color: transparent;
                border: none;
                color: #F8FAFC;
                font-size: 24px;
                font-weight: 700;
                selection-background-color: {accent};
                selection-color: #0B1020;
                padding: 0px;
            }}
            QLineEdit:disabled {{
                color: #4C5674;
            }}
            """
        )
        palette = self.input.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#4B5575"))
        self.input.setPalette(palette)
        self.input.installEventFilter(self)

        icon_label = QLabel(self)
        icon_label.setFixedSize(16, 16)
        icon_label.setStyleSheet("background: transparent;")
        icon_label.setPixmap(render_svg_pixmap(icon_svg, size=16, dpr=2.0))

        self._title_label = QLabel(title, self)
        self._title_label.setStyleSheet(
            """
            QLabel {
                color: #CBD5E1;
                font-size: 11px;
                font-weight: 700;
                background-color: transparent;
                letter-spacing: 0.3px;
            }
            """
        )

        self._unit_label = QLabel(prefix or suffix, self)
        self._unit_label.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(7)
        header_row.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        header_row.addWidget(self._title_label, 1)

        body_row = QHBoxLayout()
        body_row.setContentsMargins(0, 0, 0, 0)
        body_row.setSpacing(6)
        if prefix:
            body_row.addWidget(self._unit_label, 0, Qt.AlignmentFlag.AlignVCenter)
        body_row.addWidget(self.input, 1)
        if suffix:
            body_row.addWidget(self._unit_label, 0, Qt.AlignmentFlag.AlignVCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(6)
        layout.addLayout(header_row)
        layout.addLayout(body_row)

        self._sync_appearance()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Memperbarui pendar bingkai saat kolom memperoleh fokus atau berubah status.

        Args:
            watched: Objek yang sedang diamati oleh filter event.
            event: Event Qt yang dikirimkan kepada objek tersebut.

        Returns:
            Boolean hasil pemrosesan event filter induk.
        """
        if watched is self.input:
            event_type = event.type()
            if event_type in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
                self._focused = event_type == QEvent.Type.FocusIn
                self.update()
            elif event_type == QEvent.Type.EnabledChange:
                self._sync_appearance()
        return super().eventFilter(watched, event)

    def _sync_appearance(self) -> None:
        """Menyelaraskan warna teks kartu dengan status aktif kolom masukan."""
        enabled = self.input.isEnabled()
        unit_color = self._accent if enabled else "#4C5674"
        title_color = "#CBD5E1" if enabled else "#5A6485"
        self._unit_label.setStyleSheet(
            f"""
            QLabel {{
                color: {unit_color};
                font-size: 15px;
                font-weight: 700;
                background-color: transparent;
                padding-bottom: 2px;
            }}
            """
        )
        self._title_label.setStyleSheet(
            f"""
            QLabel {{
                color: {title_color};
                font-size: 11px;
                font-weight: 700;
                background-color: transparent;
                letter-spacing: 0.3px;
            }}
            """
        )
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar gelap, pendar fokus, dan garis tepi kartu kolom.

        Args:
            event: Event penggambaran ulang dari Qt.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        enabled = self.input.isEnabled()

        background = QLinearGradient(rect.topLeft(), rect.bottomRight())
        if enabled:
            background.setColorAt(0.0, QColor("#0B0E1A"))
            background.setColorAt(1.0, QColor("#151B30"))
        else:
            background.setColorAt(0.0, QColor("#0A0C14"))
            background.setColorAt(1.0, QColor("#11141F"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(background))
        painter.drawRoundedRect(rect, 14.0, 14.0)

        if enabled:
            glow = QRadialGradient(
                QPointF(rect.right() - 12.0, rect.bottom() - 6.0),
                rect.width() * 0.75,
            )
            inner = QColor(self._accent)
            inner.setAlpha(34)
            outer = QColor(self._accent)
            outer.setAlpha(0)
            glow.setColorAt(0.0, inner)
            glow.setColorAt(1.0, outer)
            painter.setBrush(QBrush(glow))
            painter.drawRoundedRect(rect, 14.0, 14.0)

        if self._focused and enabled:
            focus_glow = QRadialGradient(
                QPointF(rect.left() + rect.width() * 0.2, rect.center().y()),
                rect.width() * 0.8,
            )
            focus_inner = QColor(self._accent)
            focus_inner.setAlpha(46)
            focus_outer = QColor(self._accent)
            focus_outer.setAlpha(0)
            focus_glow.setColorAt(0.0, focus_inner)
            focus_glow.setColorAt(1.0, focus_outer)
            painter.setBrush(QBrush(focus_glow))
            painter.drawRoundedRect(rect, 14.0, 14.0)

            border = QLinearGradient(rect.topLeft(), rect.topRight())
            border.setColorAt(0.0, QColor(self._accent))
            border.setColorAt(1.0, QColor("#F472B6"))
            painter.setPen(QPen(QBrush(border), 2.0))
        elif enabled:
            border_color = QColor(self._accent)
            border_color.setAlphaF(0.32)
            painter.setPen(QPen(border_color, 1.4))
        else:
            painter.setPen(QPen(QColor("#232842"), 1.2))

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect, 14.0, 14.0)
        painter.end()


class DialogBonus(CustomDialog):
    """Dialog modal penentu diskon transaksi nominal atau persentase."""

    def __init__(
        self,
        parent: QWidget | None = None,
        initial_nominal: int = 0,
        initial_percent: float = 0.0,
    ) -> None:
        """Menginisialisasi dialog bonus dengan opsi diskon nominal atau persentase.

        Args:
            parent: Widget induk pemilik jendela dialog.
            initial_nominal: Nilai nominal diskon awal dalam rupiah.
            initial_percent: Nilai persentase diskon awal antara 0 hingga 100.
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
        self._initial_nominal: int = max(0, initial_nominal)
        self._initial_percent: float = max(0.0, min(100.0, initial_percent))

        self._discount_type: str = "none"
        self._result_value: float = 0.0

        if self._initial_nominal > 0:
            self._discount_type = "nominal"
            self._result_value = float(self._initial_nominal)
        elif self._initial_percent > 0.0:
            self._discount_type = "percent"
            self._result_value = self._initial_percent

        self.setWindowTitle("Input Diskon / Bonus")
        self.setFixedWidth(470)

        self._init_ui()

    def _init_ui(self) -> None:
        """Menyusun seluruh komponen antarmuka pengguna pada area konten dialog."""
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(20, 18, 20, 18)
        content_layout.setSpacing(14)

        content_layout.addWidget(self._build_hero_banner())

        self._field_nominal = _DiscountField(
            "Diskon Nominal",
            _SVG_MONEY,
            "#22D3EE",
            self,
            prefix="Rp",
        )
        self._input_nominal = self._field_nominal.input
        self._input_nominal.setValidator(QIntValidator(0, 1_000_000_000, self))
        self._input_nominal.setPlaceholderText("0")
        self._input_nominal.textChanged.connect(self._handle_nominal_changed)
        self._input_nominal.returnPressed.connect(self._handle_apply_clicked)

        self._field_percent = _DiscountField(
            "Diskon Persen",
            _SVG_PERCENT,
            "#A78BFA",
            self,
            suffix="%",
        )
        self._input_percent = self._field_percent.input
        percent_regex = QRegularExpression(
            r"^([0-9]{1,2}(\.[0-9]{0,2})?|100(\.0{0,2})?)$"
        )
        self._input_percent.setValidator(
            QRegularExpressionValidator(percent_regex, self)
        )
        self._input_percent.setPlaceholderText("0.00")
        self._input_percent.textChanged.connect(self._handle_percent_changed)
        self._input_percent.returnPressed.connect(self._handle_apply_clicked)

        fields_row = QHBoxLayout()
        fields_row.setContentsMargins(0, 0, 0, 0)
        fields_row.setSpacing(12)
        fields_row.addWidget(self._field_nominal, 1)
        fields_row.addWidget(self._field_percent, 1)
        content_layout.addLayout(fields_row)

        hint_label = QLabel(
            "Isi salah satu kolom, kolom lainnya otomatis dinonaktifkan.",
            self,
        )
        hint_label.setWordWrap(True)
        hint_label.setStyleSheet(
            """
            QLabel {
                color: #7C88AD;
                font-size: 10px;
                background-color: transparent;
            }
            """
        )
        content_layout.addWidget(hint_label)

        if self._initial_nominal > 0:
            self._input_nominal.setText(str(self._initial_nominal))
            self._input_nominal.selectAll()
            self._input_percent.setEnabled(False)
        elif self._initial_percent > 0.0:
            formatted_percent = f"{self._initial_percent:.2f}".rstrip("0").rstrip(".")
            self._input_percent.setText(formatted_percent)
            self._input_percent.selectAll()
            self._input_nominal.setEnabled(False)

        quick_label = QLabel("PILIHAN CEPAT", self)
        quick_label.setStyleSheet(
            """
            QLabel {
                color: #7C88AD;
                font-size: 9px;
                font-weight: 700;
                background-color: transparent;
                letter-spacing: 1px;
            }
            """
        )
        content_layout.addWidget(quick_label)

        quick_row = QHBoxLayout()
        quick_row.setContentsMargins(0, 0, 0, 0)
        quick_row.setSpacing(8)
        quick_row.addWidget(
            self._build_quick_chip("Rp 5.000", _SVG_MONEY, "#22D3EE", 5000, True),
            1,
        )
        quick_row.addWidget(
            self._build_quick_chip("Rp 10.000", _SVG_MONEY, "#34D399", 10000, True),
            1,
        )
        quick_row.addWidget(
            self._build_quick_chip("10%", _SVG_PERCENT, "#A78BFA", 10, False),
            1,
        )
        quick_row.addWidget(
            self._build_quick_chip("20%", _SVG_PERCENT, "#F472B6", 20, False),
            1,
        )
        content_layout.addLayout(quick_row)

        content_layout.addSpacing(2)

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
        self._update_mode_chip()

    def _build_hero_banner(self) -> _HeroBanner:
        """Menyusun panel header berisi badge, judul, dan status diskon.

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
        badge.setPixmap(render_svg_pixmap(_SVG_BADGE, size=48, dpr=2.0))
        hero_layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignVCenter)

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)

        title_label = QLabel("Diskon / Bonus", hero)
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
            "Atur potongan harga transaksi lewat nominal rupiah atau persen.",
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

        self._mode_chip = QLabel("Belum ada diskon dipilih", hero)
        info_row.addWidget(self._mode_chip, 0)
        info_row.addStretch(1)
        text_layout.addLayout(info_row)

        hero_layout.addLayout(text_layout, 1)
        return hero

    def _build_quick_chip(
        self,
        text: str,
        icon_svg: str,
        accent: str,
        amount: int,
        nominal: bool,
    ) -> QPushButton:
        """Membuat tombol pilihan cepat untuk mengisi kolom diskon terkait.

        Args:
            text: Label teks yang ditampilkan pada tombol pilihan cepat.
            icon_svg: Markup SVG ikon yang ditampilkan di sisi kiri tombol.
            accent: Kode warna aksen tombol.
            amount: Nilai yang akan diisikan ke kolom diskon.
            nominal: Penanda True untuk diskon nominal dan False untuk persen.

        Returns:
            Tombol pilihan cepat yang siap ditambahkan ke layout.
        """
        button = QPushButton(text, self)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setMinimumHeight(32)
        button.setIcon(build_svg_icon(icon_svg, accent, 13))
        button.setIconSize(QSize(13, 13))
        button.setStyleSheet(_chip_style(accent))
        if nominal:
            button.clicked.connect(lambda: self._apply_quick_nominal(amount))
        else:
            button.clicked.connect(lambda: self._apply_quick_percent(amount))
        return button

    def _update_mode_chip(self) -> None:
        """Memperbarui label status pada header sesuai isi kolom diskon aktif."""
        nominal_text = self._input_nominal.text().strip()
        percent_text = self._input_percent.text().strip()

        if nominal_text:
            try:
                amount = max(0, int(nominal_text))
            except ValueError:
                amount = 0
            chip_text = f"Nominal · Rp {_format_rupiah(amount)}"
            accent = "#34D399"
        elif percent_text:
            chip_text = f"Persentase · {percent_text}%"
            accent = "#A78BFA"
        else:
            chip_text = "Belum ada diskon dipilih"
            accent = "#94A3B8"

        self._mode_chip.setText(chip_text)
        self._mode_chip.setStyleSheet(
            f"""
            QLabel {{
                color: {accent};
                background-color: {_tint(accent, 0.12)};
                border: 1px solid {_tint(accent, 0.34)};
                border-radius: 8px;
                padding: 3px 9px;
                font-size: 10px;
                font-weight: 700;
            }}
            """
        )

    def _apply_quick_nominal(self, value: int) -> None:
        """Mengisi kolom nominal dari tombol pilihan cepat dan memfokuskannya.

        Args:
            value: Nominal diskon yang akan diisikan ke kolom.
        """
        self._input_percent.blockSignals(True)
        self._input_percent.clear()
        self._input_percent.blockSignals(False)
        self._input_nominal.setEnabled(True)
        self._input_percent.setEnabled(True)
        self._input_nominal.setText(str(max(0, value)))
        self._input_nominal.setFocus()
        self._input_nominal.selectAll()

    def _apply_quick_percent(self, value: int) -> None:
        """Mengisi kolom persen dari tombol pilihan cepat dan memfokuskannya.

        Args:
            value: Persentase diskon yang akan diisikan ke kolom.
        """
        self._input_nominal.blockSignals(True)
        self._input_nominal.clear()
        self._input_nominal.blockSignals(False)
        self._input_nominal.setEnabled(True)
        self._input_percent.setEnabled(True)
        self._input_percent.setText(str(max(0, value)))
        self._input_percent.setFocus()
        self._input_percent.selectAll()

    def _handle_nominal_changed(self, text: str) -> None:
        """Mengatur status aktif kolom persentase berdasarkan isi kolom nominal.

        Args:
            text: Teks yang sedang dimasukkan pada kolom diskon nominal.
        """
        has_content = bool(text.strip())
        self._input_percent.setEnabled(not has_content)
        self._update_mode_chip()

    def _handle_percent_changed(self, text: str) -> None:
        """Mengatur status aktif kolom nominal berdasarkan isi kolom persentase.

        Args:
            text: Teks yang sedang dimasukkan pada kolom diskon persen.
        """
        has_content = bool(text.strip())
        self._input_nominal.setEnabled(not has_content)
        self._update_mode_chip()

    def _handle_reset_clicked(self) -> None:
        """Mengosongkan kedua kolom diskon dan mengaktifkan seluruh kolom."""
        self._input_nominal.blockSignals(True)
        self._input_percent.blockSignals(True)
        self._input_nominal.clear()
        self._input_percent.clear()
        self._input_nominal.blockSignals(False)
        self._input_percent.blockSignals(False)

        self._input_nominal.setEnabled(True)
        self._input_percent.setEnabled(True)
        self._input_nominal.setFocus()
        self._update_mode_chip()

    def _handle_apply_clicked(self) -> None:
        """Membaca diskon aktif, menyimpannya, lalu menyetujui dialog."""
        nominal_text = self._input_nominal.text().strip()
        percent_text = self._input_percent.text().strip()

        if nominal_text:
            try:
                self._discount_type = "nominal"
                self._result_value = float(max(0, int(nominal_text)))
            except ValueError:
                self._discount_type = "none"
                self._result_value = 0.0
        elif percent_text:
            try:
                parsed_percent = float(percent_text)
                self._discount_type = "percent"
                self._result_value = max(0.0, min(100.0, parsed_percent))
            except ValueError:
                self._discount_type = "none"
                self._result_value = 0.0
        else:
            self._discount_type = "none"
            self._result_value = 0.0

        self.accept()

    def get_discount_type(self) -> str:
        """Mengembalikan jenis diskon yang dipilih kasir.

        Returns:
            String penanda jenis diskon: 'nominal', 'percent', atau 'none'.
        """
        return self._discount_type

    def get_value(self) -> float:
        """Mengembalikan nilai diskon dalam bentuk angka desimal.

        Returns:
            Besaran nilai nominal dalam rupiah atau persentase antara 0 hingga 100.
        """
        return self._result_value

    @classmethod
    def get_bonus(
        cls,
        parent: QWidget | None = None,
        initial_nominal: int = 0,
        initial_percent: float = 0.0,
        title: str = "Input Diskon / Bonus",
    ) -> tuple[str, float, bool]:
        """Membuka dialog bonus secara modal dan mengembalikan hasilnya.

        Args:
            parent: Widget induk pemilik dialog.
            initial_nominal: Nilai nominal diskon awal dalam rupiah.
            initial_percent: Nilai persentase diskon awal antara 0 hingga 100.
            title: Teks judul jendela dialog kustom.

        Returns:
            Tuple berisi jenis diskon ('nominal', 'percent', atau 'none'),
            nilai diskon, dan status boolean True jika disetujui.
        """
        dialog = cls(
            parent=parent,
            initial_nominal=initial_nominal,
            initial_percent=initial_percent,
        )
        if title:
            dialog.setWindowTitle(title)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        if accepted:
            return dialog.get_discount_type(), dialog.get_value(), True

        fallback_type = (
            "nominal"
            if initial_nominal > 0
            else ("percent" if initial_percent > 0.0 else "none")
        )
        fallback_value = (
            float(initial_nominal) if initial_nominal > 0 else initial_percent
        )
        return fallback_type, fallback_value, False
