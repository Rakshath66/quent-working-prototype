#!/usr/bin/env python3

import sys
import json
import base64
import copy
import os
from pathlib import Path

# Add the project root to the path so we can import the modules
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

from api.main import build_signature_payload, canonical_json_bytes
from engine.crypto import sign_payload, verify_signature, load_ed25519_keys_from_env
from engine.hashutil import sha256_hex

def test_direct_signature():
    """Test signature creation and verification directly"""
    
    print("Testing direct signature creation and verification...")
    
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
    
    print("Building signature payload...")
    
    # Build the payload that will be signed
    payload_bytes = build_signature_payload(snapshot)
    print(f"Payload size: {len(payload_bytes)} bytes")
    
    print("Signing payload...")
    
    # Sign the payload
    signature_b64 = sign_payload(payload_bytes, private_key)
    print(f"Generated signature: {signature_b64}")
    
    # Add the signature to the snapshot
    snapshot["reviewer"]["signature_proof"] = signature_b64
    
    # Change status to active
    snapshot["status"] = "active"
    
    print("Verifying signature immediately...")
    
    # Now verify the signature immediately
    verification_payload = build_signature_payload(snapshot)
    is_valid = verify_signature(verification_payload, signature_b64, pubkey_b64)
    
    print(f"Signature valid: {is_valid}")
    
    if is_valid:
        print("✓ Signature verification successful!")
        return True
    else:
        print("✗ Signature verification failed!")
        
        # Let's debug what's different
        print(f"Payload bytes equal: {payload_bytes == verification_payload}")
        print(f"Payload lengths: {len(payload_bytes)} vs {len(verification_payload)}")
        
        # Let's also check the actual bytes
        print(f"First 100 bytes of original payload: {payload_bytes[:100]}")
        print(f"First 100 bytes of verification payload: {verification_payload[:100]}")
        
        return False

if __name__ == "__main__":
    success = test_direct_signature()
    if success:
        print("\n✓ Test passed! Signature process works correctly.")
    else:
        print("\n✗ Test failed! There's an issue with the signature process.")