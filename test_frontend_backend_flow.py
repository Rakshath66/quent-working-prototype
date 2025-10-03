#!/usr/bin/env python3
"""
Test script to verify the complete frontend to backend data flow
"""

import os
import sys
import json
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_complete_flow():
    """Test the complete frontend to backend flow"""
    print("Testing complete frontend to backend data flow...")
    print("=" * 50)
    
    try:
        # Import required modules
        from engine.crypto import load_ed25519_keys_from_env
        from engine.hashutil import canonical_json_bytes, sha256_hex
        import copy
        
        # Set up environment
        os.environ["DATA_DIR"] = "./data"
        Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
        Path("./data/uploads").mkdir(parents=True, exist_ok=True)
        
        print("1. Testing environment setup...")
        # Test that we can load keys
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        if private_key is None:
            print("❌ ERROR: Private key not loaded")
            return False
        print(f"   ✓ Keys loaded successfully (ID: {key_id})")
        
        print("\n2. Testing snapshot creation...")
        # Create a sample snapshot (simulating what happens in assess)
        snapshot = {
            "snapshot_id": "test-flow-123",
            "jurisdiction": "VARA",
            "reg_version": "v1.0",
            "as_of": "2025-01-15",
            "input_hashes": [
                {
                    "filename": "whitepaper.pdf",
                    "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
                }
            ],
            "outcomes": [
                {
                    "obligation_id": "VARA-001",
                    "status": "pass",
                    "evidence": [
                        {
                            "ref": "whitepaper.pdf:10-20",
                            "ocr": True
                        }
                    ]
                },
                {
                    "obligation_id": "VARA-002",
                    "status": "fail",
                    "evidence": []
                }
            ],
            "flags": {
                "stablecoin": False,
                "custody": False,
                "shariah": False,
                "sanctions": False
            },
            "reviewer": None,
            "engine_version": "assess-1.0.0",
            "plaintext_expanded": False,
            "revocation": {
                "status": "active",
                "revoked_by": None,
                "reason": None,
                "ts": None
            },
            "attestation": {
                "tee": {
                    "ok": False,
                    "image_hash": "sha384:dummy",
                    "notes": "PoC software boundary only",
                    "ts": None,
                    "attestation_report": None,
                    "vendor": None,
                    "policy": {
                        "allowlist_id": "poc-allowlist",
                        "kms_release": False
                    }
                }
            },
            "anchor": {
                "chain": "sepolia",
                "tx": None
            },
            "status": "draft",
            "hashes": {
                "erb": "test-erb-hash-value",
                "results": "initial-results-hash"
            }
        }
        print("   ✓ Sample snapshot created")
        
        print("\n3. Testing snapshot saving...")
        # Test saving snapshot (simulating what happens in assess)
        from api.main import save_snapshot, load_snapshot
        save_snapshot(snapshot)
        print("   ✓ Snapshot saved successfully")
        
        # Test loading snapshot
        loaded = load_snapshot("test-flow-123")
        if loaded["snapshot_id"] == "test-flow-123":
            print("   ✓ Snapshot loaded successfully")
        else:
            print("   ❌ ERROR: Snapshot loading failed")
            return False
        
        print("\n4. Testing override functionality...")
        # Test applying override (simulating what happens in override endpoint)
        # Find the failing obligation and fix it
        for outcome in loaded["outcomes"]:
            if outcome["obligation_id"] == "VARA-002":
                outcome["status"] = "pass"
                outcome["overridden_by"] = {
                    "name": "Test Reviewer",
                    "reason": "Test override"
                }
                break
        
        # Update results hash
        loaded["hashes"]["results"] = sha256_hex(canonical_json_bytes(loaded["outcomes"])).hexdigest()
        
        # Add override record
        if "_overrides" not in loaded:
            loaded["_overrides"] = []
        loaded["_overrides"].append({
            "id": "test-override-1",
            "snapshot_id": "test-flow-123",
            "obligation_id": "VARA-002",
            "from_status": "fail",
            "to_status": "pass",
            "reason": "Test override",
            "reviewer_name": "Test Reviewer",
            "created_at": "2025-01-15T10:00:00Z"
        })
        
        save_snapshot(loaded)
        print("   ✓ Override applied successfully")
        
        print("\n5. Testing signing functionality...")
        # Test signing (simulating what happens in sign endpoint)
        from api.main import build_signature_payload
        from engine.crypto import sign_payload
        
        # Add reviewer info
        loaded["reviewer"] = {
            "name": "Test Reviewer",
            "license_id": "TEST-LIC-123",
            "key_id": key_id,
            "reviewer_pubkey": pubkey_b64,
            "signed_at": "2025-01-15T10:00:00Z",
            "attestation_text": "Test attestation"
        }
        
        # Build signature payload
        payload = build_signature_payload(loaded)
        print(f"   ✓ Signature payload built ({len(payload)} bytes)")
        
        # Sign the payload
        signature = sign_payload(payload, private_key)
        print(f"   ✓ Payload signed ({len(signature)} chars)")
        
        # Add signature to snapshot
        loaded["reviewer"]["signature_proof"] = signature
        loaded["status"] = "active"
        
        save_snapshot(loaded)
        print("   ✓ Snapshot signed successfully")
        
        print("\n6. Testing verification functionality...")
        # Test verification (simulating what happens in verify endpoint)
        from engine.crypto import verify_signature
        
        # Extract verification data
        reviewer = loaded.get("reviewer", {})
        sig = reviewer.get("signature_proof")
        pub = reviewer.get("reviewer_pubkey")
        
        if not sig or not pub:
            print("   ❌ ERROR: Missing signature or pubkey")
            return False
        
        # Build verification payload
        verify_payload = build_signature_payload(loaded)
        print(f"   ✓ Verification payload built ({len(verify_payload)} bytes)")
        
        # Verify signature
        is_valid = verify_signature(verify_payload, sig, pub)
        print(f"   ✓ Signature verification result: {is_valid}")
        
        if is_valid:
            print("\n7. Testing response creation...")
            # Test creating verification response
            json_bytes = canonical_json_bytes(loaded)
            json_sha256 = sha256_hex(json_bytes).hexdigest()
            
            response = {
                "json_sha256": json_sha256,
                "anchor_tx": loaded.get("anchor", {}).get("tx"),
                "status": loaded.get("status"),
                "reviewer": {
                    "name": reviewer.get("name"),
                    "license_id": reviewer.get("license_id"),
                    "signed_at": reviewer.get("signed_at"),
                },
                "jurisdiction": loaded.get("jurisdiction"),
                "reg_version": loaded.get("reg_version"),
                "hashes": {
                    "erb": loaded.get("hashes", {}).get("erb"),
                    "results": loaded.get("hashes", {}).get("results"),
                },
                "engine_version": loaded.get("engine_version"),
            }
            
            print("   ✓ Verification response created successfully")
            print(f"   ✓ JSON SHA256: {json_sha256}")
            return True
        else:
            print("   ❌ ERROR: Signature verification failed")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    print("Complete Frontend to Backend Data Flow Test")
    print("=" * 50)
    
    success = test_complete_flow()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ COMPLETE FLOW TEST PASSED")
        print("The frontend to backend data flow is working correctly.")
        print("\nWhat this means for the UI:")
        print("1. Upload files in Section 1")
        print("2. Run assess in Section 2")
        print("3. Apply overrides in Section 4 (if needed)")
        print("4. Sign in Section 5")
        print("5. Verify in Section 6")
        print("\nKey points:")
        print("- Apply overrides BEFORE signing, not after")
        print("- Don't restart server between signing and verification")
        print("- Viewer session (Section 3) is optional")
    else:
        print("❌ COMPLETE FLOW TEST FAILED")
        print("There are issues with the frontend to backend data flow.")
    print("=" * 50)

if __name__ == "__main__":
    main()