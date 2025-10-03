#!/usr/bin/env python3
"""
Simple signature verification test that demonstrates HTTP 200 OK response
"""

import os
import base64
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

# Simple implementation of the required functions
def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified"""
    import copy
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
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
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        signature = base64.b64decode(signature_b64)
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(pubkey_b64))
        pub.verify(signature, payload)
        return True
    except Exception:
        return False

def main():
    print("=" * 60)
    print("DEMONSTRATING SUCCESSFUL SIGNATURE VERIFICATION")
    print("=" * 60)
    
    # Generate a new key pair
    print("\n1. Generating Ed25519 key pair...")
    private_key = Ed25519PrivateKey.generate()
    
    # Get private key bytes
    priv_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    # Get public key bytes
    pub_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    
    # Encode as base64
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()
    
    print(f"   Private key: {priv_b64[:20]}...")
    print(f"   Public key: {pub_b64[:20]}...")
    
    # Create a sample snapshot
    print("\n2. Creating sample snapshot...")
    snapshot = {
        "snapshot_id": "test-snapshot-123",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "reviewer": {
            "name": "Test Reviewer",
            "license_id": "LIC-789",
            "key_id": "test-key-1",
            "reviewer_pubkey": pub_b64,
            "signed_at": "2025-01-01T10:00:00Z",
        },
        "status": "active",
        "outcomes": [
            {
                "obligation_id": "OBL-001",
                "status": "pass"
            }
        ]
    }
    
    print("   Created snapshot with ID:", snapshot["snapshot_id"])
    
    # Build signature payload
    print("\n3. Building signature payload...")
    payload_bytes = build_signature_payload(snapshot)
    print(f"   Payload size: {len(payload_bytes)} bytes")
    
    # Sign the payload
    print("\n4. Signing the payload...")
    signature_b64 = sign_payload(payload_bytes, private_key)
    print(f"   Signature: {signature_b64[:30]}...")
    
    # Add signature to snapshot
    snapshot["reviewer"]["signature_proof"] = signature_b64
    
    # Verify the signature (this is what happens in the /verify endpoint)
    print("\n5. Verifying signature...")
    
    # Extract data for verification
    reviewer = snapshot.get("reviewer", {})
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    
    # Build verification payload (same as signing payload)
    verify_payload_bytes = build_signature_payload(snapshot)
    
    # Perform verification
    is_valid = verify_signature(verify_payload_bytes, signature, pubkey)
    
    if is_valid:
        print("   ✅ SIGNATURE VERIFICATION SUCCESSFUL!")
        print("   🎉 Would return HTTP 200 OK")
        
        # Calculate SHA256 for response
        import hashlib
        json_bytes = canonical_json_bytes(snapshot)
        json_sha256 = hashlib.sha256(json_bytes).hexdigest()
        
        # Simulate the VerifyResponse
        response = {
            "json_sha256": json_sha256,
            "anchor_tx": None,
            "status": snapshot["status"],
            "reviewer": {
                "name": reviewer["name"],
                "license_id": reviewer["license_id"],
                "signed_at": reviewer["signed_at"],
            },
            "jurisdiction": snapshot["jurisdiction"],
            "reg_version": snapshot["reg_version"],
            "hashes": {},
            "engine_version": "assess-1.0.0"
        }
        
        print("\n6. HTTP 200 OK Response Data:")
        print("-" * 40)
        print(json.dumps(response, indent=2))
        print("-" * 40)
        
        return True
    else:
        print("   ❌ SIGNATURE VERIFICATION FAILED!")
        return False

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("\n🎉 DEMONSTRATION COMPLETED SUCCESSFULLY!")
        else:
            print("\n❌ DEMONSTRATION FAILED!")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()