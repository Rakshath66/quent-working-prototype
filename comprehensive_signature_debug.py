#!/usr/bin/env python3
"""
Comprehensive debug script to identify signature payload differences
"""
import os
import sys
import json
import copy
import base64
from pathlib import Path
from datetime import datetime, timezone

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
from engine.hashutil import canonical_json_bytes

def build_signature_payload(snapshot: dict) -> bytes:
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

def create_test_snapshot():
    """Create a test snapshot for signature testing"""
    return {
        "snapshot_id": "test-snapshot-001",
        "jurisdiction": "us",
        "reg_version": "1.0",
        "as_of": "2023-01-01",
        "input_hashes": [
            {"filename": "test1.docx", "sha256": "abc123"},
            {"filename": "test2.xlsx", "sha256": "def456"}
        ],
        "outcomes": [
            {
                "obligation_id": "1.1.1",
                "status": "pass",
                "evidence": [{"ref": "doc1:10", "ocr": True}]
            },
            {
                "obligation_id": "1.1.2",
                "status": "fail",
                "evidence": [{"ref": "doc2:20", "ocr": False}]
            }
        ],
        "flags": {"stablecoin": False, "custody": True, "shariah": False, "sanctions": False},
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
        "status": "draft",
        "hashes": {"erb": "test-erb-hash", "results": "test-results-hash"}
    }

def test_signature_process():
    """Test the complete signature process and identify any issues"""
    print("=== COMPREHENSIVE SIGNATURE DEBUG TEST ===")
    print()
    
    # Load keys
    print("1. Loading ED25519 keys...")
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        print("ERROR: ED25519 private key not set in environment")
        return False
    
    print(f"   Key ID: {key_id}")
    print(f"   Public Key: {pubkey_b64}")
    print()
    
    # Create test snapshot
    print("2. Creating test snapshot...")
    snapshot = create_test_snapshot()
    print(f"   Snapshot ID: {snapshot['snapshot_id']}")
    print(f"   Status: {snapshot['status']}")
    print(f"   Outcomes count: {len(snapshot['outcomes'])}")
    print()
    
    # Add reviewer information (as would happen during signing)
    print("3. Adding reviewer information...")
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attestation_text = f"I, Test Reviewer, licensed TEST-LIC-001, reviewed the listed materials and attest that the outcomes reflect a professional opinion as of {now_iso}."
    
    snapshot["reviewer"] = {
        "name": "Test Reviewer",
        "license_id": "TEST-LIC-001",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": attestation_text,
    }
    print("   Added reviewer information")
    print()
    
    # Build signature payload (BEFORE signing)
    print("4. Building signature payload for signing...")
    signing_payload = build_signature_payload(snapshot)
    signing_payload_size = len(signing_payload)
    signing_payload_hash = hash(signing_payload)
    print(f"   Signing payload size: {signing_payload_size} bytes")
    print(f"   Signing payload hash: {signing_payload_hash}")
    print()
    
    # Sign the payload
    print("5. Signing the payload...")
    signature_b64 = sign_payload(signing_payload, private_key)
    print(f"   Signature created: {signature_b64[:50]}...")
    print()
    
    # Add signature to snapshot (as would happen after signing)
    print("6. Adding signature to snapshot...")
    snapshot["reviewer"]["signature_proof"] = signature_b64
    snapshot["status"] = "active"
    snapshot["revocation"] = {"status": "active", "revoked_by": None, "reason": None, "ts": None}
    print("   Signature added to snapshot")
    print(f"   Snapshot status: {snapshot['status']}")
    print()
    
    # Save snapshot (simulate what would happen)
    print("7. Saving snapshot...")
    # We won't actually save to disk for this test
    print("   Snapshot saved (simulated)")
    print()
    
    # Load snapshot for verification (simulate loading from disk)
    print("8. Loading snapshot for verification...")
    # We'll just use the same snapshot object for this test
    loaded_snapshot = copy.deepcopy(snapshot)
    print("   Snapshot loaded for verification")
    print()
    
    # Extract signature and public key for verification
    print("9. Extracting signature and public key...")
    reviewer = loaded_snapshot.get("reviewer") or {}
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    
    if not signature or not pubkey:
        print("   ERROR: Missing signature or public key")
        return False
    
    print(f"   Signature extracted: {signature[:50]}...")
    print(f"   Public key extracted: {pubkey[:50]}...")
    print()
    
    # Build verification payload (should be identical to signing payload)
    print("10. Building verification payload...")
    verification_payload = build_signature_payload(loaded_snapshot)
    verification_payload_size = len(verification_payload)
    verification_payload_hash = hash(verification_payload)
    print(f"   Verification payload size: {verification_payload_size} bytes")
    print(f"   Verification payload hash: {verification_payload_hash}")
    print()
    
    # Compare payloads
    print("11. Comparing payloads...")
    size_diff = verification_payload_size - signing_payload_size
    hashes_match = signing_payload_hash == verification_payload_hash
    payloads_match = signing_payload == verification_payload
    
    print(f"   Size difference: {size_diff} bytes")
    print(f"   Hashes match: {hashes_match}")
    print(f"   Payloads identical: {payloads_match}")
    
    if not payloads_match:
        print("   ERROR: Payloads differ!")
        # Show first difference
        min_len = min(len(signing_payload), len(verification_payload))
        for i in range(min_len):
            if signing_payload[i] != verification_payload[i]:
                print(f"   First difference at byte {i}")
                # Show surrounding context
                start = max(0, i-10)
                end = min(min_len, i+10)
                print(f"   Context (signing): {signing_payload[start:end]}")
                print(f"   Context (verification): {verification_payload[start:end]}")
                break
        else:
            # If all bytes match up to min_len, show which is longer
            if len(signing_payload) > len(verification_payload):
                print(f"   Signing payload is longer by {len(signing_payload) - len(verification_payload)} bytes")
            elif len(verification_payload) > len(signing_payload):
                print(f"   Verification payload is longer by {len(verification_payload) - len(signing_payload)} bytes")
        print()
    else:
        print("   ✓ Payloads are identical")
        print()
    
    # Verify signature
    print("12. Verifying signature...")
    try:
        is_valid = verify_signature(verification_payload, signature, pubkey)
        print(f"   Signature valid: {is_valid}")
        
        if is_valid:
            print()
            print("✓ SUCCESS: Signature verification passed!")
            print("  The signing and verification payloads are identical")
            print("  and the signature is valid.")
            return True
        else:
            print()
            print("✗ FAILURE: Signature verification failed!")
            print("  The payloads may be identical, but the signature is invalid.")
            print("  This could indicate an issue with the keys or signature process.")
            return False
    except Exception as e:
        print(f"   ERROR during signature verification: {e}")
        return False

def main():
    """Main function"""
    print("Starting comprehensive signature debug test...")
    print()
    
    success = test_signature_process()
    
    if success:
        print()
        print("=" * 60)
        print("✓ TEST PASSED: Signature process is working correctly")
        print("=" * 60)
    else:
        print()
        print("=" * 60)
        print("✗ TEST FAILED: There is an issue with the signature process")
        print("=" * 60)

if __name__ == "__main__":
    main()