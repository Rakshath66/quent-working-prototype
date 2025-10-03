#!/usr/bin/env python3
"""
Direct debug script to test signature verification issue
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


def create_test_snapshot():
    """Create a test snapshot"""
    return {
        "snapshot_id": "debug-test-snapshot-123",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {
                "filename": "test.pdf",
                "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
            }
        ],
        "outcomes": [
            {
                "obligation_id": "VARA-001",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "test.pdf:10-20",
                        "ocr": True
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
            "erb": "test-erb-hash-value",
            "results": "test-results-hash-value"
        }
    }


def debug_signature_process():
    """Debug the complete signature process"""
    print("=" * 60)
    print("DEBUGGING SIGNATURE VERIFICATION ISSUE")
    print("=" * 60)
    
    # Create directories
    Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
    
    # Step 1: Create test snapshot
    print("\n1. Creating test snapshot...")
    snapshot = create_test_snapshot()
    print(f"   Created snapshot with ID: {snapshot['snapshot_id']}")
    
    # Step 2: Load keys
    print("\n2. Loading Ed25519 keys...")
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        print("❌ ERROR: Private key not available")
        return False
    print(f"   Loaded key ID: {key_id}")
    print(f"   Public key: {pubkey_b64[:30]}...")
    
    # Step 3: Add reviewer info (simulating what happens in sign endpoint)
    print("\n3. Adding reviewer information...")
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    snapshot["reviewer"] = {
        "name": "Debug Reviewer",
        "license_id": "DEBUG-LIC-123",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": f"I, Debug Reviewer, licensed DEBUG-LIC-123, reviewed the listed materials..."
    }
    print("   Added reviewer information")
    
    # Step 4: Build signature payload (what gets signed)
    print("\n4. Building signature payload...")
    signing_payload = build_signature_payload(snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    print(f"   Signing payload hash: {sha256_hex(signing_payload).hexdigest()[:16]}...")
    
    # Step 5: Sign the payload
    print("\n5. Signing payload...")
    signature_b64 = sign_payload(signing_payload, private_key)
    print(f"   Generated signature: {signature_b64[:30]}...")
    print(f"   Signature length: {len(signature_b64)} characters")
    
    # Step 6: Add signature to snapshot (as done in sign endpoint)
    print("\n6. Adding signature to snapshot...")
    snapshot["reviewer"]["signature_proof"] = signature_b64
    snapshot["status"] = "active"
    print("   Added signature and set status to active")
    
    # Step 7: Save snapshot to disk (as done in sign endpoint)
    print("\n7. Saving signed snapshot to disk...")
    snapshot_file = Path("./data/snapshots") / f"{snapshot['snapshot_id']}.json"
    with open(snapshot_file, 'w') as f:
        json.dump(snapshot, f, indent=2)
    print(f"   Saved snapshot to {snapshot_file}")
    
    # Step 8: Simulate the verification process (what happens in /verify endpoint)
    print("\n8. Simulating verification process...")
    
    # Load snapshot from disk (as done in verify endpoint)
    print("   Loading snapshot from disk...")
    with open(snapshot_file, 'r') as f:
        loaded_snapshot = json.load(f)
    print(f"   Loaded snapshot status: {loaded_snapshot['status']}")
    
    # Extract verification data (as done in verify endpoint)
    print("   Extracting verification data...")
    reviewer = loaded_snapshot.get("reviewer", {})
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    
    if not signature or not pubkey:
        print("❌ ERROR: Missing signature or public key")
        return False
    
    print(f"   Signature length: {len(signature)} characters")
    print(f"   Public key length: {len(pubkey)} characters")
    
    # Build verification payload (as done in verify endpoint)
    print("   Building verification payload...")
    verify_payload = build_signature_payload(loaded_snapshot)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    print(f"   Verification payload hash: {sha256_hex(verify_payload).hexdigest()[:16]}...")
    
    # Compare payloads
    print("   Comparing payloads...")
    payloads_match = signing_payload == verify_payload
    print(f"   Payloads match: {payloads_match}")
    
    if not payloads_match:
        print("❌ ERROR: Signing and verification payloads don't match!")
        print(f"   Signing payload (first 100 bytes): {signing_payload[:100]}")
        print(f"   Verify payload (first 100 bytes): {verify_payload[:100]}")
        return False
    
    # Verify signature (as done in verify endpoint)
    print("\n9. Verifying signature...")
    try:
        is_valid = verify_signature(verify_payload, signature, pubkey)
        print(f"   Signature verification result: {is_valid}")
        
        if is_valid:
            print("\n✅ SUCCESS: Signature verification passed!")
            print("   This indicates the signature process is working correctly.")
            
            # Test the response creation (as done in verify endpoint)
            print("\n10. Testing response creation...")
            json_bytes = canonical_json_bytes(loaded_snapshot)
            json_sha256 = sha256_hex(json_bytes).hexdigest()
            
            response = {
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
            
            print("   Response created successfully:")
            print(f"   - json_sha256: {response['json_sha256']}")
            print(f"   - status: {response['status']}")
            print(f"   - reviewer name: {response['reviewer']['name']}")
            
            return True
        else:
            print("\n❌ FAILURE: Signature verification failed!")
            print("   This indicates there's an issue with the signature process.")
            
            # Additional debugging
            print("\n   Additional debugging info:")
            try:
                signature_bytes = base64.b64decode(signature)
                print(f"   Signature bytes: {len(signature_bytes)} bytes")
            except Exception as e:
                print(f"   Error decoding signature: {e}")
                
            try:
                pubkey_bytes = base64.b64decode(pubkey)
                print(f"   Public key bytes: {len(pubkey_bytes)} bytes")
            except Exception as e:
                print(f"   Error decoding public key: {e}")
            
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR during signature verification: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main function to run the debug test"""
    print("Starting signature verification debug test...")
    
    try:
        success = debug_signature_process()
        
        print("\n" + "=" * 60)
        if success:
            print("✅ DEBUG TEST COMPLETED SUCCESSFULLY")
            print("The signature process is working correctly.")
            print("If you're still getting 'signature_invalid' from the API,")
            print("the issue might be with how the API is being called or")
            print("with the specific snapshot data being used.")
        else:
            print("❌ DEBUG TEST FAILED")
            print("There's an issue with the signature process that needs to be addressed.")
        print("=" * 60)
        
        return success
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)