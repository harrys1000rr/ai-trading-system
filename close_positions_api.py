#!/usr/bin/env python3
"""
Close all positions using IG API - non-interactive version
"""

import sys
import logging
import requests
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def close_all_positions_api(username, password):
    """Close all positions using API calls"""
    print("IG Markets API - Closing All Positions")
    print("=" * 45)
    
    # Initialize API with working configuration
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    
    # Create session with proper headers
    session = requests.Session()
    session.headers.update({
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Version': '2'
    })
    
    base_url = "https://demo-api.ig.com/gateway/deal"
    
    # Authenticate directly
    print("🔐 Authenticating...")
    auth_data = {
        "identifier": username,
        "password": password
    }
    
    try:
        response = session.post(f"{base_url}/session", json=auth_data, timeout=30)
        
        print(f"Auth response status: {response.status_code}")
        if response.content:
            print(f"Auth response: {response.text}")
        
        if response.status_code != 200:
            print(f"❌ Authentication failed: {response.status_code}")
            return False
        
        # Get tokens
        cst_token = response.headers.get('CST')
        security_token = response.headers.get('X-SECURITY-TOKEN')
        
        if not cst_token or not security_token:
            print("❌ No authentication tokens received!")
            return False
        
        # Update session with tokens
        session.headers.update({
            'CST': cst_token,
            'X-SECURITY-TOKEN': security_token
        })
        
        print("✅ Authentication successful")
        
    except Exception as e:
        print(f"❌ Authentication error: {e}")
        return False
    
    # Get positions
    print("📊 Getting open positions...")
    try:
        response = session.get(f"{base_url}/positions", timeout=30)
        if response.status_code != 200:
            print(f"❌ Failed to get positions: {response.status_code}")
            return False
        
        data = response.json()
        positions = data.get('positions', [])
        
    except Exception as e:
        print(f"❌ Error getting positions: {e}")
        return False
    
    if not positions:
        print("ℹ️  No open positions found")
        return True
    
    print(f"📈 Found {len(positions)} open position(s)")
    
    # Close all positions
    closed_count = 0
    failed_count = 0
    
    for i, position in enumerate(positions, 1):
        try:
            market = position.get('market', {})
            contract = position.get('position', {})
            
            instrument_name = market.get('instrumentName', 'Unknown')
            deal_id = contract.get('dealId')
            direction = contract.get('direction')
            size = contract.get('size')
            
            print(f"\n{i}. Closing {instrument_name}")
            print(f"   Deal ID: {deal_id}")
            print(f"   Direction: {direction}, Size: {size}")
            
            if not deal_id or not direction or not size:
                print(f"❌ Missing data for {instrument_name}")
                failed_count += 1
                continue
            
            # Close position (opposite direction)
            close_direction = "SELL" if direction == "BUY" else "BUY"
            
            # Close position using API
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
            
            result = close_response.json() if close_response.content else {}
            
            if close_response.status_code in [200, 201] and result.get('dealReference'):
                print(f"✅ Closed {instrument_name}")
                closed_count += 1
            else:
                print(f"❌ Failed to close {instrument_name}")
                print(f"   Status: {close_response.status_code}")
                if result:
                    print(f"   Response: {result}")
                failed_count += 1
                
        except Exception as e:
            print(f"❌ Error closing position {i}: {e}")
            failed_count += 1
    
    # Summary
    print(f"\n{'='*50}")
    print("CLOSURE SUMMARY")
    print(f"{'='*50}")
    print(f"✅ Successfully closed: {closed_count}")
    print(f"❌ Failed to close: {failed_count}")
    print(f"📊 Total processed: {len(positions)}")
    
    return closed_count > 0

def main():
    """Main function"""
    if len(sys.argv) != 3:
        print("Usage: python3 close_positions_api.py <username> <password>")
        print("Example: python3 close_positions_api.py your_username your_password")
        return
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    success = close_all_positions_api(username, password)
    if success:
        print("\n🎉 Position closure process completed!")
    else:
        print("\n❌ Position closure failed!")

if __name__ == "__main__":
    main()