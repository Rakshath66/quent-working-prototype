#!/usr/bin/env python3
"""
Test script to generate and validate ED25519 keys
"""

import base64
import os
import sys

# Add project directory to path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def generate_and_test_keys():
    """Generate new keys and test them"""
    print("=== Generating and Testing ED25519 Keys ===")
    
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
        
        print(f"Generated keys:")
        print(f"Private key: {priv_b64}")
        print(f"Public key: {pub_b64}")
        
        # Test decoding
        decoded_priv = base64.b64decode(priv_b64)
        decoded_pub = base64.b64decode(pub_b64)
        
        print(f"Private key length: {len(decoded_priv)} bytes")
        print(f"Public key length: {len(decoded_pub)} bytes")
        
        if len(decoded_priv) == 32 and len(decoded_pub) == 32:
            print("SUCCESS: Both keys are valid 32-byte ED25519 keys")
            
            # Test loading
            try:
                loaded_priv_key = ed25519.Ed25519PrivateKey.from_private_bytes(decoded_priv)
                print("SUCCESS: Private key loads correctly")
                
                # Test signing
                test_data = b"test data for signing"
                signature = loaded_priv_key.sign(test_data)
                print(f"SUCCESS: Signing works (signature length: {len(signature)} bytes)")
                
                return priv_b64, pub_b64
            except Exception as e:
                print(f"ERROR: Failed to load or use keys: {e}")
                return None, None
        else:
            print("ERROR: Keys are not 32 bytes")
            return None, None
            
    except Exception as e:
        print(f"ERROR: Failed to generate keys: {e}")
        import traceback
        traceback.print_exc()
        return None, None

if __name__ == "__main__":
    priv_key, pub_key = generate_and_test_keys()
    if priv_key and pub_key:
        print(f"\nUse these keys in your .env file:")
        print(f"ED25519_PRIVATE_KEY_B64={priv_key}")
        print(f"REVIEWER_PUBKEY_B64={pub_key}")