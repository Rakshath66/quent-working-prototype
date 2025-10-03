#!/usr/bin/env python3
"""
Simple test to verify the signature fix
"""

import os
import sys
import json
import copy
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import the function we need
from api.main import build_signature_payload

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def test_simple_signature_fix():
    """Test the simple signature fix"""
    print("Testing simple signature fix...")
    
    # Create a test snapshot
    snapshot = {
        "snapshot_id": "test-snapshot-123",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {
                "filename": "test.pdf",
                "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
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
        "reviewer": {
            "name": "Test Reviewer",
            "license_id": "TEST-LIC-123",
            "key_id": "test-key-1",
            "reviewer_pubkey": "test-pubkey-b64",
            "signed_at": "2025-01-15T10:00:00Z",
            "attestation_text": "Test attestation"
        },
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
            "tx": "0x1234567890abcdef"
        },
        "status": "active",
        "hashes": {
            "erb": "test-erb-hash-value",
            "results": "test-results-hash-value"
        },
        # These fields should be removed during signature payload building
        "_bundle_meta": {"test": "data"},
        "_erb_rules": [{"rule": "test"}],
        "_exports": [{"ts": "2025-01-15T10:00:00Z", "by": "test"}],
        "_overrides": [{"test": "override"}],
        "_last_verified": "2025-01-15T11:00:00Z"
    }
    
    print("1. Building signature payload (before adding signature)...")
    signing_payload = build_signature_payload(snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Add signature (what happens during signing)
    snapshot["reviewer"]["signature_proof"] = "test-signature-b64"
    
    # Add additional fields that might be added after signing
    snapshot["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64, "chain_id": 11155111}
    snapshot["_runtime_field"] = "runtime-value"
    
    print("2. Building verification payload (after adding signature and other fields)...")
    verify_payload = build_signature_payload(snapshot)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Compare payloads
    print("3. Comparing payloads...")
    payloads_match = signing_payload == verify_payload
    size_difference = len(verify_payload) - len(signing_payload)
    
    print(f"   Payloads match: {payloads_match}")
    print(f"   Size difference: {size_difference} bytes")
    
    if payloads_match:
        print("\n✅ SUCCESS: Payloads are consistent!")
        print("   The signature fix should resolve the 1-byte difference issue.")
        return True
    else:
        print("\n❌ FAILURE: Payloads are still inconsistent!")
        print("   There's still an issue with the signature payload consistency.")
        return False

def main():
    """Main function"""
    print("Simple Signature Test")
    print("=" * 30)
    
    success = test_simple_signature_fix()
    
    print("\n" + "=" * 30)
    if success:
        print("✅ TEST PASSED - The signature fix should work")
    else:
        print("❌ TEST FAILED - More investigation needed")
    print("=" * 30)

if __name__ == "__main__":
    main()