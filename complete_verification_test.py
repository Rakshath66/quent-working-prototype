#!/usr/bin/env python3
"""
Complete test case simulating successful signature verification
"""

import os
import sys
import json
import base64
from pathlib import Path
from datetime import datetime, timezone

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def create_and_test_successful_verification():
    """Create a complete test case with successful verification"""
    print("=== COMPLETE SIGNATURE VERIFICATION TEST ===")
    print("Simulating successful HTTP 200 OK with verification data")
    print()
    
    try:
        # Import required modules
        from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
        from api.main import build_signature_payload, canonical_json_bytes, save_snapshot, load_snapshot
        from engine.hashutil import sha256_hex
        
        # Load keys
        print("1. Loading Ed25519 keys...")
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        if private_key is None:
            print("ERROR: Private key not available")
            return False
            
        print(f"   ✓ Keys loaded successfully")
        print(f"   Key ID: {key_id}")
        
        # Create a realistic snapshot (similar to what the system would create)
        print("\n2. Creating realistic snapshot...")
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        
        snapshot = {
            "snapshot_id": "qlx-a4b74a000148890d",
            "jurisdiction": "VARA",
            "reg_version": "1.0",
            "as_of": "2025-09-27",
            "input_hashes": [
                {"filename": "whitepaper.pdf", "sha256": "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2"},
                {"filename": "tokenomics.xlsx", "sha256": "b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3"}
            ],
            "outcomes": [
                {
                    "obligation_id": "VARA-001",
                    "status": "pass",
                    "title": "Founders have relevant experience",
                    "evidence": [
                        {"ref": "whitepaper.pdf:1:10", "ocr": True},
                        {"ref": "whitepaper.pdf:5:25", "ocr": False}
                    ]
                },
                {
                    "obligation_id": "VARA-002",
                    "status": "fail",
                    "title": "Tokenomics comply with VARA regulations",
                    "evidence": [
                        {"ref": "tokenomics.xlsx:1:5", "ocr": False}
                    ]
                }
            ],
            "flags": {"stablecoin": False, "custody": True, "shariah": False, "sanctions": True},
            "reviewer": None,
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
            "anchor": {"chain": "sepolia", "tx": None},
            "status": "draft",
            "hashes": {
                "erb": "erb-test-hash-1234567890abcdef",
                "results": "results-test-hash-1234567890abcdef"
            },
            "_bundle_meta": {
                "input_hashes": [
                    {"filename": "whitepaper.pdf", "sha256": "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2"},
                    {"filename": "tokenomics.xlsx", "sha256": "b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3"}
                ],
                "encryption": {"enabled": False}
            },
            "_erb_rules": [
                {"id": "VARA-001", "title": "Founders have relevant experience"},
                {"id": "VARA-002", "title": "Tokenomics comply with VARA regulations"}
            ]
        }
        
        print("   ✓ Realistic snapshot created")
        print(f"   Snapshot ID: {snapshot['snapshot_id']}")
        print(f"   Status: {snapshot['status']}")
        print(f"   Outcomes: {len(snapshot['outcomes'])}")
        
        # Simulate the signing process (what happens in /review/{snapshot_id}/sign endpoint)
        print("\n3. Simulating signing process...")
        
        # Add reviewer information (as done in sign endpoint)
        snapshot["reviewer"] = {
            "name": "Demo Reviewer",
            "license_id": "LIC-12345",
            "key_id": key_id,
            "reviewer_pubkey": pubkey_b64,
            "signed_at": now_iso,
            "attestation_text": f"I, Demo Reviewer, licensed LIC-12345, reviewed the listed materials and attest that the outcomes reflect a professional opinion as of {now_iso}. This is not a guarantee. Evidence labels point to the specific sections reviewed. I understand this snapshot may be revoked if material facts change."
        }
        
        print("   ✓ Reviewer information added")
        
        # Build signature payload (what gets signed)
        print("\n4. Building signature payload...")
        signing_payload = build_signature_payload(snapshot)
        signing_hash = sha256_hex(signing_payload).hexdigest()
        print(f"   ✓ Signing payload built")
        print(f"   Payload hash: {signing_hash[:16]}...")
        print(f"   Payload size: {len(signing_payload)} bytes")
        
        # Sign the payload
        print("\n5. Signing payload...")
        signature_b64 = sign_payload(signing_payload, private_key)
        print(f"   ✓ Payload signed successfully")
        print(f"   Signature length: {len(signature_b64)} characters")
        
        # Add signature to snapshot (as done in sign endpoint)
        snapshot["reviewer"]["signature_proof"] = signature_b64
        snapshot["status"] = "active"
        
        print("   ✓ Signature added to snapshot")
        print(f"   Updated status: {snapshot['status']}")
        
        # Save snapshot to disk (as done in sign endpoint)
        print("\n6. Saving signed snapshot to disk...")
        save_snapshot(snapshot)
        print(f"   ✓ Snapshot saved to data/snapshots/{snapshot['snapshot_id']}.json")
        
        # Simulate the verification process (what happens in /verify endpoint)
        print("\n7. Simulating verification process...")
        
        # Load snapshot from disk (as done in verify endpoint)
        print("   Loading snapshot from disk...")
        loaded_snapshot = load_snapshot(snapshot["snapshot_id"])
        print("   ✓ Snapshot loaded successfully")
        
        # Extract signature and public key (as done in verify endpoint)
        reviewer = loaded_snapshot.get("reviewer") or {}
        signature = reviewer.get("signature_proof")
        pubkey = reviewer.get("reviewer_pubkey")
        
        if not signature or not pubkey:
            print("   ERROR: Missing signature or public key")
            return False
            
        print(f"   ✓ Extracted signature ({len(signature)} chars)")
        print(f"   ✓ Extracted public key ({len(pubkey)} chars)")
        
        # Build verification payload (what gets verified)
        print("\n8. Building verification payload...")
        verification_payload = build_signature_payload(loaded_snapshot)
        verification_hash = sha256_hex(verification_payload).hexdigest()
        print(f"   ✓ Verification payload built")
        print(f"   Payload hash: {verification_hash[:16]}...")
        print(f"   Payload size: {len(verification_payload)} bytes")
        
        # Compare payloads
        print("\n9. Comparing signing and verification payloads...")
        payloads_match = signing_payload == verification_payload
        print(f"   ✓ Payloads match: {payloads_match}")
        
        if not payloads_match:
            print("   ERROR: Payloads don't match!")
            print(f"   Signing hash:    {signing_hash[:16]}...")
            print(f"   Verification hash: {verification_hash[:16]}...")
            return False
        
        # Verify signature (as done in verify endpoint)
        print("\n10. Verifying signature...")
        is_valid = verify_signature(verification_payload, signature, pubkey)
        print(f"    ✓ Signature verification: {is_valid}")
        
        if not is_valid:
            print("    ERROR: Signature verification failed!")
            return False
        
        # Simulate successful HTTP 200 OK response (what the /verify endpoint returns)
        print("\n11. Generating verification response (HTTP 200 OK)...")
        
        # This is what gets returned by the /verify endpoint
        json_bytes = canonical_json_bytes(loaded_snapshot)
        json_sha256 = sha256_hex(json_bytes).hexdigest()
        
        verification_response = {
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
        
        print("    ✓ Verification response generated (HTTP 200 OK)")
        print("    Response data:")
        print(f"      json_sha256: {verification_response['json_sha256'][:16]}...")
        print(f"      status: {verification_response['status']}")
        print(f"      reviewer: {verification_response['reviewer']['name']}")
        print(f"      jurisdiction: {verification_response['jurisdiction']}")
        print(f"      reg_version: {verification_response['reg_version']}")
        
        print("\n" + "=" * 60)
        print("SUCCESS: COMPLETE SIGNATURE VERIFICATION TEST PASSED")
        print("=" * 60)
        print("✓ Snapshot created successfully")
        print("✓ Signature generated successfully") 
        print("✓ Snapshot saved to disk")
        print("✓ Snapshot loaded from disk")
        print("✓ Signing and verification payloads match")
        print("✓ Signature verification successful")
        print("✓ HTTP 200 OK response generated with verification data")
        print()
        print("This demonstrates that the signature system works correctly")
        print("when the same data is used for signing and verification.")
        print()
        print("If you're getting 'signature_invalid' in the actual API,")
        print("it means the snapshot is being modified between signing")
        print("and verification, or different keys are being used.")
        
        return True
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_and_test_successful_verification()
    sys.exit(0 if success else 1)