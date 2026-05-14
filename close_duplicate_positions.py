#!/usr/bin/env python3
"""
Close duplicate positions - keep only the most recent position per instrument
"""

import requests
import json
from datetime import datetime

def close_duplicate_positions():
    """Close duplicate positions, keeping only the most recent one per instrument"""
    
    API_KEY = "64f082fb4f2f0cba14c387215e0ff3534d05177d64f082fb4f2f0cba14c387215e0ff3534d05177d"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    print("🧹 Cleaning Up Duplicate Positions")
    print("=" * 50)
    
    # Quick auth
    session = requests.Session()
    headers = {
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Version': '2'
    }
    
    auth_data = {"identifier": USERNAME, "password": PASSWORD}
    base_url = "https://demo-api.ig.com/gateway/deal"
    
    print("🔐 Authenticating...")
    auth_response = session.post(f"{base_url}/session", json=auth_data, headers=headers, timeout=20)
    
    if auth_response.status_code != 200:
        print(f"❌ Auth failed: {auth_response.text}")
        return
    
    # Get tokens
    cst = auth_response.headers.get('CST')
    security_token = auth_response.headers.get('X-SECURITY-TOKEN')
    
    session.headers.update({
        'CST': cst,
        'X-SECURITY-TOKEN': security_token,
        **headers
    })
    
    print("✅ Authenticated!")
    
    # Get all positions
    print(f"\n📊 Getting current positions...")
    positions_response = session.get(f"{base_url}/positions", timeout=20)
    
    if positions_response.status_code != 200:
        print(f"❌ Failed to get positions: {positions_response.text}")
        return
    
    data = positions_response.json()
    positions = data.get('positions', [])
    
    print(f"📈 Total positions found: {len(positions)}")
    
    if not positions:
        print("🎉 NO POSITIONS FOUND")
        return
    
    # Group positions by epic (instrument)
    positions_by_epic = {}
    for pos in positions:
        epic = pos['market']['epic']
        instrument_name = pos['market']['instrumentName']
        deal_id = pos['position']['dealId']
        created_date = pos['position']['createdDate']
        
        if epic not in positions_by_epic:
            positions_by_epic[epic] = []
        
        positions_by_epic[epic].append({
            'deal_id': deal_id,
            'created_date': created_date,
            'instrument_name': instrument_name,
            'position': pos
        })
    
    print(f"\n📋 Found {len(positions_by_epic)} unique instruments:")
    
    # Identify duplicates and close older ones
    positions_to_close = []
    
    for epic, epic_positions in positions_by_epic.items():
        if len(epic_positions) > 1:
            # Sort by creation date (newest first)
            epic_positions.sort(key=lambda x: x['created_date'], reverse=True)
            
            print(f"\n🔴 DUPLICATE FOUND: {epic_positions[0]['instrument_name']}")
            print(f"   Total positions: {len(epic_positions)}")
            
            # Keep the newest, close the rest
            newest = epic_positions[0]
            print(f"   ✅ KEEPING: {newest['deal_id']} (Created: {newest['created_date']})")
            
            for old_pos in epic_positions[1:]:
                print(f"   ❌ CLOSING: {old_pos['deal_id']} (Created: {old_pos['created_date']})")
                positions_to_close.append({
                    'deal_id': old_pos['deal_id'],
                    'instrument': old_pos['instrument_name'],
                    'size': old_pos['position']['position']['size']
                })
        else:
            print(f"✅ {epic_positions[0]['instrument_name']}: Only 1 position (Good)")
    
    if not positions_to_close:
        print("\n🎉 NO DUPLICATES FOUND - All positions are unique!")
        return
    
    print(f"\n🗑️  CLOSING {len(positions_to_close)} DUPLICATE POSITIONS...")
    print("=" * 60)
    
    # Close duplicate positions
    closed_count = 0
    failed_count = 0
    
    for pos_to_close in positions_to_close:
        deal_id = pos_to_close['deal_id']
        instrument = pos_to_close['instrument']
        size = pos_to_close['size']
        
        print(f"\n🔄 Closing {instrument} (Deal: {deal_id})...")
        
        # Close position
        close_data = {
            "dealId": deal_id,
            "orderType": "MARKET",
            "size": str(size),
            "timeInForce": "EXECUTE_AND_ELIMINATE"
        }
        
        close_response = session.post(f"{base_url}/positions/otc", 
                                    json=close_data, timeout=20)
        
        if close_response.status_code == 200:
            result = close_response.json()
            deal_reference = result.get('dealReference', 'N/A')
            print(f"✅ CLOSED: {instrument} (Ref: {deal_reference})")
            closed_count += 1
        else:
            print(f"❌ FAILED to close {instrument}: {close_response.text}")
            failed_count += 1
    
    print(f"\n{'='*60}")
    print("CLEANUP SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Successfully closed: {closed_count}")
    print(f"❌ Failed to close: {failed_count}")
    print(f"📊 Total processed: {len(positions_to_close)}")
    
    if closed_count > 0:
        print(f"\n🎉 CLEANUP COMPLETE!")
        print(f"Now each instrument should have only 1 position.")
        print(f"Check your dashboard to see the cleaned up positions.")

if __name__ == "__main__":
    close_duplicate_positions()