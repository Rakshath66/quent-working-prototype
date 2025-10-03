#!/usr/bin/env python3
import sys

# Write to a file instead of stdout
with open('test_output.txt', 'w') as f:
    f.write("Simple test output\n")
    f.write(f"Python version: {sys.version}\n")
    f.write("Test completed successfully\n")

print("Test completed - check test_output.txt")

# Add the project root to the path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

print("Environment variables loaded")
print(f"ED25519_PRIVATE_KEY_B64: {os.environ.get('ED25519_PRIVATE_KEY_B64')}")
print(f"REVIEWER_PUBKEY_B64: {os.environ.get('REVIEWER_PUBKEY_B64')}")

# Test importing modules
try:
    from engine.crypto import load_ed25519_keys_from_env
    print("Import successful")
    
    # Test loading keys
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    print(f"Key ID: {key_id}")
    print(f"Private key loaded: {private_key is not None}")
    print(f"Public key: {pubkey_b64}")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()