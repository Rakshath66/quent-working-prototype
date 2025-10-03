#!/usr/bin/env python3
"""
Test script to verify that the new ED25519 keys in .env file are valid
"""

import os
import sys
import base64

# Add the project directory to the Python path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def test_new_keys():
    """Test that the new keys are valid"""
    print("=== Testing New ED25519 Keys ===")
    
    # Load environment variables from .env file
    from dotenv import load_dotenv
    load_dotenv()
    
    priv_key_b64 = os.environ.get('ED25519_PRIVATE_KEY_B64')
    pub_key_b64 = os.environ.get('REVIEWER_PUBKEY_B64')
    key_id = os.environ.get('ED25519_KEY_ID')
    
    print(f"Key ID: {key_id}")
    print(f"Private key (base64): {priv_key_b64}")
    print(f"Public key (base64): {pub_key_b64}")
    
    if priv_key_b64:
        try:
            priv_bytes = base64.b64decode(priv_key_b64)
            print(f"Private key length: {len(priv_bytes)} bytes")
            
            if len(priv_bytes) == 32:
                print("✓ Private key is valid (32 bytes)")
                
                # Test loading the key
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
                try:
                    private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
                    print("✓ Private key loads successfully")
                    
                    # Test signing
                    test_data = b"test data for signing"
                    signature = private_key.sign(test_data)
                    print(f"✓ Signing works (signature length: {len(signature)} bytes)")
                    
                except Exception as e:
                    print(f"✗ Error loading private key: {e}")
            else:
                print(f"✗ Private key is invalid ({len(priv_bytes)} bytes, should be 32)")
                
        except Exception as e:
            print(f"✗ Error decoding private key: {e}")
    
    if pub_key_b64:
        try:
            pub_bytes = base64.b64decode(pub_key_b64)
            print(f"Public key length: {len(pub_bytes)} bytes")
            
            if len(pub_bytes) == 32:
                print("✓ Public key is valid (32 bytes)")
            else:
                print(f"✗ Public key is invalid ({len(pub_bytes)} bytes, should be 32)")
                
        except Exception as e:
            print(f"✗ Error decoding public key: {e}")

if __name__ == "__main__":
    test_new_keys()