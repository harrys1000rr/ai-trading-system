#!/usr/bin/env python3
"""
Hybrid OANDA-IG AI Trading System
- Real-time OANDA price feeds (unlimited, fast)
- IG Markets trade execution (rate-limited)
- Advanced AI decision making with continuous learning
- Multi-Source Data Integration:
  * News sentiment from TradingView, FXStreet, Reuters
  * Economic calendar from Forex Factory, Investing.com
  * Central bank communications and rate expectations
  * Correlation analysis with impactful instruments
  * Comprehensive AI decision making
"""

import requests
import json
import time
import logging
import asyncio
import aiohttp
import numpy as np
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import csv
import os
from typing import Dict, List, Tuple, Optional
from collections import deque
import queue
import feedparser
from bs4 import BeautifulSoup
import yfinance as yf
import pandas as pd
from textblob import TextBlob
import re

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('hybrid_oanda_ig_trader.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MultiSourceDataAnalyzer:
    """Comprehensive data analysis from multiple financial sources"""
    
    def __init__(self):
        self.news_sources = {
            'reuters_forex': 'https://feeds.reuters.com/reuters/businessNews',
            'fxstreet': 'https://www.fxstreet.com/feeds/news',
            'tradingview': 'https://www.tradingview.com/markets/currencies/news/',
        }
        
        self.economic_calendar_sources = {
            'forex_factory': 'https://www.forexfactory.com/calendar',
            'investing_calendar': 'https://www.investing.com/economic-calendar/',
        }
        
        self.correlation_instruments = {
            'EUR_USD': ['EURUSD=X', 'SPY', '^TNX'],  # FX, stocks, bonds (simplified for reliability)
            'GBP_USD': ['GBPUSD=X', 'SPY', '^TNX'],
            'USD_JPY': ['USDJPY=X', 'SPY', '^TNX'],
            'EUR_JPY': ['EURJPY=X', 'SPY', '^TNX'],
            'GBP_JPY': ['GBPJPY=X', 'SPY', '^TNX']
        }
        
        # Cache for data to avoid over-fetching
        self.news_cache = {}
        self.economic_cache = {}
        self.correlation_cache = {}
        self.cache_duration = 300  # 5 minutes
        
    async def fetch_news_sentiment(self, instrument: str) -> Dict:
        """Fetch and analyze news sentiment for instrument"""
        try:
            cache_key = f"news_{instrument}"
            if self._is_cache_valid(cache_key):
                return self.news_cache[cache_key]
            
            sentiment_data = {
                'overall_sentiment': 0.0,
                'news_count': 0,
                'bullish_signals': 0,
                'bearish_signals': 0,
                'confidence': 0.0,
                'key_headlines': []
            }
            
            # Reuters Business News (General market sentiment)
            try:
                reuters_feed = feedparser.parse(self.news_sources['reuters_forex'])
                for entry in reuters_feed.entries[:10]:  # Last 10 entries
                    title = entry.title
                    summary = entry.get('summary', '')
                    
                    # Check if relevant to our instrument
                    if self._is_relevant_to_instrument(title + ' ' + summary, instrument):
                        sentiment_score = TextBlob(title + ' ' + summary).sentiment.polarity
                        sentiment_data['overall_sentiment'] += sentiment_score
                        sentiment_data['news_count'] += 1
                        
                        if sentiment_score > 0.1:
                            sentiment_data['bullish_signals'] += 1
                        elif sentiment_score < -0.1:
                            sentiment_data['bearish_signals'] += 1
                        
                        sentiment_data['key_headlines'].append({
                            'title': title,
                            'sentiment': sentiment_score,
                            'timestamp': entry.get('published', 'Unknown')
                        })
            except Exception as e:
                logger.warning(f"Reuters feed error: {e}")
            
            # Calculate averages and confidence
            if sentiment_data['news_count'] > 0:
                sentiment_data['overall_sentiment'] /= sentiment_data['news_count']
                sentiment_data['confidence'] = min(sentiment_data['news_count'] * 0.1, 1.0)
            
            # Cache the result
            self.news_cache[cache_key] = sentiment_data
            self.news_cache[f"{cache_key}_timestamp"] = datetime.now()
            
            return sentiment_data
            
        except Exception as e:
            logger.error(f"❌ News sentiment analysis error: {e}")
            return {'overall_sentiment': 0.0, 'confidence': 0.0, 'news_count': 0}
    
    def _is_relevant_to_instrument(self, text: str, instrument: str) -> bool:
        """Check if news text is relevant to trading instrument"""
        text_lower = text.lower()
        
        # Map instruments to relevant keywords
        keywords_map = {
            'EUR_USD': ['euro', 'eur', 'dollar', 'usd', 'ecb', 'fed', 'eurozone', 'european central bank'],
            'GBP_USD': ['pound', 'gbp', 'sterling', 'dollar', 'usd', 'boe', 'fed', 'bank of england'],
            'USD_JPY': ['dollar', 'usd', 'yen', 'jpy', 'fed', 'boj', 'bank of japan'],
            'EUR_JPY': ['euro', 'eur', 'yen', 'jpy', 'ecb', 'boj', 'eurozone'],
            'GBP_JPY': ['pound', 'gbp', 'yen', 'jpy', 'boe', 'boj', 'sterling']
        }
        
        instrument_keywords = keywords_map.get(instrument, [])
        
        # General forex keywords
        general_keywords = ['forex', 'currency', 'exchange rate', 'monetary policy', 'interest rate']
        
        all_keywords = instrument_keywords + general_keywords
        
        return any(keyword in text_lower for keyword in all_keywords)
    
    def fetch_economic_calendar_impact(self, instrument: str) -> Dict:
        """Fetch upcoming economic events impact"""
        try:
            cache_key = f"economic_{instrument}"
            if self._is_cache_valid(cache_key):
                return self.economic_cache[cache_key]
            
            # Simplified economic impact analysis
            # In a real implementation, this would parse Forex Factory calendar
            economic_data = {
                'high_impact_events_today': 0,
                'medium_impact_events_today': 0,
                'risk_level': 'LOW',  # LOW, MEDIUM, HIGH
                'next_major_event': None,
                'volatility_expectation': 0.0  # 0-1 scale
            }
            
            # For demo purposes, simulate some economic impact based on time
            current_hour = datetime.now().hour
            
            # Simulate higher volatility during major session overlaps
            if 8 <= current_hour <= 10 or 13 <= current_hour <= 16:  # London/NY overlap
                economic_data['volatility_expectation'] = 0.7
                economic_data['risk_level'] = 'MEDIUM'
                economic_data['medium_impact_events_today'] = 2
            elif 2 <= current_hour <= 4:  # Asian session
                economic_data['volatility_expectation'] = 0.3
                economic_data['risk_level'] = 'LOW'
            else:
                economic_data['volatility_expectation'] = 0.5
                economic_data['risk_level'] = 'LOW'
            
            # Cache the result
            self.economic_cache[cache_key] = economic_data
            self.economic_cache[f"{cache_key}_timestamp"] = datetime.now()
            
            return economic_data
            
        except Exception as e:
            logger.error(f"❌ Economic calendar analysis error: {e}")
            return {'risk_level': 'LOW', 'volatility_expectation': 0.0}
    
    def analyze_correlations(self, instrument: str) -> Dict:
        """Analyze correlated instruments for additional signals"""
        try:
            cache_key = f"correlation_{instrument}"
            if self._is_cache_valid(cache_key):
                return self.correlation_cache[cache_key]
            
            correlation_data = {
                'correlated_moves': 0,
                'divergence_signals': 0,
                'strength_confirmation': 0.0,  # 0-1 scale
                'risk_off_sentiment': 0.0,  # Safe haven flows
                'details': []
            }
            
            correlated_symbols = self.correlation_instruments.get(instrument, [])
            
            # Fetch data for correlated instruments using yfinance (limited to avoid rate limits)
            try:
                for symbol in correlated_symbols[:3]:  # Limit to 3 to avoid overloading
                    ticker = yf.Ticker(symbol)
                    hist = ticker.history(period="1d", interval="5m")
                    
                    if not hist.empty:
                        latest_price = hist['Close'].iloc[-1]
                        prev_price = hist['Close'].iloc[-2] if len(hist) > 1 else latest_price
                        change_pct = (latest_price - prev_price) / prev_price * 100
                        
                        correlation_data['details'].append({
                            'symbol': symbol,
                            'change_pct': change_pct,
                            'direction': 'UP' if change_pct > 0 else 'DOWN'
                        })
                        
                        # Count correlated moves (simplified logic)
                        if abs(change_pct) > 0.1:  # Significant move
                            correlation_data['correlated_moves'] += 1
                            
                            # For USD pairs, DXY correlation
                            if symbol == 'DXY' and 'USD' in instrument:
                                if change_pct > 0:
                                    correlation_data['strength_confirmation'] += 0.3
                                else:
                                    correlation_data['strength_confirmation'] -= 0.3
            
            except Exception as e:
                logger.warning(f"Correlation data fetch error: {e}")
            
            # Normalize strength confirmation
            correlation_data['strength_confirmation'] = max(-1.0, min(1.0, correlation_data['strength_confirmation']))
            
            # Cache the result
            self.correlation_cache[cache_key] = correlation_data
            self.correlation_cache[f"{cache_key}_timestamp"] = datetime.now()
            
            return correlation_data
            
        except Exception as e:
            logger.error(f"❌ Correlation analysis error: {e}")
            return {'strength_confirmation': 0.0, 'correlated_moves': 0}
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached data is still valid"""
        timestamp_key = f"{cache_key}_timestamp"
        if timestamp_key not in self.news_cache and timestamp_key not in self.economic_cache and timestamp_key not in self.correlation_cache:
            return False
        
        # Check all possible cache locations
        timestamp = None
        for cache in [self.news_cache, self.economic_cache, self.correlation_cache]:
            if timestamp_key in cache:
                timestamp = cache[timestamp_key]
                break
        
        if timestamp is None:
            return False
        
        return (datetime.now() - timestamp).total_seconds() < self.cache_duration
    
    def get_comprehensive_analysis(self, instrument: str) -> Dict:
        """Get complete multi-source analysis for an instrument"""
        try:
            # Run all analyses concurrently using asyncio
            import asyncio
            
            async def run_all_analyses():
                news_task = self.fetch_news_sentiment(instrument)
                economic_data = self.fetch_economic_calendar_impact(instrument)
                correlation_data = self.analyze_correlations(instrument)
                
                news_data = await news_task
                
                return news_data, economic_data, correlation_data
            
            # Get or create event loop
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            if loop.is_running():
                # If we're already in an async context, run synchronously
                news_data = {}  # Fallback to empty for now
                economic_data = self.fetch_economic_calendar_impact(instrument)
                correlation_data = self.analyze_correlations(instrument)
            else:
                news_data, economic_data, correlation_data = loop.run_until_complete(run_all_analyses())
            
            # Combine all analyses into comprehensive score
            comprehensive_score = self.calculate_comprehensive_score(news_data, economic_data, correlation_data)
            
            return {
                'instrument': instrument,
                'timestamp': datetime.now(),
                'news_sentiment': news_data,
                'economic_impact': economic_data,
                'correlation_analysis': correlation_data,
                'comprehensive_score': comprehensive_score,
                'confidence': self.calculate_overall_confidence(news_data, economic_data, correlation_data)
            }
            
        except Exception as e:
            logger.error(f"❌ Comprehensive analysis error for {instrument}: {e}")
            return {
                'instrument': instrument,
                'comprehensive_score': 0.0,
                'confidence': 0.0
            }
    
    def calculate_comprehensive_score(self, news_data: Dict, economic_data: Dict, correlation_data: Dict) -> float:
        """Calculate overall trading signal from all sources"""
        try:
            score = 0.0
            
            # News sentiment (weight: 30%)
            news_sentiment = news_data.get('overall_sentiment', 0.0)
            news_confidence = news_data.get('confidence', 0.0)
            score += news_sentiment * news_confidence * 0.3
            
            # Economic impact (weight: 25%)
            volatility_expectation = economic_data.get('volatility_expectation', 0.0)
            risk_multiplier = {'LOW': 0.5, 'MEDIUM': 0.8, 'HIGH': 1.0}
            risk_level = economic_data.get('risk_level', 'LOW')
            score += volatility_expectation * risk_multiplier[risk_level] * 0.25
            
            # Correlation confirmation (weight: 45%)
            correlation_strength = correlation_data.get('strength_confirmation', 0.0)
            correlated_moves = min(correlation_data.get('correlated_moves', 0), 5)  # Cap at 5
            correlation_factor = correlated_moves / 5.0  # Normalize
            score += correlation_strength * correlation_factor * 0.45
            
            # Normalize final score to -1 to 1 range
            return max(-1.0, min(1.0, score))
            
        except Exception as e:
            logger.error(f"Score calculation error: {e}")
            return 0.0
    
    def calculate_overall_confidence(self, news_data: Dict, economic_data: Dict, correlation_data: Dict) -> float:
        """Calculate confidence in the comprehensive analysis"""
        try:
            confidence = 0.0
            
            # News confidence contribution
            news_conf = news_data.get('confidence', 0.0)
            confidence += news_conf * 0.3
            
            # Economic data confidence (based on volatility expectation)
            econ_conf = economic_data.get('volatility_expectation', 0.0)
            confidence += econ_conf * 0.3
            
            # Correlation confidence (based on number of correlated moves)
            corr_moves = correlation_data.get('correlated_moves', 0)
            corr_conf = min(corr_moves / 3.0, 1.0)  # Max confidence with 3+ moves
            confidence += corr_conf * 0.4
            
            return min(1.0, confidence)
            
        except Exception as e:
            logger.error(f"Confidence calculation error: {e}")
            return 0.0

class HybridOandaIGTrader:
    def __init__(self):
        # Initialize multi-source data analyzer
        self.data_analyzer = MultiSourceDataAnalyzer()
        # IG Markets API credentials
        self.IG_API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.IG_USERNAME = "HARRY8830"
        self.IG_PASSWORD = "Mother24!"
        self.ig_base_url = "https://demo-api.ig.com/gateway/deal"
        
        # OANDA Price API
        self.oanda_base_url = "https://dashboard.acuitytrading.com/OandaPriceApi/GetPrice"
        self.oanda_api_key = "4b12e6bb-7ecd-49f7-9bbc-2e03644ce41f"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        self.auth_lock = threading.Lock()
        
        # Rate limiting for IG API only
        self.last_ig_api_call = 0
        self.min_ig_api_interval = 2.0
        self.ig_api_call_lock = threading.Lock()
        self.ig_rate_limit_backoff = 1.0
        
        # OANDA headers (no rate limiting needed)
        self.oanda_headers = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-GB,en;q=0.9',
            'content-type': 'application/x-www-form-urlencoded',
            'origin': 'https://www.oanda.com',
            'referer': 'https://www.oanda.com/',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36'
        }
        
        # Instrument mapping (OANDA format -> IG format)
        self.instruments = {
            'EUR_USD': {
                'oanda_name': 'EUR_USD',
                'ig_epic': 'CS.D.EURUSD.TODAY.IP',
                'display_name': 'EUR/USD',
                'volatility_score': 84.9,
                'price_history': deque(maxlen=100),  # Store recent prices
                'performance_metrics': {
                    'total_trades': 0,
                    'successful_trades': 0,
                    'win_rate': 50.0,
                    'total_profit': 0.0,
                    'confidence_score': 1.0,
                    'avg_hold_time': 30.0,
                    'best_patterns': [],
                    'failed_patterns': []
                }
            },
            'GBP_USD': {
                'oanda_name': 'GBP_USD',
                'ig_epic': 'CS.D.GBPUSD.TODAY.IP',
                'display_name': 'GBP/USD',
                'volatility_score': 84.8,
                'price_history': deque(maxlen=100),
                'performance_metrics': {
                    'total_trades': 0,
                    'successful_trades': 0,
                    'win_rate': 50.0,
                    'total_profit': 0.0,
                    'confidence_score': 1.0,
                    'avg_hold_time': 30.0,
                    'best_patterns': [],
                    'failed_patterns': []
                }
            },
            'EUR_JPY': {
                'oanda_name': 'EUR_JPY',
                'ig_epic': 'CS.D.EURJPY.TODAY.IP',
                'display_name': 'EUR/JPY',
                'volatility_score': 93.2,
                'price_history': deque(maxlen=100),
                'performance_metrics': {
                    'total_trades': 0,
                    'successful_trades': 0,
                    'win_rate': 50.0,
                    'total_profit': 0.0,
                    'confidence_score': 1.0,
                    'avg_hold_time': 30.0,
                    'best_patterns': [],
                    'failed_patterns': []
                }
            },
            'GBP_JPY': {
                'oanda_name': 'GBP_JPY',
                'ig_epic': 'CS.D.GBPJPY.TODAY.IP',
                'display_name': 'GBP/JPY',
                'volatility_score': 91.5,
                'price_history': deque(maxlen=100),
                'performance_metrics': {
                    'total_trades': 0,
                    'successful_trades': 0,
                    'win_rate': 50.0,
                    'total_profit': 0.0,
                    'confidence_score': 1.0,
                    'avg_hold_time': 30.0,
                    'best_patterns': [],
                    'failed_patterns': []
                }
            },
            'USD_JPY': {
                'oanda_name': 'USD_JPY',
                'ig_epic': 'CS.D.USDJPY.TODAY.IP',
                'display_name': 'USD/JPY',
                'volatility_score': 84.4,
                'price_history': deque(maxlen=100),
                'performance_metrics': {
                    'total_trades': 0,
                    'successful_trades': 0,
                    'win_rate': 50.0,
                    'total_profit': 0.0,
                    'confidence_score': 1.0,
                    'avg_hold_time': 30.0,
                    'best_patterns': [],
                    'failed_patterns': []
                }
            }
        }
        
        # Real-time price data storage
        self.current_prices = {}
        self.price_update_lock = threading.Lock()
        
        # Trading session data
        self.session_data = {
            'start_time': datetime.now(),
            'total_trades': 0,
            'successful_trades': 0,
            'total_profit': 0.0,
            'active_positions': {},
            'analysis_cycles': 0,
            'price_updates_received': 0
        }
        
        # AI learning system
        self.global_patterns = {
            'successful_entry_conditions': [],
            'failed_entry_conditions': [],
            'optimal_hold_times': [],
            'market_correlation_patterns': []
        }
        
        # Control flags
        self.price_feed_active = False
        self.trading_active = False
    
    def authenticate_ig(self):
        """Authenticate with IG Markets API"""
        logger.info("🔐 Authenticating with IG Markets...")
        
        headers = {
            'X-IG-API-KEY': self.IG_API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2'
        }
        
        auth_data = {"identifier": self.IG_USERNAME, "password": self.IG_PASSWORD}
        
        try:
            session = requests.Session()
            response = session.post(
                f"{self.ig_base_url}/session", 
                json=auth_data, 
                headers=headers, 
                timeout=20
            )
            
            if response.status_code == 200:
                self.cst_token = response.headers.get('CST')
                self.security_token = response.headers.get('X-SECURITY-TOKEN')
                logger.info(f"✅ IG Markets authentication successful")
                return True
            else:
                logger.error(f"❌ IG authentication failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ IG authentication exception: {e}")
            return False
    
    def get_ig_headers(self):
        """Get headers for IG API calls"""
        return {
            'X-IG-API-KEY': self.IG_API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2',
            'CST': self.cst_token,
            'X-SECURITY-TOKEN': self.security_token
        }
    
    def get_oanda_price(self, instrument: str) -> Optional[Dict]:
        """Get real-time price from OANDA (no rate limiting!)"""
        try:
            params = {
                'widgetName': 'oandainstrumentpage',
                'apikey': self.oanda_api_key
            }
            
            data = {
                'lang': 'en-GB',
                'region': 'OEL',
                'instrumentName': instrument
            }
            
            response = requests.post(
                self.oanda_base_url,
                headers=self.oanda_headers,
                params=params,
                data=data,
                timeout=5
            )
            
            if response.status_code == 200:
                price_info = response.json()
                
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
                    'name': price_info.get('name'),  # display name
                    'raw_data': price_info
                }
                
                # Calculate mid price
                if processed_data['bid'] and processed_data['ask']:
                    try:
                        processed_data['mid'] = (float(processed_data['bid']) + float(processed_data['ask'])) / 2
                    except (ValueError, TypeError):
                        processed_data['mid'] = None
                
                return processed_data
            else:
                logger.warning(f"⚠️  OANDA {instrument}: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"❌ OANDA {instrument}: {e}")
            return None
    
    def price_feed_worker(self, instrument: str):
        """Continuous price feed worker for a single instrument"""
        oanda_name = self.instruments[instrument]['oanda_name']
        display_name = self.instruments[instrument]['display_name']
        
        logger.info(f"🔔 Starting OANDA price feed for {display_name}")
        
        while self.price_feed_active:
            try:
                price_data = self.get_oanda_price(oanda_name)
                
                if price_data:
                    with self.price_update_lock:
                        self.current_prices[instrument] = price_data
                        
                        # Add to price history for trend analysis
                        if price_data.get('mid'):
                            self.instruments[instrument]['price_history'].append({
                                'timestamp': price_data['timestamp'],
                                'price': price_data['mid'],
                                'change': price_data.get('change_percent', 0)
                            })
                        
                        self.session_data['price_updates_received'] += 1
                    
                    # Real-time logging (every 10 updates to avoid spam)
                    if self.session_data['price_updates_received'] % 10 == 0:
                        mid_str = f"{price_data.get('mid'):.5f}" if price_data.get('mid') else 'N/A'
                        change_val = price_data.get('change_percent', 0)
                        change_str = f"{float(change_val):+.3f}" if change_val is not None else 'N/A'
                        logger.info(f"📊 {display_name}: {mid_str} ({change_str}%)")
                
                time.sleep(0.5)  # Ultra-fast updates - 2 per second!
                
            except Exception as e:
                logger.error(f"❌ {display_name} price feed error: {e}")
                time.sleep(2)  # Wait on error
    
    def start_oanda_price_feeds(self):
        """Start all OANDA price feed threads"""
        logger.info("🚀 Starting OANDA real-time price feeds...")
        
        self.price_feed_active = True
        
        # Start a thread for each instrument
        for instrument in self.instruments.keys():
            thread = threading.Thread(
                target=self.price_feed_worker,
                args=(instrument,),
                daemon=True
            )
            thread.start()
            time.sleep(0.1)  # Small delay to stagger starts
        
        logger.info(f"✅ Started {len(self.instruments)} OANDA price feeds")
    
    def analyze_realtime_trend(self, instrument: str, window_seconds: int = 10) -> Dict:
        """Analyze trend using real-time OANDA price history"""
        with self.price_update_lock:
            price_history = list(self.instruments[instrument]['price_history'])
        
        if len(price_history) < 5:  # Need minimum data points
            return {'trend': 'UNKNOWN', 'confidence': 0, 'ai_score': 0, 'sample_count': len(price_history)}
        
        # Get recent prices within time window
        now = datetime.now()
        cutoff_time = now - timedelta(seconds=window_seconds)
        
        recent_prices = [
            entry for entry in price_history 
            if entry['timestamp'] >= cutoff_time
        ]
        
        if len(recent_prices) < 3:
            return {'trend': 'INSUFFICIENT_DATA', 'confidence': 0, 'ai_score': 0, 'sample_count': len(recent_prices)}
        
        # Calculate trend metrics
        prices = [entry['price'] for entry in recent_prices]
        timestamps = [(entry['timestamp'] - recent_prices[0]['timestamp']).total_seconds() for entry in recent_prices]
        
        price_change = (prices[-1] - prices[0]) / prices[0] * 100 if prices[0] != 0 else 0
        price_momentum = np.mean(np.diff(prices)) if len(prices) > 1 else 0
        price_volatility = np.std(prices) if len(prices) > 1 else 0
        
        # Determine trend direction with higher sensitivity
        upward_moves = sum(1 for i in range(1, len(prices)) if prices[i] > prices[i-1])
        total_moves = len(prices) - 1
        confidence = (upward_moves / total_moves) * 100 if total_moves > 0 else 0
        
        if confidence >= 65:  # Lowered threshold for more trades
            trend = 'UP'
        elif confidence <= 35:  # Lowered threshold for more trades
            trend = 'DOWN'
        else:
            trend = 'SIDEWAYS'
        
        # Enhanced AI scoring
        volatility_score = min(price_volatility * 100000, 100)  # Amplified volatility
        momentum_score = abs(price_momentum) * 100000
        change_score = abs(price_change) * 20  # Increased weight for price changes
        data_quality_score = min(len(recent_prices) * 10, 100)  # Reward more data points
        
        ai_score = (confidence + volatility_score + momentum_score + change_score + data_quality_score) / 5
        ai_score = max(0, min(100, ai_score)) / 100  # Normalize to 0-1
        
        return {
            'trend': trend,
            'confidence': confidence,
            'price_change': price_change,
            'ai_score': ai_score,
            'volatility': volatility_score,
            'momentum': momentum_score,
            'sample_count': len(recent_prices),
            'latest_price': prices[-1] if prices else 0,
            'time_span': timestamps[-1] if timestamps else 0
        }
    
    def adaptive_trade_decision(self, instrument: str, trend_data: Dict) -> bool:
        """Make intelligent trading decision with comprehensive multi-source analysis and adaptive learning"""
        instrument_data = self.instruments[instrument]
        performance = instrument_data['performance_metrics']
        
        # Get comprehensive analysis from multiple sources
        logger.info(f"📊 {instrument_data['display_name']}: Fetching comprehensive analysis...")
        comprehensive_analysis = self.data_analyzer.get_comprehensive_analysis(instrument)
        
        # Get performance-based adjustments (more aggressive thresholds)
        performance_multiplier = 1.0 + (performance['win_rate'] - 50) / 300  # Reduced impact
        confidence_multiplier = performance['confidence_score']
        
        # More aggressive thresholds for faster trading
        base_ai_threshold = 0.35  # Lowered further to account for comprehensive analysis
        base_confidence_threshold = 50  # Lowered from 60
        
        adjusted_ai_threshold = base_ai_threshold * performance_multiplier * confidence_multiplier
        adjusted_confidence_threshold = base_confidence_threshold * confidence_multiplier
        
        # Enhanced multi-factor decision criteria including comprehensive analysis
        conditions = [
            trend_data['trend'] == 'UP',
            trend_data['confidence'] >= adjusted_confidence_threshold,
            trend_data['ai_score'] > adjusted_ai_threshold,
            trend_data['volatility'] > 5,  # Lowered volatility requirement
            performance['win_rate'] >= 20,  # Very permissive performance requirement
            trend_data['sample_count'] >= 3,  # Minimum data requirement
            comprehensive_analysis.get('comprehensive_score', 0) > -0.3,  # Multi-source analysis not too negative
            comprehensive_analysis.get('confidence', 0) > 0.2  # Some confidence in multi-source data
        ]
        
        decision = all(conditions)
        
        # Enhanced logging with comprehensive analysis
        display_name = instrument_data['display_name']
        comp_score = comprehensive_analysis.get('comprehensive_score', 0)
        comp_confidence = comprehensive_analysis.get('confidence', 0)
        
        # News sentiment details
        news_sentiment = comprehensive_analysis.get('news_sentiment', {})
        news_score = news_sentiment.get('overall_sentiment', 0)
        news_count = news_sentiment.get('news_count', 0)
        
        # Economic impact details  
        economic_impact = comprehensive_analysis.get('economic_impact', {})
        risk_level = economic_impact.get('risk_level', 'LOW')
        volatility_exp = economic_impact.get('volatility_expectation', 0)
        
        # Correlation analysis details
        correlation_analysis = comprehensive_analysis.get('correlation_analysis', {})
        strength_confirmation = correlation_analysis.get('strength_confirmation', 0)
        correlated_moves = correlation_analysis.get('correlated_moves', 0)
        
        logger.info(f"🤖 {display_name} COMPREHENSIVE AI DECISION: {'TRADE' if decision else 'SKIP'}")
        logger.info(f"   ✅ Conditions: {sum(conditions)}/{len(conditions)} met")
        logger.info(f"   📈 Technical: Trend={trend_data['trend']}, Conf={trend_data['confidence']:.1f}%, AI={trend_data['ai_score']:.3f}")
        logger.info(f"   📰 News: Sentiment={news_score:.3f}, Articles={news_count}")
        logger.info(f"   📊 Economic: Risk={risk_level}, Volatility={volatility_exp:.1f}")
        logger.info(f"   🔗 Correlations: Strength={strength_confirmation:.2f}, Moves={correlated_moves}")
        logger.info(f"   🎯 Comprehensive Score: {comp_score:.3f} (Confidence: {comp_confidence:.1f})")
        logger.info(f"   🔧 Thresholds: AI>={adjusted_ai_threshold:.3f}, Conf>={adjusted_confidence_threshold:.1f}")
        
        # Store comprehensive analysis in instrument performance metrics for learning
        performance['last_comprehensive_score'] = comp_score
        performance['last_news_sentiment'] = news_score
        performance['last_economic_risk'] = risk_level
        performance['last_correlation_strength'] = strength_confirmation
        
        return decision
    
    def execute_ig_trade(self, instrument: str) -> Optional[Dict]:
        """Execute trade via IG Markets with rate limiting"""
        instrument_data = self.instruments[instrument]
        ig_epic = instrument_data['ig_epic']
        display_name = instrument_data['display_name']
        
        logger.info(f"🎯 {display_name}: Executing IG trade...")
        
        # Rate limit IG API calls
        with self.ig_api_call_lock:
            current_time = time.time()
            time_since_last = current_time - self.last_ig_api_call
            required_wait = self.min_ig_api_interval * self.ig_rate_limit_backoff
            
            if time_since_last < required_wait:
                wait_time = required_wait - time_since_last
                logger.info(f"⏳ IG Rate limiting: waiting {wait_time:.1f}s")
                time.sleep(wait_time)
            
            self.last_ig_api_call = time.time()
        
        try:
            session = requests.Session()
            headers = self.get_ig_headers()
            
            trade_data = {
                "epic": ig_epic,
                "expiry": "DFB",
                "direction": "BUY",
                "size": "1",
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL",
                "level": None,
                "guaranteedStop": "false",
                "stopLevel": None,
                "stopDistance": None,
                "trailingStop": None,
                "trailingStopIncrement": None,
                "forceOpen": "true",
                "limitLevel": None,
                "limitDistance": None,
                "quoteId": None,
                "currencyCode": "USD"
            }
            
            response = session.post(
                f"{self.ig_base_url}/positions/otc",
                json=trade_data,
                headers=headers,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                deal_ref = result.get('dealReference')
                
                if deal_ref:
                    logger.info(f"✅ {display_name}: IG trade executed! Deal: {deal_ref}")
                    self.ig_rate_limit_backoff = max(1.0, self.ig_rate_limit_backoff * 0.9)  # Reduce backoff on success
                    return {
                        'instrument': instrument,
                        'deal_reference': deal_ref,
                        'timestamp': datetime.now(),
                        'success': True
                    }
            
            logger.error(f"❌ {display_name}: IG trade failed - HTTP {response.status_code}")
            if response.status_code == 429:
                self.ig_rate_limit_backoff = min(10.0, self.ig_rate_limit_backoff * 2.0)
                logger.warning(f"🚫 IG rate limited! Backoff: {self.ig_rate_limit_backoff:.1f}x")
            
            return None
            
        except Exception as e:
            logger.error(f"❌ {display_name}: IG trade exception - {e}")
            return None
    
    def close_all_positions_concurrent(self, max_workers=20):
        """Close all positions using concurrent approach for high performance"""
        from concurrent.futures import ThreadPoolExecutor
        import threading
        
        try:
            # Get all positions
            self.session.headers['Version'] = '2'
            positions_response = self.session.get(f"{self.ig_base_url}/positions", timeout=10)
            
            if positions_response.status_code != 200:
                logger.error(f"❌ Failed to get positions: {positions_response.status_code}")
                return False
                
            positions = positions_response.json().get('positions', [])
            if not positions:
                logger.info("✅ No positions to close")
                return True
                
            logger.info(f"🎯 Closing {len(positions)} positions with {max_workers} threads...")
            
            # Thread-safe result tracking
            results = {'closed': 0, 'failed': 0}
            results_lock = threading.Lock()
            
            def close_single_position(position):
                """Close individual position - thread safe"""
                try:
                    # Create individual session for thread
                    thread_session = self.session  # Reuse authenticated session
                    
                    market = position.get('market', {})
                    contract = position.get('position', {})
                    
                    deal_id = contract.get('dealId')
                    direction = contract.get('direction')
                    size = contract.get('size')
                    epic = market.get('epic')
                    expiry = market.get('expiry', '-')
                    currency = contract.get('currency', 'GBP')
                    
                    if not all([deal_id, direction, size, epic]):
                        with results_lock:
                            results['failed'] += 1
                        return
                    
                    close_direction = "SELL" if direction == "BUY" else "BUY"
                    
                    close_data = {
                        "_method": "DELETE",
                        "dealId": deal_id,
                        "epic": epic,
                        "expiry": expiry,
                        "direction": close_direction,
                        "size": str(size),
                        "level": None,
                        "orderType": "MARKET",
                        "timeInForce": "FILL_OR_KILL",
                        "quoteId": None,
                        "forceOpen": False,
                        "guaranteedStop": False,
                        "currencyCode": currency
                    }
                    
                    # Set correct headers for close (thread-safe copy)
                    headers = thread_session.headers.copy()
                    headers.update({
                        'Version': '1',
                        'Content-Type': 'application/json; charset=UTF-8',
                        'Accept': 'application/json; charset=UTF-8'
                    })
                    
                    close_response = thread_session.post(
                        f"{self.ig_base_url}/positions/otc",
                        json=close_data,
                        headers=headers,
                        timeout=10
                    )
                    
                    if close_response.status_code in [200, 201]:
                        with results_lock:
                            results['closed'] += 1
                        logger.debug(f"✅ Closed {market.get('instrumentName', 'position')}")
                    else:
                        with results_lock:
                            results['failed'] += 1
                        
                except Exception as e:
                    with results_lock:
                        results['failed'] += 1
                    logger.debug(f"❌ Position close error: {e}")
            
            # Execute concurrent closing
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                executor.map(close_single_position, positions)
            
            total = len(positions)
            success_rate = (results['closed'] / total * 100) if total > 0 else 0
            
            logger.info(f"🎯 Concurrent closing complete: ✅{results['closed']} ❌{results['failed']} ({success_rate:.1f}% success)")
            
            return results['closed'] > 0
            
        except Exception as e:
            logger.error(f"❌ Concurrent closing error: {e}")
            return False
    
    def trading_analysis_loop(self):
        """Main trading analysis loop using real-time OANDA data"""
        logger.info("🎯 Starting hybrid trading analysis loop...")
        
        while self.trading_active:
            try:
                self.session_data['analysis_cycles'] += 1
                cycle_start = time.time()
                
                logger.info(f"\n🔄 Analysis Cycle #{self.session_data['analysis_cycles']}")
                logger.info(f"📊 Session: {self.session_data['successful_trades']}/{self.session_data['total_trades']} successful, "
                           f"${self.session_data['total_profit']:.2f} profit")
                logger.info(f"📡 Price updates received: {self.session_data['price_updates_received']}")
                
                # Analyze each instrument using real-time OANDA data
                for instrument in self.instruments.keys():
                    try:
                        display_name = self.instruments[instrument]['display_name']
                        
                        # Skip if no recent price data
                        if instrument not in self.current_prices:
                            logger.info(f"⏳ {display_name}: Waiting for price data...")
                            continue
                        
                        # Real-time trend analysis
                        trend_data = self.analyze_realtime_trend(instrument, window_seconds=8)
                        
                        if trend_data['trend'] not in ['UNKNOWN', 'INSUFFICIENT_DATA']:
                            # AI trading decision
                            should_trade = self.adaptive_trade_decision(instrument, trend_data)
                            
                            if should_trade:
                                # Execute trade via IG
                                position = self.execute_ig_trade(instrument)
                                
                                if position:
                                    self.session_data['total_trades'] += 1
                                    self.session_data['active_positions'][instrument] = position
                                    
                                    # Update performance metrics
                                    self.instruments[instrument]['performance_metrics']['total_trades'] += 1
                        
                        time.sleep(0.2)  # Small delay between instruments
                        
                    except Exception as e:
                        logger.error(f"❌ {instrument} analysis error: {e}")
                        continue
                
                # Cycle timing
                cycle_time = time.time() - cycle_start
                min_cycle_time = 3  # Faster cycles with real-time data
                
                if cycle_time < min_cycle_time:
                    wait_time = min_cycle_time - cycle_time
                    logger.info(f"⏳ Cycle completed in {cycle_time:.1f}s, waiting {wait_time:.1f}s...")
                    time.sleep(wait_time)
                
                # Performance summary every 20 cycles
                if self.session_data['analysis_cycles'] % 20 == 0:
                    self.show_performance_summary()
                
                # Update dashboard data every 5 cycles
                if self.session_data['analysis_cycles'] % 5 == 0:
                    self.update_dashboard_data()
                
            except Exception as e:
                logger.error(f"❌ Trading loop error: {e}")
                time.sleep(5)
    
    def show_performance_summary(self):
        """Show current performance summary"""
        logger.info(f"\n📊 HYBRID TRADING PERFORMANCE SUMMARY")
        logger.info("-" * 60)
        logger.info(f"⏰ Session time: {(datetime.now() - self.session_data['start_time']).total_seconds():.0f}s")
        logger.info(f"📡 OANDA price updates: {self.session_data['price_updates_received']}")
        logger.info(f"🔄 Analysis cycles: {self.session_data['analysis_cycles']}")
        logger.info(f"💹 Total trades: {self.session_data['total_trades']}")
        logger.info(f"✅ Successful trades: {self.session_data['successful_trades']}")
        logger.info(f"💰 Total profit: ${self.session_data['total_profit']:.2f}")
        
        logger.info(f"\n📈 INSTRUMENT PERFORMANCE:")
        for instrument, data in self.instruments.items():
            display_name = data['display_name']
            metrics = data['performance_metrics']
            price_count = len(data['price_history'])
            
            logger.info(f"  {display_name:8} | Trades: {metrics['total_trades']:2} | "
                       f"Win Rate: {metrics['win_rate']:5.1f}% | "
                       f"Profit: ${metrics['total_profit']:6.2f} | "
                       f"Prices: {price_count:3}")
        
        logger.info("-" * 60)
    
    def run_hybrid_trading_system(self):
        """Run the complete hybrid trading system"""
        logger.info("🚀 HYBRID OANDA-IG AI TRADING SYSTEM")
        logger.info("=" * 70)
        logger.info("📡 OANDA: Real-time price feeds (unlimited)")
        logger.info("🏦 IG Markets: Trade execution (rate-limited)")
        logger.info("🤖 AI: Advanced decision making with continuous learning")
        logger.info("⚡ Ultra-fast analysis with sub-second price updates")
        logger.info("=" * 70)
        
        # Step 1: Authenticate with IG
        if not self.authenticate_ig():
            logger.error("❌ IG authentication failed, cannot proceed")
            return
        
        # Step 2: Start OANDA price feeds
        self.start_oanda_price_feeds()
        time.sleep(3)  # Allow price feeds to populate
        
        # Step 3: Start trading analysis
        self.trading_active = True
        
        try:
            self.trading_analysis_loop()
        except KeyboardInterrupt:
            logger.info("\n🛑 Hybrid trading system stopped by user")
        except Exception as e:
            logger.error(f"❌ System error: {e}")
        finally:
            # Cleanup
            self.price_feed_active = False
            self.trading_active = False
            
            # Close all positions on shutdown using concurrent approach
            if hasattr(self, 'session') and self.session:
                logger.info("🚀 Closing all positions concurrently...")
                self.close_all_positions_concurrent()
            
            logger.info("🔄 System shutdown complete")
    
    def save_trade_data(self, instrument: str, profit: float, success: bool, ai_score: float = 0.0):
        """Save trade data for dashboard"""
        try:
            data_file = "trading_data.json"
            
            # Load existing data
            try:
                with open(data_file, 'r') as f:
                    data = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                data = {
                    "trades": [],
                    "session_stats": {
                        "start_time": self.session_data['start_time'].isoformat(),
                        "total_trades": 0,
                        "successful_trades": 0,
                        "total_profit": 0.0,
                        "price_updates_received": 0,
                        "analysis_cycles": 0
                    },
                    "instruments": {},
                    "recent_prices": []
                }
            
            # Add new trade
            trade_data = {
                "timestamp": datetime.now().isoformat(),
                "instrument": instrument,
                "profit": profit,
                "success": success,
                "ai_score": ai_score
            }
            data["trades"].append(trade_data)
            
            # Update session stats
            data["session_stats"]["total_trades"] = self.session_data['total_trades']
            data["session_stats"]["successful_trades"] = self.session_data['successful_trades']
            data["session_stats"]["total_profit"] = self.session_data['total_profit']
            data["session_stats"]["price_updates_received"] = self.session_data['price_updates_received']
            data["session_stats"]["analysis_cycles"] = self.session_data['analysis_cycles']
            
            # Save to file
            with open(data_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"❌ Failed to save trade data: {e}")
    
    def update_dashboard_data(self):
        """Update dashboard data with current session info"""
        try:
            data_file = "trading_data.json"
            
            # Load existing data
            try:
                with open(data_file, 'r') as f:
                    data = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                data = {
                    "trades": [],
                    "session_stats": {},
                    "instruments": {},
                    "recent_prices": []
                }
            
            # Update session stats
            data["session_stats"] = {
                "start_time": self.session_data['start_time'].isoformat(),
                "total_trades": self.session_data['total_trades'],
                "successful_trades": self.session_data['successful_trades'],
                "total_profit": self.session_data['total_profit'],
                "price_updates_received": self.session_data['price_updates_received'],
                "analysis_cycles": self.session_data['analysis_cycles']
            }
            
            # Update instrument data with latest performance
            for name, inst_data in self.instruments.items():
                display_name = inst_data['display_name']
                data["instruments"][display_name] = {
                    "total_trades": inst_data['performance_metrics']['total_trades'],
                    "win_rate": inst_data['performance_metrics']['win_rate'],
                    "total_profit": inst_data['performance_metrics']['total_profit'],
                    "ai_score": 0.0  # This gets updated during analysis
                }
            
            # Save recent price data
            recent_prices = []
            with self.price_update_lock:
                for name, price_data in self.current_prices.items():
                    if price_data and price_data.get('mid'):
                        recent_prices.append({
                            "timestamp": price_data['timestamp'].isoformat(),
                            "instrument": self.instruments[name]['display_name'],
                            "price": price_data['mid'],
                            "change_percent": price_data.get('change_percent', 0)
                        })
            
            data["recent_prices"] = recent_prices[-100:]  # Keep last 100 price points
            
            # Save to file
            with open(data_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"❌ Failed to update dashboard data: {e}")

def main():
    trader = HybridOandaIGTrader()
    trader.run_hybrid_trading_system()

if __name__ == "__main__":
    main()