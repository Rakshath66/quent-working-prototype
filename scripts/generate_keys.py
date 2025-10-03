#!/usr/bin/env python3

import os
import base64
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

# Generate Ed25519 private key
private_key = ed25519.Ed25519PrivateKey.generate()

# Get the private key in PEM format
private_pem = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)

# Get the public key
public_key = private_key.public_key()

# Get the public key in PEM format
public_pem = public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
)

# Get the private key in bytes for base64 encoding
private_bytes = private_key.private_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PrivateFormat.Raw,
    encryption_algorithm=serialization.NoEncryption()
)

# Get the public key in bytes for base64 encoding
public_bytes = public_key.public_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PublicFormat.Raw
)

# Encode keys in base64
private_b64 = base64.b64encode(private_bytes).decode('utf-8')
public_b64 = base64.b64encode(public_bytes).decode('utf-8')

# Save keys to files
with open('keys/private_key.pem', 'wb') as f:
    f.write(private_pem)

with open('keys/public_key.pem', 'wb') as f:
    f.write(public_pem)

print("Keys generated successfully!")
print(f"Private key (base64): {private_b64}")
print(f"Public key (base64): {public_b64}")

# Create .env file with the keys
env_content = f"""
# API
PORT=8000
JWT_SECRET=dev-secret-change-me

# Storage (PoC local paths; MinIO in pilot)
DATA_DIR=./data

# Database (not wired in scaffold; see infra/schema.sql)
DATABASE_URL=postgresql://user:pass@localhost:5432/quentlex

# Web3 (Sepolia)
WEB3_HTTP_URL=https://sepolia.example.invalid
WEB3_PRIVATE_KEY=
WEB3_CHAIN_ID=11155111

# Jira/Slack (mock in scaffold)
JIRA_BASE_URL=https://example.atlassian.net
JIRA_API_TOKEN=
JIRA_USER_EMAIL=
JIRA_PROJECT_KEY=
SLACK_WEBHOOK_URL=

# Signing (Ed25519)
ED25519_PRIVATE_KEY_B64={private_b64}
ED25519_KEY_ID=demo-key-id
REVIEWER_PUBKEY_B64={public_b64}

# Verify URL base for QR (defaults to https://verify.local/verify)
QR_BASE_URL=http://127.0.0.1:8000/verify

# Viewer (optional overrides)
VIEWER_TTL_SECONDS=1800

# PDF/A rendering
PDF_ICC_PATH=./icc/sRGB.icc

# Client-side encryption (PoC)
KMS_RSA_PUBLIC_KEY_PATH=./keys/poc_kms_public.pem
KMS_RSA_PRIVATE_KEY_PATH=./keys/poc_kms_private.pem
KMS_KEY_ID=poc-static-rsa
"""

with open('.env', 'w') as f:
    f.write(env_content)

print(".env file updated with generated keys!")