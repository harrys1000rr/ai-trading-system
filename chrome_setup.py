#!/usr/bin/env python3
"""
Helper script to start Chrome with remote debugging enabled for Playwright
"""

import subprocess
import sys
import time

def start_chrome_with_debug():
    """Start Chrome with remote debugging enabled"""
    print("Starting Chrome with remote debugging...")
    print("This will allow Playwright to connect to your existing Chrome browser.")
    
    # Chrome command with debug port
    chrome_cmd = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "--remote-debugging-port=9222",
        "--user-data-dir=/tmp/chrome-debug",
        "https://deal.ig.com/"
    ]
    
    try:
        # Start Chrome in the background
        process = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("Chrome started with debug port 9222")
        print("Please log into IG Markets in the Chrome window that opened")
        print("Then run: python trading.py --playwright")
        print(f"Chrome PID: {process.pid}")
        return process
    except Exception as e:
        print(f"Error starting Chrome: {e}")
        return None

def check_chrome_debug():
    """Check if Chrome is already running with debug port"""
    import requests
    try:
        response = requests.get("http://localhost:9222/json", timeout=5)
        if response.status_code == 200:
            tabs = response.json()
            print(f"Chrome debug port is active with {len(tabs)} tabs")
            return True
    except:
        pass
    return False

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        if check_chrome_debug():
            print("Chrome debug port is active")
        else:
            print("Chrome debug port is not active")
    else:
        if check_chrome_debug():
            print("Chrome debug port already active")
        else:
            start_chrome_with_debug()