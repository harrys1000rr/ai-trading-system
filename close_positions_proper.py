#!/usr/bin/env python3
"""
Proper Position Closing Script for IG Markets
Uses the correct deal ID format for closing positions
"""

import requests
import json
import time

class IGPositionCloser:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
    
    def authenticate(self):
        """Authenticate with IG API"""
        print("🔐 Authenticating with IG Markets...")
        
        headers = {
            "Content-Type": "application/json; charset=UTF-8",
            "Accept": "application/json; charset=UTF-8",
            "X-IG-API-KEY": self.API_KEY,
            "Version": "2"
        }
        
        data = {
            "identifier": self.USERNAME,
            "password": self.PASSWORD
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/session",
                headers=headers,
                json=data,
                timeout=30
            )
            
            print(f"Authentication Status: {response.status_code}")
            
            if response.status_code == 200:
                self.cst_token = response.headers.get('CST')
                self.security_token = response.headers.get('X-SECURITY-TOKEN')
                
                print("✅ Authentication successful!")
                print(f"CST: {self.cst_token[:30]}...")
                print(f"Security Token: {self.security_token[:30]}...")
                return True
            else:
                print(f"❌ Authentication failed: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return False
    
    def get_headers(self):
        """Get authenticated headers"""
        return {
            "Content-Type": "application/json; charset=UTF-8",
            "Accept": "application/json; charset=UTF-8",
            "X-IG-API-KEY": self.API_KEY,
            "CST": self.cst_token,
            "X-SECURITY-TOKEN": self.security_token,
            "Version": "2"
        }
    
    def get_open_positions(self):
        """Get all open positions"""
        print("\n📊 Getting open positions...")
        
        headers = self.get_headers()
        
        try:
            response = requests.get(
                f"{self.base_url}/positions",
                headers=headers,
                timeout=30
            )
            
            print(f"Positions Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                positions = data.get('positions', [])
                print(f"✅ Found {len(positions)} open position(s)")
                return positions
            else:
                print(f"❌ Failed to get positions: {response.text}")
                return []
                
        except Exception as e:
            print(f"❌ Error getting positions: {e}")
            return []
    
    def close_position_by_deal_id(self, deal_id, direction, size, epic=None, expiry=None):
        """Close a position using the proper deal ID format"""
        print(f"\n🔄 Closing position with Deal ID: {deal_id}")
        
        # Determine opposite direction for closing
        close_direction = "SELL" if direction == "BUY" else "BUY"
        
        # Use the exact format you provided but include epic and expiry if available
        close_data = {
            "dealId": deal_id,
            "epic": epic,
            "expiry": expiry,
            "direction": close_direction,
            "size": str(size),
            "level": None,
            "orderType": "MARKET",
            "timeInForce": "EXECUTE_AND_ELIMINATE",
            "forceOpen": False,
            "guaranteedStop": False,
            "stopLevel": None,
            "stopDistance": None,
            "limitLevel": None,
            "limitDistance": None,
            "quoteId": None,
            "currencyCode": "USD"
        }
        
        headers = self.get_headers()
        
        print(f"📤 Close Request Data:")
        print(json.dumps(close_data, indent=2))
        
        try:
            # Use positions/otc endpoint for closing
            response = requests.post(
                f"{self.base_url}/positions/otc",
                headers=headers,
                json=close_data,
                timeout=30
            )
            
            print(f"Close Response Status: {response.status_code}")
            print(f"Close Response: {response.text}")
            
            if response.status_code in [200, 201]:
                result = response.json()
                print(f"✅ Position closed successfully!")
                if 'dealReference' in result:
                    print(f"📝 Close Deal Reference: {result['dealReference']}")
                return True
            else:
                print(f"❌ Failed to close position: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Error closing position: {e}")
            return False
    
    def close_all_positions(self):
        """Close all open positions"""
        print("🚀 IG MARKETS - PROPER POSITION CLOSER")
        print("=" * 60)
        
        # Step 1: Authenticate
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return
        
        # Step 2: Get all positions
        positions = self.get_open_positions()
        
        if not positions:
            print("📭 No open positions to close")
            return
        
        # Step 3: Display positions
        print("\n" + "=" * 60)
        print("POSITIONS TO CLOSE")
        print("=" * 60)
        
        for i, pos in enumerate(positions, 1):
            market = pos['market']
            position = pos['position']
            
            # Handle different possible field names
            size = position.get('dealSize') or position.get('size') or position.get('contractSize', '1')
            deal_id = position.get('dealId') or position.get('dealReference', 'N/A')
            
            print(f" {i}. {market['instrumentName']}")
            print(f"    Epic: {market['epic']}")
            print(f"    Direction: {position['direction']}")
            print(f"    Size: {size}")
            print(f"    Deal ID: {deal_id}")
            print(f"    P&L: ${position.get('unrealisedPL', 'N/A')}")
            print()
        
        # Step 4: Close all positions
        print(f"🔥 CLOSING ALL {len(positions)} POSITIONS...")
        print()
        
        success_count = 0
        failed_count = 0
        
        for i, pos in enumerate(positions, 1):
            market = pos['market']
            position = pos['position']
            
            instrument_name = market['instrumentName']
            epic = market['epic']
            expiry = market.get('expiry')
            deal_id = position.get('dealId') or position.get('dealReference', 'N/A')
            direction = position['direction']
            size = position.get('dealSize') or position.get('size') or position.get('contractSize', '1')
            
            print(f"🔄 {i}. Closing {instrument_name}")
            print(f"    Original: {direction} {size}")
            print(f"    Deal ID: {deal_id}")
            print(f"    Epic: {epic}")
            print(f"    Expiry: {expiry}")
            
            success = self.close_position_by_deal_id(deal_id, direction, size, epic, expiry)
            
            if success:
                success_count += 1
                print(f"    ✅ CLOSED")
            else:
                failed_count += 1
                print(f"    ❌ FAILED")
            
            print()
            
            # Small delay between closures
            time.sleep(1)
        
        # Final results
        print("=" * 60)
        print("🏁 FINAL RESULTS")
        print("=" * 60)
        print(f"✅ Successfully closed: {success_count}")
        print(f"❌ Failed to close: {failed_count}")
        print(f"📊 Total positions: {len(positions)}")
        print()
        
        if success_count == len(positions):
            print("🎉 All positions closed successfully!")
        elif success_count > 0:
            print("⚠️ Some positions closed, some failed")
        else:
            print("😞 No positions were closed")

def main():
    closer = IGPositionCloser()
    closer.close_all_positions()

if __name__ == "__main__":
    main()