#!/usr/bin/env python3
"""
Direct test of crypto module with generated valid keys
"""

import os
import sys
import base64

# Add the project directory to the Python path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def test_crypto_with_valid_keys():
    """Test the crypto module with newly generated valid keys"""
    print("=== Testing Crypto Module with Valid Keys ===")
    
    # Generate new valid keys
    from cryptography.hazmat.primitives.asymmetric import ed25519
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    priv_bytes = private_key.private_bytes_raw()
    pub_bytes = public_key.public_bytes_raw()
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()
    
    print(f"Generated valid keys:")
    print(f"  Private key (32 bytes): {priv_b64}")
    print(f"  Public key (32 bytes): {pub_b64}")
    
    # Set environment variables
    os.environ['ED25519_PRIVATE_KEY_B64'] = priv_b64
    os.environ['REVIEWER_PUBKEY_B64'] = pub_b64
    os.environ['ED25519_KEY_ID'] = 'test-key-id'
    
    # Test loading through the crypto module
    try:
        from engine.crypto import load_ed25519_keys_from_env
        key_id, loaded_private_key, loaded_pubkey_b64 = load_ed25519_keys_from_env()
        
        print(f"Key loading result:")
        print(f"  Key ID: {key_id}")
        print(f"  Private key loaded: {loaded_private_key is not None}")
        print(f"  Public key: {loaded_pubkey_b64}")
        
        if loaded_private_key:
            print("SUCCESS: Keys loaded correctly through crypto module")
            
            # Test signing
            from engine.crypto import sign_payload
            test_data = b"test data for signing"
            signature = sign_payload(test_data, loaded_private_key)
            print(f"Signing test: SUCCESS (signature length: {len(signature)})")
            return True
        else:
            print("FAILED: Private key not loaded")
            return False
            
    except Exception as e:
        print(f"FAILED: Error loading keys - {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_crypto_with_valid_keys()