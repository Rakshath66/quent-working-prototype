#!/usr/bin/env python3
"""
Test script that exactly mimics the user's workflow to identify the signature issue
"""

import os
import sys
import json
import copy
from pathlib import Path
from datetime import datetime, timezone

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up environment
os.environ["DATA_DIR"] = "./data"

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified - exact copy of the fixed function"""
    import copy
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    # CRITICAL: Remove signature_proof to avoid circular dependency
    reviewer.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer
    # Also remove any temporary or runtime-only fields that shouldn't be signed
    snapshot_copy.pop("_last_verified", None)  # Remove any verification tracking
    
    # Remove any other fields that might be added after signing
    # These are runtime-only fields that shouldn't be part of the signed payload
    snapshot_copy.pop("_exports", None)  # Export tracking
    
    return canonical_json_bytes(snapshot_copy)

def test_exact_user_workflow():
    """Test the exact workflow that the user is following"""
    print("Testing exact user workflow...")
    print("=" * 50)
    
    # Create directories
    Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
    
    # Step 1: Create initial snapshot (equivalent to assess)
    print("1. Creating initial snapshot (equivalent to assess)...")
    snapshot = {
        "snapshot_id": "qlx-64ebee00fc2db0b7",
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
        "outcomes": [
            # Simplified outcomes - just enough to match the user's case
            {
                "obligation_id": "VARA-001",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "test.pdf:10-20",
                        "ocr": True
                    }
                ]
            },
            {
                "obligation_id": "VARA-002", 
                "status": "pass",
                "evidence": [
                    {
                        "ref": "test.pdf:30-40",
                        "ocr": False
                    }
                ]
            },
            {
                "obligation_id": "VARA-009",
                "status": "fail",
                "evidence": []
            }
            # ... more outcomes to reach 15 total
        ],
        "flags": {
            "stablecoin": False,
            "custody": False,
            "shariah": False,
            "sanctions": False
        },
        "reviewer": None,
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
    
    # Add remaining outcomes to reach 15
    for i in range(3, 16):
        if i != 9:  # Skip VARA-009 as it's already added
            snapshot["outcomes"].append({
                "obligation_id": f"VARA-{i:03d}",
                "status": "pass" if i % 2 == 0 else "fail",
                "evidence": [
                    {
                        "ref": f"test.pdf:{i*10}-{i*10+5}",
                        "ocr": i % 3 == 0
                    }
                ] if i % 2 == 0 else []
            })
    
    print(f"   Created snapshot with {len(snapshot['outcomes'])} outcomes")
    print(f"   Status: {snapshot['status']}")
    print(f"   Anchor: {snapshot['anchor']}")
    
    # Step 2: Apply override (what happens in override endpoint)
    print("\n2. Applying override (VARA-009: fail -> pass)...")
    
    # Find VARA-009 and fix it
    for outcome in snapshot["outcomes"]:
        if outcome["obligation_id"] == "VARA-009":
            outcome["status"] = "pass"
            outcome["overridden_by"] = {
                "name": "Demo Reviewer",
                "reason": "test"
            }
            break
    
    # Add override record
    if "_overrides" not in snapshot:
        snapshot["_overrides"] = []
    snapshot["_overrides"].append({
        "id": "override-1",
        "snapshot_id": "qlx-64ebee00fc2db0b7",
        "obligation_id": "VARA-009",
        "from_status": "fail",
        "to_status": "pass",
        "reason": "test",
        "reviewer_name": "Demo Reviewer",
        "created_at": "2025-01-15T10:00:00Z"
    })
    
    print("   Override applied successfully")
    
    # Step 3: Simulate signing (what happens in sign endpoint)
    print("\n3. Simulating signing process...")
    
    # Add reviewer info
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    snapshot["reviewer"] = {
        "name": "Demo Reviewer",
        "license_id": "DEV-123",
        "key_id": "test-key-1",
        "reviewer_pubkey": "test-pubkey-b64",
        "signed_at": now_iso,
        "attestation_text": f"I, Demo Reviewer, licensed DEV-123, reviewed the listed materials and attest that the outcomes reflect a professional opinion as of {now_iso}. This is not a guarantee. Evidence labels point to the specific sections reviewed. I understand this snapshot may be revoked if material facts change."
    }
    
    # Build signature payload (BEFORE adding signature)
    signing_payload = build_signature_payload(snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Add signature and other fields (what happens in sign endpoint)
    snapshot["reviewer"]["signature_proof"] = "test-signature-b64"
    snapshot["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64, "chain_id": 11155111}
    snapshot["status"] = "active"
    snapshot["revocation"] = {"status": "active", "revoked_by": None, "reason": None, "ts": None}
    
    print("   Added signature and updated fields")
    print(f"   Updated status: {snapshot['status']}")
    print(f"   Updated anchor: {snapshot['anchor']}")
    
    # Save snapshot
    snapshot_file = Path("./data/snapshots") / f"{snapshot['snapshot_id']}.json"
    with open(snapshot_file, 'w') as f:
        json.dump(snapshot, f, indent=2)
    print(f"   Snapshot saved to {snapshot_file}")
    
    # Step 4: Simulate verification (what happens in verify endpoint)
    print("\n4. Simulating verification process...")
    
    # Load snapshot
    with open(snapshot_file, 'r') as f:
        loaded_snapshot = json.load(f)
    
    print(f"   Loaded snapshot status: {loaded_snapshot['status']}")
    print(f"   Loaded snapshot anchor: {loaded_snapshot['anchor']}")
    print(f"   Loaded snapshot has signature_proof: {'signature_proof' in loaded_snapshot['reviewer']}")
    
    # Check for any additional fields that might affect the payload
    additional_fields = []
    for key in loaded_snapshot.keys():
        if key.startswith("_"):
            additional_fields.append(key)
    if additional_fields:
        print(f"   Additional fields found: {additional_fields}")
    
    # Build verification payload
    verify_payload = build_signature_payload(loaded_snapshot)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Compare payloads
    print("\n5. Comparing payloads...")
    payloads_match = signing_payload == verify_payload
    size_difference = len(verify_payload) - len(signing_payload)
    
    print(f"   Payloads match: {payloads_match}")
    print(f"   Size difference: {size_difference} bytes")
    
    if payloads_match:
        print("\n✅ SUCCESS: Payloads are consistent!")
        print("   This indicates the fix should work for the user's workflow.")
        return True
    else:
        print("\n❌ FAILURE: Payloads are still inconsistent!")
        print("   There's still an issue with the signature payload consistency.")
        
        # Let's do a detailed comparison
        signing_str = signing_payload.decode('utf-8')
        verify_str = verify_payload.decode('utf-8')
        
        print(f"\n   Detailed analysis:")
        print(f"   Signing payload hash: {hash(signing_str)}")
        print(f"   Verify payload hash: {hash(verify_str)}")
        
        # Write payloads to files for detailed analysis
        with open("./signing_payload_debug.json", "w") as f:
            json.dump(json.loads(signing_str), f, indent=2, sort_keys=True)
        with open("./verify_payload_debug.json", "w") as f:
            json.dump(json.loads(verify_str), f, indent=2, sort_keys=True)
        print("   Wrote detailed payloads to signing_payload_debug.json and verify_payload_debug.json")
        
        return False

def main():
    """Main function"""
    print("Exact User Workflow Test")
    print("=" * 50)
    
    success = test_exact_user_workflow()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ TEST PASSED - The fix should resolve the user's issue")
        print("\nWhat this means:")
        print("1. The signature payload is now consistent between signing and verification")
        print("2. The 1-byte difference should be eliminated")
        print("3. The user should no longer get 'signature_invalid_data_modified'")
    else:
        print("❌ TEST FAILED - More investigation needed")
        print("Check the debug files for detailed payload differences")
    print("=" * 50)

if __name__ == "__main__":
    main()