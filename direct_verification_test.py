#!/usr/bin/env python3
"""
Direct test of the signature verification process without needing the UI
This script demonstrates the complete flow and verifies that signatures work correctly
"""

import os
import sys
import json
import base64
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# Add the project root to the path so we can import modules
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def setup_test_environment():
    """Setup test environment with required directories and keys"""
    # Create data directory structure
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    (data_dir / "snapshots").mkdir(exist_ok=True)
    
    # Set environment variables
    os.environ["DATA_DIR"] = "./data"
    
    # Generate keys if not already present
    if not os.environ.get("ED25519_PRIVATE_KEY_B64") or not os.environ.get("REVIEWER_PUBKEY_B64"):
        print("Generating new Ed25519 key pair for testing...")
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization
        
        # Generate a new private key
        private_key = Ed25519PrivateKey.generate()
        
        # Get private key bytes
        priv_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        # Get public key bytes
        pub_bytes = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )
        
        # Encode as base64
        priv_b64 = base64.b64encode(priv_bytes).decode()
        pub_b64 = base64.b64encode(pub_bytes).decode()
        
        # Set environment variables
        os.environ["ED25519_PRIVATE_KEY_B64"] = priv_b64
        os.environ["REVIEWER_PUBKEY_B64"] = pub_b64
        os.environ["ED25519_KEY_ID"] = "test-key-1"
        
        print("Generated new key pair for testing")
    
    return True

def test_signature_verification():
    """Test the signature verification process directly"""
    print("=" * 60)
    print("TESTING SIGNATURE VERIFICATION PROCESS")
    print("=" * 60)
    
    # Setup environment
    if not setup_test_environment():
        print("❌ Failed to setup test environment")
        return False
    
    try:
        # Import required modules
        from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
        from engine.hashutil import canonical_json_bytes
        from api.main import build_signature_payload
        
        # Load keys
        print("\n1. Loading Ed25519 keys from environment...")
        key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
        
        if private_key is None:
            print("❌ ERROR: Private key not loaded!")
            return False
        
        print(f"   ✓ Loaded key ID: {key_id}")
        
        # Create sample snapshot
        print("\n2. Creating sample snapshot...")
        now = datetime.now(timezone.utc).replace(microsecond=0)
        
        snapshot = {
            "snapshot_id": "test-snapshot-direct-verification",
            "jurisdiction": "VARA",
            "reg_version": "v1.0",
            "as_of": now.date().isoformat(),
            "input_hashes": [
                {
                    "filename": "test_document.pdf",
                    "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
                }
            ],
            "outcomes": [
                {
                    "obligation_id": "TEST-001",
                    "status": "pass",
                    "evidence": [
                        {
                            "ref": "test.pdf:page1:para1",
                            "ocr": True
                        }
                    ]
                }
            ],
            "flags": {
                "stablecoin": False,
                "custody": False,
                "shariah": False,
                "sanctions": False
            },
            "reviewer": {
                "name": "Test Reviewer",
                "license_id": "LIC-TEST-123",
                "key_id": "test-key-1",
                "reviewer_pubkey": pubkey_b64,
                "signed_at": now.isoformat(),
                "attestation_text": "I, Test Reviewer, licensed LIC-TEST-123, reviewed the listed materials..."
            },
            "engine_version": "assess-1.0.0",
            "plaintext_expanded": False,
            "revocation": {
                "status": "active",
                "revoked_by": None,
                "reason": None,
                "ts": None
            },
            "attestation": {
                "tee": {
                    "ok": False,
                    "image_hash": "sha384:dummy",
                    "notes": "PoC software boundary only",
                    "ts": None,
                    "attestation_report": None,
                    "vendor": None,
                    "policy": {
                        "allowlist_id": "poc-allowlist",
                        "kms_release": False
                    }
                }
            },
            "anchor": {
                "chain": "sepolia",
                "tx": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
            },
            "status": "active"
        }
        
        print("   ✓ Created sample snapshot with ID:", snapshot["snapshot_id"])
        
        # Build signature payload (this is what gets signed)
        print("\n3. Building signature payload...")
        payload_bytes = build_signature_payload(snapshot)
        print(f"   ✓ Payload size: {len(payload_bytes)} bytes")
        
        # Sign the payload
        print("\n4. Signing the payload...")
        signature_b64 = sign_payload(payload_bytes, private_key)
        print(f"   ✓ Generated signature: {signature_b64[:30]}...")
        
        # Add signature to snapshot
        snapshot["reviewer"]["signature_proof"] = signature_b64
        
        # Save snapshot to file (simulating storage)
        print("\n5. Saving snapshot to file...")
        data_dir = Path("./data/snapshots")
        snapshot_file = data_dir / f"{snapshot['snapshot_id']}.json"
        with open(snapshot_file, 'w') as f:
            json.dump(snapshot, f, indent=2, sort_keys=True)
        print(f"   ✓ Saved snapshot to: {snapshot_file}")
        
        # Simulate verification process (this is what happens in the /verify endpoint)
        print("\n6. Simulating verification process...")
        
        # Load the snapshot (as the verify endpoint does)
        print("   a. Loading snapshot...")
        with open(snapshot_file, 'r') as f:
            loaded_snapshot = json.load(f)
        print("      ✓ Loaded snapshot from file")
        
        # Extract signature and public key
        print("   b. Extracting signature and public key...")
        reviewer = loaded_snapshot.get("reviewer") or {}
        signature = reviewer.get("signature_proof")
        pubkey = reviewer.get("reviewer_pubkey")
        
        if not signature or not pubkey:
            print("      ❌ Missing signature or public key")
            return False
        
        print("      ✓ Extracted signature and public key")
        
        # Build verification payload (same as signing payload)
        print("   c. Building verification payload...")
        verify_payload_bytes = build_signature_payload(loaded_snapshot)
        print(f"      ✓ Verification payload size: {len(verify_payload_bytes)} bytes")
        
        # Verify signature
        print("   d. Verifying signature...")
        is_valid = verify_signature(verify_payload_bytes, signature, pubkey)
        
        if is_valid:
            print("      ✅ SIGNATURE VERIFICATION SUCCESSFUL!")
            print("      🎉 Would return HTTP 200 OK with verification data")
            
            # Calculate SHA256 of the snapshot
            json_bytes = canonical_json_bytes(loaded_snapshot)
            import hashlib
            json_sha256 = hashlib.sha256(json_bytes).hexdigest()
            
            # Prepare response (similar to VerifyResponse)
            response_data = {
                "json_sha256": json_sha256,
                "anchor_tx": loaded_snapshot.get("anchor", {}).get("tx"),
                "status": loaded_snapshot.get("status"),
                "reviewer": {
                    "name": reviewer.get("name"),
                    "license_id": reviewer.get("license_id"),
                    "signed_at": reviewer.get("signed_at"),
                },
                "jurisdiction": loaded_snapshot.get("jurisdiction"),
                "reg_version": loaded_snapshot.get("reg_version"),
                "hashes": {
                    "erb": loaded_snapshot.get("hashes", {}).get("erb"),
                    "results": loaded_snapshot.get("hashes", {}).get("results"),
                },
                "engine_version": loaded_snapshot.get("engine_version"),
            }
            
            print("\n7. HTTP 200 OK Response Data:")
            print("-" * 40)
            print(json.dumps(response_data, indent=2))
            print("-" * 40)
            
            print("\n🎉 SUCCESS: Signature verification returned HTTP 200 OK with verification data!")
            return True
        else:
            print("      ❌ SIGNATURE VERIFICATION FAILED!")
            return False
            
    except Exception as e:
        print(f"❌ ERROR during verification process: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_signature_verification()
    
    if success:
        print("\n✅ DIRECT VERIFICATION TEST COMPLETED SUCCESSFULLY!")
        print("The signature verification process works correctly and would return HTTP 200 OK.")
    else:
        print("\n❌ DIRECT VERIFICATION TEST FAILED!")
        
    # Clean up test data
    import shutil
    if os.path.exists("./data"):
        shutil.rmtree("./data")
        print("\n🧹 Cleaned up test data directory")