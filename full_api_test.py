#!/usr/bin/env python3

import os
import sys
import json
import requests
import time
from pathlib import Path

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

def upload_file(base_url, file_path, file_name):
    """Upload a file to the Quent system"""
    print(f"Uploading {file_name}...")
    with open(file_path, 'rb') as f:
        files = {'file': (file_name, f, 'application/octet-stream')}
        response = requests.post(f"{base_url}/uploads", files=files)
        response.raise_for_status()
        result = response.json()
        print(f"  Uploaded successfully: {result}")
        return result

def run_assessment(base_url, file_hashes, jurisdiction="VARA", reg_version="1.0"):
    """Run an assessment on the uploaded files"""
    print("Running assessment...")
    # Use a unique jurisdiction/version combination to avoid conflicts
    unique_reg_version = f"{reg_version}-{int(time.time())}"
    
    payload = {
        "jurisdiction": jurisdiction,
        "reg_version": unique_reg_version,
        "input_hashes": [{"filename": name, "sha256": hash_val} for name, hash_val in file_hashes.items()]
    }
    
    response = requests.post(f"{base_url}/assess", json=payload)
    response.raise_for_status()
    result = response.json()
    print(f"  Assessment result: {result}")
    return result

def add_override(base_url, snapshot_id, obligation_id, to_status, reason, reviewer_name):
    """Add a reviewer override for a specific obligation"""
    print(f"Adding override for {obligation_id}...")
    payload = {
        "obligation_id": obligation_id,
        "to_status": to_status,
        "reason": reason,
        "reviewer_name": reviewer_name
    }
    
    response = requests.post(f"{base_url}/review/{snapshot_id}/override", json=payload)
    response.raise_for_status()
    result = response.json()
    print(f"  Override result: {result}")
    return result

def sign_snapshot(base_url, snapshot_id, name, license_id):
    """Sign the snapshot with reviewer credentials"""
    print(f"Signing snapshot {snapshot_id}...")
    payload = {
        "name": name,
        "license_id": license_id
    }
    
    response = requests.post(f"{base_url}/review/{snapshot_id}/sign", json=payload)
    response.raise_for_status()
    result = response.json()
    print(f"  Sign result: {result}")
    return result

def verify_snapshot(base_url, snapshot_id):
    """Verify the signed snapshot"""
    print(f"Verifying snapshot {snapshot_id}...")
    response = requests.get(f"{base_url}/verify?snapshot_id={snapshot_id}")
    print(f"  Verification status code: {response.status_code}")
    print(f"  Verification response headers: {response.headers}")
    print(f"  Verification response text: {response.text}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"  Verification result: {result}")
        return result
    else:
        print(f"  Verification failed with status {response.status_code}")
        print(f"  Response text: {response.text}")
        return None

def main():
    base_url = "http://127.0.0.1:8001"  # Using port 8001 as 8000 might be in use
    
    print("=== Quent API Test ===")
    
    # Step 1: Check if the server is running
    try:
        response = requests.get(f"{base_url}/docs")
        print(f"Server status: {response.status_code}")
        if response.status_code != 200:
            print("Server is not running. Please start the server first.")
            return
    except requests.exceptions.ConnectionError:
        print("Cannot connect to server. Please start the server first.")
        return
    
    # Step 2: Upload files
    try:
        # First, let's create some test files if they don't exist
        test_dir = Path("tests/fake_pack")
        if not test_dir.exists():
            print("Creating test files...")
            os.system("python3 scripts/make_dummy_pack.py")
        
        file_hashes = {}
        test_files = [
            ("whitepaper.pdf", "tests/fake_pack/whitepaper.pdf"),
            ("aml_kyc_policy.docx", "tests/fake_pack/aml_kyc_policy.docx"),
            ("tokenomics.xlsx", "tests/fake_pack/tokenomics.xlsx")
        ]
        
        for file_name, file_path in test_files:
            if Path(file_path).exists():
                result = upload_file(base_url, file_path, file_name)
                file_hashes[file_name] = result["sha256"]
            else:
                print(f"Warning: {file_path} not found")
        
        if not file_hashes:
            print("No files were uploaded successfully")
            return
            
    except Exception as e:
        print(f"Error during file upload: {e}")
        return
    
    # Step 3: Run assessment
    try:
        assess_result = run_assessment(base_url, file_hashes)
        snapshot_id = assess_result["snapshot_id"]
        print(f"Created snapshot: {snapshot_id}")
    except Exception as e:
        print(f"Error during assessment: {e}")
        return
    
    # Step 4: Add overrides (optional)
    try:
        # We'll try to add an override, but it might not be needed
        # Let's first get the snapshot to see what obligations are available
        response = requests.get(f"{base_url}/snapshots/{snapshot_id}")
        if response.status_code == 200:
            snapshot = response.json()
            outcomes = snapshot.get("outcomes", [])
            if outcomes:
                obligation_id = outcomes[0]["obligation_id"]
                print(f"Adding override for {obligation_id}")
                add_override(base_url, snapshot_id, obligation_id, "pass", "Test override", "Test Reviewer")
            else:
                print("No outcomes found in snapshot")
        else:
            print(f"Could not retrieve snapshot: {response.status_code}")
    except Exception as e:
        print(f"Error during override (this might be expected): {e}")
    
    # Step 5: Sign snapshot
    try:
        sign_result = sign_snapshot(base_url, snapshot_id, "Test Reviewer", "TEST-123")
        print(f"Snapshot signed successfully")
    except Exception as e:
        print(f"Error during signing: {e}")
        return
    
    # Step 6: Verify snapshot
    try:
        verify_result = verify_snapshot(base_url, snapshot_id)
        if verify_result:
            print("=== Verification Successful ===")
            print(f"Status: {verify_result.get('status', 'N/A')}")
            print(f"JSON SHA256: {verify_result.get('json_sha256', 'N/A')}")
        else:
            print("=== Verification Failed ===")
    except Exception as e:
        print(f"Error during verification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()