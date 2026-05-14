#!/usr/bin/env python3
"""
Enhanced trading script with comprehensive logging and verification
"""

import requests
import json
import time
import logging
from datetime import datetime

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_session.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def execute_signal_based_trade(instrument_name: str, epic: str, direction: str, confidence: float, reason: str):
    """Execute a single trade based on trading signal"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    logger.info("="*60)
    logger.info(f"SIGNAL-BASED TRADE EXECUTION: {instrument_name}")
    logger.info("="*60)
    logger.info(f"Instrument: {instrument_name}")
    logger.info(f"Epic: {epic}")
    logger.info(f"Direction: {direction}")
    logger.info(f"Confidence: {confidence:.1f}%")
    logger.info(f"Reason: {reason}")
    logger.info(f"Session Time: {datetime.now()}")
    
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
    
    logger.info(f"\n🔐 AUTHENTICATION")
    
    try:
        auth_response = session.post(f"{base_url}/session", json=auth_data, headers=headers, timeout=20)
        
        if auth_response.status_code == 200:
            logger.info("✅ Authentication successful")
            
            cst = auth_response.headers.get('CST')
            security_token = auth_response.headers.get('X-SECURITY-TOKEN')
            
            session.headers.update({
                'CST': cst,
                'X-SECURITY-TOKEN': security_token,
                **headers
            })
            
        else:
            logger.error(f"❌ Authentication failed: {auth_response.text}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Authentication error: {e}")
        return False
    
    # Execute the trade
    try:
        # Get market information
        logger.info(f"\n📊 Getting market information for {instrument_name}...")
        market_response = session.get(f"{base_url}/markets/{epic}", timeout=15)
        
        if market_response.status_code != 200:
            logger.error(f"❌ Market info failed: {market_response.text}")
            return False
        
        market_data = market_response.json()
        snapshot = market_data.get('snapshot', {})
        market_status = snapshot.get('marketStatus', 'Unknown')
        bid = snapshot.get('bid')
        offer = snapshot.get('offer')
        
        logger.info(f"Market status: {market_status}")
        logger.info(f"Bid: {bid}, Offer: {offer}")
        
        if market_status != 'TRADEABLE':
            logger.warning(f"⚠️ Market not tradeable: {market_status}")
            return False
        
        # Prepare trade
        trade_size = 1.0  # Standard position size
        trade_data = {
            "epic": epic,
            "expiry": "-",
            "direction": direction,
            "size": trade_size,
            "orderType": "MARKET",
            "timeInForce": "FILL_OR_KILL",
            "forceOpen": True,
            "guaranteedStop": False,
            "currencyCode": "GBP"
        }
        
        logger.info(f"\n🎯 EXECUTING TRADE")
        logger.info(f"Trade data: {json.dumps(trade_data, indent=2)}")
        
        # Execute trade
        trade_response = session.post(
            f"{base_url}/positions/otc",
            json=trade_data,
            timeout=30
        )
        
        logger.info(f"Trade response status: {trade_response.status_code}")
        
        if trade_response.content:
            response_data = trade_response.json()
            logger.info(f"Response: {json.dumps(response_data, indent=2)}")
        else:
            response_data = {}
        
        # Check if successful
        if trade_response.status_code in [200, 201]:
            deal_ref = response_data.get('dealReference')
            
            if deal_ref:
                logger.info(f"✅ TRADE EXECUTED SUCCESSFULLY!")
                logger.info(f"Deal reference: {deal_ref}")
                
                # Wait for confirmation
                time.sleep(3)
                confirmation_status = verify_deal_confirmation(session, base_url, deal_ref, instrument_name)
                
                if confirmation_status:
                    logger.info(f"🎉 TRADE CONFIRMED: {instrument_name} {direction} {trade_size}")
                    return True
                else:
                    logger.error(f"❌ Trade confirmation failed")
                    return False
            else:
                logger.error(f"❌ No deal reference in response")
                return False
        else:
            logger.error(f"❌ Trade failed with status {trade_response.status_code}")
            logger.error(f"Error: {trade_response.text}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Trade execution error: {e}")
        return False

def enhanced_trading_session():
    """Execute trading with comprehensive logging and verification"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    logger.info("="*60)
    logger.info("ENHANCED TRADING SESSION STARTED")
    logger.info("="*60)
    logger.info(f"API Key: {API_KEY}")
    logger.info(f"Username: {USERNAME}")
    logger.info(f"Session Time: {datetime.now()}")
    
    # Selected high-probability instruments
    instruments = {
        'FTSE 100': 'IX.D.FTSE.DAILY.IP',
        'EUR/USD': 'CS.D.EURUSD.TODAY.IP',
        'GBP/USD': 'CS.D.GBPUSD.TODAY.IP', 
        'Bitcoin': 'CS.D.BITCOIN.TODAY.IP',
        'Apple Inc': 'UA.D.AAPL.CASH.IP'
    }
    
    logger.info(f"Target instruments: {len(instruments)}")
    for name, epic in instruments.items():
        logger.info(f"  • {name}: {epic}")
    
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
    
    logger.info(f"\n🔐 AUTHENTICATION PHASE")
    logger.info(f"Endpoint: {base_url}/session")
    logger.info(f"Headers: {headers}")
    
    try:
        auth_response = session.post(f"{base_url}/session", json=auth_data, headers=headers, timeout=20)
        
        logger.info(f"Auth response status: {auth_response.status_code}")
        logger.info(f"Auth response headers: {dict(auth_response.headers)}")
        
        if auth_response.status_code == 200:
            logger.info("✅ Authentication successful")
            response_data = auth_response.json()
            logger.info(f"Auth response data keys: {list(response_data.keys())}")
            
            # Get tokens
            cst = auth_response.headers.get('CST')
            security_token = auth_response.headers.get('X-SECURITY-TOKEN')
            
            logger.info(f"CST token: {cst[:30]}...")
            logger.info(f"Security token: {security_token[:30]}...")
            
            session.headers.update({
                'CST': cst,
                'X-SECURITY-TOKEN': security_token,
                **headers
            })
            
        else:
            logger.error(f"❌ Authentication failed: {auth_response.text}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Authentication error: {e}")
        return False
    
    # Pre-trade position check
    logger.info(f"\n📊 PRE-TRADE POSITION CHECK")
    initial_positions = get_current_positions(session, base_url)
    logger.info(f"Initial position count: {len(initial_positions)}")
    
    # Trading phase
    logger.info(f"\n🎯 TRADING PHASE STARTED")
    successful_trades = []
    failed_trades = []
    
    for i, (name, epic) in enumerate(instruments.items(), 1):
        logger.info(f"\n" + "="*50)
        logger.info(f"TRADE {i}/{len(instruments)}: {name}")
        logger.info(f"Epic: {epic}")
        logger.info(f"="*50)
        
        try:
            # Step 1: Get market information
            logger.info(f"Step 1: Getting market information...")
            market_response = session.get(f"{base_url}/markets/{epic}", timeout=15)
            
            logger.info(f"Market info status: {market_response.status_code}")
            
            if market_response.status_code != 200:
                logger.error(f"❌ Market info failed: {market_response.text}")
                failed_trades.append(f"{name}: Market info unavailable")
                continue
            
            market_data = market_response.json()
            snapshot = market_data.get('snapshot', {})
            market_status = snapshot.get('marketStatus', 'Unknown')
            bid = snapshot.get('bid')
            offer = snapshot.get('offer')
            
            logger.info(f"Market status: {market_status}")
            logger.info(f"Bid: {bid}")
            logger.info(f"Offer: {offer}")
            
            if market_status != 'TRADEABLE':
                logger.warning(f"⚠️ Market not tradeable: {market_status}")
                failed_trades.append(f"{name}: Not tradeable ({market_status})")
                continue
            
            # Step 2: Prepare trade
            trade_size = 0.5  # Increased size for better visibility
            trade_data = {
                "epic": epic,
                "expiry": "-",
                "direction": "BUY",
                "size": trade_size,
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL",
                "forceOpen": True,
                "guaranteedStop": False,
                "currencyCode": "GBP"
            }
            
            logger.info(f"Step 2: Preparing trade...")
            logger.info(f"Trade data: {json.dumps(trade_data, indent=2)}")
            
            # Step 3: Execute trade
            logger.info(f"Step 3: Executing trade...")
            trade_start_time = time.time()
            
            trade_response = session.post(
                f"{base_url}/positions/otc",
                json=trade_data,
                timeout=30
            )
            
            trade_end_time = time.time()
            execution_time = trade_end_time - trade_start_time
            
            logger.info(f"Trade execution time: {execution_time:.2f}s")
            logger.info(f"Trade response status: {trade_response.status_code}")
            logger.info(f"Trade response headers: {dict(trade_response.headers)}")
            
            if trade_response.content:
                response_data = trade_response.json()
                logger.info(f"Trade response data: {json.dumps(response_data, indent=2)}")
            else:
                logger.warning("Empty trade response body")
                response_data = {}
            
            # Step 4: Analyze response
            if trade_response.status_code in [200, 201]:
                deal_ref = response_data.get('dealReference')
                
                if deal_ref:
                    logger.info(f"✅ Trade submitted successfully!")
                    logger.info(f"Deal reference: {deal_ref}")
                    
                    # Step 5: Wait and verify deal confirmation
                    logger.info(f"Step 5: Waiting for deal confirmation...")
                    time.sleep(3)  # Wait for processing
                    
                    confirmation_status = verify_deal_confirmation(session, base_url, deal_ref, name)
                    
                    if confirmation_status:
                        successful_trades.append({
                            'name': name,
                            'epic': epic,
                            'dealReference': deal_ref,
                            'direction': 'BUY',
                            'size': trade_size,
                            'confirmed': True
                        })
                        logger.info(f"🎉 Trade confirmed and logged as successful")
                    else:
                        failed_trades.append(f"{name}: Deal confirmation failed")
                        logger.error(f"❌ Deal confirmation failed")
                
                else:
                    logger.error(f"❌ No deal reference in response")
                    failed_trades.append(f"{name}: No deal reference")
                    
            else:
                logger.error(f"❌ Trade failed with status {trade_response.status_code}")
                logger.error(f"Error response: {trade_response.text}")
                failed_trades.append(f"{name}: HTTP {trade_response.status_code}")
            
            # Step 6: Immediate position check
            logger.info(f"Step 6: Checking positions after trade...")
            current_positions = get_current_positions(session, base_url)
            logger.info(f"Position count after trade: {len(current_positions)}")
            
            # Delay between trades
            time.sleep(2)
            
        except Exception as e:
            logger.error(f"❌ Trade execution error: {e}")
            failed_trades.append(f"{name}: Exception - {str(e)}")
    
    # Final verification
    logger.info(f"\n" + "="*60)
    logger.info("FINAL VERIFICATION PHASE")
    logger.info(f"="*60)
    
    logger.info(f"Waiting 5 seconds for all trades to settle...")
    time.sleep(5)
    
    final_positions = get_current_positions(session, base_url)
    new_positions_count = len(final_positions) - len(initial_positions)
    
    logger.info(f"Initial positions: {len(initial_positions)}")
    logger.info(f"Final positions: {len(final_positions)}")
    logger.info(f"New positions created: {new_positions_count}")
    
    # Summary
    logger.info(f"\n" + "="*60)
    logger.info("SESSION SUMMARY")
    logger.info(f"="*60)
    logger.info(f"✅ Successful trades: {len(successful_trades)}")
    logger.info(f"❌ Failed trades: {len(failed_trades)}")
    logger.info(f"📊 Success rate: {len(successful_trades)}/{len(instruments)} ({len(successful_trades)/len(instruments)*100:.1f}%)")
    logger.info(f"📈 Actual new positions: {new_positions_count}")
    
    if successful_trades:
        logger.info(f"\n✅ SUCCESSFUL TRADES:")
        for trade in successful_trades:
            logger.info(f"  • {trade['name']}: {trade['direction']} {trade['size']} (Deal: {trade['dealReference']})")
    
    if failed_trades:
        logger.info(f"\n❌ FAILED TRADES:")
        for failure in failed_trades:
            logger.info(f"  • {failure}")
    
    # Show all current positions
    if final_positions:
        logger.info(f"\n📋 ALL CURRENT POSITIONS:")
        for i, pos in enumerate(final_positions, 1):
            market = pos.get('market', {})
            contract = pos.get('position', {})
            logger.info(f"  {i}. {market.get('instrumentName', 'Unknown')}")
            logger.info(f"     Epic: {market.get('epic', 'N/A')}")
            logger.info(f"     Direction: {contract.get('direction', 'N/A')}")
            logger.info(f"     Size: {contract.get('size', 'N/A')}")
            logger.info(f"     Deal ID: {contract.get('dealId', 'N/A')}")
    
    logger.info(f"\n🏁 ENHANCED TRADING SESSION COMPLETED")
    logger.info(f"Session log saved to: trading_session.log")
    
    return len(successful_trades) > 0

def get_current_positions(session, base_url):
    """Get current positions with logging"""
    try:
        response = session.get(f"{base_url}/positions", timeout=15)
        if response.status_code == 200:
            data = response.json()
            return data.get('positions', [])
        else:
            logger.error(f"Failed to get positions: {response.status_code}")
            return []
    except Exception as e:
        logger.error(f"Error getting positions: {e}")
        return []

def verify_deal_confirmation(session, base_url, deal_ref, instrument_name):
    """Verify deal confirmation with detailed logging"""
    logger.info(f"Verifying deal confirmation for {instrument_name}...")
    logger.info(f"Deal reference: {deal_ref}")
    
    try:
        confirmation_response = session.get(f"{base_url}/confirms/{deal_ref}", timeout=15)
        
        logger.info(f"Confirmation status: {confirmation_response.status_code}")
        
        if confirmation_response.status_code == 200:
            confirmation_data = confirmation_response.json()
            logger.info(f"Confirmation data: {json.dumps(confirmation_data, indent=2)}")
            
            deal_status = confirmation_data.get('dealStatus', 'Unknown')
            reason = confirmation_data.get('reason', 'N/A')
            affected_deals = confirmation_data.get('affectedDeals', [])
            
            logger.info(f"Deal status: {deal_status}")
            logger.info(f"Reason: {reason}")
            
            if affected_deals:
                logger.info(f"Affected deals: {len(affected_deals)}")
                for deal in affected_deals:
                    logger.info(f"  Deal ID: {deal.get('dealId', 'N/A')}")
                    logger.info(f"  Status: {deal.get('dealStatus', 'N/A')}")
            
            return deal_status == 'ACCEPTED'
            
        elif confirmation_response.status_code == 404:
            logger.warning(f"Deal confirmation not found - deal may still be processing")
            return False
        else:
            logger.error(f"Confirmation check failed: {confirmation_response.status_code}")
            logger.error(f"Response: {confirmation_response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error verifying deal confirmation: {e}")
        return False

if __name__ == "__main__":
    enhanced_trading_session()