#!/usr/bin/env python3
"""
Test the simple fix for the 1-byte difference
"""

import os
import sys
import json
import copy
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload_simple(snapshot: dict) -> bytes:
    """Simplified targeted fix"""
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # Remove signature_proof if it exists
    if "reviewer" in snapshot_copy and isinstance(snapshot_copy["reviewer"], dict):
        snapshot_copy["reviewer"].pop("signature_proof", None)
    
    # Remove ALL underscore-prefixed fields
    for key in list(snapshot_copy.keys()):
        if key.startswith('_'):
            del snapshot_copy[key]
    
    # Normalize anchor to signing-time state
    if "anchor" in snapshot_copy:
        snapshot_copy["anchor"] = {"chain": "sepolia", "tx": None}
    
    # Normalize revocation to signing-time state
    if "revocation" in snapshot_copy:
        snapshot_copy["revocation"] = {
            "status": "active",
            "revoked_by": None,
            "reason": None,
            "ts": None
        }
    
    # Ensure deterministic JSON encoding
    return canonical_json_bytes(snapshot_copy)

def test_simple_fix():
    """Test the simple fix"""
    print("Testing simple fix for 1-byte difference...")
    
    # Create a minimal snapshot for testing
    snapshot_before_signing = {
        "snapshot_id": "test-snapshot",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [{"filename": "test.pdf", "sha256": "test-hash"}],
        "outcomes": [{"obligation_id": "VARA-001", "status": "pass", "evidence": []}],
        "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
        "reviewer": {
            "name": "Demo Reviewer",
            "license_id": "DEV-123",
            "key_id": "test-key-1",
            "reviewer_pubkey": "test-pubkey-b64",
            "signed_at": "2025-01-15T10:00:00Z",
            "attestation_text": "Test attestation"
        },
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
        "_overrides": [{"test": "override"}]  # This should be removed
    }
    
    print("1. Building signature payload (before signing)...")
    signing_payload = build_signature_payload_simple(snapshot_before_signing)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Simulate what happens after signing
    snapshot_after_signing = copy.deepcopy(snapshot_before_signing)
    snapshot_after_signing["reviewer"]["signature_proof"] = "test-signature-b64"
    snapshot_after_signing["anchor"] = {"chain": "sepolia", "tx": "0x1234567890", "chain_id": 11155111}
    snapshot_after_signing["status"] = "active"
    snapshot_after_signing["revocation"] = {"status": "active", "revoked_by": None, "reason": None, "ts": None}
    snapshot_after_signing["_runtime_field"] = "runtime-value"
    
    print("2. Building verification payload (after signing)...")
    verify_payload = build_signature_payload_simple(snapshot_after_signing)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Compare
    print("3. Comparing payloads...")
    payloads_match = signing_payload == verify_payload
    size_difference = len(verify_payload) - len(signing_payload)
    
    print(f"   Payloads match: {payloads_match}")
    print(f"   Size difference: {size_difference} bytes")
    
    if payloads_match:
        print("\n✅ SUCCESS: Payloads are consistent!")
        print("   The 1-byte difference issue should be resolved.")
        return True
    else:
        print("\n❌ FAILURE: Payloads are still inconsistent!")
        print("   The 1-byte difference issue persists.")
        return False

if __name__ == "__main__":
    test_simple_fix()