#!/usr/bin/env python3

import sys
import json
import base64
import copy
from pathlib import Path

# Add the project root to the path so we can import the modules
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

from api.main import build_signature_payload, canonical_json_bytes, sha256_hex
from engine.crypto import sign_payload, load_ed25519_keys_from_env

def simulate_signing_process():
    """Simulate the exact signing process to understand the issue"""
    
    # Load the signed snapshot
    snapshot_path = Path("/Users/rakshathushetty/Desktop/quent/data/snapshots/qlx-a4b74a000148890d.json")
    
    if not snapshot_path.exists():
        print("Signed snapshot not found")
        return False
        
    with open(snapshot_path, 'r') as f:
        original_snapshot = json.load(f)
    
    print("Simulating signing process...")
    
    # Step 1: Create a copy of the snapshot as it would be during signing
    snapshot = copy.deepcopy(original_snapshot)
    
    # Step 2: Remove any existing signature
    if "reviewer" in snapshot and snapshot["reviewer"]:
        snapshot["reviewer"].pop("signature_proof", None)
    
    # Step 3: Build the payload that would be signed
    payload_bytes = build_signature_payload(snapshot)
    print(f"Payload to be signed: {len(payload_bytes)} bytes")
    
    # Step 4: Load the private key and sign the payload
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        print("Private key not available")
        return False
    
    # Verify that the public key matches what's in the snapshot
    if pubkey_b64 != original_snapshot["reviewer"]["reviewer_pubkey"]:
        print("Public key mismatch!")
        print(f"Environment pubkey: {pubkey_b64}")
        print(f"Snapshot pubkey: {original_snapshot['reviewer']['reviewer_pubkey']}")
        return False
    
    signature_b64 = sign_payload(payload_bytes, private_key)
    print(f"Generated signature: {signature_b64}")
    print(f"Original signature: {original_snapshot['reviewer']['signature_proof']}")
    
    # Step 5: Check if signatures match
    if signature_b64 == original_snapshot["reviewer"]["signature_proof"]:
        print("✓ Signatures match!")
    else:
        print("✗ Signatures don't match!")
        return False
    
    # Step 6: Try to verify the generated signature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    
    try:
        signature = base64.b64decode(signature_b64)
        pubkey_bytes = base64.b64decode(pubkey_b64)
        pub = Ed25519PublicKey.from_public_bytes(pubkey_bytes)
        
        print("\nVerifying generated signature...")
        pub.verify(signature, payload_bytes)
        print("✓ Generated signature verification successful!")
    except Exception as e:
        print(f"✗ Generated signature verification failed: {e}")
        return False
    
    # Step 7: Now try to verify the original signature on the same payload
    try:
        original_signature = base64.b64decode(original_snapshot["reviewer"]["signature_proof"])
        pubkey_bytes = base64.b64decode(pubkey_b64)
        pub = Ed255519PublicKey.from_public_bytes(pubkey_bytes)
        
        print("\nVerifying original signature on generated payload...")
        pub.verify(original_signature, payload_bytes)
        print("✓ Original signature verification successful!")
        return True
    except Exception as e:
        print(f"✗ Original signature verification failed: {e}")
        
        # Let's try to understand what was actually signed by looking at the snapshot
        # as it existed during signing
        print("\nAnalyzing the issue...")
        
        # Let's check if there are any differences in the snapshot structure
        print("Original snapshot reviewer keys:", list(original_snapshot["reviewer"].keys()))
        print("Generated snapshot reviewer keys:", list(snapshot["reviewer"].keys()))
        
        return False

if __name__ == "__main__":
    print("Simulating signing process...")
    success = simulate_signing_process()
    if success:
        print("\n✓ Simulation successful!")
    else:
        print("\n✗ Simulation failed!")