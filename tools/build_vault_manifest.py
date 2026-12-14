"""Pembuat dan penandatangan manifest integritas modul brankas BarokahPOS.

Manifest memuat nama berkas, ukuran, digest SHA-256, versi aplikasi, dan tanda
tangan Ed25519 atas byte kanonis yang ditetapkan oleh ``bootstrap_integrity``.
Tanpa ``--key`` manifest ditulis tanpa tanda tangan untuk kebutuhan build lokal.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

_CANONICAL_SEPARATOR = "\n"


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Membaca argumen baris perintah pembuat manifest.

    Args:
        argv: Daftar argumen tanpa nama program, atau None untuk sys.argv.

    Returns:
        Namespace berisi seluruh opsi pembuatan manifest.
    """
    parser = argparse.ArgumentParser(
        description="Membuat manifest integritas modul brankas.",
    )
    parser.add_argument("--pyd", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--key", type=Path, default=None)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("database") / "vault_manifest.json",
    )
    parser.add_argument("--require-authenticode", action="store_true")
    return parser.parse_args(argv)


def compute_digest(pyd_path: Path) -> tuple[int, str]:
    """Menghitung ukuran dan digest SHA-256 sebuah modul brankas.

    Args:
        pyd_path: Berkas modul brankas yang akan dihitung digest-nya.

    Returns:
        Tuple berisi ukuran dalam byte dan digest heksadesimal SHA-256.

    Raises:
        FileNotFoundError: Jika berkas modul brankas tidak ditemukan.
    """
    if not pyd_path.is_file():
        raise FileNotFoundError(f"Modul brankas tidak ditemukan: {pyd_path}")
    digest = hashlib.sha256()
    with pyd_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return pyd_path.stat().st_size, digest.hexdigest()


def canonical_payload(
    pyd_name: str,
    size: int,
    sha256: str,
    app_version: str,
) -> bytes:
    """Menyusun byte kanonis yang akan ditandatangani.

    Args:
        pyd_name: Nama berkas modul brankas.
        size: Ukuran berkas dalam byte.
        sha256: Digest heksadesimal SHA-256.
        app_version: Versi aplikasi yang membangun modul.

    Returns:
        Byte kanonis yang dipakai oleh manifest dan verifikator.
    """
    payload = _CANONICAL_SEPARATOR.join((pyd_name, str(size), sha256, app_version))
    return payload.encode("utf-8")


def load_private_key(key_path: Path) -> Ed25519PrivateKey:
    """Memuat kunci privat Ed25519 dari berkas PEM.

    Args:
        key_path: Lokasi berkas PEM kunci privat.

    Returns:
        Objek kunci privat Ed25519.

    Raises:
        ValueError: Jika berkas bukan kunci Ed25519 tanpa enkripsi.
    """
    key = serialization.load_pem_private_key(
        key_path.read_bytes(),
        password=None,
    )
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("Berkas kunci bukan kunci privat Ed25519.")
    return key


def public_key_b64(key_path: Path) -> str:
    """Mendapatkan kunci publik mentah base64 dari berkas kunci privat.

    Args:
        key_path: Lokasi berkas PEM kunci privat.

    Returns:
        Kunci publik Ed25519 mentah dalam bentuk base64.
    """
    raw_public = (
        load_private_key(key_path)
        .public_key()
        .public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
    )
    return base64.b64encode(raw_public).decode("ascii")


def build_manifest(
    pyd_path: Path,
    app_version: str,
    key_path: Path | None = None,
    require_authenticode: bool = False,
) -> dict[str, object]:
    """Membangun manifest integritas untuk sebuah modul brankas.

    Args:
        pyd_path: Berkas modul brankas yang akan dijelaskan manifest.
        app_version: Versi aplikasi yang membangun modul.
        key_path: Berkas kunci privat Ed25519, atau None untuk manifest tanpa
            tanda tangan.
        require_authenticode: Status kewajiban verifikasi Authenticode.

    Returns:
        Kamus manifest yang siap ditulis sebagai JSON.
    """
    size, digest = compute_digest(pyd_path)
    pyd_name = pyd_path.name
    signature = ""
    if key_path is not None:
        payload = canonical_payload(pyd_name, size, digest, app_version)
        signature = base64.b64encode(load_private_key(key_path).sign(payload)).decode(
            "ascii"
        )
    return {
        "pyd_name": pyd_name,
        "size": size,
        "sha256": digest,
        "signature": signature,
        "app_version": app_version,
        "built_at": datetime.now(UTC).isoformat(),
        "require_authenticode": require_authenticode if key_path else False,
    }


def write_manifest(manifest: dict[str, object], out_path: Path) -> None:
    """Menulis manifest ke berkas JSON secara deterministik.

    Args:
        manifest: Kamus manifest yang akan ditulis.
        out_path: Lokasi berkas JSON tujuan.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(manifest, indent=2, sort_keys=True)
    out_path.write_text(serialized + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Membuat manifest dan mencetak ringkasan hasilnya.

    Args:
        argv: Daftar argumen tanpa nama program, atau None untuk sys.argv.

    Returns:
        Kode keluar proses.
    """
    args = _parse_args(argv)
    pyd_path: Path = args.pyd.expanduser().resolve()
    out_path: Path = args.out.expanduser().resolve()
    manifest = build_manifest(
        pyd_path=pyd_path,
        app_version=str(args.version),
        key_path=args.key,
        require_authenticode=bool(args.require_authenticode),
    )
    write_manifest(manifest, out_path)
    signature_state = (
        "bertanda tangan" if manifest["signature"] else "tanpa tanda tangan"
    )
    print(f"Manifest {signature_state} ditulis ke: {out_path}")
    print(f"SHA-256: {manifest['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
