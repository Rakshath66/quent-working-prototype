import base64
import os
from cryptography.hazmat.primitives.asymmetric import ed25519

def generate_and_save_keys():
    # Generate a proper ED25519 key pair
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()

    # Get the raw bytes (32 bytes each for ED25519)
    priv_bytes = private_key.private_bytes_raw()
    pub_bytes = public_key.public_bytes_raw()

    # Encode as base64
    priv_b64 = base64.b64encode(priv_bytes).decode()
    pub_b64 = base64.b64encode(pub_bytes).decode()

    # Read the current .env file
    with open('.env', 'r') as f:
        lines = f.readlines()

    # Update the ED25519 keys in the .env file
    with open('.env', 'w') as f:
        for line in lines:
            if line.startswith('ED25519_PRIVATE_KEY_B64='):
                f.write(f'ED25519_PRIVATE_KEY_B64={priv_b64}\n')
            elif line.startswith('ED25519_KEY_ID='):
                f.write('ED25519_KEY_ID=test-key-id\n')
            elif line.startswith('REVIEWER_PUBKEY_B64='):
                f.write(f'REVIEWER_PUBKEY_B64={pub_b64}\n')
            else:
                f.write(line)

    print(f'Successfully updated .env file with valid 32-byte ED25519 keys:')
    print(f'Private key (32 bytes): {priv_b64}')
    print(f'Public key (32 bytes): {pub_b64}')
    print(f'Key ID: test-key-id')
    
    # Verify lengths
    print(f'Verification - Private key length: {len(priv_bytes)} bytes')
    print(f'Verification - Public key length: {len(pub_bytes)} bytes')

if __name__ == "__main__":
    generate_and_save_keys()