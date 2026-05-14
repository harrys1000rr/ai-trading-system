#!/usr/bin/env python3
"""
Direct API script to close trades - using exact working authentication
"""

import requests
import json
import sys

def close_all_trades_direct(username, password):
    """Close all trades using direct API calls"""
    
    print("🚀 IG Markets - Closing All Trades")
    print("=" * 45)
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    base_url = "https://demo-api.ig.com/gateway/deal"
    
    # Create session with exact headers that worked
    session = requests.Session()
    session.headers.update({
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Version': '2'
    })
    
    # Authenticate (using exact method that worked)
    print("🔐 Authenticating...")
    auth_data = {
        "identifier": username,
        "password": password
    }
    
    response = session.post(f"{base_url}/session", json=auth_data, timeout=10)
    print(f"Status: {response.status_code}")
    
    if response.status_code != 200:
        print(f"❌ Authentication failed: {response.text}")
        return False
    
    # Extract tokens
    cst_token = response.headers.get('CST')
    security_token = response.headers.get('X-SECURITY-TOKEN')
    
    print(f"✅ Authenticated!")
    print(f"CST: {cst_token[:20]}...")
    print(f"Security Token: {security_token[:20]}...")
    
    # Update session with tokens
    session.headers.update({
        'CST': cst_token,
        'X-SECURITY-TOKEN': security_token
    })
    
    # Get positions
    print("\n📊 Getting positions...")
    positions_response = session.get(f"{base_url}/positions", timeout=10)
    print(f"Positions API status: {positions_response.status_code}")
    
    if positions_response.status_code != 200:
        print(f"❌ Failed to get positions: {positions_response.text}")
        return False
    
    positions_data = positions_response.json()
    positions = positions_data.get('positions', [])
    
    if not positions:
        print("ℹ️  No open positions found!")
        return True
    
    print(f"📈 Found {len(positions)} open position(s)")
    
    # Show positions
    print(f"\n{'='*60}")
    print("OPEN POSITIONS TO CLOSE")
    print(f"{'='*60}")
    
    for i, pos in enumerate(positions, 1):
        market = pos.get('market', {})
        contract = pos.get('position', {})
        
        print(f"{i}. {market.get('instrumentName', 'Unknown')}")
        print(f"   Epic: {market.get('epic', 'N/A')}")
        print(f"   Direction: {contract.get('direction', 'N/A')}")
        print(f"   Size: {contract.get('size', 'N/A')}")
        print(f"   Deal ID: {contract.get('dealId', 'N/A')}")
        print(f"   P&L: {contract.get('unrealisedPL', 'N/A')}")
    
    print(f"\n🔥 CLOSING ALL POSITIONS...")
    
    # Close each position
    closed_count = 0
    failed_count = 0
    
    for i, pos in enumerate(positions, 1):
        try:
            market = pos.get('market', {})
            contract = pos.get('position', {})
            
            instrument_name = market.get('instrumentName', 'Unknown')
            deal_id = contract.get('dealId')
            direction = contract.get('direction')
            size = contract.get('size')
            
            if not all([deal_id, direction, size]):
                print(f"❌ {i}. Missing data for {instrument_name}")
                failed_count += 1
                continue
            
            # Determine close direction (opposite)
            close_direction = "SELL" if direction == "BUY" else "BUY"
            
            print(f"\n🔄 {i}. Closing {instrument_name}")
            print(f"   Original: {direction} {size}")
            print(f"   Closing: {close_direction} {size}")
            
            # Close position
            close_data = {
                "dealId": deal_id,
                "direction": close_direction,
                "size": size,
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL"
            }
            
            close_response = session.delete(
                f"{base_url}/positions/otc",
                json=close_data,
                timeout=30
            )
            
            print(f"   Close API status: {close_response.status_code}")
            
            if close_response.status_code in [200, 201]:
                result = close_response.json() if close_response.content else {}
                deal_ref = result.get('dealReference')
                
                if deal_ref:
                    print(f"   ✅ SUCCESS! Deal ref: {deal_ref}")
                    closed_count += 1
                else:
                    print(f"   ⚠️  Submitted but no deal reference: {result}")
                    closed_count += 1  # Still count as success
            else:
                error_text = close_response.text if close_response.content else "No response"
                print(f"   ❌ FAILED: {error_text}")
                failed_count += 1
                
        except Exception as e:
            print(f"❌ {i}. Error: {e}")
            failed_count += 1
    
    # Final summary
    print(f"\n{'='*60}")
    print("🏁 CLOSURE SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Successfully closed: {closed_count}")
    print(f"❌ Failed to close: {failed_count}")
    print(f"📊 Total positions: {len(positions)}")
    
    if closed_count > 0:
        print(f"\n🎉 Closed {closed_count} position(s)!")
    
    return closed_count > 0

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 close_trades_direct.py <username> <password>")
        return
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    close_all_trades_direct(username, password)

if __name__ == "__main__":
    main()