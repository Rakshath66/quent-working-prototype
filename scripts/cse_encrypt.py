#!/usr/bin/env python3
"""Client-side envelope encryption helper for founder packs.

Usage:
  python scripts/cse_encrypt.py \
      --output ./bundle \
      --jurisdiction VARA \
      --reg-version v1.0 \
      --engine-version assess-1.0.0 \
      --kms-public-key keys/poc_kms_public.pem \
      tests/fake_pack/whitepaper.pdf tests/fake_pack/tokenomics.xlsx tests/fake_pack/aml_kyc_policy.docx

Produces the following layout:
  bundle/
    meta.json
    docs/<sha256>.bin
    erb.json         (if --erb provided)
    results.json     (if --results provided)

Each file is encrypted with AES-256-GCM using a random DEK. The DEK is wrapped
with the provided RSA public key (OAEP-SHA256). All metadata necessary for
server-side decryption is provided in meta.json. This mirrors the PoC contract
specified in the PRD.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import List, Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding


def load_rsa_public_key(path: Path):
    data = path.read_bytes()
    return serialization.load_pem_public_key(data)


def encrypt_file(path: Path, dek: bytes) -> tuple[bytes, bytes, bytes, str]:
    aesgcm = AESGCM(dek)
    iv = os.urandom(12)
    plaintext = path.read_bytes()
    ciphertext = aesgcm.encrypt(iv, plaintext, None)
    tag = ciphertext[-16:]
    return iv, ciphertext, tag, sha256(plaintext).hexdigest()


@dataclass
class BundleFile:
    filename: str
    sha256: str
    iv: bytes
    tag: bytes
    output_path: Path


def write_meta(
    outdir: Path,
    files: List[BundleFile],
    jurisdiction: str,
    reg_version: str,
    engine_version: str,
    erb_hash: Optional[str],
    dek_wrapped: bytes,
    kms_key_id: str,
):
    meta = {
        "jurisdiction": jurisdiction,
        "reg_version": reg_version,
        "engine_version": engine_version,
        "erb_hash": erb_hash,
        "input_hashes": [
            {"filename": f.filename, "sha256": f.sha256} for f in files
        ],
        "encryption": {
            "enabled": True,
            "alg": "aes-256-gcm",
            "dek_encrypted": base64.b64encode(dek_wrapped).decode(),
            "kms_key_id": kms_key_id,
        },
        "files": [
            {
                "filename": f.filename,
                "sha256": f.sha256,
                "iv": base64.b64encode(f.iv).decode(),
                "tag": base64.b64encode(f.tag).decode(),
                "path": str(Path("docs") / f.output_path.name),
            }
            for f in files
        ],
    }
    (outdir / "meta.json").write_text(
        json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description="Client-side encryption helper")
    parser.add_argument("files", nargs="+", type=Path, help="Input files to encrypt")
    parser.add_argument("--output", type=Path, required=True, help="Output bundle directory")
    parser.add_argument("--jurisdiction", required=True)
    parser.add_argument("--reg-version", required=True)
    parser.add_argument("--engine-version", required=True)
    parser.add_argument("--kms-public-key", type=Path, help="Path to RSA public key")
    parser.add_argument("--kms-key-id", default=os.environ.get("KMS_KEY_ID", "poc-static-rsa"))
    parser.add_argument("--erb", type=Path, help="Path to frozen ERB rules (JSON) to copy")
    parser.add_argument("--results", type=Path, help="Optional results.json to copy")
    args = parser.parse_args()

    outdir = args.output.resolve()
    docs_dir = outdir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    dek = os.urandom(32)
    pub_path = args.kms_public_key or Path(os.environ.get("KMS_RSA_PUBLIC_KEY_PATH", ""))
    if not pub_path or not pub_path.exists():
        raise SystemExit("KMS public key not provided or does not exist")
    rsa_pub = load_rsa_public_key(pub_path)
    dek_wrapped = rsa_pub.encrypt(
        dek,
        padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
    )

    bundle_files: List[BundleFile] = []
    for file_path in args.files:
        if not file_path.exists():
            raise SystemExit(f"File not found: {file_path}")
        iv, ciphertext, tag, digest = encrypt_file(file_path, dek)
        out_path = docs_dir / f"{digest}.bin"
        out_path.write_bytes(ciphertext)
        bundle_files.append(BundleFile(
            filename=file_path.name,
            sha256=digest,
            iv=iv,
            tag=tag,
            output_path=out_path
        ))

    erb_hash = None
    if args.erb and args.erb.exists():
        erb_data = args.erb.read_bytes()
        (outdir / "erb.json").write_bytes(erb_data)
        erb_hash = sha256(erb_data).hexdigest()
    if args.results and args.results.exists():
        (outdir / "results.json").write_bytes(args.results.read_bytes())

    write_meta(
        outdir=outdir,
        files=bundle_files,
        jurisdiction=args.jurisdiction,
        reg_version=args.reg_version,
        engine_version=args.engine_version,
        erb_hash=erb_hash,
        dek_wrapped=dek_wrapped,
        kms_key_id=args.kms_key_id,
    )
    print(f"Bundle written to {outdir}")


if __name__ == "__main__":
    main()