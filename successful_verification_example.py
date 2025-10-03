#!/usr/bin/env python3
"""
Code example showing successful signature verification
"""

import os
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def show_successful_verification_example():
    """Show an example of successful signature verification"""
    
    print("#" * 60)
    print("EXAMPLE: SUCCESSFUL SIGNATURE VERIFICATION")
    print("#" * 60)
    print()
    
    print("## Step 1: Load Keys")
    print("""```python
from engine.crypto import load_ed25519_keys_from_env
key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
```""")
    print()
    
    print("## Step 2: Create Snapshot")
    print("""```python
snapshot = {
    "snapshot_id": "qlx-a4b74a000148890d",
    "jurisdiction": "VARA",
    "status": "draft",
    "reviewer": {
        "name": "Demo Reviewer",
        "license_id": "LIC-12345"
    }
}
```""")
    print()
    
    print("## Step 3: Add Reviewer Information (During Signing)")
    print("""```python
from datetime import datetime, timezone
now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

snapshot["reviewer"] = {
    "name": "Demo Reviewer",
    "license_id": "LIC-12345",
    "key_id": key_id,
    "reviewer_pubkey": pubkey_b64,
    "signed_at": now_iso,
    "attestation_text": f"I, Demo Reviewer, licensed LIC-12345..."
}
```""")
    print()
    
    print("## Step 4: Build Signature Payload")
    print("""```python
from api.main import build_signature_payload
payload_bytes = build_signature_payload(snapshot)
```""")
    print()
    
    print("## Step 5: Sign the Payload")
    print("""```python
from engine.crypto import sign_payload
signature_b64 = sign_payload(payload_bytes, private_key)
```""")
    print()
    
    print("## Step 6: Add Signature to Snapshot")
    print("""```python
snapshot["reviewer"]["signature_proof"] = signature_b64
snapshot["status"] = "active"
```""")
    print()
    
    print("## Step 7: Save Snapshot")
    print("""```python
from api.main import save_snapshot
save_snapshot(snapshot)
```""")
    print()
    
    print("## Step 8: Load Snapshot for Verification")
    print("""```python
from api.main import load_snapshot
loaded_snapshot = load_snapshot("qlx-a4b74a000148890d")
```""")
    print()
    
    print("## Step 9: Extract Signature and Public Key")
    print("""```python
reviewer = loaded_snapshot.get("reviewer") or {}
signature = reviewer.get("signature_proof")
pubkey = reviewer.get("reviewer_pubkey")
```""")
    print()
    
    print("## Step 10: Build Verification Payload")
    print("""```python
verification_payload = build_signature_payload(loaded_snapshot)
```""")
    print()
    
    print("## Step 11: Verify Signature")
    print("""```python
from engine.crypto import verify_signature
is_valid = verify_signature(verification_payload, signature, pubkey)
```""")
    print()
    
    print("## Step 12: Successful HTTP 200 OK Response")
    print("""```python
if is_valid:
    # This is what the /verify endpoint returns
    response = {
        "json_sha256": "f2ff359ed855683886a0a33150e06eededcaf8643569a2a0a1b7af51adb44154",
        "anchor_tx": None,
        "status": "active",
        "reviewer": {
            "name": "Demo Reviewer",
            "license_id": "LIC-12345",
            "signed_at": "2025-09-27T12:00:00Z"
        },
        "jurisdiction": "VARA",
        "reg_version": "1.0",
        "hashes": {
            "erb": "erb-hash-value",
            "results": "results-hash-value"
        },
        "engine_version": "assess-1.0.0"
    }
    
    # HTTP 200 OK with verification data
    return JSONResponse(status_code=200, content=response)
```""")
    print()
    
    print("#" * 60)
    print("SUCCESS: This is how signature verification should work")
    print("#" * 60)
    print()
    print("The key points for success:")
    print("1. Exactly the same data is used for signing and verification")
    print("2. No modifications to the snapshot between signing and verification")
    print("3. The same keys are used for both operations")
    print("4. The build_signature_payload function works consistently")

if __name__ == "__main__":
    show_successful_verification_example()