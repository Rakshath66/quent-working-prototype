#!/usr/bin/env python3

import sys
import json
import copy

# Add the project root to the path so we can import the modules
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

from api.main import build_signature_payload, canonical_json_bytes
from engine.crypto import sign_payload, verify_signature, load_ed25519_keys_from_env

def debug_signature_difference():
    """Debug the exact difference in signature payloads"""
    
    print("Debugging signature payload differences...")
    
    # Create a minimal snapshot structure
    snapshot = {
        "snapshot_id": "test-snapshot-001",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-09-27",
        "input_hashes": [
            {"filename": "test.pdf", "sha256": "testhash123"}
        ],
        "outcomes": [
            {
                "obligation_id": "VARA-001",
                "status": "pass",
                "title": "Test obligation"
            }
        ],
        "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
        "reviewer": None,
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
                "policy": {"allowlist_id": "poc-allowlist", "kms_release": False}
            }
        },
        "anchor": {"chain": "sepolia", "tx": None},
        "status": "draft",
        "hashes": {"erb": "test-erb-hash", "results": "test-results-hash"},
        "_bundle_meta": {
            "input_hashes": [{"filename": "test.pdf", "sha256": "testhash123"}],
            "encryption": {"enabled": False}
        },
        "_erb_rules": []
    }
    
    # Load the private key
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        print("Private key not available")
        return False
    
    print("Setting up reviewer information...")
    
    # Set up reviewer information
    from datetime import datetime, timezone
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    
    snapshot["reviewer"] = {
        "name": "Test Reviewer",
        "license_id": "TEST-123",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": f"I, Test Reviewer, licensed TEST-123, reviewed the listed materials and attest that the outcomes reflect a professional opinion as of {now_iso}. This is not a guarantee. Evidence labels point to the specific sections reviewed. I understand this snapshot may be revoked if material facts change."
    }
    
    print("Building initial payload...")
    
    # Build the payload that will be signed (without signature)
    payload_bytes = build_signature_payload(snapshot)
    print(f"Initial payload size: {len(payload_bytes)} bytes")
    
    print("Signing payload...")
    
    # Sign the payload
    signature_b64 = sign_payload(payload_bytes, private_key)
    print(f"Generated signature: {signature_b64}")
    
    # Show what the snapshot looks like before adding signature
    print("\nSnapshot before adding signature:")
    snapshot_copy_before = copy.deepcopy(snapshot)
    payload_before = build_signature_payload(snapshot_copy_before)
    print(f"Payload size: {len(payload_before)} bytes")
    
    # Add the signature to the snapshot
    snapshot["reviewer"]["signature_proof"] = signature_b64
    
    # Show what the snapshot looks like after adding signature
    print("\nSnapshot after adding signature:")
    payload_after = build_signature_payload(snapshot)
    print(f"Payload size: {len(payload_after)} bytes")
    
    print(f"\nPayloads equal: {payload_before == payload_after}")
    print(f"Payload length difference: {len(payload_after) - len(payload_before)} bytes")
    
    if payload_before != payload_after:
        print("ERROR: Payloads are different!")
        # Let's see what's different
        print(f"First 100 bytes before: {payload_before[:100]}")
        print(f"First 100 bytes after: {payload_after[:100]}")
        
        # Let's also check the reviewer section
        reviewer_before = snapshot_copy_before["reviewer"]
        reviewer_after = snapshot["reviewer"]
        print(f"\nReviewer before: {list(reviewer_before.keys())}")
        print(f"Reviewer after: {list(reviewer_after.keys())}")
        
        # Check if the reviewer objects are the same when we remove signature_proof
        reviewer_after_copy = copy.deepcopy(reviewer_after)
        reviewer_after_copy.pop("signature_proof", None)
        print(f"Reviewers equal after removing signature: {reviewer_before == reviewer_after_copy}")
    
    print("\nVerifying signature...")
    
    # Now verify the signature
    is_valid = verify_signature(payload_after, signature_b64, pubkey_b64)
    print(f"Signature valid: {is_valid}")
    
    return is_valid

if __name__ == "__main__":
    success = debug_signature_difference()
    if success:
        print("\n✓ Debug test passed!")
    else:
        print("\n✗ Debug test failed!")