#!/usr/bin/env python3

import os
import json
import base64
from datetime import datetime, timezone
from dotenv import load_dotenv
from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
from engine.hashutil import canonical_json_bytes

# Load environment variables
load_dotenv()

def create_test_snapshot():
    """Create a test snapshot similar to what would be generated in the workflow"""
    now = datetime.now(timezone.utc)
    snapshot = {
        "snapshot_id": "qlx-test-snapshot-001",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": now.date().isoformat(),
        "input_hashes": [
            {
                "filename": "whitepaper.pdf",
                "sha256": "9552f60df00c6b5d50042a65564744db70343defb8cd66a5b4eccfd45cd2acf5"
            },
            {
                "filename": "tokenomics.xlsx", 
                "sha256": "e1f2d78319352f825a873c2dd36858722de7ea81362caaf7704fb715653770f2"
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
                "obligation_id": "VARA-009",
                "title": "Jurisdiction/entity disclosure present",
                "status": "fail",
                "notes": "phrase_found",
                "overridden_by": None,
                "evidence": [
                    {
                        "ref": "9552f60df00c6b5d50042a65564744db70343defb8cd66a5b4eccfd45cd2acf5:p1-1:#crypto-compliance-framework-in-key-middle-east",
                        "ocr": False
                    }
                ]
            }
        ],
        "flags": {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False},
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
            "erb": "test-erb-hash",
            "results": "test-results-hash"
        },
        "_bundle_meta": {
            "input_hashes": [
                {
                    "filename": "whitepaper.pdf",
                    "sha256": "9552f60df00c6b5d50042a65564744db70343defb8cd66a5b4eccfd45cd2acf5"
                }
            ],
            "encryption": {"enabled": False}
        },
        "_erb_rules": []
    }
    return snapshot

def apply_override(snapshot):
    """Apply an override to simulate the user's workflow"""
    # Find the obligation to override
    for outcome in snapshot["outcomes"]:
        if outcome["obligation_id"] == "VARA-009":
            outcome["status"] = "pass"
            outcome["overridden_by"] = {
                "name": "Demo Reviewer",
                "reason": "Manually verified"
            }
            break
    
    # Add override tracking
    if "_overrides" not in snapshot:
        snapshot["_overrides"] = []
    
    snapshot["_overrides"].append({
        "id": "test-override-001",
        "snapshot_id": snapshot["snapshot_id"],
        "obligation_id": "VARA-009",
        "from_status": "fail",
        "to_status": "pass",
        "reason": "Manually verified",
        "reviewer_name": "Demo Reviewer",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return snapshot

def sign_test_snapshot(snapshot):
    """Sign the snapshot to simulate the user's workflow"""
    # Load keys
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    
    if private_key is None:
        raise Exception("Private key not loaded")
    
    # Add reviewer info
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attestation_text = (
        "I, Demo Reviewer, licensed DEV-123, reviewed the listed materials and attest that the outcomes reflect a "
        "professional opinion as of {timestamp}. This is not a guarantee. Evidence labels point to the specific "
        "sections reviewed. I understand this snapshot may be revoked if material facts change."
    ).format(timestamp=now_iso)
    
    snapshot["reviewer"] = {
        "name": "Demo Reviewer",
        "license_id": "DEV-123",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": attestation_text,
    }
    
    # Build signature payload (this is the critical part)
    payload_bytes = build_signature_payload(snapshot)
    print(f"Signing payload size: {len(payload_bytes)} bytes")
    
    # Sign the payload
    signature_b64 = sign_payload(payload_bytes, private_key)
    snapshot["reviewer"]["signature_proof"] = signature_b64
    
    # Update status
    snapshot["status"] = "active"
    
    return snapshot

def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified - With detailed logging"""
    import copy
    
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # Remove signature_proof if it exists
    if "reviewer" in snapshot_copy and isinstance(snapshot_copy["reviewer"], dict):
        snapshot_copy["reviewer"].pop("signature_proof", None)
    
    # Remove ALL underscore-prefixed fields (runtime-only fields)
    keys_to_remove = [key for key in list(snapshot_copy.keys()) if key.startswith('_')]
    for key in keys_to_remove:
        del snapshot_copy[key]
    
    # Normalize anchor to signing-time state
    if "anchor" in snapshot_copy:
        snapshot_copy["anchor"] = {"chain": "sepolia", "tx": None}
    
    # Normalize revocation to signing-time state
    if "revocation" in snapshot_copy:
        snapshot_copy["revocation"] = {
            "status": "active",
            "revoked_by": None,
            "reason": None,
            "ts": None
        }
    
    # Ensure deterministic JSON encoding
    result = canonical_json_bytes(snapshot_copy)
    return result

def verify_test_snapshot(snapshot):
    """Verify the signed snapshot"""
    reviewer = snapshot.get("reviewer") or {}
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    
    if not signature or not pubkey:
        raise Exception("Signature missing")
    
    # Build verification payload (must be identical to signing payload)
    payload_bytes = build_signature_payload(snapshot)
    print(f"Verification payload size: {len(payload_bytes)} bytes")
    
    # Verify signature
    is_valid = verify_signature(payload_bytes, signature, pubkey)
    return is_valid

def main():
    print("=== DEBUG SIGNATURE ISSUE ===")
    
    # Create test snapshot
    print("1. Creating test snapshot...")
    snapshot = create_test_snapshot()
    
    # Apply override
    print("2. Applying override...")
    snapshot = apply_override(snapshot)
    
    # Sign snapshot
    print("3. Signing snapshot...")
    try:
        snapshot = sign_test_snapshot(snapshot)
        print("   Signing successful")
    except Exception as e:
        print(f"   Signing failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Verify snapshot
    print("4. Verifying snapshot...")
    try:
        is_valid = verify_test_snapshot(snapshot)
        print(f"   Verification result: {is_valid}")
        
        if not is_valid:
            print("   ERROR: Signature verification failed!")
            
            # Let's debug what's happening
            print("\n=== DEBUG INFO ===")
            reviewer = snapshot.get("reviewer") or {}
            signature = reviewer.get("signature_proof")
            pubkey = reviewer.get("reviewer_pubkey")
            
            print(f"Signature present: {signature is not None}")
            print(f"Public key present: {pubkey is not None}")
            
            if signature:
                print(f"Signature length: {len(signature)}")
                try:
                    sig_bytes = base64.b64decode(signature)
                    print(f"Signature bytes length: {len(sig_bytes)}")
                except Exception as e:
                    print(f"Signature decode error: {e}")
            
            # Compare payloads
            payload_bytes = build_signature_payload(snapshot)
            print(f"Payload size: {len(payload_bytes)} bytes")
            print(f"Payload hash: {hash(payload_bytes)}")
            
            # Show payload
            payload_str = payload_bytes.decode('utf-8')
            print(f"Payload preview: {payload_str[:200]}...")
            
    except Exception as e:
        print(f"   Verification failed with exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()