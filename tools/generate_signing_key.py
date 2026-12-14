"""Pembangkit kunci Ed25519 untuk menandatangani manifest modul brankas.

Kunci privat ditulis ke lokasi di luar repositori secara default. Kunci publik
mentah dalam bentuk base64 dicetak agar dapat ditempelkan ke konstanta
``_ED25519_PUBLIC_KEY_B64`` pada ``bootstrap_integrity.py``.
"""

from __future__ import annotations

import argparse
import base64
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

_DEFAULT_KEY_PATH = Path.home() / ".barokahpos_keys" / "vault_manifest_ed25519.pem"


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Membaca argumen baris perintah pembangkit kunci.

    Args:
        argv: Daftar argumen tanpa nama program, atau None untuk sys.argv.

    Returns:
        Namespace berisi lokasi keluaran kunci privat.
    """
    parser = argparse.ArgumentParser(
        description="Membangkitkan kunci privat Ed25519 untuk manifest brankas.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=_DEFAULT_KEY_PATH,
        help="Lokasi berkas kunci privat PEM yang akan ditulis.",
    )
    return parser.parse_args(argv)


def generate_key_pair(out_path: Path) -> str:
    """Membangkitkan pasangan kunci Ed25519 dan menyimpan kunci privat.

    Args:
        out_path: Lokasi berkas PEM kunci privat tujuan.

    Returns:
        Kunci publik Ed25519 mentah dalam bentuk base64.
    """
    private_key = Ed25519PrivateKey.generate()
    pem_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(pem_bytes)
    raw_public = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return base64.b64encode(raw_public).decode("ascii")


def main(argv: list[str] | None = None) -> int:
    """Menjalankan pembangkit kunci dan mencetak kunci publik base64.

    Args:
        argv: Daftar argumen tanpa nama program, atau None untuk sys.argv.

    Returns:
        Kode keluar proses.
    """
    args = _parse_args(argv)
    out_path: Path = args.out.expanduser().resolve()
    public_key_b64 = generate_key_pair(out_path)
    print(f"Kunci privat Ed25519 disimpan di: {out_path}")
    print("Jangan commit berkas kunci privat ini ke repositori.")
    print("Tempelkan kunci publik berikut ke _ED25519_PUBLIC_KEY_B64:")
    print(public_key_b64)
    return 0


if __name__ == "__main__":
    sys.exit(main())
