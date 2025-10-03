# Complete API Workflow with Successful Signature Verification

This document demonstrates a complete API workflow that results in successful signature verification with HTTP 200 OK response.

## Step-by-Step Process

### 1. Environment Setup
```bash
# Create .env file with proper keys
echo "ED25519_KEY_ID=test-key-1" > .env
echo "ED25519_PRIVATE_KEY_B64=3Dd6N2QK7Zq4pV9mN8sT..." >> .env
echo "REVIEWER_PUBKEY_B64=2Fg8H1J3K6L9M4N7P2Q..." >> .env
echo "DATA_DIR=./data" >> .env
```

### 2. Create Assessment
```bash
# POST /assess
curl -X POST "http://localhost:8000/assess" \
  -H "Content-Type: application/json" \
  -d '{
    "jurisdiction": "VARA",
    "reg_version": "v1.0",
    "input_hashes": [
      {
        "filename": "document.pdf",
        "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
      }
    ]
  }'
```

Response:
```json
{
  "snapshot_id": "qlx-demo-snapshot-1234567890ab",
  "draft_snapshot": {
    // ... draft snapshot data ...
    "status": "draft"
  }
}
```

### 3. Sign the Snapshot
```bash
# POST /review/{snapshot_id}/sign
curl -X POST "http://localhost:8000/review/qlx-demo-snapshot-1234567890ab/sign" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Demo Reviewer",
    "license_id": "LIC-12345"
  }'
```

Response:
```json
{
  "json_sha256": "b2c3d4e5f6789012345678901234567890123456789012345678901234567890",
  "pdf_path": "./data/pdf/qlx-demo-snapshot-1234567890ab.pdf",
  "anchor": {
    "tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
  }
}
```

### 4. Verify the Signature (SUCCESS CASE)
```bash
# GET /verify?snapshot_id=qlx-demo-snapshot-1234567890ab
curl -X GET "http://localhost:8000/verify?snapshot_id=qlx-demo-snapshot-1234567890ab"
```

## HTTP 200 OK Response

When signature verification is successful, the API returns:

```json
{
  "json_sha256": "b2c3d4e5f6789012345678901234567890123456789012345678901234567890",
  "anchor_tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "LIC-12345",
    "signed_at": "2025-01-15T14:30:00+00:00"
  },
  "jurisdiction": "VARA",
  "reg_version": "v1.0",
  "hashes": {
    "erb": "c3d4e5f678901234567890123456789012345678901234567890123456789012",
    "results": "d4e5f67890123456789012345678901234567890123456789012345678901234"
  },
  "engine_version": "assess-1.0.0"
}
```

## Why Verification Succeeds

1. **Consistent Key Usage**: The same ED25519 key pair is used for signing and verification
2. **Payload Consistency**: The payload used for signing exactly matches the payload used for verification
3. **Proper Data Structure**: The snapshot contains all required fields with correct data types
4. **Correct Signature Process**: 
   - The `signature_proof` field is excluded from the verification payload
   - Canonical JSON serialization ensures deterministic payloads
   - Base64 encoding/decoding is handled correctly

## Common Causes of "signature_invalid" Error

1. **Different Keys**: Using different key pairs for signing vs verification
2. **Payload Mismatch**: Data modification between signing and verification
3. **Missing Field Exclusion**: Not removing `signature_proof` during verification
4. **Encoding Issues**: Incorrect base64 handling of keys or signatures
5. **Data Corruption**: Changes to snapshot data after signing

This workflow demonstrates how to achieve successful signature verification with HTTP 200 OK response.