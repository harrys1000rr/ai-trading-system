#!/usr/bin/env python3
"""
Single instrument trading test with maximum logging and verification
"""

import requests
import json
import time
import logging
from datetime import datetime

# Maximum logging setup
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('single_trade_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def single_trade_deep_test():
    """Test single trade with maximum detail"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    # Test with EUR/USD - highly liquid and reliable
    TEST_INSTRUMENT = "EUR/USD"
    TEST_EPIC = "CS.D.EURUSD.TODAY.IP"
    TEST_SIZE = 1000000.0  # 1 million size - much larger
    
    logger.info("="*70)
    logger.info("SINGLE TRADE DEEP TEST - MAXIMUM LOGGING")
    logger.info("="*70)
    logger.info(f"Target: {TEST_INSTRUMENT} ({TEST_EPIC})")
    logger.info(f"Size: {TEST_SIZE}")
    logger.info(f"Test Time: {datetime.now()}")
    
    # Phase 1: Authentication
    logger.info(f"\n🔐 PHASE 1: AUTHENTICATION")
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
        return False
    
    cst = auth_response.headers.get('CST')
    security_token = auth_response.headers.get('X-SECURITY-TOKEN')
    
    session.headers.update({
        'CST': cst,
        'X-SECURITY-TOKEN': security_token,
        **headers
    })
    
    logger.info(f"✅ Authenticated - CST: {cst[:20]}...")
    
    # Phase 2: Pre-trade analysis
    logger.info(f"\n📊 PHASE 2: PRE-TRADE ANALYSIS")
    
    # Get initial positions
    initial_pos_response = session.get(f"{base_url}/positions", timeout=15)
    initial_positions = initial_pos_response.json().get('positions', []) if initial_pos_response.status_code == 200 else []
    
    logger.info(f"Initial position count: {len(initial_positions)}")
    
    # Get market data
    market_response = session.get(f"{base_url}/markets/{TEST_EPIC}", timeout=15)
    
    if market_response.status_code != 200:
        logger.error(f"❌ Market data failed: {market_response.text}")
        return False
    
    market_data = market_response.json()
    snapshot = market_data.get('snapshot', {})
    
    logger.info(f"Market Status: {snapshot.get('marketStatus')}")
    logger.info(f"Bid/Offer: {snapshot.get('bid')}/{snapshot.get('offer')}")
    logger.info(f"Market data keys: {list(market_data.keys())}")
    
    # Phase 3: Trade execution
    logger.info(f"\n🎯 PHASE 3: TRADE EXECUTION")
    
    trade_data = {
        "epic": TEST_EPIC,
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
    
    logger.info(f"Trade payload: {json.dumps(trade_data, indent=2)}")
    
    # Execute trade
    trade_start = time.time()
    trade_response = session.post(f"{base_url}/positions/otc", json=trade_data, timeout=30)
    trade_end = time.time()
    
    logger.info(f"Trade execution time: {trade_end - trade_start:.3f}s")
    logger.info(f"Trade response status: {trade_response.status_code}")
    logger.info(f"Trade response headers: {dict(trade_response.headers)}")
    
    if trade_response.content:
        trade_result = trade_response.json()
        logger.info(f"Trade response body: {json.dumps(trade_result, indent=2)}")
    else:
        logger.warning("Empty trade response body")
        return False
    
    if trade_response.status_code not in [200, 201]:
        logger.error(f"❌ Trade failed with status {trade_response.status_code}")
        return False
    
    deal_ref = trade_result.get('dealReference')
    if not deal_ref:
        logger.error(f"❌ No deal reference received")
        return False
    
    logger.info(f"✅ Deal submitted successfully: {deal_ref}")
    
    # Phase 4: Immediate verification (multiple attempts)
    logger.info(f"\n🔍 PHASE 4: IMMEDIATE VERIFICATION")
    
    for attempt in range(1, 6):  # Try 5 times
        logger.info(f"Verification attempt {attempt}/5...")
        
        # Check positions immediately
        pos_response = session.get(f"{base_url}/positions", timeout=15)
        if pos_response.status_code == 200:
            current_positions = pos_response.json().get('positions', [])
            new_position_count = len(current_positions) - len(initial_positions)
            
            logger.info(f"  Position count: {len(current_positions)} (net change: {new_position_count})")
            
            if new_position_count > 0:
                logger.info(f"  🎉 NEW POSITION DETECTED!")
                # Show new positions
                for pos in current_positions[len(initial_positions):]:
                    market = pos.get('market', {})
                    contract = pos.get('position', {})
                    logger.info(f"    • {market.get('instrumentName')}: {contract.get('direction')} {contract.get('size')}")
                    logger.info(f"      Deal ID: {contract.get('dealId')}")
                break
        
        time.sleep(1)  # Wait 1 second between checks
    
    # Phase 5: Deal confirmation attempts
    logger.info(f"\n📋 PHASE 5: DEAL CONFIRMATION ANALYSIS")
    
    for attempt in range(1, 4):  # Try 3 times with delays
        logger.info(f"Confirmation attempt {attempt}/3...")
        
        conf_response = session.get(f"{base_url}/confirms/{deal_ref}", timeout=15)
        logger.info(f"  Confirmation status: {conf_response.status_code}")
        
        if conf_response.status_code == 200:
            conf_data = conf_response.json()
            logger.info(f"  Confirmation data: {json.dumps(conf_data, indent=2)}")
            
            deal_status = conf_data.get('dealStatus', 'Unknown')
            reason = conf_data.get('reason', 'N/A')
            
            logger.info(f"  Deal Status: {deal_status}")
            logger.info(f"  Reason: {reason}")
            
            if deal_status == 'ACCEPTED':
                logger.info(f"  ✅ Deal confirmed as ACCEPTED!")
                break
            elif deal_status == 'REJECTED':
                logger.error(f"  ❌ Deal REJECTED: {reason}")
                break
                
        elif conf_response.status_code == 404:
            logger.warning(f"  ⚠️ Deal not found (may still be processing)")
            
        elif conf_response.status_code == 500:
            logger.error(f"  ❌ Server error: {conf_response.text}")
            
        else:
            logger.warning(f"  ⚠️ Unexpected status: {conf_response.status_code}")
        
        if attempt < 3:
            wait_time = attempt * 2  # Wait 2, 4 seconds
            logger.info(f"  Waiting {wait_time} seconds...")
            time.sleep(wait_time)
    
    # Phase 6: Final account state
    logger.info(f"\n📊 PHASE 6: FINAL ACCOUNT STATE")
    
    # Final position check
    final_pos_response = session.get(f"{base_url}/positions", timeout=15)
    if final_pos_response.status_code == 200:
        final_positions = final_pos_response.json().get('positions', [])
        total_change = len(final_positions) - len(initial_positions)
        
        logger.info(f"Final position count: {len(final_positions)}")
        logger.info(f"Net position change: {total_change}")
        
        if final_positions:
            logger.info(f"All current positions:")
            for i, pos in enumerate(final_positions, 1):
                market = pos.get('market', {})
                contract = pos.get('position', {})
                logger.info(f"  {i}. {market.get('instrumentName', 'Unknown')}")
                logger.info(f"     Epic: {market.get('epic')}")
                logger.info(f"     Direction: {contract.get('direction')} {contract.get('size')}")
                logger.info(f"     Deal ID: {contract.get('dealId')}")
                logger.info(f"     Created: {contract.get('createdDate', 'N/A')}")
    
    # Check account balance/activity
    try:
        account_response = session.get(f"{base_url}/accounts", timeout=15)
        if account_response.status_code == 200:
            account_data = account_response.json()
            logger.info(f"Account data keys: {list(account_data.keys())}")
            
            if 'accounts' in account_data:
                for account in account_data['accounts']:
                    balance = account.get('balance', {})
                    logger.info(f"Account balance: {balance.get('balance', 'N/A')} {balance.get('currency', '')}")
    except Exception as e:
        logger.warning(f"Could not get account data: {e}")
    
    # Final verdict
    logger.info(f"\n" + "="*70)
    logger.info("FINAL TEST VERDICT")
    logger.info("="*70)
    
    final_pos_count = len(final_positions) if 'final_positions' in locals() else len(initial_positions)
    success = final_pos_count > len(initial_positions)
    
    if success:
        logger.info(f"✅ SUCCESS: Trade executed and position created!")
        logger.info(f"📈 New positions: {final_pos_count - len(initial_positions)}")
    else:
        logger.error(f"❌ FAILURE: Trade submitted but no position created")
        logger.error(f"📊 Position count unchanged: {len(initial_positions)} -> {final_pos_count}")
    
    logger.info(f"🏁 Single trade test completed")
    logger.info(f"📄 Detailed log saved to: single_trade_test.log")
    
    return success

if __name__ == "__main__":
    single_trade_deep_test()