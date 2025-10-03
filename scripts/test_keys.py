#!/usr/bin/env python3
import os
import base64
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

print("Checking Ed25519 keys from environment...")

key_id = os.environ.get("ED25519_KEY_ID")
priv_b64 = os.environ.get("ED25519_PRIVATE_KEY_B64")
pub_b64 = os.environ.get("REVIEWER_PUBKEY_B64")

print(f"ED25519_KEY_ID: {key_id}")
print(f"ED25519_PRIVATE_KEY_B64: {priv_b64}")
print(f"REVIEWER_PUBKEY_B64: {pub_b64}")

# Test decoding
try:
    if priv_b64:
        print("\nTesting private key decoding...")
        priv_bytes = base64.b64decode(priv_b64)
        print(f"Private key bytes length: {len(priv_bytes)}")
        private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
        print("Private key loaded successfully!")
        
        # Get public key from private key
        public_key = private_key.public_key()
        pub_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )
        pub_b64_from_private = base64.b64encode(pub_bytes).decode()
        print(f"Public key from private key: {pub_b64_from_private}")
        
    if pub_b64:
        print("\nTesting public key decoding...")
        pub_bytes = base64.b64decode(pub_b64)
        print(f"Public key bytes length: {len(pub_bytes)}")
        public_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
        print("Public key loaded successfully!")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()