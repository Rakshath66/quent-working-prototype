#!/usr/bin/env python3
"""
Script to generate valid ED25519 keys for manual update of .env file
"""

import base64
from cryptography.hazmat.primitives.asymmetric import ed25519

def generate_valid_ed25519_keys():
    """Generate valid 32-byte ED25519 keys"""
    print("=== Generating Valid 32-byte ED25519 Keys ===")
    
    # Generate a proper ED25519 key pair
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    # Get the raw bytes (32 bytes each for ED25519)
    priv_bytes = private_key.private_bytes_raw()
    pub_bytes = public_key.public_bytes_raw()

    # Encode as base64
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()
    
    print("\nGenerated valid 32-byte ED25519 keys:")
    print("=" * 50)
    print(f"ED25519_PRIVATE_KEY_B64={priv_b64}")
    print(f"REVIEWER_PUBKEY_B64={pub_b64}")
    print("=" * 50)
    
    # Verify lengths
    print(f"\nVerification:")
    print(f"Private key length: {len(priv_bytes)} bytes (should be 32)")
    print(f"Public key length: {len(pub_bytes)} bytes (should be 32)")
    
    if len(priv_bytes) == 32 and len(pub_bytes) == 32:
        print("✓ Both keys are valid 32-byte ED25519 keys")
        return priv_b64, pub_b64
    else:
        print("✗ Keys are not valid - incorrect lengths")
        return None, None

def instructions():
    """Provide instructions for updating the .env file"""
    print("\n" + "=" * 50)
    print("INSTRUCTIONS TO UPDATE YOUR .ENV FILE:")
    print("=" * 50)
    print("1. Open your .env file in a text editor")
    print("2. Find these lines:")
    print("   ED25519_PRIVATE_KEY_B64=...")
    print("   REVIEWER_PUBKEY_B64=...")
    print("3. Replace them with the generated keys above")
    print("4. Save the file")
    print("5. Restart your server")

if __name__ == "__main__":
    priv_key, pub_key = generate_valid_ed25519_keys()
    if priv_key and pub_key:
        instructions()