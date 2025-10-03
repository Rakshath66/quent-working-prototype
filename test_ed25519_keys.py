#!/usr/bin/env python3
"""
Test script to verify that the ED25519 keys are working correctly
"""

import os
import sys
import base64

# Add the project directory to the Python path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

# Set environment variables
os.environ['PORT'] = '8001'
os.environ['DATA_DIR'] = './data'
os.environ['ED25519_PRIVATE_KEY_B64'] = 'Q6GJh3zP8p2S1q8L9wW4eR7tY3uI6oP5aB2cD9fE1gH5iJ8kL3mN7oP4qR6s'
os.environ['ED25519_KEY_ID'] = 'test-key-id'
os.environ['REVIEWER_PUBKEY_B64'] = '969T30Ox1hfXoXmLWfSU3m7eEnI7UDfUfRjetH25m9k='

def test_ed25519_keys():
    """Test that ED25519 keys can be loaded successfully"""
    print("Testing ED25519 key loading...")
    
    try:
        from engine.crypto import load_ed25519_keys_from_env
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        
        print("SUCCESS: ED25519 keys loaded successfully")
        print(f"Key ID: {key_id}")
        print(f"Private key loaded: {private_key is not None}")
        print(f"Public key: {pubkey_b64}")
        
        # Test signing functionality
        if private_key:
            from engine.crypto import sign_payload
            test_payload = b"test data for signing"
            signature = sign_payload(test_payload, private_key)
            print(f"SUCCESS: Signing test passed, signature length: {len(signature)}")
            
        return True
        
    except Exception as e:
        print(f"ERROR: Failed to load ED25519 keys: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_key_lengths():
    """Verify that the keys have the correct lengths"""
    print("\nTesting key lengths...")
    
    priv_key_b64 = os.environ['ED25519_PRIVATE_KEY_B64']
    pub_key_b64 = os.environ['REVIEWER_PUBKEY_B64']
    
    try:
        priv_bytes = base64.b64decode(priv_key_b64)
        pub_bytes = base64.b64decode(pub_key_b64)
        
        print(f"Private key length: {len(priv_bytes)} bytes")
        print(f"Public key length: {len(pub_bytes)} bytes")
        
        if len(priv_bytes) == 32 and len(pub_bytes) == 32:
            print("SUCCESS: Both keys have correct lengths (32 bytes)")
            return True
        else:
            print("ERROR: Keys do not have correct lengths")
            return False
            
    except Exception as e:
        print(f"ERROR: Failed to decode keys: {e}")
        return False

if __name__ == "__main__":
    print("=== ED25519 Key Verification Test ===")
    
    # Test key lengths
    length_test_passed = test_key_lengths()
    
    # Test key loading
    loading_test_passed = test_ed25519_keys()
    
    if length_test_passed and loading_test_passed:
        print("\n=== ALL TESTS PASSED ===")
        print("The ED25519 keys are correctly configured and working.")
    else:
        print("\n=== TESTS FAILED ===")
        print("There are issues with the ED25519 key configuration.")