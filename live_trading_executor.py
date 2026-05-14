#!/usr/bin/env python3
"""
Live Trading Executor - Connects to IG Demo API for Real Trade Execution
Executes actual trades when signals are generated with 75%+ confidence
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Optional, Tuple
from technical_analysis_engine import TechnicalAnalysisEngine
import feedparser
from textblob import TextBlob

class LiveTradingExecutor:
    def __init__(self):
        # IG Demo API credentials
        self.API_KEY = '1621d93bf4af31f95d848ac9243f54f2cd4acb14'
        self.USERNAME = 'HARRY8830'
        self.PASSWORD = 'Mother24!'
        self.BASE_URL = 'https://demo-api.ig.com/gateway/deal'
        
        self.session = requests.Session()
        self.authenticated = False
        
        # Trading parameters
        self.default_position_size = 1.0  # Default position size
        self.max_daily_trades = 10
        self.daily_trade_count = 0
        self.max_risk_per_trade = 0.02  # 2% risk per trade
        
        # Enhanced instruments with IG epics
        self.enhanced_instruments = {
            'EUR/USD': {
                'epic': 'CS.D.EURUSD.MINI.IP',
                'keywords': ['ecb', 'fed', 'euro', 'usd', 'inflation'],
                'base_confidence': 70,
                'news_multiplier': 1.5,
                'oanda_symbol': 'EUR_USD'
            },
            'GBP/USD': {
                'epic': 'CS.D.GBPUSD.MINI.IP',
                'keywords': ['boe', 'brexit', 'pound', 'sterling'],
                'base_confidence': 70,
                'news_multiplier': 1.4,
                'oanda_symbol': 'GBP_USD'
            },
            'USD/JPY': {
                'epic': 'CS.D.USDJPY.MINI.IP',
                'keywords': ['boj', 'yen', 'japan'],
                'base_confidence': 70,
                'news_multiplier': 1.3,
                'oanda_symbol': 'USD_JPY'
            },
            'Gold': {
                'epic': 'CS.D.CFEGOLD.CFE.IP',
                'keywords': ['gold', 'precious', 'xau', 'inflation'],
                'base_confidence': 75,
                'news_multiplier': 2.0,
                'oanda_symbol': 'XAU_USD'
            },
            'Oil': {
                'epic': 'CC.D.CL.USS.IP',
                'keywords': ['oil', 'crude', 'opec', 'energy'],
                'base_confidence': 75,
                'news_multiplier': 2.2,
                'oanda_symbol': 'WTICO_USD'
            },
            'NASDAQ': {
                'epic': 'IX.D.NASDAQ.IFE.IP',
                'keywords': ['nasdaq', 'tech', 'apple', 'tesla'],
                'base_confidence': 75,
                'news_multiplier': 1.8,
                'oanda_symbol': 'NAS100_USD'
            }
        }
        
        # Initialize technical engine
        self.technical_engine = TechnicalAnalysisEngine()
        
        # News sources
        self.news_sources = [
            ('CNBC', 'https://www.cnbc.com/id/100003114/device/rss/rss.html'),
            ('MarketWatch', 'https://feeds.marketwatch.com/marketwatch/realtimeheadlines/')
        ]
        
    def authenticate(self) -> bool:
        """Authenticate with IG Demo API"""
        try:
            self.session.headers.update({
                'X-IG-API-KEY': self.API_KEY,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Version': '2'
            })
            
            auth_data = {'identifier': self.USERNAME, 'password': self.PASSWORD}
            response = self.session.post(f'{self.BASE_URL}/session', json=auth_data, timeout=10)
            
            if response.status_code == 200:
                self.session.headers.update({
                    'CST': response.headers.get('CST'),
                    'X-SECURITY-TOKEN': response.headers.get('X-SECURITY-TOKEN')
                })
                self.authenticated = True
                print(f"✅ Authenticated with IG Demo API")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return False
    
    def get_account_info(self) -> Optional[Dict]:
        """Get account information"""
        if not self.authenticated:
            return None
            
        try:
            response = self.session.get(f'{self.BASE_URL}/accounts', timeout=10)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"❌ Error getting account info: {e}")
        return None
    
    def execute_trade(self, instrument: str, direction: str, confidence: float, reason: str) -> Optional[str]:
        """Execute a trade on IG Demo API"""
        if not self.authenticated:
            print(f"❌ Not authenticated - cannot execute trade for {instrument}")
            return None
            
        if self.daily_trade_count >= self.max_daily_trades:
            print(f"❌ Daily trade limit reached ({self.max_daily_trades})")
            return None
            
        if instrument not in self.enhanced_instruments:
            print(f"❌ Unknown instrument: {instrument}")
            return None
            
        config = self.enhanced_instruments[instrument]
        epic = config['epic']
        
        try:
            # Calculate position size based on account balance and risk
            account_info = self.get_account_info()
            if account_info and 'accounts' in account_info:
                available_balance = account_info['accounts'][0].get('balance', {}).get('available', 1000)
                position_size = min(self.default_position_size, available_balance * self.max_risk_per_trade / 100)
            else:
                position_size = self.default_position_size
            
            # Prepare trade data
            trade_data = {
                'epic': epic,
                'direction': direction,
                'size': position_size,
                'orderType': 'MARKET',
                'currencyCode': 'USD',
                'guaranteedStop': False
            }
            
            print(f"🔥 EXECUTING TRADE: {instrument} {direction} {position_size} units")
            print(f"   Epic: {epic}")
            print(f"   Confidence: {confidence:.1f}%")
            print(f"   Reason: {reason}")
            
            response = self.session.post(f'{self.BASE_URL}/positions/otc', json=trade_data, timeout=15)
            
            if response.status_code == 200:
                result = response.json()
                deal_reference = result.get('dealReference')
                
                self.daily_trade_count += 1
                print(f"✅ TRADE EXECUTED SUCCESSFULLY!")
                print(f"   Deal Reference: {deal_reference}")
                print(f"   Daily trades: {self.daily_trade_count}/{self.max_daily_trades}")
                
                return deal_reference
            else:
                print(f"❌ TRADE FAILED: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Trade execution error: {e}")
            return None
    
    def fetch_live_news(self):
        """Fetch live news for analysis"""
        all_news = []
        
        for source_name, url in self.news_sources:
            try:
                print(f"📰 Fetching from {source_name}...")
                feed = feedparser.parse(url)
                for entry in feed.entries[:3]:
                    published = getattr(entry, 'published_parsed', None)
                    if published:
                        pub_date = datetime(*published[:6])
                        all_news.append({
                            'title': entry.title,
                            'summary': getattr(entry, 'summary', '')[:200],
                            'source': source_name,
                            'published': pub_date
                        })
            except Exception as e:
                print(f"⚠️ {source_name} failed: {e}")
        
        print(f"📊 Total news articles: {len(all_news)}")
        return all_news
    
    def analyze_news_sentiment(self, news_item, instrument_config):
        """Analyze news sentiment for instrument relevance"""
        text = f"{news_item['title']} {news_item['summary']}".lower()
        
        # Check relevance
        relevance_score = 0
        for keyword in instrument_config['keywords']:
            if keyword.lower() in text:
                relevance_score += 2
        
        if relevance_score > 0:
            # Sentiment analysis
            blob = TextBlob(text)
            sentiment = blob.sentiment.polarity
            
            return {
                'relevant': True,
                'relevance_score': relevance_score,
                'sentiment': sentiment
            }
        
        return {'relevant': False}
    
    def calculate_combined_confidence(self, instrument: str, news_data) -> Tuple[float, str, float]:
        """Calculate combined confidence from news and technical analysis"""
        config = self.enhanced_instruments[instrument]
        
        # News analysis
        news_confidence = config['base_confidence']
        news_boost = 0
        total_sentiment = 0
        relevant_news_count = 0
        
        for news_item in news_data:
            analysis = self.analyze_news_sentiment(news_item, config)
            if analysis['relevant']:
                news_boost += analysis['relevance_score'] * config['news_multiplier']
                total_sentiment += analysis['sentiment']
                relevant_news_count += 1
        
        if relevant_news_count > 0:
            news_confidence += min(25, news_boost)
            avg_sentiment = total_sentiment / relevant_news_count
        else:
            avg_sentiment = 0
        
        # Technical analysis
        tech_analysis = self.technical_engine.analyze_scalping_signals(instrument)
        if tech_analysis['status'] == 'SUCCESS':
            technical_confidence = tech_analysis['technical_confidence']
            technical_signal = tech_analysis['overall_signal']
        else:
            technical_confidence = 50
            technical_signal = 'NEUTRAL'
        
        # Combined confidence (5% news, 95% technical for scalping)
        combined_confidence = (news_confidence * 0.05) + (technical_confidence * 0.95)
        
        # Determine direction
        tech_score = 0
        if technical_signal == 'STRONG_BUY':
            tech_score = 2
        elif technical_signal == 'BUY':
            tech_score = 1
        elif technical_signal == 'STRONG_SELL':
            tech_score = -2
        elif technical_signal == 'SELL':
            tech_score = -1
        
        combined_score = tech_score + (avg_sentiment * 3)
        
        if combined_score >= 1.5:
            direction = 'BUY'
        elif combined_score <= -1.5:
            direction = 'SELL'
        else:
            direction = 'HOLD'
        
        return combined_confidence, direction, combined_score
    
    def run_live_trading_cycle(self):
        """Run one complete trading cycle with real execution"""
        print(f"🚀 Starting live trading cycle at {datetime.now().strftime('%H:%M:%S')}")
        print("=" * 80)
        
        if not self.authenticated:
            print("🔐 Authenticating with IG Demo API...")
            if not self.authenticate():
                print("❌ Authentication failed - aborting cycle")
                return
        
        # Fetch news
        news_data = self.fetch_live_news()
        
        # Analyze each instrument
        for instrument, config in self.enhanced_instruments.items():
            print(f"\n🔍 Analyzing {instrument}...")
            
            # Get current price
            current_price = self.technical_engine.get_current_price_oanda(instrument)
            if not current_price:
                print(f"❌ {instrument}: No price data - skipping")
                continue
                
            print(f"💰 {instrument}: Current price {current_price:.5f}")
            
            # Calculate combined confidence
            combined_confidence, direction, combined_score = self.calculate_combined_confidence(instrument, news_data)
            
            print(f"🎯 {instrument}: Combined confidence = {combined_confidence:.1f}%")
            print(f"📊 {instrument}: Direction = {direction} (score: {combined_score:.1f})")
            
            # Execute trade if confidence is high enough
            if combined_confidence >= 75 and direction != 'HOLD':
                reason = f"Combined analysis: {combined_confidence:.1f}% confidence, {direction} signal"
                deal_ref = self.execute_trade(instrument, direction, combined_confidence, reason)
                
                if deal_ref:
                    print(f"🎉 {instrument}: TRADE EXECUTED - Deal {deal_ref}")
                else:
                    print(f"💥 {instrument}: TRADE EXECUTION FAILED")
            else:
                if combined_confidence < 75:
                    print(f"❌ {instrument}: NO TRADE - confidence too low ({combined_confidence:.1f}% < 75%)")
                else:
                    print(f"❌ {instrument}: NO TRADE - neutral signal ({direction})")
        
        print("\n" + "=" * 80)
        print(f"🔄 Trading cycle complete - {self.daily_trade_count}/{self.max_daily_trades} daily trades used")

def main():
    """Run live trading executor"""
    executor = LiveTradingExecutor()
    
    print("🔥 LIVE TRADING EXECUTOR - IG DEMO API")
    print("🎯 Executing real trades when signals reach 75%+ confidence")
    print("=" * 80)
    
    try:
        while True:
            executor.run_live_trading_cycle()
            print(f"\n⏰ Waiting 60 seconds before next cycle...")
            time.sleep(60)
            
    except KeyboardInterrupt:
        print("\n🛑 Trading executor stopped by user")
    except Exception as e:
        print(f"\n💥 Trading executor error: {e}")

if __name__ == "__main__":
    main()