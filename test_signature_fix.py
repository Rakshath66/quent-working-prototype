#!/usr/bin/env python3
"""
Test script to verify the signature fix
"""

import os
import sys
import json
import base64
import copy
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment
load_dotenv()

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified - With detailed logging"""
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # Remove signature_proof if it exists
    if "reviewer" in snapshot_copy and isinstance(snapshot_copy["reviewer"], dict):
        snapshot_copy["reviewer"].pop("signature_proof", None)
    
    # Remove ALL underscore-prefixed fields (runtime-only fields)
    keys_to_remove = [key for key in list(snapshot_copy.keys()) if key.startswith('_')]
    for key in keys_to_remove:
        del snapshot_copy[key]
    
    # Normalize anchor to signing-time state
    if "anchor" in snapshot_copy:
        original_anchor = snapshot_copy["anchor"]
        # Create a clean anchor object with ONLY the required fields for signing
        # This ensures deterministic payload regardless of additional fields in the saved snapshot
        # ALWAYS use the exact same anchor structure for signing and verification
        # IMPORTANT: Keep the actual tx value if it exists, but ensure deterministic structure
        clean_anchor = {"chain": original_anchor.get("chain", "sepolia")}
        if "tx" in original_anchor:
            clean_anchor["tx"] = original_anchor["tx"]
        else:
            clean_anchor["tx"] = None
        snapshot_copy["anchor"] = clean_anchor
    
    # Normalize revocation to signing-time state
    if "revocation" in snapshot_copy:
        snapshot_copy["revocation"] = {
            "status": "active",
            "revoked_by": None,
            "reason": None,
            "ts": None
        }
    
    # Ensure deterministic JSON encoding
    result = canonical_json_bytes(snapshot_copy)
    return result

def test_signature_payload_consistency():
    """Test that the signature payload is consistent before and after anchoring"""
    print("Testing signature payload consistency...")
    
    # Create a test snapshot (before signing)
    snapshot_before = {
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
            "tx": None
        },
        "status": "draft",
        "hashes": {
            "erb": "test-erb-hash-value",
            "results": "test-results-hash-value"
        }
    }
    
    # Build payload before signing
    payload_before = build_signature_payload(snapshot_before)
    print(f"Payload before signing: {len(payload_before)} bytes")
    
    # Simulate what happens after signing and anchoring
    # Add signature
    snapshot_after = copy.deepcopy(snapshot_before)
    snapshot_after["reviewer"]["signature_proof"] = "test-signature-b64"
    
    # Update anchor with transaction data (what happens after anchoring)
    snapshot_after["anchor"] = {
        "chain": "sepolia",
        "tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
    }
    
    # Add some runtime fields that should be removed
    snapshot_after["_runtime_field"] = "should_be_removed"
    snapshot_after["_another_runtime_field"] = "also_should_be_removed"
    
    # Build payload after signing and anchoring
    payload_after = build_signature_payload(snapshot_after)
    print(f"Payload after signing/anchoring: {len(payload_after)} bytes")
    
    # Compare payloads
    payloads_match = payload_before == payload_after
    print(f"Payloads match: {payloads_match}")
    
    if payloads_match:
        print("✅ SUCCESS: Payloads are consistent!")
        print("The signature fix should resolve the verification issue.")
        return True
    else:
        print("❌ FAILURE: Payloads are inconsistent!")
        print("There's still an issue with the signature payload consistency.")
        print(f"Payload before: {payload_before[:100]}...")
        print(f"Payload after:  {payload_after[:100]}...")
        return False

def main():
    """Main function"""
    print("Signature Fix Test")
    print("=" * 30)
    
    success = test_signature_payload_consistency()
    
    print("\n" + "=" * 30)
    if success:
        print("✅ TEST PASSED - The signature fix should work")
        print("You should no longer get 'signature_invalid_data_modified' errors")
    else:
        print("❌ TEST FAILED - More investigation needed")
    print("=" * 30)

if __name__ == "__main__":
    main()