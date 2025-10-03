#!/usr/bin/env python3
"""
Debug script to identify the exact payload difference causing signature verification failure
"""

import os
import sys
import json
import copy
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set up environment
os.environ["DATA_DIR"] = "./data"

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified - exact copy of the function from main.py"""
    snapshot_copy = copy.deepcopy(snapshot)
    reviewer = snapshot_copy.get("reviewer") or {}
    # CRITICAL: Remove signature_proof to avoid circular dependency
    reviewer.pop("signature_proof", None)
    snapshot_copy["reviewer"] = reviewer
    # Also remove any temporary or runtime-only fields that shouldn't be signed
    snapshot_copy.pop("_last_verified", None)  # Remove any verification tracking
    return canonical_json_bytes(snapshot_copy)

def debug_payload_differences():
    """Debug the exact differences between signing and verification payloads"""
    print("Debugging payload differences...")
    
    # Create directories
    Path("./data/snapshots").mkdir(parents=True, exist_ok=True)
    
    # Create a test snapshot similar to what would be created by assess
    snapshot = {
        "snapshot_id": "debug-test-123",
        "jurisdiction": "VARA",
        "reg_version": "v1.0",
        "as_of": "2025-01-15",
        "input_hashes": [
            {
                "filename": "whitepaper.pdf",
                "sha256": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
            }
        ],
        "outcomes": [
            {
                "obligation_id": "VARA-001",
                "status": "pass",
                "evidence": [
                    {
                        "ref": "whitepaper.pdf:10-20",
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
        "reviewer": None,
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
            "tx": None
        },
        "status": "draft",
        "hashes": {
            "erb": "test-erb-hash-value",
            "results": "test-results-hash-value"
        }
    }
    
    print("1. Initial snapshot created")
    print(f"   Status: {snapshot['status']}")
    print(f"   Anchor: {snapshot['anchor']}")
    print(f"   Revocation: {snapshot['revocation']}")
    
    # Simulate what happens in the sign endpoint - BEFORE adding signature
    print("\n2. Simulating sign endpoint - BEFORE adding signature")
    
    # Add reviewer info (what happens in sign endpoint)
    snapshot["reviewer"] = {
        "name": "Debug Reviewer",
        "license_id": "DEBUG-LIC-123",
        "key_id": "test-key-1",
        "reviewer_pubkey": "test-pubkey-b64",
        "signed_at": "2025-01-15T10:00:00Z",
        "attestation_text": "Test attestation"
    }
    
    # Build signature payload (what happens in sign endpoint)
    signing_payload = build_signature_payload(snapshot)
    print(f"   Signing payload size: {len(signing_payload)} bytes")
    
    # Add signature (what happens in sign endpoint)
    snapshot["reviewer"]["signature_proof"] = "test-signature-b64"
    
    # Add other fields that get added in sign endpoint
    snapshot["anchor"] = {"chain": "sepolia", "tx": "0x" + "a" * 64}
    snapshot["status"] = "active"
    snapshot["revocation"] = {"status": "active", "revoked_by": None, "reason": None, "ts": None}
    
    print(f"   After adding signature - Status: {snapshot['status']}")
    print(f"   After adding signature - Anchor: {snapshot['anchor']}")
    print(f"   After adding signature - Revocation: {snapshot['revocation']}")
    print(f"   After adding signature - Has signature_proof: {'signature_proof' in snapshot['reviewer']}")
    
    # Save snapshot (what happens in sign endpoint)
    snapshot_file = Path("./data/snapshots") / f"{snapshot['snapshot_id']}.json"
    with open(snapshot_file, 'w') as f:
        json.dump(snapshot, f, indent=2)
    print(f"   Snapshot saved to {snapshot_file}")
    
    # Simulate what happens in verify endpoint
    print("\n3. Simulating verify endpoint")
    
    # Load snapshot (what happens in verify endpoint)
    with open(snapshot_file, 'r') as f:
        loaded_snapshot = json.load(f)
    
    print(f"   Loaded snapshot - Status: {loaded_snapshot['status']}")
    print(f"   Loaded snapshot - Anchor: {loaded_snapshot['anchor']}")
    print(f"   Loaded snapshot - Revocation: {loaded_snapshot['revocation']}")
    print(f"   Loaded snapshot - Has signature_proof: {'signature_proof' in loaded_snapshot['reviewer']}")
    
    # Build verification payload (what happens in verify endpoint)
    verify_payload = build_signature_payload(loaded_snapshot)
    print(f"   Verification payload size: {len(verify_payload)} bytes")
    
    # Compare payloads
    print("\n4. Comparing payloads")
    print(f"   Payloads match: {signing_payload == verify_payload}")
    print(f"   Size difference: {len(verify_payload) - len(signing_payload)} bytes")
    
    if signing_payload != verify_payload:
        print("   ❌ PAYLOADS DON'T MATCH - This is the root cause of the signature verification failure!")
        
        # Let's see what's different
        signing_str = signing_payload.decode('utf-8')
        verify_str = verify_payload.decode('utf-8')
        
        print("\n   Detailed comparison:")
        print(f"   Signing payload hash: {hash(signing_str)}")
        print(f"   Verify payload hash: {hash(verify_str)}")
        
        # Let's check specific fields that might be causing the difference
        print("\n   Checking specific fields that might cause differences:")
        print(f"   Status in signing snapshot: {snapshot['status']}")
        print(f"   Status in verify snapshot: {loaded_snapshot['status']}")
        print(f"   Anchor in signing snapshot: {snapshot['anchor']}")
        print(f"   Anchor in verify snapshot: {loaded_snapshot['anchor']}")
        print(f"   Revocation in signing snapshot: {snapshot['revocation']}")
        print(f"   Revocation in verify snapshot: {loaded_snapshot['revocation']}")
        print(f"   Signature proof in signing snapshot reviewer: {'signature_proof' in snapshot['reviewer']}")
        print(f"   Signature proof in verify snapshot reviewer: {'signature_proof' in loaded_snapshot['reviewer']}")
        
        # The issue is that build_signature_payload removes signature_proof but doesn't account for
        # the fact that other fields have changed between signing and verification
        return False
    else:
        print("   ✅ Payloads match")
        return True

def main():
    """Main function"""
    print("Debugging Signature Payload Differences")
    print("=" * 50)
    
    success = debug_payload_differences()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ No payload differences found")
    else:
        print("❌ Payload differences found - this is the cause of signature verification failure")
        print("\nRoot cause: The snapshot is being modified between signing and verification")
        print("Specifically, fields like status, anchor, and revocation are changed after signing")
        print("but the build_signature_payload function doesn't account for these changes")
    print("=" * 50)

if __name__ == "__main__":
    main()