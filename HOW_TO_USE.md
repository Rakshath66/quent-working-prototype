# How to Use the Quent Compliance Engine

## Overview

The Quent compliance engine is designed to create immutable, verifiable snapshots of regulatory assessments for document packs. This guide will walk you through the process of using the system.

## Prerequisites

1. Python 3.11+ with virtual environment
2. All required dependencies installed (see requirements.txt)
3. Environment variables configured in .env file

## Step-by-Step Usage Guide

### 1. Generate Test Documents

First, generate a sample document pack for testing:

```bash
cd /Users/rakshathushetty/Desktop/quent
source venv/bin/activate
python scripts/make_dummy_pack.py
```

This will create sample documents in `tests/fake_pack/`:
- `whitepaper.pdf` - A sample whitepaper
- `tokenomics.xlsx` - Tokenomics spreadsheet
- `aml_kyc_policy.docx` - AML/KYC policy document

### 2. Start the Server

Make sure the server is running:

```bash
cd /Users/rakshathushetty/Desktop/quent
source venv/bin/activate
uvicorn api.main:app --reload
```

The server will be available at `http://127.0.0.1:8000`

### 3. Upload Documents

Upload each document individually using the `/uploads` endpoint:

```bash
# Upload whitepaper
curl -X POST "http://127.0.0.1:8000/uploads" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@tests/fake_pack/whitepaper.pdf"

# Upload AML/KYC policy
curl -X POST "http://127.0.0.1:8000/uploads" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@tests/fake_pack/aml_kyc_policy.docx"
```

Each upload will return a response with the file ID and SHA256 hash:
```json
{
  "file_id": "uuid-string",
  "sha256": "e771fef88c596836bfc57234292c38196c5d7a1ad97074d8b07d7fe0ff0e91b5"
}
```

### 4. Run Assessment

After uploading all documents, run an assessment using the `/assess` endpoint:

```bash
curl -X POST "http://127.0.0.1:8000/assess" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
  "jurisdiction": "VARA",
  "reg_version": "1.0",
  "engine_version": "assess-1.0.0",
  "input_hashes": [
    {
      "filename": "whitepaper.pdf",
      "sha256": "e771fef88c596836bfc57234292c38196c5d7a1ad97074d8b07d7fe0ff0e91b5"
    },
    {
      "filename": "aml_kyc_policy.docx",
      "sha256": "487b32b55e16e07ee9a571c4f8256df7ba67962853eadd1b524e03a09f574007"
    }
  ],
  "flags": {
    "stablecoin": false,
    "custody": true,
    "shariah": false,
    "sanctions": true
  }
}'
```

This will return a snapshot ID and the draft snapshot:
```json
{
  "snapshot_id": "qlx-unique-id",
  "draft_snapshot": { ... }
}
```

### 5. Review and Override (if needed)

Check the assessment results in the draft snapshot. If any obligations failed, you can override them (up to 3 overrides per snapshot):

```bash
curl -X POST "http://127.0.0.1:8000/review/{snapshot_id}/override" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
  "obligation_id": "VARA-007",
  "to_status": "pass",
  "reason": "Reviewed and validated during manual assessment",
  "reviewer_name": "Demo Reviewer"
}'
```

### 6. Sign the Snapshot

Once all necessary overrides are applied, sign the snapshot:

```bash
curl -X POST "http://127.0.0.1:8000/review/{snapshot_id}/sign" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
  "name": "Demo Reviewer",
  "license_id": "LIC-12345"
}'
```

This will return the signed snapshot information:
```json
{
  "json_sha256": "f2ff359ed855683886a0a33150e06eededcaf8643569a2a0a1b7af51adb44154",
  "pdf_path": "/path/to/snapshot.pdf",
  "anchor": {
    "tx": null
  }
}
```

### 7. Verify the Snapshot

Anyone can verify the signed snapshot using the `/verify` endpoint:

```bash
curl -X GET "http://127.0.0.1:8000/verify?snapshot_id={snapshot_id}" \
  -H "accept: application/json"
```

This will return verification information:
```json
{
  "json_sha256": "f2ff359ed855683886a0a33150e06eededcaf8643569a2a0a1b7af51adb44154",
  "anchor_tx": null,
  "status": "active",
  "reviewer": {
    "name": "Demo Reviewer",
    "license_id": "LIC-12345",
    "signed_at": "2023-01-01T00:00:00+00:00"
  },
  "jurisdiction": "VARA",
  "reg_version": "1.0",
  "hashes": {
    "erb": "hash-value",
    "results": "hash-value"
  },
  "engine_version": "assess-1.0.0"
}
```

### 8. Download the Bundle

After signing, you can download the complete bundle:

```bash
curl -X GET "http://127.0.0.1:8000/snapshots/{snapshot_id}/bundle.zip" \
  -H "accept: application/octet-stream" \
  --output bundle.zip
```

The bundle contains:
- `snapshot.json` - The signed canonical snapshot
- `meta.json` - Metadata about the snapshot
- `erb.json` - The frozen regulatory obligations
- `results.json` - Assessment results
- `snapshot.pdf` - PDF/A one-pager with QR code
- `README.txt` - Instructions for verification

## Using the Demo Script

For convenience, you can use the provided demo script that automates the entire process:

```bash
cd /Users/rakshathushetty/Desktop/quent
source venv/bin/activate
python scripts/demo_workflow.py
```

This script will:
1. Generate test documents (if not already present)
2. Upload PDF and DOCX files
3. Run an assessment
4. Add necessary overrides (up to 3)
5. Sign the snapshot
6. Verify the signed snapshot

## Key Features

- **Immutable Snapshots**: Once signed, snapshots cannot be altered
- **Digital Signatures**: Ed25519 signatures ensure authenticity
- **Limited Overrides**: Maximum 3 reviewer overrides per snapshot
- **Secure Viewer**: Time-limited, fingerprint-pinned document viewing
- **PDF Generation**: Creates PDF/A one-pagers with QR codes for verification
- **Blockchain Anchoring**: Optional anchoring to Sepolia testnet

## Security Considerations

- All documents are stored by SHA256 hash to prevent duplication
- Raw documents are never included in artifacts unless explicitly exported
- Viewer sessions are time-limited and fingerprint-pinned
- All communications should use HTTPS in production
- Private keys should be securely stored and managed

## Troubleshooting

### Common Issues

1. **"ed25519_private_key_unset" Error**: 
   - Ensure the .env file contains valid ED25519 keys
   - Restart the server after updating environment variables

2. **"override_limit_exceeded" Error**:
   - Maximum 3 overrides per snapshot
   - Remove unnecessary overrides or create a new snapshot

3. **"signature_invalid" Error**:
   - Ensure the snapshot hasn't been tampered with
   - Check that the correct public key is being used for verification

### Debugging Endpoints

The system includes debugging endpoints to help troubleshoot:

- `GET /debug/env` - Show loaded environment variables
- `GET /debug/keys` - Show key loading status

## Next Steps

- Review the regulatory obligations in `rules/VARA/obligations.json`
- Explore the secure viewer functionality
- Test the PDF generation with different document types
- Experiment with the blockchain anchoring feature