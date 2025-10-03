#!/usr/bin/env python3
import os
import base64
import json
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent.parent))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from engine.hashutil import canonical_json_bytes

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def test_signature():
    # Load private key from environment
    priv_b64 = os.environ.get("ED25519_PRIVATE_KEY_B64")
    pub_b64 = os.environ.get("REVIEWER_PUBKEY_B64")
    
    print(f"Private key B64: {priv_b64}")
    print(f"Public key B64: {pub_b64}")
    
    # Decode keys
    priv_bytes = base64.b64decode(priv_b64)
    private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
    
    pub_bytes = base64.b64decode(pub_b64)
    public_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
    
    # Create a test payload
    test_data = {
        "test": "data",
        "timestamp": "2023-01-01T00:00:00Z",
        "value": 42
    }
    
    # Get canonical bytes
    payload_bytes = canonical_json_bytes(test_data)
    print(f"Payload bytes: {payload_bytes}")
    
    # Sign the payload
    signature = private_key.sign(payload_bytes)
    signature_b64 = base64.b64encode(signature).decode()
    print(f"Signature B64: {signature_b64}")
    
    # Verify the signature
    try:
        public_key.verify(signature, payload_bytes)
        print("Signature verification successful!")
        return True
    except Exception as e:
        print(f"Signature verification failed: {e}")
        return False

if __name__ == "__main__":
    test_signature()