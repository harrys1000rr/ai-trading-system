#!/usr/bin/env python3
"""
Quick test of position closing with correct API format
"""

import requests
import json

def test_position_close():
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    BASE_URL = "https://demo-api.ig.com/gateway/deal"
    
    print("🧪 TESTING POSITION CLOSE API")
    
    # Setup session
    session = requests.Session()
    session.headers.update({
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json; charset=UTF-8',
        'Accept': 'application/json; charset=UTF-8',
        'Version': '2'
    })
    
    # Authenticate
    auth_data = {"identifier": USERNAME, "password": PASSWORD}
    auth_response = session.post(f"{BASE_URL}/session", json=auth_data, timeout=10)
    
    if auth_response.status_code != 200:
        print(f"❌ Auth failed: {auth_response.status_code}")
        return
    
    cst_token = auth_response.headers.get('CST')
    security_token = auth_response.headers.get('X-SECURITY-TOKEN')
    
    session.headers.update({
        'CST': cst_token,
        'X-SECURITY-TOKEN': security_token
    })
    
    print("✅ Authenticated successfully")
    
    # Get positions
    session.headers['Version'] = '2'
    positions_response = session.get(f"{BASE_URL}/positions", timeout=10)
    
    if positions_response.status_code != 200:
        print(f"❌ Failed to get positions: {positions_response.status_code}")
        return
    
    data = positions_response.json()
    positions = data.get('positions', [])
    
    print(f"📊 Found {len(positions)} positions")
    
    if not positions:
        print("ℹ️  No positions to test closing")
        return
    
    # Test closing first position
    test_position = positions[0]
    market = test_position.get('market', {})
    contract = test_position.get('position', {})
    
    deal_id = contract.get('dealId')
    direction = contract.get('direction')
    size = contract.get('size')
    instrument = market.get('instrumentName')
    epic = market.get('epic')
    expiry = market.get('expiry', '-')  # Get actual expiry or default to '-'
    currency = contract.get('currency', 'GBP')  # Get currency or default to GBP
    
    print(f"🎯 Testing close on: {instrument}")
    print(f"   Deal ID: {deal_id}")
    print(f"   Epic: {epic}")
    print(f"   Expiry: {expiry}")
    print(f"   Current: {direction} {size}")
    
    close_direction = "SELL" if direction == "BUY" else "BUY"
    
    # Use exact format you provided but with all required fields
    close_data = {
        "_method": "DELETE",
        "dealId": deal_id,
        "epic": epic,
        "expiry": expiry,  # Use actual expiry, not null
        "direction": close_direction,
        "size": str(size),
        "level": None,
        "orderType": "MARKET",
        "timeInForce": "FILL_OR_KILL",  # Set explicit timeInForce
        "quoteId": None,
        "forceOpen": False,  # Required field for closing
        "guaranteedStop": False,  # Often required
        "currencyCode": currency  # Required currency field
    }
    
    # Set correct headers for close
    session.headers.update({
        'Version': '1',
        'Content-Type': 'application/json; charset=UTF-8',
        'Accept': 'application/json; charset=UTF-8'
    })
    
    print(f"🔄 Attempting close: {close_direction} {size}")
    
    # POST with _method: DELETE in body
    close_response = session.post(f"{BASE_URL}/positions/otc", json=close_data, timeout=15)
    
    print(f"📡 Response: {close_response.status_code}")
    print(f"📝 Body: {close_response.text}")
    
    if close_response.status_code in [200, 201]:
        result = close_response.json()
        deal_reference = result.get('dealReference')
        
        if deal_reference:
            print(f"✅ Close order submitted: {deal_reference}")
        else:
            print(f"⚠️  No deal reference: {result}")
    else:
        print(f"❌ Close failed: {close_response.status_code}")
        print(f"   Error: {close_response.text}")

if __name__ == "__main__":
    test_position_close()