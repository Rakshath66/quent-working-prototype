#!/usr/bin/env python3
"""
Debug script to analyze the exact difference between signing and verification payloads
"""
import json
import copy
import base64
from engine.hashutil import canonical_json_bytes

def build_signature_payload(snapshot: dict) -> bytes:
    """Build the payload that gets signed/verified - With detailed logging"""
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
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

def load_test_snapshot():
    """Load a test snapshot from file or create a minimal one for testing"""
    try:
        # Try to load an existing snapshot
        import os
        data_dir = os.path.join(os.path.dirname(__file__), "data", "snapshots")
        if os.path.exists(data_dir):
            import glob
            snapshot_files = glob.glob(os.path.join(data_dir, "*.json"))
            if snapshot_files:
                with open(snapshot_files[0], "r") as f:
                    return json.load(f)
    except Exception as e:
        print(f"Could not load existing snapshot: {e}")
    
    # Create a minimal test snapshot
    print("Creating minimal test snapshot...")
    return {
        "snapshot_id": "test-snapshot-001",
        "jurisdiction": "us",
        "reg_version": "1.0",
        "as_of": "2023-01-01",
        "input_hashes": [],
        "outcomes": [
            {
                "obligation_id": "1.1.1",
                "status": "pass",
                "evidence": []
            }
        ],
        "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
        "reviewer": {
            "name": "Test Reviewer",
            "license_id": "TEST-LIC-001",
            "key_id": "test-key-id",
            "reviewer_pubkey": "test-pubkey",
            "signed_at": "2023-01-01T00:00:00Z",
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
                "policy": {"allowlist_id": "poc-allowlist", "kms_release": False},
            }
        },
        "anchor": {"chain": "sepolia", "tx": None},
        "status": "active",
        "hashes": {"erb": "test-erb-hash", "results": "test-results-hash"},
        "_bundle_meta": {"test": "data"},
        "_erb_rules": []
    }

def main():
    """Main function to debug payload differences"""
    print("=== DEBUGGING SIGNATURE PAYLOAD DIFFERENCES ===")
    
    # Load test snapshot
    snapshot = load_test_snapshot()
    print(f"Loaded snapshot with ID: {snapshot.get('snapshot_id')}")
    print(f"Snapshot status: {snapshot.get('status')}")
    
    # Simulate signing payload
    print("\n--- BUILDING SIGNING PAYLOAD ---")
    signing_payload = build_signature_payload(snapshot)
    signing_size = len(signing_payload)
    signing_hash = hash(signing_payload)
    print(f"Signing payload size: {signing_size} bytes")
    print(f"Signing payload hash: {signing_hash}")
    
    # Add a signature to simulate a signed snapshot
    if "reviewer" in snapshot and isinstance(snapshot["reviewer"], dict):
        # Add a dummy signature
        snapshot["reviewer"]["signature_proof"] = "dummy-signature-for-testing"
        print("\nAdded dummy signature to snapshot")
    
    # Simulate verification payload (after signature has been added)
    print("\n--- BUILDING VERIFICATION PAYLOAD ---")
    verification_payload = build_signature_payload(snapshot)
    verification_size = len(verification_payload)
    verification_hash = hash(verification_payload)
    print(f"Verification payload size: {verification_size} bytes")
    print(f"Verification payload hash: {verification_hash}")
    
    # Compare payloads
    print(f"\n--- COMPARISON ---")
    print(f"Size difference: {verification_size - signing_size} bytes")
    print(f"Hashes match: {signing_hash == verification_hash}")
    
    if signing_payload != verification_payload:
        print("Payloads differ!")
        # Show first difference
        min_len = min(len(signing_payload), len(verification_payload))
        for i in range(min_len):
            if signing_payload[i] != verification_payload[i]:
                print(f"First difference at byte {i}: {signing_payload[i]} vs {verification_payload[i]}")
                # Show surrounding context
                start = max(0, i-20)
                end = min(min_len, i+20)
                print(f"Context (signing): {signing_payload[start:end]}")
                print(f"Context (verification): {verification_payload[start:end]}")
                break
        else:
            # If all bytes match up to min_len, show which is longer
            if len(signing_payload) > len(verification_payload):
                print(f"Signing payload is longer by {len(signing_payload) - len(verification_payload)} bytes")
                print(f"Extra bytes: {signing_payload[len(verification_payload):]}")
            elif len(verification_payload) > len(signing_payload):
                print(f"Verification payload is longer by {len(verification_payload) - len(signing_payload)} bytes")
                print(f"Extra bytes: {verification_payload[len(signing_payload):]}")
    else:
        print("Payloads are identical!")

if __name__ == "__main__":
    main()