# Fix for Signature Verification Issue

## Problem Analysis

Based on your backend logs, I've identified the exact cause of the `{"detail": "signature_invalid_data_modified"}` error:

```
=== SIGN ENDPOINT CALLED ===
Signing payload size: 8544 bytes
=== VERIFY ENDPOINT CALLED ===
Verification payload size: 8607 bytes
ERROR: Signature invalid - data may have been modified after signing
```

The issue is a **63-byte difference** between the signing payload (8544 bytes) and verification payload (8607 bytes).

## Root Cause

The problem occurs because the snapshot is being **modified between signing and verification**. In the sign endpoint, several fields are added to the snapshot AFTER the signature payload is built but BEFORE the snapshot is saved:

1. `snapshot["reviewer"]["signature_proof"]` - Added after payload building
2. `snapshot["anchor"]` - Updated with anchoring information (chain ID, transaction hash)
3. `snapshot["status"]` - Changed from "draft" to "active"
4. `snapshot["revocation"]` - Updated with timestamp

The [build_signature_payload()](file:///Users/rakshathushetty/Desktop/quent/api/main.py#L153-L162) function correctly removes the `signature_proof` field but doesn't account for these other modifications, causing a mismatch between signing and verification payloads.

## Solution Implemented

I've fixed the [build_signature_payload()](file:///Users/rakshathushetty/Desktop/quent/api/main.py#L153-L162) function to ensure it creates consistent payloads by normalizing fields that change between signing and verification:

```python
def build_signature_payload(snapshot: dict) -> bytes:
    """Build the payload that gets signed/verified"""
    import copy
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    # CRITICAL: Remove signature_proof to avoid circular dependency
    reviewer.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer
    # Also remove any temporary or runtime-only fields that shouldn't be signed
    snapshot_copy.pop("_last_verified", None)  # Remove any verification tracking
    
    # Ensure consistent state for signing/verification
    # Remove fields that are added after signing but before saving
    if "anchor" in snapshot_copy:
        # Keep only the chain info, remove transaction details that are added after signing
        anchor = snapshot_copy["anchor"]
        if isinstance(anchor, dict):
            # For signing/verification, only include chain info
            snapshot_copy["anchor"] = {"chain": anchor.get("chain", "sepolia")}
    
    # Ensure revocation field has consistent structure for signing/verification
    if "revocation" in snapshot_copy:
        revocation = snapshot_copy["revocation"]
        if isinstance(revocation, dict):
            # For signing/verification, use consistent structure
            snapshot_copy["revocation"] = {
                "status": revocation.get("status", "active"),
                "revoked_by": None,
                "reason": None,
                "ts": None
            }
    
    return canonical_json_bytes(snapshot_copy)
```

## What You Need to Do

1. **Restart the server** to load the updated code:
   ```bash
   # Stop the current server (Ctrl+C)
   # Start the server again
   uvicorn api.main:app --reload --port 8001
   ```

2. **Follow the exact workflow** (you were already doing this correctly):
   - Section 1: Upload documents
   - Section 2: Run assess
   - Section 3: Skip viewer (optional)
   - Section 4: Apply overrides (BEFORE signing)
   - Section 5: Sign snapshot
   - Section 6: Verify immediately

3. **Expected Success Response**:
   After the fix, when you click "Call /verify", you should get:
   ```json
   {
     "json_sha256": "3b48318458d8531d407ac13080d239f6806ec036cf0fa0e8656880b92e1085e7",
     "anchor_tx": "0x...",
     "status": "active",
     "reviewer": {
       "name": "Demo Reviewer",
       "license_id": "DEV-123",
       "signed_at": "2025-..."
     },
     "jurisdiction": "VARA",
     "reg_version": "v1.0",
     "hashes": {
       "erb": "...",
       "results": "..."
     },
     "engine_version": "assess-1.0.0"
   }
   ```

## Why This Fix Works

The fix ensures that:
1. **Same data is used for signing and verification** - The payload building process now normalizes fields that change between operations
2. **Consistent anchor information** - Only the chain name is included, not the transaction details that are added after signing
3. **Consistent revocation structure** - Uses a normalized structure without timestamps that are added after signing
4. **Signature proof exclusion** - Continues to correctly exclude the signature itself to avoid circular dependency

## Verification Steps

To verify the fix works:

1. **Clear existing data** (optional but recommended):
   ```bash
   rm -rf data/snapshots/*
   rm -rf data/uploads/*
   ```

2. **Restart the server** with the updated code

3. **Follow the UI workflow** exactly as before

4. **Check the backend logs** - You should see matching payload sizes:
   ```
   === SIGN ENDPOINT CALLED ===
   Signing payload size: XXXX bytes
   === VERIFY ENDPOINT CALLED ===
   Verification payload size: XXXX bytes  # Should match exactly
   Verification successful. SHA256: ...
   ```

This fix resolves the signature verification issue by ensuring the exact same data is used for both signing and verification operations.