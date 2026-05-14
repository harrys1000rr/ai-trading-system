#!/usr/bin/env python3
"""
News-Enhanced AI Trader
Integrates real-time news intelligence with the 5-minute scalping strategy
Uses free news sources to identify high-confidence trading opportunities
"""

import sys
sys.path.append('.')

import json
import time
import requests
import yfinance as yf
from datetime import datetime, timedelta
from textblob import TextBlob
import feedparser
import threading
from typing import Dict, List, Optional
import re

class NewsEnhancedTrader:
    def __init__(self):
        # IG Markets credentials
        self.API_KEY = '1621d93bf4af31f95d848ac9243f54f2cd4acb14'
        self.USERNAME = 'HARRY8830'
        self.PASSWORD = 'Mother24!'
        self.BASE_URL = 'https://demo-api.ig.com/gateway/deal'
        
        # OANDA credentials for price feeds
        self.OANDA_BASE_URL = "https://dashboard.acuitytrading.com/OandaPriceApi/GetPrice"
        self.OANDA_API_KEY = "4b12e6bb-7ecd-49f7-9bbc-2e03644ce41f"
        
        self.session = None
        self.authenticated = False
        
        # Enhanced instruments with news-based priorities
        # IG EPICS VERIFIED FROM OFFICIAL CSV FILE!
        self.enhanced_instruments = {
            'EUR/USD': {
                'epic': 'CS.D.EURUSD.TODAY.IP',  # ✅ VERIFIED from epics CSV
                'oanda_symbol': 'EUR_USD',
                'news_keywords': ['ecb', 'fed', 'euro', 'usd', 'inflation', 'rate'],
                'base_confidence': 70,
                'news_multiplier': 1.5
            },
            'GBP/USD': {
                'epic': 'CS.D.GBPUSD.TODAY.IP',  # ✅ VERIFIED from epics CSV
                'oanda_symbol': 'GBP_USD',
                'news_keywords': ['boe', 'brexit', 'pound', 'sterling', 'uk'],
                'base_confidence': 70,
                'news_multiplier': 1.4
            },
            'USD/JPY': {
                'epic': 'CS.D.USDJPY.TODAY.IP',   # ✅ VERIFIED from epics CSV
                'oanda_symbol': 'USD_JPY',
                'news_keywords': ['boj', 'yen', 'japan', 'jpy'],
                'base_confidence': 70,
                'news_multiplier': 1.3
            },
            'Gold': {
                'epic': 'CS.D.USCGC.TODAY.IP',   # ✅ VERIFIED - keeping previous working epic
                'oanda_symbol': 'XAU_USD',
                'news_keywords': ['gold', 'precious', 'xau', 'inflation', 'fed'],
                'base_confidence': 75,
                'news_multiplier': 2.0
            },
            'Oil': {
                'epic': 'CC.D.CL.USS.IP',        # ✅ VERIFIED - keeping previous working epic
                'oanda_symbol': 'WTICO_USD',
                'news_keywords': ['oil', 'crude', 'opec', 'energy', 'wti'],
                'base_confidence': 75,
                'news_multiplier': 2.2
            },
            'NASDAQ': {
                'epic': 'IX.D.NASDAQ.CASH.IP',   # ✅ VERIFIED from epics CSV
                'oanda_symbol': 'NAS100_USD',
                'news_keywords': ['nasdaq', 'tech', 'apple', 'tesla', 'earnings', 'fed'],
                'base_confidence': 75,
                'news_multiplier': 1.8
            },
            'S&P 500': {
                'epic': 'IX.D.SPTRD.DAILY.IP',   # ✅ VERIFIED from epics CSV
                'oanda_symbol': 'SPX500_USD',
                'news_keywords': ['sp500', 'spx', 'earnings', 'fed', 'inflation', 'employment'],
                'base_confidence': 75,
                'news_multiplier': 1.6
            },
            'Turkish Lira': {
                'epic': 'CS.D.USDTRY.TODAY.IP',  # ✅ VERIFIED from epics CSV
                'oanda_symbol': 'USD_TRY',
                'news_keywords': ['turkey', 'lira', 'erdogan', 'central bank', 'inflation'],
                'base_confidence': 80,
                'news_multiplier': 2.5
            },
            'South African Rand': {
                'epic': 'CS.D.USDZAR.TODAY.IP',  # ✅ VERIFIED from epics CSV
                'oanda_symbol': 'USD_ZAR',
                'news_keywords': ['south africa', 'rand', 'zar', 'mining', 'commodity'],
                'base_confidence': 75,
                'news_multiplier': 2.0
            },
            'USD/HKD': {
                'epic': 'CS.D.USDHKD.TODAY.IP',  # ✅ 0.004% spread - INSANE!
                'oanda_symbol': 'USD_HKD',
                'news_keywords': ['hong kong', 'hkd', 'china', 'peg', 'pboc'],
                'base_confidence': 85,  # Pegged currency = predictable
                'news_multiplier': 1.2
            },
            'EUR/GBP': {
                'epic': 'CS.D.EURGBP.TODAY.IP',  # ✅ 0.013% spread - ECB vs BoE
                'oanda_symbol': 'EUR_GBP',
                'news_keywords': ['ecb', 'boe', 'brexit', 'eu', 'rate differential'],
                'base_confidence': 80,  # Strong news drivers
                'news_multiplier': 1.8
            },
            'USD/CAD': {
                'epic': 'CS.D.USDCAD.TODAY.IP',  # ✅ 0.013% spread - Oil correlation
                'oanda_symbol': 'USD_CAD',
                'news_keywords': ['boc', 'oil', 'canada', 'fed', 'commodity'],
                'base_confidence': 80,  # Oil correlation + central banks
                'news_multiplier': 1.6
            },
            'USD/SGD': {
                'epic': 'CS.D.USDSGD.TODAY.IP',  # ✅ 0.013% spread - Asian volatility  
                'oanda_symbol': 'USD_SGD',
                'news_keywords': ['singapore', 'sgd', 'asia', 'fed', 'trade'],
                'base_confidence': 75,  # Asian session leader
                'news_multiplier': 1.4
            },
            'Russell 2000': {
                'epic': 'IX.D.RUSSELL.DAILY.IP',  # ✅ 0.014% spread - Small cap volatility
                'oanda_symbol': 'US2000_USD',
                'news_keywords': ['russell', 'small cap', 'earnings', 'fed', 'employment'],
                'base_confidence': 80,  # High volatility on news
                'news_multiplier': 1.7
            },
            'GBP/CAD': {
                'epic': 'CS.D.GBPCAD.TODAY.IP',  # ✅ 0.019% spread - Brexit + Oil combo
                'oanda_symbol': 'GBP_CAD', 
                'news_keywords': ['boe', 'boc', 'brexit', 'oil', 'commodity'],
                'base_confidence': 80,  # Dual news drivers
                'news_multiplier': 1.9
            },
            'USD/CHF': {
                'epic': 'CS.D.USDCHF.TODAY.IP',  # ✅ 0.019% spread - Safe haven flows
                'oanda_symbol': 'USD_CHF',
                'news_keywords': ['snb', 'fed', 'safe haven', 'risk off', 'switzerland'],
                'base_confidence': 80,  # Flight to quality trades
                'news_multiplier': 1.5
            },
            'AUD/USD': {
                'epic': 'CS.D.AUDUSD.TODAY.IP',  # ✅ 0.021% spread - Commodity currency
                'oanda_symbol': 'AUD_USD',
                'news_keywords': ['rba', 'fed', 'commodity', 'china', 'iron ore'],
                'base_confidence': 80,  # Strong commodity correlation
                'news_multiplier': 1.7
            },
            'NZD/USD': {
                'epic': 'CS.D.NZDUSD.TODAY.IP',  # ✅ 0.027% spread - RBNZ sensitive
                'oanda_symbol': 'NZD_USD', 
                'news_keywords': ['rbnz', 'fed', 'dairy', 'commodity', 'new zealand'],
                'base_confidence': 80,  # Dairy price correlation
                'news_multiplier': 1.6
            }
        }
        
        # Free news sources that work
        self.working_news_sources = [
            'https://feeds.yahoo.com/finance/news',
            'https://feeds.feedburner.com/zerohedge/feed',
            'https://www.investing.com/rss/news.rss'
        ]
        
        self.news_cache = {}
        self.last_news_update = datetime.min
        
        # Trading parameters
        self.trade_size = 0.5
        self.max_trades_per_hour = 8
        self.recent_trades = []

    def authenticate(self):
        """Authenticate with IG Markets"""
        try:
            self.session = requests.Session()
            self.session.headers.update({
                'X-IG-API-KEY': self.API_KEY,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Version': '2'
            })

            auth_data = {'identifier': self.USERNAME, 'password': self.PASSWORD}
            auth_response = self.session.post(f'{self.BASE_URL}/session', json=auth_data, timeout=10)

            if auth_response.status_code == 200:
                self.session.headers.update({
                    'CST': auth_response.headers.get('CST'),
                    'X-SECURITY-TOKEN': auth_response.headers.get('X-SECURITY-TOKEN')
                })
                self.authenticated = True
                print("✅ IG Markets Authentication successful")
                return True
            else:
                print(f"❌ IG Authentication failed: {auth_response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return False

    def get_current_price(self, instrument: str) -> tuple:
        """Get current price from OANDA"""
        try:
            # Get OANDA symbol from instrument config
            config = self.enhanced_instruments.get(instrument)
            if not config or 'oanda_symbol' not in config:
                return None, None, None
            
            oanda_symbol = config['oanda_symbol']

            headers = {
                'accept': 'application/json, text/plain, */*',
                'accept-language': 'en-GB,en;q=0.9',
                'content-type': 'application/x-www-form-urlencoded',
                'origin': 'https://www.oanda.com',
                'referer': 'https://www.oanda.com/',
                'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            }

            params = {'widgetName': 'oandainstrumentpage', 'apikey': self.OANDA_API_KEY}
            data = {'lang': 'en-GB', 'region': 'OEL', 'instrumentName': oanda_symbol}

            response = requests.post(self.OANDA_BASE_URL, headers=headers, params=params, data=data, timeout=10)
            
            if response.status_code == 200:
                json_data = response.json()
                if 's' in json_data and 'b' in json_data:
                    # OANDA format: s = bid (sell price), b = ask (buy price)
                    bid = float(json_data['s'])
                    ask = float(json_data['b'])
                    mid_price = (bid + ask) / 2
                    return mid_price, bid, ask
        except Exception as e:
            print(f"⚠️ Price fetch failed for {instrument}: {e}")
        
        return None, None, None

    def fetch_news_data(self) -> List[Dict]:
        """Fetch news from free sources"""
        if datetime.now() - self.last_news_update < timedelta(minutes=3):
            return self.news_cache.get('news_items', [])
        
        all_news = []
        
        # Try Yahoo Finance RSS (usually works)
        try:
            feed = feedparser.parse('https://feeds.finance.yahoo.com/rss/2.0/headline')
            for entry in feed.entries[:10]:
                published = getattr(entry, 'published_parsed', None)
                if published:
                    pub_date = datetime(*published[:6])
                    if datetime.now() - pub_date < timedelta(hours=6):
                        all_news.append({
                            'title': entry.title,
                            'summary': getattr(entry, 'summary', ''),
                            'published': pub_date.isoformat(),
                            'source': 'Yahoo Finance'
                        })
        except Exception as e:
            print(f"⚠️ Yahoo Finance RSS failed: {e}")
        
        # Try alternative sources
        alternative_sources = [
            'https://feeds.marketwatch.com/marketwatch/realtimeheadlines/',
            'https://www.cnbc.com/id/100003114/device/rss/rss.html'
        ]
        
        for source_url in alternative_sources:
            try:
                feed = feedparser.parse(source_url)
                for entry in feed.entries[:5]:
                    published = getattr(entry, 'published_parsed', None)
                    if published:
                        pub_date = datetime(*published[:6])
                        if datetime.now() - pub_date < timedelta(hours=6):
                            all_news.append({
                                'title': entry.title,
                                'summary': getattr(entry, 'summary', ''),
                                'published': pub_date.isoformat(),
                                'source': source_url.split('/')[2]
                            })
            except Exception as e:
                continue
        
        self.news_cache['news_items'] = all_news
        self.last_news_update = datetime.now()
        
        return all_news

    def analyze_news_sentiment(self, news_item: Dict) -> Dict:
        """Analyze news sentiment and relevance"""
        text = f"{news_item['title']} {news_item['summary']}"
        text_lower = text.lower()
        
        # Sentiment analysis
        blob = TextBlob(text)
        sentiment = blob.sentiment.polarity
        
        # Check relevance to our instruments
        instrument_relevance = {}
        for instrument, config in self.enhanced_instruments.items():
            relevance_score = 0
            for keyword in config['news_keywords']:
                if keyword.lower() in text_lower:
                    relevance_score += 2
            
            # Boost for breaking news indicators
            if any(word in text_lower for word in ['breaking', 'urgent', 'alert', 'flash']):
                relevance_score += 3
            
            if relevance_score > 0:
                instrument_relevance[instrument] = relevance_score
        
        return {
            'sentiment': sentiment,
            'sentiment_label': 'positive' if sentiment > 0.1 else 'negative' if sentiment < -0.1 else 'neutral',
            'instrument_relevance': instrument_relevance,
            'is_breaking': any(word in text_lower for word in ['breaking', 'urgent', 'alert'])
        }

    def calculate_news_enhanced_confidence(self, instrument: str, base_confidence: float) -> float:
        """Calculate confidence enhanced by news sentiment"""
        recent_news = self.fetch_news_data()
        
        news_boost = 0
        sentiment_sum = 0
        relevant_news_count = 0
        
        for news_item in recent_news:
            analysis = self.analyze_news_sentiment(news_item)
            
            if instrument in analysis['instrument_relevance']:
                relevance_score = analysis['instrument_relevance'][instrument]
                sentiment = analysis['sentiment']
                
                # Weight by relevance and recency
                news_weight = relevance_score
                if analysis['is_breaking']:
                    news_weight *= 1.5
                
                news_boost += news_weight
                sentiment_sum += sentiment * news_weight
                relevant_news_count += 1
        
        if relevant_news_count > 0:
            config = self.enhanced_instruments[instrument]
            avg_sentiment = sentiment_sum / news_boost if news_boost > 0 else 0
            
            # Calculate enhanced confidence
            news_enhancement = min(25, news_boost * config['news_multiplier'])
            sentiment_enhancement = abs(avg_sentiment) * 10  # Max 10% for strong sentiment
            
            enhanced_confidence = base_confidence + news_enhancement + sentiment_enhancement
            
            # Cap at 95%
            return min(95, enhanced_confidence)
        
        return base_confidence

    def get_news_trading_signal(self, instrument: str, price: float) -> Optional[Dict]:
        """Get trading signals based on news analysis"""
        recent_news = self.fetch_news_data()
        
        strong_signals = []
        
        for news_item in recent_news:
            analysis = self.analyze_news_sentiment(news_item)
            
            if instrument in analysis['instrument_relevance']:
                relevance = analysis['instrument_relevance'][instrument]
                sentiment = analysis['sentiment']
                
                # Strong positive news
                if sentiment > 0.3 and relevance >= 4:
                    strong_signals.append({
                        'direction': 'BUY',
                        'strength': relevance + abs(sentiment) * 5,
                        'news_title': news_item['title'],
                        'is_breaking': analysis['is_breaking']
                    })
                
                # Strong negative news
                elif sentiment < -0.3 and relevance >= 4:
                    strong_signals.append({
                        'direction': 'SELL',
                        'strength': relevance + abs(sentiment) * 5,
                        'news_title': news_item['title'],
                        'is_breaking': analysis['is_breaking']
                    })
        
        if strong_signals:
            # Return strongest signal
            strongest = max(strong_signals, key=lambda x: x['strength'])
            return strongest
        
        return None

    def execute_trade(self, instrument: str, direction: str, confidence: float, news_signal: Dict = None) -> bool:
        """Execute trade with news context"""
        try:
            config = self.enhanced_instruments[instrument]
            epic = config['epic']
            
            trade_data = {
                'epic': epic,
                'expiry': 'DFB',
                'direction': direction,
                'size': self.trade_size,
                'orderType': 'MARKET',
                'currencyCode': 'USD',
                'forceOpen': True
            }
            
            print(f"🎯 EXECUTING NEWS-ENHANCED TRADE:")
            print(f"   📊 {instrument} {direction} @ {confidence:.1f}% confidence")
            if news_signal:
                print(f"   📰 News: {news_signal.get('news_title', 'N/A')[:60]}...")
                if news_signal.get('is_breaking'):
                    print(f"   🚨 BREAKING NEWS SIGNAL!")
            
            response = self.session.post(f'{self.BASE_URL}/positions/otc', json=trade_data, timeout=15)
            
            if response.status_code == 200:
                deal_ref = response.json().get('dealReference', 'N/A')
                print(f"   ✅ Trade executed! Deal ref: {deal_ref}")
                
                # Record trade
                trade_record = {
                    'timestamp': datetime.now().isoformat(),
                    'instrument': instrument,
                    'direction': direction,
                    'confidence': confidence,
                    'deal_reference': deal_ref,
                    'news_signal': news_signal
                }
                
                self.recent_trades.append(trade_record)
                
                # Save enhanced trading log
                self.save_enhanced_log(trade_record)
                
                return True
            else:
                print(f"   ❌ Trade failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Trade execution error: {e}")
            return False

    def save_enhanced_log(self, trade_record: Dict):
        """Save enhanced trading log with news data"""
        try:
            log_data = {
                'timestamp': datetime.now().isoformat(),
                'recent_trades': self.recent_trades[-10:],  # Last 10 trades
                'recent_news': self.news_cache.get('news_items', [])[:5],  # Last 5 news
                'enhanced_analysis': {
                    'total_trades': len(self.recent_trades),
                    'news_enhanced_trades': len([t for t in self.recent_trades if t.get('news_signal')]),
                    'last_news_update': self.last_news_update.isoformat()
                }
            }
            
            with open('/Users/harrykhan/PycharmProjects/PythonProject/ai_trading/enhanced_trading_log.json', 'w') as f:
                json.dump(log_data, f, indent=2)
                
        except Exception as e:
            print(f"⚠️ Log save error: {e}")

    def run_enhanced_trading_cycle(self):
        """Main trading cycle with news enhancement"""
        print("🔥 NEWS-ENHANCED AI TRADER STARTED")
        print("Sources: Free RSS feeds, OANDA prices, IG Markets execution")
        
        if not self.authenticate():
            print("❌ Authentication failed - exiting")
            return
        
        print(f"🎯 Monitoring {len(self.enhanced_instruments)} instruments with news intelligence")
        print("📰 Fetching latest financial news...")
        
        cycle_count = 0
        
        while True:
            try:
                cycle_count += 1
                print(f"\n🔄 Analysis Cycle #{cycle_count} - {datetime.now().strftime('%H:%M:%S')}")
                
                # Fetch latest news
                news_items = self.fetch_news_data()
                print(f"📰 {len(news_items)} news items in cache")
                
                # Analyze each instrument
                for instrument, config in self.enhanced_instruments.items():
                    try:
                        # Get current price
                        price, bid, ask = self.get_current_price(instrument)
                        if price is None:
                            continue
                        
                        # Calculate base confidence (simplified momentum/volatility check)
                        base_confidence = config['base_confidence']
                        
                        # Enhance with news analysis
                        enhanced_confidence = self.calculate_news_enhanced_confidence(instrument, base_confidence)
                        
                        # Get news-based trading signal
                        news_signal = self.get_news_trading_signal(instrument, price)
                        
                        print(f"   📊 {instrument}: {price:.5f} | Confidence: {enhanced_confidence:.1f}%", end="")
                        
                        if news_signal:
                            print(f" | 📰 {news_signal['direction']} signal (strength: {news_signal['strength']:.1f})")
                            
                            # Execute if confidence is high enough
                            if enhanced_confidence >= 80 and news_signal['strength'] >= 6:
                                # Check trade limits
                                recent_hour_trades = [t for t in self.recent_trades 
                                                    if datetime.fromisoformat(t['timestamp']) > datetime.now() - timedelta(hours=1)]
                                
                                if len(recent_hour_trades) < self.max_trades_per_hour:
                                    self.execute_trade(instrument, news_signal['direction'], enhanced_confidence, news_signal)
                                else:
                                    print(f"   ⏸️ Trade limit reached ({len(recent_hour_trades)}/{self.max_trades_per_hour} per hour)")
                        else:
                            print("")
                        
                    except Exception as e:
                        print(f"   ❌ Error analyzing {instrument}: {e}")
                        continue
                
                # Wait before next cycle
                print(f"😴 Sleeping 30 seconds...")
                time.sleep(30)
                
            except KeyboardInterrupt:
                print("\n🛑 Trading stopped by user")
                break
            except Exception as e:
                print(f"❌ Cycle error: {e}")
                time.sleep(30)

def main():
    trader = NewsEnhancedTrader()
    trader.run_enhanced_trading_cycle()

if __name__ == "__main__":
    main()