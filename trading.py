import requests
import time
import json
import os
import sqlite3
import base64
import platform
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import urllib.parse
from http.cookiejar import MozillaCookieJar
import asyncio
from playwright.async_api import async_playwright, Browser, Page


class IGPriceDataFetcher:
    """Fetches latest price data from IG Markets using epoch time URLs"""
    
    def __init__(self):
        self.base_url = "https://deal.ig.com/nwtpdeal/wtp/markets/watchlists"
        self.session = requests.Session()
        
        # More complete browser headers
        self.headers = {
            'Host': 'deal.ig.com',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Referer': 'https://deal.ig.com/deal/',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'X-Requested-With': 'XMLHttpRequest'
        }
        
        # Try different watchlist endpoints
        self.endpoints = [
            'Popular%20Markets',
            'Popular Markets',
            'popular-markets',
            'most-popular',
            'trending'
        ]
        
        # Load cookies on initialization
        self.load_cookies()
    
    def get_current_epoch_time(self) -> int:
        """Generate current epoch time in milliseconds"""
        return int(time.time() * 1000)
    
    def get_chrome_cookies_path(self) -> Optional[str]:
        """Get Chrome cookies database path"""
        system = platform.system()
        home = Path.home()
        
        if system == "Darwin":  # macOS
            return str(home / "Library/Application Support/Google/Chrome/Default/Cookies")
        elif system == "Windows":
            return str(home / "AppData/Local/Google/Chrome/User Data/Default/Cookies")
        elif system == "Linux":
            return str(home / ".config/google-chrome/Default/Cookies")
        return None
    
    def get_safari_cookies_path(self) -> Optional[str]:
        """Get Safari cookies database path"""
        if platform.system() == "Darwin":
            home = Path.home()
            return str(home / "Library/Cookies/Cookies.binarycookies")
        return None
    
    def extract_chrome_cookies(self) -> Dict[str, str]:
        """Extract cookies from Chrome database"""
        cookies = {}
        cookies_path = self.get_chrome_cookies_path()
        
        if not cookies_path or not os.path.exists(cookies_path):
            print("Chrome cookies database not found")
            return cookies
        
        try:
            # Make a copy since Chrome might have the file locked
            import shutil
            import tempfile
            
            with tempfile.NamedTemporaryFile() as temp_file:
                shutil.copy2(cookies_path, temp_file.name)
                
                conn = sqlite3.connect(temp_file.name)
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT name, value, host_key, path 
                    FROM cookies 
                    WHERE host_key LIKE '%ig.com%'
                """)
                
                for name, value, host, path in cursor.fetchall():
                    cookie_key = f"{name}_{host}"
                    cookies[cookie_key] = {
                        'name': name,
                        'value': value,
                        'domain': host,
                        'path': path
                    }
                
                conn.close()
                print(f"Extracted {len(cookies)} cookies from Chrome")
                
        except Exception as e:
            print(f"Error extracting Chrome cookies: {e}")
        
        return cookies
    
    def load_cookies_from_file(self) -> Dict[str, str]:
        """Load cookies from a text file"""
        cookies = {}
        cookie_file = "ig_cookies.txt"
        
        if not os.path.exists(cookie_file):
            # Create sample file
            with open(cookie_file, 'w') as f:
                f.write("# IG Markets Cookies - paste your browser cookies here\n")
                f.write("# Format: cookie_name=cookie_value\n")
                f.write("# Example:\n")
                f.write("# CST=your_cst_token_here\n")
                f.write("# X-SECURITY-TOKEN=your_security_token_here\n")
                f.write("# SESSION_ID=your_session_id_here\n")
            print(f"Created {cookie_file} - please add your cookies to this file")
            return cookies
        
        try:
            with open(cookie_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '=' in line:
                            name, value = line.split('=', 1)
                            cookies[name.strip()] = value.strip()
            
            print(f"Loaded {len(cookies)} cookies from {cookie_file}")
            
        except Exception as e:
            print(f"Error loading cookies from file: {e}")
        
        return cookies
    
    def load_cookies(self) -> None:
        """Load cookies from various sources"""
        print("Loading cookies...")
        
        # Try Chrome first
        chrome_cookies = self.extract_chrome_cookies()
        
        # Try cookies file
        file_cookies = self.load_cookies_from_file()
        
        # Add cookies to session
        total_added = 0
        
        for cookie_data in chrome_cookies.values():
            self.session.cookies.set(
                cookie_data['name'], 
                cookie_data['value'],
                domain=cookie_data['domain'],
                path=cookie_data['path']
            )
            total_added += 1
        
        for name, value in file_cookies.items():
            self.session.cookies.set(name, value, domain='.ig.com')
            total_added += 1
        
        print(f"Added {total_added} cookies to session")
        
        # Print current cookies for debugging
        if self.session.cookies:
            print("Current session cookies:")
            for cookie in self.session.cookies:
                print(f"  {cookie.name}: {cookie.value[:20]}...")
    
    def manual_cookie_input(self) -> None:
        """Allow manual input of important cookies"""
        print("\n=== Manual Cookie Input ===")
        print("You can manually enter important IG Markets cookies:")
        print("1. Open your browser and log into IG Markets")
        print("2. Open Developer Tools (F12)")
        print("3. Go to Application/Storage > Cookies > https://deal.ig.com")
        print("4. Find and copy these important cookies:\n")
        
        important_cookies = ['CST', 'X-SECURITY-TOKEN', 'SESSION_ID', 'JSESSIONID']
        
        for cookie_name in important_cookies:
            value = input(f"Enter {cookie_name} cookie value (or press Enter to skip): ").strip()
            if value:
                self.session.cookies.set(cookie_name, value, domain='.ig.com')
                print(f"Added {cookie_name} cookie")
        
        print(f"Total cookies in session: {len(self.session.cookies)}")
    
    async def playwright_login(self, username: str = None, password: str = None, headless: bool = False) -> Dict[str, str]:
        """Use Playwright to connect to existing Chrome browser and extract cookies"""
        cookies = {}
        
        try:
            async with async_playwright() as p:
                # Connect to existing Chrome browser
                print("Connecting to existing Chrome browser...")
                try:
                    # Try to connect to existing Chrome browser on debug port
                    browser = await p.chromium.connect_over_cdp("http://localhost:9222")
                    print("Connected to existing Chrome browser!")
                except Exception as e:
                    print(f"Could not connect to existing Chrome: {e}")
                    print("Starting new browser with your Chrome user data...")
                    
                    # Use your Chrome user data directory
                    home = Path.home()
                    chrome_user_data = home / "Library/Application Support/Google/Chrome"
                    
                    # Use persistent context with your Chrome profile
                    context = await p.chromium.launch_persistent_context(
                        user_data_dir=str(chrome_user_data),
                        headless=headless,
                        args=[
                            '--disable-blink-features=AutomationControlled',
                            '--no-first-run',
                            '--disable-default-apps'
                        ],
                        viewport={'width': 1920, 'height': 1080}
                    )
                    page = await context.new_page()
                else:
                    # Using existing browser connection
                    contexts = browser.contexts
                    if contexts:
                        context = contexts[0]  # Use first available context
                        pages = context.pages
                        if pages:
                            page = pages[0]  # Use first available page
                        else:
                            page = await context.new_page()
                    else:
                        context = await browser.new_context()
                        page = await context.new_page()
                
                print("Navigating to IG Markets...")
                try:
                    await page.goto('https://deal.ig.com/', wait_until='domcontentloaded', timeout=60000)
                    print("Page loaded successfully")
                except Exception as e:
                    print(f"Warning: Page load issue: {e}")
                    print("Trying to continue anyway...")
                
                # Wait for page to load
                await page.wait_for_timeout(5000)
                
                # Look for login elements
                try:
                    # Check if already logged in by looking for account elements
                    if await page.locator('[data-testid="account-balance"], .account-info, #account').count() > 0:
                        print("Already logged in!")
                    else:
                        print("Need to login...")
                        
                        # Try to find login button/link
                        login_selectors = [
                            'a[href*="login"]',
                            'button:has-text("Log in")',
                            'button:has-text("Login")',
                            '[data-testid="login"]',
                            '.login-button',
                            '#login-btn'
                        ]
                        
                        login_clicked = False
                        for selector in login_selectors:
                            try:
                                element = page.locator(selector).first
                                if await element.count() > 0 and await element.is_visible():
                                    print(f"Clicking login with selector: {selector}")
                                    await element.click()
                                    login_clicked = True
                                    break
                            except:
                                continue
                        
                        if login_clicked:
                            await page.wait_for_timeout(2000)
                        
                        # If credentials provided, try to fill them
                        if username and password:
                            print("Attempting to fill login credentials...")
                            
                            # Common username selectors
                            username_selectors = [
                                'input[name="username"]',
                                'input[name="email"]',
                                'input[type="email"]',
                                'input[placeholder*="username" i]',
                                'input[placeholder*="email" i]',
                                '#username',
                                '#email'
                            ]
                            
                            # Common password selectors
                            password_selectors = [
                                'input[name="password"]',
                                'input[type="password"]',
                                '#password'
                            ]
                            
                            # Fill username
                            for selector in username_selectors:
                                try:
                                    if await page.locator(selector).count() > 0:
                                        await page.locator(selector).first.fill(username)
                                        print(f"Filled username with selector: {selector}")
                                        break
                                except:
                                    continue
                            
                            # Fill password
                            for selector in password_selectors:
                                try:
                                    if await page.locator(selector).count() > 0:
                                        await page.locator(selector).first.fill(password)
                                        print(f"Filled password with selector: {selector}")
                                        break
                                except:
                                    continue
                            
                            # Try to submit
                            submit_selectors = [
                                'button[type="submit"]',
                                'input[type="submit"]',
                                'button:has-text("Log in")',
                                'button:has-text("Login")',
                                'button:has-text("Sign in")'
                            ]
                            
                            for selector in submit_selectors:
                                try:
                                    if await page.locator(selector).count() > 0:
                                        await page.locator(selector).first.click()
                                        print(f"Clicked submit with selector: {selector}")
                                        break
                                except:
                                    continue
                            
                            # Wait for login to process
                            await page.wait_for_timeout(5000)
                        else:
                            print("\nManual login required!")
                            print("Please log in manually in the browser window.")
                            print("Press Enter here when you've successfully logged in...")
                            
                            if not headless:
                                input("Waiting for manual login...")
                    
                    # Navigate to the markets page to ensure we're in the right place
                    print("Navigating to markets page...")
                    try:
                        await page.goto('https://deal.ig.com/deal/', wait_until='networkidle')
                        await page.wait_for_timeout(3000)
                    except:
                        pass
                    
                    # Extract all cookies
                    print("Extracting cookies...")
                    context_cookies = await context.cookies()
                    
                    for cookie in context_cookies:
                        if 'ig.com' in cookie.get('domain', ''):
                            cookies[cookie['name']] = cookie['value']
                    
                    print(f"Extracted {len(cookies)} cookies from Playwright session")
                    
                    # Show important cookies
                    important_cookies = ['CST', 'X-SECURITY-TOKEN', 'SESSION_ID', 'JSESSIONID']
                    for name in important_cookies:
                        if name in cookies:
                            print(f"  Found {name}: {cookies[name][:20]}...")
                    
                except Exception as e:
                    print(f"Error during login process: {e}")
                
                finally:
                    # Only close if we created a new browser, not if we connected to existing
                    try:
                        if 'chrome_user_data' in locals():
                            # We launched a persistent context, close it
                            await context.close()
                        # Don't close if we connected to existing browser
                    except:
                        pass
                    
        except Exception as e:
            print(f"Playwright error: {e}")
        
        return cookies
    
    def run_playwright_login(self, username: str = None, password: str = None, headless: bool = False) -> Dict[str, str]:
        """Sync wrapper for async playwright login"""
        try:
            return asyncio.run(self.playwright_login(username, password, headless))
        except Exception as e:
            print(f"Error running Playwright login: {e}")
            return {}
    
    def load_cookies_with_playwright(self, username: str = None, password: str = None, headless: bool = False) -> None:
        """Load cookies using Playwright automation"""
        print("Using Playwright to get fresh cookies...")
        
        playwright_cookies = self.run_playwright_login(username, password, headless)
        
        if playwright_cookies:
            # Add Playwright cookies to session
            for name, value in playwright_cookies.items():
                self.session.cookies.set(name, value, domain='.ig.com')
            
            print(f"Added {len(playwright_cookies)} cookies from Playwright to session")
        else:
            print("No cookies obtained from Playwright")
    
    def get_session_cookies(self) -> bool:
        """Get session cookies by visiting the main page"""
        try:
            print("Getting session cookies...")
            
            # Visit main page
            response = self.session.get(
                'https://deal.ig.com/', 
                headers=self.headers,
                timeout=30,
                allow_redirects=True
            )
            
            print(f"Main page status: {response.status_code}")
            print(f"Cookies received: {len(self.session.cookies)}")
            
            # Try to visit the deal page
            deal_response = self.session.get(
                'https://deal.ig.com/deal/', 
                headers=self.headers,
                timeout=30,
                allow_redirects=True
            )
            
            print(f"Deal page status: {deal_response.status_code}")
            print(f"Total cookies: {len(self.session.cookies)}")
            
            return True
            
        except Exception as e:
            print(f"Error getting session: {e}")
            return False
    
    def try_endpoint(self, endpoint: str) -> Optional[Dict]:
        """Try a specific endpoint"""
        try:
            epoch_time = self.get_current_epoch_time()
            
            # Try different URL formats
            urls = [
                f"{self.base_url}/{endpoint}?priceInSizeFlag=true&_={epoch_time}",
                f"{self.base_url}/{urllib.parse.quote(endpoint)}?priceInSizeFlag=true&_={epoch_time}",
                f"https://deal.ig.com/nwtpdeal/wtp/markets/watchlists/{endpoint}?priceInSizeFlag=true&_={epoch_time}"
            ]
            
            for url in urls:
                print(f"Trying: {url}")
                
                response = self.session.get(url, timeout=30)
                print(f"Status: {response.status_code}")
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        print(f"Success! Got JSON data with keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                        return data
                    except json.JSONDecodeError:
                        print(f"Got HTML response: {response.text[:200]}...")
                        continue
                        
                elif response.status_code == 401:
                    print("Unauthorized - endpoint requires authentication")
                elif response.status_code == 404:
                    print("Not found")
                else:
                    print(f"Error {response.status_code}: {response.text[:200]}")
            
            return None
            
        except Exception as e:
            print(f"Error with endpoint {endpoint}: {e}")
            return None
    
    def fetch_price_data(self) -> Optional[Dict]:
        """Fetch the latest price data from IG Markets"""
        
        if not self.get_session_cookies():
            print("Failed to establish session")
        
        print("\nTrying different endpoints...")
        
        for endpoint in self.endpoints:
            print(f"\n--- Trying endpoint: {endpoint} ---")
            data = self.try_endpoint(endpoint)
            if data:
                return data
        
        # Try direct market data endpoints
        print("\n--- Trying alternative endpoints ---")
        alternative_endpoints = [
            'https://deal.ig.com/nwtpdeal/wtp/markets/popular',
            'https://deal.ig.com/nwtpdeal/wtp/markets/trending',
            'https://deal.ig.com/nwtpdeal/wtp/markets/watchlist',
            'https://deal.ig.com/nwtpdeal/wtp/markets'
        ]
        
        for url in alternative_endpoints:
            try:
                epoch_time = self.get_current_epoch_time()
                full_url = f"{url}?_={epoch_time}"
                print(f"Trying: {full_url}")
                
                response = self.session.get(full_url, timeout=30)
                print(f"Status: {response.status_code}")
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        print(f"Success! Got data: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                        return data
                    except json.JSONDecodeError:
                        print(f"HTML response: {response.text[:100]}...")
                        
            except Exception as e:
                print(f"Error: {e}")
        
        return None
    
    def parse_instruments_data(self, data: Dict) -> List[Dict]:
        """Parse and structure instrument price data"""
        instruments = []
        
        print(f"Parsing data structure: {type(data)}")
        print(f"Data keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
        
        # Try different possible data structures
        markets_data = None
        if isinstance(data, dict):
            if 'markets' in data:
                markets_data = data['markets']
            elif 'data' in data and isinstance(data['data'], list):
                markets_data = data['data']
            elif 'instruments' in data:
                markets_data = data['instruments']
            elif isinstance(data, list):
                markets_data = data
        
        if not markets_data:
            print("No market data found in expected format")
            print(f"Full response: {json.dumps(data, indent=2)[:500]}...")
            return instruments
        
        print(f"Found {len(markets_data)} markets")
        
        for market in markets_data:
            if isinstance(market, dict):
                instrument = {
                    'epic': market.get('epic', market.get('symbol', 'N/A')),
                    'instrument_name': market.get('instrumentName', market.get('name', market.get('displayName', 'N/A'))),
                    'market_status': market.get('marketStatus', market.get('status', 'N/A')),
                    'bid_price': market.get('bid', market.get('bidPrice', 'N/A')),
                    'offer_price': market.get('offer', market.get('askPrice', market.get('offerPrice', 'N/A'))),
                    'last_price': market.get('lastPrice', market.get('price', market.get('low', market.get('high', 'N/A')))),
                    'change': market.get('change', market.get('netChange', 'N/A')),
                    'change_percent': market.get('changePercentage', market.get('percentChange', 'N/A')),
                    'high': market.get('high', market.get('dayHigh', 'N/A')),
                    'low': market.get('low', market.get('dayLow', 'N/A')),
                    'update_time': market.get('updateTime', market.get('timestamp', 'N/A')),
                    'timestamp': datetime.now().isoformat(),
                    'raw_data': market  # Include raw data for debugging
                }
                instruments.append(instrument)
        
        return instruments
    
    def get_latest_prices(self) -> List[Dict]:
        """Main method to get latest price data for all instruments"""
        print("Fetching latest price data from IG Markets...")
        
        data = self.fetch_price_data()
        if not data:
            print("No data received")
            return []
        
        instruments = self.parse_instruments_data(data)
        print(f"Successfully parsed data for {len(instruments)} instruments")
        
        return instruments
    
    def display_prices(self, instruments: List[Dict]) -> None:
        """Display price data in a formatted way"""
        if not instruments:
            print("No instrument data to display")
            return
        
        print("\n" + "="*120)
        print(f"{'Epic':<15} {'Name':<30} {'Bid':<12} {'Offer':<12} {'Last':<12} {'Change':<10} {'Change%':<10} {'Status':<15}")
        print("="*120)
        
        for instrument in instruments:
            print(f"{str(instrument['epic'])[:14]:<15} "
                  f"{str(instrument['instrument_name'])[:29]:<30} "
                  f"{str(instrument['bid_price'])[:11]:<12} "
                  f"{str(instrument['offer_price'])[:11]:<12} "
                  f"{str(instrument['last_price'])[:11]:<12} "
                  f"{str(instrument['change'])[:9]:<10} "
                  f"{str(instrument['change_percent'])[:9]:<10} "
                  f"{str(instrument['market_status'])[:14]:<15}")
    
    def save_to_json(self, instruments: List[Dict], filename: str = "ig_prices.json") -> None:
        """Save price data to JSON file"""
        try:
            with open(filename, 'w') as f:
                json.dump(instruments, f, indent=2)
            print(f"\nPrice data saved to {filename}")
        except Exception as e:
            print(f"Error saving to file: {e}")


def main():
    """Main function to run the price data fetcher"""
    import sys
    
    print("IG Markets Price Data Fetcher")
    print("=" * 40)
    
    # Parse command line arguments
    use_playwright = "--playwright" in sys.argv
    manual_cookies = "--manual-cookies" in sys.argv
    playwright_headless = "--headless" in sys.argv
    
    # Extract username and password if provided
    username = None
    password = None
    for i, arg in enumerate(sys.argv):
        if arg == "--user" and i + 1 < len(sys.argv):
            username = sys.argv[i + 1]
        elif arg == "--pass" and i + 1 < len(sys.argv):
            password = sys.argv[i + 1]
    
    fetcher = IGPriceDataFetcher()
    
    if use_playwright:
        print("Using Playwright for authentication...")
        fetcher.load_cookies_with_playwright(username, password, playwright_headless)
    elif manual_cookies:
        print("Using manual cookie input...")
        fetcher.manual_cookie_input()
    else:
        # Default behavior - try automatic methods first
        if len(fetcher.session.cookies) == 0:
            print("\nNo cookies found automatically.")
            print("\nOptions:")
            print("1. Run with --playwright flag to use browser automation")
            print("2. Run with --manual-cookies flag to enter cookies manually")
            print("3. Log into IG Markets in Chrome first, then re-run this script")
            print("4. Add cookies to ig_cookies.txt file")
            
            choice = input("\nChoose option (1-4) or press Enter to continue anyway: ").strip()
            
            if choice == "1":
                print("Using Playwright...")
                fetcher.load_cookies_with_playwright(headless=False)
            elif choice == "2":
                fetcher.manual_cookie_input()
            elif choice == "3":
                print("Please log into IG Markets in Chrome and re-run this script")
                return
    
    print(f"\nSession has {len(fetcher.session.cookies)} cookies loaded")
    
    instruments = fetcher.get_latest_prices()
    
    if instruments:
        fetcher.display_prices(instruments)
        fetcher.save_to_json(instruments)
    else:
        print("\nFailed to fetch price data from IG Markets")
        print("\nTroubleshooting:")
        print("1. Try: python trading.py --playwright")
        print("2. Try: python trading.py --playwright --user your_username --pass your_password")
        print("3. Try: python trading.py --manual-cookies")
        print("4. Check that your IG Markets account has access to market data")
        print("\nCommand options:")
        print("  --playwright          Use browser automation")
        print("  --playwright --headless   Use headless browser automation")
        print("  --manual-cookies      Manual cookie input")
        print("  --user USERNAME       Provide username for auto-login")
        print("  --pass PASSWORD       Provide password for auto-login")


if __name__ == "__main__":
    main()