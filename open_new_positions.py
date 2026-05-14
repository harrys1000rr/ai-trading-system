#!/usr/bin/env python3
"""
Open new positions on IG Markets - using working API
"""

import requests
import json
import time

def open_new_positions():
    """Open new test positions on multiple instruments"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    print("🚀 Opening New Positions on IG Markets")
    print("=" * 50)
    
    # Instruments to trade
    instruments = {
        'FTSE 100': 'IX.D.FTSE.DAILY.IP',
        'US Tech 100': 'IX.D.NASDAQ.DAILY.IP', 
        'Germany 40': 'IX.D.DAX.DAILY.IP',
        'Wall Street': 'IX.D.DOW.DAILY.IP',
        'EUR/GBP': 'CS.D.EURGBP.TODAY.IP',
        'EUR/USD': 'CS.D.EURUSD.TODAY.IP',
        'GBP/USD': 'CS.D.GBPUSD.TODAY.IP',
        'USD/JPY': 'CS.D.USDJPY.TODAY.IP',
        'Bitcoin': 'CS.D.BITCOIN.TODAY.IP',
        'Ether': 'CS.D.ETHEREUM.TODAY.IP',
        'Spot Gold': 'CS.D.CFIGOLD.TODAY.IP',
        'Oil - US Crude': 'CC.D.CL.USS.IP',
        'Oil - Brent Crude': 'CC.D.LCO.USS.IP',
        'Barclays PLC': 'KA.D.BARC.CASH.IP',
        'Lloyds Banking Group PLC': 'KA.D.LLOY.CASH.IP',
        'Tesco PLC': 'KA.D.TSCO.CASH.IP',
        'Amazon.com Inc (24 Hours)': 'UA.D.AMZN.CASH.IP',
        'Apple Inc (24 Hours)': 'UA.D.AAPL.CASH.IP',
        'Tesla Motors Inc (24 Hours)': 'UA.D.TSLA.CASH.IP'
    }
    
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
    print(f"\n📊 Will attempt trades on {len(instruments)} instruments...")
    
    successful_trades = []
    failed_trades = []
    
    for i, (name, epic) in enumerate(instruments.items(), 1):
        print(f"\n🎯 {i:2}/{len(instruments)} - {name}")
        print(f"     Epic: {epic}")
        
        try:
            # Check market status first
            market_response = session.get(f"{base_url}/markets/{epic}", timeout=15)
            
            if market_response.status_code != 200:
                print(f"     ❌ Market info unavailable")
                failed_trades.append(f"{name}: Market info unavailable")
                continue
            
            market_data = market_response.json()
            market_status = market_data.get('snapshot', {}).get('marketStatus', 'Unknown')
            bid = market_data.get('snapshot', {}).get('bid')
            offer = market_data.get('snapshot', {}).get('offer')
            
            print(f"     Status: {market_status}")
            if bid and offer:
                print(f"     Prices: Bid {bid} / Offer {offer}")
            
            if market_status != 'TRADEABLE':
                print(f"     ⚠️  Market not tradeable")
                failed_trades.append(f"{name}: Not tradeable ({market_status})")
                continue
            
            # Place BUY trade
            trade_data = {
                "epic": epic,
                "expiry": "-",
                "direction": "BUY",
                "size": 0.1,  # Small size
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL",
                "forceOpen": True,
                "guaranteedStop": False,
                "currencyCode": "GBP"  # Default currency
            }
            
            print(f"     🔄 Placing BUY 0.1...")
            
            trade_response = session.post(
                f"{base_url}/positions/otc",
                json=trade_data,
                timeout=30
            )
            
            print(f"     Response: {trade_response.status_code}")
            
            if trade_response.status_code in [200, 201]:
                result = trade_response.json()
                deal_ref = result.get('dealReference')
                
                if deal_ref:
                    print(f"     ✅ SUCCESS! Deal: {deal_ref}")
                    successful_trades.append({
                        'name': name,
                        'epic': epic,
                        'dealReference': deal_ref,
                        'direction': 'BUY',
                        'size': 0.1
                    })
                else:
                    print(f"     ⚠️  No deal reference: {result}")
                    failed_trades.append(f"{name}: No deal reference")
            
            elif trade_response.status_code == 400:
                error = trade_response.json() if trade_response.content else {}
                error_code = error.get('errorCode', 'Unknown')
                print(f"     ❌ Bad request: {error_code}")
                failed_trades.append(f"{name}: {error_code}")
                
            else:
                print(f"     ❌ Failed: {trade_response.status_code}")
                failed_trades.append(f"{name}: HTTP {trade_response.status_code}")
            
            # Small delay between trades
            time.sleep(1)
            
        except Exception as e:
            print(f"     ❌ Error: {e}")
            failed_trades.append(f"{name}: {str(e)}")
    
    # Final summary
    print(f"\n{'='*70}")
    print("🏁 TRADING SESSION COMPLETE")
    print(f"{'='*70}")
    print(f"✅ Successful trades: {len(successful_trades)}")
    print(f"❌ Failed trades: {len(failed_trades)}")
    print(f"📊 Total attempts: {len(instruments)}")
    
    if successful_trades:
        print(f"\n✅ SUCCESSFUL TRADES:")
        for trade in successful_trades:
            print(f"  • {trade['name']}: {trade['direction']} {trade['size']}")
            print(f"    Deal Reference: {trade['dealReference']}")
    
    if failed_trades:
        print(f"\n❌ FAILED TRADES:")
        for failure in failed_trades:
            print(f"  • {failure}")
    
    # Check final position count
    print(f"\n📈 Checking final position count...")
    positions_response = session.get(f"{base_url}/positions", timeout=15)
    
    if positions_response.status_code == 200:
        data = positions_response.json()
        total_positions = len(data.get('positions', []))
        print(f"💼 Total open positions now: {total_positions}")
    
    return len(successful_trades)

if __name__ == "__main__":
    open_new_positions()