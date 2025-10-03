#!/usr/bin/env python3
"""
Test the signature fix v2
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

def build_signature_payload_v2(snapshot: dict) -> bytes:
    """Robust version with explicit debugging"""
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # Explicitly remove reviewer signature_proof to avoid circular dependency
    if "reviewer" in snapshot_copy:
        if snapshot_copy["reviewer"] is None:
            # If reviewer is None, set it to empty dict to avoid issues
            snapshot_copy["reviewer"] = {}
        elif isinstance(snapshot_copy["reviewer"], dict):
            # Remove signature_proof if it exists
            if "signature_proof" in snapshot_copy["reviewer"]:
                del snapshot_copy["reviewer"]["signature_proof"]
        else:
            # If reviewer is not a dict, set it to empty dict
            snapshot_copy["reviewer"] = {}
    
    # Remove ALL underscore-prefixed fields (runtime-only fields)
    keys_to_remove = [key for key in snapshot_copy.keys() if key.startswith('_')]
    for key in keys_to_remove:
        del snapshot_copy[key]
    
    # Normalize anchor to signing-time structure (only chain info)
    if "anchor" in snapshot_copy:
        if isinstance(snapshot_copy["anchor"], dict):
            snapshot_copy["anchor"] = {"chain": snapshot_copy["anchor"].get("chain", "sepolia")}
        else:
            snapshot_copy["anchor"] = {"chain": "sepolia"}
    
    # Normalize revocation to signing-time structure
    if "revocation" in snapshot_copy:
        if isinstance(snapshot_copy["revocation"], dict):
            snapshot_copy["revocation"] = {
                "status": snapshot_copy["revocation"].get("status", "active"),
                "revoked_by": None,
                "reason": None,
                "ts": None
            }
        else:
            snapshot_copy["revocation"] = {
                "status": "active",
                "revoked_by": None,
                "reason": None,
                "ts": None
            }
    
    # Ensure deterministic JSON encoding
    return canonical_json_bytes(snapshot_copy)

def test_signature_fix_v2():
    """Test the signature fix v2"""
    print("Testing signature fix v2...")
    
    # Create a test snapshot that mimics the real one
    snapshot = {
        "snapshot_id": "qlx-7544c94917898aca",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {
                "filename": "Crypto Compliance Framework in Key Middle East Jurisdictions (1).pdf",
                "sha256": "9552f60df00c6b5d50042a65564744db70343defb8cd66a5b4eccfd45cd2acf5"
            },
            {
                "filename": "Crypto Compliance Framework in Key Middle East Jurisdictions.pdf", 
                "sha256": "ffede5114b8305798a50881d5e47ebc5683aeb0275ab52c3067b1e0f09bc5524"
            },
            {
                "filename": "Qoder_Prompt_Playbook_Step-by-Step_Guide_for_Building_a_Crypto_Compliance_Platform.docx",
                "sha256": "efecd6159d30747f67da668172d43274a4c636173ffa28ea0ef2138cbceb5fb7"
            }
        ],
        "outcomes": [],  # Will populate with 15 outcomes
        "flags": {
            "stablecoin": False,
            "custody": False,
            "shariah": False,
            "sanctions": False
        },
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
        "status": "active",
        "hashes": {
            "erb": "test-erb-hash-value",
            "results": "test-results-hash-value"
        },
        # Runtime fields that should be removed
        "_overrides": [
            {
                "id": "override-1",
                "snapshot_id": "qlx-7544c94917898aca",
                "obligation_id": "VARA-009",
                "from_status": "fail",
                "to_status": "pass",
                "reason": "t",
                "reviewer_name": "Demo Reviewer",
                "created_at": "2025-01-15T10:00:00Z"
            }
        ]
    }
    
    # Add 15 outcomes
    for i in range(1, 16):
        obligation_id = f"VARA-{i:03d}"
        status = "fail" if i == 9 else ("pass" if i % 2 == 0 else "pass")
        evidence = [] if i == 9 else [
            {
                "ref": f"doc{i}.pdf:{i*10}-{i*10+5}",
                "ocr": i % 3 == 0
            }
        ]
        
        snapshot["outcomes"].append({
            "obligation_id": obligation_id,
            "status": status,
            "evidence": evidence
        })
    
    print("1. Building signature payload (BEFORE adding signature)...")
    signing_payload = build_signature_payload_v2(snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Add signature (what happens during signing)
    snapshot["reviewer"]["signature_proof"] = "test-signature-b64"
    
    # Add other fields that get added after signing
    snapshot["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64, "chain_id": 11155111}
    snapshot["_last_verified"] = "2025-01-15T11:00:00Z"
    snapshot["_exports"] = [{"ts": "2025-01-15T11:00:00Z", "by": "test"}]
    
    print("2. Building verification payload (AFTER adding signature and other fields)...")
    verify_payload = build_signature_payload_v2(snapshot)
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
        
        # Debug the difference
        signing_str = signing_payload.decode('utf-8')
        verify_str = verify_payload.decode('utf-8')
        
        print(f"\nDebug info:")
        print(f"Signing payload hash: {hash(signing_str)}")
        print(f"Verify payload hash: {hash(verify_str)}")
        
        # Write to files for comparison
        with open("./debug_signing_v2.json", "w") as f:
            json.dump(json.loads(signing_str), f, indent=2, sort_keys=True)
        with open("./debug_verify_v2.json", "w") as f:
            json.dump(json.loads(verify_str), f, indent=2, sort_keys=True)
            
        print("Wrote debug files for comparison")
        return False

def main():
    """Main function"""
    print("Signature Fix Test v2")
    print("=" * 30)
    
    success = test_signature_fix_v2()
    
    print("\n" + "=" * 30)
    if success:
        print("✅ TEST PASSED - The signature fix should work")
    else:
        print("❌ TEST FAILED - More investigation needed")
    print("=" * 30)

if __name__ == "__main__":
    main()