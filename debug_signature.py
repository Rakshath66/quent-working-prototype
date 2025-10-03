#!/usr/bin/env python3

import sys
import json
import base64
import copy
from pathlib import Path

# Add the project root to the path so we can import the modules
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

from engine.crypto import verify_signature
from api.main import build_signature_payload, canonical_json_bytes

def debug_signature_verification():
    """Debug signature verification with an existing signed snapshot"""
    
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
    
    if not signature_b64 or not pubkey_b64:
        print("Missing signature or public key in snapshot")
        return False
    
    print(f"Signature: {signature_b64}")
    print(f"Public Key: {pubkey_b64}")
    
    # Build the payload that was signed
    payload_bytes = build_signature_payload(snapshot)
    
    # Also get the canonical JSON of the full snapshot to compare
    full_snapshot_bytes = canonical_json_bytes(snapshot)
    
    print(f"Payload length: {len(payload_bytes)} bytes")
    print(f"Full snapshot length: {len(full_snapshot_bytes)} bytes")
    
    # Try to verify the signature
    is_valid = verify_signature(payload_bytes, signature_b64, pubkey_b64)
    
    print(f"Signature valid: {is_valid}")
    
    if not is_valid:
        print("Signature verification failed!")
        # Let's check what might be different
        try:
            signature = base64.b64decode(signature_b64)
            print(f"Signature bytes: {len(signature)} bytes")
        except Exception as e:
            print(f"Failed to decode signature: {e}")
            
        try:
            pubkey = base64.b64decode(pubkey_b64)
            print(f"Public key bytes: {len(pubkey)} bytes")
        except Exception as e:
            print(f"Failed to decode public key: {e}")
        
        # Let's also check what the snapshot looks like after building the payload
        # by creating a copy and removing the signature
        snapshot_copy = copy.deepcopy(snapshot)
        reviewer_copy = snapshot_copy.get("reviewer") or {}
        reviewer_copy.pop("signature_proof", None)
        snapshot_copy["reviewer"] = reviewer_copy
        
        payload_rebuilt = canonical_json_bytes(snapshot_copy)
        print(f"Rebuilt payload length: {len(payload_rebuilt)} bytes")
        print(f"Payloads match: {payload_bytes == payload_rebuilt}")
        
        # Print first 200 characters of each to see differences
        print(f"Original payload (first 200 chars): {payload_bytes[:200]}")
        print(f"Rebuilt payload (first 200 chars): {payload_rebuilt[:200]}")
        
        return False
    
    print("✓ Signature verification successful!")
    return True

if __name__ == "__main__":
    print("Debugging signature verification...")
    success = debug_signature_verification()
    if success:
        print("\n✓ Debug test passed! Signature verification is working correctly.")
    else:
        print("\n✗ Debug test failed! There's an issue with signature verification.")