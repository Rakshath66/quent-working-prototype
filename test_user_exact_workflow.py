#!/usr/bin/env python3
"""
Test script that simulates the exact workflow the user described:
1. Upload documents (simulated)
2. Run assessment (simulated) 
3. Skip viewer session (as user said they didn't implement step 3)
4. Apply overrides (simulated)
5. Sign snapshot
6. Verify snapshot
"""

import os
import sys
import json
import base64
import copy
from pathlib import Path
from datetime import datetime, timezone

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up environment
os.environ["DATA_DIR"] = "./data"

from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
from engine.hashutil import canonical_json_bytes, sha256_hex


def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified - exact copy of the function from main.py"""
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    # CRITICAL: Remove signature_proof to avoid circular dependency
    reviewer.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer
    # Also remove any temporary or runtime-only fields that shouldn't be signed
    snapshot_copy.pop("_last_verified", None)  # Remove any verification tracking
    return canonical_json_bytes(snapshot_copy)


def create_initial_snapshot():
    """Create an initial snapshot (equivalent to upload + assess)"""
    return {
        "snapshot_id": "user-workflow-test-123",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {
                "filename": "whitepaper.pdf",
                "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
            },
            {
                "filename": "tokenomics.xlsx",
                "sha256": "b2c3d4e5f6789012345678901234567890123456789012345678901234567890"
            }
        ],
        "outcomes": [
            {
                "obligation_id": "VARA-001",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "whitepaper.pdf:10-20",
                        "ocr": True
                    }
                ]
            },
            {
                "obligation_id": "VARA-002",
                "status": "fail",
                "evidence": []
            },
            {
                "obligation_id": "VARA-003",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "tokenomics.xlsx:5-15",
                        "ocr": False
                    }
                ]
            }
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
            "erb": "test-erb-hash-value-for-user-workflow",
            "results": "initial-results-hash-value"
        }
    }


def apply_override(snapshot, obligation_id, new_status, reason, reviewer_name):
    """Apply an override to a snapshot (simulating the override endpoint)"""
    print(f"   Applying override for {obligation_id}: {new_status} ({reason})")
    
    # Find the obligation to override
    found = None
    for row in snapshot["outcomes"]:
        if row["obligation_id"] == obligation_id:
            found = row
            break
    
    if not found:
        raise ValueError(f"Obligation {obligation_id} not found")
    
    from_status = found["status"]
    to_status = new_status
    
    if to_status not in {"pass", "fail", "n/a"}:
        raise ValueError(f"Invalid status: {to_status}")
    
    if not reason or len(reason) > 200:
        raise ValueError(f"Invalid reason: {reason}")
    
    # Apply the override
    found["status"] = to_status
    found["overridden_by"] = {"name": reviewer_name, "reason": reason}
    
    # Add to overrides list
    if "_overrides" not in snapshot:
        snapshot["_overrides"] = []
    
    override_record = {
        "id": f"override-{len(snapshot['_overrides']) + 1}",
        "snapshot_id": snapshot["snapshot_id"],
        "obligation_id": obligation_id,
        "from_status": from_status,
        "to_status": to_status,
        "reason": reason,
        "reviewer_name": reviewer_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    
    snapshot["_overrides"].append(override_record)
    
    # Update results hash (as done in the override endpoint)
    results_hash = sha256_hex(canonical_json_bytes(snapshot["outcomes"])).hexdigest()
    snapshot["hashes"]["results"] = results_hash
    
    print(f"   Override applied successfully. New results hash: {results_hash}")
    return snapshot


def sign_snapshot(snapshot, reviewer_name, license_id):
    """Sign a snapshot (simulating the sign endpoint)"""
    print("   Signing snapshot...")
    
    # Load keys
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        raise RuntimeError("Private key not available")
    
    # Prepare reviewer information
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attestation_text = (
        f"I, {reviewer_name}, licensed {license_id}, reviewed the listed materials and attest that the outcomes reflect a "
        f"professional opinion as of {now_iso}. This is not a guarantee. Evidence labels point to the specific "
        f"sections reviewed. I understand this snapshot may be revoked if material facts change."
    )
    
    snapshot["reviewer"] = {
        "name": reviewer_name,
        "license_id": license_id,
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": attestation_text,
    }
    
    # Build signature payload (what gets signed)
    print("   Building signature payload...")
    signing_payload = build_signature_payload(snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Sign the payload
    print("   Signing payload...")
    signature_b64 = sign_payload(signing_payload, private_key)
    print(f"   Generated signature: {signature_b64[:30]}...")
    
    # Add signature to snapshot
    snapshot["reviewer"]["signature_proof"] = signature_b64
    snapshot["status"] = "active"
    
    # Update anchor info (simplified)
    snapshot["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64}
    
    print("   Snapshot signed successfully")
    return snapshot, signing_payload


def verify_snapshot(snapshot):
    """Verify a snapshot (simulating the verify endpoint)"""
    print("   Verifying snapshot...")
    
    # Extract verification data
    reviewer = snapshot.get("reviewer", {})
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    
    if not signature or not pubkey:
        raise ValueError("Missing signature or public key")
    
    # Build verification payload (what gets verified)
    print("   Building verification payload...")
    verify_payload = build_signature_payload(snapshot)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Verify signature
    print("   Verifying signature...")
    is_valid = verify_signature(verify_payload, signature, pubkey)
    print(f"   Signature verification result: {is_valid}")
    
    return is_valid, verify_payload


def test_user_exact_workflow():
    """Test the exact workflow the user described"""
    print("=" * 70)
    print("TESTING EXACT USER WORKFLOW")
    print("1. Upload documents (simulated)")
    print("2. Run assessment (simulated)")
    print("3. SKIP viewer session (as user said they didn't implement step 3)")
    print("4. Apply overrides (simulated)")
    print("5. Sign snapshot")
    print("6. Verify snapshot")
    print("=" * 70)
    
    # Create directories
    Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
    
    # Step 1 & 2: Upload documents + Run assessment (simulated as creating initial snapshot)
    print("\n1. Creating initial snapshot (equivalent to upload + assess)...")
    snapshot = create_initial_snapshot()
    print(f"   Created snapshot with ID: {snapshot['snapshot_id']}")
    print(f"   Status: {snapshot['status']}")
    print(f"   Outcomes count: {len(snapshot['outcomes'])}")
    
    # Step 3: SKIP viewer session (as user said they didn't implement step 3)
    print("\n2. SKIPPING viewer session (as user indicated)...")
    print("   No viewer session started")
    
    # Step 4: Apply overrides (simulating what would happen in the UI)
    print("\n3. Applying overrides...")
    try:
        # Apply an override to fix the failing obligation
        snapshot = apply_override(
            snapshot, 
            "VARA-002",  # The failing obligation
            "pass",      # Change to pass
            "Reviewed additional documentation and confirmed compliance",
            "Test Reviewer"
        )
        print("   Override applied successfully")
    except Exception as e:
        print(f"   ERROR applying override: {e}")
        return False
    
    # Step 5: Sign snapshot
    print("\n4. Signing snapshot...")
    try:
        signed_snapshot, signing_payload = sign_snapshot(
            snapshot,
            "Test Reviewer",
            "TEST-LIC-123"
        )
        print("   Snapshot signed successfully")
    except Exception as e:
        print(f"   ERROR signing snapshot: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Save the signed snapshot to disk
    print("\n5. Saving signed snapshot to disk...")
    snapshot_file = Path("./data/snapshots") / f"{signed_snapshot['snapshot_id']}.json"
    with open(snapshot_file, 'w') as f:
        json.dump(signed_snapshot, f, indent=2)
    print(f"   Saved snapshot to {snapshot_file}")
    
    # Step 6: Verify snapshot
    print("\n6. Verifying snapshot...")
    try:
        is_valid, verify_payload = verify_snapshot(signed_snapshot)
        
        if is_valid:
            print("\n✅ SUCCESS: Signature verification passed!")
            print("   This indicates the user's workflow should work correctly.")
            
            # Show what the verification response would look like
            print("\n   Verification response would be:")
            json_bytes = canonical_json_bytes(signed_snapshot)
            json_sha256 = sha256_hex(json_bytes).hexdigest()
            
            response = {
                "json_sha256": json_sha256,
                "anchor_tx": signed_snapshot.get("anchor", {}).get("tx"),
                "status": signed_snapshot.get("status"),
                "reviewer": {
                    "name": signed_snapshot["reviewer"]["name"],
                    "license_id": signed_snapshot["reviewer"]["license_id"],
                    "signed_at": signed_snapshot["reviewer"]["signed_at"],
                },
                "jurisdiction": signed_snapshot.get("jurisdiction"),
                "reg_version": signed_snapshot.get("reg_version"),
                "hashes": {
                    "erb": signed_snapshot.get("hashes", {}).get("erb"),
                    "results": signed_snapshot.get("hashes", {}).get("results"),
                },
                "engine_version": signed_snapshot.get("engine_version"),
            }
            
            print(json.dumps(response, indent=2))
            return True
        else:
            print("\n❌ FAILURE: Signature verification failed!")
            print("   This indicates there's an issue with the signature process.")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR during verification: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main function to run the test"""
    print("Testing user's exact workflow (without viewer session)...")
    
    try:
        success = test_user_exact_workflow()
        
        print("\n" + "=" * 70)
        if success:
            print("✅ USER WORKFLOW TEST COMPLETED SUCCESSFULLY")
            print("The user's workflow (without viewer session) should work correctly.")
            print("If they're still getting 'signature_invalid', the issue might be:")
            print("1. Different keys being used for signing vs verification")
            print("2. Environment variables changing between operations")
            print("3. Server restart between signing and verification")
            print("4. Issues with how the API is being called")
        else:
            print("❌ USER WORKFLOW TEST FAILED")
            print("There's an issue with the signature process that needs to be addressed.")
        print("=" * 70)
        
        return success
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)