#!/usr/bin/env python3
"""
Direct verification of signature issue
"""

import os
import sys
import json
import base64
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def verify_signature_directly():
    """Directly verify the signature issue"""
    print("=== DIRECT SIGNATURE VERIFICATION ===")
    
    try:
        # Import required modules
        from engine.crypto import load_ed25519_keys_from_env, verify_signature
        from api.main import build_signature_payload, load_snapshot
        from engine.hashutil import sha256_hex
        
        # Load keys
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        if private_key is None:
            print("ERROR: Private key not available")
            return False
            
        print(f"Using key ID: {key_id}")
        print(f"Public key: {pubkey_b64[:20]}...")
        
        # Check if there are any existing snapshots
        snapshots_dir = Path("data/snapshots")
        if not snapshots_dir.exists():
            print("No snapshots directory found")
            return False
            
        snapshot_files = list(snapshots_dir.glob("*.json"))
        if not snapshot_files:
            print("No snapshot files found")
            return False
            
        print(f"Found {len(snapshot_files)} snapshot(s)")
        
        # Try to verify each snapshot
        for snapshot_file in snapshot_files:
            print(f"\nChecking snapshot: {snapshot_file.name}")
            
            try:
                # Load snapshot
                snapshot = load_snapshot(snapshot_file.stem)
                
                # Check if it has a reviewer and signature
                reviewer = snapshot.get("reviewer")
                if not reviewer:
                    print("  No reviewer found")
                    continue
                    
                signature = reviewer.get("signature_proof")
                if not signature:
                    print("  No signature found")
                    continue
                    
                pubkey = reviewer.get("reviewer_pubkey")
                if not pubkey:
                    print("  No public key in reviewer")
                    continue
                    
                print(f"  Signature: {signature[:20]}...")
                print(f"  Status: {snapshot.get('status', 'unknown')}")
                
                # Build verification payload
                payload_bytes = build_signature_payload(snapshot)
                payload_hash = sha256_hex(payload_bytes).hexdigest()
                print(f"  Payload hash: {payload_hash[:16]}...")
                print(f"  Payload size: {len(payload_bytes)} bytes")
                
                # Verify signature
                print("  Verifying signature...")
                is_valid = verify_signature(payload_bytes, signature, pubkey)
                print(f"  Signature valid: {is_valid}")
                
                if not is_valid:
                    print("  *** SIGNATURE VERIFICATION FAILED ***")
                    # Additional debugging
                    try:
                        sig_bytes = base64.b64decode(signature)
                        print(f"    Signature bytes: {len(sig_bytes)} bytes")
                    except Exception as e:
                        print(f"    Error decoding signature: {e}")
                        
                    try:
                        pub_bytes = base64.b64decode(pubkey)
                        print(f"    Public key bytes: {len(pub_bytes)} bytes")
                    except Exception as e:
                        print(f"    Error decoding public key: {e}")
                        
                    # Check if keys match
                    if pubkey != pubkey_b64:
                        print("    WARNING: Public key in snapshot doesn't match environment key!")
                        print(f"    Snapshot key: {pubkey[:20]}...")
                        print(f"    Env key:      {pubkey_b64[:20]}...")
                
                return is_valid
                
            except Exception as e:
                print(f"  Error checking snapshot: {e}")
                import traceback
                traceback.print_exc()
                continue
                
        print("\nNo valid signed snapshots found to verify")
        return False
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_environment_keys():
    """Check that environment keys are properly set"""
    print("\n=== ENVIRONMENT KEY CHECK ===")
    
    private_key_b64 = os.environ.get("ED25519_PRIVATE_KEY_B64")
    public_key_b64 = os.environ.get("REVIEWER_PUBKEY_B64")
    
    print(f"Private key set: {private_key_b64 is not None and len(private_key_b64) > 0}")
    print(f"Public key set: {public_key_b64 is not None and len(public_key_b64) > 0}")
    
    if private_key_b64 and public_key_b64:
        try:
            priv_bytes = base64.b64decode(private_key_b64)
            pub_bytes = base64.b64decode(public_key_b64)
            print(f"Private key bytes: {len(priv_bytes)} bytes")
            print(f"Public key bytes: {len(pub_bytes)} bytes")
            return True
        except Exception as e:
            print(f"Error decoding keys: {e}")
            return False
    else:
        print("Keys not properly set in environment")
        return False

def main():
    print("Starting direct signature verification...")
    print("=" * 40)
    
    # Check environment
    env_ok = check_environment_keys()
    
    if not env_ok:
        print("\nEnvironment keys not properly configured")
        return False
    
    # Try to verify signatures
    verification_ok = verify_signature_directly()
    
    print("\n" + "=" * 40)
    print("VERIFICATION RESULT:")
    if verification_ok:
        print("✓ Signature verification PASSED")
    else:
        print("✗ Signature verification FAILED")
        print("\nThis means either:")
        print("1. The signature was tampered with")
        print("2. The snapshot was modified after signing")
        print("3. Different keys were used for signing and verification")
        print("4. There's an issue with the signature payload construction")
    
    return verification_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)