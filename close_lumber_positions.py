#!/usr/bin/env python3
"""
Simple script to close specific positions we found
"""

import requests
import json

# Known positions to close
POSITIONS_TO_CLOSE = [
    {
        "name": "Lumber Position 1",
        "deal_id": "DIAAAAG58ENWKA7",
        "direction": "BUY",
        "size": 1.0
    },
    {
        "name": "Lumber Position 2", 
        "deal_id": "DIAAAAG58EVYTA9",
        "direction": "BUY",
        "size": 1.0
    }
]

def close_specific_positions():
    """Close the specific positions we know about"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    print("🎯 Closing Specific Lumber Positions")
    print("=" * 40)
    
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
    
    print("🔐 Quick authentication...")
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
    
    # First, check current positions
    print(f"\n📊 Checking current positions...")
    positions_response = session.get(f"{base_url}/positions", timeout=20)
    
    if positions_response.status_code == 200:
        data = positions_response.json()
        current_positions = data.get('positions', [])
        
        print(f"📈 Current open positions: {len(current_positions)}")
        
        if current_positions:
            for i, pos in enumerate(current_positions, 1):
                market = pos.get('market', {})
                contract = pos.get('position', {})
                print(f"  {i}. {market.get('instrumentName', 'Unknown')}")
                print(f"     Epic: {market.get('epic', 'N/A')}")
                print(f"     Direction: {contract.get('direction', 'N/A')}")
                print(f"     Size: {contract.get('size', 'N/A')}")
                print(f"     Deal ID: {contract.get('dealId', 'N/A')}")
        else:
            print("🎉 NO OPEN POSITIONS FOUND!")
            print("✅ All positions appear to be closed already!")
            return
    else:
        print(f"⚠️  Could not check positions: {positions_response.status_code}")
    
    # Close each known position
    for i, pos in enumerate(POSITIONS_TO_CLOSE, 1):
        print(f"\n🔄 {i}. Closing {pos['name']}")
        print(f"   Deal ID: {pos['deal_id']}")
        print(f"   Current: {pos['direction']} {pos['size']}")
        
        # Opposite direction to close
        close_direction = "SELL" if pos['direction'] == "BUY" else "BUY"
        print(f"   Closing with: {close_direction} {pos['size']}")
        
        # Try different approaches to close
        approaches = [
            # Approach 1: Close specific position by deal ID
            {
                "method": "DELETE",
                "url": f"{base_url}/positions/otc",
                "data": {
                    "dealId": pos['deal_id'],
                    "direction": close_direction,
                    "size": pos['size'],
                    "orderType": "MARKET",
                    "timeInForce": "FILL_OR_KILL"
                }
            },
            # Approach 2: Try with currencyCode in close
            {
                "method": "DELETE",
                "url": f"{base_url}/positions/otc",
                "data": {
                    "dealId": pos['deal_id'],
                    "direction": close_direction,
                    "size": pos['size'],
                    "orderType": "MARKET", 
                    "timeInForce": "FILL_OR_KILL",
                    "currencyCode": "USD"
                }
            },
            # Approach 3: Try different endpoint format
            {
                "method": "DELETE",
                "url": f"{base_url}/positions/{pos['deal_id']}",
                "data": {
                    "direction": close_direction,
                    "size": pos['size'],
                    "orderType": "MARKET",
                    "timeInForce": "FILL_OR_KILL"
                }
            }
        ]
        
        success = False
        for j, approach in enumerate(approaches, 1):
            print(f"   Approach {j}: {approach['method']} {approach['url'].split('/')[-1]}")
            
            try:
                if approach['method'] == 'DELETE':
                    response = session.delete(approach['url'], json=approach['data'], timeout=20)
                else:
                    response = session.post(approach['url'], json=approach['data'], timeout=20)
                
                print(f"   Status: {response.status_code}")
                
                if response.status_code in [200, 201]:
                    result = response.json() if response.content else {}
                    deal_ref = result.get('dealReference')
                    
                    if deal_ref:
                        print(f"   ✅ SUCCESS! Deal Reference: {deal_ref}")
                        success = True
                        break
                    else:
                        print(f"   ⚠️  Response: {result}")
                
                elif response.status_code == 400:
                    error = response.json() if response.content else {}
                    print(f"   ⚠️  Bad request: {error}")
                    
                elif response.status_code == 404:
                    print(f"   ⚠️  Not found - position may already be closed")
                    
                else:
                    print(f"   ❌ Error {response.status_code}: {response.text}")
                    
            except Exception as e:
                print(f"   ❌ Exception: {e}")
        
        if success:
            print(f"   🎉 Position {i} closed successfully!")
        else:
            print(f"   😞 Could not close position {i}")
    
    print(f"\n🏁 Closure attempt completed!")
    print(f"Check your IG account to verify positions are closed.")

if __name__ == "__main__":
    close_specific_positions()