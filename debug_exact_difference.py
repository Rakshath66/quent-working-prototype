#!/usr/bin/env python3
"""
Debug script to find the exact 1-byte difference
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

def debug_payload_difference():
    """Debug the exact payload difference"""
    print("=== DEBUGGING EXACT PAYLOAD DIFFERENCE ===")
    
    # Create test snapshots that match what we see in the logs
    signing_snapshot = {
        "snapshot_id": "qlx-a5b04bb7952cfd7b",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-09-27",
        "input_hashes": [],  # Simplified for testing
        "outcomes": [],  # Simplified for testing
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
        "anchor": {"chain": "sepolia", "tx": None},
        "status": "draft",
        "hashes": {"erb": "test", "results": "test"},
        "reviewer": {
            "name": "Demo Reviewer",
            "license_id": "DEV-123",
            "key_id": "test-key-id",
            "reviewer_pubkey": "test-pubkey",
            "signed_at": "2025-09-27T12:00:00Z",
            "attestation_text": "Test attestation"
        }
    }
    
    verification_snapshot = copy.deepcopy(signing_snapshot)
    verification_snapshot["anchor"] = {
        "chain": "sepolia", 
        "chain_id": None, 
        "dry_run": True, 
        "reason": "web3_not_configured", 
        "tx": None
    }
    verification_snapshot["status"] = "active"
    verification_snapshot["reviewer"]["signature_proof"] = "dummy-signature-for-testing"
    
    # Import required functions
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
            # Create a clean anchor object with ONLY the required fields for signing
            # This ensures deterministic payload regardless of additional fields in the saved snapshot
            clean_anchor = {"chain": "sepolia", "tx": None}
            snapshot_copy["anchor"] = clean_anchor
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
    
    print("1. Building signing payload...")
    signing_payload = build_signature_payload(signing_snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    print("\n2. Building verification payload...")
    verification_payload = build_signature_payload(verification_snapshot)
    print(f"   Verification payload size: {len(verification_payload)} bytes")
    
    print(f"\n3. Comparing payloads...")
    print(f"   Size difference: {len(verification_payload) - len(signing_payload)} bytes")
    print(f"   Payloads identical: {signing_payload == verification_payload}")
    
    if signing_payload != verification_payload:
        print("   ERROR: Payloads differ!")
        # Show first difference
        min_len = min(len(signing_payload), len(verification_payload))
        for i in range(min_len):
            if signing_payload[i] != verification_payload[i]:
                print(f"   First difference at byte {i}")
                print(f"   Signing byte: {signing_payload[i]}")
                print(f"   Verification byte: {verification_payload[i]}")
                # Show surrounding context
                start = max(0, i-20)
                end = min(min_len, i+20)
                print(f"   Context (signing): {signing_payload[start:end]}")
                print(f"   Context (verification): {verification_payload[start:end]}")
                break
        else:
            # If all bytes match up to min_len, show which is longer
            if len(signing_payload) > len(verification_payload):
                print(f"   Signing payload is longer by {len(signing_payload) - len(verification_payload)} bytes")
            elif len(verification_payload) > len(signing_payload):
                print(f"   Verification payload is longer by {len(verification_payload) - len(signing_payload)} bytes")
    else:
        print("   ✓ Payloads are identical")

if __name__ == "__main__":
    debug_payload_difference()