#!/usr/bin/env python3

import os
import sys
import json
import tempfile
import base64
from pathlib import Path
from datetime import datetime, timezone

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import required modules
from api.main import (
    build_signature_payload, 
    canonical_json_bytes,
    compute_pack_fingerprint,
    save_snapshot,
    load_snapshot
)
from engine.crypto import (
    sign_payload, 
    verify_signature, 
    load_ed25519_keys_from_env,
    Ed25519PrivateKey,
    Ed25519PublicKey
)
from engine.hashutil import sha256_hex

def step1_create_initial_snapshot():
    """Step 1: Create initial draft snapshot"""
    print("=== Step 1: Creating Initial Draft Snapshot ===")
    
    # Create input hashes
    input_hashes = [
        {"filename": "whitepaper.pdf", "sha256": "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2"},
        {"filename": "tokenomics.xlsx", "sha256": "b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3"},
        {"filename": "aml_kyc_policy.docx", "sha256": "c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4"}
    ]
    
    # Create snapshot
    snapshot = {
        "snapshot_id": "qlx-test1234567890ab",
        "jurisdiction": "VARA",
        "reg_version": "1.0",
        "as_of": "2025-09-27",
        "input_hashes": input_hashes,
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
            },
            {
                "obligation_id": "VARA-003",
                "status": "abstain",
                "title": "AML/KYC policy meets standards"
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
            "input_hashes": input_hashes,
            "encryption": {"enabled": False}
        },
        "_erb_rules": [
            {"id": "VARA-001", "title": "Founders have relevant experience"},
            {"id": "VARA-002", "title": "Tokenomics comply with VARA regulations"},
            {"id": "VARA-003", "title": "AML/KYC policy meets standards"}
        ]
    }
    
    print(f"Created snapshot with ID: {snapshot['snapshot_id']}")
    print(f"Status: {snapshot['status']}")
    print(f"Outcomes: {len(snapshot['outcomes'])}")
    return snapshot

def step2_add_reviewer_info(snapshot):
    """Step 2: Add reviewer information (happens during sign)"""
    print("\n=== Step 2: Adding Reviewer Information ===")
    
    # Load keys
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    if private_key is None:
        raise Exception("Private key not available")
    
    # Set up reviewer information
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    
    snapshot["reviewer"] = {
        "name": "Demo Reviewer",
        "license_id": "LIC-12345",
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": f"I, Demo Reviewer, licensed LIC-12345, reviewed the listed materials and attest that the outcomes reflect a professional opinion as of {now_iso}. This is not a guarantee. Evidence labels point to the specific sections reviewed. I understand this snapshot may be revoked if material facts change."
    }
    
    print(f"Added reviewer: {snapshot['reviewer']['name']}")
    print(f"License ID: {snapshot['reviewer']['license_id']}")
    print(f"Signed at: {snapshot['reviewer']['signed_at']}")
    return snapshot, private_key, pubkey_b64

def step3_build_signature_payload(snapshot):
    """Step 3: Build signature payload (before signing)"""
    print("\n=== Step 3: Building Signature Payload ===")
    
    # This is what gets signed
    payload_bytes = build_signature_payload(snapshot)
    
    print(f"Payload size: {len(payload_bytes)} bytes")
    print(f"Payload hash: {sha256_hex(payload_bytes).hexdigest()[:16]}...")
    
    # Show what the reviewer object looks like before signing
    reviewer = snapshot.get("reviewer", {})
    print(f"Reviewer keys before signing: {list(reviewer.keys())}")
    
    return payload_bytes

def step4_sign_payload(payload_bytes, private_key):
    """Step 4: Sign the payload"""
    print("\n=== Step 4: Signing Payload ===")
    
    signature_b64 = sign_payload(payload_bytes, private_key)
    
    print(f"Signature generated: {signature_b64[:20]}...")
    print(f"Signature length: {len(signature_b64)} characters")
    
    # Verify we can decode it
    try:
        signature_bytes = base64.b64decode(signature_b64)
        print(f"Signature bytes: {len(signature_bytes)} bytes")
    except Exception as e:
        print(f"Error decoding signature: {e}")
    
    return signature_b64

def step5_add_signature_to_snapshot(snapshot, signature_b64):
    """Step 5: Add signature to snapshot and save"""
    print("\n=== Step 5: Adding Signature to Snapshot ===")
    
    # Add signature to snapshot
    snapshot["reviewer"]["signature_proof"] = signature_b64
    snapshot["status"] = "active"
    
    print(f"Added signature to reviewer")
    print(f"Updated status to: {snapshot['status']}")
    
    # Save snapshot to disk (simulate what the API does)
    print("Saving snapshot to disk...")
    save_snapshot(snapshot)
    print(f"Snapshot saved to: data/snapshots/{snapshot['snapshot_id']}.json")
    
    return snapshot

def step6_verify_signature(snapshot_id, pubkey_b64):
    """Step 6: Verify the signature"""
    print("\n=== Step 6: Verifying Signature ===")
    
    # Load snapshot from disk (simulate what verify endpoint does)
    print("Loading snapshot from disk...")
    snapshot = load_snapshot(snapshot_id)
    
    # Extract signature and public key
    reviewer = snapshot.get("reviewer") or {}
    signature_b64 = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    
    if not signature_b64 or not pubkey:
        print("ERROR: Missing signature or public key")
        return False
    
    print(f"Loaded signature: {signature_b64[:20]}...")
    print(f"Loaded public key: {pubkey[:20]}...")
    
    # Build payload for verification (this should match what was signed)
    print("Building verification payload...")
    payload_bytes = build_signature_payload(snapshot)
    
    print(f"Verification payload size: {len(payload_bytes)} bytes")
    print(f"Verification payload hash: {sha256_hex(payload_bytes).hexdigest()[:16]}...")
    
    # Show what the reviewer object looks like during verification
    reviewer = snapshot.get("reviewer", {})
    print(f"Reviewer keys during verification: {list(reviewer.keys())}")
    
    # Verify signature
    print("Verifying signature...")
    is_valid = verify_signature(payload_bytes, signature_b64, pubkey_b64)
    
    print(f"Signature valid: {is_valid}")
    
    if not is_valid:
        print("ERROR: Signature verification failed!")
        # Additional debugging
        print("\nDebugging information:")
        try:
            signature_bytes = base64.b64decode(signature_b64)
            print(f"Signature bytes: {len(signature_bytes)} bytes")
        except Exception as e:
            print(f"Error decoding signature: {e}")
            
        try:
            pubkey_bytes = base64.b64decode(pubkey_b64)
            print(f"Public key bytes: {len(pubkey_bytes)} bytes")
        except Exception as e:
            print(f"Error decoding public key: {e}")
        
        # Try to manually verify with cryptography library
        try:
            signature_bytes = base64.b64decode(signature_b64)
            pubkey_bytes = base64.b64decode(pubkey_b64)
            public_key = Ed25519PublicKey.from_public_bytes(pubkey_bytes)
            public_key.verify(signature_bytes, payload_bytes)
            print("Manual verification successful!")
        except Exception as e:
            print(f"Manual verification failed: {e}")
    
    return is_valid

def main():
    print("Starting step-by-step signature test...")
    print("=" * 50)
    
    try:
        # Step 1: Create initial snapshot
        snapshot = step1_create_initial_snapshot()
        
        # Step 2: Add reviewer info
        snapshot, private_key, pubkey_b64 = step2_add_reviewer_info(snapshot)
        
        # Step 3: Build signature payload
        payload_bytes = step3_build_signature_payload(snapshot)
        
        # Step 4: Sign payload
        signature_b64 = step4_sign_payload(payload_bytes, private_key)
        
        # Step 5: Add signature to snapshot and save
        snapshot = step5_add_signature_to_snapshot(snapshot, signature_b64)
        
        # Step 6: Verify signature
        is_valid = step6_verify_signature(snapshot["snapshot_id"], pubkey_b64)
        
        print("\n" + "=" * 50)
        print("FINAL RESULT:")
        if is_valid:
            print("✓ All steps completed successfully! Signature is valid.")
        else:
            print("✗ Signature verification failed!")
            print("This indicates a mismatch between what was signed and what is being verified.")
        
        return is_valid
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)