# Why Signature Verification Succeeds in the Quent System

This document explains the technical reasons why signature verification succeeds when following the proper process in the Quent compliance engine, resulting in an HTTP 200 OK response with verification data.

## Core Principles of Successful Signature Verification

### 1. Key Consistency
The same Ed25519 key pair must be used throughout the entire process:
- **Private Key**: Used for signing the snapshot payload
- **Public Key**: Used for verifying the signature

When the system loads keys from environment variables:
```python
key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
```

Both the signing process and verification process use these exact same keys, ensuring cryptographic compatibility.

### 2. Payload Consistency
The data that gets signed must be identical to the data used for verification:

**During Signing**:
```python
payload_bytes = build_signature_payload(snapshot)
signature_b64 = sign_payload(payload_bytes, private_key)
```

**During Verification**:
```python
verify_payload_bytes = build_signature_payload(snapshot)
is_valid = verify_signature(verify_payload_bytes, signature, pubkey)
```

The `build_signature_payload()` function ensures consistency by:
1. Creating a deep copy of the snapshot
2. Removing the `signature_proof` field to avoid circular dependency
3. Using canonical JSON serialization for deterministic representation

### 3. Proper Data Structure
Successful verification requires all required fields to be properly populated:

```json
{
  "snapshot_id": "qlx-demo-snapshot-123",
  "jurisdiction": "VARA",
  "reg_version": "v1.0",
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "LIC-123",
    "key_id": "demo-key-1",
    "reviewer_pubkey": "[public_key_base64]",
    "signed_at": "2025-01-15T10:00:00Z",
    "signature_proof": "[signature_base64]"
  }
}
```

### 4. Deterministic Serialization
The use of canonical JSON ensures that the same data always produces the same byte representation:

```python
def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
```

This prevents issues that could arise from different JSON serialization formats.

## The Signature Process Flow

### Step 1: Prepare Signature Payload
```python
def build_signature_payload(snapshot):
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    # CRITICAL: Remove signature_proof to avoid circular dependency
    reviewer.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer
    return canonical_json_bytes(snapshot_copy)
```

### Step 2: Sign the Payload
```python
signature_b64 = sign_payload(payload_bytes, private_key)
snapshot["reviewer"]["signature_proof"] = signature_b64
```

### Step 3: Verify the Signature
```python
# Extract data
reviewer = snapshot.get("reviewer", {})
signature = reviewer.get("signature_proof")
pubkey = reviewer.get("reviewer_pubkey")

# Build verification payload (identical to signing payload)
verify_payload_bytes = build_signature_payload(snapshot)

# Verify signature
is_valid = verify_signature(verify_payload_bytes, signature, pubkey)
```

## Common Failure Points and Why They Don't Occur in Success Cases

### 1. Different Keys Used
**Failure Cause**: Using different key pairs for signing and verification
**Success Reason**: The system loads the same keys from environment variables for both operations

### 2. Payload Modification
**Failure Cause**: Data changes between signing and verification
**Success Reason**: The snapshot is stored and retrieved without modification, and the payload preparation is deterministic

### 3. Missing Field Exclusion
**Failure Cause**: Not removing `signature_proof` during verification
**Success Reason**: The `build_signature_payload()` function consistently removes this field

### 4. Non-deterministic Serialization
**Failure Cause**: Different JSON representations of the same data
**Success Reason**: Canonical JSON ensures consistent byte representation

## Expected HTTP 200 OK Response

When signature verification succeeds, the system returns:

```json
{
  "json_sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678",
  "anchor_tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "LIC-123",
    "signed_at": "2025-01-15T10:00:00Z"
  },
  "jurisdiction": "VARA",
  "reg_version": "v1.0",
  "hashes": {
    "erb": "b2c3d4e5f6789012345678901234567890123456789012345678901234567890",
    "results": "c3d4e5f678901234567890123456789012345678901234567890123456789012"
  },
  "engine_version": "assess-1.0.0"
}
```

## Best Practices for Ensuring Success

1. **Use the Same Environment**: Ensure signing and verification happen with the same environment variables
2. **Don't Modify Snapshots**: Avoid changing snapshot data after signing
3. **Follow the Process**: Complete steps in order (upload → assess → sign → verify)
4. **Check Key Configuration**: Verify that Ed25519 keys are properly configured
5. **Use Proper Directories**: Ensure data directories are created and accessible

By following these principles and understanding the underlying mechanisms, signature verification will consistently succeed with an HTTP 200 OK response containing the verification data.