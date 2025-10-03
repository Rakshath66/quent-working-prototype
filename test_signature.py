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

def test_signature_verification():
    """Test signature verification with an existing signed snapshot"""
    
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
    
    # Verify the signature
    is_valid = verify_signature(payload_bytes, signature_b64, pubkey_b64)
    
    print(f"Signature valid: {is_valid}")
    
    if not is_valid:
        print("Signature verification failed!")
        # Let's check what might be different
        print(f"Payload length: {len(payload_bytes)} bytes")
        
        # Try to decode the signature and public key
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
        
        return False
    
    print("✓ Signature verification successful!")
    return True

if __name__ == "__main__":
    print("Testing signature verification...")
    success = test_signature_verification()
    if success:
        print("\n✓ Test passed! Signature verification is working correctly.")
    else:
        print("\n✗ Test failed! There's an issue with signature verification.")