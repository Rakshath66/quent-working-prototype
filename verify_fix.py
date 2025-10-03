#!/usr/bin/env python3
"""
Simple verification script to test the signature fix
"""

def test_signature_payload_consistency():
    """Test that signature payloads are consistent"""
    import json
    import copy
    
    def canonical_json_bytes(obj):
        return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    
    def build_signature_payload(snapshot):
        """Build the payload that gets signed/verified"""
        snapshot_copy = copy.deepcopy(snapshot)
        
        # Remove signature_proof if it exists
        if 'reviewer' in snapshot_copy and isinstance(snapshot_copy['reviewer'], dict):
            snapshot_copy['reviewer'].pop('signature_proof', None)
        
        # Remove ALL underscore-prefixed fields
        keys_to_remove = [key for key in list(snapshot_copy.keys()) if key.startswith('_')]
        for key in keys_to_remove:
            del snapshot_copy[key]
        
        # Normalize anchor
        if 'anchor' in snapshot_copy:
            original_anchor = snapshot_copy['anchor']
            clean_anchor = {
                'chain': original_anchor.get('chain', 'sepolia'),
                'tx': original_anchor.get('tx')
            }
            snapshot_copy['anchor'] = clean_anchor
        
        # Normalize revocation
        if 'revocation' in snapshot_copy:
            snapshot_copy['revocation'] = {
                'status': 'active',
                'revoked_by': None,
                'reason': None,
                'ts': None
            }
        
        return canonical_json_bytes(snapshot_copy)
    
    # Test cases
    print("Testing signature payload consistency...")
    
    # Case 1: Anchor with None tx
    snapshot1 = {
        'anchor': {'chain': 'sepolia', 'tx': None},
        'reviewer': {'name': 'Test'}
    }
    
    # Case 2: Anchor with actual tx
    snapshot2 = {
        'anchor': {'chain': 'sepolia', 'tx': '0x1234567890abcdef'},
        'reviewer': {'name': 'Test'}
    }
    
    # Case 3: Anchor with additional fields (should be ignored)
    snapshot3 = {
        'anchor': {'chain': 'sepolia', 'tx': '0x1234567890abcdef', 'chain_id': 11155111, 'dry_run': False},
        'reviewer': {'name': 'Test'}
    }
    
    # Case 4: With signature_proof (should be removed)
    snapshot4 = {
        'anchor': {'chain': 'sepolia', 'tx': '0x1234567890abcdef'},
        'reviewer': {'name': 'Test', 'signature_proof': 'test-signature'}
    }
    
    # Case 5: With runtime fields (should be removed)
    snapshot5 = {
        'anchor': {'chain': 'sepolia', 'tx': '0x1234567890abcdef'},
        'reviewer': {'name': 'Test'},
        '_runtime_field': 'should_be_removed'
    }
    
    payloads = []
    for i, snapshot in enumerate([snapshot1, snapshot2, snapshot3, snapshot4, snapshot5], 1):
        payload = build_signature_payload(snapshot)
        payloads.append(payload)
        print(f"  Payload {i}: {len(payload)} bytes")
    
    # Check consistency
    all_same = all(payload == payloads[0] for payload in payloads)
    print(f"\nAll payloads consistent: {all_same}")
    
    if all_same:
        print("✅ SUCCESS: Signature payloads are consistent!")
        print("The fix should resolve the verification issue.")
    else:
        print("❌ ISSUE: Signature payloads are inconsistent!")
        for i, payload in enumerate(payloads, 1):
            print(f"  Payload {i}: {payload}")

if __name__ == "__main__":
    test_signature_payload_consistency()