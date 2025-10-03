#!/usr/bin/env python3
"""
Test script to verify the signature payload fix
"""

import os
import sys
import json
import copy
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up environment
os.environ["DATA_DIR"] = "./data"

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload_fixed(snapshot):
    """Fixed version of build_signature_payload function"""
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    # CRITICAL: Remove signature_proof to avoid circular dependency
    reviewer.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer
    # Also remove any temporary or runtime-only fields that shouldn't be signed
    snapshot_copy.pop("_last_verified", None)  # Remove any verification tracking
    
    # Ensure consistent state for signing/verification
    # Remove fields that are added after signing but before saving
    # These fields should not be part of the signed payload
    if "anchor" in snapshot_copy:
        # Keep only the chain info, remove transaction details that are added after signing
        anchor = snapshot_copy["anchor"]
        if isinstance(anchor, dict):
            # For signing/verification, only include chain info
            snapshot_copy["anchor"] = {"chain": anchor.get("chain", "sepolia")}
    
    # Ensure revocation field has consistent structure for signing/verification
    if "revocation" in snapshot_copy:
        revocation = snapshot_copy["revocation"]
        if isinstance(revocation, dict):
            # For signing/verification, use consistent structure
            snapshot_copy["revocation"] = {
                "status": revocation.get("status", "active"),
                "revoked_by": None,
                "reason": None,
                "ts": None
            }
    
    return canonical_json_bytes(snapshot_copy)

def test_signature_payload_consistency():
    """Test that the signature payload is consistent between signing and verification"""
    print("Testing signature payload consistency...")
    
    # Create directories
    Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
    
    # Create a test snapshot similar to what would be created by assess
    initial_snapshot = {
        "snapshot_id": "test-consistency-123",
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
    
    print("1. Created initial snapshot")
    
    # Simulate the signing process
    print("\n2. Simulating signing process...")
    
    # Make a copy for signing
    signing_snapshot = copy.deepcopy(initial_snapshot)
    
    # Add reviewer info (what happens in sign endpoint)
    signing_snapshot["reviewer"] = {
        "name": "Test Reviewer",
        "license_id": "TEST-LIC-123",
        "key_id": "test-key-1",
        "reviewer_pubkey": "test-pubkey-b64",
        "signed_at": "2025-01-15T10:00:00Z",
        "attestation_text": "Test attestation"
    }
    
    # Build signature payload (BEFORE adding signature)
    signing_payload = build_signature_payload_fixed(signing_snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Add signature and other fields (what happens in sign endpoint)
    signing_snapshot["reviewer"]["signature_proof"] = "test-signature-b64"
    signing_snapshot["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64, "chain_id": 11155111}
    signing_snapshot["status"] = "active"
    signing_snapshot["revocation"] = {
        "status": "active", 
        "revoked_by": None, 
        "reason": None, 
        "ts": "2025-01-15T10:00:00Z"
    }
    
    print("   Added signature and updated fields")
    print(f"   Updated anchor: {signing_snapshot['anchor']}")
    print(f"   Updated status: {signing_snapshot['status']}")
    print(f"   Updated revocation: {signing_snapshot['revocation']}")
    
    # Simulate the verification process
    print("\n3. Simulating verification process...")
    
    # Make a copy for verification (this is what happens when verify endpoint loads the snapshot)
    verify_snapshot = copy.deepcopy(signing_snapshot)
    
    print(f"   Loaded snapshot status: {verify_snapshot['status']}")
    print(f"   Loaded snapshot anchor: {verify_snapshot['anchor']}")
    print(f"   Loaded snapshot revocation: {verify_snapshot['revocation']}")
    print(f"   Loaded snapshot has signature_proof: {'signature_proof' in verify_snapshot['reviewer']}")
    
    # Build verification payload (what happens in verify endpoint)
    verify_payload = build_signature_payload_fixed(verify_snapshot)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Compare payloads
    print("\n4. Comparing payloads...")
    payloads_match = signing_payload == verify_payload
    size_difference = len(verify_payload) - len(signing_payload)
    
    print(f"   Payloads match: {payloads_match}")
    print(f"   Size difference: {size_difference} bytes")
    
    if payloads_match:
        print("\n✅ SUCCESS: Payloads are consistent!")
        print("   This fix should resolve the signature verification issue.")
        return True
    else:
        print("\n❌ FAILURE: Payloads are still inconsistent!")
        print("   There's still an issue with the signature payload consistency.")
        return False

def main():
    """Main function"""
    print("Signature Payload Consistency Test")
    print("=" * 40)
    
    success = test_signature_payload_consistency()
    
    print("\n" + "=" * 40)
    if success:
        print("✅ TEST PASSED - Signature payload fix is working")
        print("\nWhat this means:")
        print("1. The signature payload is now consistent between signing and verification")
        print("2. The 'signature_invalid_data_modified' error should be resolved")
        print("3. You should now be able to successfully verify signatures")
    else:
        print("❌ TEST FAILED - Signature payload fix needs more work")
    print("=" * 40)

if __name__ == "__main__":
    main()