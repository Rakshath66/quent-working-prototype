#!/usr/bin/env python3
"""
Test the logging functionality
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

def build_signature_payload_with_logging(snapshot: dict) -> bytes:
    """Build the payload that gets signed/verified - With detailed logging"""
    import copy
    import json
    
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # Log initial state
    print(f"BUILD_SIGNATURE_PAYLOAD: Initial keys: {list(snapshot_copy.keys())}")
    
    # Remove signature_proof if it exists
    if "reviewer" in snapshot_copy and isinstance(snapshot_copy["reviewer"], dict):
        if "signature_proof" in snapshot_copy["reviewer"]:
            print("BUILD_SIGNATURE_PAYLOAD: Removing signature_proof from reviewer")
        snapshot_copy["reviewer"].pop("signature_proof", None)
    
    # Remove ALL underscore-prefixed fields (runtime-only fields)
    keys_to_remove = [key for key in list(snapshot_copy.keys()) if key.startswith('_')]
    if keys_to_remove:
        print(f"BUILD_SIGNATURE_PAYLOAD: Removing runtime fields: {keys_to_remove}")
    for key in keys_to_remove:
        del snapshot_copy[key]
    
    # Normalize anchor to signing-time state
    if "anchor" in snapshot_copy:
        original_anchor = snapshot_copy["anchor"]
        snapshot_copy["anchor"] = {"chain": "sepolia", "tx": None}
        print(f"BUILD_SIGNATURE_PAYLOAD: Normalized anchor from {original_anchor} to {snapshot_copy['anchor']}")
    
    # Normalize revocation to signing-time state
    if "revocation" in snapshot_copy:
        original_revocation = snapshot_copy["revocation"]
        snapshot_copy["revocation"] = {
            "status": "active",
            "revoked_by": None,
            "reason": None,
            "ts": None
        }
        print(f"BUILD_SIGNATURE_PAYLOAD: Normalized revocation from {original_revocation} to {snapshot_copy['revocation']}")
    
    # Log final state
    print(f"BUILD_SIGNATURE_PAYLOAD: Final keys: {list(snapshot_copy.keys())}")
    
    # Ensure deterministic JSON encoding
    result = canonical_json_bytes(snapshot_copy)
    print(f"BUILD_SIGNATURE_PAYLOAD: Final payload size: {len(result)} bytes")
    
    # Log payload for debugging (first 200 chars)
    payload_str = result.decode('utf-8')
    print(f"BUILD_SIGNATURE_PAYLOAD: Payload preview: {payload_str[:200]}...")
    
    return result

def test_logging():
    """Test the logging functionality"""
    print("Testing logging functionality...")
    
    # Create a test snapshot
    snapshot = {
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
    signing_payload = build_signature_payload_with_logging(snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    print(f"   Signing payload hash: {hash(signing_payload)}")
    
    # Simulate what happens after signing
    snapshot_after_signing = copy.deepcopy(snapshot)
    snapshot_after_signing["reviewer"]["signature_proof"] = "test-signature-b64"
    snapshot_after_signing["anchor"] = {"chain": "sepolia", "tx": "0x1234567890", "chain_id": 11155111}
    snapshot_after_signing["status"] = "active"
    snapshot_after_signing["revocation"] = {"status": "active", "revoked_by": None, "reason": None, "ts": None}
    snapshot_after_signing["_runtime_field"] = "runtime-value"
    
    print("\n2. Building verification payload (after signing)...")
    verify_payload = build_signature_payload_with_logging(snapshot_after_signing)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    print(f"   Verification payload hash: {hash(verify_payload)}")
    
    # Compare
    print("\n3. Comparing payloads...")
    payloads_match = signing_payload == verify_payload
    size_difference = len(verify_payload) - len(signing_payload)
    
    print(f"   Payloads match: {payloads_match}")
    print(f"   Size difference: {size_difference} bytes")
    
    if payloads_match:
        print("\n✅ SUCCESS: Payloads are consistent!")
        return True
    else:
        print("\n❌ FAILURE: Payloads are still inconsistent!")
        return False

if __name__ == "__main__":
    test_logging()