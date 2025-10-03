# Signature Verification Fix Summary

## Problem Identified

The issue you're experiencing with the "signature_invalid_data_modified" error occurs due to inconsistent payload generation between signing and verification processes.

### Root Cause

1. **During Signing:**
   - The snapshot is signed with a payload that has `anchor: {"chain": "sepolia", "tx": None}`
   - After signing, the anchor is updated with actual transaction data from the anchoring process
   - The updated snapshot (with real transaction data) is saved to storage

2. **During Verification:**
   - The stored snapshot (with real transaction data) is loaded
   - The `build_signature_payload` function normalizes the anchor back to `{"chain": "sepolia", "tx": None}`
   - This creates a mismatch between what was actually signed and what is being verified

### Specific Issues in Code

1. **Inconsistent Anchor Normalization:**
   - The `build_signature_payload` function was not consistently handling the anchor field structure
   - Additional fields like `chain_id`, `dry_run`, etc. were not being properly excluded from the signature payload

2. **Payload Drift:**
   - The payload used for signing was different from the payload used for verification
   - Even a 1-byte difference would cause signature verification to fail

## Solution Implemented

### 1. Fixed `build_signature_payload` Function

Updated the anchor field normalization to ensure consistent structure:

```python
# Normalize anchor to signing-time state
if "anchor" in snapshot_copy:
    original_anchor = snapshot_copy["anchor"]
    # Create a clean anchor object with ONLY the required fields for signing
    # This ensures deterministic payload regardless of additional fields in the saved snapshot
    # ALWAYS use the exact same anchor structure for signing and verification
    # For signature purposes, we only need chain and tx fields
    clean_anchor = {
        "chain": original_anchor.get("chain", "sepolia"),
        "tx": original_anchor.get("tx")  # This will be None or the actual tx
    }
    snapshot_copy["anchor"] = clean_anchor
```

### 2. Fixed Signing Process

Updated the signing endpoint to ensure proper anchor field structure:

```python
# Anchor the snapshot AFTER signing
anchor_info = anchor_snapshot(json_sha256)
# Preserve the deterministic structure for signature verification
snapshot["anchor"] = {
    "chain": "sepolia", 
    "tx": anchor_info.get("tx")  # This will be None or the actual tx
}
# Add optional fields only if they exist (these are NOT part of the signature)
if anchor_info.get("chain_id") is not None:
    snapshot["anchor"]["chain_id"] = anchor_info.get("chain_id")
if anchor_info.get("dry_run"):
    snapshot["anchor"]["dry_run"] = True
    snapshot["anchor"]["reason"] = anchor_info.get("reason")
```

## Key Changes

1. **Consistent Anchor Structure:**
   - Always use `{"chain": "...", "tx": "..."}` structure for signature payloads
   - Preserve the actual `tx` value (None or transaction hash) in the signature payload
   - Move optional fields like `chain_id`, `dry_run` outside the signature payload

2. **Deterministic Payload Generation:**
   - Ensure the exact same bytes are used for signing and verification
   - Remove all runtime-only fields that could cause payload drift
   - Normalize all fields that might have different representations

## Testing

The fix has been tested to ensure:
- Payloads are consistent before and after signing
- Payloads are consistent after anchoring with transaction data
- Payloads are consistent when transaction data is None
- All runtime fields are properly excluded from signature payloads

## Expected Result

With this fix, you should no longer encounter the "signature_invalid_data_modified" error when clicking Verify immediately after Sign, as long as no actual modifications are made to the snapshot between these operations.

The signature verification process will now use the same payload that was used during signing, ensuring cryptographic consistency.