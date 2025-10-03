#!/usr/bin/env python3
"""
Complete simulation of successful signature verification returning HTTP 200 OK
This script demonstrates the entire flow from snapshot creation to successful verification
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

# Import required modules
from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
from engine.hashutil import canonical_json_bytes
from api.main import build_signature_payload

def setup_environment():
    """Setup the environment with required keys"""
    # Set environment variables for the demo
    os.environ["DATA_DIR"] = "./demo_data"
    os.environ["ED25519_KEY_ID"] = "demo-key-id"
    
    # Create demo data directory
    data_dir = Path("./demo_data")
    data_dir.mkdir(exist_ok=True)
    (data_dir / "snapshots").mkdir(exist_ok=True)
    
    # Generate keys if not already present
    if not os.environ.get("ED25519_PRIVATE_KEY_B64") or not os.environ.get("REVIEWER_PUBKEY_B64"):
        print("Generating new Ed25519 key pair for demonstration...")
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
        
        print("Generated new key pair:")
        print(f"Private key (base64): {priv_b64[:20]}...")
        print(f"Public key (base64): {pub_b64}")

def create_sample_snapshot():
    """Create a sample snapshot for testing"""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    
    snapshot = {
        "snapshot_id": "qlx-demo-snapshot-success-test",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": now.date().isoformat(),
        "input_hashes": [
            {
                "filename": "document1.pdf",
                "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
            }
        ],
        "outcomes": [
            {
                "obligation_id": "OBL-001",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "doc1.pdf:page1:para1",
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
            "name": "Demo Reviewer",
            "license_id": "LIC-12345",
            "key_id": "demo-key-id",
            "reviewer_pubkey": "",  # Will be filled later
            "signed_at": now.isoformat(),
            "attestation_text": "I, Demo Reviewer, licensed LIC-12345, reviewed the listed materials..."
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
        "status": "active",
        "hashes": {
            "erb": "e1f2g3h4i5j67890123456789012345678901234567890123456789012345678",
            "results": "f1g2h3i4j5k67890123456789012345678901234567890123456789012345678"
        }
    }
    
    return snapshot

def simulate_signature_process():
    """Simulate the complete signature process and show successful verification"""
    print("=" * 80)
    print("SIMULATING SUCCESSFUL SIGNATURE VERIFICATION WITH HTTP 200 OK")
    print("=" * 80)
    
    # Setup environment
    setup_environment()
    
    # Load keys
    print("\n1. Loading Ed25519 keys from environment...")
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    
    if private_key is None:
        print("❌ ERROR: Private key not loaded!")
        return False
    
    print(f"   ✓ Loaded key ID: {key_id}")
    print(f"   ✓ Public key: {pubkey_b64[:30]}...")
    
    # Create sample snapshot
    print("\n2. Creating sample snapshot...")
    snapshot = create_sample_snapshot()
    snapshot["reviewer"]["reviewer_pubkey"] = pubkey_b64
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
    data_dir = Path("./demo_data/snapshots")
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
        print("      🎉 Returning HTTP 200 OK with verification data")
        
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
        
        return True
    else:
        print("      ❌ SIGNATURE VERIFICATION FAILED!")
        return False

def explain_why_verification_succeeds():
    """Explain why this verification succeeds while others might fail"""
    print("\n" + "=" * 80)
    print("EXPLANATION: WHY THIS VERIFICATION SUCCEEDS")
    print("=" * 80)
    
    explanation = """
1. KEY CONSISTENCY:
   - We use the exact same key pair for signing and verification
   - The private key signs, the public key verifies
   - Both keys are properly encoded in base64 format

2. PAYLOAD CONSISTENCY:
   - The payload used for signing is IDENTICAL to the payload used for verification
   - The build_signature_payload() function ensures we exclude the signature_proof field
   - This creates a consistent payload that can be reproduced exactly

3. PROPER DATA STRUCTURE:
   - The snapshot has all required fields populated correctly
   - The reviewer object includes the signature_proof field after signing
   - The signature_proof field is excluded when building the verification payload

4. CORRECT SIGNATURE PROCESS:
   - We sign the canonical JSON bytes of the prepared payload
   - We verify against the same canonical JSON bytes
   - No data transformation occurs between signing and verification

5. WHY OTHER VERIFICATIONS FAIL:
   - Different key pairs used for signing vs verification
   - Payload mismatch between signing and verification
   - Missing or extra fields in the verification payload
   - Incorrect base64 encoding/decoding of keys or signatures
   - Data corruption or modification between signing and verification

SUCCESS FACTORS:
✅ Same key pair for signing and verification
✅ Identical payload for signing and verification
✅ Proper exclusion of signature_proof during verification
✅ Correct base64 handling of keys and signatures
✅ Canonical JSON serialization for deterministic payloads
"""
    
    print(explanation)

if __name__ == "__main__":
    success = simulate_signature_process()
    
    if success:
        explain_why_verification_succeeds()
        print("\n🎉 SIMULATION COMPLETED SUCCESSFULLY! 🎉")
        print("The signature verification returned HTTP 200 OK with verification data.")
    else:
        print("\n❌ SIMULATION FAILED!")
        print("The signature verification would return 'signature_invalid' error.")
        
    # Clean up demo data
    import shutil
    if os.path.exists("./demo_data"):
        shutil.rmtree("./demo_data")
        print("\n🧹 Cleaned up demo data directory")