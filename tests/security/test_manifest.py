"""Pengujian pembuatan dan verifikasi manifest integritas modul brankas."""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from bootstrap_integrity import _canonical_payload as bootstrap_payload
from bootstrap_integrity import _verify_manifest_signature, _verify_pyd_digest
from tools.build_vault_manifest import (
    build_manifest,
    canonical_payload,
    public_key_b64,
    write_manifest,
)


def _write_private_key(directory: Path) -> Path:
    """Menulis kunci privat Ed25519 sementara untuk pengujian.

    Args:
        directory: Direktori tujuan penulisan kunci.

    Returns:
        Path berkas PEM kunci privat.
    """
    private_key = Ed25519PrivateKey.generate()
    key_path = directory / "manifest_key.pem"
    key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    return key_path


def test_manifest_signature_is_valid(tmp_path: Path) -> None:
    """Memastikan manifest yang ditandatangani dapat diverifikasi.

    Args:
        tmp_path: Direktori sementara pytest.
    """
    pyd_path = tmp_path / "db_vault.cp312-win_amd64.pyd"
    pyd_path.write_bytes(b"modul-brankas-uji")
    key_path = _write_private_key(tmp_path)
    manifest = build_manifest(pyd_path, "2.4.2", key_path)
    assert manifest["signature"]
    assert manifest["pyd_name"] == pyd_path.name
    _verify_pyd_digest(manifest, pyd_path)
    _verify_manifest_signature(manifest, public_key_b64(key_path))
    size_value = manifest["size"]
    assert isinstance(size_value, int)
    assert bootstrap_payload(manifest) == canonical_payload(
        str(manifest["pyd_name"]),
        size_value,
        str(manifest["sha256"]),
        str(manifest["app_version"]),
    )


def test_tampered_pyd_byte_is_detected(tmp_path: Path) -> None:
    """Memastikan perubahan satu byte modul brankas terdeteksi.

    Args:
        tmp_path: Direktori sementara pytest.
    """
    pyd_path = tmp_path / "db_vault.cp312-win_amd64.pyd"
    original = bytearray(b"modul-brankas-uji")
    pyd_path.write_bytes(bytes(original))
    key_path = _write_private_key(tmp_path)
    manifest = build_manifest(pyd_path, "2.4.2", key_path)
    tampered = bytearray(original)
    tampered[0] = tampered[0] ^ 0xFF
    pyd_path.write_bytes(bytes(tampered))
    with pytest.raises(ValueError):
        _verify_pyd_digest(manifest, pyd_path)


def test_tampered_signature_is_rejected(tmp_path: Path) -> None:
    """Memastikan tanda tangan manifest yang diubah ditolak.

    Args:
        tmp_path: Direktori sementara pytest.
    """
    pyd_path = tmp_path / "db_vault.cp312-win_amd64.pyd"
    pyd_path.write_bytes(b"modul-brankas-uji")
    key_path = _write_private_key(tmp_path)
    manifest = build_manifest(pyd_path, "2.4.2", key_path)
    signature = bytearray(base64.b64decode(str(manifest["signature"])))
    signature[0] = signature[0] ^ 0xFF
    manifest["signature"] = base64.b64encode(bytes(signature)).decode("ascii")
    with pytest.raises(ValueError):
        _verify_manifest_signature(manifest, public_key_b64(key_path))


def test_manifest_writer_round_trip(tmp_path: Path) -> None:
    """Memastikan manifest yang ditulis dapat dibaca kembali sebagai JSON.

    Args:
        tmp_path: Direktori sementara pytest.
    """
    pyd_path = tmp_path / "db_vault.cp312-win_amd64.pyd"
    pyd_path.write_bytes(b"modul-brankas-uji")
    key_path = _write_private_key(tmp_path)
    manifest = build_manifest(pyd_path, "2.4.2", key_path, True)
    out_path = tmp_path / "vault_manifest.json"
    write_manifest(manifest, out_path)
    loaded = json.loads(out_path.read_text(encoding="utf-8"))
    assert loaded["sha256"] == manifest["sha256"]
    assert loaded["require_authenticode"] is True
    assert loaded["pyd_name"] == pyd_path.name
