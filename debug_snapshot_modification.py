#!/usr/bin/env python3
"""
Debug script to trace exactly when and how the snapshot is being modified
"""

import os
import sys
import json
import copy
from pathlib import Path
from datetime import datetime

# Add project to path
sys.path.insert(0, '/Users/rakshathushetty/Desktop/quent')

def debug_snapshot_modifications():
    """Debug when and how the snapshot is being modified"""
    
    print("=== DEBUGGING SNAPSHOT MODIFICATIONS ===")
    
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()
    
    # Check data directory
    data_dir = Path("./data/snapshots")
    if not data_dir.exists():
        print("❌ Data directory doesn't exist!")
        return
    
    # List snapshot files
    snapshot_files = list(data_dir.glob("*.json"))
    print(f"Found {len(snapshot_files)} snapshot files:")
    for f in snapshot_files:
        print(f"  - {f.name}")
        
    if not snapshot_files:
        print("❌ No snapshot files found!")
        return
    
    # Load all snapshots and check their modification times
    for snapshot_file in snapshot_files:
        print(f"\nAnalyzing {snapshot_file.name}:")
        
        # Get file modification time
        mod_time = datetime.fromtimestamp(snapshot_file.stat().st_mtime)
        print(f"  File last modified: {mod_time}")
        
        # Load snapshot
        try:
            with open(snapshot_file, 'r') as f:
                snapshot = json.load(f)
        except Exception as e:
            print(f"  ❌ ERROR loading snapshot: {e}")
            continue
            
        print(f"  Status: {snapshot.get('status')}")
        print(f"  Has signature: {'signature_proof' in snapshot.get('reviewer', {})}")
        
        # Check for modification tracking
        if '_last_modified' in snapshot:
            last_mod = snapshot['_last_modified']
            print(f"  Last modified (tracked): {last_mod}")
            
        # Check overrides
        overrides = snapshot.get('_overrides', [])
        print(f"  Overrides count: {len(overrides)}")
        for i, override in enumerate(overrides):
            print(f"    Override {i+1}: {override.get('obligation_id')} -> {override.get('to_status')}")
            
        # Check if this is a signed snapshot
        if snapshot.get('status') == 'active' and 'signature_proof' in snapshot.get('reviewer', {}):
            print("  📝 This is a SIGNED snapshot")
            
            # Let's check what gets signed vs what gets verified
            from api.main import build_signature_payload
            from engine.crypto import load_ed25519_keys_from_env
            
            try:
                # Build signature payload
                payload_bytes = build_signature_payload(snapshot)
                print(f"  Signature payload size: {len(payload_bytes)} bytes")
                
                # Try to verify
                reviewer = snapshot.get("reviewer", {})
                signature = reviewer.get("signature_proof")
                pubkey = reviewer.get("reviewer_pubkey")
                
                if signature and pubkey:
                    from engine.crypto import verify_signature
                    is_valid = verify_signature(payload_bytes, signature, pubkey)
                    print(f"  Signature verification: {'✅ VALID' if is_valid else '❌ INVALID'}")
                else:
                    print("  ❌ Missing signature or public key")
                    
            except Exception as e:
                print(f"  ❌ ERROR in verification: {e}")
        else:
            print("  📝 This is NOT a signed snapshot")

if __name__ == "__main__":
    debug_snapshot_modifications()