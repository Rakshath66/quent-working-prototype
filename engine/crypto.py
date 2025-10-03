# engine/crypto.py
from __future__ import annotations

import base64
import os
from typing import Tuple

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey  # ← Added Ed25519PublicKey
from fastapi import HTTPException


def load_ed25519_keys_from_env() -> Tuple[str, Ed25519PrivateKey | None, str | None]:
    """Load ED25519 keys from environment variables."""
    print("=== LOAD_ED25519_KEYS_FROM_ENV CALLED ===")
    key_id = os.environ.get("ED25519_KEY_ID")
    priv_b64 = os.environ.get("ED25519_PRIVATE_KEY_B64")
    pub_b64 = os.environ.get("REVIEWER_PUBKEY_B64")
    
    print(f"Key ID from env: {key_id}")
    print(f"Private key from env: {priv_b64}")
    print(f"Public key from env: {pub_b64}")

    private_key = None
    if priv_b64:
        print(f"Attempting to load private key...")
        try:
            print(f"Decoding private key base64...")
            priv_bytes = base64.b64decode(priv_b64)
            print(f"Private key bytes length: {len(priv_bytes)}")
            print(f"Private key bytes (first 35): {priv_bytes[:35]}")
            print(f"Private key bytes (hex): {priv_bytes.hex()}")
            
            # Additional debugging
            print(f"Base64 decoded length: {len(priv_b64)} characters")
            print(f"Expected 32 bytes, got {len(priv_bytes)} bytes")
            
            if len(priv_bytes) != 32:
                print(f"ERROR: Private key length is {len(priv_bytes)} bytes, expected 32 bytes")
                raise ValueError(f"An Ed25519 private key is 32 bytes long, got {len(priv_bytes)} bytes")
                
            print(f"Loading Ed25519 private key from bytes...")
            private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
            print(f"Private key loaded successfully: {private_key}")
        except Exception as exc:  # pragma: no cover - config dependent
            print(f"ERROR loading private key: {exc}")
            print(f"Exception type: {type(exc)}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="invalid_ed25519_private_key") from exc

    return key_id, private_key, pub_b64


def sign_payload(payload: bytes, private_key: Ed25519PrivateKey) -> str:
    print(f"=== SIGN_PAYLOAD CALLED ===")
    print(f"Payload size: {len(payload)} bytes")
    print(f"Payload hash: {hash(payload)}")
    print(f"Private key type: {type(private_key)}")
    
    print(f"Signing payload...")
    signature = private_key.sign(payload)
    print(f"Signature generated, size: {len(signature)} bytes")
    
    print(f"Encoding signature as base64...")
    signature_b64 = base64.b64encode(signature).decode()
    print(f"Base64 signature length: {len(signature_b64)} characters")
    
    return signature_b64


def verify_signature(payload: bytes, signature_b64: str, pubkey_b64: str) -> bool:
    """Verify an Ed25519 signature with enhanced debugging."""
    print(f"=== VERIFY_SIGNATURE CALLED ===")
    print(f"Payload size: {len(payload)} bytes")
    print(f"Payload hash: {hash(payload)}")
    print(f"Signature B64 length: {len(signature_b64)} characters")
    print(f"Public key B64 length: {len(pubkey_b64)} characters")
    
    try:
        print("Decoding signature from base64...")
        signature = base64.b64decode(signature_b64)
        print(f"Signature bytes length: {len(signature)}")
        
        print("Decoding public key from base64...")
        pubkey_bytes = base64.b64decode(pubkey_b64)
        print(f"Public key bytes length: {len(pubkey_bytes)}")
        
        print("Creating Ed25519PublicKey from bytes...")
        pub = Ed25519PublicKey.from_public_bytes(pubkey_bytes)
        print(f"Public key object created: {type(pub)}")
        
        print("Verifying signature...")
        pub.verify(signature, payload)
        print("Signature verification PASSED")
        return True
    except Exception as e:
        print(f"Signature verification FAILED: {e}")
        print(f"Exception type: {type(e)}")
        return False