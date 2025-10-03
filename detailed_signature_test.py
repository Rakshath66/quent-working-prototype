#!/usr/bin/env python3

import sys
import json
import base64
import copy
from pathlib import Path

# Add the project root to the path so we can import the modules
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

def detailed_signature_verification():
    """Detailed test of signature verification"""
    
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
    
    # Build the payload that was signed (using the same function as in main.py)
    from api.main import build_signature_payload
    payload_bytes = build_signature_payload(snapshot)
    
    print(f"Payload length: {len(payload_bytes)} bytes")
    
    # Try to decode the signature and public key
    try:
        signature = base64.b64decode(signature_b64)
        print(f"Signature bytes: {len(signature)} bytes")
    except Exception as e:
        print(f"Failed to decode signature: {e}")
        return False
        
    try:
        pubkey_bytes = base64.b64decode(pubkey_b64)
        print(f"Public key bytes: {len(pubkey_bytes)} bytes")
        
        # Try to create the public key object
        pub = Ed25519PublicKey.from_public_bytes(pubkey_bytes)
        print("Public key object created successfully")
    except Exception as e:
        print(f"Failed to create public key object: {e}")
        return False
    
    # Try to verify the signature step by step
    try:
        print("Attempting signature verification...")
        pub.verify(signature, payload_bytes)
        print("✓ Signature verification successful!")
        return True
    except Exception as e:
        print(f"✗ Signature verification failed: {e}")
        print(f"Error type: {type(e)}")
        return False

if __name__ == "__main__":
    print("Performing detailed signature verification...")
    success = detailed_signature_verification()
    if success:
        print("\n✓ Detailed test passed! Signature verification is working correctly.")
    else:
        print("\n✗ Detailed test failed! There's an issue with signature verification.")