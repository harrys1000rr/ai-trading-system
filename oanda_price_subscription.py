#!/usr/bin/env python3
"""
OANDA Price Subscription Service
Real-time price feeds from OANDA API for forex instruments
"""

import requests
import json
import time
import logging
from datetime import datetime
import threading
from typing import Dict, List, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('oanda_price_feed.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class OandaPriceSubscription:
    def __init__(self):
        self.base_url = "https://dashboard.acuitytrading.com/OandaPriceApi/GetPrice"
        self.api_key = "4b12e6bb-7ecd-49f7-9bbc-2e03644ce41f"
        
        # HTTP headers matching the curl request
        self.headers = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-GB,en;q=0.9',
            'content-type': 'application/x-www-form-urlencoded',
            'origin': 'https://www.oanda.com',
            'priority': 'u=1, i',
            'referer': 'https://www.oanda.com/',
            'sec-ch-ua': '"Google Chrome";v="147", "Not.A/Brand";v="8", "Chromium";v="147"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'cross-site',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36'
        }
        
        # Major forex instruments for subscription
        self.instruments = [
            'EUR_USD',  # Most traded
            'GBP_USD',  # Cable
            'USD_JPY',  # Yen cross
            'EUR_GBP',  # Euro-Pound cross
            'EUR_JPY',  # Euro-Yen cross
            'USD_CHF',  # Swissy
            'AUD_USD',  # Aussie
            'USD_CAD',  # Loonie
            'GBP_JPY',  # Pound-Yen
            'CHF_JPY'   # Swiss-Yen
        ]
        
        # Price data storage
        self.price_data = {}
        self.subscription_active = False
        
    def get_single_price(self, instrument: str) -> Optional[Dict]:
        """Get price for a single instrument"""
        try:
            # Prepare the POST data
            data = {
                'lang': 'en-GB',
                'region': 'OEL',
                'instrumentName': instrument
            }
            
            # Add API key and widget name as URL parameters
            params = {
                'widgetName': 'oandainstrumentpage',
                'apikey': self.api_key
            }
            
            # Make the request
            response = requests.post(
                self.base_url,
                headers=self.headers,
                params=params,
                data=data,
                timeout=10
            )
            
            if response.status_code == 200:
                price_info = response.json()
                
                # Extract key price data from OANDA format
                if price_info:
                    processed_data = {
                        'instrument': instrument,
                        'timestamp': datetime.now(),
                        'bid': price_info.get('b'),      # bid price
                        'ask': price_info.get('s'),      # ask/sell price  
                        'spread': price_info.get('sp'),  # spread
                        'change': price_info.get('c'),   # change
                        'change_percent': price_info.get('m'), # change percent
                        'high': price_info.get('h'),     # high
                        'low': price_info.get('l'),      # low
                        'open': price_info.get('d'),     # daily open
                        'name': price_info.get('name'),  # display name
                        'raw_data': price_info
                    }
                    
                    # Calculate mid price
                    if processed_data['bid'] and processed_data['ask']:
                        try:
                            processed_data['mid'] = (float(processed_data['bid']) + float(processed_data['ask'])) / 2
                        except (ValueError, TypeError):
                            processed_data['mid'] = None
                    
                    mid_str = f"{processed_data.get('mid'):.5f}" if processed_data.get('mid') else 'N/A'
                    change_str = str(processed_data.get('change_percent', 'N/A'))
                    
                    logger.info(f"📊 {instrument}: Bid={processed_data['bid']}, Ask={processed_data['ask']}, "
                               f"Mid={mid_str}, Change={change_str}%")
                    
                    return processed_data
                else:
                    logger.warning(f"⚠️  {instrument}: Empty response data")
                    return None
            else:
                logger.error(f"❌ {instrument}: HTTP {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ {instrument}: Request error - {e}")
            return None
        except Exception as e:
            logger.error(f"❌ {instrument}: Unexpected error - {e}")
            return None
    
    def test_api_connection(self):
        """Test API connection with EUR/USD"""
        logger.info("🧪 Testing OANDA API connection...")
        
        test_result = self.get_single_price('EUR_USD')
        
        if test_result:
            logger.info("✅ API connection successful!")
            logger.info(f"📈 EUR/USD Sample Data:")
            logger.info(f"   Bid: {test_result['bid']}")
            logger.info(f"   Ask: {test_result['ask']}")
            logger.info(f"   Mid: {test_result.get('mid', 'N/A')}")
            logger.info(f"   Change: {test_result.get('change_percent', 'N/A')}%")
            logger.info(f"   Spread: {test_result.get('spread', 'N/A')}")
            return True
        else:
            logger.error("❌ API connection failed!")
            return False
    
    def subscribe_to_instrument(self, instrument: str, interval: float = 2.0):
        """Subscribe to real-time prices for a single instrument"""
        logger.info(f"🔔 Starting subscription for {instrument} (every {interval}s)")
        
        while self.subscription_active:
            try:
                price_data = self.get_single_price(instrument)
                
                if price_data:
                    self.price_data[instrument] = price_data
                
                time.sleep(interval)
                
            except Exception as e:
                logger.error(f"❌ {instrument} subscription error: {e}")
                time.sleep(5)  # Wait longer on error
    
    def start_multi_instrument_subscription(self, instruments: List[str] = None, interval: float = 3.0):
        """Start subscription for multiple instruments using threads"""
        if instruments is None:
            instruments = self.instruments[:5]  # Top 5 by default
        
        logger.info("🚀 OANDA MULTI-INSTRUMENT PRICE SUBSCRIPTION")
        logger.info("=" * 60)
        logger.info(f"📊 Instruments: {instruments}")
        logger.info(f"⏱  Update interval: {interval} seconds")
        logger.info("=" * 60)
        
        self.subscription_active = True
        threads = []
        
        # Start a thread for each instrument
        for instrument in instruments:
            thread = threading.Thread(
                target=self.subscribe_to_instrument,
                args=(instrument, interval),
                daemon=True
            )
            thread.start()
            threads.append(thread)
            
            # Small delay to stagger requests
            time.sleep(0.5)
        
        logger.info(f"🎯 Started {len(threads)} price subscription threads")
        
        try:
            # Keep main thread alive and show summary periodically
            while True:
                time.sleep(30)  # Show summary every 30 seconds
                self.show_price_summary()
                
        except KeyboardInterrupt:
            logger.info("\n🛑 Stopping price subscription...")
            self.subscription_active = False
            
            # Wait for threads to finish
            for thread in threads:
                thread.join(timeout=2)
            
            logger.info("✅ All subscription threads stopped")
    
    def show_price_summary(self):
        """Display current price summary"""
        logger.info("\n📊 CURRENT PRICE SUMMARY")
        logger.info("-" * 50)
        
        for instrument, data in self.price_data.items():
            if data:
                age = (datetime.now() - data['timestamp']).total_seconds()
                bid_str = f"{data['bid']:>8.5f}" if data['bid'] else "    N/A "
                ask_str = f"{data['ask']:>8.5f}" if data['ask'] else "    N/A "
                mid_str = f"{data.get('mid', 0):.5f}" if data.get('mid') else "N/A"
                change_str = f"{data.get('change_percent', 0):.3f}" if data.get('change_percent') else "N/A"
                
                logger.info(f"{instrument:8} | Bid: {bid_str} | Ask: {ask_str} | "
                           f"Mid: {mid_str:>8} | Change: {change_str:>6}% | Age: {age:.1f}s")
        
        logger.info("-" * 50)
    
    def run_price_feed_test(self):
        """Run comprehensive price feed test"""
        logger.info("🧪 OANDA PRICE FEED COMPREHENSIVE TEST")
        logger.info("=" * 60)
        
        # Test 1: API Connection
        logger.info("\n📡 Test 1: API Connection")
        if not self.test_api_connection():
            return False
        
        # Test 2: Multiple Instruments
        logger.info("\n📊 Test 2: Multiple Instruments Test")
        test_instruments = ['EUR_USD', 'GBP_USD', 'USD_JPY']
        
        for instrument in test_instruments:
            logger.info(f"🔍 Testing {instrument}...")
            result = self.get_single_price(instrument)
            if result:
                logger.info(f"✅ {instrument}: Success")
            else:
                logger.warning(f"⚠️  {instrument}: Failed")
            time.sleep(1)
        
        # Test 3: Data Quality Check
        logger.info("\n🔍 Test 3: Data Quality Check")
        eur_usd = self.get_single_price('EUR_USD')
        if eur_usd:
            logger.info(f"✅ Data completeness check:")
            logger.info(f"   Bid: {'✓' if eur_usd['bid'] else '✗'}")
            logger.info(f"   Ask: {'✓' if eur_usd['ask'] else '✗'}")
            logger.info(f"   Spread: {'✓' if eur_usd.get('spread') else '✗'}")
            logger.info(f"   Change%: {'✓' if eur_usd.get('change_percent') else '✗'}")
        
        logger.info("\n🎉 Price feed test completed!")
        return True

def main():
    """Main function to run price subscription"""
    subscription = OandaPriceSubscription()
    
    # Run comprehensive test first
    if subscription.run_price_feed_test():
        logger.info("\n🚀 Starting live price subscription...")
        time.sleep(2)
        
        # Start live subscription for top volatile instruments
        volatile_instruments = ['EUR_USD', 'GBP_USD', 'EUR_JPY', 'GBP_JPY', 'USD_JPY']
        subscription.start_multi_instrument_subscription(volatile_instruments, interval=2.0)
    else:
        logger.error("❌ Test failed, not starting live subscription")

if __name__ == "__main__":
    main()