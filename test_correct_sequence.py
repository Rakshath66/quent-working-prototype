#!/usr/bin/env python3
"""
Test the exact sequence that should work for signature verification
"""

import os
import sys
import json
import base64
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# Add project to path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def test_correct_sequence():
    """Test the exact sequence that should work"""
    
    print("=== TESTING CORRECT SEQUENCE ===")
    
    # Setup test environment
    from dotenv import load_dotenv
    load_dotenv()
    
    # Create data directories
    data_dir = Path("./data")
    snapshots_dir = data_dir / "snapshots"
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate test keys
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
    
    private_key = Ed25519PrivateKey.generate()
    priv_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption()
    )
    pub_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()
    
    # Set environment variables
    os.environ["ED25519_PRIVATE_KEY_B64"] = priv_b64
    os.environ["REVIEWER_PUBKEY_B64"] = pub_b64
    os.environ["ED25519_KEY_ID"] = "test-key-1"
    
    print("1. Generated test keys")
    
    # Create test snapshot (draft state)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    snapshot = {
        "snapshot_id": "test-correct-sequence-snapshot",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": now.date().isoformat(),
        "input_hashes": [
            {
                "filename": "test.pdf",
                "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
            }
        ],
        "outcomes": [
            {
                "obligation_id": "TEST-001",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "test.pdf:page1:section1",
                        "ocr": True
                    }
                ]
            }
        ],
        "flags": {
            "stablecoin": False,
            "custody": False,
            "shariah": False,
            "sanctions": False
        },
        "reviewer": None,  # No reviewer yet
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
            "tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
        },
        "status": "draft",  # Draft status
        "hashes": {
            "erb": "e1f2g3h4i5j67890123456789012345678901234567890123456789012345678",
            "results": "f1g2h3i4j5k67890123456789012345678901234567890123456789012345678"
        }
    }
    
    print("2. Created draft snapshot")
    
    # Step 1: Apply overrides (if needed) BEFORE signing
    print("3. Applying overrides (if needed)")
    # In this test, we'll simulate applying an override
    override = {
        "id": "test-override-1",
        "snapshot_id": snapshot["snapshot_id"],
        "obligation_id": "TEST-001",
        "from_status": "pass",
        "to_status": "fail",
        "reason": "Testing override functionality",
        "reviewer_name": "Test Reviewer",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    
    # Find and modify the outcome
    for outcome in snapshot["outcomes"]:
        if outcome["obligation_id"] == "TEST-001":
            outcome["status"] = "fail"
            outcome["overridden_by"] = {"name": "Test Reviewer", "reason": "Testing override functionality"}
            break
    
    # Add override to snapshot
    if "_overrides" not in snapshot:
        snapshot["_overrides"] = []
    snapshot["_overrides"].append(override)
    
    # Update results hash
    from engine.hashutil import canonical_json_bytes, sha256_hex
    snapshot["hashes"]["results"] = sha256_hex(canonical_json_bytes(snapshot["outcomes"])).hexdigest()
    
    print("4. Applied override and updated results hash")
    
    # Step 2: Simulate viewer session (should not modify snapshot)
    print("5. Simulating viewer session (no snapshot modification)")
    # Viewer session doesn't modify the snapshot in the current implementation
    
    # Step 3: Sign the snapshot
    print("6. Signing the snapshot")
    try:
        from engine.crypto import load_ed25519_keys_from_env, sign_payload
        from api.main import build_signature_payload
        
        # Load keys
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        print(f"   Loaded key ID: {key_id}")
        
        # Prepare reviewer information
        attestation_text = (
            "I, Test Reviewer, licensed TEST-123, reviewed the listed materials and attest that the outcomes reflect a "
            "professional opinion as of 2025-01-01. This is not a guarantee. Evidence labels point to the specific "
            "sections reviewed. I understand this snapshot may be revoked if material facts change."
        )
        
        snapshot["reviewer"] = {
            "name": "Test Reviewer",
            "license_id": "TEST-123",
            "key_id": key_id,
            "reviewer_pubkey": pubkey_b64,
            "signed_at": now.isoformat(),
            "attestation_text": attestation_text,
        }
        
        # Build signature payload
        payload_bytes = build_signature_payload(snapshot)
        print(f"   Built signature payload ({len(payload_bytes)} bytes)")
        
        # Sign the payload
        signature_b64 = sign_payload(payload_bytes, private_key)
        print("   Signed payload successfully")
        
        # Add signature to snapshot
        snapshot["reviewer"]["signature_proof"] = signature_b64
        snapshot["status"] = "active"
        
        # Save snapshot
        snapshot_file = snapshots_dir / f"{snapshot['snapshot_id']}.json"
        with open(snapshot_file, 'w') as f:
            json.dump(snapshot, f, indent=2)
        print(f"7. Saved signed snapshot to {snapshot_file}")
        
        # Step 4: Verify the signature
        print("8. Verifying signature")
        
        # Load snapshot (as verify endpoint does)
        with open(snapshot_file, 'r') as f:
            loaded_snapshot = json.load(f)
        
        # Extract verification data
        reviewer = loaded_snapshot.get("reviewer", {})
        signature = reviewer.get("signature_proof")
        pubkey = reviewer.get("reviewer_pubkey")
        
        # Build verification payload
        verify_payload_bytes = build_signature_payload(loaded_snapshot)
        print(f"   Built verification payload ({len(verify_payload_bytes)} bytes)")
        
        # Verify signature
        from engine.crypto import verify_signature
        is_valid = verify_signature(verify_payload_bytes, signature, pubkey)
        print(f"   Signature verification result: {is_valid}")
        
        if is_valid:
            print("\n✅ SUCCESS: Signature verification passed with correct sequence!")
            
            # Test the verify endpoint response
            print("\n9. Testing verify endpoint response")
            
            json_bytes = canonical_json_bytes(loaded_snapshot)
            json_sha256 = sha256_hex(json_bytes).hexdigest()
            
            response_data = {
                "json_sha256": json_sha256,
                "anchor_tx": loaded_snapshot.get("anchor", {}).get("tx"),
                "status": loaded_snapshot.get("status"),
                "reviewer": {
                    "name": reviewer.get("name"),
                    "license_id": reviewer.get("license_id"),
                    "signed_at": reviewer.get("signed_at"),
                },
                "jurisdiction": loaded_snapshot.get("jurisdiction"),
                "reg_version": loaded_snapshot.get("reg_version"),
                "hashes": {
                    "erb": loaded_snapshot.get("hashes", {}).get("erb"),
                    "results": loaded_snapshot.get("hashes", {}).get("results"),
                },
                "engine_version": loaded_snapshot.get("engine_version"),
            }
            
            print("✅ Verify endpoint would return:")
            print(json.dumps(response_data, indent=2))
            
            return True
        else:
            print("\n❌ FAILED: Signature verification failed even with correct sequence!")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_correct_sequence()
    if success:
        print("\n🎉 ALL TESTS PASSED! The correct sequence works.")
    else:
        print("\n💥 TESTS FAILED! There are still issues.")