"""Modul pemformatan nota penjualan ke teks 58mm/80mm dan perintah raw ESC/POS."""

from __future__ import annotations

import textwrap
from dataclasses import dataclass
from datetime import datetime

from core.system.printer.models import PrinterConfig, ReceiptData

ESC_INIT: bytes = b"\x1b\x40"
ALIGN_LEFT: bytes = b"\x1b\x61\x00"
ALIGN_CENTER: bytes = b"\x1b\x61\x01"
ALIGN_RIGHT: bytes = b"\x1b\x61\x02"
BOLD_ON: bytes = b"\x1b\x45\x01"
BOLD_OFF: bytes = b"\x1b\x45\x00"
DOUBLE_HEIGHT_ON: bytes = b"\x1d\x21\x01"
NORMAL_SIZE: bytes = b"\x1d\x21\x00"
CUT_PARTIAL: bytes = b"\x1d\x56\x42\x00"
OPEN_CASH_DRAWER: bytes = b"\x1b\x70\x00\x19\xfa"
LINE_FEED: bytes = b"\n"


@dataclass(frozen=True)
class FormattedReceipt:
    """Menyimpan hasil pemformatan nota dalam bentuk teks, preview visual, dan byte ESC/POS.

    Attributes:
        plain_text: Isi nota teks datar dengan setiap baris dibatasi sesuai lebar kertas.
        preview_box: Tampilan simulasi visual kertas struk berbingkai untuk pengujian.
        escpos_bytes: Payload biner ESC/POS siap dikirim ke Windows Print Spooler.
        chars_per_line: Jumlah maksimum karakter per baris (32 untuk 58mm, 48 untuk 80mm).
    """

    plain_text: str
    preview_box: str
    escpos_bytes: bytes
    chars_per_line: int


class ReceiptFormatter:
    """Mengubah objek ReceiptData menjadi layout nota thermal 58mm atau 80mm."""

    def __init__(self, config: PrinterConfig) -> None:
        """Menginisialisasi formatter dengan konfigurasi printer dan identitas toko.

        Args:
            config: Objek PrinterConfig berisi lebar kertas, header, footer, dan opsi ESC/POS.
        """
        self.config: PrinterConfig = config
        self.width: int = config.chars_per_line

    def _encode_line(self, text: str) -> bytes:
        """Mengonversi satu baris teks ke byte aman untuk printer thermal ESC/POS.

        Args:
            text: Teks baris yang akan dikodekan.

        Returns:
            Byte hasil encoding cp437 dengan penggantian karakter non-ASCII secara aman.
        """
        return text.encode("cp437", errors="replace") + LINE_FEED

    def _divider(self, char: str = "-") -> str:
        """Membuat garis pemisah selebar karakter maksimum kertas.

        Args:
            char: Karakter pengisi garis pemisah.

        Returns:
            String garis pemisah dengan panjang tepat sebesar self.width.
        """
        return (char * self.width)[: self.width]

    def _wrap_text(self, text: str, width: int | None = None) -> list[str]:
        """Memecah teks panjang menjadi beberapa baris agar tidak melewati lebar kertas.

        Args:
            text: Teks sumber yang dapat berisi beberapa baris.
            width: Batas lebar karakter opsional. Default menggunakan self.width.

        Returns:
            Daftar string baris dengan panjang masing-masing tidak melebihi batas lebar.
        """
        target_width = width if width is not None else self.width
        result: list[str] = []
        for paragraph in text.splitlines():
            cleaned = paragraph.strip()
            if not cleaned:
                continue
            wrapped = textwrap.wrap(
                cleaned,
                width=target_width,
                break_long_words=True,
                break_on_hyphens=True,
            )
            result.extend(wrapped)
        return result

    def _center_lines(self, text: str) -> list[str]:
        """Memecah teks dan meratakannya di tengah sesuai lebar kertas.

        Args:
            text: Teks yang akan diratakan ke tengah.

        Returns:
            Daftar baris teks yang telah diratakan tengah.
        """
        return [line.center(self.width)[: self.width] for line in self._wrap_text(text)]

    def _two_column(self, left: str, right: str) -> list[str]:
        """Menyusun pasangan teks rata kiri dan rata kanan tanpa melebihi lebar kertas.

        Args:
            left: Label atau keterangan di sisi kiri.
            right: Nilai atau nominal di sisi kanan.

        Returns:
            Satu atau beberapa baris teks yang telah disejajarkan rapi.
        """
        clean_left = left.strip()
        clean_right = right.strip()

        if len(clean_left) + len(clean_right) + 1 <= self.width:
            space_count = self.width - len(clean_left) - len(clean_right)
            return [f"{clean_left}{' ' * space_count}{clean_right}"]

        wrapped_left = self._wrap_text(clean_left)
        if not wrapped_left:
            return [clean_right.rjust(self.width)[: self.width]]

        last_left = wrapped_left[-1]
        if len(last_left) + len(clean_right) + 1 <= self.width:
            space_count = self.width - len(last_left) - len(clean_right)
            wrapped_left[-1] = f"{last_left}{' ' * space_count}{clean_right}"
            return wrapped_left

        wrapped_left.append(clean_right.rjust(self.width)[: self.width])
        return wrapped_left

    def _format_number(self, amount: int) -> str:
        """Memformat bilangan bulat menjadi pemisah ribuan bergaya Indonesia.

        Args:
            amount: Nominal angka dalam rupiah.

        Returns:
            String angka dengan pemisah titik, misalnya '15.000'.
        """
        return f"{abs(int(amount)):,}".replace(",", ".")

    def _format_rupiah(
        self,
        amount: int,
        show_plus: bool = False,
        force_minus: bool = False,
    ) -> str:
        """Memformat nominal rupiah ringkas untuk tampilan nota thermal.

        Args:
            amount: Nominal dalam rupiah.
            show_plus: Jika True, menambahkan tanda '+' untuk nilai positif.
            force_minus: Jika True, menambahkan tanda '-' di depan nominal.

        Returns:
            String format rupiah seperti 'Rp 15.000', '-Rp 2.000', atau '+Rp 200'.
        """
        formatted = self._format_number(amount)
        if force_minus or amount < 0:
            return f"-Rp {formatted}"
        if show_plus and amount > 0:
            return f"+Rp {formatted}"
        return f"Rp {formatted}"

    def _format_sale_date(self, raw_date: str) -> str:
        """Mengubah format tanggal SQLite menjadi format ringkas DD/MM/YYYY HH:MM.

        Args:
            raw_date: String tanggal transaksi dari backend.

        Returns:
            String tanggal terformat ringkas, atau string asli jika gagal diparsing.
        """
        cleaned = raw_date.strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(cleaned, fmt)
                if fmt == "%Y-%m-%d":
                    return parsed.strftime("%d/%m/%Y")
                return parsed.strftime("%d/%m/%Y %H:%M")
            except ValueError:
                continue
        return cleaned

    def _status_label(self, payment_status: str) -> str:
        """Mengonversi kode status pembayaran database menjadi label cetak nota.

        Args:
            payment_status: Kode status 'PAID', 'PARTIAL', atau 'UNPAID'.

        Returns:
            Label status ramah pelanggan untuk ditampilkan pada nota.
        """
        normalized = payment_status.strip().upper()
        if normalized == "PAID":
            return "LUNAS"
        if normalized == "PARTIAL":
            return "DP / CICILAN"
        if normalized == "UNPAID":
            return "BELUM LUNAS"
        return normalized or "LUNAS"

    def render_preview_box(self, plain_text: str) -> str:
        """Membungkus teks nota dengan bingkai visual menyerupai gulungan kertas thermal.

        Args:
            plain_text: Teks nota datar yang telah diformat.

        Returns:
            String tampilan kotak preview nota lengkap dengan label ukuran kertas.
        """
        title = f" PREVIEW {self.config.paper_width_mm}mm ({self.width} char) "
        top_inner = title.center(self.width + 2, "=")
        bottom_inner = "=" * (self.width + 2)

        framed_lines: list[str] = [f"+{top_inner}+"]
        for line in plain_text.splitlines():
            padded = line.ljust(self.width)[: self.width]
            framed_lines.append(f"| {padded} |")
        framed_lines.append(f"+{bottom_inner}+")
        return "\n".join(framed_lines)

    def _append_center(
        self,
        plain_lines: list[str],
        raw: bytearray,
        text: str,
        bold: bool = False,
        double_height: bool = False,
    ) -> None:
        """Menambahkan teks rata tengah berbasis spasi ke plain_lines dan buffer ESC/POS.

        Menggunakan perataan kiri perangkat keras disertai spasi awal hasil
        _center_lines() agar posisi tengah tetap konsisten meskipun printer fisik
        atau driver Windows (misalnya Generic / Text Only) mengabaikan ESC a 1.
        """
        centered = self._center_lines(text)
        if not centered:
            return
        raw.extend(ALIGN_LEFT)
        if bold:
            raw.extend(BOLD_ON)
        if double_height:
            raw.extend(DOUBLE_HEIGHT_ON)
        for line in centered:
            plain_lines.append(line)
            raw.extend(self._encode_line(line.rstrip()))
        if double_height:
            raw.extend(NORMAL_SIZE)
        if bold:
            raw.extend(BOLD_OFF)

    def _append_left(
        self,
        plain_lines: list[str],
        raw: bytearray,
        lines: list[str],
        bold: bool = False,
    ) -> None:
        """Menambahkan daftar baris rata kiri ke plain_lines dan buffer ESC/POS."""
        if not lines:
            return
        raw.extend(ALIGN_LEFT)
        if bold:
            raw.extend(BOLD_ON)
        for line in lines:
            trimmed = line[: self.width]
            plain_lines.append(trimmed)
            raw.extend(self._encode_line(trimmed))
        if bold:
            raw.extend(BOLD_OFF)

    def build_receipt(self, receipt: ReceiptData) -> FormattedReceipt:
        """Menyusun nota penjualan lengkap dalam format teks, preview, dan byte ESC/POS.

        Args:
            receipt: Objek ReceiptData berisi detail transaksi dan daftar item.

        Returns:
            Objek FormattedReceipt siap cetak atau siap diuji melalui simulator.
        """
        plain_lines: list[str] = []
        raw = bytearray()
        raw.extend(ESC_INIT)

        def append_center(text: str, bold: bool = False, double_height: bool = False) -> None:
            self._append_center(
                plain_lines,
                raw,
                text,
                bold=bold,
                double_height=double_height,
            )

        def append_left_lines(lines: list[str], bold: bool = False) -> None:
            self._append_left(plain_lines, raw, lines, bold=bold)

        store_name = self.config.store_name or "BAROKAH COPY & PRINTING"
        append_center(store_name, bold=True)
        if self.config.store_address:
            append_center(self.config.store_address)
        if self.config.store_phone:
            append_center(f"Telp/WA: {self.config.store_phone}")

        append_left_lines([self._divider("=")])

        append_left_lines(self._two_column("No. Nota", receipt.invoice_number))
        append_left_lines(
            self._two_column("Tanggal", self._format_sale_date(receipt.sale_date))
        )
        append_left_lines(self._two_column("Kasir", receipt.cashier_name))
        append_left_lines(self._two_column("Pelanggan", receipt.customer_name))

        status_upper = receipt.payment_status.strip().upper()
        if status_upper != "PAID":
            append_left_lines(
                self._two_column("Status", self._status_label(status_upper)),
                bold=True,
            )

        append_left_lines([self._divider("-")])

        for item in receipt.items:
            append_left_lines(self._wrap_text(item.name))
            qty_price = f"  {item.qty} x {self._format_number(item.unit_price)}"
            subtotal_text = self._format_number(item.subtotal)
            append_left_lines(self._two_column(qty_price, subtotal_text))

        append_left_lines([self._divider("-")])

        append_left_lines(
            self._two_column("Subtotal", self._format_rupiah(receipt.subtotal))
        )
        if receipt.discount > 0:
            append_left_lines(
                self._two_column(
                    "Diskon",
                    self._format_rupiah(receipt.discount, force_minus=True),
                )
            )
        if receipt.rounding != 0:
            append_left_lines(
                self._two_column(
                    "Pembulatan",
                    self._format_rupiah(receipt.rounding, show_plus=True),
                )
            )
        if receipt.tip > 0:
            append_left_lines(
                self._two_column("Tip/Bonus", self._format_rupiah(receipt.tip))
            )

        append_left_lines([self._divider("=")])
        append_left_lines(
            self._two_column("TOTAL", self._format_rupiah(receipt.total)),
            bold=True,
        )
        append_left_lines([self._divider("-")])

        append_left_lines(self._two_column("Metode", receipt.payment_method))

        if status_upper == "PAID":
            append_left_lines(
                self._two_column("Bayar", self._format_rupiah(receipt.amount_paid))
            )
            append_left_lines(
                self._two_column("Kembali", self._format_rupiah(receipt.change_amount))
            )
        elif status_upper == "PARTIAL":
            append_left_lines(
                self._two_column("DP / Bayar", self._format_rupiah(receipt.amount_paid))
            )
            append_left_lines(
                self._two_column(
                    "Sisa Tagihan",
                    self._format_rupiah(receipt.remaining_amount),
                ),
                bold=True,
            )
            if receipt.due_date:
                append_left_lines(
                    self._two_column(
                        "Jatuh Tempo",
                        self._format_sale_date(receipt.due_date),
                    )
                )
        else:
            append_left_lines(
                self._two_column(
                    "Sisa Tagihan",
                    self._format_rupiah(receipt.remaining_amount or receipt.total),
                ),
                bold=True,
            )
            if receipt.due_date:
                append_left_lines(
                    self._two_column(
                        "Jatuh Tempo",
                        self._format_sale_date(receipt.due_date),
                    )
                )

        if receipt.note:
            append_left_lines([self._divider("-")])
            append_left_lines(self._wrap_text(f"Catatan: {receipt.note}"))

        append_left_lines([self._divider("=")])

        footer_msg = self.config.footer_message or "Terima kasih atas kunjungan Anda!"
        append_center(footer_msg)

        raw.extend(LINE_FEED * 3)
        if self.config.open_cash_drawer:
            raw.extend(OPEN_CASH_DRAWER)
        if self.config.auto_cut:
            raw.extend(CUT_PARTIAL)

        plain_text = "\n".join(plain_lines)
        preview_box = self.render_preview_box(plain_text)

        return FormattedReceipt(
            plain_text=plain_text,
            preview_box=preview_box,
            escpos_bytes=bytes(raw),
            chars_per_line=self.width,
        )

    def build_test_receipt(self) -> FormattedReceipt:
        """Membuat nota uji cetak untuk memverifikasi lebar kertas dan konfigurasi printer.

        Returns:
            Objek FormattedReceipt berisi informasi printer dan penggaris karakter.
        """
        now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        ruler_digits = "".join(str((idx + 1) % 10) for idx in range(self.width))

        plain_lines: list[str] = []
        raw = bytearray()
        raw.extend(ESC_INIT)

        def append_center(text: str, bold: bool = False) -> None:
            self._append_center(plain_lines, raw, text, bold=bold)

        def append_left(lines: list[str]) -> None:
            self._append_left(plain_lines, raw, lines)

        append_center("TEST CETAK PRINTER", bold=True)
        append_center(self.config.store_name or "BAROKAH COPY & PRINTING")
        append_left([self._divider("=")])
        append_left(
            self._two_column("Printer", self.config.printer_name or "(Simulator)")
        )
        append_left(self._two_column("Mode", self.config.mode.upper()))
        append_left(
            self._two_column(
                "Kertas",
                f"{self.config.paper_width_mm}mm ({self.width} char)",
            )
        )
        append_left(self._two_column("Waktu", now_str))
        append_left([self._divider("-")])
        append_left(["Uji Lebar Karakter:", ruler_digits])
        append_left([self._divider("=")])
        append_center("Printer siap digunakan!")

        raw.extend(LINE_FEED * 3)
        if self.config.auto_cut:
            raw.extend(CUT_PARTIAL)

        plain_text = "\n".join(plain_lines)
        preview_box = self.render_preview_box(plain_text)

        return FormattedReceipt(
            plain_text=plain_text,
            preview_box=preview_box,
            escpos_bytes=bytes(raw),
            chars_per_line=self.width,
        )