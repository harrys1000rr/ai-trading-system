#!/usr/bin/env python3
"""
Close all open trades on IG Markets
"""

import logging
from ig_trading_api import IGTradingAPI

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def close_all_trades():
    """Close all open positions"""
    print("IG Markets - Close All Trades")
    print("=" * 40)
    
    # Initialize API with demo key
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    trading_api = IGTradingAPI(api_key=API_KEY, is_demo=True)
    
    # Get login credentials
    print("Demo Account Login Required")
    print("Please enter your IG Markets demo account credentials:")
    username = input("Username: ").strip()
    password = input("Password: ").strip()
    
    if not username or not password:
        print("❌ Username and password are required!")
        return
    
    # Authenticate
    print("\n🔐 Authenticating...")
    if not trading_api.authenticate(username, password):
        print("❌ Authentication failed! Please check your credentials.")
        return
    
    print("✅ Authentication successful")
    
    # Get all open positions
    print("\n📊 Getting open positions...")
    positions = trading_api.get_positions()
    
    if not positions:
        print("ℹ️  No open positions found or failed to retrieve positions")
        return
    
    print(f"📈 Found {len(positions)} open position(s)")
    
    # Display current positions
    print("\n" + "="*80)
    print("CURRENT OPEN POSITIONS")
    print("="*80)
    for i, position in enumerate(positions, 1):
        market = position.get('market', {})
        contract = position.get('position', {})
        
        print(f"{i}. {market.get('instrumentName', 'Unknown')}")
        print(f"   Epic: {market.get('epic', 'N/A')}")
        print(f"   Direction: {contract.get('direction', 'N/A')}")
        print(f"   Size: {contract.get('size', 'N/A')}")
        print(f"   Deal ID: {contract.get('dealId', 'N/A')}")
        print(f"   Current P&L: {position.get('position', {}).get('unrealisedPL', 'N/A')}")
        print()
    
    # Confirm before closing
    print("⚠️  WARNING: This will close ALL open positions!")
    confirm = input("Do you want to close all positions? (y/N): ").strip().lower()
    
    if confirm != 'y':
        print("❌ Operation cancelled.")
        return
    
    # Close all positions
    print("\n🔄 Closing all positions...")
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
            
            if not deal_id or not direction or not size:
                print(f"❌ Missing data for position {i}: {instrument_name}")
                failed_count += 1
                continue
            
            # Determine opposite direction to close the position
            close_direction = "SELL" if direction == "BUY" else "BUY"
            
            print(f"\n🔄 Closing {instrument_name}...")
            print(f"   Deal ID: {deal_id}")
            print(f"   Original: {direction} {size}")
            print(f"   Closing: {close_direction} {size}")
            
            result = trading_api.close_position(
                deal_id=deal_id,
                direction=close_direction,
                size=size
            )
            
            if result and result.get('dealReference'):
                print(f"✅ Successfully closed {instrument_name}")
                print(f"   Deal Reference: {result['dealReference']}")
                closed_count += 1
            else:
                print(f"❌ Failed to close {instrument_name}")
                if result:
                    print(f"   Error: {result}")
                failed_count += 1
                
        except Exception as e:
            print(f"❌ Error closing position {i}: {e}")
            failed_count += 1
    
    # Final summary
    print(f"\n{'='*60}")
    print("CLOSE TRADES SUMMARY")
    print(f"{'='*60}")
    print(f"✅ Successfully closed: {closed_count}")
    print(f"❌ Failed to close: {failed_count}")
    print(f"📊 Total positions processed: {len(positions)}")
    
    # Check remaining positions
    print(f"\n🔍 Checking for remaining positions...")
    remaining_positions = trading_api.get_positions()
    
    if remaining_positions:
        print(f"⚠️  {len(remaining_positions)} position(s) still open:")
        for pos in remaining_positions:
            market = pos.get('market', {})
            contract = pos.get('position', {})
            print(f"   • {market.get('instrumentName', 'Unknown')}: {contract.get('direction')} {contract.get('size')}")
    else:
        print(f"✅ All positions successfully closed!")

if __name__ == "__main__":
    close_all_trades()