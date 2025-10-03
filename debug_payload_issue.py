#!/usr/bin/env python3
"""
Debug script to identify the exact 1-byte difference in payload building
"""

import os
import sys
import json
import copy
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up environment
os.environ["DATA_DIR"] = "./data"

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload_debug(snapshot):
    """Debug version of build_signature_payload function"""
    print("=== DEBUG BUILD SIGNATURE PAYLOAD ===")
    
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    print(f"Original snapshot keys: {list(snapshot.keys())}")
    
    # Remove reviewer signature_proof to avoid circular dependency
    reviewer = snapshot_copy.get("reviewer") or {}
    if "signature_proof" in reviewer:
        print("Removing signature_proof from reviewer")
        reviewer.pop("signature_proof", None)
        snapshot_copy["reviewer"] = reviewer
    
    # Remove all runtime-only fields that shouldn't be part of the signed payload
    runtime_fields = [
        "_last_verified",    # Verification tracking
        "_exports",          # Export tracking
        "_bundle_meta",      # Bundle metadata
        "_erb_rules",        # ERB rules
        "_overrides"         # Override records (these affect results_hash but not signature)
    ]
    
    removed_fields = []
    for field in runtime_fields:
        if field in snapshot_copy:
            print(f"Removing runtime field: {field}")
            removed_fields.append(field)
            snapshot_copy.pop(field, None)
    
    if removed_fields:
        print(f"Removed fields: {removed_fields}")
    
    # Normalize complex fields to their signing-time structure
    # Anchor: Only include chain info, not transaction details added after signing
    if "anchor" in snapshot_copy:
        anchor = snapshot_copy["anchor"]
        if isinstance(anchor, dict):
            print(f"Normalizing anchor: {anchor}")
            # For signing/verification, only include chain info
            snapshot_copy["anchor"] = {"chain": anchor.get("chain", "sepolia")}
            print(f"Normalized anchor: {snapshot_copy['anchor']}")
    
    # Revocation: Use consistent structure with null values for runtime fields
    if "revocation" in snapshot_copy:
        revocation = snapshot_copy["revocation"]
        if isinstance(revocation, dict):
            print(f"Normalizing revocation: {revocation}")
            # For signing/verification, use consistent structure
            snapshot_copy["revocation"] = {
                "status": revocation.get("status", "active"),
                "revoked_by": None,
                "reason": None,
                "ts": None
            }
            print(f"Normalized revocation: {snapshot_copy['revocation']}")
    
    # Ensure deterministic JSON encoding
    result = canonical_json_bytes(snapshot_copy)
    print(f"Final payload size: {len(result)} bytes")
    print("=== END DEBUG BUILD SIGNATURE PAYLOAD ===")
    return result

def debug_payload_difference():
    """Debug the payload difference by creating a test case"""
    print("Debugging payload difference...")
    
    # Create a test snapshot similar to what would be created
    snapshot = {
        "snapshot_id": "qlx-7544c94917898aca",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {
                "filename": "test1.pdf",
                "sha256": "9552f60df00c6b5d50042a65564744db70343defb8cd66a5b4eccfd45cd2acf5"
            },
            {
                "filename": "test2.pdf", 
                "sha256": "ffede5114b8305798a50881d5e47ebc5683aeb0275ab52c3067b1e0f09bc5524"
            },
            {
                "filename": "test3.docx",
                "sha256": "efecd6159d30747f67da668172d43274a4c636173ffa28ea0ef2138cbceb5fb7"
            }
        ],
        "outcomes": [],  # Will populate with outcomes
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
        # Add some runtime fields that might be present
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
    
    print("1. Testing payload building BEFORE adding signature...")
    # Simulate what happens during signing - build payload BEFORE adding signature
    signing_payload = build_signature_payload_debug(snapshot.copy())
    print(f"Signing payload size: {len(signing_payload)} bytes")
    
    # Add signature (what happens during signing)
    snapshot["reviewer"]["signature_proof"] = "test-signature-b64"
    
    # Add other fields that get added after signing
    snapshot["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64, "chain_id": 11155111}
    snapshot["_last_verified"] = "2025-01-15T11:00:00Z"
    snapshot["_exports"] = [{"ts": "2025-01-15T11:00:00Z", "by": "test"}]
    
    print("\n2. Testing payload building AFTER adding signature and other fields...")
    # Simulate what happens during verification - build payload from modified snapshot
    verify_payload = build_signature_payload_debug(snapshot.copy())
    print(f"Verification payload size: {len(verify_payload)} bytes")
    
    # Compare
    print(f"\n3. Comparison:")
    print(f"Payloads match: {signing_payload == verify_payload}")
    print(f"Size difference: {len(verify_payload) - len(signing_payload)} bytes")
    
    if signing_payload != verify_payload:
        print("❌ PAYLOADS DON'T MATCH - There's still an issue!")
        # Let's examine the differences
        signing_str = signing_payload.decode('utf-8')
        verify_str = verify_payload.decode('utf-8')
        
        print(f"Signing payload hash: {hash(signing_str)}")
        print(f"Verify payload hash: {hash(verify_str)}")
        
        # Write to files for detailed comparison
        with open("./debug_signing_payload.json", "w") as f:
            json.dump(json.loads(signing_str), f, indent=2, sort_keys=True)
        with open("./debug_verify_payload.json", "w") as f:
            json.dump(json.loads(verify_str), f, indent=2, sort_keys=True)
        print("Wrote payloads to debug files for comparison")
    else:
        print("✅ PAYLOADS MATCH - The fix should work!")

def main():
    """Main function"""
    print("Debug Payload Issue")
    print("=" * 30)
    debug_payload_difference()
    print("=" * 30)

if __name__ == "__main__":
    main()