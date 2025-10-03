#!/usr/bin/env python3
"""Go/No-Go checklist helper.

Runs sanity checks that can be automated: env presence, snapshot signature validation,
anchor tx match, determinism script.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from engine.hashutil import canonical_json_bytes
from engine.crypto import verify_signature


REQUIRED_ENVS = [
    "ED25519_PRIVATE_KEY_B64",
    "ED25519_KEY_ID",
    "WEB3_HTTP_URL",
    "WEB3_PRIVATE_KEY",
    "WEB3_CHAIN_ID",
    "VIEWER_TTL_SECONDS",
]


def check_envs() -> bool:
    missing = [name for name in REQUIRED_ENVS if not os.environ.get(name)]
    if missing:
        print("[FAIL] Missing env vars:", ", ".join(missing))
        return False
    print("[OK] Environment variables present.")
    return True


def check_signature(snapshot_path: Path) -> bool:
    import json

    data = json.loads(snapshot_path.read_text(encoding="utf-8"))
    reviewer = data.get("reviewer") or {}
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    if not signature or not pubkey:
        print("[FAIL] Snapshot missing signature or reviewer_pubkey")
        return False
    ok = verify_signature(canonical_json_bytes(data), signature, pubkey)
    if not ok:
        print("[FAIL] Ed25519 signature invalid for", snapshot_path)
        return False
    print("[OK] Signature valid for", snapshot_path)
    return True


def run_golden() -> bool:
    cmd = [sys.executable, "scripts/golden_pack_check.py", "tests/golden/sample_assess.json"]
    try:
        subprocess.check_call(cmd)
        print("[OK] Golden pack determinism")
        return True
    except Exception as exc:
        print("[FAIL] Golden pack determinism", exc)
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("snapshot", type=Path, help="Path to signed snapshot.json")
    ap.add_argument("--tx", help="Sepolia transaction hash for anchor", default=None)
    args = ap.parse_args()

    ok = check_envs()
    ok = check_signature(args.snapshot) and ok
    ok = run_golden() and ok

    if args.tx:
        try:
            result = subprocess.run(
                [sys.executable, "scripts/anchor_decode.py", args.tx],
                check=False,
                capture_output=True,
                text=True,
            )
            print(result.stdout)
            if result.returncode != 0:
                ok = False
        except FileNotFoundError:
            print("[WARN] Could not run anchor decode (python missing?)")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

