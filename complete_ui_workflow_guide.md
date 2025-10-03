# Complete UI Workflow Guide

This guide explains exactly what to fill in each section of the UI and the expected data flow from frontend to backend.

## Section 1: Upload Founder Pack

### What to Upload:
1. **Whitepaper (PDF)**: Any PDF document (e.g., a crypto project whitepaper)
2. **Tokenomics (PDF/XLSX)**: A PDF or Excel file with token distribution details
3. **AML/KYC (DOCX)**: A Word document with compliance information

### Expected Backend Flow:
1. Files are uploaded to the server
2. Each file is saved in `data/uploads/` with SHA256 filenames
3. Returns file IDs and SHA256 hashes for each file

### Sample Files (if you don't have real ones):
You can create simple test files:
- **Whitepaper.pdf**: A single-page PDF with any text
- **Tokenomics.xlsx**: An Excel file with simple data
- **AML_KYC.docx**: A Word document with sample text

## Section 2: Assess

### Fields to Fill:
- **Jurisdiction**: `VARA` (default value is fine)
- **Regulation version**: `v1.0` (default value is fine)
- **Engine version**: `assess-1.0.0` (default value is fine)

### Expected Backend Flow:
1. Server receives the assess request with file hashes
2. Rules are loaded for the specified jurisdiction
3. Assessment engine processes the documents
4. A snapshot is created with outcomes
5. Returns a snapshot ID and draft snapshot data

### What You'll See in the Response:
```json
{
  "snapshot_id": "qlx-abcdef1234567890",
  "draft_snapshot": {
    "outcomes": [
      {
        "obligation_id": "VARA-001",
        "status": "pass",
        "evidence": [...]
      },
      {
        "obligation_id": "VARA-002",
        "status": "fail",
        "evidence": []
      }
    ]
  }
}
```

## Section 3: Viewer (Optional)

### Fields to Fill:
- **Reviewer name**: `Demo Reviewer` (default)
- **Device id**: `device-1` (default)

### Important Notes:
- This step is completely optional
- You can skip this step entirely and still sign successfully
- This does NOT modify the snapshot data
- This only creates a viewing session for document review

### Expected Backend Flow:
1. Server loads the snapshot
2. Creates a viewer session in `data/viewer_sessions/`
3. Generates document images for viewing
4. Returns session ID and page information

## Section 4: Overrides (Optional but Often Needed)

### When to Use:
- Check the assess results for any "fail" status obligations
- If you have failing obligations, you should override them BEFORE signing

### Fields to Fill:
- **Obligation ID**: Copy from the assess results (e.g., `VARA-002`)
- **New status**: Choose `pass` or `n/a`
- **Reason**: Enter any text explaining why you're overriding (at least 1 character, max 200)

### Example Override:
- **Obligation ID**: `VARA-002`
- **New status**: `pass`
- **Reason**: "Reviewed additional documentation and confirmed compliance"

### Expected Backend Flow:
1. Server loads the snapshot
2. Finds the specified obligation
3. Changes its status
4. Updates the results hash
5. Saves the updated snapshot
6. Returns success confirmation

### Critical Rule:
**Apply all overrides BEFORE signing, not after!**

## Section 5: Sign Snapshot

### Fields to Fill:
- **Name**: `Demo Reviewer` (or your actual name)
- **License ID**: `DEV_123` (or any identifier you prefer)

### Expected Backend Flow:
1. Server loads the snapshot
2. Validates that all "fail" obligations have evidence or have been overridden
3. Loads the Ed25519 signing keys
4. Builds the signature payload (excluding the signature itself)
5. Signs the payload with the private key
6. Adds the signature to the snapshot
7. Sets the snapshot status to "active"
8. Saves the signed snapshot
9. Returns the JSON SHA256 hash and other metadata

### What You'll See in the Response:
```json
{
  "json_sha256": "1190610533627a7fe3ad702c597213b16cfa4c5b9d5a75d5382ead42f60f1fcd",
  "pdf_path": "/data/pdf/qlx-abcdef1234567890.pdf",
  "anchor": {
    "tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
  }
}
```

## Section 6: Verify

### What to Do:
- Simply click the "Call /verify" button
- No input fields needed

### Expected Backend Flow:
1. Server loads the snapshot by ID
2. Extracts the signature and public key
3. Builds the verification payload (same process as signing)
4. Verifies the signature using the public key
5. If valid, returns verification data
6. If invalid, returns specific error messages

### Success Response:
```json
{
  "json_sha256": "1190610533627a7fe3ad702c597213b16cfa4c5b9d5a75d5382ead42f60f1fcd",
  "anchor_tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "DEV_123",
    "signed_at": "2025-01-01T10:00:00Z"
  },
  "jurisdiction": "VARA",
  "reg_version": "v1.0",
  "hashes": {
    "erb": "test-erb-hash-value",
    "results": "test-results-hash-value"
  },
  "engine_version": "assess-1.0.0"
}
```

## Common Error Responses and Solutions

### 1. `{"detail": "signature_invalid_data_modified"}`
**Cause**: The snapshot was modified after signing
**Solution**: 
- Apply all overrides BEFORE signing, not after
- Don't restart the server between signing and verification
- Ensure environment variables remain consistent

### 2. `{"detail": "cannot_override_signed_snapshot"}`
**Cause**: Trying to apply overrides after signing
**Solution**: Apply all overrides BEFORE the signing step

### 3. `{"detail": "snapshot_not_signed"}`
**Cause**: Trying to verify an unsigned snapshot
**Solution**: Complete the signing process before verification

### 4. `{"detail": "signature_encoding_invalid"}`
**Cause**: Issues with signature or public key encoding
**Solution**: 
- Check that environment variables are properly set
- Ensure server is not restarted between signing and verification

## Complete Workflow Example

Here's a step-by-step example of a successful workflow:

1. **Upload Files**:
   - Whitepaper.pdf
   - Tokenomics.xlsx
   - AML_KYC.docx

2. **Run Assess**:
   - Jurisdiction: `VARA`
   - Reg version: `v1.0`
   - Engine version: `assess-1.0.0`
   - Result: Snapshot ID `qlx-abcdef1234567890` with one failing obligation `VARA-002`

3. **Skip Viewer** (optional)

4. **Apply Override** (needed because of failing obligation):
   - Obligation ID: `VARA-002`
   - New status: `pass`
   - Reason: "Reviewed additional documentation"

5. **Sign Snapshot**:
   - Name: `Demo Reviewer`
   - License ID: `DEV_123`

6. **Verify**:
   - Click "Call /verify"
   - Should get HTTP 200 OK with verification data

## Tips for Success

1. **Order Matters**: Apply overrides BEFORE signing, not after
2. **Don't Restart**: Don't restart the server between signing and verification
3. **Check Results**: Always check assess results for failing obligations
4. **Viewer is Optional**: You can skip the viewer session entirely
5. **Environment Consistency**: Ensure environment variables don't change between operations

Following this guide should result in successful signature verification with HTTP 200 OK responses.