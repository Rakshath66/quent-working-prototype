#!/usr/bin/env python3
import argparse
import base64
import json
from pathlib import Path

from engine.hashutil import canonical_json_bytes
from engine.crypto import verify_signature


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify snapshot.json hash and signature")
    ap.add_argument("snapshot", type=Path, help="Path to snapshot.json")
    ap.add_argument("--pubkey", help="Reviewer public key base64 (overrides snapshot reviewer_pubkey)")
    args = ap.parse_args()

    data = json.loads(args.snapshot.read_text(encoding="utf-8"))
    canonical = canonical_json_bytes(data)
    digest = __import__("hashlib").sha256(canonical).hexdigest()
    print("json_sha256:", digest)

    reviewer = data.get("reviewer") or {}
    signature = reviewer.get("signature_proof")
    pubkey = args.pubkey or reviewer.get("reviewer_pubkey")

    if not signature or not pubkey:
        print("signature: missing")
        return 1

    if verify_signature(canonical, signature, pubkey):
        print("signature: OK")
    else:
        print("signature: INVALID")
        return 2

    anchor = data.get("anchor", {}).get("tx")
    print("anchor_tx:", anchor)
    print("status:", data.get("status"))
    rev = data.get("revocation", {})
    print("revocation.status:", rev.get("status"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
