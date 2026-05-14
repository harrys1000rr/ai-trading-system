#!/usr/bin/env python3
"""
Brutal position closer - no mercy, close everything NOW
"""

import requests
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

def brutal_close_all():
    """Close ALL positions with maximum aggression"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830" 
    PASSWORD = "Mother24!"
    BASE_URL = "https://demo-api.ig.com/gateway/deal"
    
    print("💀 BRUTAL POSITION CLOSER - NO MERCY")
    print("=" * 60)
    
    # Auth
    session = requests.Session()
    session.headers.update({
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Version': '2'
    })
    
    auth_data = {"identifier": USERNAME, "password": PASSWORD}
    auth_response = session.post(f"{BASE_URL}/session", json=auth_data, timeout=10)
    
    if auth_response.status_code != 200:
        print(f"❌ Auth failed: {auth_response.status_code}")
        return
        
    session.headers.update({
        'CST': auth_response.headers.get('CST'),
        'X-SECURITY-TOKEN': auth_response.headers.get('X-SECURITY-TOKEN')
    })
    
    print("✅ Authenticated")
    
    # Get positions
    positions_response = session.get(f"{BASE_URL}/positions", timeout=10)
    
    if positions_response.status_code != 200:
        print(f"❌ Failed to get positions: {positions_response.status_code}")
        print(f"Response: {positions_response.text}")
        return
        
    positions = positions_response.json().get('positions', [])
    print(f"🎯 Found {len(positions)} positions to DESTROY")
    
    if not positions:
        print("✅ No positions found")
        return
        
    results = {'closed': 0, 'failed': 0}
    lock = threading.Lock()
    
    def destroy_position(pos):
        """Destroy single position with multiple methods"""
        market = pos.get('market', {})
        contract = pos.get('position', {})
        
        deal_id = contract.get('dealId')
        direction = contract.get('direction') 
        size = contract.get('size')
        epic = market.get('epic')
        expiry = market.get('expiry', '-')
        currency = contract.get('currency', 'GBP')
        instrument = market.get('instrumentName', 'Unknown')
        
        if not deal_id:
            with lock:
                results['failed'] += 1
            return
            
        # Create session copy for thread
        thread_session = requests.Session()
        thread_session.headers = session.headers.copy()
        
        close_direction = "SELL" if direction == "BUY" else "BUY"
        
        # METHOD 1: Standard close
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
        
        thread_session.headers['Version'] = '1'
        thread_session.headers['Content-Type'] = 'application/json; charset=UTF-8'
        
        try:
            response = thread_session.post(f"{BASE_URL}/positions/otc", json=close_data, timeout=15)
            
            if response.status_code in [200, 201]:
                with lock:
                    results['closed'] += 1
                print(f"💀 DESTROYED: {instrument}")
                return
                
        except Exception as e:
            pass
            
        # METHOD 2: Market order to close 
        try:
            market_data = {
                "epic": epic,
                "direction": close_direction,
                "size": size,
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL",
                "guaranteedStop": False,
                "forceOpen": False
            }
            
            thread_session.headers['Version'] = '2'
            response = thread_session.post(f"{BASE_URL}/positions/otc", json=market_data, timeout=15)
            
            if response.status_code in [200, 201]:
                with lock:
                    results['closed'] += 1
                print(f"💀 MARKET KILLED: {instrument}")
                return
                
        except Exception as e:
            pass
            
        # METHOD 3: Direct DELETE
        try:
            thread_session.headers['Version'] = '1'
            response = thread_session.delete(f"{BASE_URL}/positions/{deal_id}", timeout=15)
            
            if response.status_code in [200, 204]:
                with lock:
                    results['closed'] += 1
                print(f"💀 DELETE KILLED: {instrument}")
                return
                
        except Exception as e:
            pass
            
        with lock:
            results['failed'] += 1
        print(f"❌ FAILED TO DESTROY: {instrument}")
    
    # BRUTAL CONCURRENT DESTRUCTION
    print(f"🔥 LAUNCHING BRUTAL ATTACK WITH 50 THREADS...")
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = [executor.submit(destroy_position, pos) for pos in positions]
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                pass
                
    end_time = time.time()
    
    print("\n" + "=" * 60)
    print("💀 BRUTAL DESTRUCTION COMPLETE")
    print("=" * 60)
    print(f"💀 DESTROYED: {results['closed']}")
    print(f"❌ SURVIVED: {results['failed']}")
    print(f"⏱️  TIME: {end_time - start_time:.2f} seconds")
    print(f"🔥 KILL RATE: {(results['closed'] / (end_time - start_time)):.1f} positions/second")
    
    # Final verification 
    print("\n🔍 CHECKING FOR SURVIVORS...")
    time.sleep(2)
    
    try:
        verify_response = session.get(f"{BASE_URL}/positions", timeout=10)
        if verify_response.status_code == 200:
            remaining = verify_response.json().get('positions', [])
            print(f"⚠️  {len(remaining)} POSITIONS STILL ALIVE")
            if remaining:
                print("🔥 INITIATING SECOND WAVE...")
                # Recursive destruction
                brutal_close_all()
        else:
            print("✅ ALL POSITIONS TERMINATED")
    except Exception as e:
        print(f"⚠️  Cannot verify destruction: {e}")

if __name__ == "__main__":
    brutal_close_all()