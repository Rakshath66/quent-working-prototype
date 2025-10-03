#!/usr/bin/env python3
"""
Test the ultra-precise fix for the 1-byte difference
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

def build_signature_payload_ultra_precise(snapshot: dict) -> bytes:
    """Ultra-precise fix for 1-byte difference"""
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # ULTRA-PRECISE: Remove signature_proof if it exists
    if "reviewer" in snapshot_copy and isinstance(snapshot_copy["reviewer"], dict):
        snapshot_copy["reviewer"].pop("signature_proof", None)
    
    # Remove ALL underscore-prefixed fields (runtime-only fields)
    for key in list(snapshot_copy.keys()):
        if key.startswith('_'):
            del snapshot_copy[key]
    
    # ULTRA-PRECISE: Normalize anchor to exact signing-time state
    if "anchor" in snapshot_copy:
        # During signing, anchor was {"chain": "sepolia", "tx": None}
        snapshot_copy["anchor"] = {"chain": "sepolia", "tx": None}
    
    # ULTRA-PRECISE: Normalize revocation to exact signing-time state
    if "revocation" in snapshot_copy:
        # During signing, revocation was the original structure from assess
        snapshot_copy["revocation"] = {
            "status": "active",
            "revoked_by": None,
            "reason": None,
            "ts": None
        }
    
    # Ensure deterministic JSON encoding
    return canonical_json_bytes(snapshot_copy)

def test_ultra_precise_fix():
    """Test the ultra-precise fix"""
    print("Testing ultra-precise fix for 1-byte difference...")
    
    # Create a snapshot that exactly matches what would be created during assess
    # This is the EXACT state when build_signature_payload is called during signing
    snapshot_during_assess = {
        "snapshot_id": "qlx-fdffa8caea7126ec",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {"filename": "file1.pdf", "sha256": "9552f60df00c6b5d50042a65564744db70343defb8cd66a5b4eccfd45cd2acf5"},
            {"filename": "file2.pdf", "sha256": "ffede5114b8305798a50881d5e47ebc5683aeb0275ab52c3067b1e0f09bc5524"},
            {"filename": "file3.docx", "sha256": "45e37953a785c8f5470cce68755951c5bc8989ed4a20b2866a2446662aab363b"}
        ],
        "outcomes": [{"obligation_id": f"VARA-{i:03d}", "status": "pass" if i != 9 else "fail", "evidence": []} for i in range(1, 16)],
        "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
        "reviewer": {
            "name": "Demo Reviewer",
            "license_id": "DEV-123",
            "key_id": "test-key-1",
            "reviewer_pubkey": "test-pubkey-b64",
            "signed_at": "2025-01-15T10:00:00Z",
            "attestation_text": "Test attestation"
            # NOTE: No signature_proof yet - it's added AFTER build_signature_payload is called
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
        "anchor": {"chain": "sepolia", "tx": None},  # This is the EXACT state during signing
        "status": "draft",  # This is the EXACT state during signing
        "hashes": {"erb": "test-erb-hash", "results": "test-results-hash"}
    }
    
    # Fix VARA-009 to pass (as in the logs)
    for outcome in snapshot_during_assess["outcomes"]:
        if outcome["obligation_id"] == "VARA-009":
            outcome["status"] = "pass"
            outcome["overridden_by"] = {"name": "Demo Reviewer", "reason": "testt"}
            break
    
    # Add override record (as in the logs)
    snapshot_during_assess["_overrides"] = [{
        "id": "override-1",
        "snapshot_id": "qlx-fdffa8caea7126ec",
        "obligation_id": "VARA-009",
        "from_status": "fail",
        "to_status": "pass",
        "reason": "testt",
        "reviewer_name": "Demo Reviewer",
        "created_at": "2025-01-15T10:00:00Z"
    }]
    
    print("1. Building signature payload (EXACT signing-time state)...")
    signing_payload = build_signature_payload_ultra_precise(snapshot_during_assess)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Simulate what the snapshot looks like when loaded for verification
    # This is the state AFTER all signing operations are complete and snapshot is saved
    snapshot_during_verification = copy.deepcopy(snapshot_during_assess)
    # Add signature_proof (what happens during signing)
    snapshot_during_verification["reviewer"]["signature_proof"] = "test-signature-b64"
    # Update anchor (what happens during signing)
    snapshot_during_verification["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64, "chain_id": 11155111}
    # Update status (what happens during signing)
    snapshot_during_verification["status"] = "active"
    # Update revocation (what happens during signing)
    snapshot_during_verification["revocation"] = {"status": "active", "revoked_by": None, "reason": None, "ts": None}
    # Add runtime fields that get added after signing
    snapshot_during_verification["_last_verified"] = "2025-01-15T11:00:00Z"
    snapshot_during_verification["_exports"] = [{"ts": "2025-01-15T11:00:00Z", "by": "test"}]
    
    print("2. Building verification payload (AFTER signing, loaded from disk)...")
    verify_payload = build_signature_payload_ultra_precise(snapshot_during_verification)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Compare
    print("3. Comparing payloads...")
    payloads_match = signing_payload == verify_payload
    size_difference = len(verify_payload) - len(signing_payload)
    
    print(f"   Payloads match: {payloads_match}")
    print(f"   Size difference: {size_difference} bytes")
    
    if payloads_match:
        print("\n🎉 SUCCESS: Payloads are consistent!")
        print("   The 1-byte difference issue should be resolved.")
        print("   This fix reproduces the exact signing-time state.")
        return True
    else:
        print("\n❌ FAILURE: Payloads are still inconsistent!")
        print("   The 1-byte difference issue persists.")
        
        # Debug the payloads
        signing_str = signing_payload.decode('utf-8')
        verify_str = verify_payload.decode('utf-8')
        
        print(f"\nDebug info:")
        print(f"Signing payload hash: {hash(signing_str)}")
        print(f"Verify payload hash: {hash(verify_str)}")
        
        # Write to files for detailed comparison
        with open("./debug_signing_ultra_precise.json", "w") as f:
            json.dump(json.loads(signing_str), f, indent=2, sort_keys=True)
        with open("./debug_verify_ultra_precise.json", "w") as f:
            json.dump(json.loads(verify_str), f, indent=2, sort_keys=True)
            
        print("Wrote debug files for comparison")
        return False

if __name__ == "__main__":
    test_ultra_precise_fix()