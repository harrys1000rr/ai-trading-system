#!/usr/bin/env python3
"""
Concurrent trading script - opens all positions simultaneously
"""

import requests
import json
import time
import logging
import asyncio
import aiohttp
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ConcurrentTrader:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens (shared across threads)
        self.cst_token = None
        self.security_token = None
        self.auth_lock = threading.Lock()
        
        # NEXT 5 BEST VOLATILE INSTRUMENTS (reliable execution + high volatility)
        self.instruments = {
            'USD/CAD': 'CS.D.USDCAD.TODAY.IP',      # Score: 82.9, Volatility: 74.2, Reliable
            'USD/CHF': 'CS.D.USDCHF.TODAY.IP',      # Score: 80.0, Volatility: 77.3, Reliable
            'GBP/AUD': 'CS.D.GBPAUD.TODAY.IP',      # Score: 78.2, Volatility: 65.3, Cross-pair
            'Nikkei 225': 'IX.D.NIKKEI.DAILY.IP',   # Score: 73.7, Volatility: 55.7, Index
            'AUD/USD': 'CS.D.AUDUSD.TODAY.IP'       # Score: 72.0, Volatility: 53.7, Reliable
        }
    
    def authenticate(self):
        """Authenticate once and get tokens for all threads"""
        logger.info("🔐 Authenticating...")
        
        headers = {
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2'
        }
        
        auth_data = {"identifier": self.USERNAME, "password": self.PASSWORD}
        
        session = requests.Session()
        response = session.post(f"{self.base_url}/session", json=auth_data, headers=headers, timeout=20)
        
        if response.status_code == 200:
            self.cst_token = response.headers.get('CST')
            self.security_token = response.headers.get('X-SECURITY-TOKEN')
            logger.info(f"✅ Authentication successful")
            logger.info(f"CST: {self.cst_token[:20]}...")
            return True
        else:
            logger.error(f"❌ Authentication failed: {response.text}")
            return False
    
    def get_headers(self):
        """Get headers with authentication tokens"""
        return {
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2',
            'CST': self.cst_token,
            'X-SECURITY-TOKEN': self.security_token
        }
    
    def trade_single_instrument(self, name, epic):
        """Trade a single instrument - designed for concurrent execution"""
        thread_id = threading.get_ident()
        logger.info(f"[Thread-{thread_id}] 🎯 Starting {name} ({epic})")
        
        session = requests.Session()
        headers = self.get_headers()
        
        try:
            # Check market status
            market_response = session.get(f"{self.base_url}/markets/{epic}", headers=headers, timeout=15)
            
            if market_response.status_code != 200:
                error_msg = f"Market info unavailable"
                logger.warning(f"[Thread-{thread_id}] ⚠️  {name}: {error_msg}")
                return {"name": name, "success": False, "error": error_msg}
            
            market_data = market_response.json()
            market_status = market_data.get('snapshot', {}).get('marketStatus', 'Unknown')
            bid = market_data.get('snapshot', {}).get('bid')
            offer = market_data.get('snapshot', {}).get('offer')
            
            if market_status != 'TRADEABLE':
                error_msg = f"Not tradeable ({market_status})"
                logger.warning(f"[Thread-{thread_id}] ⚠️  {name}: {error_msg}")
                return {"name": name, "success": False, "error": error_msg}
            
            logger.info(f"[Thread-{thread_id}] 📊 {name}: {market_status}, Bid/Offer: {bid}/{offer}")
            
            # Execute trade using working format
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
            
            trade_start = time.time()
            trade_response = session.post(f"{self.base_url}/positions/otc", json=trade_data, headers=headers, timeout=30)
            trade_time = time.time() - trade_start
            
            if trade_response.status_code in [200, 201]:
                result = trade_response.json()
                deal_ref = result.get('dealReference')
                
                if deal_ref:
                    logger.info(f"[Thread-{thread_id}] ✅ {name}: SUCCESS! Deal: {deal_ref} ({trade_time:.3f}s)")
                    return {
                        "name": name, 
                        "success": True, 
                        "dealReference": deal_ref,
                        "epic": epic,
                        "execution_time": trade_time
                    }
                else:
                    error_msg = "No deal reference"
                    logger.error(f"[Thread-{thread_id}] ❌ {name}: {error_msg}")
                    return {"name": name, "success": False, "error": error_msg}
            
            else:
                error_msg = f"HTTP {trade_response.status_code}"
                logger.error(f"[Thread-{thread_id}] ❌ {name}: Trade failed - {error_msg}")
                return {"name": name, "success": False, "error": error_msg}
        
        except Exception as e:
            error_msg = str(e)
            logger.error(f"[Thread-{thread_id}] ❌ {name}: Exception - {error_msg}")
            return {"name": name, "success": False, "error": error_msg}
    
    def get_position_count(self):
        """Get current position count"""
        try:
            session = requests.Session()
            headers = self.get_headers()
            response = session.get(f"{self.base_url}/positions", headers=headers, timeout=15)
            
            if response.status_code == 200:
                positions = response.json().get('positions', [])
                return len(positions)
        except:
            pass
        return 0
    
    def run_concurrent_trades(self, max_workers=10):
        """Execute all trades concurrently"""
        logger.info("🚀 CONCURRENT TRADER - OPENING ALL POSITIONS SIMULTANEOUSLY")
        logger.info(f"Target instruments: {len(self.instruments)}")
        logger.info(f"Max concurrent threads: {max_workers}")
        
        # Authenticate first
        if not self.authenticate():
            return
        
        # Get initial position count
        initial_positions = self.get_position_count()
        logger.info(f"📊 Initial positions: {initial_positions}")
        
        # Execute all trades concurrently
        start_time = time.time()
        logger.info(f"\n⚡ LAUNCHING ALL TRADES CONCURRENTLY...")
        
        successful_trades = []
        failed_trades = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all trades
            future_to_instrument = {
                executor.submit(self.trade_single_instrument, name, epic): (name, epic)
                for name, epic in self.instruments.items()
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_instrument):
                name, epic = future_to_instrument[future]
                try:
                    result = future.result()
                    if result["success"]:
                        successful_trades.append(result)
                    else:
                        failed_trades.append(result)
                except Exception as e:
                    logger.error(f"❌ {name}: Future exception - {e}")
                    failed_trades.append({"name": name, "success": False, "error": str(e)})
        
        total_time = time.time() - start_time
        
        # Wait for positions to settle
        logger.info(f"\n⏳ Waiting 5 seconds for positions to settle...")
        time.sleep(5)
        
        # Get final position count
        final_positions = self.get_position_count()
        new_positions = final_positions - initial_positions
        
        # Results summary
        logger.info(f"\n{'='*70}")
        logger.info("⚡ CONCURRENT TRADING RESULTS")
        logger.info(f"{'='*70}")
        logger.info(f"⚡ Total execution time: {total_time:.2f} seconds")
        logger.info(f"📊 Initial positions: {initial_positions}")
        logger.info(f"📊 Final positions: {final_positions}")
        logger.info(f"📈 New positions created: {new_positions}")
        logger.info(f"✅ Successful trades: {len(successful_trades)}")
        logger.info(f"❌ Failed trades: {len(failed_trades)}")
        logger.info(f"📊 Success rate: {len(successful_trades)}/{len(self.instruments)} ({len(successful_trades)/len(self.instruments)*100:.1f}%)")
        
        if successful_trades:
            logger.info(f"\n✅ SUCCESSFUL TRADES:")
            avg_exec_time = sum(t.get("execution_time", 0) for t in successful_trades) / len(successful_trades)
            logger.info(f"⚡ Average execution time: {avg_exec_time:.3f}s")
            
            for trade in successful_trades:
                exec_time = trade.get("execution_time", 0)
                logger.info(f"  • {trade['name']}: {trade['dealReference']} ({exec_time:.3f}s)")
        
        if failed_trades:
            logger.info(f"\n❌ FAILED TRADES:")
            for failure in failed_trades:
                logger.info(f"  • {failure['name']}: {failure.get('error', 'Unknown error')}")
        
        logger.info(f"\n🎉 Concurrent trading session completed!")
        logger.info(f"⚡ Speed improvement: {len(self.instruments) * 3 / total_time:.1f}x faster than sequential")
        
        return len(successful_trades)

def main():
    trader = ConcurrentTrader()
    trader.run_concurrent_trades(max_workers=15)

if __name__ == "__main__":
    main()