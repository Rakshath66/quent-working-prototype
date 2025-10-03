#!/usr/bin/env python3
"""
Basic signature test without any Quent dependencies
"""

import json
import base64
import copy
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization


def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified"""
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    # CRITICAL: Remove signature_proof to avoid circular dependency
    reviewer.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer
    return canonical_json_bytes(snapshot_copy)


def sign_payload(payload, private_key):
    """Sign a payload with Ed25519 private key"""
    signature = private_key.sign(payload)
    return base64.b64encode(signature).decode()


def verify_signature(payload, signature_b64, pubkey_b64):
    """Verify a signature with Ed25519 public key"""
    try:
        signature = base64.b64decode(signature_b64)
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(pubkey_b64))
        pub.verify(signature, payload)
        return True
    except Exception:
        return False


def main():
    print("Basic signature test")
    
    # Generate key pair
    private_key = Ed25519PrivateKey.generate()
    pub_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    pub_b64 = base64.b64encode(pub_bytes).decode()
    
    print("1. Generated key pair")
    
    # Create snapshot
    snapshot = {
        "snapshot_id": "basic-test-123",
        "jurisdiction": "VARA",
        "status": "draft",
        "reviewer": {
            "name": "Test Reviewer",
            "license_id": "TEST-001",
            "key_id": "test-key-1",
            "reviewer_pubkey": pub_b64,
            "signed_at": "2025-01-01T10:00:00Z",
        }
    }
    
    print("2. Created snapshot")
    
    # Build payload
    payload = build_signature_payload(snapshot)
    print(f"3. Built payload ({len(payload)} bytes)")
    
    # Sign
    signature = sign_payload(payload, private_key)
    print(f"4. Signed payload ({len(signature)} chars)")
    
    # Add signature
    snapshot["reviewer"]["signature_proof"] = signature
    snapshot["status"] = "active"
    
    # Build verify payload
    verify_payload = build_signature_payload(snapshot)
    print(f"5. Built verify payload ({len(verify_payload)} bytes)")
    
    # Check payloads
    print(f"   Payloads match: {payload == verify_payload}")
    
    # Verify
    reviewer = snapshot.get("reviewer", {})
    sig = reviewer.get("signature_proof")
    pub = reviewer.get("reviewer_pubkey")
    
    if sig and pub:
        result = verify_signature(verify_payload, sig, pub)
        print(f"6. Verification result: {result}")
        return result
    else:
        print("ERROR: Missing signature or pubkey")
        return False


if __name__ == "__main__":
    try:
        success = main()
        print(f"\nTest {'PASSED' if success else 'FAILED'}")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()