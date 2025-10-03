#!/usr/bin/env python3

import base64
import os
from cryptography.hazmat.primitives.asymmetric import ed25519

def main():
    print("Generating valid 32-byte ED25519 key pair...")
    
    # Generate a proper ED25519 key pair
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    # Get the raw bytes (32 bytes each for ED25519)
    priv_bytes = private_key.private_bytes_raw()
    pub_bytes = public_key.public_bytes_raw()

    print(f"Private key bytes length: {len(priv_bytes)}")
    print(f"Public key bytes length: {len(pub_bytes)}")

    # Verify they are 32 bytes
    if len(priv_bytes) != 32 or len(pub_bytes) != 32:
        raise ValueError(f"Invalid key lengths: private={len(priv_bytes)}, public={len(pub_bytes)}")

    # Encode as base64
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()

    print("Generated valid 32-byte ED25519 keys:")
    print(f"Private key: {priv_b64}")
    print(f"Public key: {pub_b64}")

    # Read the current .env file
    env_file = ".env"
    with open(env_file, "r") as f:
        lines = f.readlines()

    # Update the ED25519 keys in the .env file
    updated_lines = []
    for line in lines:
        if line.startswith("ED25519_PRIVATE_KEY_B64="):
            updated_lines.append(f"ED25519_PRIVATE_KEY_B64={priv_b64}\n")
        elif line.startswith("REVIEWER_PUBKEY_B64="):
            updated_lines.append(f"REVIEWER_PUBKEY_B64={pub_b64}\n")
        elif line.startswith("ED25519_KEY_ID="):
            updated_lines.append("ED25519_KEY_ID=test-key-id\n")
        else:
            updated_lines.append(line)

    # Write the updated content back to the .env file
    with open(env_file, "w") as f:
        f.writelines(updated_lines)

    print("Successfully updated .env file with valid 32-byte ED25519 keys")
    print("You can now restart your server and try the signing process again")

if __name__ == "__main__":
    main()