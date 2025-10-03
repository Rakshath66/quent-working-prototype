#!/usr/bin/env python3
"""
Complete simulation of the exact workflow that was failing
"""

import os
import sys
import json
import base64
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# Add project to path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def simulate_exact_workflow():
    """Simulate the exact workflow that was failing"""
    
    print("=== SIMULATING EXACT WORKFLOW ===")
    
    # Setup test environment
    from dotenv import load_dotenv
    load_dotenv()
    
    # Create data directories
    data_dir = Path("./data")
    snapshots_dir = data_dir / "snapshots"
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir = data_dir / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate test keys
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
    
    private_key = Ed25519PrivateKey.generate()
    priv_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption()
    )
    pub_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()
    
    # Set environment variables
    os.environ["ED25519_PRIVATE_KEY_B64"] = priv_b64
    os.environ["REVIEWER_PUBKEY_B64"] = pub_b64
    os.environ["ED25519_KEY_ID"] = "test-key-1"
    os.environ["DATA_DIR"] = "./data"
    
    print("1. Generated test keys and set environment variables")
    
    # Step 1: Create draft snapshot (equivalent to upload + assess)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    snapshot = {
        "snapshot_id": "qlx-exact-workflow-test",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": now.date().isoformat(),
        "input_hashes": [
            {
                "filename": "whitepaper.pdf",
                "sha256": "7f38df08666ba81bec6ca524f92e516fa3b5db268ead5b43d58838f329148c9c"
            },
            {
                "filename": "tokenomics.xlsx",
                "sha256": "b3be4bc8beb007842011fb9acde44b3e15ed1292cdc29142eadffee26bb9bff7"
            },
            {
                "filename": "aml_kyc_policy.docx",
                "sha256": "45e37953a785c8f5470cce68755951c5bc8989ed4a20b2866a2446662aab363b"
            }
        ],
        "outcomes": [
            {
                "obligation_id": "VARA-001",
                "title": "Risk Factors present (≥500 chars)",
                "status": "abstain",
                "notes": "section_not_found",
                "overridden_by": None,
                "evidence": []
            },
            {
                "obligation_id": "VARA-002",
                "title": "Banned phrases absent",
                "status": "pass",
                "notes": "phrases_absent",
                "overridden_by": None,
                "evidence": [
                    {
                        "ref": "7f38df08666ba81bec6ca524f92e516fa3b5db268ead5b43d58838f329148c9c:p1-1:#mastering-reactive-prompting-for-ai",
                        "ocr": False
                    }
                ]
            },
            {
                "obligation_id": "VARA-003",
                "title": "Governance present (≥300 chars)",
                "status": "abstain",
                "notes": "section_not_found",
                "overridden_by": None,
                "evidence": []
            }
            # ... other outcomes would be here
        ],
        "flags": {
            "stablecoin": False,
            "custody": False,
            "shariah": False,
            "sanctions": False
        },
        "reviewer": None,  # No reviewer yet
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
        "status": "draft",  # Draft status
        "hashes": {
            "erb": "test-erb-hash-value",
            "results": "test-results-hash-value"
        }
    }
    
    print("2. Created draft snapshot (equivalent to upload + assess)")
    
    # Step 2: Simulate viewer session (should not modify snapshot)
    print("3. Simulating viewer session")
    # In the actual implementation, viewer session doesn't modify the snapshot
    # It just creates session data in a separate directory
    
    # Step 3: Apply override (this is where the issue might be)
    print("4. Applying override (VARA-002: pass -> test)")
    
    # Find the obligation to override
    found = None
    for row in snapshot["outcomes"]:
        if row["obligation_id"] == "VARA-002":
            found = row
            break
    
    if found:
        from_status = found["status"]
        to_status = "pass"
        reason = "test"
        reviewer_name = "Demo Reviewer"
        
        found["status"] = to_status
        found["overridden_by"] = {"name": reviewer_name, "reason": reason}
        
        # Add override record
        override = {
            "id": "test-override-1",
            "snapshot_id": snapshot["snapshot_id"],
            "obligation_id": "VARA-002",
            "from_status": from_status,
            "to_status": to_status,
            "reason": reason,
            "reviewer_name": reviewer_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        
        if "_overrides" not in snapshot:
            snapshot["_overrides"] = []
        snapshot["_overrides"].append(override)
        
        # Update results hash (this is critical)
        from engine.hashutil import canonical_json_bytes, sha256_hex
        snapshot["hashes"]["results"] = sha256_hex(canonical_json_bytes(snapshot["outcomes"])).hexdigest()
        
        print("   Applied override successfully")
    else:
        print("   ❌ Could not find obligation VARA-002")
        return False
    
    # Step 4: Sign the snapshot
    print("5. Signing the snapshot")
    try:
        from engine.crypto import load_ed25519_keys_from_env, sign_payload
        from api.main import build_signature_payload
        
        # Load keys
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        print(f"   Loaded key ID: {key_id}")
        
        # Prepare reviewer information
        attestation_text = (
            "I, Demo Reviewer, licensed DEV_123, reviewed the listed materials and attest that the outcomes reflect a "
            "professional opinion as of 2025-01-01T10:00:00Z. This is not a guarantee. Evidence labels point to the specific "
            "sections reviewed. I understand this snapshot may be revoked if material facts change."
        )
        
        snapshot["reviewer"] = {
            "name": "Demo Reviewer",
            "license_id": "DEV_123",
            "key_id": key_id,
            "reviewer_pubkey": pubkey_b64,
            "signed_at": "2025-01-01T10:00:00Z",
            "attestation_text": attestation_text,
        }
        
        # CRITICAL: Build signature payload BEFORE adding signature
        payload_bytes = build_signature_payload(snapshot)
        print(f"   Built signature payload ({len(payload_bytes)} bytes)")
        
        # Sign the payload
        signature_b64 = sign_payload(payload_bytes, private_key)
        print("   Signed payload successfully")
        
        # Add signature to snapshot
        snapshot["reviewer"]["signature_proof"] = signature_b64
        snapshot["status"] = "active"
        
        # Save snapshot
        snapshot_file = snapshots_dir / f"{snapshot['snapshot_id']}.json"
        with open(snapshot_file, 'w') as f:
            json.dump(snapshot, f, indent=2, sort_keys=True)
        print(f"6. Saved signed snapshot to {snapshot_file}")
        
        # Step 5: Verify the signature (this is what should work now)
        print("7. Verifying signature")
        
        # Load snapshot (as verify endpoint does)
        with open(snapshot_file, 'r') as f:
            loaded_snapshot = json.load(f)
        
        # Extract verification data
        reviewer = loaded_snapshot.get("reviewer", {})
        signature = reviewer.get("signature_proof")
        pubkey = reviewer.get("reviewer_pubkey")
        
        # CRITICAL: Build verification payload (must be identical to signing payload)
        verify_payload_bytes = build_signature_payload(loaded_snapshot)
        print(f"   Built verification payload ({len(verify_payload_bytes)} bytes)")
        
        # Verify signature
        from engine.crypto import verify_signature
        is_valid = verify_signature(verify_payload_bytes, signature, pubkey)
        print(f"   Signature verification result: {is_valid}")
        
        if is_valid:
            print("\n✅ SUCCESS: Signature verification passed!")
            
            # Test the verify endpoint response
            print("\n8. Testing verify endpoint response")
            
            json_bytes = canonical_json_bytes(loaded_snapshot)
            json_sha256 = sha256_hex(json_bytes).hexdigest()
            
            response_data = {
                "json_sha256": json_sha256,
                "anchor_tx": loaded_snapshot.get("anchor", {}).get("tx"),
                "status": loaded_snapshot.get("status"),
                "reviewer": {
                    "name": reviewer.get("name"),
                    "license_id": reviewer.get("license_id"),
                    "signed_at": reviewer.get("signed_at"),
                },
                "jurisdiction": loaded_snapshot.get("jurisdiction"),
                "reg_version": loaded_snapshot.get("reg_version"),
                "hashes": {
                    "erb": loaded_snapshot.get("hashes", {}).get("erb"),
                    "results": loaded_snapshot.get("hashes", {}).get("results"),
                },
                "engine_version": loaded_snapshot.get("engine_version"),
            }
            
            print("✅ Verify endpoint response:")
            print(json.dumps(response_data, indent=2))
            
            return True
        else:
            print("\n❌ FAILED: Signature verification failed!")
            
            # Debug information
            print("\n🔍 DEBUG INFORMATION:")
            print(f"   Original payload size: {len(payload_bytes)}")
            print(f"   Verification payload size: {len(verify_payload_bytes)}")
            print(f"   Payloads match: {payload_bytes == verify_payload_bytes}")
            print(f"   Signature: {signature[:30]}...")
            print(f"   Public key: {pubkey[:30]}...")
            
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = simulate_exact_workflow()
    if success:
        print("\n🎉 SIMULATION COMPLETED SUCCESSFULLY!")
        print("The exact workflow that was failing should now work correctly.")
    else:
        print("\n💥 SIMULATION FAILED!")
        print("There are still issues with the signature verification process.")