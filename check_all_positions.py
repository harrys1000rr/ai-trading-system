#!/usr/bin/env python3
"""
Check all positions and provide detailed analysis
"""

import requests
import json

def check_all_positions():
    """Get detailed view of all positions"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    print("🔍 Comprehensive Position Analysis")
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
    print(f"\n📊 Getting ALL positions...")
    positions_response = session.get(f"{base_url}/positions", timeout=20)
    
    if positions_response.status_code == 200:
        data = positions_response.json()
        positions = data.get('positions', [])
        
        print(f"📈 Total positions found: {len(positions)}")
        
        if not positions:
            print("🎉 NO POSITIONS FOUND - All clear!")
            return
        
        print(f"\n{'='*80}")
        print("DETAILED POSITION ANALYSIS")
        print(f"{'='*80}")
        
        buy_positions = []
        sell_positions = []
        
        for i, pos in enumerate(positions, 1):
            market = pos.get('market', {})
            contract = pos.get('position', {})
            
            instrument_name = market.get('instrumentName', 'Unknown')
            epic = market.get('epic', 'N/A')
            direction = contract.get('direction', 'N/A')
            size = contract.get('size', 'N/A')
            deal_id = contract.get('dealId', 'N/A')
            unrealised_pl = contract.get('unrealisedPL', 'N/A')
            created_date = contract.get('createdDate', 'N/A')
            
            print(f"\n{i:2}. {instrument_name}")
            print(f"    Epic: {epic}")
            print(f"    Direction: {direction}")
            print(f"    Size: {size}")
            print(f"    Deal ID: {deal_id}")
            print(f"    P&L: {unrealised_pl}")
            print(f"    Created: {created_date}")
            
            # Categorize positions
            if direction == 'BUY':
                buy_positions.append(pos)
            elif direction == 'SELL':
                sell_positions.append(pos)
        
        print(f"\n{'='*60}")
        print("POSITION SUMMARY")
        print(f"{'='*60}")
        print(f"📊 Total positions: {len(positions)}")
        print(f"🟢 BUY positions: {len(buy_positions)}")
        print(f"🔴 SELL positions: {len(sell_positions)}")
        
        # Check if we can net positions
        if len(buy_positions) > 0 and len(sell_positions) > 0:
            print(f"\n⚖️  NETTING ANALYSIS:")
            print(f"You have both BUY and SELL positions.")
            print(f"These might naturally offset each other.")
            
            # Check for same instrument
            buy_epics = {pos['market']['epic'] for pos in buy_positions}
            sell_epics = {pos['market']['epic'] for pos in sell_positions}
            common_epics = buy_epics.intersection(sell_epics)
            
            if common_epics:
                print(f"📋 Common instruments with both BUY and SELL:")
                for epic in common_epics:
                    buy_size = sum(pos['position']['size'] for pos in buy_positions if pos['market']['epic'] == epic)
                    sell_size = sum(pos['position']['size'] for pos in sell_positions if pos['market']['epic'] == epic)
                    net_exposure = buy_size - sell_size
                    
                    print(f"  {epic}:")
                    print(f"    BUY total: {buy_size}")
                    print(f"    SELL total: {sell_size}")
                    print(f"    Net exposure: {net_exposure} ({'BUY' if net_exposure > 0 else 'SELL' if net_exposure < 0 else 'NEUTRAL'})")
        
        print(f"\n🤔 POSSIBLE REASONS FOR PERSISTENCE:")
        print(f"1. Positions might be in 'pending' state")
        print(f"2. Market might be closed for this instrument")
        print(f"3. Demo account might have different rules")
        print(f"4. Positions might auto-close at market open/close")
        
        # Try to get market information
        print(f"\n📈 MARKET STATUS CHECK:")
        unique_epics = {pos['market']['epic'] for pos in positions}
        for epic in unique_epics:
            try:
                market_response = session.get(f"{base_url}/markets/{epic}", timeout=10)
                if market_response.status_code == 200:
                    market_data = market_response.json()
                    market_status = market_data.get('snapshot', {}).get('marketStatus', 'Unknown')
                    print(f"  {epic}: {market_status}")
                else:
                    print(f"  {epic}: Could not get status")
            except:
                print(f"  {epic}: Error checking status")
    
    else:
        print(f"❌ Failed to get positions: {positions_response.status_code}")
        print(f"Response: {positions_response.text}")

if __name__ == "__main__":
    check_all_positions()