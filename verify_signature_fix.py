#!/usr/bin/env python3
"""
Simple verification script to test if the signature fix is working
"""

import os
import sys
import json
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_signature_process():
    """Test the complete signature process"""
    print("Testing signature process...")
    
    try:
        # Import required modules
        from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
        from engine.hashutil import canonical_json_bytes
        import copy
        import base64
        
        # Set up data directory
        os.environ["DATA_DIR"] = "./data"
        Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
        
        # Load keys
        print("1. Loading Ed25519 keys...")
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        if private_key is None:
            print("❌ ERROR: Private key not loaded")
            return False
        print(f"   ✓ Loaded key ID: {key_id}")
        
        # Create test data
        print("2. Creating test snapshot...")
        snapshot = {
            "snapshot_id": "test-verification-123",
            "jurisdiction": "VARA",
            "status": "draft",
            "reviewer": {
                "name": "Test Reviewer",
                "license_id": "TEST-001",
                "key_id": key_id,
                "reviewer_pubkey": pubkey_b64,
                "signed_at": "2025-01-01T10:00:00Z",
            }
        }
        print("   ✓ Created test snapshot")
        
        # Build signature payload function (copy of the one in main.py)
        def build_signature_payload(snapshot):
            snapshot_copy = copy.deepcopy(snapshot)
            reviewer = snapshot_copy.get("reviewer") or {}
            reviewer.pop("signature_proof", None)
            snapshot_copy["reviewer"] = reviewer
            snapshot_copy.pop("_last_verified", None)
            return canonical_json_bytes(snapshot_copy)
        
        # Build payload
        print("3. Building signature payload...")
        payload = build_signature_payload(snapshot)
        print(f"   ✓ Built payload ({len(payload)} bytes)")
        
        # Sign
        print("4. Signing payload...")
        signature = sign_payload(payload, private_key)
        print(f"   ✓ Signed payload ({len(signature)} chars)")
        
        # Add signature to snapshot
        snapshot["reviewer"]["signature_proof"] = signature
        snapshot["status"] = "active"
        
        # Build verify payload
        print("5. Building verification payload...")
        verify_payload = build_signature_payload(snapshot)
        print(f"   ✓ Built verification payload ({len(verify_payload)} bytes)")
        
        # Check payloads match
        if payload != verify_payload:
            print("❌ ERROR: Signing and verification payloads don't match")
            return False
        print("   ✓ Payloads match")
        
        # Verify
        print("6. Verifying signature...")
        reviewer = snapshot.get("reviewer", {})
        sig = reviewer.get("signature_proof")
        pub = reviewer.get("reviewer_pubkey")
        
        if not sig or not pub:
            print("❌ ERROR: Missing signature or pubkey")
            return False
            
        result = verify_signature(verify_payload, sig, pub)
        print(f"   ✓ Verification result: {result}")
        
        if result:
            print("\n✅ SIGNATURE PROCESS WORKING CORRECTLY")
            print("The signature verification fix is working.")
            return True
        else:
            print("\n❌ SIGNATURE VERIFICATION FAILED")
            print("There's an issue with the signature process.")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Signature Fix Verification Script")
    print("=" * 40)
    
    success = test_signature_process()
    
    print("\n" + "=" * 40)
    if success:
        print("✅ TEST PASSED - Signature fix is working")
    else:
        print("❌ TEST FAILED - Signature fix needs attention")
    print("=" * 40)