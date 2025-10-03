#!/usr/bin/env python3
"""
Test if the ED25519 keys are now valid
"""
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def test_keys():
    """Test if ED25519 keys are valid"""
    print("Testing ED25519 keys from .env file...")
    
    # Get environment variables
    priv_b64 = os.environ.get('ED25519_PRIVATE_KEY_B64')
    pub_b64 = os.environ.get('REVIEWER_PUBKEY_B64')
    key_id = os.environ.get('ED25519_KEY_ID')
    
    print(f"Key ID: {key_id}")
    print(f"Private key: {priv_b64}")
    print(f"Public key: {pub_b64}")
    
    if not priv_b64:
        print("ERROR: ED25519_PRIVATE_KEY_B64 not set")
        return False
        
    if not pub_b64:
        print("ERROR: REVIEWER_PUBKEY_B64 not set")
        return False
    
    # Test loading private key
    try:
        import base64
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        
        # Decode private key
        priv_bytes = base64.b64decode(priv_b64)
        print(f"Private key bytes length: {len(priv_bytes)} bytes")
        
        if len(priv_bytes) != 32:
            print(f"ERROR: Private key must be 32 bytes, got {len(priv_bytes)} bytes")
            return False
            
        # Load private key
        private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
        print("✓ Private key loaded successfully")
        
        # Test loading public key
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        pub_bytes = base64.b64decode(pub_b64)
        print(f"Public key bytes length: {len(pub_bytes)} bytes")
        
        public_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
        print("✓ Public key loaded successfully")
        
        # Test signing and verification
        test_data = b"test data for signing"
        signature = private_key.sign(test_data)
        print("✓ Signing successful")
        
        # Test verification
        public_key.verify(signature, test_data)
        print("✓ Verification successful")
        
        print("\n" + "="*50)
        print("✓ ALL KEY TESTS PASSED")
        print("ED25519 keys are valid 32-byte keys!")
        print("="*50)
        return True
        
    except Exception as e:
        print(f"✗ Error with ED25519 keys: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_keys()
    sys.exit(0 if success else 1)