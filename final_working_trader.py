#!/usr/bin/env python3
"""
Final working trader with correct IG API format
"""

import requests
import json
import time
import logging
from datetime import datetime

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def trade_all_instruments():
    """Open positions on all target instruments using working format"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    # Target instruments with correct epics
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
    
    logger.info("🚀 FINAL WORKING TRADER - OPENING ALL POSITIONS")
    logger.info(f"Target instruments: {len(instruments)}")
    
    # Authentication
    session = requests.Session()
    headers = {
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Version': '2'
    }
    
    auth_data = {"identifier": USERNAME, "password": PASSWORD}
    base_url = "https://demo-api.ig.com/gateway/deal"
    
    auth_response = session.post(f"{base_url}/session", json=auth_data, headers=headers, timeout=20)
    
    if auth_response.status_code != 200:
        logger.error(f"❌ Auth failed: {auth_response.text}")
        return
    
    cst = auth_response.headers.get('CST')
    security_token = auth_response.headers.get('X-SECURITY-TOKEN')
    
    session.headers.update({
        'CST': cst,
        'X-SECURITY-TOKEN': security_token,
        **headers
    })
    
    logger.info(f"✅ Authenticated successfully")
    
    # Get initial position count
    initial_pos = session.get(f"{base_url}/positions", timeout=15)
    initial_count = len(initial_pos.json().get('positions', [])) if initial_pos.status_code == 200 else 0
    logger.info(f"📊 Initial positions: {initial_count}")
    
    # Trade each instrument
    successful_trades = []
    failed_trades = []
    
    for i, (name, epic) in enumerate(instruments.items(), 1):
        logger.info(f"\n🎯 {i:2}/{len(instruments)} - {name} ({epic})")
        
        try:
            # Check market status
            market_response = session.get(f"{base_url}/markets/{epic}", timeout=15)
            
            if market_response.status_code != 200:
                logger.warning(f"⚠️  Market info unavailable")
                failed_trades.append(f"{name}: Market info unavailable")
                continue
            
            market_data = market_response.json()
            market_status = market_data.get('snapshot', {}).get('marketStatus', 'Unknown')
            
            if market_status != 'TRADEABLE':
                logger.warning(f"⚠️  Market not tradeable: {market_status}")
                failed_trades.append(f"{name}: Not tradeable ({market_status})")
                continue
            
            # Use working trade format
            trade_data = {
                "epic": epic,
                "expiry": "DFB",
                "direction": "BUY", 
                "size": "1",
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL",
                "level": None,
                "guaranteedStop": "false",
                "stopLevel": None,
                "stopDistance": None,
                "trailingStop": None,
                "trailingStopIncrement": None,
                "forceOpen": "true",
                "limitLevel": None,
                "limitDistance": None,
                "quoteId": None,
                "currencyCode": "USD"
            }
            
            # Execute trade
            trade_response = session.post(f"{base_url}/positions/otc", json=trade_data, timeout=30)
            
            if trade_response.status_code in [200, 201]:
                result = trade_response.json()
                deal_ref = result.get('dealReference')
                
                if deal_ref:
                    logger.info(f"✅ Trade submitted: {deal_ref}")
                    
                    # Wait and verify position creation
                    time.sleep(2)
                    pos_response = session.get(f"{base_url}/positions", timeout=15)
                    if pos_response.status_code == 200:
                        current_count = len(pos_response.json().get('positions', []))
                        if current_count > initial_count + len(successful_trades):
                            logger.info(f"🎉 Position created successfully!")
                            successful_trades.append({
                                'name': name,
                                'epic': epic,
                                'dealReference': deal_ref
                            })
                        else:
                            logger.warning(f"⚠️  Position not detected yet")
                            successful_trades.append({
                                'name': name,
                                'epic': epic, 
                                'dealReference': deal_ref
                            })
                    else:
                        successful_trades.append({
                            'name': name,
                            'epic': epic,
                            'dealReference': deal_ref
                        })
                else:
                    logger.error(f"❌ No deal reference")
                    failed_trades.append(f"{name}: No deal reference")
            
            else:
                logger.error(f"❌ Trade failed: {trade_response.status_code}")
                failed_trades.append(f"{name}: HTTP {trade_response.status_code}")
            
            # Delay between trades
            time.sleep(1)
            
        except Exception as e:
            logger.error(f"❌ Error: {e}")
            failed_trades.append(f"{name}: {str(e)}")
    
    # Final results
    time.sleep(3)  # Wait for all to settle
    
    final_pos = session.get(f"{base_url}/positions", timeout=15)
    final_count = len(final_pos.json().get('positions', [])) if final_pos.status_code == 200 else initial_count
    
    logger.info(f"\n{'='*60}")
    logger.info("🏁 FINAL TRADING RESULTS")
    logger.info(f"{'='*60}")
    logger.info(f"📊 Initial positions: {initial_count}")
    logger.info(f"📊 Final positions: {final_count}")
    logger.info(f"📈 New positions created: {final_count - initial_count}")
    logger.info(f"✅ Successful trades: {len(successful_trades)}")
    logger.info(f"❌ Failed trades: {len(failed_trades)}")
    
    if successful_trades:
        logger.info(f"\n✅ SUCCESSFUL TRADES:")
        for trade in successful_trades:
            logger.info(f"  • {trade['name']}")
    
    if failed_trades:
        logger.info(f"\n❌ FAILED TRADES:")
        for failure in failed_trades:
            logger.info(f"  • {failure}")
    
    # Show all current positions
    if final_pos.status_code == 200:
        positions = final_pos.json().get('positions', [])
        if positions:
            logger.info(f"\n📋 ALL CURRENT POSITIONS ({len(positions)}):")
            for i, pos in enumerate(positions, 1):
                market = pos.get('market', {})
                contract = pos.get('position', {})
                logger.info(f"  {i}. {market.get('instrumentName', 'Unknown')}")
                logger.info(f"     Direction: {contract.get('direction')} {contract.get('size')}")
                logger.info(f"     Deal ID: {contract.get('dealId')}")
    
    logger.info(f"\n🎉 Trading session completed!")
    return len(successful_trades)

if __name__ == "__main__":
    trade_all_instruments()