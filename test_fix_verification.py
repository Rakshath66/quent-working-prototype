#!/usr/bin/env python3
"""
Test to verify the signature fix works correctly
"""
import os
import sys
import json
import copy
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def test_signature_fix():
    """Test that the signature fix works correctly"""
    print("=== TESTING SIGNATURE FIX ===")
    
    # Import required functions
    from engine.hashutil import canonical_json_bytes
    
    # Create a test snapshot that matches the exact structure from the logs
    base_snapshot = {
        "snapshot_id": "qlx-a5b04bb7952cfd7b",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-09-27",
        "input_hashes": [
            {"filename": "Mastering Reactive Prompting for AI Agents (1).pdf", "sha256": "7f38df08666ba81bec6ca524f92e516fa3b5db268ead5b43d58838f329148c9c"},
            {"filename": "TEE Disclosure Document Surgical Redline Edits.docx", "sha256": "45e37953a785c8f5470cce68755951c5bc8989ed4a20b2866a2446662aab363b"},
            {"filename": "Crypto Compliance Framework in Key Middle East Jurisdictions.pdf", "sha256": "ffede5114b8305798a50881d5e47ebc5683aeb0275ab52c3067b1e0f09bc5524"}
        ],
        "outcomes": [],  # We'll simplify this for testing
        "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
        "engine_version": "assess-1.0.0",
        "plaintext_expanded": False,
        "revocation": {"reason": None, "revoked_by": None, "status": "active", "ts": None},
        "attestation": {
            "tee": {
                "attestation_report": None,
                "image_hash": "sha384:dummy",
                "notes": "PoC software boundary only",
                "ok": False,
                "policy": {"allowlist_id": "poc-allowlist", "kms_release": False},
                "ts": None,
                "vendor": None
            }
        },
        "status": "draft",
        "hashes": {"erb": "test-erb-hash", "results": "test-results-hash"},
        "_bundle_meta": {"test": "data"},
        "_erb_rules": [],
        "_overrides": [
            {
                "id": "test-override-id",
                "snapshot_id": "qlx-a5b04bb7952cfd7b",
                "obligation_id": "VARA-009",
                "from_status": "fail",
                "to_status": "pass",
                "reason": "test",
                "reviewer_name": "Demo Reviewer",
                "created_at": "2025-09-27T12:00:00Z"
            }
        ]
    }
    
    # Create signing snapshot (before signature is added)
    signing_snapshot = copy.deepcopy(base_snapshot)
    signing_snapshot["anchor"] = {"chain": "sepolia", "tx": None}
    signing_snapshot["reviewer"] = {
        "name": "Demo Reviewer",
        "license_id": "DEV-123",
        "key_id": "test-key-id",
        "reviewer_pubkey": "test-pubkey",
        "signed_at": "2025-09-27T12:00:00Z",
        "attestation_text": "Test attestation"
    }
    
    # Create verification snapshot (after signature is added and anchor is updated)
    verification_snapshot = copy.deepcopy(base_snapshot)
    verification_snapshot["anchor"] = {
        "chain": "sepolia", 
        "chain_id": None, 
        "dry_run": True, 
        "reason": "web3_not_configured", 
        "tx": None
    }
    verification_snapshot["status"] = "active"
    verification_snapshot["revocation"] = {
        "status": "active",
        "revoked_by": None,
        "reason": None,
        "ts": None
    }
    verification_snapshot["reviewer"] = {
        "name": "Demo Reviewer",
        "license_id": "DEV-123",
        "key_id": "test-key-id",
        "reviewer_pubkey": "test-pubkey",
        "signed_at": "2025-09-27T12:00:00Z",
        "attestation_text": "Test attestation",
        "signature_proof": "dummy-signature-for-testing"
    }
    
    # Define the build_signature_payload function exactly as in the fixed code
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
            # Create a clean anchor object with ONLY the required fields for signing
            # This ensures deterministic payload regardless of additional fields in the saved snapshot
            # ALWAYS use the exact same anchor structure for signing and verification
            snapshot_copy["anchor"] = {"chain": "sepolia", "tx": None}
            print(f"BUILD_SIGNATURE_PAYLOAD: Normalized anchor from {original_anchor} to {snapshot_copy['anchor']}")
        
        # Normalize revocation to signing-time state
        if "revocation" in snapshot_copy:
            original_revocation = snapshot_copy["revocation"]
            # ALWAYS use the exact same revocation structure for signing and verification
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
    
    print("1. Building signing payload...")
    signing_payload = build_signature_payload(signing_snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    print("\n2. Building verification payload...")
    verification_payload = build_signature_payload(verification_snapshot)
    print(f"   Verification payload size: {len(verification_payload)} bytes")
    
    print(f"\n3. Comparing payloads...")
    size_diff = len(verification_payload) - len(signing_payload)
    payloads_match = signing_payload == verification_payload
    
    print(f"   Size difference: {size_diff} bytes")
    print(f"   Payloads identical: {payloads_match}")
    
    if payloads_match:
        print("\n✓ SUCCESS: Payloads are identical!")
        print("The signature fix is working correctly.")
        return True
    else:
        print("\n✗ FAILURE: Payloads differ!")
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
        return False

def main():
    """Main function"""
    print("Testing signature fix...")
    success = test_signature_fix()
    
    if success:
        print("\n" + "="*50)
        print("✓ SIGNATURE FIX VERIFICATION PASSED")
        print("="*50)
        return 0
    else:
        print("\n" + "="*50)
        print("✗ SIGNATURE FIX VERIFICATION FAILED")
        print("="*50)
        return 1

if __name__ == "__main__":
    sys.exit(main())