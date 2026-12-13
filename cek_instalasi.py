import os, sys, base64
from pathlib import Path
from cryptography.hazmat.primitives import serialization
import bootstrap_integrity as bi

db = Path(os.environ["LOCALAPPDATA"]) / "BarokahPOS" / "current" / "database"
manifest = bi._read_manifest(db / "vault_manifest.json")
print("Nama di manifest:", manifest["pyd_name"])
print("Nama di folder  :", [p.name for p in db.glob("db_vault*.pyd")])

key = serialization.load_pem_private_key(Path(sys.argv[1]).read_bytes(), password=None)
public_b64 = base64.b64encode(key.public_key().public_bytes(
    serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()

for label, check in [
    ("Digest .pyd", lambda: bi._verify_pyd_digest(manifest, db / str(manifest["pyd_name"]))),
    ("Tanda tangan manifest", lambda: bi._verify_manifest_signature(manifest, public_b64)),
]:
    try:
        check()
        print(label, ": OK")
    except ValueError as exc:
        print(label, ": GAGAL -", exc)