#!/usr/bin/env python3
"""
Quick test to verify the signature process works correctly
"""

import os
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def test_signature_process():
    print("Testing signature process...")
    
    try:
        # Import required modules
        from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
        from api.main import build_signature_payload, canonical_json_bytes
        from engine.hashutil import sha256_hex
        
        # Load keys
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        if private_key is None:
            print("ERROR: Private key not available")
            return False
            
        print(f"✓ Keys loaded (key_id: {key_id})")
        
        # Create test snapshot
        snapshot = {
            "snapshot_id": "test-123",
            "jurisdiction": "VARA",
            "status": "draft",
            "reviewer": {
                "name": "Test Reviewer",
                "license_id": "TEST-001"
            }
        }
        
        print("✓ Test snapshot created")
        
        # Build signature payload (before signing)
        payload_before = build_signature_payload(snapshot)
        payload_hash_before = sha256_hex(payload_before).hexdigest()
        print(f"✓ Payload built (hash: {payload_hash_before[:16]}...)")
        
        # Sign the payload
        signature_b64 = sign_payload(payload_before, private_key)
        print(f"✓ Payload signed ({len(signature_b64)} chars)")
        
        # Add signature to snapshot
        snapshot["reviewer"]["signature_proof"] = signature_b64
        snapshot["status"] = "active"
        
        # Build signature payload (after signing, for verification)
        payload_after = build_signature_payload(snapshot)
        payload_hash_after = sha256_hex(payload_after).hexdigest()
        print(f"✓ Verification payload built (hash: {payload_hash_after[:16]}...)")
        
        # Check if payloads match
        payloads_match = payload_before == payload_after
        print(f"✓ Payloads match: {payloads_match}")
        
        if not payloads_match:
            print("ERROR: Payloads don't match!")
            print(f"  Before length: {len(payload_before)}")
            print(f"  After length: {len(payload_after)}")
            return False
        
        # Verify signature
        is_valid = verify_signature(payload_after, signature_b64, pubkey_b64)
        print(f"✓ Signature verification: {is_valid}")
        
        return is_valid
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_signature_process()
    if success:
        print("\n✓ Signature process test PASSED")
    else:
        print("\n✗ Signature process test FAILED")
    sys.exit(0 if success else 1)