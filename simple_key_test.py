import os
import base64
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("Testing ED25519 key loading...")

# Get environment variables
priv_b64 = os.environ.get('ED25519_PRIVATE_KEY_B64')
pub_b64 = os.environ.get('REVIEWER_PUBKEY_B64')

print(f"Private key exists: {priv_b64 is not None}")
print(f"Public key exists: {pub_b64 is not None}")

if priv_b64:
    try:
        priv_bytes = base64.b64decode(priv_b64)
        print(f"Private key bytes: {len(priv_bytes)} bytes")
        
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
        print("SUCCESS: Private key loaded correctly!")
    except Exception as e:
        print(f"ERROR: Failed to load private key: {e}")
        print(f"Private key value: {priv_b64}")
else:
    print("ERROR: No private key found in environment")