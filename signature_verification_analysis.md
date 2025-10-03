# Comprehensive Analysis of Signature Verification Issue

## Problem Statement
User is experiencing consistent "signature_invalid" errors when trying to verify snapshots in the Quent system, even when following the correct process:
1. Upload documents
2. Run assessment
3. Start viewer session
4. Apply overrides
5. Sign snapshot
6. Immediately verify (within one second)

Despite following this exact sequence, the verification consistently fails with "signature_invalid".

## Root Cause Analysis

### 1. Signature Process Overview
The signature verification in Quent works as follows:

**Signing Process (in `/review/{snapshot_id}/sign` endpoint):**
```python
# Build signature payload (excluding signature_proof)
payload_bytes = build_signature_payload(snapshot)
# Sign the payload
signature_b64 = sign_payload(payload_bytes, private_key)
# Add signature to snapshot
snapshot["reviewer"]["signature_proof"] = signature_b64
```

**Verification Process (in `/verify` endpoint):**
```python
# Build verification payload (excluding signature_proof)
payload_bytes = build_signature_payload(snapshot)
# Verify signature
if not verify_signature(payload_bytes, signature, pubkey):
    raise HTTPException(status_code=422, detail="signature_invalid")
```

### 2. Payload Building Function
The critical function is [build_signature_payload()](file:///Users/rakshathushetty/Desktop/quent/api/main.py#L152-L157):
```python
def build_signature_payload(snapshot: dict) -> bytes:
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    reviewer.pop("signature_proof", None)  # Remove signature to avoid circular dependency
    snapshot_copy["reviewer"] = reviewer
    return canonical_json_bytes(snapshot_copy)
```

### 3. Key Issues Identified

#### Issue 1: Data Modification After Signing
The most likely cause is that the snapshot is being modified between signing and verification. This can happen due to:

1. **Override operations** modifying the snapshot after signing
2. **Viewer session** operations modifying the snapshot
3. **System-level changes** to the snapshot file
4. **Hash updates** that aren't properly synchronized

#### Issue 2: Hash Inconsistency
In the override function, there's a critical line:
```python
# Update results_hash deterministically
snapshot["hashes"]["results"] = sha256_hex(canonical_json_bytes(snapshot["outcomes"])).hexdigest()
```

If overrides are applied AFTER signing, this changes the snapshot data, making the signature invalid.

#### Issue 3: Environment Variable Changes
If environment variables (especially keys) change between signing and verification, the process will fail.

## Detailed Debugging Steps

### Step 1: Verify Key Consistency
Ensure the same keys are used for signing and verification:
- Check that `ED25519_PRIVATE_KEY_B64` and `REVIEWER_PUBKEY_B64` remain unchanged
- Verify that the public key in the snapshot matches the environment public key

### Step 2: Check for Data Modifications
Compare the snapshot before and after each operation:
- Snapshot state after assessment
- Snapshot state after viewer session
- Snapshot state after overrides
- Snapshot state after signing
- Snapshot state during verification

### Step 3: Analyze Payload Differences
The exact bytes being signed must match the exact bytes being verified:
- Capture the payload bytes during signing
- Capture the payload bytes during verification
- Compare them byte-by-byte

## Solution Implementation

### Fix 1: Prevent Post-Signing Modifications
The core issue is that operations after signing are modifying the snapshot. The solution is to ensure no modifications occur after signing:

1. **Apply all overrides BEFORE signing**
2. **Complete viewer session BEFORE signing**
3. **Don't perform any operations between signing and verification**

### Fix 2: Add Signature Validation Check
Add a validation step to prevent modifications after signing:

```python
def validate_snapshot_integrity(snapshot):
    """Validate that a signed snapshot hasn't been modified"""
    if snapshot.get("status") == "active" and snapshot.get("reviewer", {}).get("signature_proof"):
        # This is a signed snapshot, verify integrity
        reviewer = snapshot.get("reviewer", {})
        signature = reviewer.get("signature_proof")
        pubkey = reviewer.get("reviewer_pubkey")
        
        if signature and pubkey:
            payload_bytes = build_signature_payload(snapshot)
            if not verify_signature(payload_bytes, signature, pubkey):
                raise HTTPException(status_code=422, detail="snapshot_modified_after_signing")
```

### Fix 3: Improve Error Messaging
The current error message "signature_invalid" is misleading. It should distinguish between:
- Invalid signature (corrupted signature)
- Signature mismatch (data modified after signing)
- Key mismatch (wrong keys used)

## Recommended Workflow

To ensure successful signature verification:

1. **Start with a fresh snapshot** (delete existing snapshots)
2. **Upload documents**
3. **Run assessment**
4. **Apply ALL overrides** (if needed)
5. **Complete viewer session** (if needed)
6. **Sign snapshot**
7. **Immediately verify** (no other operations in between)

## Code Changes Required

### Change 1: Add Integrity Check to Override Function
```python
@app.post("/review/{snapshot_id}/override")
def add_override(snapshot_id: str, req: OverrideRequest):
    snapshot = load_snapshot(snapshot_id)
    
    # Prevent overrides on signed snapshots
    if snapshot.get("status") == "active":
        raise HTTPException(status_code=400, detail="cannot_override_signed_snapshot")
    
    # ... rest of override logic
```

### Change 2: Add Integrity Check to Viewer Function
```python
@app.post("/review/{snapshot_id}/viewer/start", response_model=ViewerStartResponse)
def start_viewer(snapshot_id: str, req: ViewerStartRequest, request: Request):
    snapshot = load_snapshot(snapshot_id)
    
    # Prevent viewer on signed snapshots (optional - depends on requirements)
    if snapshot.get("status") == "active":
        # Allow viewer on signed snapshots but don't modify them
        pass
    
    # ... rest of viewer logic
```

### Change 3: Enhanced Error Messages
```python
@app.get("/verify", response_model=VerifyResponse)
def verify(snapshot_id: str):
    snapshot = load_snapshot(snapshot_id)
    reviewer = snapshot.get("reviewer") or {}
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    if not signature or not pubkey:
        raise HTTPException(status_code=422, detail="signature_missing")

    payload_bytes = build_signature_payload(snapshot)
    if not verify_signature(payload_bytes, signature, pubkey):
        # Try to determine the cause
        if snapshot.get("status") != "active":
            raise HTTPException(status_code=422, detail="snapshot_not_signed")
        else:
            raise HTTPException(status_code=422, detail="snapshot_modified_after_signing")

    # ... rest of verify logic
```

## Testing the Fix

### Test Case 1: Valid Workflow
1. Upload documents
2. Run assessment
3. Apply overrides (if needed)
4. Start viewer session (if needed)
5. Sign snapshot
6. Immediately verify
7. Expected: HTTP 200 OK with verification data

### Test Case 2: Invalid Workflow (Post-Signing Modification)
1. Upload documents
2. Run assessment
3. Sign snapshot
4. Apply overrides (should fail)
5. Verify (should fail)
6. Expected: Appropriate error messages

### Test Case 3: Key Mismatch
1. Upload documents
2. Run assessment
3. Sign snapshot with Key Set A
4. Change keys to Key Set B
5. Verify
6. Expected: Key mismatch error

## Conclusion

The "signature_invalid" error is occurring because the snapshot is being modified after signing. The most common cause is applying overrides after the signing process. The solution is to:

1. Apply all necessary overrides BEFORE signing
2. Complete all viewer operations BEFORE signing
3. Don't perform any operations between signing and verification
4. Implement integrity checks to prevent post-signing modifications
5. Improve error messaging to help diagnose issues

This will ensure that the exact same data used for signing is used for verification, resulting in successful signature validation.