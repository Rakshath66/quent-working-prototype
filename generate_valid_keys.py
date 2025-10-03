#!/usr/bin/env python3
"""
Script to generate valid ED25519 keys for the Quent project
"""

import base64
from cryptography.hazmat.primitives.asymmetric import ed25519

def generate_valid_ed25519_keys():
    """
    Generate a valid 32-byte ED25519 key pair
    """
    print("Generating valid 32-byte ED25519 key pair...")
    
    # Generate a proper ED25519 key pair
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    # Get the raw bytes (32 bytes each for ED25519)
    priv_bytes = private_key.private_bytes_raw()
    pub_bytes = public_key.public_bytes_raw()

    # Verify they are 32 bytes
    if len(priv_bytes) != 32 or len(pub_bytes) != 32:
        raise ValueError(f"Invalid key lengths: private={len(priv_bytes)}, public={len(pub_bytes)}")

    # Encode as base64
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()

    print("\nGenerated valid 32-byte ED25519 keys:")
    print("=" * 50)
    print(f"Private Key (32 bytes): {priv_b64}")
    print(f"Public Key (32 bytes):  {pub_b64}")
    print("=" * 50)
    print("\nTo update your .env file, replace these lines:")
    print("-" * 50)
    print(f"ED25519_PRIVATE_KEY_B64={priv_b64}")
    print(f"REVIEWER_PUBKEY_B64={pub_b64}")
    print("-" * 50)
    print("\nKey verification:")
    print(f"Private key length: {len(priv_bytes)} bytes (should be 32)")
    print(f"Public key length:  {len(pub_bytes)} bytes (should be 32)")
    
    return priv_b64, pub_b64

if __name__ == "__main__":
    try:
        generate_valid_ed25519_keys()
    except Exception as e:
        print(f"Error generating keys: {e}")
        import traceback
        traceback.print_exc()