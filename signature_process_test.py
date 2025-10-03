#!/usr/bin/env python3
"""
Simple signature test to demonstrate the process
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
    print("=== SIGNATURE PROCESS TEST ===")
    
    try:
        # Import required modules
        from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
        from api.main import build_signature_payload, canonical_json_bytes
        from engine.hashutil import sha256_hex
        
        # Load keys
        print("1. Loading Ed25519 keys...")
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        if private_key is None:
            print("ERROR: Private key not available")
            return False
            
        print(f"   ✓ Keys loaded successfully")
        print(f"   Key ID: {key_id}")
        print(f"   Public key: {pubkey_b64[:20]}...")
        
        # Create test data (this represents what gets signed)
        print("\n2. Creating test data...")
        test_data = {
            "snapshot_id": "test-12345",
            "jurisdiction": "VARA",
            "status": "draft",
            "reviewer": {
                "name": "Test Reviewer",
                "license_id": "TEST-001",
                "key_id": key_id,
                "reviewer_pubkey": pubkey_b64,
                "signed_at": "2025-09-27T12:00:00Z",
                "attestation_text": "Test attestation"
            }
        }
        
        print("   ✓ Test data created")
        
        # Build signature payload (what gets signed)
        print("\n3. Building signature payload...")
        payload_bytes = build_signature_payload(test_data)
        payload_hash = sha256_hex(payload_bytes).hexdigest()
        print(f"   ✓ Payload built")
        print(f"   Payload hash: {payload_hash[:16]}...")
        print(f"   Payload size: {len(payload_bytes)} bytes")
        
        # Sign the payload
        print("\n4. Signing payload...")
        signature_b64 = sign_payload(payload_bytes, private_key)
        print(f"   ✓ Payload signed")
        print(f"   Signature: {signature_b64[:20]}...")
        print(f"   Signature length: {len(signature_b64)} characters")
        
        # Add signature to test data (simulating what happens in sign endpoint)
        print("\n5. Adding signature to test data...")
        test_data_with_signature = test_data.copy()
        test_data_with_signature["reviewer"]["signature_proof"] = signature_b64
        test_data_with_signature["status"] = "active"
        print("   ✓ Signature added")
        print(f"   New status: {test_data_with_signature['status']}")
        
        # Build verification payload (what gets verified)
        print("\n6. Building verification payload...")
        verification_payload = build_signature_payload(test_data_with_signature)
        verification_hash = sha256_hex(verification_payload).hexdigest()
        print(f"   ✓ Verification payload built")
        print(f"   Verification hash: {verification_hash[:16]}...")
        print(f"   Verification size: {len(verification_payload)} bytes")
        
        # Compare payloads
        print("\n7. Comparing payloads...")
        payloads_match = payload_bytes == verification_payload
        print(f"   Payloads match: {payloads_match}")
        
        if not payloads_match:
            print("   *** PAYLOAD MISMATCH DETECTED ***")
            print(f"   Original payload hash: {payload_hash[:16]}...")
            print(f"   Verification payload hash: {verification_hash[:16]}...")
            print("   This is the root cause of signature verification failure!")
            return False
        
        # Verify signature
        print("\n8. Verifying signature...")
        is_valid = verify_signature(verification_payload, signature_b64, pubkey_b64)
        print(f"   Signature valid: {is_valid}")
        
        if is_valid:
            print("\n=== TEST RESULT: SIGNATURE VERIFICATION SUCCESSFUL ===")
            print("The signature process is working correctly in isolation.")
            print("If you're getting 'signature_invalid' in the API, the issue is:")
            print("- The snapshot is being modified between signing and verification")
            print("- There's a difference in how the snapshot is saved vs. loaded")
        else:
            print("\n=== TEST RESULT: SIGNATURE VERIFICATION FAILED ===")
            print("There's an issue with the signature process itself.")
            
        return is_valid
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_signature_process()
    sys.exit(0 if success else 1)