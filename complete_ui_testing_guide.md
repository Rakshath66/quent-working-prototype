# Complete Guide: Upload and Test from UI to Get Success Message

This guide provides detailed step-by-step instructions for successfully uploading documents and testing the Quent system through the UI to achieve a successful signature verification with HTTP 200 OK response.

## Prerequisites

Before starting, ensure you have:
1. The Quent project properly set up with all dependencies installed
2. Ed25519 keys generated and configured in your .env file
3. Required data directories created
4. The server running on port 8001 (not 8000 due to port conflicts)

## Environment Setup

### 1. Create Virtual Environment and Install Dependencies
```bash
cd /Users/rakshathushetty/Desktop/quent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Generate Ed25519 Keys and Configure Environment
Create a .env file with the following content:
```env
PORT=8001
JWT_SECRET=dev-secret-change-me
DATA_DIR=./data
ED25519_PRIVATE_KEY_B64=[your_private_key_base64]
ED25519_KEY_ID=demo-key-id
REVIEWER_PUBKEY_B64=[your_public_key_base64]
```

You can generate keys using:
```python
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
import base64

private_key = Ed25519PrivateKey.generate()
priv_bytes = private_key.private_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PrivateFormat.Raw,
    encryption_algorithm=serialization.NoEncryption()
)
pub_bytes = private_key.public_key().public_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PublicFormat.Raw
)
priv_b64 = base64.b64encode(priv_bytes).decode()
pub_b64 = base64.b64encode(pub_bytes).decode()
print(f"Private key: {priv_b64}")
print(f"Public key: {pub_b64}")
```

### 3. Create Required Data Directories
```bash
mkdir -p data/uploads data/snapshots data/pdf data/viewer_sessions
```

### 4. Start the Server
```bash
source venv/bin/activate
uvicorn api.main:app --port 8001 --host 0.0.0.0
```

## Step-by-Step UI Testing Process

### Step 1: Access the UI
1. Open your web browser
2. Navigate to `http://localhost:8001/ui`
3. You should see the "Quentlex Freeze & Sign — Demo Console" interface

### Step 2: Upload Founder Pack Documents
1. In the "1. Upload founder pack" section:
   - Click "Choose File" next to "Whitepaper (PDF)" and select a PDF file
   - Click "Choose File" next to "Tokenomics (PDF/XLSX)" and select an XLSX file
   - Click "Choose File" next to "AML/KYC (DOCX)" and select a DOCX file
   - Click the "Upload Files" button
   - **Expected Success**: You should see SHA256 hashes for each file in the log area

### Step 3: Run Assessment
1. In the "2. Assess" section:
   - Keep the default values:
     - Jurisdiction: "VARA"
     - Regulation version: "v1.0"
     - Engine version: "assess-1.0.0"
   - Click the "Run Assess" button
   - **Expected Success**: You should see draft snapshot outcomes in the log area and a snapshot ID

### Step 4: Start Viewer Session (Optional)
1. In the "3. Viewer" section:
   - Keep the default values:
     - Reviewer name: "Demo Reviewer"
     - Device id: "device-1"
   - Click the "Start Viewer Session" button
   - **Expected Success**: You should see session details and document images

### Step 5: Apply Overrides (Optional)
1. In the "4. Overrides" section:
   - Enter values:
     - Obligation ID: "VARA-001"
     - New status: "pass"
     - Reason: "Compliant with regulation"
   - Click the "Submit Override" button
   - **Expected Success**: You should see confirmation of the override

### Step 6: Sign the Snapshot
1. In the "5. Sign" section:
   - Keep the default values:
     - Name: "Demo Reviewer"
     - License ID: "DEV-123"
   - Click the "Sign Snapshot" button
   - **Expected Success**: You should see a success message with JSON SHA256 and PDF path, and a "Download bundle.zip" link should appear

### Step 7: Verify the Signature
1. In the "6. Verify" section:
   - Click the "Call /verify" button
   - **Expected Success**: You should see an HTTP 200 OK response with verification data

## Expected Success Responses

### After Upload (Step 2):
```json
{
  "file_id": "uuid-string",
  "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
}
```

### After Assessment (Step 3):
```json
{
  "snapshot_id": "qlx-demo-snapshot-1234567890ab",
  "draft_snapshot": {
    "outcomes": [
      {
        "obligation_id": "VARA-001",
        "status": "pass"
      }
    ]
  }
}
```

### After Signing (Step 6):
```json
{
  "json_sha256": "b2c3d4e5f6789012345678901234567890123456789012345678901234567890",
  "pdf_path": "./data/pdf/qlx-demo-snapshot-1234567890ab.pdf",
  "anchor": {
    "tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
  }
}
```

### After Verification (Step 7) - SUCCESS:
```json
{
  "json_sha256": "b2c3d4e5f6789012345678901234567890123456789012345678901234567890",
  "anchor_tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "DEV-123",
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

## Troubleshooting Common Issues

### Issue 1: "signature_invalid" Error
**Cause**: Mismatch between signing and verification payloads
**Solution**:
1. Ensure the same Ed25519 key pair is used for signing and verification
2. Verify that the snapshot hasn't been modified after signing
3. Check that the signature_proof field is properly excluded during verification

### Issue 2: Server Won't Start
**Cause**: Port conflicts or missing environment variables
**Solution**:
1. Use port 8001 instead of 8000 (PORT=8001 in .env)
2. Ensure all required environment variables are set
3. Verify that data directories exist

### Issue 3: Upload Failures
**Cause**: Missing or invalid test documents
**Solution**:
1. Ensure test documents exist in the project directory
2. Verify file formats match the accepted types (PDF, XLSX, DOCX)
3. Check that the server is running and accessible

### Issue 4: Assessment Failures
**Cause**: Missing or incorrect jurisdiction data
**Solution**:
1. Ensure jurisdiction is set to "VARA"
2. Verify regulation version is "v1.0"
3. Check that uploaded files have valid SHA256 hashes

## Key Success Factors

1. **Consistent Keys**: Use the same Ed25519 key pair throughout the process
2. **Payload Consistency**: Ensure data remains unchanged between signing and verification
3. **Proper Environment**: Set up all required environment variables and directories
4. **Correct Sequence**: Follow the steps in order (upload → assess → sign → verify)
5. **Server Availability**: Ensure the server is running on the correct port

By following these steps and ensuring all prerequisites are met, you should achieve successful signature verification with an HTTP 200 OK response containing the verification data.