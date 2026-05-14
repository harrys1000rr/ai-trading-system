#!/usr/bin/env python3
"""
Debug authentication with IG API
"""

import requests
import json

def test_auth_variations():
    """Test different authentication approaches"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830"
    PASSWORD = "Mother24!"
    
    # Test different API endpoints
    endpoints = [
        "https://demo-api.ig.com/gateway/deal",
        "https://api.ig.com/gateway/deal",
        "https://demo-api.ig.com/gateway/deal/session",
        "https://api.ig.com/gateway/deal/session"
    ]
    
    print("Testing IG API Authentication")
    print("=" * 50)
    print(f"API Key: {API_KEY}")
    print(f"Username: {USERNAME}")
    print(f"Password: {'*' * len(PASSWORD)}")
    
    for i, base_url in enumerate(endpoints, 1):
        print(f"\n--- Test {i}: {base_url} ---")
        
        try:
            session = requests.Session()
            
            # Test different header combinations
            header_variations = [
                {
                    'X-IG-API-KEY': API_KEY,
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'Version': '2'
                },
                {
                    'X-IG-API-KEY': API_KEY,
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'Version': '1'
                },
                {
                    'X-IG-API-KEY': API_KEY,
                    'Content-Type': 'application/json',
                    'Accept': 'application/json'
                }
            ]
            
            auth_data = {
                "identifier": USERNAME,
                "password": PASSWORD
            }
            
            for j, headers in enumerate(header_variations, 1):
                print(f"  Headers variation {j}: Version={headers.get('Version', 'None')}")
                
                url = f"{base_url}/session" if not base_url.endswith('/session') else base_url
                
                response = session.post(
                    url,
                    json=auth_data,
                    headers=headers,
                    timeout=10
                )
                
                print(f"  Status: {response.status_code}")
                
                if response.status_code == 200:
                    print("  ✅ SUCCESS!")
                    print(f"  CST: {response.headers.get('CST', 'Not found')}")
                    print(f"  X-SECURITY-TOKEN: {response.headers.get('X-SECURITY-TOKEN', 'Not found')}")
                    return True
                elif response.status_code == 401:
                    error_data = response.json() if response.content else {}
                    print(f"  ❌ Auth failed: {error_data.get('errorCode', 'Unknown')}")
                else:
                    print(f"  ⚠️  Unexpected status: {response.text[:100]}")
                    
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print(f"\n{'='*50}")
    print("❌ All authentication attempts failed")
    print("\nPossible issues:")
    print("1. Demo account doesn't exist or isn't activated")
    print("2. API key is invalid or expired")
    print("3. Account doesn't have API access enabled")
    print("4. Wrong API endpoint region")
    
    return False

if __name__ == "__main__":
    test_auth_variations()