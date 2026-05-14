#!/usr/bin/env python3
"""
Multi-Source Price Feed System
Combines multiple free sources to get real-time prices for all enhanced instruments
"""

import yfinance as yf
import requests
import json
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import time

class MultiSourcePriceFeed:
    def __init__(self):
        self.price_cache = {}
        self.cache_duration = 30  # seconds
        
        # Price source mappings for different instruments
        self.source_mapping = {
            # Forex - yfinance tickers
            'EUR/USD': {'source': 'yfinance', 'ticker': 'EURUSD=X'},
            'GBP/USD': {'source': 'yfinance', 'ticker': 'GBPUSD=X'},
            'USD/JPY': {'source': 'yfinance', 'ticker': 'USDJPY=X'},
            
            # Commodities - yfinance tickers
            'Gold': {'source': 'yfinance', 'ticker': 'GC=F'},
            'Oil': {'source': 'yfinance', 'ticker': 'CL=F'},
            
            # Crypto - yfinance tickers
            'Bitcoin': {'source': 'yfinance', 'ticker': 'BTC-USD'},
            
            # Additional instruments
            'Ethereum': {'source': 'yfinance', 'ticker': 'ETH-USD'},
            'S&P 500': {'source': 'yfinance', 'ticker': '^GSPC'},
            'NASDAQ': {'source': 'yfinance', 'ticker': '^IXIC'},
            'FTSE 100': {'source': 'yfinance', 'ticker': '^FTSE'},
            'Silver': {'source': 'yfinance', 'ticker': 'SI=F'},
            'Natural Gas': {'source': 'yfinance', 'ticker': 'NG=F'}
        }

    def get_yfinance_price(self, ticker: str) -> Optional[Tuple[float, float, float]]:
        """Get price from Yahoo Finance"""
        try:
            stock = yf.Ticker(ticker)
            
            # Get recent data
            hist = stock.history(period="1d", interval="1m")
            if len(hist) > 0:
                latest = hist.iloc[-1]
                price = latest['Close']
                
                # For forex, bid/ask spread is typically small
                spread = price * 0.0001  # 1 pip spread approximation
                bid = price - spread/2
                ask = price + spread/2
                
                return float(price), float(bid), float(ask)
            
            # Fallback to info if history fails
            info = stock.info
            if 'regularMarketPrice' in info:
                price = info['regularMarketPrice']
                spread = price * 0.0001
                bid = price - spread/2
                ask = price + spread/2
                return float(price), float(bid), float(ask)
                
        except Exception as e:
            print(f"⚠️ yfinance failed for {ticker}: {e}")
            return None

    def get_coinapi_price(self, symbol: str) -> Optional[Tuple[float, float, float]]:
        """Get crypto price from free CoinAPI alternative"""
        try:
            # Using CoinGecko free API as alternative
            url = f"https://api.coingecko.com/api/v3/simple/price"
            params = {
                'ids': symbol,
                'vs_currencies': 'usd'
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if symbol in data:
                    price = data[symbol]['usd']
                    spread = price * 0.001  # 0.1% spread for crypto
                    bid = price - spread/2
                    ask = price + spread/2
                    return float(price), float(bid), float(ask)
        except Exception as e:
            print(f"⚠️ CoinGecko failed for {symbol}: {e}")
            return None

    def get_current_price(self, instrument: str) -> Tuple[Optional[float], Optional[float], Optional[float]]:
        """Get current price from best available source"""
        # Check cache first
        cache_key = instrument
        if cache_key in self.price_cache:
            cached_data = self.price_cache[cache_key]
            if datetime.now() - cached_data['timestamp'] < timedelta(seconds=self.cache_duration):
                return cached_data['price'], cached_data['bid'], cached_data['ask']
        
        # Get from source
        if instrument not in self.source_mapping:
            print(f"❌ No price source configured for {instrument}")
            return None, None, None
        
        source_config = self.source_mapping[instrument]
        price_data = None
        
        if source_config['source'] == 'yfinance':
            price_data = self.get_yfinance_price(source_config['ticker'])
        elif source_config['source'] == 'coinapi':
            price_data = self.get_coinapi_price(source_config['ticker'])
        
        if price_data:
            price, bid, ask = price_data
            
            # Cache the result
            self.price_cache[cache_key] = {
                'price': price,
                'bid': bid,
                'ask': ask,
                'timestamp': datetime.now()
            }
            
            return price, bid, ask
        
        return None, None, None

    def get_all_prices(self) -> Dict[str, Dict]:
        """Get prices for all configured instruments"""
        all_prices = {}
        
        for instrument in self.source_mapping.keys():
            price, bid, ask = self.get_current_price(instrument)
            if price is not None:
                all_prices[instrument] = {
                    'price': price,
                    'bid': bid,
                    'ask': ask,
                    'timestamp': datetime.now().isoformat(),
                    'source': self.source_mapping[instrument]['source']
                }
            else:
                all_prices[instrument] = {
                    'price': None,
                    'error': 'Unable to fetch price'
                }
        
        return all_prices

    def test_all_sources(self):
        """Test all price sources"""
        print("🧪 TESTING MULTI-SOURCE PRICE FEEDS")
        print("=" * 50)
        
        all_prices = self.get_all_prices()
        
        working_sources = []
        failed_sources = []
        
        for instrument, data in all_prices.items():
            if data.get('price') is not None:
                source = self.source_mapping[instrument]['source']
                ticker = self.source_mapping[instrument]['ticker']
                print(f"✅ {instrument:12} | {data['price']:>10.5f} | {source:>10} | {ticker}")
                working_sources.append(instrument)
            else:
                print(f"❌ {instrument:12} | {'FAILED':>10} | {data.get('error', 'Unknown error')}")
                failed_sources.append(instrument)
        
        print("=" * 50)
        print(f"📊 SUMMARY:")
        print(f"   ✅ Working: {len(working_sources)}/{len(self.source_mapping)}")
        print(f"   ❌ Failed:  {len(failed_sources)}/{len(self.source_mapping)}")
        
        if working_sources:
            print(f"🔥 AVAILABLE INSTRUMENTS: {', '.join(working_sources)}")
        
        return all_prices

def main():
    feed = MultiSourcePriceFeed()
    feed.test_all_sources()

if __name__ == "__main__":
    main()