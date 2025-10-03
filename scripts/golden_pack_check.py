#!/usr/bin/env python3
"""Golden pack determinism check.

Runs assess twice on the same payload (deleting the stored snapshot in between)
and asserts byte-identical snapshot.json outputs and identical json_sha256.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from fastapi.encoders import jsonable_encoder

from api.models import AssessRequest
from api.main import assess, compute_pack_fingerprint, get_data_dir
from engine.hashutil import canonical_json_bytes, sha256_hex


def run(payload_path: Path) -> None:
    payload = json.loads(payload_path.read_text(encoding="utf-8"))

    req = AssessRequest(**payload)

    first = assess(req)
    snapshot = first["draft_snapshot"]
    snapshot_id = snapshot["snapshot_id"]
    data_dir = get_data_dir()
    snap_path = data_dir / "snapshots" / f"{snapshot_id}.json"

    if not snap_path.exists():
        print("snapshot not written", file=sys.stderr)
        sys.exit(1)

    disk_bytes = snap_path.read_bytes()
    mem_bytes = canonical_json_bytes(snapshot)
    if disk_bytes != mem_bytes:
        print("disk snapshot mismatch", file=sys.stderr)
        sys.exit(1)

    json_hash = sha256_hex(mem_bytes).hexdigest()

    # Clean up to allow second run
    snap_path.unlink()

    second = assess(req)
    snapshot2 = second["draft_snapshot"]
    snap_path2 = data_dir / "snapshots" / f"{snapshot2['snapshot_id']}.json"
    disk_bytes2 = snap_path2.read_bytes()
    mem_bytes2 = canonical_json_bytes(snapshot2)

    if mem_bytes2 != disk_bytes2 or mem_bytes != mem_bytes2:
        print("snapshot bytes diverged", file=sys.stderr)
        sys.exit(1)

    json_hash2 = sha256_hex(mem_bytes2).hexdigest()
    if json_hash != json_hash2:
        print("json hash diverged", file=sys.stderr)
        sys.exit(1)

    print("golden pack determinism: OK")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("payload", type=Path, help="Assess payload JSON (golden pack)")
    args = parser.parse_args()

    run(args.payload)


if __name__ == "__main__":
    main()

