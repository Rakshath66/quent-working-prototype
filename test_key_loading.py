#!/usr/bin/env python3
"""
Test key loading after generating new keys
"""
import os
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def test_key_loading():
    """Test if keys can be loaded successfully"""
    print("Testing key loading...")
    
    try:
        from engine.crypto import load_ed25519_keys_from_env
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        
        print(f"✓ Keys loaded successfully!")
        print(f"  Key ID: {key_id}")
        print(f"  Private key loaded: {private_key is not None}")
        print(f"  Public key present: {pubkey_b64 is not None}")
        
        if private_key:
            print(f"  Private key type: {type(private_key)}")
            
        if pubkey_b64:
            print(f"  Public key length: {len(pubkey_b64)} characters")
            print(f"  Public key preview: {pubkey_b64[:30]}...")
            
        return True
    except Exception as e:
        print(f"✗ Error loading keys: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_signing():
    """Test signing functionality"""
    print("\nTesting signing functionality...")
    
    try:
        from engine.crypto import load_ed25519_keys_from_env, sign_payload
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        
        if private_key is None:
            print("✗ No private key available for signing")
            return False
            
        # Test signing a simple payload
        test_payload = b"test payload for signing"
        signature_b64 = sign_payload(test_payload, private_key)
        
        print(f"✓ Signing successful!")
        print(f"  Signature length: {len(signature_b64)} characters")
        print(f"  Signature preview: {signature_b64[:30]}...")
        
        return True
    except Exception as e:
        print(f"✗ Error during signing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Running key loading and signing tests...\n")
    
    key_success = test_key_loading()
    sign_success = test_signing()
    
    if key_success and sign_success:
        print("\n" + "="*50)
        print("✓ ALL TESTS PASSED")
        print("Keys are properly configured and signing works!")
        print("="*50)
        sys.exit(0)
    else:
        print("\n" + "="*50)
        print("✗ TESTS FAILED")
        print("There are issues with key configuration or signing")
        print("="*50)
        sys.exit(1)