#!/usr/bin/env python3
"""
Simple key validation script
"""

import base64
import os
import sys

# Add project directory to path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def validate_key_from_file():
    """Validate the key from the .env file"""
    print("=== Validating Keys from .env File ===")
    
    # Read .env file directly
    try:
        with open('.env', 'r') as f:
            content = f.read()
        
        print("File read successfully")
        
        # Extract the private key
        lines = content.split('\n')
        priv_key_line = None
        for line in lines:
            if line.startswith('ED25519_PRIVATE_KEY_B64='):
                priv_key_line = line
                break
        
        if priv_key_line:
            priv_key_b64 = priv_key_line.split('=', 1)[1]
            print(f"Found private key: {priv_key_b64[:20]}...")
            
            # Decode and check
            try:
                priv_bytes = base64.b64decode(priv_key_b64)
                print(f"Private key length: {len(priv_bytes)} bytes")
                
                if len(priv_bytes) == 32:
                    print("SUCCESS: Private key is valid (32 bytes)")
                    
                    # Try to load it
                    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
                    try:
                        private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
                        print("SUCCESS: Private key loads correctly")
                        
                        # Test signing
                        test_data = b"test signing data"
                        signature = private_key.sign(test_data)
                        print(f"SUCCESS: Signing works (signature: {len(signature)} bytes)")
                        return True
                        
                    except Exception as e:
                        print(f"ERROR: Failed to load private key: {e}")
                        return False
                else:
                    print(f"ERROR: Private key is {len(priv_bytes)} bytes, should be 32")
                    return False
                    
            except Exception as e:
                print(f"ERROR: Failed to decode private key: {e}")
                return False
        else:
            print("ERROR: Could not find ED25519_PRIVATE_KEY_B64 in .env file")
            return False
            
    except Exception as e:
        print(f"ERROR: Failed to read .env file: {e}")
        return False

if __name__ == "__main__":
    validate_key_from_file()