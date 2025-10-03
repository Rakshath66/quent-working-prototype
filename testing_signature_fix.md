# How to Test the Signature Verification Fix

This document provides step-by-step instructions for testing the signature verification fix that prevents the "signature_invalid" error.

## Overview of the Fix

The fix addresses the core issue where snapshots were being modified after signing, causing signature verification to fail. The changes include:

1. **Preventing overrides on signed snapshots** - This prevents data modification after signing
2. **Enhanced error messages** - Better diagnostics for different failure scenarios
3. **Improved integrity checking** - More robust verification process

## Prerequisites

Before testing, ensure you have:
1. The latest version of the Quent code with the fixes applied
2. All required dependencies installed
3. Proper environment variables set up
4. Data directories created

## Test Scenario 1: Valid Signature Verification Workflow

This test verifies that the fix works correctly when following the proper workflow.

### Steps:

1. **Start with a clean environment**
   ```bash
   # Remove any existing snapshot files
   rm -f data/snapshots/*.json
   ```

2. **Restart the server**
   ```bash
   # Make sure you're in the project directory
   cd /Users/rakshathushetty/Desktop/quent
   source venv/bin/activate
   # Restart the server
   uvicorn api.main:app --port 8001 --host 0.0.0.0
   ```

3. **Upload documents through the UI**
   - Navigate to `http://localhost:8001/ui`
   - Upload your test documents in section 1

4. **Run assessment**
   - Click "Run Assess" in section 2
   - Note the snapshot ID from the response

5. **Apply overrides (if needed) BEFORE signing**
   - In section 4, enter the obligation ID, new status, and reason
   - Click "Submit Override"
   - **Important**: Do this BEFORE signing, not after

6. **Start viewer session (optional)**
   - Click "Start Viewer Session" in section 3

7. **Sign the snapshot**
   - Fill in name and license ID in section 5
   - Click "Sign Snapshot"
   - You should get a success response with JSON SHA256

8. **Immediately verify**
   - Click "Call /verify" in section 6
   - **You should now get HTTP 200 OK with verification data**

### Expected Success Response:
```json
{
  "json_sha256": "a6c68f27aed9c9f6135990c3274b5f9750bff2ea77a357df21373b0b42bedb21",
  "anchor_tx": null,
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "DEV_123",
    "signed_at": "2025-01-15T14:30:00+00:00"
  },
  "jurisdiction": "VARA",
  "reg_version": "v1.0",
  "hashes": {
    "erb": "hash_value",
    "results": "hash_value"
  },
  "engine_version": "assess-1.0.0"
}
```

## Test Scenario 2: Attempting Overrides After Signing

This test verifies that the system correctly prevents modifications after signing.

### Steps:

1. **Follow steps 1-7 from Test Scenario 1** (up to and including signing)

2. **Try to apply overrides after signing**
   - In section 4, enter obligation ID, new status, and reason
   - Click "Submit Override"

### Expected Error Response:
```json
{
  "detail": "cannot_override_signed_snapshot"
}
```

This confirms that the fix is working correctly by preventing post-signing modifications.

## Test Scenario 3: Verification with Modified Snapshot

This test verifies that the enhanced error messages work correctly.

### Steps:

1. **Follow steps 1-7 from Test Scenario 1** (up to and including signing)

2. **Manually modify the snapshot file**
   ```bash
   # Find the snapshot file
   ls data/snapshots/
   # Edit the file to change some data (but not the signature)
   # For example, change the status from "active" to "draft"
   ```

3. **Try to verify**
   - Click "Call /verify" in section 6

### Expected Error Response:
```json
{
  "detail": "snapshot_modified_after_signing"
}
```

This shows that the enhanced error messaging is working correctly.

## Test Scenario 4: Verification of Unsigned Snapshot

This test verifies error handling for unsigned snapshots.

### Steps:

1. **Upload documents and run assessment** (steps 1-2 from Test Scenario 1)

2. **Try to verify without signing**
   - Click "Call /verify" in section 6

### Expected Error Response:
```json
{
  "detail": "snapshot_not_signed"
}
```

## Troubleshooting Common Issues

### Issue 1: Still Getting "signature_invalid"
**Possible Causes:**
1. Environment variables changed between signing and verification
2. Server was restarted without preserving the snapshot
3. Keys were regenerated

**Solutions:**
1. Check that `.env` file hasn't changed
2. Ensure the same server instance is used for signing and verification
3. Verify that keys in environment variables match those used for signing

### Issue 2: "cannot_override_signed_snapshot" When It Shouldn't
**Possible Causes:**
1. Snapshot status is incorrectly set to "active"
2. Snapshot was signed in a previous session

**Solutions:**
1. Start with a fresh snapshot by removing existing snapshot files
2. Ensure you're working with a draft snapshot

### Issue 3: Server Won't Start
**Possible Causes:**
1. Port 8001 is already in use
2. Missing dependencies
3. Incorrect environment variables

**Solutions:**
1. Try a different port: `uvicorn api.main:app --port 8002`
2. Reinstall dependencies: `pip install -r requirements.txt`
3. Check `.env` file for required variables

## Verification Checklist

Before declaring the fix successful, verify that all these conditions are met:

- [ ] Valid workflow produces HTTP 200 OK with verification data
- [ ] Overrides after signing are properly rejected
- [ ] Modified snapshots are detected with appropriate error messages
- [ ] Unsigned snapshots are handled with appropriate error messages
- [ ] All error messages are clear and helpful
- [ ] No regression in other functionality

## Running Automated Tests

You can also run the automated test script to verify the fix:

```bash
cd /Users/rakshathushetty/Desktop/quent
source venv/bin/activate
python3 test_signature_fix.py
```

This script will perform a comprehensive test of the signature verification process and report whether the fix is working correctly.

## Conclusion

The signature verification fix should resolve the persistent "signature_invalid" errors by:

1. Preventing data modifications after signing
2. Providing clear error messages for different failure scenarios
3. Maintaining the security and integrity of the signature verification process

Following the proper workflow (apply overrides BEFORE signing, not after) is crucial for success.