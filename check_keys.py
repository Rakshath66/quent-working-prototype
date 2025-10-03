#!/usr/bin/env python3
"""
Test script to check current ED25519 keys in .env file and verify their validity
"""

import os
import sys
import base64

# Add the project directory to the Python path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

def check_current_keys():
    """Check the current keys in the environment"""
    print("=== Current ED25519 Keys in Environment ===")
    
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
            print(f"Private key (hex): {priv_bytes.hex()}")
            
            if len(priv_bytes) == 32:
                print("✓ Private key is valid (32 bytes)")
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

def generate_new_keys():
    """Generate new valid ED25519 keys"""
    print("\n=== Generating New Valid ED25519 Keys ===")
    
    try:
        from cryptography.hazmat.primitives.asymmetric import ed25519
        
        # Generate a proper ED25519 key pair
        private_key = ed25519.Ed25519PrivateKey.generate()
        public_key = private_key.public_key()

        # Get the raw bytes (32 bytes each for ED25519)
        priv_bytes = private_key.private_bytes_raw()
        pub_bytes = public_key.public_bytes_raw()

        # Encode as base64
        priv_b64 = base64.b64encode(priv_bytes).decode()
        pub_b64 = base64.b64encode(pub_bytes).decode()
        
        print(f"New Private key (32 bytes): {priv_b64}")
        print(f"New Public key (32 bytes): {pub_b64}")
        print(f"Key ID: test-key-id")
        
        # Verify lengths
        print(f"Verification - Private key length: {len(priv_bytes)} bytes")
        print(f"Verification - Public key length: {len(pub_bytes)} bytes")
        
        return priv_b64, pub_b64
        
    except Exception as e:
        print(f"Error generating keys: {e}")
        import traceback
        traceback.print_exc()
        return None, None

if __name__ == "__main__":
    check_current_keys()
    generate_new_keys()