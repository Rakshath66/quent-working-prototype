#!/usr/bin/env python3
"""
Simple debug test to check signature verification
"""

import os
import sys
import json
import base64
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up basic environment
os.environ["DATA_DIR"] = "./data"

from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
from api.main import build_signature_payload, save_snapshot, load_snapshot


def main():
    print("Simple signature debug test")
    
    # Create directories
    Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
    
    # Create a simple snapshot
    snapshot = {
        "snapshot_id": "simple-test-123",
        "jurisdiction": "VARA",
        "status": "draft",
        "reviewer": None
    }
    
    print("1. Created test snapshot")
    
    # Save it
    save_snapshot(snapshot)
    print("2. Saved snapshot")
    
    # Load it
    loaded = load_snapshot("simple-test-123")
    print("3. Loaded snapshot")
    print(f"   Status: {loaded['status']}")
    
    # Load keys
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        print("ERROR: No private key available")
        return False
        
    print("4. Loaded keys")
    
    # Add reviewer info
    loaded["reviewer"] = {
        "name": "Test Reviewer",
        "license_id": "TEST-001",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": "2025-01-01T10:00:00Z",
    }
    
    # Build payload
    payload = build_signature_payload(loaded)
    print(f"5. Built payload ({len(payload)} bytes)")
    
    # Sign
    signature = sign_payload(payload, private_key)
    print(f"6. Signed payload ({len(signature)} chars)")
    
    # Add signature
    loaded["reviewer"]["signature_proof"] = signature
    loaded["status"] = "active"
    
    # Save signed snapshot
    save_snapshot(loaded)
    print("7. Saved signed snapshot")
    
    # Load and verify
    signed = load_snapshot("simple-test-123")
    print("8. Loaded signed snapshot")
    print(f"   Status: {signed['status']}")
    
    # Build verify payload
    verify_payload = build_signature_payload(signed)
    print(f"9. Built verify payload ({len(verify_payload)} bytes)")
    
    # Check payloads
    print(f"   Payloads match: {payload == verify_payload}")
    
    # Verify
    reviewer = signed.get("reviewer", {})
    sig = reviewer.get("signature_proof")
    pub = reviewer.get("reviewer_pubkey")
    
    if sig and pub:
        result = verify_signature(verify_payload, sig, pub)
        print(f"10. Verification result: {result}")
        return result
    else:
        print("ERROR: Missing signature or pubkey")
        return False


if __name__ == "__main__":
    try:
        success = main()
        print(f"\nTest {'PASSED' if success else 'FAILED'}")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()