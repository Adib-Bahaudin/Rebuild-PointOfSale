"""Modul komponen tooltip kustom modern dengan animasi halus untuk PySide6."""

import contextlib
from dataclasses import dataclass
from enum import StrEnum

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QScreen,
    QTextOption,
)
from PySide6.QtWidgets import QWidget
from shiboken6 import isValid

_SHADOW_PAD: int = 10
_ARROW_SIZE: int = 6
_ARROW_INSET_PAD: int = 4
_ACCENT_WIDTH: int = 3
_ACCENT_GAP: int = 8
_PAD_X: int = 12
_PAD_Y: int = 8
_SLIDE_OFFSET: int = 8
_TARGET_GAP: int = 6


class TooltipPosition(StrEnum):
    """Menentukan posisi dan perataan kemunculan tooltip terhadap widget target."""

    RIGHT = "right"
    RIGHT_TOP = "right_top"
    RIGHT_BOTTOM = "right_bottom"
    LEFT = "left"
    LEFT_TOP = "left_top"
    LEFT_BOTTOM = "left_bottom"
    TOP = "top"
    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    BOTTOM = "bottom"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"


class _TooltipSide(StrEnum):
    """Menyatakan sisi utama tempat tooltip muncul relatif terhadap widget."""

    RIGHT = "right"
    LEFT = "left"
    TOP = "top"
    BOTTOM = "bottom"


class _TooltipAlign(StrEnum):
    """Menyatakan perataan sekunder tooltip sepanjang tepi widget target."""

    START = "start"
    CENTER = "center"
    END = "end"


@dataclass
class _TooltipLayoutState:
    """Menyimpan status tata letak aktif dan koordinat panah dinamis tooltip.

    Attributes:
        position: Posisi dan perataan yang dikonfigurasi oleh pemanggil.
        effective_side: Sisi aktual tempat tooltip dirender setelah evaluasi layar.
        arrow_coord: Koordinat lokal X atau Y ujung panah terhadap badan tooltip.
    """

    position: TooltipPosition
    effective_side: _TooltipSide
    arrow_coord: float | None = None


_POSITION_MAP: dict[TooltipPosition, tuple[_TooltipSide, _TooltipAlign]] = {
    TooltipPosition.RIGHT: (_TooltipSide.RIGHT, _TooltipAlign.CENTER),
    TooltipPosition.RIGHT_TOP: (_TooltipSide.RIGHT, _TooltipAlign.START),
    TooltipPosition.RIGHT_BOTTOM: (_TooltipSide.RIGHT, _TooltipAlign.END),
    TooltipPosition.LEFT: (_TooltipSide.LEFT, _TooltipAlign.CENTER),
    TooltipPosition.LEFT_TOP: (_TooltipSide.LEFT, _TooltipAlign.START),
    TooltipPosition.LEFT_BOTTOM: (_TooltipSide.LEFT, _TooltipAlign.END),
    TooltipPosition.TOP: (_TooltipSide.TOP, _TooltipAlign.CENTER),
    TooltipPosition.TOP_LEFT: (_TooltipSide.TOP, _TooltipAlign.START),
    TooltipPosition.TOP_RIGHT: (_TooltipSide.TOP, _TooltipAlign.END),
    TooltipPosition.BOTTOM: (_TooltipSide.BOTTOM, _TooltipAlign.CENTER),
    TooltipPosition.BOTTOM_LEFT: (_TooltipSide.BOTTOM, _TooltipAlign.START),
    TooltipPosition.BOTTOM_RIGHT: (_TooltipSide.BOTTOM, _TooltipAlign.END),
}


@dataclass(frozen=True)
class TooltipStyle:
    """Menyimpan konfigurasi tampilan visual dan perilaku tooltip kustom.

    Attributes:
        bg_top: Kode warna hex bagian atas gradasi latar tooltip.
        bg_bottom: Kode warna hex bagian bawah gradasi latar tooltip.
        border_color: Kode warna hex garis tepi tooltip.
        accent_color: Kode warna hex indikator aksen vertikal di sisi kiri teks.
        text_color: Kode warna hex teks utama tooltip.
        border_radius: Radius lengkungan sudut tooltip dalam piksel.
        delay_ms: Jeda waktu dalam milidetik sebelum tooltip muncul saat hover.
        max_width: Batas lebar maksimal badan tooltip sebelum teks dibungkus.
        auto_flip: Membalik sisi tooltip otomatis saat ruang layar tidak cukup.
    """

    bg_top: str = "#252638"
    bg_bottom: str = "#181926"
    border_color: str = "#3E4158"
    accent_color: str = "#2ECC71"
    text_color: str = "#ECEFF4"
    border_radius: int = 8
    delay_ms: int = 120
    max_width: int = 360
    auto_flip: bool = True


class CustomTooltip(QWidget):
    """Widget tooltip mengambang kustom dengan panah dinamis dan animasi fade-slide."""

    def __init__(
        self,
        text: str,
        position: TooltipPosition = TooltipPosition.RIGHT,
        style: TooltipStyle | None = None,
    ) -> None:
        """Menginisialisasi widget tooltip dengan teks, posisi, dan tema tertentu.

        Args:
            text: Teks label yang ditampilkan pada tooltip.
            position: Arah serta perataan kemunculan tooltip terhadap target.
            style: Konfigurasi tema visual dan perilaku opsional.
        """
        super().__init__(None)
        self._text: str = text
        self._layout_state: _TooltipLayoutState = _TooltipLayoutState(
            position=position,
            effective_side=_POSITION_MAP[position][0],
        )
        self._style: TooltipStyle = style if style is not None else TooltipStyle()
        self._is_hiding: bool = False

        self._font: QFont = QFont("Segoe UI")
        self._font.setPixelSize(13)
        self._font.setWeight(QFont.Weight.DemiBold)

        self.setWindowFlags(
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        opacity_anim = QPropertyAnimation(self, b"windowOpacity", self)
        pos_anim = QPropertyAnimation(self, b"pos", self)
        self._animations: tuple[QPropertyAnimation, QPropertyAnimation] = (
            opacity_anim,
            pos_anim,
        )

        self._anim_group: QParallelAnimationGroup = QParallelAnimationGroup(self)
        self._anim_group.addAnimation(opacity_anim)
        self._anim_group.addAnimation(pos_anim)
        self._anim_group.finished.connect(self._on_animation_finished)

        self.resize(self.sizeHint())

    def set_text(self, text: str) -> None:
        """Memperbarui teks tooltip dan menyesuaikan ulang dimensinya.

        Args:
            text: Teks baru yang akan ditampilkan.
        """
        self._text = text
        self.resize(self.sizeHint())
        self.update()

    def set_position(self, position: TooltipPosition) -> None:
        """Memperbarui aturan posisi dan perataan kemunculan tooltip.

        Args:
            position: Konfigurasi TooltipPosition terbaru.
        """
        self._layout_state.position = position
        self._layout_state.effective_side = _POSITION_MAP[position][0]
        self._layout_state.arrow_coord = None
        self.resize(self.sizeHint())
        self.update()

    def sizeHint(self) -> QSize:
        """Menghitung ukuran total ideal widget dengan batas lebar sebelum word wrap.

        Returns:
            Objek QSize berisi lebar dan tinggi total tooltip.
        """
        metrics = QFontMetrics(self._font)
        chrome_w = (_PAD_X * 2) + _ACCENT_WIDTH + _ACCENT_GAP
        max_text_w = max(80, self._style.max_width - chrome_w)

        text_bounds = metrics.boundingRect(
            QRect(0, 0, max_text_w, 10000),
            int(Qt.TextFlag.TextWordWrap),
            self._text,
        )

        bubble_w = chrome_w + text_bounds.width() + 4
        bubble_h = max(34, text_bounds.height() + (_PAD_Y * 2))

        if self._layout_state.effective_side in (
            _TooltipSide.RIGHT,
            _TooltipSide.LEFT,
        ):
            return QSize(
                bubble_w + (_SHADOW_PAD * 2) + _ARROW_SIZE,
                bubble_h + (_SHADOW_PAD * 2),
            )

        return QSize(
            bubble_w + (_SHADOW_PAD * 2),
            bubble_h + (_SHADOW_PAD * 2) + _ARROW_SIZE,
        )

    def show_for_widget(self, target: QWidget) -> None:
        """Menampilkan tooltip di sekitar widget target dengan animasi masuk.

        Args:
            target: Widget acuan tempat kursor sedang berada.
        """
        target_rect = QRect(target.mapToGlobal(QPoint(0, 0)), target.size())
        self.show_for_rect(target_rect, target.screen())

    def show_for_rect(self, target_rect: QRect, screen: QScreen | None = None) -> None:
        """Menampilkan tooltip di sekitar area global tertentu dengan animasi masuk.

        Args:
            target_rect: Geometri global widget atau sel yang menjadi acuan.
            screen: Layar acuan untuk pembatasan posisi, opsional.
        """
        self._is_hiding = False
        self._anim_group.stop()
        self._layout_state.effective_side = _POSITION_MAP[self._layout_state.position][
            0
        ]
        self.resize(self.sizeHint())

        end_pos = self._calculate_position_for_rect(target_rect, screen)
        start_pos = self._get_slide_start(end_pos)
        self.update()

        opacity_anim, pos_anim = self._animations
        start_opacity = self.windowOpacity() if self.isVisible() else 0.0

        opacity_anim.setDuration(160)
        opacity_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        opacity_anim.setStartValue(start_opacity)
        opacity_anim.setEndValue(1.0)

        pos_anim.setDuration(160)
        pos_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        pos_anim.setStartValue(start_pos)
        pos_anim.setEndValue(end_pos)

        self.move(start_pos)
        if not self.isVisible():
            self.setWindowOpacity(0.0)
            self.show()

        self._anim_group.start()

    def hide_animated(self) -> None:
        """Menyembunyikan tooltip secara halus menggunakan animasi fade-out."""
        try:
            if not self.isVisible() or self._is_hiding:
                return

            self._is_hiding = True
            self._anim_group.stop()

            opacity_anim, pos_anim = self._animations
            current_pos = self.pos()

            opacity_anim.setDuration(110)
            opacity_anim.setEasingCurve(QEasingCurve.Type.InCubic)
            opacity_anim.setStartValue(self.windowOpacity())
            opacity_anim.setEndValue(0.0)

            pos_anim.setDuration(110)
            pos_anim.setEasingCurve(QEasingCurve.Type.InCubic)
            pos_anim.setStartValue(current_pos)
            pos_anim.setEndValue(current_pos)

            self._anim_group.start()
        except RuntimeError:
            pass

    def _on_animation_finished(self) -> None:
        """Menutup tampilan widget setelah animasi keluar selesai dijalankan."""
        try:
            if self._is_hiding:
                self.hide()
                self._is_hiding = False
        except RuntimeError:
            pass

    def _get_slide_start(self, end_pos: QPoint) -> QPoint:
        """Menghitung titik awal pergeseran animasi berdasarkan sisi aktif tooltip.

        Args:
            end_pos: Koordinat akhir tooltip saat berhenti.

        Returns:
            Koordinat awal sebelum animasi slide dijalankan.
        """
        offsets: dict[_TooltipSide, QPoint] = {
            _TooltipSide.RIGHT: QPoint(-_SLIDE_OFFSET, 0),
            _TooltipSide.LEFT: QPoint(_SLIDE_OFFSET, 0),
            _TooltipSide.TOP: QPoint(0, _SLIDE_OFFSET),
            _TooltipSide.BOTTOM: QPoint(0, -_SLIDE_OFFSET),
        }
        return end_pos + offsets[self._layout_state.effective_side]

    def _compute_raw_origin(
        self,
        side: _TooltipSide,
        align: _TooltipAlign,
        target_rect: QRect,
    ) -> QPoint:
        """Menghitung koordinat mentah tooltip sebelum penyesuaian batas layar.

        Args:
            side: Sisi utama kemunculan tooltip terhadap target.
            align: Perataan sekunder tooltip sepanjang sisi target.
            target_rect: Geometri global widget target.

        Returns:
            Koordinat QPoint mentah dalam ruang layar global.
        """
        tip_w = self.width()
        tip_h = self.height()

        if side in (_TooltipSide.TOP, _TooltipSide.BOTTOM):
            if align == _TooltipAlign.START:
                pos_x = target_rect.left() - _SHADOW_PAD
            elif align == _TooltipAlign.END:
                pos_x = target_rect.left() + target_rect.width() - tip_w + _SHADOW_PAD
            else:
                pos_x = target_rect.left() + (target_rect.width() - tip_w) // 2

            if side == _TooltipSide.TOP:
                pos_y = target_rect.top() - _TARGET_GAP - tip_h + _SHADOW_PAD
            else:
                pos_y = (
                    target_rect.top() + target_rect.height() + _TARGET_GAP - _SHADOW_PAD
                )
            return QPoint(pos_x, pos_y)

        if align == _TooltipAlign.START:
            pos_y = target_rect.top() - _SHADOW_PAD
        elif align == _TooltipAlign.END:
            pos_y = target_rect.top() + target_rect.height() - tip_h + _SHADOW_PAD
        else:
            pos_y = target_rect.top() + (target_rect.height() - tip_h) // 2

        if side == _TooltipSide.RIGHT:
            pos_x = target_rect.left() + target_rect.width() + _TARGET_GAP - _SHADOW_PAD
        else:
            pos_x = target_rect.left() - _TARGET_GAP - tip_w + _SHADOW_PAD
        return QPoint(pos_x, pos_y)

    def _resolve_flipped_side(
        self,
        side: _TooltipSide,
        raw_pos: QPoint,
        target_rect: QRect,
        bounds: QRect,
    ) -> _TooltipSide:
        """Menentukan apakah sisi tooltip perlu dibalik agar tetap muat di layar.

        Args:
            side: Sisi awal yang diminta.
            raw_pos: Koordinat mentah tooltip sebelum clamping layar.
            target_rect: Geometri global widget target.
            bounds: Area layar yang tersedia.

        Returns:
            Sisi efektif tooltip setelah evaluasi ketersediaan ruang.
        """
        tip_w = self.width()
        tip_h = self.height()

        if side == _TooltipSide.TOP and raw_pos.y() < bounds.top():
            space_above = target_rect.top() - bounds.top()
            space_below = bounds.bottom() - (target_rect.top() + target_rect.height())
            if space_below > space_above:
                return _TooltipSide.BOTTOM
        elif side == _TooltipSide.BOTTOM and raw_pos.y() + tip_h > bounds.bottom() + 1:
            space_above = target_rect.top() - bounds.top()
            space_below = bounds.bottom() - (target_rect.top() + target_rect.height())
            if space_above > space_below:
                return _TooltipSide.TOP
        elif side == _TooltipSide.LEFT and raw_pos.x() < bounds.left():
            space_left = target_rect.left() - bounds.left()
            space_right = bounds.right() - (target_rect.left() + target_rect.width())
            if space_right > space_left:
                return _TooltipSide.RIGHT
        elif side == _TooltipSide.RIGHT and raw_pos.x() + tip_w > bounds.right() + 1:
            space_left = target_rect.left() - bounds.left()
            space_right = bounds.right() - (target_rect.left() + target_rect.width())
            if space_left > space_right:
                return _TooltipSide.LEFT

        return side

    def _compute_arrow_coord(
        self,
        side: _TooltipSide,
        align: _TooltipAlign,
        target_rect: QRect,
        final_pos: QPoint,
    ) -> float:
        """Menghitung koordinat lokal ujung panah agar selalu menunjuk widget target.

        Args:
            side: Sisi efektif tempat tooltip ditampilkan.
            align: Perataan sekunder tooltip terhadap widget target.
            target_rect: Geometri global widget target.
            final_pos: Koordinat global akhir tooltip setelah clamping layar.

        Returns:
            Koordinat lokal X (untuk atas/bawah) atau Y (untuk kiri/kanan) panah.
        """
        anchor_inset = float(self._style.border_radius + _ARROW_SIZE + _ARROW_INSET_PAD)

        if side in (_TooltipSide.TOP, _TooltipSide.BOTTOM):
            target_w = float(target_rect.width())
            if align == _TooltipAlign.START:
                anchor_x = float(target_rect.left()) + min(target_w / 2.0, anchor_inset)
            elif align == _TooltipAlign.END:
                anchor_x = float(target_rect.left()) + max(
                    target_w / 2.0, target_w - anchor_inset
                )
            else:
                anchor_x = float(target_rect.left()) + (target_w / 2.0)
            return anchor_x - float(final_pos.x())

        target_h = float(target_rect.height())
        if align == _TooltipAlign.START:
            anchor_y = float(target_rect.top()) + min(target_h / 2.0, anchor_inset)
        elif align == _TooltipAlign.END:
            anchor_y = float(target_rect.top()) + max(
                target_h / 2.0, target_h - anchor_inset
            )
        else:
            anchor_y = float(target_rect.top()) + (target_h / 2.0)
        return anchor_y - float(final_pos.y())

    def _calculate_position(self, target: QWidget) -> QPoint:
        """Menghitung koordinat global tooltip serta posisi panah dinamisnya.

        Args:
            target: Widget referensi untuk penempatan tooltip.

        Returns:
            Koordinat global QPoint yang aman di dalam batas layar.
        """
        target_rect = QRect(target.mapToGlobal(QPoint(0, 0)), target.size())
        return self._calculate_position_for_rect(target_rect, target.screen())

    def _calculate_position_for_rect(
        self,
        target_rect: QRect,
        screen: QScreen | None,
    ) -> QPoint:
        """Menghitung koordinat global tooltip untuk area target tertentu.

        Args:
            target_rect: Geometri global area acuan tooltip.
            screen: Layar acuan untuk pembatasan posisi, opsional.

        Returns:
            Koordinat global QPoint yang aman di dalam batas layar.
        """
        side, align = _POSITION_MAP[self._layout_state.position]

        raw_pos = self._compute_raw_origin(side, align, target_rect)
        pos_x = raw_pos.x()
        pos_y = raw_pos.y()

        if screen is not None:
            bounds = screen.availableGeometry()
            if self._style.auto_flip:
                flipped_side = self._resolve_flipped_side(
                    side, raw_pos, target_rect, bounds
                )
                if flipped_side != side:
                    side = flipped_side
                    raw_pos = self._compute_raw_origin(side, align, target_rect)
                    pos_x = raw_pos.x()
                    pos_y = raw_pos.y()

            pos_x = max(bounds.left(), min(pos_x, bounds.right() - self.width() + 1))
            pos_y = max(bounds.top(), min(pos_y, bounds.bottom() - self.height() + 1))

        final_pos = QPoint(pos_x, pos_y)
        self._layout_state.effective_side = side
        self._layout_state.arrow_coord = self._compute_arrow_coord(
            side, align, target_rect, final_pos
        )
        return final_pos

    def _get_bubble_rect(self) -> QRectF:
        """Menghitung area persegi utama badan tooltip tanpa panah dan bayangan.

        Returns:
            Area QRectF untuk bagian badan utama tooltip.
        """
        left = float(_SHADOW_PAD)
        top = float(_SHADOW_PAD)
        width = float(self.width() - (_SHADOW_PAD * 2))
        height = float(self.height() - (_SHADOW_PAD * 2))

        effective_side = self._layout_state.effective_side
        if effective_side == _TooltipSide.RIGHT:
            left += float(_ARROW_SIZE)
            width -= float(_ARROW_SIZE)
        elif effective_side == _TooltipSide.LEFT:
            width -= float(_ARROW_SIZE)
        elif effective_side == _TooltipSide.TOP:
            height -= float(_ARROW_SIZE)
        elif effective_side == _TooltipSide.BOTTOM:
            top += float(_ARROW_SIZE)
            height -= float(_ARROW_SIZE)

        return QRectF(left, top, width, height)

    def _build_arrow_path(self, bubble_rect: QRectF) -> QPainterPath:
        """Membuat jalur segitiga panah penunjuk sesuai posisi dinamis target.

        Args:
            bubble_rect: Area badan utama tooltip sebagai acuan tepi panah.

        Returns:
            Objek QPainterPath berisi poligon segitiga panah.
        """
        path = QPainterPath()
        arrow = float(_ARROW_SIZE)
        radius = float(self._style.border_radius)
        effective_side = self._layout_state.effective_side
        arrow_coord = self._layout_state.arrow_coord

        if effective_side in (_TooltipSide.TOP, _TooltipSide.BOTTOM):
            min_x = bubble_rect.left() + radius + arrow
            max_x = bubble_rect.right() - radius - arrow
            raw_x = arrow_coord if arrow_coord is not None else bubble_rect.center().x()
            tip_x = (
                bubble_rect.center().x()
                if min_x > max_x
                else max(min_x, min(raw_x, max_x))
            )

            if effective_side == _TooltipSide.TOP:
                path.moveTo(QPointF(tip_x, bubble_rect.bottom() + arrow))
                path.lineTo(QPointF(tip_x - arrow, bubble_rect.bottom() - 1.5))
                path.lineTo(QPointF(tip_x + arrow, bubble_rect.bottom() - 1.5))
            else:
                path.moveTo(QPointF(tip_x, bubble_rect.top() - arrow))
                path.lineTo(QPointF(tip_x - arrow, bubble_rect.top() + 1.5))
                path.lineTo(QPointF(tip_x + arrow, bubble_rect.top() + 1.5))
        else:
            min_y = bubble_rect.top() + radius + arrow
            max_y = bubble_rect.bottom() - radius - arrow
            raw_y = arrow_coord if arrow_coord is not None else bubble_rect.center().y()
            tip_y = (
                bubble_rect.center().y()
                if min_y > max_y
                else max(min_y, min(raw_y, max_y))
            )

            if effective_side == _TooltipSide.RIGHT:
                path.moveTo(QPointF(bubble_rect.left() - arrow, tip_y))
                path.lineTo(QPointF(bubble_rect.left() + 1.5, tip_y - arrow))
                path.lineTo(QPointF(bubble_rect.left() + 1.5, tip_y + arrow))
            else:
                path.moveTo(QPointF(bubble_rect.right() + arrow, tip_y))
                path.lineTo(QPointF(bubble_rect.right() - 1.5, tip_y - arrow))
                path.lineTo(QPointF(bubble_rect.right() - 1.5, tip_y + arrow))

        path.closeSubpath()
        return path

    def _build_shape_path(self, bubble_rect: QRectF) -> QPainterPath:
        """Menggabungkan badan lengkung tooltip dan panah menjadi satu siluet utuh.

        Args:
            bubble_rect: Area persegi badan utama tooltip.

        Returns:
            Objek QPainterPath gabungan yang telah disederhanakan.
        """
        bubble_path = QPainterPath()
        radius = float(self._style.border_radius)
        bubble_path.addRoundedRect(bubble_rect, radius, radius)
        arrow_path = self._build_arrow_path(bubble_rect)
        return bubble_path.united(arrow_path).simplified()

    def _draw_shadow(self, painter: QPainter, shape_path: QPainterPath) -> None:
        """Menggambar bayangan lembut berlapis di belakang siluet tooltip.

        Args:
            painter: Objek QPainter aktif untuk proses rendering.
            shape_path: Siluet jalur tooltip yang akan diberi bayangan.
        """
        painter.save()
        painter.translate(0.0, 2.0)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        for step in range(4, 0, -1):
            shadow_color = QColor(0, 0, 0, 14 * (5 - step))
            shadow_pen = QPen(
                QBrush(shadow_color),
                float(step * 2),
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            painter.setPen(shadow_pen)
            painter.drawPath(shape_path)

        painter.restore()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Merender bayangan, latar gradasi, garis tepi, aksen, dan teks tooltip.

        Args:
            event: Objek QPaintEvent dari siklus render Qt.
        """
        event.accept()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        bubble_rect = self._get_bubble_rect()
        shape_path = self._build_shape_path(bubble_rect)

        self._draw_shadow(painter, shape_path)

        gradient = QLinearGradient(bubble_rect.topLeft(), bubble_rect.bottomLeft())
        gradient.setColorAt(0.0, QColor(self._style.bg_top))
        gradient.setColorAt(1.0, QColor(self._style.bg_bottom))

        border_pen = QPen(QBrush(QColor(self._style.border_color)), 1.0)
        painter.setPen(border_pen)
        painter.setBrush(QBrush(gradient))
        painter.drawPath(shape_path)

        accent_rect = QRectF(
            bubble_rect.left() + float(_PAD_X),
            bubble_rect.top() + float(_PAD_Y),
            float(_ACCENT_WIDTH),
            bubble_rect.height() - float(_PAD_Y * 2),
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(self._style.accent_color)))
        painter.drawRoundedRect(accent_rect, 1.5, 1.5)

        text_left = accent_rect.right() + float(_ACCENT_GAP)
        text_rect = QRectF(
            text_left,
            bubble_rect.top(),
            bubble_rect.right() - text_left - float(_PAD_X),
            bubble_rect.height(),
        )
        text_option = QTextOption(
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        )
        text_option.setWrapMode(QTextOption.WrapMode.WordWrap)
        painter.setFont(self._font)
        painter.setPen(QColor(self._style.text_color))
        painter.drawText(text_rect, self._text, text_option)
        painter.end()


class TooltipController(QObject):
    """Pengendali event hover untuk menampilkan dan menyembunyikan CustomTooltip."""

    def __init__(
        self,
        target: QWidget,
        text: str,
        position: TooltipPosition = TooltipPosition.RIGHT,
        style: TooltipStyle | None = None,
    ) -> None:
        """Menghubungkan filter event hover pada widget target dengan tooltip kustom.

        Args:
            target: Widget yang akan dipasangi tooltip kustom.
            text: Teks yang ditampilkan saat widget di-hover.
            position: Posisi dan perataan kemunculan tooltip relatif terhadap widget.
            style: Konfigurasi gaya visual dan perilaku opsional.
        """
        super().__init__(target)
        resolved_style = style if style is not None else TooltipStyle()
        self._target: QWidget = target
        self._tooltip: CustomTooltip | None = CustomTooltip(
            text,
            position,
            resolved_style,
        )
        self._tooltip.destroyed.connect(self._on_tooltip_destroyed)

        self._delay_timer: QTimer = QTimer(self)
        self._delay_timer.setSingleShot(True)
        self._delay_timer.setInterval(resolved_style.delay_ms)
        self._delay_timer.timeout.connect(self._show_tooltip)

        self._target.installEventFilter(self)
        self._target.destroyed.connect(self._on_target_destroyed)

    def set_text(self, text: str) -> None:
        """Mengubah teks tooltip secara dinamis saat aplikasi berjalan.

        Args:
            text: Teks tooltip terbaru.
        """
        try:
            if self._tooltip is not None and isValid(self._tooltip):
                self._tooltip.set_text(text)
        except RuntimeError:
            pass

    def set_position(self, position: TooltipPosition) -> None:
        """Mengubah posisi dan perataan kemunculan tooltip secara dinamis.

        Args:
            position: Konfigurasi TooltipPosition terbaru.
        """
        try:
            if self._tooltip is not None and isValid(self._tooltip):
                self._tooltip.set_position(position)
        except RuntimeError:
            pass

    def _show_tooltip(self) -> None:
        """Memicu kemunculan tooltip apabila kursor masih berada di atas target."""
        try:
            if not isValid(self._target):
                return
            if (
                self._tooltip is not None
                and isValid(self._tooltip)
                and self._target.isVisible()
                and self._target.underMouse()
            ):
                self._tooltip.show_for_widget(self._target)
        except RuntimeError:
            pass

    def _on_tooltip_destroyed(self) -> None:
        """Menghapus referensi saat objek CustomTooltip dihancurkan terlebih dahulu."""
        self._tooltip = None

    def _on_target_destroyed(self) -> None:
        """Membersihkan timer dan objek tooltip saat widget target dihapus."""
        with contextlib.suppress(RuntimeError):
            self._delay_timer.stop()

        tooltip = self._tooltip
        self._tooltip = None
        if tooltip is not None:
            with contextlib.suppress(RuntimeError):
                if isValid(tooltip):
                    tooltip.deleteLater()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Menyaring event mouse dan visibilitas pada widget target.

        Args:
            watched: Objek Qt yang sedang dipantau.
            event: Objek event Qt yang sedang diproses.

        Returns:
            Status boolean penerusan event dari kelas induk.
        """
        try:
            if isValid(self._target) and watched is self._target:
                event_type = event.type()
                if event_type == QEvent.Type.Enter:
                    self._delay_timer.start()
                elif event_type in (
                    QEvent.Type.Leave,
                    QEvent.Type.MouseButtonPress,
                    QEvent.Type.Hide,
                ):
                    self._delay_timer.stop()
                    if self._tooltip is not None and isValid(self._tooltip):
                        self._tooltip.hide_animated()
        except RuntimeError:
            return False

        try:
            return super().eventFilter(watched, event)
        except RuntimeError:
            return False


def attach_tooltip(
    widget: QWidget,
    text: str,
    position: TooltipPosition = TooltipPosition.RIGHT,
    style: TooltipStyle | None = None,
) -> TooltipController:
    """Memasang tooltip kustom beranimasi pada widget atau tombol PySide6 apa pun.

    Args:
        widget: Tombol, ikon, atau widget target yang ingin diberi tooltip.
        text: Teks keterangan yang muncul saat widget di-hover.
        position: Posisi dan perataan tooltip terhadap widget, default di sisi kanan.
        style: Konfigurasi warna, jeda waktu, dan perilaku opsional.

    Returns:
        Objek TooltipController yang terikat pada siklus hidup widget target.
    """
    return TooltipController(widget, text, position=position, style=style)
