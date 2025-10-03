# Step-by-Step Guide to Upload and Test from UI

This guide will walk you through the process of uploading documents and testing the Quent system through the UI to get a success message.

## Prerequisites

1. Server is running on port 8001
2. Environment variables are set up correctly
3. Test documents are available (whitepaper.pdf, tokenomics.xlsx, aml_kyc_policy.docx)

## Steps to Get Success Message

### Step 1: Access the UI
1. Open your web browser
2. Navigate to `http://localhost:8001/ui`

### Step 2: Upload Founder Pack Documents
1. In the "1. Upload founder pack" section:
   - Click "Choose File" next to "Whitepaper (PDF)" and select `whitepaper.pdf`
   - Click "Choose File" next to "Tokenomics (PDF/XLSX)" and select `tokenomics.xlsx`
   - Click "Choose File" next to "AML/KYC (DOCX)" and select `aml_kyc_policy.docx`
   - Click the "Upload Files" button
   - Wait for the upload to complete - you should see SHA256 hashes in the log area

### Step 3: Run Assessment
1. In the "2. Assess" section:
   - Verify that Jurisdiction is "VARA"
   - Verify that Regulation version is "v1.0"
   - Verify that Engine version is "assess-1.0.0"
   - Click the "Run Assess" button
   - Wait for the assessment to complete - you should see draft snapshot outcomes in the log area
   - Note the snapshot ID from the response

### Step 4: Start Viewer Session (Optional but Recommended)
1. In the "3. Viewer" section:
   - Verify that Reviewer name is "Demo Reviewer"
   - Verify that Device id is "device-1"
   - Click the "Start Viewer Session" button
   - Wait for the session to start - you should see session details and document images

### Step 5: Apply Overrides (Optional)
1. In the "4. Overrides" section:
   - Enter an obligation ID (e.g., "VARA-001")
   - Enter a new status (e.g., "pass")
   - Enter a reason (e.g., "Compliant with regulation")
   - Click the "Submit Override" button
   - Wait for the override to be applied - you should see confirmation

### Step 6: Sign the Snapshot
1. In the "5. Sign" section:
   - Verify that Name is "Demo Reviewer"
   - Verify that License ID is "DEV-123"
   - Click the "Sign Snapshot" button
   - Wait for the signing to complete - you should see a success message with JSON SHA256 and PDF path
   - You should also see a "Download bundle.zip" link

### Step 7: Verify the Signature
1. In the "6. Verify" section:
   - Click the "Call /verify" button
   - Wait for verification to complete
   - SUCCESS: You should see an HTTP 200 OK response with verification data including:
     - json_sha256
     - anchor_tx
     - status ("active")
     - reviewer information
     - jurisdiction and regulation details

## Expected Success Messages

### After Upload:
```
{
  "whitepaper.pdf": "[sha256_hash]",
  "tokenomics.xlsx": "[sha256_hash]",
  "aml_kyc_policy.docx": "[sha256_hash]"
}
```

### After Assessment:
```
[
  {
    "obligation_id": "VARA-001",
    "status": "pass",
    "evidence": [...]
  },
  ...
]
```

### After Signing:
```
{
  "json_sha256": "[sha256_hash]",
  "pdf_path": "./data/pdf/[snapshot_id].pdf",
  "anchor": {
    "tx": "[transaction_hash]"
  }
}
```

### After Verification (SUCCESS):
```
{
  "json_sha256": "[sha256_hash]",
  "anchor_tx": "[transaction_hash]",
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "DEV-123",
    "signed_at": "2025-01-15T14:30:00+00:00"
  },
  "jurisdiction": "VARA",
  "reg_version": "v1.0",
  "hashes": {
    "erb": "[erb_hash]",
    "results": "[results_hash]"
  },
  "engine_version": "assess-1.0.0"
}
```

## Troubleshooting Tips

1. **If you get "signature_invalid" error**:
   - Ensure the same Ed25519 key pair is used for signing and verification
   - Verify that the snapshot hasn't been modified after signing
   - Check that the signature_proof field is properly excluded during verification

2. **If server won't start**:
   - Check that all required environment variables are set
   - Verify that the data directories exist
   - Ensure the correct port is being used (8001 instead of 8000)

3. **If upload fails**:
   - Verify that the test documents exist in the project directory
   - Check that the server is running and accessible

Following these steps should result in a successful signature verification with an HTTP 200 OK response.