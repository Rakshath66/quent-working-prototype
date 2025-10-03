#!/usr/bin/env python3
"""
Detailed debug script to trace signature verification issue
"""

import os
import sys
import json
import base64
import copy
from pathlib import Path

# Add project to path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def detailed_debug():
    """Detailed debug of signature verification issue"""
    
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()
    
    print("=== DETAILED SIGNATURE VERIFICATION DEBUG ===")
    
    # Check environment variables
    print("\n1. Environment Variables Check:")
    key_id_env = os.environ.get('ED25519_KEY_ID')
    priv_key_env = os.environ.get('ED25519_PRIVATE_KEY_B64')
    pub_key_env = os.environ.get('REVIEWER_PUBKEY_B64')
    
    print(f"   ED25519_KEY_ID: {key_id_env}")
    print(f"   PRIVATE KEY SET: {bool(priv_key_env)}")
    print(f"   PUBLIC KEY SET: {bool(pub_key_env)}")
    
    if not priv_key_env or not pub_key_env:
        print("   ❌ ERROR: Missing required environment variables!")
        return
    
    # Load keys
    print("\n2. Loading Keys:")
    try:
        from engine.crypto import load_ed25519_keys_from_env
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        print(f"   ✓ Loaded key ID: {key_id}")
        print(f"   ✓ Private key loaded: {private_key is not None}")
        print(f"   ✓ Public key: {pubkey_b64[:30]}...")
    except Exception as e:
        print(f"   ❌ ERROR loading keys: {e}")
        return
    
    # Check data directory
    print("\n3. Checking Data Directory:")
    data_dir = Path("./data/snapshots")
    if not data_dir.exists():
        print("   ❌ Data directory doesn't exist!")
        return
    
    # List snapshot files
    snapshot_files = list(data_dir.glob("*.json"))
    print(f"   Found {len(snapshot_files)} snapshot files:")
    for f in snapshot_files:
        print(f"     - {f.name}")
        
    if not snapshot_files:
        print("   ❌ No snapshot files found!")
        return
    
    # Load the most recent snapshot
    snapshot_file = snapshot_files[0]
    print(f"\n4. Loading Snapshot: {snapshot_file.name}")
    
    try:
        with open(snapshot_file, 'r') as f:
            snapshot = json.load(f)
    except Exception as e:
        print(f"   ❌ ERROR loading snapshot: {e}")
        return
        
    print(f"   ✓ Snapshot ID: {snapshot.get('snapshot_id')}")
    print(f"   ✓ Status: {snapshot.get('status')}")
    
    # Check reviewer data
    reviewer = snapshot.get('reviewer', {})
    print(f"   ✓ Reviewer name: {reviewer.get('name')}")
    print(f"   ✓ Signature proof present: {'signature_proof' in reviewer}")
    print(f"   ✓ Public key present: {'reviewer_pubkey' in reviewer}")
    
    # Check if this is a signed snapshot
    if snapshot.get('status') != 'active':
        print("   ⚠️  Snapshot is not signed yet!")
        return
        
    if 'signature_proof' not in reviewer:
        print("   ⚠️  No signature proof found in snapshot!")
        return
    
    signature = reviewer.get('signature_proof')
    pubkey = reviewer.get('reviewer_pubkey')
    
    print(f"   ✓ Signature: {signature[:30]}...")
    print(f"   ✓ Public key from snapshot: {pubkey[:30]}...")
    
    # Compare public keys
    if pubkey != pubkey_b64:
        print("   ⚠️  WARNING: Public key in snapshot doesn't match environment public key!")
        print(f"     Environment: {pubkey_b64[:30]}...")
        print(f"     Snapshot:    {pubkey[:30]}...")
    
    print("\n5. Building Signature Payload:")
    try:
        from api.main import build_signature_payload
        payload_bytes = build_signature_payload(snapshot)
        print(f"   ✓ Payload size: {len(payload_bytes)} bytes")
        print(f"   ✓ Payload (first 100 chars): {payload_bytes[:100]}")
    except Exception as e:
        print(f"   ❌ ERROR building signature payload: {e}")
        return
    
    print("\n6. Verifying Signature:")
    try:
        from engine.crypto import verify_signature
        is_valid = verify_signature(payload_bytes, signature, pubkey)
        print(f"   Signature valid: {is_valid}")
        
        if not is_valid:
            print("\n   ❌ SIGNATURE VERIFICATION FAILED!")
            print("   This indicates that the data being verified doesn't match what was signed.")
            
            # Let's debug what's different
            print("\n7. Detailed Payload Analysis:")
            
            # Show what gets removed from the payload
            snapshot_copy = copy.deepcopy(snapshot)
            reviewer_copy = snapshot_copy.get("reviewer") or {}
            has_signature = "signature_proof" in reviewer_copy
            reviewer_copy.pop("signature_proof", None)
            snapshot_copy["reviewer"] = reviewer_copy
            
            print(f"   Original snapshot has signature_proof: {has_signature}")
            print(f"   After removal has signature_proof: {'signature_proof' in snapshot_copy.get('reviewer', {})}")
            
            # Show the actual payload that gets signed
            from engine.hashutil import canonical_json_bytes
            actual_payload = canonical_json_bytes(snapshot_copy)
            print(f"   Actual payload size: {len(actual_payload)} bytes")
            print(f"   Actual payload (first 100 chars): {actual_payload[:100]}")
            
            # Let's also check what happens if we rebuild the snapshot
            print("\n8. Rebuilding Snapshot for Comparison:")
            rebuilt_snapshot = copy.deepcopy(snapshot)
            rebuilt_reviewer = rebuilt_snapshot.get("reviewer") or {}
            rebuilt_reviewer.pop("signature_proof", None)
            rebuilt_snapshot["reviewer"] = rebuilt_reviewer
            
            rebuilt_payload = canonical_json_bytes(rebuilt_snapshot)
            print(f"   Rebuilt payload size: {len(rebuilt_payload)} bytes")
            print(f"   Rebuilt payload matches: {actual_payload == rebuilt_payload}")
            
            # Try to sign and verify with the same data
            print("\n9. Testing Sign/Verify Cycle:")
            try:
                from engine.crypto import sign_payload
                new_signature = sign_payload(actual_payload, private_key)
                print(f"   ✓ New signature generated: {new_signature[:30]}...")
                
                # Verify the new signature
                new_valid = verify_signature(actual_payload, new_signature, pubkey)
                print(f"   ✓ New signature verification: {new_valid}")
                
                # Verify the original signature with the same payload
                orig_valid = verify_signature(actual_payload, signature, pubkey)
                print(f"   ✓ Original signature verification: {orig_valid}")
                
                if not orig_valid:
                    print("\n   🔍 ROOT CAUSE IDENTIFIED:")
                    print("   The original signature doesn't match the current payload.")
                    print("   This means the snapshot was modified after signing.")
                    
            except Exception as e:
                print(f"   ❌ ERROR in sign/verify cycle: {e}")
        else:
            print("\n   ✅ SIGNATURE VERIFICATION SUCCEEDED!")
            print("   This should not happen if you're getting signature_invalid from the API.")
            
    except Exception as e:
        print(f"   ❌ ERROR during verification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    detailed_debug()