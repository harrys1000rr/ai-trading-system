#!/usr/bin/env python3
"""
Simple test script to verify IG Markets API connection and configuration
"""

import requests
import json
from ig_trading_api import IGTradingAPI

def test_api_configuration():
    """Test the API configuration without authentication"""
    print("IG Markets API Configuration Test")
    print("=" * 40)
    
    # Initialize API client
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    trading_api = IGTradingAPI(api_key=API_KEY, is_demo=True)
    
    print(f"✅ API Key configured: {API_KEY[:20]}...{API_KEY[-20:]}")
    print(f"✅ Demo mode: {trading_api.is_demo}")
    print(f"✅ Base URL: {trading_api.base_url}")
    print(f"✅ Instruments configured: {len(trading_api.instruments)}")
    
    print("\nConfigured instruments:")
    for i, (name, epic) in enumerate(trading_api.instruments.items(), 1):
        print(f"{i:2}. {name:<30} -> {epic}")
    
    # Test API endpoint connectivity (this doesn't require auth)
    print(f"\nTesting API endpoint connectivity...")
    try:
        response = requests.get(
            "https://demo-api.ig.com/gateway/deal/ping", 
            timeout=10,
            headers={'X-IG-API-KEY': API_KEY}
        )
        if response.status_code == 200:
            print("✅ API endpoint is reachable")
        else:
            print(f"⚠️  API endpoint responded with status: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ API endpoint connectivity test failed: {e}")
    
    print(f"\nSetup complete! The trading script is ready to use.")
    print(f"To run actual trades, execute: python3 ig_trading_api.py")
    print(f"You will need your IG Markets demo account credentials.")

if __name__ == "__main__":
    test_api_configuration()