#!/usr/bin/env python3
"""
Test the current ED25519 keys in the .env file
"""
import os
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def test_keys():
    """Test if the current ED25519 keys are valid"""
    print("Testing current ED25519 keys...")
    
    # Check environment variables
    key_id = os.environ.get("ED25519_KEY_ID")
    priv_b64 = os.environ.get("ED25519_PRIVATE_KEY_B64")
    pub_b64 = os.environ.get("REVIEWER_PUBKEY_B64")
    
    print(f"ED25519_KEY_ID: {key_id}")
    print(f"ED25519_PRIVATE_KEY_B64: {bool(priv_b64)}")
    print(f"REVIEWER_PUBKEY_B64: {bool(pub_b64)}")
    
    if not priv_b64:
        print("ERROR: ED25519_PRIVATE_KEY_B64 is not set")
        return False
        
    if not pub_b64:
        print("ERROR: REVIEWER_PUBKEY_B64 is not set")
        return False
    
    # Try to load the keys
    try:
        from engine.crypto import load_ed25519_keys_from_env
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        print(f"Keys loaded successfully!")
        print(f"Key ID: {key_id}")
        print(f"Private key loaded: {private_key is not None}")
        print(f"Public key: {pubkey_b64[:30]}...")
        return True
    except Exception as e:
        print(f"ERROR loading keys: {e}")
        return False

if __name__ == "__main__":
    success = test_keys()
    if success:
        print("\n✓ Keys are valid")
        sys.exit(0)
    else:
        print("\n✗ Keys are invalid")
        sys.exit(1)