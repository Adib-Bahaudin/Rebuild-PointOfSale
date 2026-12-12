"""Modul message box kustom PySide6 bergaya neon dan gradasi berbasis CustomDialog."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from enum import Enum
from functools import partial
from typing import Any, overload

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QPixmap, QShowEvent
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QCheckBox,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from util.customdialog import CustomDialog, DialogTitleBarConfig
from util.helper.svg_helper import render_svg_pixmap


class MessageSoundPreset(Enum):
    """Preset suara notifikasi yang diputar saat CustomMessageBox ditampilkan.

    Attributes:
        NONE: Menonaktifkan efek suara saat dialog muncul.
        AUTO: Memilih suara sistem otomatis mengikuti tipe ikon pesan aktif.
        INFO: Memutar suara notifikasi informasi standar sistem.
        WARNING: Memutar suara peringatan standar sistem.
        CRITICAL: Memutar suara kesalahan kritis standar sistem.
        QUESTION: Memutar suara konfirmasi pertanyaan standar sistem.
        DEFAULT: Memutar suara notifikasi default sistem.
        BEEP: Memutar bunyi beep lintas platform melalui QApplication.
    """

    NONE = "none"
    AUTO = "auto"
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    QUESTION = "question"
    DEFAULT = "default"
    BEEP = "beep"


@dataclass(frozen=True, slots=True)
class _MessageTheme:
    """Kumpulan token warna neon, gradasi, dan ikon SVG untuk setiap tipe pesan.

    Attributes:
        badge_text: Teks label singkat pada pil status di atas judul pesan.
        accent_start: Warna awal bilah aksen gradasi neon.
        accent_mid: Warna tengah bilah aksen gradasi neon.
        accent_end: Warna akhir bilah aksen gradasi neon.
        glow_color: Warna dasar bayangan pendar neon di sekitar kartu pesan.
        border_rgba: Warna garis tepi kartu pesan dalam format RGBA.
        card_end_bg: Warna sudut akhir gradasi gelap latar kartu pesan.
        badge_bg_rgba: Warna latar pil status dalam format RGBA.
        badge_border_rgba: Warna garis tepi pil status dalam format RGBA.
        badge_text_color: Warna teks pada pil status.
        dot_color: Warna titik indikator pada pil status.
        primary_btn_start: Warna awal gradasi tombol aksi utama.
        primary_btn_mid: Warna tengah gradasi tombol aksi utama.
        primary_btn_end: Warna akhir gradasi tombol aksi utama.
        primary_btn_hover_start: Warna awal gradasi tombol utama saat hover.
        primary_btn_hover_mid: Warna tengah gradasi tombol utama saat hover.
        primary_btn_hover_end: Warna akhir gradasi tombol utama saat hover.
        primary_btn_pressed: Warna solid tombol utama saat ditekan.
        primary_btn_text: Warna teks tombol aksi utama.
        primary_btn_border: Warna garis tepi tombol aksi utama dalam format RGBA.
        svg_emblem: Markup SVG vektor untuk emblem ikon pesan.
    """

    badge_text: str
    accent_start: str
    accent_mid: str
    accent_end: str
    glow_color: str
    border_rgba: str
    card_end_bg: str
    badge_bg_rgba: str
    badge_border_rgba: str
    badge_text_color: str
    dot_color: str
    primary_btn_start: str
    primary_btn_mid: str
    primary_btn_end: str
    primary_btn_hover_start: str
    primary_btn_hover_mid: str
    primary_btn_hover_end: str
    primary_btn_pressed: str
    primary_btn_text: str
    primary_btn_border: str
    svg_emblem: str


_SVG_PULSE_DOT: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
    '<circle cx="8" cy="8" r="6" fill="{color}" fill-opacity="0.28"/>'
    '<circle cx="8" cy="8" r="3" fill="{color}"/>'
    "</svg>"
)

_SVG_INFO_EMBLEM: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 52 52" fill="none">'
    "<defs>"
    '<linearGradient id="infoGrad" x1="4" y1="4" x2="48" y2="48" '
    'gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#22D3EE"/>'
    '<stop offset="55%" stop-color="#3B82F6"/>'
    '<stop offset="100%" stop-color="#A855F7"/>'
    "</linearGradient>"
    "</defs>"
    '<rect x="3" y="3" width="46" height="46" rx="14" fill="#0B162C" '
    'stroke="url(#infoGrad)" stroke-width="2"/>'
    '<circle cx="26" cy="26" r="12.5" fill="url(#infoGrad)" fill-opacity="0.18" '
    'stroke="url(#infoGrad)" stroke-width="2"/>'
    '<circle cx="26" cy="19.5" r="1.7" fill="#67E8F9"/>'
    '<line x1="26" y1="24.2" x2="26" y2="32.5" stroke="#E0F2FE" '
    'stroke-width="2.6" stroke-linecap="round"/>'
    "</svg>"
)

_SVG_WARNING_EMBLEM: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 52 52" fill="none">'
    "<defs>"
    '<linearGradient id="warnGrad" x1="4" y1="4" x2="48" y2="48" '
    'gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#FBBF24"/>'
    '<stop offset="55%" stop-color="#F59E0B"/>'
    '<stop offset="100%" stop-color="#EC4899"/>'
    "</linearGradient>"
    "</defs>"
    '<rect x="3" y="3" width="46" height="46" rx="14" fill="#1C150C" '
    'stroke="url(#warnGrad)" stroke-width="2"/>'
    '<path d="M26 13.5L38 35H14L26 13.5Z" fill="url(#warnGrad)" fill-opacity="0.18" '
    'stroke="url(#warnGrad)" stroke-width="2" stroke-linejoin="round"/>'
    '<line x1="26" y1="21.5" x2="26" y2="28" stroke="#FDE68A" '
    'stroke-width="2.5" stroke-linecap="round"/>'
    '<circle cx="26" cy="31.5" r="1.5" fill="#FBBF24"/>'
    "</svg>"
)

_SVG_CRITICAL_EMBLEM: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 52 52" fill="none">'
    "<defs>"
    '<linearGradient id="critGrad" x1="4" y1="4" x2="48" y2="48" '
    'gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#F43F5E"/>'
    '<stop offset="55%" stop-color="#EC4899"/>'
    '<stop offset="100%" stop-color="#F59E0B"/>'
    "</linearGradient>"
    "</defs>"
    '<rect x="3" y="3" width="46" height="46" rx="14" fill="#1D0E18" '
    'stroke="url(#critGrad)" stroke-width="2"/>'
    '<circle cx="26" cy="26" r="12.5" fill="url(#critGrad)" fill-opacity="0.18" '
    'stroke="url(#critGrad)" stroke-width="2"/>'
    '<line x1="21.2" y1="21.2" x2="30.8" y2="30.8" stroke="#FDA4AF" '
    'stroke-width="2.6" stroke-linecap="round"/>'
    '<line x1="30.8" y1="21.2" x2="21.2" y2="30.8" stroke="#FDA4AF" '
    'stroke-width="2.6" stroke-linecap="round"/>'
    "</svg>"
)

_SVG_QUESTION_EMBLEM: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 52 52" fill="none">'
    "<defs>"
    '<linearGradient id="questGrad" x1="4" y1="4" x2="48" y2="48" '
    'gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#34D399"/>'
    '<stop offset="55%" stop-color="#14B8A6"/>'
    '<stop offset="100%" stop-color="#38BDF8"/>'
    "</linearGradient>"
    "</defs>"
    '<rect x="3" y="3" width="46" height="46" rx="14" fill="#0A1B1E" '
    'stroke="url(#questGrad)" stroke-width="2"/>'
    '<circle cx="26" cy="26" r="12.5" fill="url(#questGrad)" fill-opacity="0.18" '
    'stroke="url(#questGrad)" stroke-width="2"/>'
    '<path d="M22.5 22.2C22.5 20.1 24.1 18.7 26.2 18.7C28.3 18.7 29.8 20.0 29.8 21.9'
    'C29.8 23.4 28.9 24.3 27.6 25.1C26.5 25.7 26.0 26.4 26.0 27.7V28.3" '
    'stroke="#A7F3D0" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="26" cy="32.2" r="1.5" fill="#5EEAD4"/>'
    "</svg>"
)

_SVG_NEUTRAL_EMBLEM: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 52 52" fill="none">'
    "<defs>"
    '<linearGradient id="neutralGrad" x1="4" y1="4" x2="48" y2="48" '
    'gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#818CF8"/>'
    '<stop offset="55%" stop-color="#A855F7"/>'
    '<stop offset="100%" stop-color="#22D3EE"/>'
    "</linearGradient>"
    "</defs>"
    '<rect x="3" y="3" width="46" height="46" rx="14" fill="#131228" '
    'stroke="url(#neutralGrad)" stroke-width="2"/>'
    '<path d="M26 14L28.7 23.3L38 26L28.7 28.7L26 38L23.3 28.7L14 26L23.3 23.3L26 14Z" '
    'fill="url(#neutralGrad)" fill-opacity="0.22" stroke="url(#neutralGrad)" '
    'stroke-width="2" stroke-linejoin="round"/>'
    "</svg>"
)

_THEMES: dict[QMessageBox.Icon, _MessageTheme] = {
    QMessageBox.Icon.Information: _MessageTheme(
        badge_text="INFORMASI",
        accent_start="#22D3EE",
        accent_mid="#3B82F6",
        accent_end="#A855F7",
        glow_color="#38BDF8",
        border_rgba="rgba(56, 189, 248, 0.38)",
        card_end_bg="#141834",
        badge_bg_rgba="rgba(34, 211, 238, 0.14)",
        badge_border_rgba="rgba(56, 189, 248, 0.42)",
        badge_text_color="#7DD3FC",
        dot_color="#22D3EE",
        primary_btn_start="#0EA5E9",
        primary_btn_mid="#3B82F6",
        primary_btn_end="#8B5CF6",
        primary_btn_hover_start="#38BDF8",
        primary_btn_hover_mid="#60A5FA",
        primary_btn_hover_end="#A78BFA",
        primary_btn_pressed="#2563EB",
        primary_btn_text="#FFFFFF",
        primary_btn_border="rgba(125, 211, 252, 0.48)",
        svg_emblem=_SVG_INFO_EMBLEM,
    ),
    QMessageBox.Icon.Warning: _MessageTheme(
        badge_text="PERINGATAN",
        accent_start="#FBBF24",
        accent_mid="#F59E0B",
        accent_end="#EC4899",
        glow_color="#F59E0B",
        border_rgba="rgba(245, 158, 11, 0.40)",
        card_end_bg="#211722",
        badge_bg_rgba="rgba(245, 158, 11, 0.15)",
        badge_border_rgba="rgba(251, 191, 36, 0.45)",
        badge_text_color="#FDE68A",
        dot_color="#FBBF24",
        primary_btn_start="#F59E0B",
        primary_btn_mid="#EA580C",
        primary_btn_end="#EC4899",
        primary_btn_hover_start="#FBBF24",
        primary_btn_hover_mid="#F97316",
        primary_btn_hover_end="#F472B6",
        primary_btn_pressed="#C2410C",
        primary_btn_text="#FFFFFF",
        primary_btn_border="rgba(253, 224, 71, 0.45)",
        svg_emblem=_SVG_WARNING_EMBLEM,
    ),
    QMessageBox.Icon.Critical: _MessageTheme(
        badge_text="KESALAHAN KRITIS",
        accent_start="#F43F5E",
        accent_mid="#EC4899",
        accent_end="#F59E0B",
        glow_color="#F43F5E",
        border_rgba="rgba(244, 63, 94, 0.42)",
        card_end_bg="#211224",
        badge_bg_rgba="rgba(244, 63, 94, 0.15)",
        badge_border_rgba="rgba(251, 113, 133, 0.45)",
        badge_text_color="#FDA4AF",
        dot_color="#FB7185",
        primary_btn_start="#F43F5E",
        primary_btn_mid="#E11D48",
        primary_btn_end="#DB2777",
        primary_btn_hover_start="#FB7185",
        primary_btn_hover_mid="#F43F5E",
        primary_btn_hover_end="#EC4899",
        primary_btn_pressed="#BE123C",
        primary_btn_text="#FFFFFF",
        primary_btn_border="rgba(253, 164, 175, 0.48)",
        svg_emblem=_SVG_CRITICAL_EMBLEM,
    ),
    QMessageBox.Icon.Question: _MessageTheme(
        badge_text="KONFIRMASI",
        accent_start="#34D399",
        accent_mid="#14B8A6",
        accent_end="#38BDF8",
        glow_color="#14B8A6",
        border_rgba="rgba(20, 184, 166, 0.40)",
        card_end_bg="#0F222A",
        badge_bg_rgba="rgba(20, 184, 166, 0.15)",
        badge_border_rgba="rgba(52, 211, 153, 0.44)",
        badge_text_color="#6EE7B7",
        dot_color="#34D399",
        primary_btn_start="#10B981",
        primary_btn_mid="#14B8A6",
        primary_btn_end="#0EA5E9",
        primary_btn_hover_start="#34D399",
        primary_btn_hover_mid="#2DD4BF",
        primary_btn_hover_end="#38BDF8",
        primary_btn_pressed="#0F766E",
        primary_btn_text="#FFFFFF",
        primary_btn_border="rgba(110, 231, 183, 0.46)",
        svg_emblem=_SVG_QUESTION_EMBLEM,
    ),
    QMessageBox.Icon.NoIcon: _MessageTheme(
        badge_text="PESAN",
        accent_start="#818CF8",
        accent_mid="#A855F7",
        accent_end="#22D3EE",
        glow_color="#818CF8",
        border_rgba="rgba(129, 140, 248, 0.38)",
        card_end_bg="#181533",
        badge_bg_rgba="rgba(129, 140, 248, 0.15)",
        badge_border_rgba="rgba(167, 139, 250, 0.44)",
        badge_text_color="#C4B5FD",
        dot_color="#A78BFA",
        primary_btn_start="#6366F1",
        primary_btn_mid="#8B5CF6",
        primary_btn_end="#06B6D4",
        primary_btn_hover_start="#818CF8",
        primary_btn_hover_mid="#A78BFA",
        primary_btn_hover_end="#22D3EE",
        primary_btn_pressed="#4F46E5",
        primary_btn_text="#FFFFFF",
        primary_btn_border="rgba(196, 181, 253, 0.46)",
        svg_emblem=_SVG_NEUTRAL_EMBLEM,
    ),
}

_ICON_TO_SOUND_PRESET: dict[QMessageBox.Icon, MessageSoundPreset] = {
    QMessageBox.Icon.Information: MessageSoundPreset.INFO,
    QMessageBox.Icon.Warning: MessageSoundPreset.WARNING,
    QMessageBox.Icon.Critical: MessageSoundPreset.CRITICAL,
    QMessageBox.Icon.Question: MessageSoundPreset.QUESTION,
    QMessageBox.Icon.NoIcon: MessageSoundPreset.DEFAULT,
}

_STANDARD_BUTTON_ORDER: tuple[QMessageBox.StandardButton, ...] = (
    QMessageBox.StandardButton.Help,
    QMessageBox.StandardButton.Reset,
    QMessageBox.StandardButton.RestoreDefaults,
    QMessageBox.StandardButton.Apply,
    QMessageBox.StandardButton.Discard,
    QMessageBox.StandardButton.NoToAll,
    QMessageBox.StandardButton.No,
    QMessageBox.StandardButton.Cancel,
    QMessageBox.StandardButton.Close,
    QMessageBox.StandardButton.Abort,
    QMessageBox.StandardButton.Ignore,
    QMessageBox.StandardButton.Retry,
    QMessageBox.StandardButton.Open,
    QMessageBox.StandardButton.SaveAll,
    QMessageBox.StandardButton.Save,
    QMessageBox.StandardButton.YesToAll,
    QMessageBox.StandardButton.Yes,
    QMessageBox.StandardButton.Ok,
)

_STANDARD_BUTTON_LABELS: dict[QMessageBox.StandardButton, str] = {
    QMessageBox.StandardButton.Ok: "OK",
    QMessageBox.StandardButton.Open: "Buka",
    QMessageBox.StandardButton.Save: "Simpan",
    QMessageBox.StandardButton.Cancel: "Batal",
    QMessageBox.StandardButton.Close: "Tutup",
    QMessageBox.StandardButton.Discard: "Buang",
    QMessageBox.StandardButton.Apply: "Terapkan",
    QMessageBox.StandardButton.Reset: "Reset",
    QMessageBox.StandardButton.RestoreDefaults: "Pulihkan Default",
    QMessageBox.StandardButton.Help: "Bantuan",
    QMessageBox.StandardButton.SaveAll: "Simpan Semua",
    QMessageBox.StandardButton.Yes: "Ya",
    QMessageBox.StandardButton.YesToAll: "Ya Semua",
    QMessageBox.StandardButton.No: "Tidak",
    QMessageBox.StandardButton.NoToAll: "Tidak Semua",
    QMessageBox.StandardButton.Abort: "Hentikan",
    QMessageBox.StandardButton.Retry: "Coba Lagi",
    QMessageBox.StandardButton.Ignore: "Abaikan",
}

_STANDARD_BUTTON_ROLES: dict[QMessageBox.StandardButton, QMessageBox.ButtonRole] = {
    QMessageBox.StandardButton.Ok: QMessageBox.ButtonRole.AcceptRole,
    QMessageBox.StandardButton.Open: QMessageBox.ButtonRole.AcceptRole,
    QMessageBox.StandardButton.Save: QMessageBox.ButtonRole.AcceptRole,
    QMessageBox.StandardButton.SaveAll: QMessageBox.ButtonRole.AcceptRole,
    QMessageBox.StandardButton.Retry: QMessageBox.ButtonRole.AcceptRole,
    QMessageBox.StandardButton.Ignore: QMessageBox.ButtonRole.AcceptRole,
    QMessageBox.StandardButton.Cancel: QMessageBox.ButtonRole.RejectRole,
    QMessageBox.StandardButton.Close: QMessageBox.ButtonRole.RejectRole,
    QMessageBox.StandardButton.Abort: QMessageBox.ButtonRole.RejectRole,
    QMessageBox.StandardButton.Discard: QMessageBox.ButtonRole.DestructiveRole,
    QMessageBox.StandardButton.Apply: QMessageBox.ButtonRole.ApplyRole,
    QMessageBox.StandardButton.Reset: QMessageBox.ButtonRole.ResetRole,
    QMessageBox.StandardButton.RestoreDefaults: QMessageBox.ButtonRole.ResetRole,
    QMessageBox.StandardButton.Help: QMessageBox.ButtonRole.HelpRole,
    QMessageBox.StandardButton.Yes: QMessageBox.ButtonRole.YesRole,
    QMessageBox.StandardButton.YesToAll: QMessageBox.ButtonRole.YesRole,
    QMessageBox.StandardButton.No: QMessageBox.ButtonRole.NoRole,
    QMessageBox.StandardButton.NoToAll: QMessageBox.ButtonRole.NoRole,
}

_DEFAULT_TITLEBAR_CONFIG: DialogTitleBarConfig = DialogTitleBarConfig(
    titlebar_color="#0D1426",
    title_text_color="#E2E8F0",
    close_btn_color="transparent",
    close_btn_text_color="#CBD5E1",
    close_btn_hover_color="#E11D48",
    close_btn_pressed_color="#BE123C",
    border_color="#1E293B",
    background_color="#080E1D",
    height=36,
)


def _play_system_sound(preset: MessageSoundPreset, icon: QMessageBox.Icon) -> None:
    """Memutar efek suara sistem non-blocking berdasarkan preset dan ikon pesan.

    Args:
        preset: Preset suara yang dipilih oleh pemanggil.
        icon: Ikon pesan aktif untuk menentukan suara saat preset bernilai AUTO.
    """
    if preset == MessageSoundPreset.NONE:
        return

    resolved = (
        _ICON_TO_SOUND_PRESET.get(icon, MessageSoundPreset.DEFAULT)
        if preset == MessageSoundPreset.AUTO
        else preset
    )

    if resolved == MessageSoundPreset.BEEP:
        QApplication.beep()
        return

    if sys.platform == "win32":
        import winsound

        win_sound_map: dict[MessageSoundPreset, int] = {
            MessageSoundPreset.INFO: winsound.MB_ICONASTERISK,
            MessageSoundPreset.WARNING: winsound.MB_ICONEXCLAMATION,
            MessageSoundPreset.CRITICAL: winsound.MB_ICONHAND,
            MessageSoundPreset.QUESTION: winsound.MB_ICONQUESTION,
            MessageSoundPreset.DEFAULT: winsound.MB_OK,
        }
        sound_flag = win_sound_map.get(resolved, winsound.MB_OK)
        try:
            winsound.MessageBeep(sound_flag)
            return
        except RuntimeError:
            QApplication.beep()
            return

    QApplication.beep()


class CustomMessageBox(CustomDialog):
    """Pengganti drop-in QMessageBox PySide6 bergaya neon dan gradasi modern.

    Menggunakan title bar frameless dari CustomDialog serta menyediakan API
    lengkap yang kompatibel dengan QMessageBox, termasuk metode statis
    information, warning, critical, question, about, aboutQt, tombol standar,
    tombol kustom, teks informatif, teks detail yang dapat dilipat, checkbox,
    animasi fade-in halus, dan preset suara sistem.

    Attributes:
        buttonClicked: Sinyal yang dipancarkan saat salah satu tombol ditekan.
    """

    Icon = QMessageBox.Icon
    StandardButton = QMessageBox.StandardButton
    ButtonRole = QMessageBox.ButtonRole
    SoundPreset = MessageSoundPreset

    DEFAULT_FADE_IN_ENABLED: bool = True
    DEFAULT_FADE_IN_DURATION_MS: int = 180
    DEFAULT_SOUND_PRESET: MessageSoundPreset = MessageSoundPreset.AUTO

    buttonClicked = Signal(QAbstractButton)

    @overload
    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        titlebar_config: DialogTitleBarConfig | None = None,
        fade_in: bool | None = None,
        fade_duration_ms: int | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        icon: QMessageBox.Icon,
        title: str,
        text: str,
        buttons: QMessageBox.StandardButton = QMessageBox.StandardButton.NoButton,
        parent: QWidget | None = None,
        flags: Qt.WindowType | None = None,
        *,
        titlebar_config: DialogTitleBarConfig | None = None,
        fade_in: bool | None = None,
        fade_duration_ms: int | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> None: ...

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Menginisialisasi CustomMessageBox dengan konfigurasi penuh QMessageBox.

        Mendukung dua bentuk pemanggilan sesuai overload QMessageBox:
            1. ``CustomMessageBox(parent=None, *, titlebar_config=None, fade_in=None,
               fade_duration_ms=None, sound_preset=None)``
            2. ``CustomMessageBox(icon, title, text, buttons=NoButton, parent=None,
               flags=None, *, titlebar_config=None, fade_in=None,
               fade_duration_ms=None, sound_preset=None)``
        """
        titlebar_config: DialogTitleBarConfig | None = kwargs.pop(
            "titlebar_config", None
        )
        fade_in: bool | None = kwargs.pop("fade_in", None)
        fade_duration_ms: int | None = kwargs.pop("fade_duration_ms", None)
        sound_preset: MessageSoundPreset | None = kwargs.pop("sound_preset", None)
        flags: Qt.WindowType | None = kwargs.pop("flags", None)
        kw_parent: QWidget | None = kwargs.pop("parent", None)
        buttons: QMessageBox.StandardButton = kwargs.pop(
            "buttons",
            QMessageBox.StandardButton.NoButton,
        )
        text: str = kwargs.pop("text", "")
        title: str = kwargs.pop("title", "")
        kw_icon: QMessageBox.Icon | None = kwargs.pop("icon", None)

        if kwargs:
            unexpected = ", ".join(sorted(kwargs))
            raise TypeError(
                f"CustomMessageBox() got unexpected keyword argument(s): {unexpected}"
            )

        if len(args) > 6:
            raise TypeError(
                f"CustomMessageBox() takes at most 6 positional arguments ({len(args)} given)"
            )

        resolved_icon: QMessageBox.Icon = (
            kw_icon
            if isinstance(kw_icon, QMessageBox.Icon)
            else QMessageBox.Icon.NoIcon
        )
        resolved_parent: QWidget | None = kw_parent

        if len(args) == 1:
            first_arg = args[0]
            if isinstance(first_arg, QMessageBox.Icon):
                resolved_icon = first_arg
            elif isinstance(first_arg, QWidget) or first_arg is None:
                resolved_parent = first_arg
        elif len(args) >= 2:
            first_arg = args[0]
            if isinstance(first_arg, QMessageBox.Icon):
                resolved_icon = first_arg
            elif isinstance(first_arg, QWidget):
                resolved_parent = first_arg

            title = str(args[1])
            if len(args) >= 3:
                text = str(args[2])
            if len(args) >= 4:
                buttons = args[3]
            if len(args) >= 5:
                resolved_parent = args[4]
            if len(args) >= 6:
                flags = args[5]

        super().__init__(
            parent=resolved_parent,
            flags=flags,
            titlebar_config=titlebar_config or _DEFAULT_TITLEBAR_CONFIG,
        )

        self._icon: QMessageBox.Icon = resolved_icon
        self._custom_pixmap: QPixmap | None = None
        self._text: str = ""
        self._informative_text: str = ""
        self._detailed_text: str = ""
        self._details_expanded: bool = False
        self._text_format: Qt.TextFormat = Qt.TextFormat.AutoText
        self._text_interaction_flags: Qt.TextInteractionFlag = (
            Qt.TextInteractionFlag.TextBrowserInteraction
        )

        self._fade_in_enabled: bool = (
            self.DEFAULT_FADE_IN_ENABLED if fade_in is None else fade_in
        )
        self._fade_duration_ms: int = max(
            0,
            self.DEFAULT_FADE_IN_DURATION_MS
            if fade_duration_ms is None
            else fade_duration_ms,
        )
        self._sound_preset: MessageSoundPreset = (
            self.DEFAULT_SOUND_PRESET if sound_preset is None else sound_preset
        )
        self._fade_animation: QPropertyAnimation = QPropertyAnimation(
            self,
            b"windowOpacity",
            self,
        )
        self._fade_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._standard_buttons_mask: QMessageBox.StandardButton = (
            QMessageBox.StandardButton.NoButton
        )
        self._buttons_list: list[QAbstractButton] = []
        self._button_roles: dict[QAbstractButton, QMessageBox.ButtonRole] = {}
        self._button_to_standard: dict[QAbstractButton, QMessageBox.StandardButton] = {}
        self._standard_to_button: dict[QMessageBox.StandardButton, QPushButton] = {}
        self._default_button: QPushButton | None = None
        self._escape_button: QAbstractButton | None = None
        self._clicked_button: QAbstractButton | None = None
        self._checkbox: QCheckBox | None = None

        self._card_frame: QFrame
        self._card_shadow: QGraphicsDropShadowEffect
        self._accent_bar: QFrame
        self._emblem_label: QLabel
        self._badge_pill: QFrame
        self._pulse_dot_label: QLabel
        self._badge_label: QLabel
        self._message_label: QLabel
        self._informative_label: QLabel
        self._checkbox_container: QWidget
        self._checkbox_layout: QVBoxLayout
        self._details_container: QFrame
        self._details_edit: QPlainTextEdit
        self._details_toggle_btn: QPushButton
        self._button_row_layout: QHBoxLayout

        self.setMinimumWidth(420)
        self.setMaximumWidth(640)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

        self._setup_ui()
        self._apply_theme()

        if title:
            self.setWindowTitle(title)
        if text:
            self.setText(text)
        if buttons != QMessageBox.StandardButton.NoButton:
            self.setStandardButtons(buttons)

    def _setup_ui(self) -> None:
        """Menyusun tata letak kartu pesan neon, area detail, dan baris tombol."""
        content = self.content_widget
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 18, 20, 18)
        main_layout.setSpacing(14)

        self._card_frame = QFrame(content)
        self._card_frame.setObjectName("messageCard")
        self._card_frame.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._card_shadow = QGraphicsDropShadowEffect(self._card_frame)
        self._card_shadow.setBlurRadius(34)
        self._card_shadow.setOffset(0, 8)
        self._card_frame.setGraphicsEffect(self._card_shadow)

        card_layout = QVBoxLayout(self._card_frame)
        card_layout.setContentsMargins(18, 14, 18, 18)
        card_layout.setSpacing(14)

        self._accent_bar = QFrame(self._card_frame)
        self._accent_bar.setObjectName("neonAccentBar")
        self._accent_bar.setFixedHeight(3)

        body_row = QHBoxLayout()
        body_row.setContentsMargins(0, 2, 0, 0)
        body_row.setSpacing(16)

        self._emblem_label = QLabel(self._card_frame)
        self._emblem_label.setObjectName("messageEmblem")
        self._emblem_label.setFixedSize(QSize(52, 52))
        self._emblem_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(7)

        self._badge_pill = QFrame(self._card_frame)
        self._badge_pill.setObjectName("statusBadgePill")
        badge_layout = QHBoxLayout(self._badge_pill)
        badge_layout.setContentsMargins(9, 3, 10, 3)
        badge_layout.setSpacing(5)

        self._pulse_dot_label = QLabel(self._badge_pill)
        self._pulse_dot_label.setObjectName("pulseDotLabel")
        self._pulse_dot_label.setFixedSize(QSize(10, 10))

        self._badge_label = QLabel(self._badge_pill)
        self._badge_label.setObjectName("statusBadgeLabel")

        badge_layout.addWidget(self._pulse_dot_label)
        badge_layout.addWidget(self._badge_label)

        self._message_label = QLabel(self._card_frame)
        self._message_label.setObjectName("messageTextLabel")
        self._message_label.setWordWrap(True)
        self._message_label.setTextFormat(self._text_format)
        self._message_label.setTextInteractionFlags(self._text_interaction_flags)

        self._informative_label = QLabel(self._card_frame)
        self._informative_label.setObjectName("informativeTextLabel")
        self._informative_label.setWordWrap(True)
        self._informative_label.setTextFormat(self._text_format)
        self._informative_label.setTextInteractionFlags(self._text_interaction_flags)
        self._informative_label.hide()

        self._checkbox_container = QWidget(self._card_frame)
        self._checkbox_container.setObjectName("checkboxContainer")
        self._checkbox_layout = QVBoxLayout(self._checkbox_container)
        self._checkbox_layout.setContentsMargins(0, 6, 0, 0)
        self._checkbox_layout.setSpacing(0)
        self._checkbox_container.hide()

        text_col.addWidget(self._badge_pill, 0, Qt.AlignmentFlag.AlignLeft)
        text_col.addWidget(self._message_label)
        text_col.addWidget(self._informative_label)
        text_col.addWidget(self._checkbox_container)

        body_row.addWidget(self._emblem_label, 0, Qt.AlignmentFlag.AlignTop)
        body_row.addLayout(text_col, 1)

        card_layout.addWidget(self._accent_bar)
        card_layout.addLayout(body_row)

        self._details_container = QFrame(content)
        self._details_container.setObjectName("detailsContainer")
        details_layout = QVBoxLayout(self._details_container)
        details_layout.setContentsMargins(12, 10, 12, 12)
        details_layout.setSpacing(6)

        details_caption = QLabel("DETAIL PESAN", self._details_container)
        details_caption.setObjectName("detailsCaptionLabel")

        self._details_edit = QPlainTextEdit(self._details_container)
        self._details_edit.setObjectName("detailsPlainText")
        self._details_edit.setReadOnly(True)
        self._details_edit.setFixedHeight(130)

        details_layout.addWidget(details_caption)
        details_layout.addWidget(self._details_edit)
        self._details_container.hide()

        footer_row = QHBoxLayout()
        footer_row.setContentsMargins(0, 2, 0, 0)
        footer_row.setSpacing(10)

        self._details_toggle_btn = QPushButton("Lihat Detail", content)
        self._details_toggle_btn.setObjectName("detailsToggleButton")
        self._details_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._details_toggle_btn.setMinimumHeight(36)
        self._details_toggle_btn.clicked.connect(self._toggle_details)
        self._details_toggle_btn.hide()

        self._button_row_layout = QHBoxLayout()
        self._button_row_layout.setContentsMargins(0, 0, 0, 0)
        self._button_row_layout.setSpacing(10)

        footer_row.addWidget(self._details_toggle_btn, 0, Qt.AlignmentFlag.AlignLeft)
        footer_row.addStretch(1)
        footer_row.addLayout(self._button_row_layout)

        main_layout.addWidget(self._card_frame)
        main_layout.addWidget(self._details_container)
        main_layout.addLayout(footer_row)

        self.setLayout(main_layout)

    def _active_theme(self) -> _MessageTheme:
        """Mengembalikan tema visual neon yang sesuai dengan ikon aktif.

        Returns:
            Instance _MessageTheme untuk tipe pesan yang sedang aktif.
        """
        return _THEMES.get(self._icon, _THEMES[QMessageBox.Icon.NoIcon])

    def _apply_theme(self) -> None:
        """Menerapkan warna neon, gradasi, bayangan, dan emblem sesuai tipe pesan."""
        theme = self._active_theme()
        dpr = max(1.0, self.devicePixelRatioF())

        glow = QColor(theme.glow_color)
        glow.setAlpha(48)
        self._card_shadow.setColor(glow)

        self._badge_label.setText(theme.badge_text)
        dot_svg = _SVG_PULSE_DOT.replace("{color}", theme.dot_color)
        self._pulse_dot_label.setPixmap(render_svg_pixmap(dot_svg, size=10, dpr=dpr))

        self._update_emblem_display(theme, dpr)

        self.content_widget.setStyleSheet(
            f"""
            QWidget#CustomDialogContent {{
                background-color: #080E1D;
                color: #F1F5F9;
                font-family: "Segoe UI", "Inter", sans-serif;
                font-size: 13px;
            }}
            QFrame#messageCard {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0F172A,
                    stop:0.58 #131B31,
                    stop:1 {theme.card_end_bg}
                );
                border: 1px solid {theme.border_rgba};
                border-radius: 14px;
            }}
            QFrame#neonAccentBar {{
                border: none;
                border-radius: 1px;
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {theme.accent_start},
                    stop:0.52 {theme.accent_mid},
                    stop:1 {theme.accent_end}
                );
            }}
            QLabel#messageEmblem {{
                background: transparent;
                border: none;
            }}
            QFrame#statusBadgePill {{
                background-color: {theme.badge_bg_rgba};
                border: 1px solid {theme.badge_border_rgba};
                border-radius: 10px;
            }}
            QLabel#pulseDotLabel {{
                background: transparent;
                border: none;
            }}
            QLabel#statusBadgeLabel {{
                color: {theme.badge_text_color};
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.8px;
                background: transparent;
                border: none;
            }}
            QLabel#messageTextLabel {{
                color: #F8FAFC;
                font-size: 14px;
                font-weight: 600;
                background: transparent;
                border: none;
            }}
            QLabel#informativeTextLabel {{
                color: #94A3B8;
                font-size: 12px;
                font-weight: 400;
                background: transparent;
                border: none;
            }}
            QWidget#checkboxContainer {{
                background: transparent;
            }}
            QWidget#checkboxContainer QCheckBox {{
                color: #CBD5E1;
                font-size: 12px;
                spacing: 8px;
                background: transparent;
            }}
            QWidget#checkboxContainer QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid {theme.badge_border_rgba};
                background-color: #0B1120;
            }}
            QWidget#checkboxContainer QCheckBox::indicator:checked {{
                background-color: {theme.accent_mid};
                border-color: {theme.accent_start};
            }}
            QFrame#detailsContainer {{
                background-color: #0B1120;
                border: 1px solid {theme.border_rgba};
                border-radius: 12px;
            }}
            QLabel#detailsCaptionLabel {{
                color: {theme.badge_text_color};
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.8px;
                background: transparent;
                border: none;
            }}
            QPlainTextEdit#detailsPlainText {{
                background-color: #070C18;
                color: #CBD5E1;
                border: 1px solid rgba(148, 163, 184, 0.18);
                border-radius: 8px;
                padding: 8px;
                font-family: "Cascadia Code", "Consolas", monospace;
                font-size: 11px;
                selection-background-color: {theme.accent_mid};
                selection-color: #FFFFFF;
            }}
            QPushButton#detailsToggleButton {{
                background-color: rgba(15, 23, 42, 0.85);
                color: {theme.badge_text_color};
                border: 1px solid {theme.badge_border_rgba};
                border-radius: 9px;
                padding: 0px 14px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#detailsToggleButton:hover {{
                background-color: {theme.badge_bg_rgba};
                color: #FFFFFF;
            }}
            QPushButton[btnVariant="secondary"] {{
                background-color: rgba(30, 41, 59, 0.82);
                color: #E2E8F0;
                border: 1px solid rgba(148, 163, 184, 0.28);
                border-radius: 10px;
                padding: 0px 18px;
                font-size: 12px;
                font-weight: 600;
                min-height: 38px;
                min-width: 92px;
            }}
            QPushButton[btnVariant="secondary"]:hover {{
                background-color: rgba(56, 189, 248, 0.14);
                border: 1px solid rgba(56, 189, 248, 0.48);
                color: #E0F2FE;
            }}
            QPushButton[btnVariant="secondary"]:pressed {{
                background-color: rgba(56, 189, 248, 0.24);
            }}
            QPushButton[btnVariant="primary"] {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {theme.primary_btn_start},
                    stop:0.55 {theme.primary_btn_mid},
                    stop:1 {theme.primary_btn_end}
                );
                color: {theme.primary_btn_text};
                border: 1px solid {theme.primary_btn_border};
                border-radius: 10px;
                padding: 0px 20px;
                font-size: 12px;
                font-weight: 700;
                min-height: 38px;
                min-width: 98px;
            }}
            QPushButton[btnVariant="primary"]:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {theme.primary_btn_hover_start},
                    stop:0.55 {theme.primary_btn_hover_mid},
                    stop:1 {theme.primary_btn_hover_end}
                );
                border: 1px solid rgba(255, 255, 255, 0.55);
            }}
            QPushButton[btnVariant="primary"]:pressed {{
                background-color: {theme.primary_btn_pressed};
            }}
            QPushButton[btnVariant="danger"] {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #F43F5E,
                    stop:0.55 #E11D48,
                    stop:1 #DB2777
                );
                color: #FFFFFF;
                border: 1px solid rgba(253, 164, 175, 0.45);
                border-radius: 10px;
                padding: 0px 20px;
                font-size: 12px;
                font-weight: 700;
                min-height: 38px;
                min-width: 98px;
            }}
            QPushButton[btnVariant="danger"]:hover {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FB7185,
                    stop:0.55 #F43F5E,
                    stop:1 #EC4899
                );
                border: 1px solid rgba(254, 205, 211, 0.70);
            }}
            QPushButton[btnVariant="danger"]:pressed {{
                background-color: #BE123C;
            }}
            """
        )

        self._refresh_button_styles()
        style = self.content_widget.style()
        if style is not None:
            style.unpolish(self.content_widget)
            style.polish(self.content_widget)

    def _update_emblem_display(self, theme: _MessageTheme, dpr: float) -> None:
        """Memperbarui tampilan ikon emblem kustom atau SVG bawaan tema.

        Args:
            theme: Konfigurasi tema aktif.
            dpr: Faktor device-pixel-ratio layar saat ini.
        """
        if self._custom_pixmap is not None and not self._custom_pixmap.isNull():
            scaled = self._custom_pixmap.scaled(
                52,
                52,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._emblem_label.setPixmap(scaled)
            self._emblem_label.show()
            return

        if self._icon == QMessageBox.Icon.NoIcon:
            self._emblem_label.clear()
            self._emblem_label.hide()
            return

        self._emblem_label.setPixmap(
            render_svg_pixmap(theme.svg_emblem, size=52, dpr=dpr)
        )
        self._emblem_label.show()

    def _resolve_button_variant(self, button: QAbstractButton) -> str:
        """Menentukan varian gaya tombol berdasarkan peran dan status default.

        Args:
            button: Tombol yang akan ditentukan gaya visualnya.

        Returns:
            Nama varian gaya tombol ('primary', 'danger', atau 'secondary').
        """
        role = self._button_roles.get(button, QMessageBox.ButtonRole.InvalidRole)
        if role == QMessageBox.ButtonRole.DestructiveRole:
            return "danger"
        if button is self._default_button:
            return "primary"
        if role in (
            QMessageBox.ButtonRole.AcceptRole,
            QMessageBox.ButtonRole.YesRole,
            QMessageBox.ButtonRole.ApplyRole,
        ):
            return "primary"
        return "secondary"

    def _refresh_button_styles(self) -> None:
        """Memperbarui properti gaya dinamis seluruh tombol aksi pada footer."""
        for btn in self._buttons_list:
            variant = self._resolve_button_variant(btn)
            btn.setProperty("btnVariant", variant)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            style = btn.style()
            if style is not None:
                style.unpolish(btn)
                style.polish(btn)

    def _toggle_details(self) -> None:
        """Membuka atau melipat panel teks detail tambahan."""
        self._details_expanded = not self._details_expanded
        self._details_container.setVisible(self._details_expanded)
        self._details_toggle_btn.setText(
            "Sembunyikan Detail" if self._details_expanded else "Lihat Detail"
        )
        self.adjustSize()

    def _clear_button_layout(self) -> None:
        """Menghapus seluruh item tombol dari layout baris tombol tanpa memusnahkannya."""
        while self._button_row_layout.count() > 0:
            item = self._button_row_layout.takeAt(0)
            if item is not None:
                widget = item.widget()
                if widget is not None:
                    widget.setParent(self.content_widget)

    def _rebuild_button_layout(self) -> None:
        """Menyusun ulang posisi seluruh tombol pada footer secara rapi."""
        self._clear_button_layout()
        for btn in self._buttons_list:
            self._button_row_layout.addWidget(btn)
        self._refresh_button_styles()

    def _on_action_button_clicked(
        self,
        button: QAbstractButton,
        _checked: bool = False,
    ) -> None:
        """Menangani klik tombol aksi, memancarkan sinyal, dan menyelesaikan dialog.

        Args:
            button: Tombol yang baru saja ditekan oleh pengguna.
            _checked: Status toggle bawaan sinyal clicked yang diabaikan.
        """
        self._clicked_button = button
        self.buttonClicked.emit(button)

        role = self._button_roles.get(button, QMessageBox.ButtonRole.InvalidRole)
        if role == QMessageBox.ButtonRole.HelpRole:
            return

        std_btn = self._button_to_standard.get(button)
        if std_btn is not None:
            self.done(int(std_btn))
            return

        if button in self._buttons_list:
            self.done(self._buttons_list.index(button))
            return

        self.done(int(QDialog.DialogCode.Accepted))

    def _resolve_escape_button(self) -> QAbstractButton | None:
        """Menentukan tombol yang dipicu saat tombol Escape atau tutup ditekan.

        Returns:
            Tombol escape yang valid, atau None jika tidak ada tombol tersedia.
        """
        if (
            self._escape_button is not None
            and self._escape_button in self._buttons_list
        ):
            return self._escape_button

        preferred_std = (
            QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Close,
            QMessageBox.StandardButton.Abort,
        )
        for std_btn in preferred_std:
            btn = self._standard_to_button.get(std_btn)
            if btn is not None:
                return btn

        for candidate in self._buttons_list:
            role = self._button_roles.get(candidate, QMessageBox.ButtonRole.InvalidRole)
            if role in (
                QMessageBox.ButtonRole.RejectRole,
                QMessageBox.ButtonRole.NoRole,
            ):
                return candidate

        if len(self._buttons_list) == 1:
            return self._buttons_list[0]

        return None

    def _start_fade_in(self) -> None:
        """Menjalankan animasi fade-in opasitas jendela dari transparan ke solid."""
        self._fade_animation.stop()
        if not self._fade_in_enabled or self._fade_duration_ms <= 0:
            self.setWindowOpacity(1.0)
            return

        self.setWindowOpacity(0.0)
        self._fade_animation.setDuration(self._fade_duration_ms)
        self._fade_animation.setStartValue(0.0)
        self._fade_animation.setEndValue(1.0)
        self._fade_animation.start()

    def setFadeInEnabled(self, enabled: bool) -> None:
        """Mengaktifkan atau menonaktifkan animasi fade-in saat dialog muncul.

        Args:
            enabled: True untuk mengaktifkan fade-in, False untuk tampil instan.
        """
        self._fade_in_enabled = enabled

    def isFadeInEnabled(self) -> bool:
        """Mengembalikan status aktif animasi fade-in.

        Returns:
            True jika animasi fade-in aktif, False jika dinonaktifkan.
        """
        return self._fade_in_enabled

    def setFadeInDuration(self, duration_ms: int) -> None:
        """Menetapkan durasi animasi fade-in dalam milidetik.

        Args:
            duration_ms: Lama durasi animasi dalam milidetik (minimal 0).
        """
        self._fade_duration_ms = max(0, duration_ms)

    def fadeInDuration(self) -> int:
        """Mengembalikan durasi animasi fade-in saat ini dalam milidetik.

        Returns:
            Durasi animasi fade-in dalam milidetik.
        """
        return self._fade_duration_ms

    def setSoundPreset(self, preset: MessageSoundPreset) -> None:
        """Menetapkan preset suara yang diputar saat dialog ditampilkan.

        Args:
            preset: Enum MessageSoundPreset yang diinginkan.
        """
        self._sound_preset = preset

    def soundPreset(self) -> MessageSoundPreset:
        """Mengembalikan preset suara notifikasi yang sedang aktif.

        Returns:
            Enum MessageSoundPreset saat ini.
        """
        return self._sound_preset

    def setIcon(self, icon: QMessageBox.Icon) -> None:
        """Menetapkan ikon standar pesan dan menyelaraskan tema warna neon.

        Args:
            icon: Enum QMessageBox.Icon yang menentukan tipe pesan.
        """
        self._icon = icon
        self._custom_pixmap = None
        self._apply_theme()

    def icon(self) -> QMessageBox.Icon:
        """Mengembalikan enum ikon pesan yang sedang aktif.

        Returns:
            Nilai QMessageBox.Icon saat ini.
        """
        return self._icon

    def setIconPixmap(self, pixmap: QPixmap) -> None:
        """Menetapkan gambar pixmap kustom sebagai ikon utama pesan.

        Args:
            pixmap: Objek QPixmap kustom yang akan ditampilkan.
        """
        self._custom_pixmap = pixmap
        self._apply_theme()

    def iconPixmap(self) -> QPixmap:
        """Mengembalikan objek pixmap ikon yang sedang ditampilkan.

        Returns:
            Objek QPixmap aktif atau pixmap kosong bila tidak tersedia.
        """
        if self._custom_pixmap is not None:
            return self._custom_pixmap
        current = self._emblem_label.pixmap()
        return current if not current.isNull() else QPixmap()

    def setText(self, text: str) -> None:
        """Menetapkan teks pesan utama pada badan dialog.

        Args:
            text: Teks pesan utama yang akan ditampilkan.
        """
        self._text = text
        self._message_label.setText(text)

    def text(self) -> str:
        """Mengembalikan teks pesan utama saat ini.

        Returns:
            String teks pesan utama.
        """
        return self._text

    def setInformativeText(self, text: str) -> None:
        """Menetapkan teks penjelasan tambahan di bawah pesan utama.

        Args:
            text: Teks informatif tambahan; string kosong akan menyembunyikan label.
        """
        self._informative_text = text
        self._informative_label.setText(text)
        self._informative_label.setVisible(bool(text))

    def informativeText(self) -> str:
        """Mengembalikan teks informatif tambahan saat ini.

        Returns:
            String teks informatif.
        """
        return self._informative_text

    def setDetailedText(self, text: str) -> None:
        """Menetapkan teks detail teknis yang dapat dibuka atau dilipat pengguna.

        Args:
            text: Teks detail panjang; string kosong menyembunyikan tombol detail.
        """
        self._detailed_text = text
        self._details_edit.setPlainText(text)
        has_details = bool(text)
        self._details_toggle_btn.setVisible(has_details)
        if not has_details:
            self._details_expanded = False
            self._details_container.hide()
            self._details_toggle_btn.setText("Lihat Detail")

    def detailedText(self) -> str:
        """Mengembalikan teks detail yang tersimpan pada dialog.

        Returns:
            String teks detail saat ini.
        """
        return self._detailed_text

    def setCheckBox(self, cb: QCheckBox | None) -> None:
        """Memasang atau menghapus widget QCheckBox opsional di dalam kartu pesan.

        Args:
            cb: Instance QCheckBox yang akan ditampilkan, atau None untuk menghapus.
        """
        if self._checkbox is not None:
            self._checkbox_layout.removeWidget(self._checkbox)
            self._checkbox.setParent(None)
            self._checkbox = None

        if cb is not None:
            cb.setParent(self._checkbox_container)
            cb.setCursor(Qt.CursorShape.PointingHandCursor)
            self._checkbox_layout.addWidget(cb)
            self._checkbox = cb
            self._checkbox_container.show()
        else:
            self._checkbox_container.hide()

    def checkBox(self) -> QCheckBox | None:
        """Mengembalikan instance QCheckBox yang terpasang pada dialog.

        Returns:
            Instance QCheckBox aktif atau None jika belum dipasang.
        """
        return self._checkbox

    def setTextFormat(self, text_format: Qt.TextFormat) -> None:
        """Menetapkan format rendering teks (PlainText, RichText, AutoText, MarkdownText).

        Args:
            text_format: Format teks Qt yang diterapkan pada label pesan.
        """
        self._text_format = text_format
        self._message_label.setTextFormat(text_format)
        self._informative_label.setTextFormat(text_format)

    def textFormat(self) -> Qt.TextFormat:
        """Mengembalikan format teks aktif pada label pesan.

        Returns:
            Nilai Qt.TextFormat saat ini.
        """
        return self._text_format

    def setTextInteractionFlags(self, flags: Qt.TextInteractionFlag) -> None:
        """Menetapkan flag interaksi teks seperti seleksi atau klik tautan.

        Args:
            flags: Kombinasi Qt.TextInteractionFlag.
        """
        self._text_interaction_flags = flags
        self._message_label.setTextInteractionFlags(flags)
        self._informative_label.setTextInteractionFlags(flags)

    def textInteractionFlags(self) -> Qt.TextInteractionFlag:
        """Mengembalikan flag interaksi teks yang sedang diterapkan.

        Returns:
            Kombinasi Qt.TextInteractionFlag saat ini.
        """
        return self._text_interaction_flags

    @overload
    def addButton(
        self,
        button: QAbstractButton,
        role: QMessageBox.ButtonRole,
    ) -> None: ...

    @overload
    def addButton(
        self,
        text: str,
        role: QMessageBox.ButtonRole,
    ) -> QPushButton: ...

    @overload
    def addButton(
        self,
        button: QMessageBox.StandardButton,
    ) -> QPushButton: ...

    def addButton(self, *args: Any, **kwargs: Any) -> Any:
        """Menambahkan tombol standar atau tombol kustom ke baris aksi dialog.

        Mendukung tiga bentuk pemanggilan sesuai overload QMessageBox:
            1. ``addButton(button: QAbstractButton, role: ButtonRole) -> None``
            2. ``addButton(text: str, role: ButtonRole) -> QPushButton``
            3. ``addButton(button: StandardButton) -> QPushButton``
        """
        role: QMessageBox.ButtonRole | None = kwargs.pop("role", None)
        kw_text: str | None = kwargs.pop("text", None)
        kw_button: QAbstractButton | QMessageBox.StandardButton | None = kwargs.pop(
            "button",
            None,
        )
        if kwargs:
            unexpected = ", ".join(sorted(kwargs))
            raise TypeError(
                f"addButton() got unexpected keyword argument(s): {unexpected}"
            )

        if len(args) > 2:
            raise TypeError(
                f"addButton() takes at most 2 positional arguments ({len(args)} given)"
            )

        button_or_text: QAbstractButton | str | QMessageBox.StandardButton
        if len(args) >= 1:
            button_or_text = args[0]
        elif kw_text is not None:
            button_or_text = kw_text
        elif kw_button is not None:
            button_or_text = kw_button
        else:
            raise TypeError("addButton() missing required argument: 'button' or 'text'")

        if len(args) == 2:
            role = args[1]

        if isinstance(button_or_text, QMessageBox.StandardButton):
            if button_or_text == QMessageBox.StandardButton.NoButton:
                return None
            existing = self._standard_to_button.get(button_or_text)
            if existing is not None:
                return existing
            label = _STANDARD_BUTTON_LABELS.get(
                button_or_text, button_or_text.name or "OK"
            )
            std_role = _STANDARD_BUTTON_ROLES.get(
                button_or_text,
                QMessageBox.ButtonRole.AcceptRole,
            )
            push_btn = QPushButton(label, self.content_widget)
            self._register_button(push_btn, std_role, standard_button=button_or_text)
            return push_btn

        if isinstance(button_or_text, str):
            resolved_role = (
                role if role is not None else QMessageBox.ButtonRole.ActionRole
            )
            push_btn = QPushButton(button_or_text, self.content_widget)
            self._register_button(push_btn, resolved_role, standard_button=None)
            return push_btn

        resolved_role = role if role is not None else QMessageBox.ButtonRole.ActionRole
        button_or_text.setParent(self.content_widget)
        self._register_button(button_or_text, resolved_role, standard_button=None)
        return None

    def _register_button(
        self,
        button: QAbstractButton,
        role: QMessageBox.ButtonRole,
        *,
        standard_button: QMessageBox.StandardButton | None,
    ) -> None:
        """Mendaftarkan tombol ke koleksi internal dan menghubungkan sinyal kliknya.

        Args:
            button: Widget tombol yang didaftarkan.
            role: Peran QMessageBox.ButtonRole milik tombol.
            standard_button: Enum StandardButton jika tombol merupakan tombol standar.
        """
        if button not in self._buttons_list:
            self._buttons_list.append(button)
            button.clicked.connect(partial(self._on_action_button_clicked, button))
        self._button_roles[button] = role
        if standard_button is not None and isinstance(button, QPushButton):
            self._button_to_standard[button] = standard_button
            self._standard_to_button[standard_button] = button
            self._standard_buttons_mask |= standard_button

        self._rebuild_button_layout()

    def removeButton(self, button: QAbstractButton) -> None:
        """Menghapus tombol tertentu dari dialog.

        Args:
            button: Instance tombol yang akan dilepas dari baris aksi.
        """
        if button in self._buttons_list:
            self._buttons_list.remove(button)
        self._button_roles.pop(button, None)

        std_btn = self._button_to_standard.pop(button, None)
        if std_btn is not None:
            self._standard_to_button.pop(std_btn, None)
            self._standard_buttons_mask &= ~std_btn

        if self._default_button is button:
            self._default_button = None
        if self._escape_button is button:
            self._escape_button = None

        self._button_row_layout.removeWidget(button)
        button.setParent(None)
        self._rebuild_button_layout()

    def setStandardButtons(self, buttons: QMessageBox.StandardButton) -> None:
        """Mengganti seluruh tombol standar yang tampil pada baris aksi dialog.

        Args:
            buttons: Kombinasi bitwise QMessageBox.StandardButton.
        """
        for existing_btn in list(self._standard_to_button.values()):
            self.removeButton(existing_btn)

        self._standard_buttons_mask = QMessageBox.StandardButton.NoButton
        for std_btn in _STANDARD_BUTTON_ORDER:
            if bool(buttons & std_btn):
                self.addButton(std_btn)

    def standardButtons(self) -> QMessageBox.StandardButton:
        """Mengembalikan mask kombinasi tombol standar yang sedang aktif.

        Returns:
            Kombinasi bitwise QMessageBox.StandardButton.
        """
        return self._standard_buttons_mask

    def standardButton(
        self,
        button: QAbstractButton | None,
    ) -> QMessageBox.StandardButton:
        """Mengembalikan enum StandardButton yang terkait dengan tombol tertentu.

        Args:
            button: Tombol yang ingin diperiksa.

        Returns:
            Nilai QMessageBox.StandardButton, atau NoButton jika bukan tombol standar.
        """
        if button is None:
            return QMessageBox.StandardButton.NoButton
        return self._button_to_standard.get(button, QMessageBox.StandardButton.NoButton)

    def button(self, which: QMessageBox.StandardButton) -> QAbstractButton | None:
        """Mengembalikan widget tombol yang sesuai dengan enum StandardButton.

        Args:
            which: Enum QMessageBox.StandardButton yang dicari.

        Returns:
            Instance QAbstractButton jika ada, atau None jika tidak ditemukan.
        """
        return self._standard_to_button.get(which)

    def buttons(self) -> list[QAbstractButton]:
        """Mengembalikan daftar seluruh tombol yang terpasang pada dialog.

        Returns:
            Salinan daftar QAbstractButton yang terpasang.
        """
        return list(self._buttons_list)

    def buttonRole(
        self,
        button: QAbstractButton | None,
    ) -> QMessageBox.ButtonRole:
        """Mengembalikan peran QMessageBox.ButtonRole milik tombol tertentu.

        Args:
            button: Tombol yang ingin diperiksa perannya.

        Returns:
            Nilai QMessageBox.ButtonRole, atau InvalidRole bila tidak terdaftar.
        """
        if button is None:
            return QMessageBox.ButtonRole.InvalidRole
        return self._button_roles.get(button, QMessageBox.ButtonRole.InvalidRole)

    @overload
    def setDefaultButton(self, button: QPushButton | None) -> None: ...

    @overload
    def setDefaultButton(self, button: QMessageBox.StandardButton) -> None: ...

    def setDefaultButton(
        self,
        button: QPushButton | QMessageBox.StandardButton | None,
    ) -> None:
        """Menetapkan tombol default yang aktif saat pengguna menekan Enter.

        Args:
            button: Instance QPushButton, enum StandardButton, atau None.
        """
        target: QPushButton | None = None
        if isinstance(button, QMessageBox.StandardButton):
            target = self._standard_to_button.get(button)
        elif isinstance(button, QPushButton):
            target = button

        if self._default_button is not None:
            self._default_button.setDefault(False)
            self._default_button.setAutoDefault(False)

        self._default_button = target
        if target is not None:
            target.setAutoDefault(True)
            target.setDefault(True)

        self._refresh_button_styles()

    def defaultButton(self) -> QPushButton | None:
        """Mengembalikan tombol default saat ini.

        Returns:
            Instance QPushButton default, atau None bila belum ditetapkan.
        """
        return self._default_button

    @overload
    def setEscapeButton(self, button: QAbstractButton | None) -> None: ...

    @overload
    def setEscapeButton(self, button: QMessageBox.StandardButton) -> None: ...

    def setEscapeButton(
        self,
        button: QAbstractButton | QMessageBox.StandardButton | None,
    ) -> None:
        """Menetapkan tombol yang dipicu saat Escape atau tombol tutup ditekan.

        Args:
            button: Instance QAbstractButton, enum StandardButton, atau None.
        """
        if isinstance(button, QMessageBox.StandardButton):
            self._escape_button = self._standard_to_button.get(button)
            return
        self._escape_button = button

    def escapeButton(self) -> QAbstractButton | None:
        """Mengembalikan tombol escape yang ditetapkan pada dialog.

        Returns:
            Instance QAbstractButton escape atau None bila menggunakan resolusi otomatis.
        """
        return self._escape_button

    def clickedButton(self) -> QAbstractButton | None:
        """Mengembalikan tombol terakhir yang diklik oleh pengguna.

        Returns:
            Instance QAbstractButton yang diklik, atau None bila belum ada klik.
        """
        return self._clicked_button

    def showEvent(self, event: QShowEvent) -> None:
        """Memutar preset suara dan animasi fade-in ketika dialog pertama kali muncul.

        Args:
            event: Event kemunculan jendela dialog.
        """
        super().showEvent(event)
        if not event.spontaneous():
            _play_system_sound(self._sound_preset, self._icon)
            self._start_fade_in()

    def reject(self) -> None:
        """Menutup dialog melalui perilaku escape button sesuai standar QMessageBox."""
        escape_btn = self._resolve_escape_button()
        if escape_btn is not None:
            self._clicked_button = escape_btn
            std_btn = self._button_to_standard.get(escape_btn)
            if std_btn is not None:
                self.done(int(std_btn))
                return
            if escape_btn in self._buttons_list:
                self.done(self._buttons_list.index(escape_btn))
                return
        self.done(int(QMessageBox.StandardButton.Cancel))

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Menangani tombol Escape dan Enter agar konsisten dengan QMessageBox.

        Args:
            event: Event penekanan tombol papan ketik.
        """
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            event.accept()
            return
        super().keyPressEvent(event)

    def exec(self) -> int:
        """Menampilkan dialog secara modal dan mengembalikan kode tombol terpilih.

        Returns:
            Nilai integer QMessageBox.StandardButton yang dipilih, atau indeks
            tombol kustom bila pengguna menekan tombol non-standar.
        """
        if not self._buttons_list:
            self.setStandardButtons(QMessageBox.StandardButton.Ok)

        if self._default_button is None:
            self._auto_assign_default_button()

        self._clicked_button = None
        self.adjustSize()
        return super().exec()

    def _auto_assign_default_button(self) -> None:
        """Memilih tombol default secara otomatis jika belum ditetapkan secara eksplisit."""
        for btn in self._buttons_list:
            if not isinstance(btn, QPushButton):
                continue
            role = self._button_roles.get(btn, QMessageBox.ButtonRole.InvalidRole)
            if role in (
                QMessageBox.ButtonRole.AcceptRole,
                QMessageBox.ButtonRole.YesRole,
            ):
                self.setDefaultButton(btn)
                return

        for btn in reversed(self._buttons_list):
            if isinstance(btn, QPushButton):
                self.setDefaultButton(btn)
                return

    @classmethod
    def _show_standard_box(
        cls,
        icon: QMessageBox.Icon,
        parent: QWidget | None,
        title: str,
        text: str,
        buttons: QMessageBox.StandardButton,
        default_button: QMessageBox.StandardButton,
        *,
        fade_in: bool | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> QMessageBox.StandardButton:
        """Menjalankan dialog pesan standar dan mengembalikan enum StandardButton.

        Args:
            icon: Tipe ikon pesan QMessageBox.Icon.
            parent: Widget induk opsional.
            title: Judul jendela pada title bar.
            text: Isi pesan utama.
            buttons: Kombinasi tombol standar yang ditampilkan.
            default_button: Tombol default awal yang disorot.
            fade_in: Override opsional untuk animasi fade-in.
            sound_preset: Override opsional untuk preset suara.

        Returns:
            Enum QMessageBox.StandardButton sesuai tombol yang dipilih pengguna.
        """
        effective_buttons = (
            buttons
            if buttons != QMessageBox.StandardButton.NoButton
            else QMessageBox.StandardButton.Ok
        )
        dialog = cls(
            icon,
            title,
            text,
            effective_buttons,
            parent,
            fade_in=fade_in,
            sound_preset=sound_preset,
        )
        if default_button != QMessageBox.StandardButton.NoButton:
            dialog.setDefaultButton(default_button)

        result_code = dialog.exec()
        clicked = dialog.clickedButton()
        std_result = dialog.standardButton(clicked)
        if std_result != QMessageBox.StandardButton.NoButton:
            return std_result

        try:
            return QMessageBox.StandardButton(result_code)
        except ValueError:
            return QMessageBox.StandardButton.NoButton

    @classmethod
    def information(
        cls,
        parent: QWidget | None,
        title: str,
        text: str,
        buttons: QMessageBox.StandardButton = QMessageBox.StandardButton.Ok,
        defaultButton: QMessageBox.StandardButton = QMessageBox.StandardButton.NoButton,
        *,
        fade_in: bool | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> QMessageBox.StandardButton:
        """Menampilkan dialog informasi bertema neon cyan-biru.

        Args:
            parent: Widget induk opsional.
            title: Judul dialog pada title bar.
            text: Pesan informasi yang akan disampaikan.
            buttons: Kombinasi tombol standar yang ditampilkan.
            defaultButton: Tombol default yang disorot.
            fade_in: Override opsional untuk animasi fade-in.
            sound_preset: Override opsional untuk preset suara.

        Returns:
            Enum QMessageBox.StandardButton yang dipilih pengguna.
        """
        return cls._show_standard_box(
            QMessageBox.Icon.Information,
            parent,
            title,
            text,
            buttons,
            defaultButton,
            fade_in=fade_in,
            sound_preset=sound_preset,
        )

    @classmethod
    def warning(
        cls,
        parent: QWidget | None,
        title: str,
        text: str,
        buttons: QMessageBox.StandardButton = QMessageBox.StandardButton.Ok,
        defaultButton: QMessageBox.StandardButton = QMessageBox.StandardButton.NoButton,
        *,
        fade_in: bool | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> QMessageBox.StandardButton:
        """Menampilkan dialog peringatan bertema neon amber-magenta.

        Args:
            parent: Widget induk opsional.
            title: Judul dialog pada title bar.
            text: Pesan peringatan yang akan disampaikan.
            buttons: Kombinasi tombol standar yang ditampilkan.
            defaultButton: Tombol default yang disorot.
            fade_in: Override opsional untuk animasi fade-in.
            sound_preset: Override opsional untuk preset suara.

        Returns:
            Enum QMessageBox.StandardButton yang dipilih pengguna.
        """
        return cls._show_standard_box(
            QMessageBox.Icon.Warning,
            parent,
            title,
            text,
            buttons,
            defaultButton,
            fade_in=fade_in,
            sound_preset=sound_preset,
        )

    @classmethod
    def critical(
        cls,
        parent: QWidget | None,
        title: str,
        text: str,
        buttons: QMessageBox.StandardButton = QMessageBox.StandardButton.Ok,
        defaultButton: QMessageBox.StandardButton = QMessageBox.StandardButton.NoButton,
        *,
        fade_in: bool | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> QMessageBox.StandardButton:
        """Menampilkan dialog kesalahan kritis bertema neon rose-crimson.

        Args:
            parent: Widget induk opsional.
            title: Judul dialog pada title bar.
            text: Pesan kesalahan kritis yang akan disampaikan.
            buttons: Kombinasi tombol standar yang ditampilkan.
            defaultButton: Tombol default yang disorot.
            fade_in: Override opsional untuk animasi fade-in.
            sound_preset: Override opsional untuk preset suara.

        Returns:
            Enum QMessageBox.StandardButton yang dipilih pengguna.
        """
        return cls._show_standard_box(
            QMessageBox.Icon.Critical,
            parent,
            title,
            text,
            buttons,
            defaultButton,
            fade_in=fade_in,
            sound_preset=sound_preset,
        )

    @classmethod
    def question(
        cls,
        parent: QWidget | None,
        title: str,
        text: str,
        buttons: QMessageBox.StandardButton = (
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ),
        defaultButton: QMessageBox.StandardButton = QMessageBox.StandardButton.NoButton,
        *,
        fade_in: bool | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> QMessageBox.StandardButton:
        """Menampilkan dialog konfirmasi pertanyaan bertema neon emerald-teal.

        Args:
            parent: Widget induk opsional.
            title: Judul dialog pada title bar.
            text: Teks pertanyaan konfirmasi untuk pengguna.
            buttons: Kombinasi tombol standar (bawaan Yes dan No).
            defaultButton: Tombol default yang disorot.
            fade_in: Override opsional untuk animasi fade-in.
            sound_preset: Override opsional untuk preset suara.

        Returns:
            Enum QMessageBox.StandardButton yang dipilih pengguna.
        """
        return cls._show_standard_box(
            QMessageBox.Icon.Question,
            parent,
            title,
            text,
            buttons,
            defaultButton,
            fade_in=fade_in,
            sound_preset=sound_preset,
        )

    @classmethod
    def about(
        cls,
        parent: QWidget | None,
        title: str,
        text: str,
        *,
        fade_in: bool | None = None,
        sound_preset: MessageSoundPreset | None = None,
    ) -> None:
        """Menampilkan dialog ringkas tentang aplikasi bertema neon indigo.

        Args:
            parent: Widget induk opsional.
            title: Judul jendela tentang aplikasi.
            text: Deskripsi atau informasi versi aplikasi.
            fade_in: Override opsional untuk animasi fade-in.
            sound_preset: Override opsional untuk preset suara.
        """
        dialog = cls(
            QMessageBox.Icon.NoIcon,
            title,
            text,
            QMessageBox.StandardButton.Ok,
            parent,
            fade_in=fade_in,
            sound_preset=sound_preset,
        )
        dialog.exec()

    @classmethod
    def aboutQt(
        cls,
        parent: QWidget | None,
        title: str = "",
    ) -> None:
        """Menampilkan dialog informasi resmi mengenai framework Qt.

        Args:
            parent: Widget induk opsional.
            title: Judul kustom opsional untuk dialog About Qt.
        """
        QMessageBox.aboutQt(parent, title)
