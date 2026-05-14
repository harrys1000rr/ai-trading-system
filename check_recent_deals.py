#!/usr/bin/env python3
"""
Check the status of our recent deal references
"""

import requests
import json

def check_recent_deals():
    """Check the deals we just placed"""
    
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    USERNAME = "HARRY8830" 
    PASSWORD = "Mother24!"
    
    # Recent deal references from our trading session
    recent_deals = [
        ("FTSE 100", "QNPXRWX7ATCTYN7"),
        ("Germany 40", "M2Z32P6VNLQTYN7"),
        ("Wall Street", "W3SWHCSGWMUTYN7"),
        ("EUR/GBP", "DHMJKCVD9UYTYN7"),
        ("Bitcoin", "6A4RD82MURCTYN7")
    ]
    
    print("🔍 Checking Recent Deal Status")
    print("=" * 40)
    
    # Quick auth
    session = requests.Session()
    headers = {
        'X-IG-API-KEY': API_KEY,
        'Content-Type': 'application/json', 
        'Accept': 'application/json',
        'Version': '2'
    }
    
    auth_data = {"identifier": USERNAME, "password": PASSWORD}
    base_url = "https://demo-api.ig.com/gateway/deal"
    
    print("🔐 Authenticating...")
    auth_response = session.post(f"{base_url}/session", json=auth_data, headers=headers, timeout=20)
    
    if auth_response.status_code != 200:
        print(f"❌ Auth failed: {auth_response.text}")
        return
    
    # Get tokens
    cst = auth_response.headers.get('CST')
    security_token = auth_response.headers.get('X-SECURITY-TOKEN')
    
    session.headers.update({
        'CST': cst,
        'X-SECURITY-TOKEN': security_token,
        **headers
    })
    
    print("✅ Authenticated!")
    
    # Check each deal
    print(f"\n📋 Checking {len(recent_deals)} recent deals...")
    
    for name, deal_ref in recent_deals:
        print(f"\n🔍 {name}")
        print(f"   Deal Reference: {deal_ref}")
        
        try:
            # Check deal confirmation
            deal_response = session.get(f"{base_url}/confirms/{deal_ref}", timeout=15)
            
            print(f"   Status: {deal_response.status_code}")
            
            if deal_response.status_code == 200:
                deal_data = deal_response.json()
                
                # Extract key information
                deal_status = deal_data.get('dealStatus', 'Unknown')
                reason = deal_data.get('reason', 'N/A')
                affected_deals = deal_data.get('affectedDeals', [])
                
                print(f"   Deal Status: {deal_status}")
                print(f"   Reason: {reason}")
                
                if affected_deals:
                    print(f"   Affected Deals: {len(affected_deals)}")
                    for affected in affected_deals:
                        print(f"     • Deal ID: {affected.get('dealId', 'N/A')}")
                        print(f"       Status: {affected.get('dealStatus', 'N/A')}")
                else:
                    print(f"   No affected deals found")
                
                # Check if deal was accepted
                if deal_status == 'ACCEPTED':
                    print(f"   ✅ Deal was ACCEPTED")
                elif deal_status == 'REJECTED':
                    print(f"   ❌ Deal was REJECTED")
                else:
                    print(f"   ⚠️  Deal status: {deal_status}")
                    
            elif deal_response.status_code == 404:
                print(f"   ❌ Deal not found - may have expired or invalid reference")
                
            else:
                print(f"   ⚠️  Error: {deal_response.status_code}")
                print(f"   Response: {deal_response.text}")
                
        except Exception as e:
            print(f"   ❌ Error checking deal: {e}")
    
    # Also check current account activity
    print(f"\n📈 Checking account activity...")
    try:
        activity_response = session.get(f"{base_url}/history/activity", timeout=15)
        
        if activity_response.status_code == 200:
            activity_data = activity_response.json()
            activities = activity_data.get('activities', [])
            
            print(f"   Recent activities: {len(activities)}")
            
            # Show last few activities
            for i, activity in enumerate(activities[:5], 1):
                activity_type = activity.get('type', 'Unknown')
                description = activity.get('description', 'N/A')
                date = activity.get('date', 'N/A')
                
                print(f"   {i}. {activity_type}: {description} ({date})")
                
        else:
            print(f"   Could not get activity: {activity_response.status_code}")
            
    except Exception as e:
        print(f"   Error getting activity: {e}")

if __name__ == "__main__":
    check_recent_deals()