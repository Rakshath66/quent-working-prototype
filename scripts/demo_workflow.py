#!/usr/bin/env python3
"""
Demo script showing how to use the Quent compliance engine.

This script demonstrates the complete workflow:
1. Upload documents (PDF and DOCX only to avoid XLSX issues)
2. Run assessment
3. Add reviewer overrides (if needed)
4. Sign the snapshot
5. Verify the signed snapshot
"""

import os
import sys
import json
import requests
from pathlib import Path
import uuid

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def upload_file(file_path, base_url="http://127.0.0.1:8000"):
    """Upload a file to the Quent system"""
    with open(file_path, 'rb') as f:
        files = {'file': (os.path.basename(file_path), f, 'application/octet-stream')}
        response = requests.post(f"{base_url}/uploads", files=files)
        response.raise_for_status()
        return response.json()

def run_assessment(file_hashes, jurisdiction="VARA", reg_version="1.0", base_url="http://127.0.0.1:8000"):
    """Run an assessment on the uploaded files"""
    # Use a unique jurisdiction/version combination to avoid conflicts
    unique_reg_version = f"{reg_version}-{uuid.uuid4().hex[:8]}"
    
    payload = {
        "jurisdiction": jurisdiction,
        "reg_version": unique_reg_version,
        "engine_version": "assess-1.0.0",
        "input_hashes": file_hashes,
        "flags": {
            "stablecoin": False,
            "custody": True,
            "shariah": False,
            "sanctions": True
        }
    }
    
    response = requests.post(f"{base_url}/assess", json=payload)
    response.raise_for_status()
    return response.json()

def add_override(snapshot_id, obligation_id, to_status, reason, reviewer_name, base_url="http://127.0.0.1:8000"):
    """Add a reviewer override for a specific obligation"""
    payload = {
        "obligation_id": obligation_id,
        "to_status": to_status,
        "reason": reason,
        "reviewer_name": reviewer_name
    }
    
    response = requests.post(f"{base_url}/review/{snapshot_id}/override", json=payload)
    response.raise_for_status()
    return response.json()

def sign_snapshot(snapshot_id, name, license_id, base_url="http://127.0.0.1:8000"):
    """Sign the snapshot with reviewer credentials"""
    payload = {
        "name": name,
        "license_id": license_id
    }
    
    response = requests.post(f"{base_url}/review/{snapshot_id}/sign", json=payload)
    response.raise_for_status()
    return response.json()

def verify_snapshot(snapshot_id, base_url="http://127.0.0.1:8000"):
    """Verify the signed snapshot"""
    response = requests.get(f"{base_url}/verify?snapshot_id={snapshot_id}")
    response.raise_for_status()
    return response.json()

def main():
    base_url = "http://127.0.0.1:8000"
    
    # Step 1: Upload files (only PDF and DOCX to avoid XLSX issues)
    print("Step 1: Uploading files...")
    fake_pack_dir = Path("tests/fake_pack")
    if not fake_pack_dir.exists():
        print("Error: Fake pack directory not found. Please run 'python scripts/make_dummy_pack.py' first.")
        return
    
    # Filter to only PDF and DOCX files
    file_paths = [f for f in fake_pack_dir.glob("*") if f.suffix in [".pdf", ".docx"]]
    file_hashes = []
    
    for file_path in file_paths:
        print(f"  Uploading {file_path.name}...")
        result = upload_file(file_path, base_url)
        file_hashes.append({
            "filename": file_path.name,
            "sha256": result["sha256"]
        })
        print(f"    SHA256: {result['sha256']}")
    
    # Step 2: Run assessment
    print("\nStep 2: Running assessment...")
    try:
        assess_result = run_assessment(file_hashes, "VARA", "1.0", base_url)
        snapshot_id = assess_result["snapshot_id"]
        print(f"  New snapshot created: {snapshot_id}")
        draft_snapshot = assess_result["draft_snapshot"]
    except requests.exceptions.HTTPError as e:
        print(f"  Error running assessment: {e}")
        print(f"  Response: {e.response.text}")
        return
    
    # Step 3: Add overrides for failed obligations (limit to 3)
    print("\nStep 3: Adding reviewer overrides...")
    failed_obligations = []
    for outcome in draft_snapshot.get("outcomes", []):
        if outcome.get("status") == "fail":
            failed_obligations.append(outcome.get("obligation_id"))
    
    print(f"  Found {len(failed_obligations)} failed obligations: {failed_obligations}")
    
    # Add overrides for up to 3 failed obligations
    for i, obligation_id in enumerate(failed_obligations[:3]):
        print(f"  Overriding {obligation_id}...")
        try:
            override_result = add_override(
                snapshot_id,
                obligation_id,
                "pass",  # Override to pass
                f"Reviewed and validated during manual assessment #{i+1}",
                "Demo Reviewer",
                base_url
            )
            print(f"    Override successful: {override_result}")
        except requests.exceptions.HTTPError as e:
            print(f"    Error overriding {obligation_id}: {e}")
            print(f"    Response: {e.response.text}")
            # Continue with other overrides
    
    # Step 4: Sign snapshot
    print("\nStep 4: Signing snapshot...")
    try:
        sign_result = sign_snapshot(
            snapshot_id, 
            "Demo Reviewer", 
            "LIC-12345",
            base_url
        )
        print(f"  Snapshot signed successfully!")
        print(f"  JSON SHA256: {sign_result.get('json_sha256', 'N/A')}")
    except requests.exceptions.HTTPError as e:
        print(f"  Error signing snapshot: {e}")
        print(f"  Response: {e.response.text}")
        print("  This might be due to evidence validation requirements.")
        return
    
    # Step 5: Verify snapshot
    print("\nStep 5: Verifying snapshot...")
    try:
        verify_result = verify_snapshot(snapshot_id, base_url)
        print(f"  Verification successful!")
        print(f"  Status: {verify_result.get('status', 'N/A')}")
        print(f"  JSON SHA256: {verify_result.get('json_sha256', 'N/A')}")
    except requests.exceptions.HTTPError as e:
        print(f"  Error verifying snapshot: {e}")
        print(f"  Response: {e.response.text}")
        return
    
    print("\nDemo completed successfully!")
    print(f"You can view the snapshot details at: {base_url}/snapshots/{snapshot_id}/bundle.zip")

if __name__ == "__main__":
    main()