#!/usr/bin/env python3
"""
Precise debug script to replicate the exact issue
"""

import json
import copy

def canonical_json_bytes(obj):
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def build_signature_payload(snapshot):
    """Build the payload that gets signed/verified"""
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # Remove signature_proof if it exists
    if "reviewer" in snapshot_copy and isinstance(snapshot_copy["reviewer"], dict):
        snapshot_copy["reviewer"].pop("signature_proof", None)
    
    # Remove ALL underscore-prefixed fields (runtime-only fields)
    keys_to_remove = [key for key in list(snapshot_copy.keys()) if key.startswith('_')]
    for key in keys_to_remove:
        del snapshot_copy[key]
    
    # Normalize anchor to signing-time state
    if "anchor" in snapshot_copy:
        original_anchor = snapshot_copy["anchor"]
        # Create a clean anchor object with ONLY the required fields for signing
        clean_anchor = {
            "chain": original_anchor.get("chain", "sepolia"),
            "tx": original_anchor.get("tx")  # This will be None or the actual tx
        }
        snapshot_copy["anchor"] = clean_anchor
    
    # Normalize revocation to signing-time state
    if "revocation" in snapshot_copy:
        snapshot_copy["revocation"] = {
            "status": "active",
            "revoked_by": None,
            "reason": None,
            "ts": None
        }
    
    # Ensure deterministic JSON encoding
    result = canonical_json_bytes(snapshot_copy)
    return result

# Replicate the exact data from the logs
snapshot_before = {
    "anchor": {"chain": "sepolia", "tx": None},
    "as_of": "2025-09-27",
    "attestation": {
        "tee": {
            "attestation_report": None,
            "image_hash": "sha384:dummy",
            "notes": "PoC software boundary only",
            "ok": False,
            "policy": {"allowlist_id": "poc-allowlist", "kms_release": False},
            "ts": None,
            "vendor": None
        }
    },
    "engine_version": "assess-1.0.0",
    "flags": {
        "custody": False,
        "sanctions": False,
        "shariah": False,
        "stablecoin": True
    },
    "hashes": {
        "erb": "b5a9b1d9c3d7e3f3a5b7e3f3a5b7e3f3a5b7e3f3a5b7e3f3a5b7e3f3a5b7e3f3",
        "results": "a1b2c3d4e5f67890123456789012345678901234567890123456789012345678"
    },
    "input_hashes": [
        {
            "filename": "Mastering Reactive Prompting for AI Agents (1).pdf",
            "sha256": "7f38df08666ba81bec6ca524f92e516fa3b5db268ead5b43d58838f329148c9c"
        },
        {
            "filename": "Complete_Social_Media_Automation_System_for_Realtime_Engineer.pdf",
            "sha256": "2b8d668fd514f9f68da6c0be2941f5fa39e314dfd449167c2a1ecb29e78c92ac"
        },
        {
            "filename": "Qoder_Prompt_Playbook_Step-by-Step_Guide_for_Building_a_Crypto_Compliance_Platform.docx",
            "sha256": "efecd6159d30747f67da668172d43274a4c636173ffa28ea0ef2138cbceb5fb7"
        }
    ],
    "jurisdiction": "VARA",
    "outcomes": [],  # Simplified for testing
    "plaintext_expanded": False,
    "reg_version": "v1.0",
    "reviewer": {
        "attestation_text": "I, Demo Reviewer, licensed DEV-123, reviewed the listed materials and attest that the outcomes reflect a professional opinion as of 2025-09-27T10:15:33+00:00. This is not a guarantee. Evidence labels point to the specific sections reviewed. I understand this snapshot may be revoked if material facts change.",
        "key_id": "test-key-id",
        "license_id": "DEV-123",
        "name": "Demo Reviewer",
        "reviewer_pubkey": "OF4xZt/UnodieX8sMv0q/lln2BWoHyv8haBw0XQr/SY=",
        "signed_at": "2025-09-27T10:15:33+00:00"
    },
    "revocation": {
        "reason": None,
        "revoked_by": None,
        "status": "active",
        "ts": None
    },
    "snapshot_id": "qlx-966fe10f92b2e0be",
    "status": "draft"
}

# Add the fields that would be present during signing
snapshot_before["_bundle_meta"] = {}
snapshot_before["_erb_rules"] = []
snapshot_before["_overrides"] = [
    {
        "created_at": "2025-09-27T10:15:33.123456+00:00",
        "from_status": "fail",
        "id": "test-id",
        "obligation_id": "VARA-009",
        "reason": "rtg",
        "reviewer_name": "Demo Reviewer",
        "snapshot_id": "qlx-966fe10f92b2e0be",
        "to_status": "pass"
    }
]

# Create the snapshot as it would be during verification
snapshot_after = copy.deepcopy(snapshot_before)
snapshot_after["anchor"] = {
    "chain": "sepolia",
    "dry_run": True,
    "reason": "web3_not_configured",
    "tx": None
}
snapshot_after["reviewer"]["signature_proof"] = "test-signature"
snapshot_after["status"] = "active"

print("Building signing payload...")
payload_before = build_signature_payload(snapshot_before)
print(f"Signing payload size: {len(payload_before)} bytes")

print("Building verification payload...")
payload_after = build_signature_payload(snapshot_after)
print(f"Verification payload size: {len(payload_after)} bytes")

print(f"Payloads equal: {payload_before == payload_after}")

if payload_before != payload_after:
    print("Payloads differ!")
    # Find the exact difference
    min_len = min(len(payload_before), len(payload_after))
    for i in range(min_len):
        if payload_before[i] != payload_after[i]:
            print(f"First difference at byte {i}: {payload_before[i]} vs {payload_after[i]}")
            # Show surrounding context
            start = max(0, i-10)
            end = min(max(len(payload_before), len(payload_after)), i+10)
            print(f"Signing context: {payload_before[start:end]}")
            print(f"Verification context: {payload_after[start:end]}")
            break
    else:
        # If we didn't find a difference in the common length, the difference is in length
        if len(payload_before) != len(payload_after):
            print(f"Length difference: {len(payload_before)} vs {len(payload_after)}")
else:
    print("✅ Payloads are identical!")