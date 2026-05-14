#!/usr/bin/env python3
"""
IG Trading Volatility Analyzer - Find the most volatile instruments for day trading
"""

import requests
import json
import time
import logging
import statistics
import math
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class VolatilityAnalyzer:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        
        # Comprehensive list of instruments across all asset classes
        self.instruments = {
            # Major Indices
            'FTSE 100': 'IX.D.FTSE.DAILY.IP',
            'US Tech 100': 'IX.D.NASDAQ.DAILY.IP', 
            'Germany 40': 'IX.D.DAX.DAILY.IP',
            'Wall Street': 'IX.D.DOW.DAILY.IP',
            'US 500': 'IX.D.SPTRD.DAILY.IP',
            'France 40': 'IX.D.CAC.DAILY.IP',
            'Japan 225': 'IX.D.NIKKEI.DAILY.IP',
            'Australia 200': 'IX.D.ASX.DAILY.IP',
            'FTSE 250': 'IX.D.FTMC.DAILY.IP',
            
            # Major Forex Pairs
            'EUR/USD': 'CS.D.EURUSD.TODAY.IP',
            'GBP/USD': 'CS.D.GBPUSD.TODAY.IP',
            'USD/JPY': 'CS.D.USDJPY.TODAY.IP',
            'EUR/GBP': 'CS.D.EURGBP.TODAY.IP',
            'USD/CHF': 'CS.D.USDCHF.TODAY.IP',
            'AUD/USD': 'CS.D.AUDUSD.TODAY.IP',
            'USD/CAD': 'CS.D.USDCAD.TODAY.IP',
            'NZD/USD': 'CS.D.NZDUSD.TODAY.IP',
            'EUR/JPY': 'CS.D.EURJPY.TODAY.IP',
            'GBP/JPY': 'CS.D.GBPJPY.TODAY.IP',
            
            # Exotic Forex
            'USD/TRY': 'CS.D.USDTRY.TODAY.IP',
            'USD/ZAR': 'CS.D.USDZAR.TODAY.IP',
            'USD/MXN': 'CS.D.USDMXN.TODAY.IP',
            'EUR/TRY': 'CS.D.EURTRY.TODAY.IP',
            
            # Cryptocurrencies
            'Bitcoin': 'CS.D.BITCOIN.TODAY.IP',
            'Ether': 'CS.D.ETHEREUM.TODAY.IP',
            'Litecoin': 'CS.D.LITECOIN.TODAY.IP',
            'Bitcoin Cash': 'CS.D.BITCOINCASH.TODAY.IP',
            'Ripple': 'CS.D.RIPPLE.TODAY.IP',
            
            # Commodities - Energy
            'Oil - US Crude': 'CC.D.CL.USS.IP',
            'Oil - Brent Crude': 'CC.D.LCO.USS.IP',
            'Natural Gas': 'CC.D.NG.USS.IP',
            
            # Commodities - Metals
            'Spot Gold': 'CS.D.CFIGOLD.TODAY.IP',
            'Spot Silver': 'CS.D.CFISILVER.TODAY.IP',
            'Copper': 'CC.D.HG.USS.IP',
            'Platinum': 'CC.D.PL.USS.IP',
            'Palladium': 'CC.D.PA.USS.IP',
            
            # Individual Stocks - Tech
            'Apple Inc': 'UA.D.AAPL.CASH.IP',
            'Tesla Motors Inc': 'UA.D.TSLA.CASH.IP',
            'Amazon.com Inc': 'UA.D.AMZN.CASH.IP',
            'Microsoft Corp': 'UA.D.MSFT.CASH.IP',
            'NVIDIA Corp': 'UA.D.NVDA.CASH.IP',
            'Meta Platforms Inc': 'UA.D.META.CASH.IP',
            'Alphabet Inc': 'UA.D.GOOGL.CASH.IP',
            'Netflix Inc': 'UA.D.NFLX.CASH.IP',
            
            # Individual Stocks - Other
            'GameStop Corp': 'UA.D.GME.CASH.IP',
            'AMC Entertainment': 'UA.D.AMC.CASH.IP',
            'Palantir Technologies': 'UA.D.PLTR.CASH.IP',
            
            # UK Stocks
            'Barclays PLC': 'KA.D.BARC.CASH.IP',
            'Lloyds Banking Group PLC': 'KA.D.LLOY.CASH.IP',
            'Tesco PLC': 'KA.D.TSCO.CASH.IP',
            'Vodafone Group PLC': 'KA.D.VOD.CASH.IP',
            'Royal Dutch Shell': 'KA.D.SHEL.CASH.IP',
        }
    
    def authenticate(self):
        """Authenticate with IG API"""
        logger.info("🔐 Authenticating with IG API...")
        
        headers = {
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2'
        }
        
        auth_data = {"identifier": self.USERNAME, "password": self.PASSWORD}
        
        session = requests.Session()
        response = session.post(f"{self.base_url}/session", json=auth_data, headers=headers, timeout=20)
        
        if response.status_code == 200:
            self.cst_token = response.headers.get('CST')
            self.security_token = response.headers.get('X-SECURITY-TOKEN')
            logger.info(f"✅ Authentication successful")
            return True
        else:
            logger.error(f"❌ Authentication failed: {response.text}")
            return False
    
    def get_headers(self):
        """Get headers with authentication tokens"""
        return {
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '3',  # Using V3 for historical data
            'CST': self.cst_token,
            'X-SECURITY-TOKEN': self.security_token
        }
    
    def analyze_single_instrument(self, name, epic):
        """Analyze volatility of a single instrument"""
        logger.info(f"📊 Analyzing {name} ({epic})")
        
        session = requests.Session()
        headers = self.get_headers()
        
        try:
            # Get current market data
            market_response = session.get(f"{self.base_url}/markets/{epic}", headers=headers, timeout=15)
            
            if market_response.status_code != 200:
                logger.warning(f"❌ {name}: Market data unavailable")
                return None
            
            market_data = market_response.json()
            snapshot = market_data.get('snapshot', {})
            
            # Check if market is tradeable
            market_status = snapshot.get('marketStatus', 'Unknown')
            if market_status not in ['TRADEABLE', 'ON_AUCTION']:
                logger.warning(f"⚠️ {name}: Market not active ({market_status})")
                return None
            
            current_price = (snapshot.get('bid', 0) + snapshot.get('offer', 0)) / 2
            if current_price == 0:
                logger.warning(f"❌ {name}: No valid price data")
                return None
            
            # Get historical price data (1-hour resolution, last 7 days)
            price_response = session.get(
                f"{self.base_url}/prices/{epic}",
                headers=headers,
                params={
                    'resolution': 'HOUR',
                    'max': 168,  # 7 days * 24 hours
                    'pageSize': 168
                },
                timeout=20
            )
            
            if price_response.status_code != 200:
                logger.warning(f"❌ {name}: Historical data unavailable")
                return None
            
            price_data = price_response.json()
            prices = price_data.get('prices', [])
            
            if len(prices) < 24:  # Need at least 24 hours of data
                logger.warning(f"⚠️ {name}: Insufficient price history ({len(prices)} points)")
                return None
            
            # Calculate volatility metrics
            volatility_metrics = self.calculate_volatility_metrics(prices, current_price, name)
            
            if volatility_metrics:
                volatility_metrics.update({
                    'name': name,
                    'epic': epic,
                    'current_price': current_price,
                    'market_status': market_status,
                    'bid': snapshot.get('bid'),
                    'offer': snapshot.get('offer'),
                    'spread': abs(snapshot.get('offer', 0) - snapshot.get('bid', 0)),
                    'data_points': len(prices)
                })
                
                logger.info(f"✅ {name}: Volatility={volatility_metrics['hourly_volatility']:.2f}%, ATR={volatility_metrics['atr']:.4f}")
                return volatility_metrics
            
        except Exception as e:
            logger.error(f"❌ {name}: Error - {str(e)}")
            return None
    
    def calculate_volatility_metrics(self, prices, current_price, name):
        """Calculate comprehensive volatility metrics"""
        try:
            # Extract hourly returns
            hourly_returns = []
            highs = []
            lows = []
            closes = []
            
            for price_point in prices:
                if 'closePrice' in price_point and 'highPrice' in price_point and 'lowPrice' in price_point:
                    # Handle different price formats
                    close_data = price_point['closePrice']
                    high_data = price_point['highPrice']
                    low_data = price_point['lowPrice']
                    
                    # Try to extract price - handle both direct value and bid/ask/mid format
                    close = None
                    high = None  
                    low = None
                    
                    if isinstance(close_data, dict):
                        close = close_data.get('mid') or close_data.get('bid') or close_data.get('ask')
                    else:
                        close = close_data
                        
                    if isinstance(high_data, dict):
                        high = high_data.get('mid') or high_data.get('bid') or high_data.get('ask')
                    else:
                        high = high_data
                        
                    if isinstance(low_data, dict):
                        low = low_data.get('mid') or low_data.get('bid') or low_data.get('ask')
                    else:
                        low = low_data
                    
                    if close and high and low:
                        closes.append(float(close))
                        highs.append(float(high))
                        lows.append(float(low))
            
            if len(closes) < 24:
                return None
            
            # Calculate hourly returns
            for i in range(1, len(closes)):
                if closes[i-1] != 0:
                    return_pct = (closes[i] - closes[i-1]) / closes[i-1] * 100
                    hourly_returns.append(return_pct)
            
            if len(hourly_returns) < 23:
                return None
            
            # Standard volatility metrics
            hourly_volatility = statistics.stdev(hourly_returns)
            daily_volatility = hourly_volatility * math.sqrt(24)  # Annualize to daily
            
            # Average True Range (ATR) - last 14 periods
            atr_periods = min(14, len(highs))
            true_ranges = []
            
            for i in range(1, atr_periods + 1):
                high_low = highs[i] - lows[i]
                high_close = abs(highs[i] - closes[i-1])
                low_close = abs(lows[i] - closes[i-1])
                true_range = max(high_low, high_close, low_close)
                true_ranges.append(true_range)
            
            atr = statistics.mean(true_ranges) if true_ranges else 0
            atr_percent = (atr / current_price * 100) if current_price != 0 else 0
            
            # Price movement range (max/min in period)
            price_range = (max(highs) - min(lows)) / current_price * 100
            
            # Recent volatility (last 24 hours)
            recent_returns = hourly_returns[-24:] if len(hourly_returns) >= 24 else hourly_returns
            recent_volatility = statistics.stdev(recent_returns) if len(recent_returns) > 1 else hourly_volatility
            
            # Volatility score (weighted combination)
            volatility_score = (
                hourly_volatility * 0.4 +
                atr_percent * 0.3 +
                price_range * 0.2 +
                recent_volatility * 0.1
            )
            
            return {
                'hourly_volatility': hourly_volatility,
                'daily_volatility': daily_volatility,
                'atr': atr,
                'atr_percent': atr_percent,
                'price_range': price_range,
                'recent_volatility': recent_volatility,
                'volatility_score': volatility_score,
                'avg_hourly_return': statistics.mean([abs(r) for r in hourly_returns]),
                'max_hourly_return': max([abs(r) for r in hourly_returns]),
                'min_price': min(lows),
                'max_price': max(highs)
            }
            
        except Exception as e:
            logger.error(f"Error calculating volatility for {name}: {e}")
            return None
    
    def run_volatility_analysis(self, max_workers=10):
        """Run comprehensive volatility analysis on all instruments"""
        logger.info("🚀 STARTING COMPREHENSIVE VOLATILITY ANALYSIS")
        logger.info(f"📊 Analyzing {len(self.instruments)} instruments")
        logger.info(f"⚡ Max concurrent threads: {max_workers}")
        
        # Authenticate
        if not self.authenticate():
            return []
        
        start_time = time.time()
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all analysis tasks
            future_to_instrument = {
                executor.submit(self.analyze_single_instrument, name, epic): (name, epic)
                for name, epic in self.instruments.items()
            }
            
            # Collect results
            for future in as_completed(future_to_instrument):
                name, epic = future_to_instrument[future]
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                except Exception as e:
                    logger.error(f"❌ {name}: Future exception - {e}")
        
        total_time = time.time() - start_time
        
        logger.info(f"\n⏳ Analysis completed in {total_time:.2f} seconds")
        logger.info(f"📊 Successfully analyzed: {len(results)}/{len(self.instruments)} instruments")
        
        return results
    
    def rank_instruments(self, results):
        """Rank instruments by day trading suitability"""
        logger.info("\n🏆 RANKING INSTRUMENTS FOR DAY TRADING")
        
        if not results:
            logger.error("No results to rank!")
            return []
        
        # Sort by volatility score (descending)
        sorted_results = sorted(results, key=lambda x: x['volatility_score'], reverse=True)
        
        logger.info(f"\n{'='*100}")
        logger.info("🔥 TOP 10 MOST VOLATILE INSTRUMENTS FOR DAY TRADING")
        logger.info(f"{'='*100}")
        
        top_10 = sorted_results[:10]
        
        for i, instrument in enumerate(top_10, 1):
            logger.info(f"\n{i:2}. 🎯 {instrument['name']} ({instrument['epic']})")
            logger.info(f"    💰 Current Price: {instrument['current_price']:.4f}")
            logger.info(f"    🔥 Volatility Score: {instrument['volatility_score']:.2f}")
            logger.info(f"    📊 Hourly Volatility: {instrument['hourly_volatility']:.2f}%")
            logger.info(f"    📈 Daily Volatility: {instrument['daily_volatility']:.2f}%")
            logger.info(f"    🎪 ATR: {instrument['atr']:.4f} ({instrument['atr_percent']:.2f}%)")
            logger.info(f"    📊 Price Range (7d): {instrument['price_range']:.2f}%")
            logger.info(f"    ⚡ Max Hourly Move: {instrument['max_hourly_return']:.2f}%")
            logger.info(f"    🎪 Spread: {instrument['spread']:.4f}")
            logger.info(f"    📍 Market Status: {instrument['market_status']}")
        
        # Additional analysis
        logger.info(f"\n{'='*80}")
        logger.info("📋 VOLATILITY ANALYSIS SUMMARY")
        logger.info(f"{'='*80}")
        
        # Category breakdown
        categories = {
            'Crypto': ['Bitcoin', 'Ether', 'Litecoin', 'Bitcoin Cash', 'Ripple'],
            'Forex Exotic': ['USD/TRY', 'USD/ZAR', 'USD/MXN', 'EUR/TRY'],
            'Individual Stocks': ['Tesla', 'GameStop', 'AMC', 'NVIDIA', 'Palantir'],
            'Energy': ['Oil', 'Natural Gas'],
            'Metals': ['Gold', 'Silver', 'Copper', 'Platinum', 'Palladium'],
            'Major Forex': ['EUR/USD', 'GBP/USD', 'USD/JPY', 'EUR/GBP'],
            'Indices': ['FTSE', 'NASDAQ', 'DAX', 'DOW', 'S&P']
        }
        
        for category, keywords in categories.items():
            category_instruments = [
                r for r in top_10 
                if any(keyword.lower() in r['name'].lower() for keyword in keywords)
            ]
            if category_instruments:
                logger.info(f"\n🏷️  {category}: {len(category_instruments)} instruments in top 10")
                avg_volatility = sum(r['volatility_score'] for r in category_instruments) / len(category_instruments)
                logger.info(f"     Average volatility score: {avg_volatility:.2f}")
        
        return top_10

def main():
    analyzer = VolatilityAnalyzer()
    results = analyzer.run_volatility_analysis(max_workers=15)
    top_10 = analyzer.rank_instruments(results)
    
    logger.info(f"\n🎉 VOLATILITY ANALYSIS COMPLETE!")
    logger.info(f"📄 Top 10 most volatile instruments identified for day trading")
    
    return top_10

if __name__ == "__main__":
    main()