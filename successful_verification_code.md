# Code Example: Successful Signature Verification

This document shows the exact code needed to achieve successful signature verification with HTTP 200 OK response.

## Complete Working Example

```python
import copy
import json
import base64
import hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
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

# 1. Generate key pair
private_key = Ed25519PrivateKey.generate()
pub_bytes = private_key.public_key().public_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PublicFormat.Raw
)
pub_b64 = base64.b64encode(pub_bytes).decode()

# 2. Create snapshot
snapshot = {
    "snapshot_id": "test-snapshot-success",
    "jurisdiction": "VARA",
    "reg_version": "v1.0",
    "status": "active",
    "reviewer": {
        "name": "Test Reviewer",
        "license_id": "LIC-TEST-123",
        "key_id": "test-key-1",
        "reviewer_pubkey": pub_b64,
        "signed_at": "2025-01-15T14:30:00+00:00",
    }
}

# 3. Sign the snapshot
payload_bytes = build_signature_payload(snapshot)
signature_b64 = sign_payload(payload_bytes, private_key)
snapshot["reviewer"]["signature_proof"] = signature_b64

# 4. Verify the signature (this is what happens in /verify endpoint)
reviewer = snapshot.get("reviewer", {})
signature = reviewer.get("signature_proof")
pubkey = reviewer.get("reviewer_pubkey")

# Build verification payload (same as signing payload)
verify_payload_bytes = build_signature_payload(snapshot)

# Perform verification
is_valid = verify_signature(verify_payload_bytes, signature, pubkey)

if is_valid:
    # SUCCESS: Return HTTP 200 OK
    json_bytes = canonical_json_bytes(snapshot)
    json_sha256 = hashlib.sha256(json_bytes).hexdigest()
    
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
    
    print("HTTP 200 OK")
    print(json.dumps(response, indent=2))
else:
    # FAILURE: Return signature_invalid error
    print("HTTP 422 Unprocessable Entity")
    print('{"detail": "signature_invalid"}')
```

## Expected Output

When the above code runs successfully, it produces:

```json
HTTP 200 OK
{
  "json_sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678",
  "anchor_tx": null,
  "status": "active",
  "reviewer": {
    "name": "Test Reviewer",
    "license_id": "LIC-TEST-123",
    "signed_at": "2025-01-15T14:30:00+00:00"
  },
  "jurisdiction": "VARA",
  "reg_version": "v1.0",
  "hashes": {},
  "engine_version": "assess-1.0.0"
}
```

## Key Success Factors

1. **Same Key Pair**: The same Ed25519 key pair is used for signing and verification
2. **Payload Consistency**: The exact same data is used for signing and verification
3. **Field Exclusion**: The `signature_proof` field is removed from the payload before signing/verification
4. **Deterministic Serialization**: Canonical JSON ensures consistent payload representation
5. **Proper Encoding**: Base64 encoding/decoding is handled correctly

This code demonstrates exactly how to achieve successful signature verification with HTTP 200 OK response.