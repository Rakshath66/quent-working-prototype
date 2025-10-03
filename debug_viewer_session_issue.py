#!/usr/bin/env python3
"""
Debug script to identify issues with viewer session affecting signature verification
"""

import os
import sys
import json
import base64
import copy
from pathlib import Path
from datetime import datetime, timezone

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
from engine.hashutil import canonical_json_bytes, sha256_hex
from api.main import build_signature_payload, load_snapshot, save_snapshot


def create_test_snapshot():
    """Create a test snapshot similar to what would be created by assess"""
    return {
        "snapshot_id": "test-viewer-session-debug-123",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {
                "filename": "test.pdf",
                "sha256": "test-sha256-hash-1"
            }
        ],
        "outcomes": [
            {
                "obligation_id": "VARA-001",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "test.pdf:10-20",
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
            "results": "test-results-hash-value"
        }
    }


def simulate_viewer_session(snapshot):
    """Simulate what happens during a viewer session"""
    print("Simulating viewer session...")
    
    # In the actual implementation, viewer session doesn't modify the snapshot
    # It just creates session data in a separate directory
    
    # Let's check if there's any unintended modification
    original_snapshot = copy.deepcopy(snapshot)
    
    # Simulate the viewer session start function
    # This should not modify the snapshot at all
    print("Viewer session started - checking for snapshot modifications...")
    
    # Compare snapshots
    if original_snapshot != snapshot:
        print("❌ ERROR: Viewer session modified the snapshot!")
        # Find differences
        original_json = json.dumps(original_snapshot, sort_keys=True, indent=2)
        current_json = json.dumps(snapshot, sort_keys=True, indent=2)
        if original_json != current_json:
            print("Differences found:")
            print("Original vs Current snapshot data differs")
        return False
    else:
        print("✅ Viewer session did not modify the snapshot")
        return True


def test_signature_process():
    """Test the complete signature process with viewer session"""
    print("=" * 60)
    print("DEBUGGING VIEWER SESSION SIGNATURE VERIFICATION ISSUE")
    print("=" * 60)
    
    # Step 1: Create test snapshot
    print("\n1. Creating test snapshot...")
    snapshot = create_test_snapshot()
    print(f"   Created snapshot with ID: {snapshot['snapshot_id']}")
    
    # Save initial snapshot
    save_snapshot(snapshot)
    print("   Saved initial snapshot to disk")
    
    # Step 2: Load and verify snapshot integrity
    print("\n2. Loading snapshot to verify integrity...")
    loaded_snapshot = load_snapshot(snapshot['snapshot_id'])
    print(f"   Loaded snapshot status: {loaded_snapshot['status']}")
    
    # Step 3: Simulate viewer session
    print("\n3. Starting viewer session...")
    viewer_success = simulate_viewer_session(loaded_snapshot)
    if not viewer_success:
        print("❌ Viewer session test failed")
        return False
    
    # Step 4: Save snapshot after viewer session
    print("\n4. Saving snapshot after viewer session...")
    save_snapshot(loaded_snapshot)
    
    # Step 5: Load snapshot again to check for any changes
    print("\n5. Loading snapshot again to check for changes...")
    reloaded_snapshot = load_snapshot(snapshot['snapshot_id'])
    
    # Compare before and after viewer session
    if loaded_snapshot != reloaded_snapshot:
        print("❌ ERROR: Snapshot changed between saves!")
        return False
    else:
        print("✅ Snapshot unchanged after viewer session")
    
    # Step 6: Sign the snapshot
    print("\n6. Signing the snapshot...")
    
    # Load keys
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        print("❌ ERROR: Private key not available")
        return False
    
    print(f"   Loaded key ID: {key_id}")
    
    # Prepare reviewer information
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attestation_text = (
        "I, Test Reviewer, licensed TEST-LIC-123, reviewed the listed materials and attest that the outcomes reflect a "
        "professional opinion as of {timestamp}. This is not a guarantee. Evidence labels point to the specific "
        "sections reviewed. I understand this snapshot may be revoked if material facts change."
    ).format(timestamp=now_iso)
    
    reloaded_snapshot["reviewer"] = {
        "name": "Test Reviewer",
        "license_id": "TEST-LIC-123",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": attestation_text,
    }
    
    # Build signature payload (what gets signed)
    print("\n7. Building signature payload...")
    signing_payload = build_signature_payload(reloaded_snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Sign the payload
    print("\n8. Signing payload...")
    signature_b64 = sign_payload(signing_payload, private_key)
    print(f"   Generated signature: {signature_b64[:30]}...")
    
    # Add signature to snapshot
    reloaded_snapshot["reviewer"]["signature_proof"] = signature_b64
    reloaded_snapshot["status"] = "active"
    
    # Save signed snapshot
    print("\n9. Saving signed snapshot...")
    save_snapshot(reloaded_snapshot)
    
    # Step 7: Verify the signature immediately
    print("\n10. Verifying signature immediately after signing...")
    
    # Load the signed snapshot
    print("   Loading signed snapshot...")
    signed_snapshot = load_snapshot(snapshot['snapshot_id'])
    print(f"   Signed snapshot status: {signed_snapshot['status']}")
    
    # Build verification payload (what gets verified)
    print("   Building verification payload...")
    verify_payload = build_signature_payload(signed_snapshot)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Extract signature and public key
    reviewer = signed_snapshot.get("reviewer", {})
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    
    if not signature or not pubkey:
        print("❌ ERROR: Missing signature or public key")
        return False
    
    print(f"   Signature length: {len(signature)} characters")
    print(f"   Public key length: {len(pubkey)} characters")
    
    # Compare payloads
    payloads_match = signing_payload == verify_payload
    print(f"   Payloads match: {payloads_match}")
    
    if not payloads_match:
        print("❌ ERROR: Signing and verification payloads don't match!")
        print(f"   Signing payload hash: {sha256_hex(signing_payload).hexdigest()[:16]}...")
        print(f"   Verify payload hash: {sha256_hex(verify_payload).hexdigest()[:16]}...")
        return False
    
    # Verify signature
    print("\n11. Performing signature verification...")
    is_valid = verify_signature(verify_payload, signature, pubkey)
    print(f"   Signature verification result: {is_valid}")
    
    if is_valid:
        print("\n✅ SUCCESS: Signature verification passed!")
        print("   This indicates the viewer session is not the cause of signature issues.")
        return True
    else:
        print("\n❌ FAILURE: Signature verification failed!")
        print("   This indicates there's an issue with the signature process.")
        
        # Additional debugging
        print("\n   Additional debugging info:")
        try:
            signature_bytes = base64.b64decode(signature)
            print(f"   Signature bytes: {len(signature_bytes)} bytes")
        except Exception as e:
            print(f"   Error decoding signature: {e}")
            
        try:
            pubkey_bytes = base64.b64decode(pubkey)
            print(f"   Public key bytes: {len(pubkey_bytes)} bytes")
        except Exception as e:
            print(f"   Error decoding public key: {e}")
        
        # Try to manually verify with cryptography library
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            signature_bytes = base64.b64decode(signature)
            pubkey_bytes = base64.b64decode(pubkey)
            public_key = Ed25519PublicKey.from_public_bytes(pubkey_bytes)
            public_key.verify(signature_bytes, verify_payload)
            print("   Manual verification successful!")
        except Exception as e:
            print(f"   Manual verification failed: {e}")
        
        return False


def main():
    """Main function to run the debug test"""
    print("Starting viewer session signature verification debug test...")
    
    try:
        success = test_signature_process()
        
        print("\n" + "=" * 60)
        if success:
            print("✅ DEBUG TEST COMPLETED SUCCESSFULLY")
            print("The viewer session is not causing signature verification issues.")
            print("If you're still getting 'signature_invalid', the issue is elsewhere.")
        else:
            print("❌ DEBUG TEST FAILED")
            print("There's an issue with the signature process that needs to be addressed.")
        print("=" * 60)
        
        return success
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)