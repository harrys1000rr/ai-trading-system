#!/usr/bin/env python3
"""
Final script to close all trades - using exact working authentication from debug script
"""

import requests
import json

def close_all_trades():
    """Close all trades using exact working authentication"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    print("🚀 IG Markets - Closing All Trades")
    print("=" * 45)
    print(f"API Key: {API_KEY}")
    print(f"Username: {USERNAME}")
    
    # Use exact working configuration from debug script
    session = requests.Session()
    
    headers = {
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Version': '2'
    }
    
    auth_data = {
        "identifier": USERNAME,
        "password": PASSWORD
    }
    
    base_url = "https://demo-api.ig.com/gateway/deal"
    url = f"{base_url}/session"
    
    print(f"\n🔐 Authenticating at {url}...")
    
    # Authenticate using exact method that works
    response = session.post(url, json=auth_data, headers=headers, timeout=10)
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        cst = response.headers.get('CST')
        security_token = response.headers.get('X-SECURITY-TOKEN')
        
        print("✅ Authentication successful!")
        print(f"CST: {cst[:30]}...")
        print(f"Security Token: {security_token[:30]}...")
        
        # Update session with tokens
        session.headers.update({
            'CST': cst,
            'X-SECURITY-TOKEN': security_token
        })
        session.headers.update(headers)  # Keep original headers too
        
        # Now get positions
        print(f"\n📊 Getting positions...")
        positions_response = session.get(f"{base_url}/positions", timeout=30)
        print(f"Positions status: {positions_response.status_code}")
        
        if positions_response.status_code == 200:
            data = positions_response.json()
            positions = data.get('positions', [])
            
            if not positions:
                print("ℹ️  No open positions found!")
                return True
            
            print(f"📈 Found {len(positions)} open position(s)!")
            
            # Show all positions
            print(f"\n{'='*70}")
            print("OPEN POSITIONS")
            print(f"{'='*70}")
            
            for i, pos in enumerate(positions, 1):
                market = pos.get('market', {})
                contract = pos.get('position', {})
                
                print(f"{i:2}. {market.get('instrumentName', 'Unknown')}")
                print(f"    Epic: {market.get('epic', 'N/A')}")
                print(f"    Direction: {contract.get('direction', 'N/A')}")
                print(f"    Size: {contract.get('size', 'N/A')}")
                print(f"    Deal ID: {contract.get('dealId', 'N/A')}")
                print(f"    P&L: {contract.get('unrealisedPL', 'N/A')}")
                print()
            
            # Close all positions
            print(f"🔥 CLOSING ALL {len(positions)} POSITIONS...")
            closed_count = 0
            failed_count = 0
            
            for i, pos in enumerate(positions, 1):
                try:
                    market = pos.get('market', {})
                    contract = pos.get('position', {})
                    
                    name = market.get('instrumentName', f'Position {i}')
                    deal_id = contract.get('dealId')
                    direction = contract.get('direction')
                    size = contract.get('size')
                    
                    if not all([deal_id, direction, size]):
                        print(f"❌ {i}. {name}: Missing required data")
                        failed_count += 1
                        continue
                    
                    # Close direction is opposite
                    close_direction = "SELL" if direction == "BUY" else "BUY"
                    
                    print(f"\n🔄 {i}. Closing {name}")
                    print(f"    Original: {direction} {size}")
                    print(f"    Closing with: {close_direction} {size}")
                    
                    # Create close order
                    close_data = {
                        "dealId": deal_id,
                        "direction": close_direction,
                        "size": size,
                        "orderType": "MARKET",
                        "timeInForce": "FILL_OR_KILL"
                    }
                    
                    # Try different close position endpoints
                    close_endpoints = [
                        f"{base_url}/positions/otc",
                        f"{base_url}/positions/{deal_id}",
                        f"{base_url}/workingorders/otc"
                    ]
                    
                    close_response = None
                    for endpoint in close_endpoints:
                        print(f"    Trying endpoint: {endpoint}")
                        try:
                            if "workingorders" in endpoint:
                                # Different method for working orders
                                close_response = session.post(endpoint, json=close_data, timeout=30)
                            else:
                                close_response = session.delete(endpoint, json=close_data, timeout=30)
                            
                            print(f"    Response: {close_response.status_code}")
                            if close_response.status_code not in [404]:
                                break
                        except Exception as e:
                            print(f"    Error with {endpoint}: {e}")
                            continue
                    
                    print(f"    API Response: {close_response.status_code}")
                    
                    if close_response.status_code in [200, 201]:
                        result = close_response.json() if close_response.content else {}
                        deal_ref = result.get('dealReference')
                        
                        if deal_ref:
                            print(f"    ✅ CLOSED! Deal Reference: {deal_ref}")
                            closed_count += 1
                        else:
                            print(f"    ⚠️  Submitted (no deal ref): {result}")
                            closed_count += 1
                    else:
                        print(f"    ❌ FAILED: {close_response.text}")
                        failed_count += 1
                        
                except Exception as e:
                    print(f"❌ {i}. Error closing position: {e}")
                    failed_count += 1
            
            # Final summary
            print(f"\n{'='*60}")
            print("🏁 FINAL RESULTS")
            print(f"{'='*60}")
            print(f"✅ Successfully closed: {closed_count}")
            print(f"❌ Failed to close: {failed_count}")
            print(f"📊 Total positions: {len(positions)}")
            
            if closed_count == len(positions):
                print(f"\n🎉 ALL POSITIONS SUCCESSFULLY CLOSED!")
            elif closed_count > 0:
                print(f"\n🎯 {closed_count} positions closed successfully!")
            else:
                print(f"\n😞 No positions were closed")
            
            return closed_count > 0
            
        else:
            print(f"❌ Failed to get positions: {positions_response.status_code}")
            print(f"Response: {positions_response.text}")
            return False
            
    else:
        print(f"❌ Authentication failed: {response.status_code}")
        print(f"Response: {response.text}")
        return False

if __name__ == "__main__":
    close_all_trades()