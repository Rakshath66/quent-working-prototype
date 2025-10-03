#!/usr/bin/env python3

import os
import json
import base64
from dotenv import load_dotenv

# Load environment
load_dotenv()

print("=== MINIMAL SIGNATURE TEST ===")

# Check environment variables
print("Environment variables:")
print(f"ED25519_PRIVATE_KEY_B64: {os.environ.get('ED25519_PRIVATE_KEY_B64', 'NOT SET')}")
print(f"ED25519_KEY_ID: {os.environ.get('ED25519_KEY_ID', 'NOT SET')}")
print(f"REVIEWER_PUBKEY_B64: {os.environ.get('REVIEWER_PUBKEY_B64', 'NOT SET')}")

# Try to decode the keys
try:
    priv_b64 = os.environ.get('ED25519_PRIVATE_KEY_B64')
    if priv_b64:
        priv_bytes = base64.b64decode(priv_b64)
        print(f"Private key decoded successfully: {len(priv_bytes)} bytes")
        
    pub_b64 = os.environ.get('REVIEWER_PUBKEY_B64')
    if pub_b64:
        pub_bytes = base64.b64decode(pub_b64)
        print(f"Public key decoded successfully: {len(pub_bytes)} bytes")
        
except Exception as e:
    print(f"Error decoding keys: {e}")

print("Test completed.")