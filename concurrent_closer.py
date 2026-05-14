#!/usr/bin/env python3
"""
Concurrent Position Closer - High-Speed Bulk Position Closing
Closes all positions simultaneously using ThreadPoolExecutor for maximum speed
"""

import requests
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ConcurrentPositionCloser:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.BASE_URL = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens (shared across all threads)
        self.cst_token = None
        self.security_token = None
        self.auth_lock = Lock()
        
        # Results tracking
        self.closed_count = 0
        self.failed_count = 0
        self.results_lock = Lock()
        self.results = []
    
    def authenticate(self):
        """Authenticate and get tokens for all threads to use"""
        session = requests.Session()
        session.headers.update({
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': 'application/json; charset=UTF-8',
            'Version': '2'
        })
        
        auth_data = {"identifier": self.USERNAME, "password": self.PASSWORD}
        response = session.post(f"{self.BASE_URL}/session", json=auth_data, timeout=15)
        
        if response.status_code == 200:
            self.cst_token = response.headers.get('CST')
            self.security_token = response.headers.get('X-SECURITY-TOKEN')
            logger.info("✅ Authentication successful")
            return True
        else:
            logger.error(f"❌ Authentication failed: {response.status_code}")
            return False
    
    def get_all_positions(self):
        """Get all open positions"""
        session = requests.Session()
        session.headers.update({
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json; charset=UTF-8',
            'Accept': 'application/json; charset=UTF-8',
            'Version': '2',
            'CST': self.cst_token,
            'X-SECURITY-TOKEN': self.security_token
        })
        
        response = session.get(f"{self.BASE_URL}/positions", timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            positions = data.get('positions', [])
            logger.info(f"📊 Found {len(positions)} positions to close")
            return positions
        else:
            logger.error(f"❌ Failed to get positions: {response.status_code}")
            return []
    
    def close_single_position(self, position_data):
        """Close a single position - designed for concurrent execution"""
        try:
            market = position_data.get('market', {})
            contract = position_data.get('position', {})
            
            # Extract position details
            deal_id = contract.get('dealId')
            direction = contract.get('direction')
            size = contract.get('size')
            instrument = market.get('instrumentName', 'Unknown')
            epic = market.get('epic')
            expiry = market.get('expiry', '-')
            currency = contract.get('currency', 'GBP')
            
            if not all([deal_id, direction, size]):
                with self.results_lock:
                    self.failed_count += 1
                    self.results.append(f"❌ {instrument}: Missing required data")
                return False
            
            # Create new session for this thread
            session = requests.Session()
            session.headers.update({
                'X-IG-API-KEY': self.API_KEY,
                'Content-Type': 'application/json; charset=UTF-8',
                'Accept': 'application/json; charset=UTF-8',
                'Version': '1',
                'CST': self.cst_token,
                'X-SECURITY-TOKEN': self.security_token
            })
            
            # Prepare close order with correct format
            close_direction = "SELL" if direction == "BUY" else "BUY"
            close_data = {
                "_method": "DELETE",
                "dealId": deal_id,
                "epic": epic,
                "expiry": expiry,
                "direction": close_direction,
                "size": str(size),
                "level": None,
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL",
                "quoteId": None,
                "forceOpen": False,
                "guaranteedStop": False,
                "currencyCode": currency
            }
            
            # Submit close order
            response = session.post(f"{self.BASE_URL}/positions/otc", json=close_data, timeout=20)
            
            if response.status_code in [200, 201]:
                result = response.json()
                deal_reference = result.get('dealReference')
                
                with self.results_lock:
                    if deal_reference:
                        self.closed_count += 1
                        self.results.append(f"✅ {instrument}: {deal_reference}")
                        logger.info(f"✅ Closed {instrument}: {deal_reference}")
                    else:
                        self.failed_count += 1
                        self.results.append(f"❌ {instrument}: No deal reference")
                return True
            else:
                with self.results_lock:
                    self.failed_count += 1
                    self.results.append(f"❌ {instrument}: HTTP {response.status_code}")
                    logger.warning(f"❌ Failed {instrument}: {response.status_code}")
                return False
                
        except Exception as e:
            with self.results_lock:
                self.failed_count += 1
                self.results.append(f"❌ {instrument}: {str(e)}")
                logger.error(f"❌ Exception closing {instrument}: {e}")
            return False
    
    def close_all_concurrent(self, max_workers=20):
        """Close all positions concurrently with specified worker threads"""
        
        print("🚀 CONCURRENT POSITION CLOSER")
        print("=" * 50)
        
        # Step 1: Authenticate
        if not self.authenticate():
            return False
        
        # Step 2: Get all positions
        positions = self.get_all_positions()
        if not positions:
            print("✅ No positions to close")
            return True
        
        # Step 3: Close all positions concurrently
        print(f"🔥 CLOSING {len(positions)} POSITIONS WITH {max_workers} THREADS...")
        print(f"⚡ Estimated time: {len(positions) / max_workers:.1f} seconds")
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all close tasks
            future_to_position = {
                executor.submit(self.close_single_position, pos): pos 
                for pos in positions
            }
            
            # Process results as they complete
            completed = 0
            for future in as_completed(future_to_position):
                completed += 1
                position = future_to_position[future]
                instrument = position.get('market', {}).get('instrumentName', 'Unknown')
                
                # Show progress
                if completed % 10 == 0 or completed == len(positions):
                    print(f"📊 Progress: {completed}/{len(positions)} ({completed/len(positions)*100:.1f}%)")
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Results summary
        print(f"\n{'='*60}")
        print("🎯 CONCURRENT CLOSING RESULTS")
        print(f"{'='*60}")
        print(f"✅ Successfully closed: {self.closed_count}")
        print(f"❌ Failed to close: {self.failed_count}")
        print(f"📊 Total positions: {len(positions)}")
        print(f"⏱️  Total time: {total_time:.2f} seconds")
        print(f"⚡ Speed: {len(positions)/total_time:.1f} positions/second")
        print(f"🎯 Success rate: {(self.closed_count/len(positions)*100):.1f}%")
        
        # Show detailed results if requested
        show_details = input(f"\n📋 Show detailed results? (y/N): ").strip().lower()
        if show_details == 'y':
            print(f"\n📋 DETAILED RESULTS:")
            for result in self.results[:20]:  # Show first 20
                print(f"   {result}")
            if len(self.results) > 20:
                print(f"   ... and {len(self.results)-20} more")
        
        return self.closed_count == len(positions)

def main():
    closer = ConcurrentPositionCloser()
    
    print("🛩️ FIGHTER JET POSITION CLOSER")
    print("High-speed concurrent position closing")
    print("=" * 60)
    
    # Ask for worker count
    try:
        workers = input("⚡ Number of concurrent threads (default 20, max 50): ").strip()
        if workers:
            workers = min(int(workers), 50)
        else:
            workers = 20
    except:
        workers = 20
    
    print(f"🚀 Starting concurrent closer with {workers} threads...")
    
    success = closer.close_all_concurrent(max_workers=workers)
    
    if success:
        print("\n🎉 ALL POSITIONS CLOSED SUCCESSFULLY!")
    else:
        print("\n⚠️  Some positions may still be open")
    
    print("\n🛩️ MISSION COMPLETE")

if __name__ == "__main__":
    main()

import requests
import json
import time
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ConcurrentCloser:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens (shared across threads)
        self.cst_token = None
        self.security_token = None
        self.auth_lock = threading.Lock()
    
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
    
    def get_all_positions(self):
        """Get all current positions"""
        try:
            session = requests.Session()
            headers = self.get_headers()
            response = session.get(f"{self.base_url}/positions", headers=headers, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                positions = data.get('positions', [])
                
                position_list = []
                for pos in positions:
                    market = pos.get('market', {})
                    contract = pos.get('position', {})
                    
                    position_info = {
                        'name': market.get('instrumentName', 'Unknown'),
                        'epic': market.get('epic', 'N/A'),
                        'deal_id': contract.get('dealId', 'N/A'),
                        'direction': contract.get('direction', 'N/A'),
                        'size': contract.get('size', 'N/A'),
                        'created': contract.get('createdDate', 'N/A'),
                        'unrealised_pl': contract.get('unrealisedPL', 'N/A')
                    }
                    position_list.append(position_info)
                
                return position_list
            else:
                logger.error(f"Failed to get positions: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []
    
    def close_single_position(self, position):
        """Close a single position - designed for concurrent execution"""
        thread_id = threading.get_ident()
        name = position['name']
        deal_id = position['deal_id']
        direction = position['direction']
        size = position['size']
        
        logger.info(f"[Thread-{thread_id}] 🔄 Closing {name} (Deal ID: {deal_id})")
        logger.info(f"[Thread-{thread_id}]    Original: {direction} {size}")
        
        session = requests.Session()
        headers = self.get_headers()
        
        try:
            # Determine opposite direction
            close_direction = "SELL" if direction == "BUY" else "BUY"
            logger.info(f"[Thread-{thread_id}]    Closing with: {close_direction} {size}")
            
            # Try multiple approaches to close
            approaches = [
                # Approach 1: Standard close position
                {
                    "method": "DELETE",
                    "url": f"{self.base_url}/positions/otc",
                    "data": {
                        "dealId": deal_id,
                        "direction": close_direction,
                        "size": str(size),
                        "orderType": "MARKET",
                        "timeInForce": "FILL_OR_KILL"
                    }
                },
                # Approach 2: Close with currency
                {
                    "method": "DELETE", 
                    "url": f"{self.base_url}/positions/otc",
                    "data": {
                        "dealId": deal_id,
                        "direction": close_direction,
                        "size": str(size),
                        "orderType": "MARKET",
                        "timeInForce": "FILL_OR_KILL",
                        "currencyCode": "USD"
                    }
                },
                # Approach 3: Create opposite position
                {
                    "method": "POST",
                    "url": f"{self.base_url}/positions/otc",
                    "data": {
                        "epic": position['epic'],
                        "expiry": "DFB",
                        "direction": close_direction,
                        "size": str(size),
                        "orderType": "MARKET",
                        "timeInForce": "FILL_OR_KILL",
                        "level": None,
                        "guaranteedStop": "false",
                        "stopLevel": None,
                        "stopDistance": None,
                        "trailingStop": None,
                        "trailingStopIncrement": None,
                        "forceOpen": "false",  # Should close existing position
                        "limitLevel": None,
                        "limitDistance": None,
                        "quoteId": None,
                        "currencyCode": "USD"
                    }
                }
            ]
            
            for i, approach in enumerate(approaches, 1):
                logger.info(f"[Thread-{thread_id}]    Trying approach {i}: {approach['method']}")
                
                close_start = time.time()
                
                if approach["method"] == "DELETE":
                    response = session.delete(approach["url"], json=approach["data"], headers=headers, timeout=30)
                else:
                    response = session.post(approach["url"], json=approach["data"], headers=headers, timeout=30)
                
                close_time = time.time() - close_start
                
                logger.info(f"[Thread-{thread_id}]    Response: {response.status_code} ({close_time:.3f}s)")
                
                if response.status_code in [200, 201]:
                    result = response.json() if response.content else {}
                    deal_ref = result.get('dealReference')
                    
                    if deal_ref:
                        logger.info(f"[Thread-{thread_id}] ✅ {name}: CLOSED! Deal: {deal_ref}")
                        return {
                            "name": name,
                            "deal_id": deal_id,
                            "success": True,
                            "dealReference": deal_ref,
                            "approach": i,
                            "execution_time": close_time
                        }
                    else:
                        logger.info(f"[Thread-{thread_id}]    No deal reference: {result}")
                
                elif response.status_code == 400:
                    error = response.json() if response.content else {}
                    logger.warning(f"[Thread-{thread_id}]    Bad request: {error}")
                    
                elif response.status_code == 404:
                    logger.warning(f"[Thread-{thread_id}]    Position not found - may already be closed")
                    
                else:
                    logger.warning(f"[Thread-{thread_id}]    Error: {response.text}")
            
            # If all approaches failed
            error_msg = "All closure approaches failed"
            logger.error(f"[Thread-{thread_id}] ❌ {name}: {error_msg}")
            return {
                "name": name,
                "deal_id": deal_id, 
                "success": False,
                "error": error_msg
            }
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"[Thread-{thread_id}] ❌ {name}: Exception - {error_msg}")
            return {
                "name": name,
                "deal_id": deal_id,
                "success": False,
                "error": error_msg
            }
    
    def run_concurrent_closing(self, max_workers=10):
        """Close all positions concurrently"""
        logger.info("🔥 CONCURRENT CLOSER - CLOSING ALL POSITIONS SIMULTANEOUSLY")
        
        # Authenticate first
        if not self.authenticate():
            return
        
        # Get all current positions
        logger.info("📊 Getting all open positions...")
        positions = self.get_all_positions()
        
        if not positions:
            logger.info("ℹ️  No open positions found!")
            return
        
        logger.info(f"📈 Found {len(positions)} open position(s)")
        logger.info(f"⚡ Max concurrent threads: {max_workers}")
        
        # Show all positions before closing
        logger.info(f"\n{'='*70}")
        logger.info("POSITIONS TO CLOSE")
        logger.info(f"{'='*70}")
        for i, pos in enumerate(positions, 1):
            logger.info(f"{i:2}. {pos['name']}")
            logger.info(f"    Epic: {pos['epic']}")
            logger.info(f"    Direction: {pos['direction']} {pos['size']}")
            logger.info(f"    Deal ID: {pos['deal_id']}")
            logger.info(f"    P&L: {pos['unrealised_pl']}")
            logger.info(f"    Created: {pos['created']}")
        
        # Confirm closing
        logger.info(f"\n🔥 LAUNCHING CONCURRENT CLOSURE...")
        
        start_time = time.time()
        successful_closures = []
        failed_closures = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all closure tasks
            future_to_position = {
                executor.submit(self.close_single_position, pos): pos
                for pos in positions
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_position):
                position = future_to_position[future]
                try:
                    result = future.result()
                    if result["success"]:
                        successful_closures.append(result)
                    else:
                        failed_closures.append(result)
                except Exception as e:
                    logger.error(f"❌ {position['name']}: Future exception - {e}")
                    failed_closures.append({
                        "name": position['name'], 
                        "deal_id": position['deal_id'], 
                        "success": False, 
                        "error": str(e)
                    })
        
        total_time = time.time() - start_time
        
        # Wait for closures to settle
        logger.info(f"\n⏳ Waiting 5 seconds for closures to settle...")
        time.sleep(5)
        
        # Get final position count
        final_positions = self.get_all_positions()
        remaining_count = len(final_positions)
        closed_count = len(positions) - remaining_count
        
        # Results summary
        logger.info(f"\n{'='*70}")
        logger.info("🔥 CONCURRENT CLOSING RESULTS")
        logger.info(f"{'='*70}")
        logger.info(f"⚡ Total execution time: {total_time:.2f} seconds")
        logger.info(f"📊 Initial positions: {len(positions)}")
        logger.info(f"📊 Remaining positions: {remaining_count}")
        logger.info(f"🔥 Actually closed: {closed_count}")
        logger.info(f"✅ Successful API calls: {len(successful_closures)}")
        logger.info(f"❌ Failed API calls: {len(failed_closures)}")
        logger.info(f"📊 API Success rate: {len(successful_closures)}/{len(positions)} ({len(successful_closures)/len(positions)*100:.1f}%)")
        
        if successful_closures:
            logger.info(f"\n✅ SUCCESSFUL CLOSURES:")
            avg_exec_time = sum(c.get("execution_time", 0) for c in successful_closures) / len(successful_closures)
            logger.info(f"⚡ Average execution time: {avg_exec_time:.3f}s")
            
            for closure in successful_closures:
                exec_time = closure.get("execution_time", 0)
                approach = closure.get("approach", "?")
                logger.info(f"  • {closure['name']}: {closure['dealReference']} (Method {approach}, {exec_time:.3f}s)")
        
        if failed_closures:
            logger.info(f"\n❌ FAILED CLOSURES:")
            for failure in failed_closures:
                logger.info(f"  • {failure['name']} ({failure['deal_id']}): {failure.get('error', 'Unknown error')}")
        
        # Show remaining positions
        if final_positions:
            logger.info(f"\n⚠️  REMAINING POSITIONS ({len(final_positions)}):")
            for pos in final_positions:
                logger.info(f"  • {pos['name']}: {pos['direction']} {pos['size']} (ID: {pos['deal_id']})")
        else:
            logger.info(f"\n🎉 ALL POSITIONS SUCCESSFULLY CLOSED!")
        
        logger.info(f"\n🏁 Concurrent closing session completed!")
        if len(positions) > 1:
            logger.info(f"⚡ Speed improvement: {len(positions) * 3 / total_time:.1f}x faster than sequential")
        
        return closed_count

def main():
    closer = ConcurrentCloser()
    closer.run_concurrent_closing(max_workers=15)

if __name__ == "__main__":
    main()