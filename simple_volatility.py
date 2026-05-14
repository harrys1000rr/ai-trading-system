#!/usr/bin/env python3
"""
Simple volatility analyzer - focus on current market data and spreads
"""

import requests
import json
import time
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SimpleVolatilityAnalyzer:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        
        # Curated list of most likely volatile instruments
        self.instruments = {
            # Major Forex
            'EUR/USD': 'CS.D.EURUSD.TODAY.IP',
            'GBP/USD': 'CS.D.GBPUSD.TODAY.IP',
            'USD/JPY': 'CS.D.USDJPY.TODAY.IP',
            'EUR/GBP': 'CS.D.EURGBP.TODAY.IP',
            'AUD/USD': 'CS.D.AUDUSD.TODAY.IP',
            'USD/CHF': 'CS.D.USDCHF.TODAY.IP',
            'NZD/USD': 'CS.D.NZDUSD.TODAY.IP',
            'USD/CAD': 'CS.D.USDCAD.TODAY.IP',
            
            # Cross Pairs (typically more volatile)
            'EUR/JPY': 'CS.D.EURJPY.TODAY.IP',
            'GBP/JPY': 'CS.D.GBPJPY.TODAY.IP',
            'AUD/JPY': 'CS.D.AUDJPY.TODAY.IP',
            'EUR/AUD': 'CS.D.EURAUD.TODAY.IP',
            'GBP/AUD': 'CS.D.GBPAUD.TODAY.IP',
            
            # Exotic Forex (high volatility)
            'USD/TRY': 'CS.D.USDTRY.TODAY.IP',
            'USD/ZAR': 'CS.D.USDZAR.TODAY.IP',
            'USD/MXN': 'CS.D.USDMXN.TODAY.IP',
            'EUR/TRY': 'CS.D.EURTRY.TODAY.IP',
            'GBP/TRY': 'CS.D.GBPTRY.TODAY.IP',
            
            # Major Indices
            'FTSE 100': 'IX.D.FTSE.DAILY.IP',
            'US Tech 100': 'IX.D.NASDAQ.DAILY.IP', 
            'Germany 40': 'IX.D.DAX.DAILY.IP',
            'Wall Street': 'IX.D.DOW.DAILY.IP',
            'US 500': 'IX.D.SPTRD.DAILY.IP',
            'France 40': 'IX.D.CAC.DAILY.IP',
            'Japan 225': 'IX.D.NIKKEI.DAILY.IP',
            
            # Cryptocurrencies (high volatility)
            'Bitcoin': 'CS.D.BITCOIN.TODAY.IP',
            'Ether': 'CS.D.ETHEREUM.TODAY.IP',
            'Litecoin': 'CS.D.LITECOIN.TODAY.IP',
            'Bitcoin Cash': 'CS.D.BITCOINCASH.TODAY.IP',
            'Ripple': 'CS.D.RIPPLE.TODAY.IP',
            
            # Energy (volatile)
            'Oil - US Crude': 'CC.D.CL.USS.IP',
            'Oil - Brent Crude': 'CC.D.LCO.USS.IP',
            'Natural Gas': 'CC.D.NG.USS.IP',
            
            # Metals
            'Spot Gold': 'CS.D.CFIGOLD.TODAY.IP',
            'Spot Silver': 'CS.D.CFISILVER.TODAY.IP',
            'Copper': 'CC.D.HG.USS.IP',
            
            # High volatility stocks
            'Tesla Motors Inc': 'UA.D.TSLA.CASH.IP',
            'GameStop Corp': 'UA.D.GME.CASH.IP',
            'AMC Entertainment': 'UA.D.AMC.CASH.IP',
            'NVIDIA Corp': 'UA.D.NVDA.CASH.IP',
            'Palantir Technologies': 'UA.D.PLTR.CASH.IP',
            'Apple Inc': 'UA.D.AAPL.CASH.IP',
            'Amazon.com Inc': 'UA.D.AMZN.CASH.IP',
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
            'Version': '2',
            'CST': self.cst_token,
            'X-SECURITY-TOKEN': self.security_token
        }
    
    def analyze_instrument_simple(self, name, epic):
        """Simple analysis based on current market data"""
        session = requests.Session()
        headers = self.get_headers()
        
        try:
            # Get current market data
            market_response = session.get(f"{self.base_url}/markets/{epic}", headers=headers, timeout=15)
            
            if market_response.status_code != 200:
                return None
            
            market_data = market_response.json()
            snapshot = market_data.get('snapshot', {})
            instrument_data = market_data.get('instrument', {})
            dealing_rules = market_data.get('dealingRules', {})
            
            # Basic market info
            market_status = snapshot.get('marketStatus', 'Unknown')
            if market_status not in ['TRADEABLE', 'ON_AUCTION']:
                return None
            
            bid = snapshot.get('bid')
            offer = snapshot.get('offer')
            
            if not bid or not offer:
                return None
            
            # Calculate spread metrics
            spread_absolute = abs(offer - bid)
            mid_price = (bid + offer) / 2
            spread_percent = (spread_absolute / mid_price) * 100 if mid_price != 0 else 0
            
            # Get additional volatility indicators
            high_price = snapshot.get('high', mid_price)
            low_price = snapshot.get('low', mid_price)
            daily_range = high_price - low_price
            daily_range_percent = (daily_range / mid_price) * 100 if mid_price != 0 else 0
            
            # Market info
            min_deal_size = dealing_rules.get('minDealSize', {}).get('value', 1)
            margin_factor = instrument_data.get('marginFactor', 100)
            
            # Calculate volatility score based on available data
            volatility_score = (
                spread_percent * 20 +  # Spread indicates volatility
                daily_range_percent * 10 +  # Daily range
                (1 / margin_factor) * 100 if margin_factor else 0  # Lower margin = higher volatility
            )
            
            # Category bonus (some asset classes are inherently more volatile)
            category_bonus = 0
            name_lower = name.lower()
            if any(x in name_lower for x in ['bitcoin', 'ether', 'crypto', 'litecoin', 'ripple']):
                category_bonus = 50  # Crypto bonus
            elif any(x in name_lower for x in ['try', 'zar', 'mxn']):
                category_bonus = 30  # Exotic forex bonus
            elif any(x in name_lower for x in ['tesla', 'gamestop', 'amc', 'nvidia']):
                category_bonus = 20  # Meme/tech stock bonus
            elif any(x in name_lower for x in ['oil', 'gas', 'energy']):
                category_bonus = 15  # Energy bonus
            elif any(x in name_lower for x in ['jpy', 'aud', 'nzd']):
                category_bonus = 10  # Cross-pair bonus
            
            volatility_score += category_bonus
            
            result = {
                'name': name,
                'epic': epic,
                'current_price': mid_price,
                'bid': bid,
                'offer': offer,
                'spread_absolute': spread_absolute,
                'spread_percent': spread_percent,
                'high_price': high_price,
                'low_price': low_price,
                'daily_range': daily_range,
                'daily_range_percent': daily_range_percent,
                'volatility_score': volatility_score,
                'market_status': market_status,
                'min_deal_size': min_deal_size,
                'margin_factor': margin_factor,
                'category_bonus': category_bonus
            }
            
            logger.info(f"✅ {name}: Score={volatility_score:.1f}, Spread={spread_percent:.3f}%, Range={daily_range_percent:.2f}%")
            return result
            
        except Exception as e:
            logger.error(f"❌ {name}: Error - {str(e)}")
            return None
    
    def run_analysis(self, max_workers=10):
        """Run simple volatility analysis"""
        logger.info("🚀 RUNNING SIMPLE VOLATILITY ANALYSIS")
        logger.info(f"📊 Analyzing {len(self.instruments)} instruments")
        
        # Authenticate
        if not self.authenticate():
            return []
        
        start_time = time.time()
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all analysis tasks
            future_to_instrument = {
                executor.submit(self.analyze_instrument_simple, name, epic): (name, epic)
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
    
    def rank_top_10(self, results):
        """Rank and display top 10 most volatile instruments"""
        if not results:
            logger.error("No results to rank!")
            return []
        
        # Sort by volatility score
        sorted_results = sorted(results, key=lambda x: x['volatility_score'], reverse=True)
        top_10 = sorted_results[:10]
        
        logger.info(f"\n{'='*100}")
        logger.info("🔥 TOP 10 MOST VOLATILE INSTRUMENTS FOR DAY TRADING")
        logger.info(f"{'='*100}")
        
        for i, instrument in enumerate(top_10, 1):
            logger.info(f"\n{i:2}. 🎯 {instrument['name']} ({instrument['epic']})")
            logger.info(f"    💰 Current Price: {instrument['current_price']:.4f}")
            logger.info(f"    🔥 Volatility Score: {instrument['volatility_score']:.1f}")
            logger.info(f"    📊 Spread: {instrument['spread_percent']:.3f}% ({instrument['spread_absolute']:.4f})")
            logger.info(f"    📈 Daily Range: {instrument['daily_range_percent']:.2f}%")
            logger.info(f"    💹 Bid/Offer: {instrument['bid']:.4f}/{instrument['offer']:.4f}")
            logger.info(f"    ⚖️  Margin Factor: {instrument['margin_factor']}%")
            logger.info(f"    📏 Min Deal Size: {instrument['min_deal_size']}")
            logger.info(f"    🏷️  Category Bonus: {instrument['category_bonus']}")
        
        # Summary by category
        logger.info(f"\n{'='*80}")
        logger.info("📋 CATEGORY BREAKDOWN IN TOP 10")
        logger.info(f"{'='*80}")
        
        categories = {}
        for instrument in top_10:
            name = instrument['name'].lower()
            if any(x in name for x in ['bitcoin', 'ether', 'crypto', 'litecoin', 'ripple']):
                category = 'Cryptocurrency'
            elif any(x in name for x in ['try', 'zar', 'mxn']):
                category = 'Exotic Forex'
            elif any(x in name for x in ['eur', 'usd', 'gbp', 'jpy', 'aud', 'chf', 'cad', 'nzd']) and '/' in name:
                category = 'Major Forex'
            elif any(x in name for x in ['tesla', 'gamestop', 'amc', 'nvidia', 'apple', 'amazon']):
                category = 'Individual Stocks'
            elif any(x in name for x in ['oil', 'gas', 'energy']):
                category = 'Energy Commodities'
            elif any(x in name for x in ['gold', 'silver', 'copper']):
                category = 'Metals'
            elif any(x in name for x in ['ftse', 'nasdaq', 'dax', 'dow', 'tech', 'wall']):
                category = 'Stock Indices'
            else:
                category = 'Other'
            
            if category not in categories:
                categories[category] = []
            categories[category].append(instrument['name'])
        
        for category, instruments in categories.items():
            logger.info(f"🏷️  {category}: {len(instruments)} instrument(s)")
            for inst in instruments:
                logger.info(f"   • {inst}")
        
        return top_10

def main():
    analyzer = SimpleVolatilityAnalyzer()
    results = analyzer.run_analysis(max_workers=15)
    top_10 = analyzer.rank_top_10(results)
    
    if top_10:
        logger.info(f"\n🎉 ANALYSIS COMPLETE!")
        logger.info(f"📈 Top volatile instruments identified for day trading")
        logger.info(f"💡 Consider factors like spreads, margin requirements, and market hours")
    else:
        logger.error("❌ No instruments could be analyzed")
    
    return top_10

if __name__ == "__main__":
    main()