import base64
import os
from cryptography.hazmat.primitives.asymmetric import ed25519

def generate_ed25519_keys():
    # Generate a proper ED25519 key pair
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    # Get the raw bytes (32 bytes each for ED25519)
    priv_bytes = private_key.private_bytes_raw()
    pub_bytes = public_key.public_bytes_raw()

    # Encode as base64
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()

    print(f"Generated valid ED25519 keys:")
    print(f"Private key (32 bytes): {priv_b64}")
    print(f"Public key (32 bytes): {pub_b64}")
    print(f"Key ID: test-key-id")
    
    # Verify lengths
    print(f"Private key length: {len(priv_bytes)} bytes")
    print(f"Public key length: {len(pub_bytes)} bytes")
    
    return priv_b64, pub_b64

if __name__ == "__main__":
    generate_ed25519_keys()