#!/usr/bin/env python3
"""
Debug OANDA API to understand response format
"""

import requests
import json

def debug_oanda_api():
    """Debug the actual API response"""
    
    base_url = "https://dashboard.acuitytrading.com/OandaPriceApi/GetPrice"
    api_key = "4b12e6bb-7ecd-49f7-9bbc-2e03644ce41f"
    
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-GB,en;q=0.9',
        'content-type': 'application/x-www-form-urlencoded',
        'origin': 'https://www.oanda.com',
        'referer': 'https://www.oanda.com/',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36'
    }
    
    params = {
        'widgetName': 'oandainstrumentpage',
        'apikey': api_key
    }
    
    data = {
        'lang': 'en-GB',
        'region': 'OEL',
        'instrumentName': 'EUR_USD'
    }
    
    print("🔍 Making API request...")
    print(f"URL: {base_url}")
    print(f"Params: {params}")
    print(f"Data: {data}")
    print(f"Headers: {headers}")
    print()
    
    try:
        response = requests.post(
            base_url,
            headers=headers,
            params=params,
            data=data,
            timeout=10
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response Text: {response.text}")
        
        if response.status_code == 200:
            try:
                json_data = response.json()
                print(f"JSON Data: {json.dumps(json_data, indent=2)}")
            except json.JSONDecodeError as e:
                print(f"JSON Decode Error: {e}")
        
    except Exception as e:
        print(f"Request Error: {e}")

if __name__ == "__main__":
    debug_oanda_api()