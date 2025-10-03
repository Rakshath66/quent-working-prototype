#!/usr/bin/env python3
"""
Final test to demonstrate the signature fix works correctly
"""
import os
import sys
import json
import copy
from pathlib import Path
from datetime import datetime, timezone

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def demonstrate_fix():
    """Demonstrate that the signature fix works correctly"""
    print("=== DEMONSTRATING SIGNATURE FIX ===")
    print()
    
    # Import required functions
    from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
    from engine.hashutil import canonical_json_bytes
    from api.main import build_signature_payload
    
    # Load keys
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        print("ERROR: ED25519 private key not set")
        return False
    
    print("1. Loaded ED25519 keys successfully")
    
    # Create a realistic snapshot similar to what would be created in the app
    snapshot = {
        "snapshot_id": "qlx-test-fix-demo",
        "jurisdiction": "VARA",
        "reg_version": "1.0",
        "as_of": "2025-09-27",
        "input_hashes": [
            {"filename": "aml_kyc_policy.docx", "sha256": "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2"},
            {"filename": "tokenomics.xlsx", "sha256": "b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3"},
            {"filename": "whitepaper.pdf", "sha256": "c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4"}
        ],
        "outcomes": [
            {
                "obligation_id": "1.1.1",
                "status": "pass",
                "evidence": [{"ref": "doc1:15", "ocr": True}],
                "overridden_by": None
            },
            {
                "obligation_id": "1.2.3",
                "status": "fail",
                "evidence": [{"ref": "doc2:25", "ocr": False}],
                "overridden_by": None
            }
        ],
        "flags": {"stablecoin": False, "custody": True, "shariah": False, "sanctions": True},
        "engine_version": "assess-1.0.0",
        "plaintext_expanded": False,
        "revocation": {"status": "active", "revoked_by": None, "reason": None, "ts": None},
        "attestation": {
            "tee": {
                "ok": False,
                "image_hash": "sha384:dummy",
                "notes": "PoC software boundary only",
                "ts": None,
                "attestation_report": None,
                "vendor": None,
                "policy": {"allowlist_id": "poc-allowlist", "kms_release": False},
            }
        },
        "anchor": {"chain": "sepolia", "tx": None},
        "status": "draft",
        "hashes": {
            "erb": "test-erb-hash-value-for-demo",
            "results": "test-results-hash-value-for-demo"
        }
    }
    
    print("2. Created test snapshot with realistic data")
    
    # Add reviewer information (as would happen during signing)
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attestation_text = f"I, Demo Reviewer, licensed DEMO-LIC-789, reviewed the listed materials and attest that the outcomes reflect a professional opinion as of {now_iso}."
    
    snapshot["reviewer"] = {
        "name": "Demo Reviewer",
        "license_id": "DEMO-LIC-789",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": attestation_text,
    }
    
    print("3. Added reviewer information")
    
    # Build signature payload (BEFORE signing) - this is what happens in /review/{snapshot_id}/sign
    print("\n4. Building signature payload for signing...")
    signing_payload = build_signature_payload(snapshot)
    signing_size = len(signing_payload)
    signing_hash = hash(signing_payload)
    print(f"   Signing payload size: {signing_size} bytes")
    print(f"   Signing payload hash: {signing_hash}")
    
    # Sign the payload - this is what happens in /review/{snapshot_id}/sign
    print("\n5. Signing the payload...")
    signature_b64 = sign_payload(signing_payload, private_key)
    print(f"   Signature created successfully")
    
    # Add signature to snapshot (as would happen after signing)
    snapshot["reviewer"]["signature_proof"] = signature_b64
    snapshot["status"] = "active"
    
    # Simulate what happens during actual signing - update anchor with complex transaction data
    # This is what would happen in the anchor_snapshot function
    snapshot["anchor"] = {
        "chain": "sepolia",
        "tx": "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
        "chain_id": 11155111,
        "dry_run": False,
        "reason": None
    }
    
    # Update revocation status (as would happen during signing)
    snapshot["revocation"] = {
        "status": "active",
        "revoked_by": None,
        "reason": None,
        "ts": None
    }
    
    print("6. Added signature and updated anchor/revocation with complex data")
    print(f"   Anchor now has tx: {snapshot['anchor']['tx'][:20]}...")
    print(f"   Anchor has additional fields: chain_id, dry_run")
    
    # Now simulate verification - this is what happens in /verify
    print("\n7. Building verification payload from signed snapshot...")
    verification_payload = build_signature_payload(snapshot)
    verification_size = len(verification_payload)
    verification_hash = hash(verification_payload)
    print(f"   Verification payload size: {verification_size} bytes")
    print(f"   Verification payload hash: {verification_hash}")
    
    # Compare payloads
    print("\n8. Comparing signing and verification payloads...")
    size_diff = verification_size - signing_size
    hashes_match = signing_hash == verification_hash
    payloads_match = signing_payload == verification_payload
    
    print(f"   Size difference: {size_diff} bytes")
    print(f"   Hashes match: {hashes_match}")
    print(f"   Payloads identical: {payloads_match}")
    
    if not payloads_match:
        print("\n   ERROR: Payloads differ!")
        # Show first difference
        min_len = min(len(signing_payload), len(verification_payload))
        for i in range(min_len):
            if signing_payload[i] != verification_payload[i]:
                print(f"   First difference at byte {i}")
                break
        return False
    else:
        print("   ✓ Payloads are identical")
    
    # Verify signature - this is what happens in /verify
    print("\n9. Verifying signature...")
    try:
        is_valid = verify_signature(verification_payload, signature_b64, pubkey_b64)
        print(f"   Signature valid: {is_valid}")
        
        if is_valid:
            print("\n" + "="*60)
            print("✓ SUCCESS: Signature verification passed!")
            print("The fix is working correctly.")
            print("No more 'signature_invalid_data_modified' errors.")
            print("="*60)
            return True
        else:
            print("\n" + "="*60)
            print("✗ FAILURE: Signature verification failed!")
            print("The payloads are identical but signature verification failed.")
            print("="*60)
            return False
    except Exception as e:
        print(f"   ERROR during signature verification: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    print("Demonstrating signature fix...")
    print()
    
    success = demonstrate_fix()
    
    if success:
        print("\n🎉 THE SIGNATURE FIX IS WORKING! 🎉")
        print("\nThe 'signature_invalid_data_modified' error should now be resolved.")
        print("Both signing and verification use identical payloads, ensuring")
        print("consistent signature verification.")
        return 0
    else:
        print("\n❌ THE SIGNATURE FIX FAILED ❌")
        print("\nThere is still an issue with the signature process.")
        return 1

if __name__ == "__main__":
    sys.exit(main())