"""Modul dialog input kustom berbasis QDialog dengan title bar frameless."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from PySide6.QtCore import QByteArray, QPointF, QRectF, QSize, Qt, QTemporaryDir
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
    QRadialGradient,
    QShowEvent,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from config import get_asset_path
from ui.customwindowtitlebar import ButtonIconPaths, TitleBarButton

_DEFAULT_BORDER_COLOR = "#313244"
_CARD_RADIUS = 14

# Pasangan warna gradasi per jenis input: (awal, akhir).
_ACCENTS: dict[str, tuple[str, str]] = {
    "text": ("#22D3EE", "#6C8CFF"),
    "multiline": ("#8B93FF", "#D47CFF"),
    "int": ("#2EE88A", "#22D3EE"),
    "double": ("#FFD23F", "#FF8A4C"),
    "item": ("#FF6EC7", "#A98BFF"),
    "password": ("#FF6B8B", "#FFB03A"),
}

# Isi ikon badge (kanvas 24x24, digambar dengan garis).
_BADGE_GLYPHS: dict[str, str] = {
    "text": '<path d="M5 7V5h10v2M10 5v14M8 19h4M18 9v10M16.5 9h3M16.5 19h3"/>',
    "multiline": '<path d="M4 6h16M4 10.5h16M4 15h16M4 19.5h9"/>',
    "int": '<path d="M9.5 4L7.5 20M16.5 4l-2 16M5 9h15M4 15h15"/>',
    "double": (
        '<ellipse cx="6.5" cy="12" rx="3.2" ry="5.5"/>'
        '<ellipse cx="17.5" cy="12" rx="3.2" ry="5.5"/>'
        '<path d="M12 17.4v.2"/>'
    ),
    "item": '<path d="M9 6h11M9 12h11M9 18h11M4 6h.5M4 12h.5M4 18h.5"/>',
    "password": (
        '<rect x="5" y="10.5" width="14" height="10" rx="2.5"/>'
        '<path d="M8 10.5V8a4 4 0 0 1 8 0v2.5M12 14.5v2.5"/>'
    ),
}

_LINE_GLYPHS: dict[str, str] = {
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "minus": '<path d="M5 12h14"/>',
    "chevron": '<path d="M6 9l6 6 6-6"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
}


def _line_svg(name: str, color: str, width: float = 2.6) -> str:
    """Menyusun SVG ikon garis dengan warna tertentu."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
        f'stroke-linejoin="round">{_LINE_GLYPHS[name]}</svg>'
    )


def _badge_svg(mode: str) -> str:
    """Menyusun SVG badge bergradasi sesuai jenis input."""
    start, end = _ACCENTS[mode]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{start}"/>'
        f'<stop offset="1" stop-color="{end}"/>'
        "</linearGradient></defs>"
        '<rect x="1" y="1" width="46" height="46" rx="14" fill="url(#g)"/>'
        '<g transform="translate(12 12)" fill="none" stroke="#11111B" '
        'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        f"{_BADGE_GLYPHS[mode]}</g></svg>"
    )


def _svg_pixmap(svg: str, size: int, ratio: float = 3.0) -> QPixmap:
    """Merender string SVG menjadi pixmap tajam (aman untuk layar HiDPI)."""
    pixmap = QPixmap(round(size * ratio), round(size * ratio))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


_qss_icon_dir: QTemporaryDir | None = None


def _qss_icon(name: str, color: str) -> str:
    """
    Menulis ikon SVG ke folder sementara dan mengembalikan path-nya.
    Diperlukan karena properti `image` pada stylesheet Qt hanya menerima file.
    """
    global _qss_icon_dir
    if _qss_icon_dir is None:
        _qss_icon_dir = QTemporaryDir()
    file_path = _qss_icon_dir.filePath(f"{name}_{color.lstrip('#')}.svg")
    try:
        with open(file_path, "w", encoding="utf-8") as handle:
            handle.write(_line_svg(name, color))
    except OSError:
        return ""
    return file_path.replace("\\", "/")


class _NeonCard(QFrame):
    """Latar dialog: sudut membulat, pendar warna, dan garis tepi bergradasi."""

    def __init__(self, parent: QWidget, border_color: str | None) -> None:
        """Menginisialisasi kartu; border_color None berarti memakai gradasi."""
        super().__init__(parent)
        self._border_color = border_color
        self._accent = _ACCENTS["text"]
        self.header_height = 44

    def set_accent(self, accent: tuple[str, str]) -> None:
        """Mengganti warna gradasi kartu."""
        self._accent = accent
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Menggambar latar, pendar, garis header, dan tepi kartu."""
        start, end = (QColor(c) for c in self._accent)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#181825"))
        painter.drawRoundedRect(rect, _CARD_RADIUS, _CARD_RADIUS)

        # Pendar lembut di pojok kiri atas dan kanan bawah.
        for center, color, alpha in (
            (rect.topLeft(), start, 70),
            (rect.bottomRight(), end, 45),
        ):
            glow = QRadialGradient(center, rect.width() * 0.6)
            inner, outer = QColor(color), QColor(color)
            inner.setAlpha(alpha)
            outer.setAlpha(0)
            glow.setColorAt(0.0, inner)
            glow.setColorAt(1.0, outer)
            painter.setBrush(QBrush(glow))
            painter.drawRoundedRect(rect, _CARD_RADIUS, _CARD_RADIUS)

        # Garis pemisah header yang memudar ke kanan.
        y = self.header_height + 1.0
        line = QLinearGradient(QPointF(0, y), QPointF(rect.width(), y))
        faded = QColor(end)
        faded.setAlpha(0)
        line.setColorAt(0.0, start)
        line.setColorAt(0.6, end)
        line.setColorAt(1.0, faded)
        painter.fillRect(QRectF(1.5, y, rect.width() - 1.5, 2.0), QBrush(line))

        if self._border_color:
            border = QBrush(QColor(self._border_color))
        else:
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0.0, start)
            gradient.setColorAt(0.5, QColor(_DEFAULT_BORDER_COLOR))
            gradient.setColorAt(1.0, end)
            border = QBrush(gradient)
        painter.setPen(QPen(border, 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect, _CARD_RADIUS, _CARD_RADIUS)
        painter.end()


class _CustomTitleBar(QFrame):
    """Title bar kustom dengan dukungan drag, icon otomatis, dan tombol close kustom."""

    def __init__(
        self,
        dialog: QDialog,
        titlebar_color: str,
        title_text_color: str,
        close_btn_color: str,
        close_btn_text_color: str,
        close_btn_hover_color: str,
        close_btn_pressed_color: str,
        height: int = 44,
        close_symbol: str | None = None,
        close_icon_paths: ButtonIconPaths | None = None,
        bottom_border_color: str = "#313244",
    ) -> None:
        """Menginisialisasi title bar kustom untuk CustomInputDialog."""
        super().__init__(dialog)
        self._dialog = dialog
        self._drag_offset = None

        self.setObjectName("CustomTitleBar")
        self.setFixedHeight(height)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(9)

        self._icon_label = QLabel(self)
        self._icon_label.setObjectName("CustomTitleIcon")
        self._icon_label.setFixedSize(16, 16)
        self._icon_label.setScaledContents(True)
        self._icon_label.hide()

        self._title_label = QLabel(self)
        self._title_label.setObjectName("CustomTitleLabel")
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        button_height = min(30, height - 6)
        if close_icon_paths is not None:
            self._close_btn = TitleBarButton(
                icon_paths=close_icon_paths,
                parent=self,
                button_size=QSize(34, button_height),
                icon_size=QSize(14, 14),
                hover_bg_color=close_btn_hover_color,
                pressed_bg_color=close_btn_pressed_color,
            )
        else:
            self._close_btn = QPushButton(close_symbol or "", self)
            self._close_btn.setObjectName("CustomCloseButton")
            self._close_btn.setFixedSize(34, button_height)
            self._close_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if not close_symbol:
                color = QColor(close_btn_text_color).name()
                self._close_btn.setIcon(QIcon(_svg_pixmap(_line_svg("close", color), 14)))
                self._close_btn.setIconSize(QSize(14, 14))

        self._close_btn.clicked.connect(self._dialog.reject)

        layout.addWidget(self._icon_label)
        layout.addWidget(self._title_label, 1)
        layout.addWidget(self._close_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.setStyleSheet(
            f"""
            QFrame#CustomTitleBar {{
                background-color: {titlebar_color};
                border: none;
                border-top-left-radius: {_CARD_RADIUS - 2}px;
                border-top-right-radius: {_CARD_RADIUS - 2}px;
                border-bottom: 1px solid {bottom_border_color};
            }}
            QLabel#CustomTitleLabel {{
                color: {title_text_color};
                font-family: 'Segoe UI', sans-serif;
                font-weight: 700;
                font-size: 14px;
                background: transparent;
            }}
            QLabel#CustomTitleIcon {{
                background: transparent;
            }}
            QPushButton#CustomCloseButton {{
                background-color: {close_btn_color};
                color: {close_btn_text_color};
                border: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton#CustomCloseButton:hover {{
                background-color: {close_btn_hover_color};
                color: #FFFFFF;
            }}
            QPushButton#CustomCloseButton:pressed {{
                background-color: {close_btn_pressed_color};
                color: #FFFFFF;
            }}
            """
        )

    def set_title(self, title: str) -> None:
        """Menetapkan teks judul pada label title bar."""
        self._title_label.setText(title)

    def set_icon(self, icon: QIcon) -> None:
        """Menetapkan ikon aplikasi pada title bar."""
        if not icon.isNull():
            pixmap = icon.pixmap(16, 16)
            if not pixmap.isNull():
                self._icon_label.setPixmap(pixmap)
                self._icon_label.show()
                return
        self._icon_label.clear()
        self._icon_label.hide()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Memulai proses geser jendela saat tombol kiri mouse ditekan pada title bar."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = (
                event.globalPosition().toPoint() - self._dialog.frameGeometry().topLeft()
            )
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Memindahkan posisi dialog mengikuti pergerakan kursor saat digeser."""
        if self._drag_offset is not None and (
            event.buttons() & Qt.MouseButton.LeftButton
        ):
            self._dialog.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Mengakhiri proses geser jendela saat tombol mouse dilepas."""
        self._drag_offset = None
        super().mouseReleaseEvent(event)


class CustomInputDialog(QDialog):
    """
    Pengganti drop-in QInputDialog (PySide6) dengan title bar dan tombol close kustom.
    Signature pemanggilan dan return value sama persis dengan QInputDialog.
    """

    TITLEBAR_COLOR = "transparent"
    TITLE_TEXT_COLOR = "#E6E9FF"
    CLOSE_BTN_COLOR = "transparent"
    CLOSE_BTN_TEXT_COLOR = "#CDD6F4"
    CLOSE_BTN_HOVER_COLOR = "#E81123"
    CLOSE_BTN_PRESSED_COLOR = "#F1707A"
    BORDER_COLOR = _DEFAULT_BORDER_COLOR
    TITLEBAR_HEIGHT = 44
    CLOSE_ICON_NORMAL = "icons/close.svg"
    CLOSE_ICON_HOVER = "icons/close_hover.svg"
    CLOSE_SYMBOL = None

    def __init__(
        self,
        parent: QWidget | None = None,
        flags: Qt.WindowType | None = None,
        *,
        titlebar_color: str | None = None,
        title_text_color: str | None = None,
        close_btn_color: str | None = None,
        close_btn_text_color: str | None = None,
        close_btn_hover_color: str | None = None,
        close_btn_pressed_color: str | None = None,
        border_color: str | None = None,
        titlebar_height: int | None = None,
        close_symbol: str | None = None,
        close_icon_paths: ButtonIconPaths | None = None,
    ) -> None:
        """Menginisialisasi dialog input kustom beserta title bar dan QInputDialog internal."""
        base_flags = Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint
        if flags is not None:
            base_flags |= flags
        super().__init__(parent, base_flags)

        resolved_close_icon_paths = close_icon_paths
        if resolved_close_icon_paths is None and close_symbol is None:
            normal_path = get_asset_path(self.CLOSE_ICON_NORMAL)
            hover_path = get_asset_path(self.CLOSE_ICON_HOVER)
            if normal_path.exists() and hover_path.exists():
                resolved_close_icon_paths = ButtonIconPaths(
                    normal=normal_path,
                    hover=hover_path,
                )

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("CustomInputDialog")
        self.setStyleSheet("QDialog#CustomInputDialog { background: transparent; }")

        # Warna tepi buatan sendiri tetap dihormati; jika bawaan, pakai gradasi.
        custom_border_color = border_color
        if custom_border_color is None and self.BORDER_COLOR != _DEFAULT_BORDER_COLOR:
            custom_border_color = self.BORDER_COLOR

        self._container = _NeonCard(self, custom_border_color)
        self._container.setObjectName("CustomInputContainer")

        self._title_bar = _CustomTitleBar(
            dialog=self,
            titlebar_color=titlebar_color or self.TITLEBAR_COLOR,
            title_text_color=title_text_color or self.TITLE_TEXT_COLOR,
            close_btn_color=close_btn_color or self.CLOSE_BTN_COLOR,
            close_btn_text_color=close_btn_text_color or self.CLOSE_BTN_TEXT_COLOR,
            close_btn_hover_color=close_btn_hover_color or self.CLOSE_BTN_HOVER_COLOR,
            close_btn_pressed_color=(
                close_btn_pressed_color or self.CLOSE_BTN_PRESSED_COLOR
            ),
            height=titlebar_height or self.TITLEBAR_HEIGHT,
            close_symbol=close_symbol or self.CLOSE_SYMBOL,
            close_icon_paths=resolved_close_icon_paths,
            bottom_border_color="transparent",
        )

        self._input_dialog = QInputDialog(self._container)
        self._input_dialog.setWindowFlags(Qt.WindowType.Widget)
        self._input_dialog.accepted.connect(self.accept)
        self._input_dialog.rejected.connect(self.reject)

        self._container.header_height = titlebar_height or self.TITLEBAR_HEIGHT

        self._badge = QLabel(self._container)
        self._badge.setFixedSize(48, 48)
        self._badge.setStyleSheet("background: transparent;")

        self._apply_theme_style("text")

        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(18, 18, 18, 18)
        body_layout.setSpacing(16)
        body_layout.addWidget(self._badge, 0, Qt.AlignmentFlag.AlignTop)
        body_layout.addWidget(self._input_dialog, 1)

        container_layout = QVBoxLayout(self._container)
        container_layout.setContentsMargins(2, 2, 2, 2)
        container_layout.setSpacing(0)
        container_layout.addWidget(self._title_bar)
        container_layout.addLayout(body_layout)
        # Lebar minimum lewat strut agar label panjang tetap bisa melebarkan dialog.
        container_layout.addStrut(436)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(self._container)

        self._update_titlebar_icon()

    def _apply_theme_style(self, mode: str) -> None:
        """Menerapkan badge, warna aksen, dan stylesheet sesuai jenis input."""
        start, end = _ACCENTS[mode]
        accent = QColor(start)
        rgb = f"{accent.red()}, {accent.green()}, {accent.blue()}"
        gradient = (
            f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {start}, stop:1 {end})"
        )
        plus = _qss_icon("plus", start)
        minus = _qss_icon("minus", start)
        plus_off = _qss_icon("plus", "#585B70")
        minus_off = _qss_icon("minus", "#585B70")
        chevron = _qss_icon("chevron", start)

        self._container.set_accent((start, end))
        self._badge.setPixmap(_svg_pixmap(_badge_svg(mode), 48))

        self._input_dialog.setStyleSheet(
            f"""
            QInputDialog {{
                background: transparent;
                color: #CDD6F4;
                font-family: 'Segoe UI', sans-serif;
            }}
            QLabel {{
                color: #E6E9FF;
                font-size: 14px;
                font-weight: 600;
                background: transparent;
                padding: 2px 0px;
            }}
            QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox, QListView {{
                background-color: #11111B;
                border: 2px solid #35374D;
                border-radius: 10px;
                color: #F2F4FF;
                selection-background-color: {start};
                selection-color: #11111B;
            }}
            QLineEdit {{
                min-height: 26px;
                padding: 7px 12px;
                font-size: 15px;
                font-weight: 600;
            }}
            QPlainTextEdit {{
                padding: 6px 8px;
                font-size: 14px;
            }}
            QLineEdit:hover, QPlainTextEdit:hover, QSpinBox:hover,
            QDoubleSpinBox:hover, QComboBox:hover {{
                border-color: rgba({rgb}, 120);
            }}
            QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus,
            QDoubleSpinBox:focus, QComboBox:focus, QListView:focus {{
                border-color: {start};
                background-color: #14141F;
            }}

            /* Spinbox bergaya stepper: [ - ]  angka  [ + ] */
            QSpinBox, QDoubleSpinBox {{
                min-height: 44px;
                padding: 0px 46px;
                font-size: 20px;
                font-weight: 700;
                qproperty-alignment: AlignCenter;
            }}
            QAbstractSpinBox QLineEdit, QAbstractSpinBox QLineEdit:focus,
            QAbstractSpinBox QLineEdit:hover, QComboBox QLineEdit,
            QComboBox QLineEdit:focus, QComboBox QLineEdit:hover {{
                background: transparent;
                border: none;
                border-radius: 0px;
                padding: 0px;
                min-height: 0px;
                font-size: inherit;
            }}
            QSpinBox::up-button, QDoubleSpinBox::up-button,
            QSpinBox::down-button, QDoubleSpinBox::down-button {{
                subcontrol-origin: border;
                width: 38px;
                height: 38px;
                border: none;
                border-radius: 8px;
                background-color: rgba({rgb}, 32);
            }}
            QSpinBox::up-button, QDoubleSpinBox::up-button {{
                subcontrol-position: center right;
                right: 5px;
            }}
            QSpinBox::down-button, QDoubleSpinBox::down-button {{
                subcontrol-position: center left;
                left: 5px;
            }}
            QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
            QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
                background-color: rgba({rgb}, 70);
            }}
            QSpinBox::up-button:pressed, QDoubleSpinBox::up-button:pressed,
            QSpinBox::down-button:pressed, QDoubleSpinBox::down-button:pressed {{
                background-color: rgba({rgb}, 110);
            }}
            QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
                image: url("{plus}");
                width: 16px;
                height: 16px;
            }}
            QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
                image: url("{minus}");
                width: 16px;
                height: 16px;
            }}
            QSpinBox::up-arrow:disabled, QSpinBox::up-arrow:off,
            QDoubleSpinBox::up-arrow:disabled, QDoubleSpinBox::up-arrow:off {{
                image: url("{plus_off}");
            }}
            QSpinBox::down-arrow:disabled, QSpinBox::down-arrow:off,
            QDoubleSpinBox::down-arrow:disabled, QDoubleSpinBox::down-arrow:off {{
                image: url("{minus_off}");
            }}

            /* Dropdown */
            QComboBox {{
                combobox-popup: 0;
                min-height: 26px;
                padding: 7px 12px;
                font-size: 14px;
                font-weight: 600;
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 34px;
                border: none;
            }}
            QComboBox::down-arrow {{
                image: url("{chevron}");
                width: 16px;
                height: 16px;
            }}
            QComboBox QAbstractItemView, QListView {{
                background-color: #11111B;
                color: #CDD6F4;
                border: 2px solid rgba({rgb}, 140);
                outline: none;
                padding: 4px;
                font-size: 13px;
            }}
            QComboBox QAbstractItemView::item, QListView::item {{
                min-height: 30px;
                padding: 0px 8px;
                border-radius: 6px;
            }}
            QComboBox QAbstractItemView::item:hover, QListView::item:hover {{
                background-color: rgba({rgb}, 36);
            }}
            QComboBox QAbstractItemView::item:selected, QListView::item:selected {{
                background-color: rgba({rgb}, 70);
                color: #FFFFFF;
            }}

            QScrollBar:vertical {{
                background: transparent;
                width: 10px;
                margin: 2px;
            }}
            QScrollBar::handle:vertical {{
                background: #45475A;
                border-radius: 3px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {start};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}

            /* Tombol */
            QDialogButtonBox {{
                background: transparent;
            }}
            QDialogButtonBox QPushButton {{
                background-color: #2A2B3D;
                color: #CDD6F4;
                border: 2px solid #3B3D55;
                border-radius: 10px;
                padding: 7px 18px;
                font-size: 13px;
                font-weight: 700;
                min-width: 78px;
                min-height: 20px;
            }}
            QDialogButtonBox QPushButton:hover {{
                background-color: #363850;
                border-color: #585B70;
                color: #FFFFFF;
            }}
            QDialogButtonBox QPushButton:focus {{
                border-color: #CDD6F4;
            }}
            QDialogButtonBox QPushButton:pressed {{
                background-color: #1E1E2E;
            }}
            QDialogButtonBox QPushButton#InputOkButton {{
                background: {gradient};
                border-color: transparent;
                color: #11111B;
            }}
            QDialogButtonBox QPushButton#InputOkButton:hover {{
                border-color: #E6E9FF;
            }}
            QDialogButtonBox QPushButton#InputOkButton:focus {{
                border-color: #FFFFFF;
            }}
            QDialogButtonBox QPushButton#InputOkButton:pressed {{
                background: {end};
            }}
            QDialogButtonBox QPushButton#InputOkButton:disabled {{
                background: #313244;
                color: #6C7086;
                border-color: transparent;
            }}

            QMenu {{
                background-color: #1E1E2E;
                color: #CDD6F4;
                border: 1px solid #45475A;
                padding: 4px;
            }}
            QMenu::item {{
                padding: 5px 22px;
            }}
            QMenu::item:selected {{
                background-color: rgba({rgb}, 70);
            }}
            QMenu::item:disabled {{
                color: #6C7086;
            }}
            """
        )

    def _resolve_mode(self) -> str:
        """Membaca konfigurasi QInputDialog (tanpa mengubahnya) untuk memilih tema."""
        input_dialog = self._input_dialog
        input_mode = input_dialog.inputMode()
        if input_mode == QInputDialog.InputMode.IntInput:
            return "int"
        if input_mode == QInputDialog.InputMode.DoubleInput:
            return "double"
        if input_dialog.comboBoxItems():
            return "item"
        if input_dialog.testOption(
            QInputDialog.InputDialogOption.UsePlainTextEditForTextInput
        ):
            return "multiline"
        if input_dialog.textEchoMode() != QLineEdit.EchoMode.Normal:
            return "password"
        return "text"

    def _prepare_appearance(self) -> None:
        """Menyiapkan tampilan sebelum ukuran jendela dihitung oleh Qt."""
        self._input_dialog.sizeHint()  # memastikan widget internal sudah dibuat
        inner_layout = self._input_dialog.layout()
        if inner_layout is not None:
            inner_layout.setContentsMargins(0, 0, 0, 0)
            inner_layout.setSpacing(12)
        for combo in self._input_dialog.findChildren(QComboBox):
            combo.setItemDelegate(QStyledItemDelegate(combo))
        self._style_dialog_buttons()
        self._apply_theme_style(self._resolve_mode())

    def setVisible(self, visible: bool) -> None:
        """Menerapkan tema tepat sebelum dialog ditampilkan."""
        if visible and not self.isVisible():
            self._prepare_appearance()
        super().setVisible(visible)

    def _resolve_native_icon(self) -> QIcon:
        """Mengikuti hierarki icon title bar asli: dialog -> parent -> app -> style standar."""
        icon = self.windowIcon()
        if not icon.isNull():
            return icon

        parent = self.parentWidget()
        if parent is not None:
            parent_icon = parent.window().windowIcon()
            if not parent_icon.isNull():
                return parent_icon

        app = QApplication.instance()
        if isinstance(app, QApplication):
            app_icon = app.windowIcon()
            if not app_icon.isNull():
                return app_icon

        return self.style().standardIcon(QStyle.StandardPixmap.SP_TitleBarMenuButton)

    def _update_titlebar_icon(self) -> None:
        """Memperbarui ikon pada title bar sesuai ikon jendela yang aktif."""
        self._title_bar.set_icon(self._resolve_native_icon())

    def _style_dialog_buttons(self) -> None:
        """Memberi kursor pointer, ikon, dan penanda gaya pada tombol OK dan Cancel."""
        button_box = self._input_dialog.findChild(QDialogButtonBox)
        if not button_box:
            return
        for btn in button_box.buttons():
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIconSize(QSize(14, 14))

        ok_button = button_box.button(QDialogButtonBox.StandardButton.Ok)
        if ok_button is not None:
            ok_button.setObjectName("InputOkButton")
            ok_button.setIcon(QIcon(_svg_pixmap(_line_svg("check", "#11111B", 3.2), 14)))

        cancel_button = button_box.button(QDialogButtonBox.StandardButton.Cancel)
        if cancel_button is not None:
            cancel_button.setObjectName("InputCancelButton")
            cancel_button.setIcon(
                QIcon(_svg_pixmap(_line_svg("close", "#FF8FA3", 3.0), 14))
            )

    def setWindowTitle(self, title: str) -> None:
        """Menetapkan judul jendela pada dialog dan title bar kustom."""
        super().setWindowTitle(title)
        self._title_bar.set_title(title)
        self._input_dialog.setWindowTitle(title)

    def setWindowIcon(self, icon: QIcon | QPixmap) -> None:
        """Menetapkan ikon jendela dan menyinkronkannya ke title bar."""
        super().setWindowIcon(icon)
        self._update_titlebar_icon()

    def showEvent(self, event: QShowEvent) -> None:
        """Memperbarui ikon serta gaya tombol saat dialog ditampilkan."""
        self._update_titlebar_icon()
        self._style_dialog_buttons()
        super().showEvent(event)

    def __getattr__(self, name: str) -> Any:
        """Meneruskan akses atribut yang tidak ditemukan ke QInputDialog internal."""
        input_dialog = self.__dict__.get("_input_dialog")
        if input_dialog is not None:
            return getattr(input_dialog, name)
        raise AttributeError(
            f"'{type(self).__name__}' object has no attribute '{name}'"
        )

    @classmethod
    def getText(
        cls,
        parent: QWidget | None,
        title: str,
        label: str,
        echo: QLineEdit.EchoMode = QLineEdit.EchoMode.Normal,
        text: str = "",
        flags: Qt.WindowType | None = None,
        inputMethodHints: Qt.InputMethodHint = Qt.InputMethodHint.ImhNone,
    ) -> tuple[str, bool]:
        """Menampilkan dialog input teks satu baris dan mengembalikan nilai beserta status konfirmasi."""
        dialog = cls(parent, flags)
        dialog.setWindowTitle(title)
        dialog.setInputMode(QInputDialog.InputMode.TextInput)
        dialog.setLabelText(label)
        dialog.setTextEchoMode(echo)
        dialog.setTextValue(text)
        dialog.setInputMethodHints(inputMethodHints)

        ok = dialog.exec() == QDialog.DialogCode.Accepted
        return (dialog.textValue() if ok else "", ok)

    @classmethod
    def getMultiLineText(
        cls,
        parent: QWidget | None,
        title: str,
        label: str,
        text: str = "",
        flags: Qt.WindowType | None = None,
        inputMethodHints: Qt.InputMethodHint = Qt.InputMethodHint.ImhNone,
    ) -> tuple[str, bool]:
        """Menampilkan dialog input teks multi-baris dan mengembalikan nilai beserta status konfirmasi."""
        dialog = cls(parent, flags)
        dialog.setWindowTitle(title)
        dialog.setInputMode(QInputDialog.InputMode.TextInput)
        dialog.setOption(
            QInputDialog.InputDialogOption.UsePlainTextEditForTextInput, True
        )
        dialog.setLabelText(label)
        dialog.setTextValue(text)
        dialog.setInputMethodHints(inputMethodHints)

        ok = dialog.exec() == QDialog.DialogCode.Accepted
        return (dialog.textValue() if ok else "", ok)

    @classmethod
    def getInt(
        cls,
        parent: QWidget | None,
        title: str,
        label: str,
        value: int = 0,
        minValue: int = -2147483647,
        maxValue: int = 2147483647,
        step: int = 1,
        flags: Qt.WindowType | None = None,
    ) -> tuple[int, bool]:
        """Menampilkan dialog input bilangan bulat dan mengembalikan nilai beserta status konfirmasi."""
        dialog = cls(parent, flags)
        dialog.setWindowTitle(title)
        dialog.setInputMode(QInputDialog.InputMode.IntInput)
        dialog.setLabelText(label)
        dialog.setIntRange(minValue, maxValue)
        dialog.setIntStep(step)
        dialog.setIntValue(value)

        ok = dialog.exec() == QDialog.DialogCode.Accepted
        return (dialog.intValue() if ok else value, ok)

    @classmethod
    def getDouble(
        cls,
        parent: QWidget | None,
        title: str,
        label: str,
        value: float = 0.0,
        minValue: float = -2147483647.0,
        maxValue: float = 2147483647.0,
        decimals: int = 1,
        flags: Qt.WindowType | None = None,
        step: float = 1.0,
    ) -> tuple[float, bool]:
        """Menampilkan dialog input bilangan desimal dan mengembalikan nilai beserta status konfirmasi."""
        dialog = cls(parent, flags)
        dialog.setWindowTitle(title)
        dialog.setInputMode(QInputDialog.InputMode.DoubleInput)
        dialog.setLabelText(label)
        dialog.setDoubleDecimals(decimals)
        dialog.setDoubleRange(minValue, maxValue)
        dialog.setDoubleStep(step)
        dialog.setDoubleValue(value)

        ok = dialog.exec() == QDialog.DialogCode.Accepted
        return (dialog.doubleValue() if ok else value, ok)

    @classmethod
    def getItem(
        cls,
        parent: QWidget | None,
        title: str,
        label: str,
        items: Sequence[str],
        current: int = 0,
        editable: bool = True,
        flags: Qt.WindowType | None = None,
        inputMethodHints: Qt.InputMethodHint = Qt.InputMethodHint.ImhNone,
    ) -> tuple[str, bool]:
        """Menampilkan dialog pilihan item dropdown dan mengembalikan item terpilih beserta status konfirmasi."""
        items_list = list(items)
        dialog = cls(parent, flags)
        dialog.setWindowTitle(title)
        dialog.setInputMode(QInputDialog.InputMode.TextInput)
        dialog.setLabelText(label)
        dialog.setComboBoxItems(items_list)
        dialog.setComboBoxEditable(editable)
        dialog.setInputMethodHints(inputMethodHints)

        default_text = ""
        if items_list and 0 <= current < len(items_list):
            default_text = items_list[current]
            dialog.setTextValue(default_text)
            combo = dialog._input_dialog.findChild(QComboBox)
            if combo is not None:
                combo.setCurrentIndex(current)

        ok = dialog.exec() == QDialog.DialogCode.Accepted
        return (dialog.textValue() if ok else default_text, ok)