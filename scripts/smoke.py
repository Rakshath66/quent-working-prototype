#!/usr/bin/env python3
import json
import os
from pathlib import Path

import requests


BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000")


def upload_file(path: Path):
    files = {"file": (path.name, path.read_bytes())}
    r = requests.post(f"{BASE}/uploads", files=files)
    r.raise_for_status()
    return r.json()["sha256"]


def main():
    pack_dir = Path("tests/fake_pack")
    if not pack_dir.exists():
        raise SystemExit("Run scripts/make_dummy_pack.py first")

    print("Uploading files...")
    wp_sha = upload_file(pack_dir / "whitepaper.pdf")
    tk_sha = upload_file(pack_dir / "tokenomics.xlsx")
    aml_sha = upload_file(pack_dir / "aml_kyc_policy.docx")
    print("SHAs:", wp_sha, tk_sha, aml_sha)

    payload = {
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "engine_version": "assess-1.0.0",
        "input_hashes": [
            {"filename": "whitepaper.pdf", "sha256": wp_sha},
            {"filename": "tokenomics.xlsx", "sha256": tk_sha},
            {"filename": "aml_kyc_policy.docx", "sha256": aml_sha},
        ],
        "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
    }

    r = requests.post(f"{BASE}/assess", json=payload)
    if r.status_code == 409:
        print("Assess conflict (as expected on duplicate). Using existing snapshot.")
        # Recompute snapshot id per API logic for display-only
        # Better: run once after deleting data to avoid conflict in smoke
        data = r.json()
        sid = data.get("snapshot_id")
        if not sid:
            raise SystemExit("Conflict without snapshot_id")
    else:
        r.raise_for_status()
        sid = r.json()["snapshot_id"]
        print("Snapshot:", sid)

    # Start viewer
    r = requests.post(f"{BASE}/review/{sid}/viewer/start", json={"reviewer_name": "Dev Reviewer", "device_id": "dev-1"})
    r.raise_for_status()
    sess = r.json()
    print("Viewer session:", sess["session_id"], "pages:", len(sess.get("pages", [])))
    if sess.get("pages"):
        token = sess["pages"][0]["token"]
        img = requests.get(f"{BASE}/review/viewer/page/{sess['session_id']}/{token}", params={"device_id": "dev-1"})
        img.raise_for_status()
        out = Path("data/smoke_page.png")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(img.content)
        print("Saved:", out)

    # Attempt sign (will fail if evidence missing)
    r = requests.post(f"{BASE}/review/{sid}/sign", json={"name": "Dev Reviewer", "license_id": "DEV-1"})
    if r.status_code == 200:
        print("Signed. json_sha256:", r.json()["json_sha256"]) 
        v = requests.get(f"{BASE}/verify", params={"snapshot_id": sid})
        print("Verify:", v.json())
    else:
        print("Sign failed (expected if evidence missing):", r.status_code, r.text)


if __name__ == "__main__":
    main()

