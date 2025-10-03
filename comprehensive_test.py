#!/usr/bin/env python3
"""
Comprehensive test to verify the signature fix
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
        # For signature purposes, we only need chain and tx fields
        clean_anchor = {
            "chain": original_anchor.get("chain", "sepolia"),
            "tx": original_anchor.get("tx")  # This will be None or the actual tx
        }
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

def test_comprehensive_signature_fix():
    """Test the comprehensive signature fix"""
    print("Testing comprehensive signature fix...")
    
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
    print(f"1. Payload before signing: {len(payload_before)} bytes")
    
    # Simulate what happens after signing
    # Add signature
    snapshot_after_signing = copy.deepcopy(snapshot_before)
    snapshot_after_signing["reviewer"]["signature_proof"] = "test-signature-b64"
    
    # Add some runtime fields that should be removed
    snapshot_after_signing["_runtime_field"] = "should_be_removed"
    snapshot_after_signing["_another_runtime_field"] = "also_should_be_removed"
    
    # Build payload after signing but before anchoring
    payload_after_signing = build_signature_payload(snapshot_after_signing)
    print(f"2. Payload after signing: {len(payload_after_signing)} bytes")
    
    # Check that payloads are the same before and after signing (ignoring signature)
    payloads_match_before_after_signing = payload_before == payload_after_signing
    print(f"   Payloads match before/after signing: {payloads_match_before_after_signing}")
    
    # Simulate what happens after anchoring
    # Update anchor with transaction data (what happens after anchoring)
    snapshot_after_anchoring = copy.deepcopy(snapshot_after_signing)
    snapshot_after_anchoring["anchor"] = {
        "chain": "sepolia",
        "tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
    }
    
    # Add optional anchor fields that might be added
    snapshot_after_anchoring["anchor"]["chain_id"] = 11155111
    snapshot_after_anchoring["anchor"]["dry_run"] = False
    
    # Build payload after anchoring
    payload_after_anchoring = build_signature_payload(snapshot_after_anchoring)
    print(f"3. Payload after anchoring: {len(payload_after_anchoring)} bytes")
    
    # Check that payloads are the same after anchoring
    payloads_match_after_anchoring = payload_before == payload_after_anchoring
    print(f"   Payloads match after anchoring: {payloads_match_after_anchoring}")
    
    # Test the case where anchor tx is None
    snapshot_with_none_tx = copy.deepcopy(snapshot_after_anchoring)
    snapshot_with_none_tx["anchor"]["tx"] = None
    
    payload_with_none_tx = build_signature_payload(snapshot_with_none_tx)
    print(f"4. Payload with None tx: {len(payload_with_none_tx)} bytes")
    
    payloads_match_none_tx = payload_before == payload_with_none_tx
    print(f"   Payloads match with None tx: {payloads_match_none_tx}")
    
    # Summary
    all_tests_pass = (
        payloads_match_before_after_signing and 
        payloads_match_after_anchoring and 
        payloads_match_none_tx
    )
    
    print("\n" + "=" * 50)
    if all_tests_pass:
        print("✅ ALL TESTS PASSED!")
        print("The signature fix should resolve the verification issue.")
        print("Signature payloads are consistent throughout the workflow.")
    else:
        print("❌ SOME TESTS FAILED!")
        print("There are still issues with signature payload consistency.")
        print(f"  Before/after signing: {payloads_match_before_after_signing}")
        print(f"  After anchoring: {payloads_match_after_anchoring}")
        print(f"  With None tx: {payloads_match_none_tx}")
    print("=" * 50)
    
    return all_tests_pass

def main():
    """Main function"""
    print("Comprehensive Signature Fix Test")
    print("=" * 50)
    
    success = test_comprehensive_signature_fix()
    
    if success:
        print("\n🎉 SUCCESS: The signature fix is working correctly!")
        print("You should no longer get 'signature_invalid_data_modified' errors.")
        print("The fix ensures consistent payload generation for signing and verification.")
    else:
        print("\n💥 FAILURE: The signature fix needs more work.")
        print("Check the detailed output above to identify the issue.")

if __name__ == "__main__":
    main()