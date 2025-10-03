#!/usr/bin/env python3

import sys
import json
import base64
import copy
from pathlib import Path

# Add the project root to the path so we can import the modules
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

from api.main import build_signature_payload, canonical_json_bytes

def compare_snapshot_signing():
    """Compare what was signed with what we're trying to verify"""
    
    # Load the signed snapshot
    snapshot_path = Path("/Users/rakshathushetty/Desktop/quent/data/snapshots/qlx-a4b74a000148890d.json")
    
    if not snapshot_path.exists():
        print("Signed snapshot not found")
        return False
        
    with open(snapshot_path, 'r') as f:
        snapshot = json.load(f)
    
    # Extract signature and public key
    reviewer = snapshot.get("reviewer") or {}
    signature_b64 = reviewer.get("signature_proof")
    pubkey_b64 = reviewer.get("reviewer_pubkey")
    signed_at = reviewer.get("signed_at")
    
    if not signature_b64 or not pubkey_b64:
        print("Missing signature or public key in snapshot")
        return False
    
    print(f"Snapshot signed at: {signed_at}")
    
    # Build the payload that should have been signed
    payload_bytes = build_signature_payload(snapshot)
    
    # Let's also manually construct what the payload should look like
    # by removing the signature and creating canonical JSON
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer_copy = snapshot_copy.get("reviewer") or {}
    reviewer_copy.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer_copy
    
    manual_payload = canonical_json_bytes(snapshot_copy)
    
    print(f"Payload from build_signature_payload: {len(payload_bytes)} bytes")
    print(f"Manual payload: {len(manual_payload)} bytes")
    print(f"Payloads match: {payload_bytes == manual_payload}")
    
    if payload_bytes != manual_payload:
        print("ERROR: Payloads don't match!")
        print(f"First 100 bytes of build_signature_payload: {payload_bytes[:100]}")
        print(f"First 100 bytes of manual payload: {manual_payload[:100]}")
        return False
    
    # Let's also check if there are any other fields that might affect verification
    print("\nChecking for potential issues:")
    print(f"Status: {snapshot.get('status')}")
    print(f"Anchor: {snapshot.get('anchor')}")
    
    # The issue might be that the snapshot was modified after signing
    # Let's check the file modification time vs the signed time
    import os
    file_mtime = os.path.getmtime(snapshot_path)
    print(f"File last modified: {file_mtime}")
    
    # Try to verify with the cryptography library directly
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    
    try:
        signature = base64.b64decode(signature_b64)
        pubkey_bytes = base64.b64decode(pubkey_b64)
        pub = Ed25519PublicKey.from_public_bytes(pubkey_bytes)
        
        print("\nAttempting direct verification...")
        pub.verify(signature, payload_bytes)
        print("✓ Direct verification successful!")
        return True
    except Exception as e:
        print(f"✗ Direct verification failed: {e}")
        return False

if __name__ == "__main__":
    print("Comparing snapshot signing...")
    success = compare_snapshot_signing()
    if success:
        print("\n✓ Comparison successful!")
    else:
        print("\n✗ Comparison failed!")