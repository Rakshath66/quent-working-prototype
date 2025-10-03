#!/usr/bin/env python3

import os
import sys
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

print("Environment variables:")
print(f"ED25519_PRIVATE_KEY_B64: {os.environ.get('ED25519_PRIVATE_KEY_B64', 'NOT SET')}")
print(f"REVIEWER_PUBKEY_B64: {os.environ.get('REVIEWER_PUBKEY_B64', 'NOT SET')}")

try:
    print("\nTesting imports...")
    from engine.crypto import load_ed25519_keys_from_env
    print("Import successful!")
    
    print("\nLoading keys...")
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    print(f"Key ID: {key_id}")
    print(f"Private key loaded: {private_key is not None}")
    print(f"Public key: {pubkey_b64}")
    
    if private_key is not None and pubkey_b64 is not None:
        print("\nKeys loaded successfully!")
        print("Signature system appears to be working correctly.")
    else:
        print("\nERROR: Keys not loaded properly!")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()