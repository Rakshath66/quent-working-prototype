#!/usr/bin/env python3
"""
Debug script to check signature verification issue
"""

import os
import sys
import json
from pathlib import Path

# Add project to path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def debug_signature_issue():
    """Debug the signature verification issue"""
    
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()
    
    # Check if keys are loaded
    print("Environment Variables Check:")
    print(f"ED25519_KEY_ID: {os.environ.get('ED25519_KEY_ID', 'NOT SET')}")
    print(f"PRIVATE KEY SET: {bool(os.environ.get('ED25519_PRIVATE_KEY_B64'))}")
    print(f"PUBLIC KEY SET: {bool(os.environ.get('REVIEWER_PUBKEY_B64'))}")
    
    # Check data directory
    data_dir = Path("./data/snapshots")
    if not data_dir.exists():
        print("Data directory doesn't exist!")
        return
        
    # List snapshot files
    snapshot_files = list(data_dir.glob("*.json"))
    print(f"\nFound {len(snapshot_files)} snapshot files:")
    for f in snapshot_files:
        print(f"  - {f.name}")
        
    if not snapshot_files:
        print("No snapshot files found!")
        return
        
    # Load the most recent snapshot
    snapshot_file = snapshot_files[0]
    print(f"\nLoading snapshot: {snapshot_file.name}")
    
    with open(snapshot_file, 'r') as f:
        snapshot = json.load(f)
        
    print(f"Snapshot ID: {snapshot.get('snapshot_id')}")
    print(f"Status: {snapshot.get('status')}")
    
    # Check reviewer data
    reviewer = snapshot.get('reviewer', {})
    print(f"Reviewer name: {reviewer.get('name')}")
    print(f"Signature proof present: {'signature_proof' in reviewer}")
    print(f"Public key present: {'reviewer_pubkey' in reviewer}")
    
    # Check if this is a signed snapshot
    if snapshot.get('status') != 'active':
        print("Snapshot is not signed yet!")
        return
        
    if 'signature_proof' not in reviewer:
        print("No signature proof found in snapshot!")
        return
        
    print("\nTesting signature verification...")
    
    try:
        # Import required functions
        from engine.crypto import load_ed25519_keys_from_env, verify_signature
        from api.main import build_signature_payload
        
        # Load keys
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        print(f"Loaded key ID: {key_id}")
        
        # Get signature and public key from snapshot
        signature = reviewer.get('signature_proof')
        pubkey = reviewer.get('reviewer_pubkey')
        
        if not signature:
            print("ERROR: No signature found in snapshot!")
            return
            
        if not pubkey:
            print("ERROR: No public key found in snapshot!")
            return
            
        # Build verification payload
        payload_bytes = build_signature_payload(snapshot)
        print(f"Payload size: {len(payload_bytes)} bytes")
        
        # Verify signature
        is_valid = verify_signature(payload_bytes, signature, pubkey)
        print(f"Signature valid: {is_valid}")
        
        if not is_valid:
            print("\nSIGNATURE VERIFICATION FAILED!")
            print("This indicates that the data being verified doesn't match what was signed.")
            print("Possible causes:")
            print("1. Snapshot was modified after signing")
            print("2. Different keys used for signing and verification")
            print("3. Environment variables changed between signing and verification")
        else:
            print("\nSIGNATURE VERIFICATION SUCCEEDED!")
            
    except Exception as e:
        print(f"ERROR during verification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_signature_issue()