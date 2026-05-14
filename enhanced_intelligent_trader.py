#!/usr/bin/env python3
"""
Enhanced Intelligent Trading Bot
Multi-source data integration: News, Economic Calendar, Sentiment, Correlations, Central Banks
"""

import requests
import json
import time
import logging
import threading
import csv
import asyncio
import aiohttp
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import deque, defaultdict
import statistics
import signal
import sys
import re
from bs4 import BeautifulSoup
import feedparser
import yfinance as yf
import pandas as pd
from textblob import TextBlob
import warnings
warnings.filterwarnings('ignore')

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('intelligent_trading_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class IntelligentTradingBot:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        
        # TOP 5 MOST VOLATILE INSTRUMENTS with correlations
        self.instruments = {
            'EUR/JPY': {
                'epic': 'CS.D.EURJPY.TODAY.IP',
                'score': 93.2,
                'volatility': 96.5,
                'price_history': deque(maxlen=50),
                'trend_data': deque(maxlen=20),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0,
                'correlations': ['EUR/USD', 'USD/JPY', 'EUR/GBP', 'Nikkei', 'EUR_bonds'],
                'news_sentiment': 0,
                'economic_impact': 0,
                'market_sentiment': 0
            },
            'EUR/GBP': {
                'epic': 'CS.D.EURGBP.TODAY.IP', 
                'score': 91.9,
                'volatility': 92.9,
                'price_history': deque(maxlen=50),
                'trend_data': deque(maxlen=20),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0,
                'correlations': ['EUR/USD', 'GBP/USD', 'FTSE', 'DAX', 'UK_bonds'],
                'news_sentiment': 0,
                'economic_impact': 0,
                'market_sentiment': 0
            },
            'EUR/USD': {
                'epic': 'CS.D.EURUSD.TODAY.IP',
                'score': 84.9,
                'volatility': 76.1,
                'price_history': deque(maxlen=50),
                'trend_data': deque(maxlen=20),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0,
                'correlations': ['DXY', 'SPX', 'US_bonds', 'ECB_rates', 'Fed_rates'],
                'news_sentiment': 0,
                'economic_impact': 0,
                'market_sentiment': 0
            },
            'GBP/USD': {
                'epic': 'CS.D.GBPUSD.TODAY.IP',
                'score': 84.8,
                'volatility': 76.6,
                'price_history': deque(maxlen=50),
                'trend_data': deque(maxlen=20),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0,
                'correlations': ['EUR/GBP', 'DXY', 'FTSE', 'BOE_rates', 'UK_bonds'],
                'news_sentiment': 0,
                'economic_impact': 0,
                'market_sentiment': 0
            },
            'USD/JPY': {
                'epic': 'CS.D.USDJPY.TODAY.IP',
                'score': 84.4,
                'volatility': 75.7,
                'price_history': deque(maxlen=50),
                'trend_data': deque(maxlen=20),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0,
                'correlations': ['Nikkei', 'US_bonds', 'BOJ_rates', 'Fed_rates', 'DXY'],
                'news_sentiment': 0,
                'economic_impact': 0,
                'market_sentiment': 0
            }
        }
        
        # External data sources
        self.news_sources = {
            'reuters': 'https://www.reuters.com/markets/currencies/',
            'fxstreet': 'https://www.fxstreet.com/news',
            'tradingview_ideas': 'https://www.tradingview.com/markets/currencies/ideas/',
            'forexfactory': 'https://www.forexfactory.com/calendar',
            'investing': 'https://www.investing.com/economic-calendar/'
        }
        
        # Correlation instruments for multi-factor analysis
        self.correlation_data = {}
        self.economic_calendar = []
        self.news_sentiment_cache = {}
        self.market_sentiment_data = {}
        
        # Enhanced trading parameters
        self.trend_threshold = 0.0015  # 0.15% (more sensitive)
        self.profit_threshold = 0.0008  # 0.08% (quicker profits)
        self.max_hold_time = 45  # Increased hold time
        self.analysis_interval = 1.5  # Faster analysis
        self.sentiment_weight = 0.3
        self.correlation_weight = 0.25
        self.news_weight = 0.2
        self.economic_weight = 0.25
        
        # Control flags
        self.running = True
        self.stop_signal_received = False
        self.total_session_profit = 0
        self.total_trades = 0
        self.profitable_trades = 0
        self.session_start_time = datetime.now()
        
        # Setup signal handler
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully"""
        logger.info("\n🛑 STOP SIGNAL RECEIVED - Shutting down intelligent trading bot...")
        self.stop_signal_received = True
        self.running = False
    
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
    
    async def fetch_news_sentiment(self, source_name, url):
        """Fetch and analyze news sentiment from various sources"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        content = await response.text()
                        soup = BeautifulSoup(content, 'html.parser')
                        
                        # Extract headlines and text
                        headlines = []
                        if 'reuters' in source_name:
                            headlines.extend([h.get_text() for h in soup.find_all(['h2', 'h3'], limit=10)])
                        elif 'fxstreet' in source_name:
                            headlines.extend([h.get_text() for h in soup.find_all('h1', limit=10)])
                        elif 'tradingview' in source_name:
                            headlines.extend([h.get_text() for h in soup.find_all(['h3', 'h4'], limit=10)])
                        
                        # Analyze sentiment
                        if headlines:
                            sentiment_scores = []
                            for headline in headlines[:5]:  # Analyze top 5 headlines
                                if headline and len(headline) > 10:
                                    blob = TextBlob(headline)
                                    sentiment_scores.append(blob.sentiment.polarity)
                            
                            if sentiment_scores:
                                avg_sentiment = statistics.mean(sentiment_scores)
                                return {
                                    'source': source_name,
                                    'sentiment': avg_sentiment,
                                    'headlines_count': len(headlines),
                                    'timestamp': datetime.now()
                                }
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error fetching news from {source_name}: {e}")
            return None
    
    def get_correlation_data(self):
        """Get correlation instrument data using yfinance"""
        try:
            correlation_symbols = {
                'DXY': 'DX-Y.NYB',  # Dollar Index
                'SPX': '^GSPC',     # S&P 500
                'FTSE': '^FTSE',    # FTSE 100
                'DAX': '^GDAXI',    # DAX
                'Nikkei': '^N225', # Nikkei 225
                'US_10Y': '^TNX',   # US 10 Year Treasury
                'Gold': 'GC=F',     # Gold Futures
                'Oil': 'CL=F'       # Crude Oil
            }
            
            for name, symbol in correlation_symbols.items():
                try:
                    ticker = yf.Ticker(symbol)
                    data = ticker.history(period="1d", interval="5m")
                    
                    if not data.empty:
                        current_price = data['Close'].iloc[-1]
                        prev_price = data['Close'].iloc[-2] if len(data) > 1 else current_price
                        change_percent = ((current_price - prev_price) / prev_price) * 100
                        
                        self.correlation_data[name] = {
                            'price': current_price,
                            'change_percent': change_percent,
                            'timestamp': datetime.now()
                        }
                        
                except Exception as e:
                    logger.warning(f"⚠️ Could not get data for {name}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"❌ Error getting correlation data: {e}")
    
    def get_economic_calendar_impact(self):
        """Fetch upcoming economic events and assess impact"""
        try:
            # Simplified economic impact based on day of week and time
            now = datetime.now()
            day_of_week = now.weekday()  # 0 = Monday
            hour = now.hour
            
            # Higher impact during key economic release times
            impact_score = 0
            
            # London session (8-12 GMT = 3-7 EST)
            if 8 <= hour <= 12:
                impact_score += 0.3
            
            # New York session overlap (12-16 GMT = 7-11 EST)  
            elif 12 <= hour <= 16:
                impact_score += 0.5
                
            # Tuesday-Thursday typically have more economic releases
            if day_of_week in [1, 2, 3]:  # Tue, Wed, Thu
                impact_score += 0.2
                
            # Friday has payroll data (first Friday of month)
            if day_of_week == 4 and now.day <= 7:  # First Friday
                impact_score += 0.8
                
            return min(impact_score, 1.0)  # Cap at 1.0
            
        except Exception as e:
            logger.error(f"❌ Error assessing economic calendar: {e}")
            return 0.0
    
    def calculate_correlation_impact(self, instrument_name):
        """Calculate impact from correlated instruments"""
        try:
            instrument = self.instruments[instrument_name]
            correlations = instrument['correlations']
            
            correlation_signals = []
            
            for corr_name in correlations:
                if corr_name in self.correlation_data:
                    corr_data = self.correlation_data[corr_name]
                    change = corr_data['change_percent']
                    
                    # Define correlation directions
                    correlation_multiplier = 1.0  # Default positive correlation
                    
                    # Define specific correlation relationships
                    if instrument_name == 'EUR/USD':
                        if corr_name == 'DXY':
                            correlation_multiplier = -1.0  # Negative correlation with Dollar Index
                        elif corr_name == 'SPX':
                            correlation_multiplier = 0.5   # Weak positive correlation
                    
                    elif instrument_name == 'USD/JPY':
                        if corr_name == 'US_10Y':
                            correlation_multiplier = 1.0   # Positive correlation with yields
                        elif corr_name == 'Nikkei':
                            correlation_multiplier = 0.8   # Strong positive correlation
                    
                    # Calculate correlation signal
                    correlation_signal = change * correlation_multiplier
                    correlation_signals.append(correlation_signal)
            
            if correlation_signals:
                return statistics.mean(correlation_signals)
            
            return 0.0
            
        except Exception as e:
            logger.error(f"❌ Error calculating correlation impact for {instrument_name}: {e}")
            return 0.0
    
    def get_current_price(self, name, epic):
        """Get current bid/ask prices for an instrument"""
        try:
            session = requests.Session()
            headers = self.get_headers()
            response = session.get(f"{self.base_url}/markets/{epic}", headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                snapshot = data.get('snapshot', {})
                
                bid = snapshot.get('bid')
                offer = snapshot.get('offer')
                market_status = snapshot.get('marketStatus', 'Unknown')
                
                if bid and offer and market_status == 'TRADEABLE':
                    mid_price = (bid + offer) / 2
                    spread = offer - bid
                    
                    return {
                        'timestamp': datetime.now(),
                        'bid': bid,
                        'offer': offer,
                        'mid': mid_price,
                        'spread': spread,
                        'market_status': market_status
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting price for {name}: {e}")
            return None
    
    def analyze_enhanced_trend(self, name, price_data):
        """Enhanced trend analysis with multi-factor signals"""
        instrument = self.instruments[name]
        
        if len(instrument['price_history']) < 8:
            return {'trend': 'INSUFFICIENT_DATA', 'strength': 0, 'confidence': 0, 'multi_factor_score': 0}
        
        # Basic trend calculation
        recent_prices = list(instrument['price_history'])[-15:]
        prices = [p['mid'] for p in recent_prices]
        
        first_price = prices[0]
        last_price = prices[-1]
        price_change = (last_price - first_price) / first_price
        
        # Calculate price momentum
        momentum_signals = []
        for i in range(1, len(prices)):
            momentum_signals.append(1 if prices[i] > prices[i-1] else -1)
        
        momentum_score = sum(momentum_signals) / len(momentum_signals) if momentum_signals else 0
        
        # Get external factors
        news_sentiment = instrument.get('news_sentiment', 0)
        correlation_impact = self.calculate_correlation_impact(name)
        economic_impact = self.get_economic_calendar_impact()
        
        # Calculate multi-factor score
        technical_score = (abs(price_change) / self.trend_threshold) * (1 if price_change > 0 else -1)
        momentum_factor = momentum_score
        sentiment_factor = news_sentiment * self.sentiment_weight
        correlation_factor = correlation_impact * self.correlation_weight
        economic_factor = economic_impact * self.economic_weight
        
        # Composite signal
        multi_factor_score = (
            technical_score * 0.4 +
            momentum_factor * 0.3 +
            sentiment_factor +
            correlation_factor +
            economic_factor
        )
        
        # Determine trend direction and confidence
        if multi_factor_score > 0.5 and price_change > self.trend_threshold:
            trend_direction = 'UP'
            confidence = min(multi_factor_score, 1.0)
        elif multi_factor_score < -0.5 and price_change < -self.trend_threshold:
            trend_direction = 'DOWN'
            confidence = min(abs(multi_factor_score), 1.0)
        else:
            trend_direction = 'SIDEWAYS'
            confidence = 0
        
        trend_data = {
            'trend': trend_direction,
            'strength': abs(price_change),
            'confidence': confidence,
            'multi_factor_score': multi_factor_score,
            'technical_score': technical_score,
            'momentum_score': momentum_score,
            'sentiment_score': sentiment_factor,
            'correlation_score': correlation_factor,
            'economic_score': economic_factor,
            'price_change': price_change,
            'data_points': len(prices)
        }
        
        instrument['trend_data'].append(trend_data)
        return trend_data
    
    def should_open_enhanced_trade(self, name, trend_data):
        """Enhanced trade opening decision with multi-factor analysis"""
        instrument = self.instruments[name]
        
        if instrument['active_position'] is not None:
            return False
        
        # Enhanced criteria
        return (
            trend_data['trend'] == 'UP' and
            trend_data['multi_factor_score'] > 0.6 and  # Higher threshold
            trend_data['confidence'] > 0.65 and
            trend_data['data_points'] >= 8 and
            trend_data['strength'] >= self.trend_threshold
        )
    
    def open_position(self, name, direction='BUY'):
        """Open a position on an instrument"""
        instrument = self.instruments[name]
        epic = instrument['epic']
        
        if instrument['active_position'] is not None:
            return False
        
        try:
            session = requests.Session()
            headers = self.get_headers()
            
            trade_data = {
                "epic": epic,
                "expiry": "DFB", 
                "direction": direction,
                "size": "0.3",  # Smaller size for testing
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
            
            response = session.post(f"{self.base_url}/positions/otc", json=trade_data, headers=headers, timeout=20)
            
            if response.status_code in [200, 201]:
                result = response.json()
                deal_ref = result.get('dealReference')
                
                if deal_ref:
                    current_price_data = self.get_current_price(name, epic)
                    
                    position_info = {
                        'deal_reference': deal_ref,
                        'direction': direction,
                        'size': 0.3,
                        'entry_time': datetime.now(),
                        'entry_price': current_price_data['mid'] if current_price_data else 0,
                        'epic': epic
                    }
                    
                    instrument['active_position'] = position_info
                    logger.info(f"✅ {name}: {direction} position opened - Deal: {deal_ref}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ {name}: Error opening position - {e}")
            return False
    
    def close_position(self, name):
        """Close active position and calculate profit"""
        instrument = self.instruments[name]
        position = instrument['active_position']
        
        if position is None:
            return False
        
        try:
            epic = instrument['epic']
            session = requests.Session()
            headers = self.get_headers()
            
            current_price_data = self.get_current_price(name, epic)
            if not current_price_data:
                return False
            
            current_price = current_price_data['mid']
            entry_price = position['entry_price']
            direction = position['direction']
            size = position['size']
            
            # Calculate profit
            if direction == 'BUY':
                price_diff = current_price - entry_price
                profit_percent = (price_diff / entry_price) * 100
            else:
                price_diff = entry_price - current_price
                profit_percent = (price_diff / entry_price) * 100
            
            # Close position
            close_direction = "SELL" if direction == "BUY" else "BUY"
            
            alt_close_data = {
                "epic": epic,
                "expiry": "DFB",
                "direction": close_direction,
                "size": str(size),
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL",
                "forceOpen": "false",
                "currencyCode": "USD"
            }
            
            response = session.post(f"{self.base_url}/positions/otc", json=alt_close_data, headers=headers, timeout=15)
            
            if response.status_code in [200, 201]:
                hold_time = (datetime.now() - position['entry_time']).total_seconds()
                
                # Log enhanced trade result
                trade_result = {
                    'timestamp': datetime.now(),
                    'instrument': name,
                    'direction': direction,
                    'entry_price': entry_price,
                    'exit_price': current_price,
                    'profit_percent': profit_percent,
                    'hold_time': hold_time,
                    'size': size,
                    'deal_reference': position['deal_reference'],
                    'multi_factor_score': instrument['trend_data'][-1]['multi_factor_score'] if instrument['trend_data'] else 0,
                    'sentiment_score': instrument.get('news_sentiment', 0),
                    'correlation_impact': self.calculate_correlation_impact(name)
                }
                
                # Update stats
                instrument['active_position'] = None
                instrument['profit_history'].append(trade_result)
                instrument['total_profit'] += profit_percent
                instrument['trades_count'] += 1
                
                self.total_trades += 1
                self.total_session_profit += profit_percent
                
                if profit_percent > 0:
                    self.profitable_trades += 1
                
                instrument['win_rate'] = (len([p for p in instrument['profit_history'] if p['profit_percent'] > 0]) / 
                                        len(instrument['profit_history'])) * 100
                
                # Enhanced logging
                profit_status = "PROFIT" if profit_percent > 0 else "LOSS"
                mf_score = trade_result['multi_factor_score']
                logger.info(f"💰 {name}: {profit_status} {profit_percent:+.4f}% in {hold_time:.1f}s (MF Score: {mf_score:.2f})")
                
                self.log_enhanced_trade_to_csv(trade_result)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ {name}: Error closing position - {e}")
            return False
    
    def should_close_trade(self, name):
        """Enhanced position closing logic"""
        instrument = self.instruments[name]
        position = instrument['active_position']
        
        if position is None:
            return False
        
        current_price_data = self.get_current_price(name, instrument['epic'])
        if not current_price_data:
            return False
        
        current_price = current_price_data['mid']
        entry_price = position['entry_price']
        direction = position['direction']
        
        if direction == 'BUY':
            profit_percent = ((current_price - entry_price) / entry_price) * 100
        else:
            profit_percent = ((entry_price - current_price) / entry_price) * 100
        
        hold_time = (datetime.now() - position['entry_time']).total_seconds()
        
        # Enhanced closing conditions with multi-factor analysis
        current_trend = instrument['trend_data'][-1] if instrument['trend_data'] else None
        
        # Close if profitable or held too long
        if profit_percent >= (self.profit_threshold * 100):
            return True
        
        # Close if trend reverses (multi-factor score turns negative)
        if current_trend and current_trend['multi_factor_score'] < -0.3:
            return True
            
        # Close if held too long
        if hold_time >= self.max_hold_time:
            return True
        
        # Enhanced stop loss with correlation consideration
        correlation_impact = self.calculate_correlation_impact(name)
        if profit_percent <= -0.4 and correlation_impact < -0.2:  # Correlation confirms downtrend
            return True
        
        return False
    
    def log_enhanced_trade_to_csv(self, trade_result):
        """Log enhanced trade result to CSV file"""
        try:
            filename = f"intelligent_trades_{datetime.now().strftime('%Y%m%d')}.csv"
            filepath = f"/Users/harrykhan/PycharmProjects/PythonProject/ig_instruments/{filename}"
            
            fieldnames = [
                'timestamp', 'instrument', 'direction', 'entry_price', 'exit_price',
                'profit_percent', 'hold_time', 'size', 'deal_reference',
                'multi_factor_score', 'sentiment_score', 'correlation_impact'
            ]
            
            try:
                with open(filepath, 'r'):
                    file_exists = True
            except FileNotFoundError:
                file_exists = False
            
            with open(filepath, 'a', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                if not file_exists:
                    writer.writeheader()
                
                writer.writerow(trade_result)
                
        except Exception as e:
            logger.error(f"❌ Error logging to CSV: {e}")
    
    def print_enhanced_status_summary(self):
        """Enhanced status summary with multi-factor analysis"""
        runtime = (datetime.now() - self.session_start_time).total_seconds()
        win_rate = (self.profitable_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        
        logger.info(f"\n{'='*90}")
        logger.info(f"🧠 INTELLIGENT TRADING BOT STATUS - Runtime: {runtime:.0f}s")
        logger.info(f"{'='*90}")
        logger.info(f"💰 Session Profit: {self.total_session_profit:+.4f}%")
        logger.info(f"📊 Total Trades: {self.total_trades} | Win Rate: {win_rate:.1f}%")
        logger.info(f"✅ Profitable: {self.profitable_trades} | ❌ Losses: {self.total_trades - self.profitable_trades}")
        
        # Multi-factor analysis summary
        logger.info(f"\n🧠 MULTI-FACTOR ANALYSIS:")
        economic_impact = self.get_economic_calendar_impact()
        logger.info(f"📅 Economic Impact: {economic_impact:.2f}")
        
        if self.correlation_data:
            logger.info(f"🔗 Correlation Data: {len(self.correlation_data)} instruments")
            for name, data in list(self.correlation_data.items())[:3]:  # Show top 3
                logger.info(f"     {name}: {data['change_percent']:+.2f}%")
        
        logger.info(f"\n📈 INSTRUMENT PERFORMANCE:")
        for name, instrument in self.instruments.items():
            position_status = "📍 ACTIVE" if instrument['active_position'] else "⭕ NONE"
            recent_mf_score = instrument['trend_data'][-1]['multi_factor_score'] if instrument['trend_data'] else 0
            logger.info(f"  {name:10} | Profit: {instrument['total_profit']:+.4f}% | "
                       f"Trades: {instrument['trades_count']} | Win: {instrument['win_rate']:.1f}% | "
                       f"MF Score: {recent_mf_score:+.2f} | {position_status}")
    
    async def update_external_data(self):
        """Update all external data sources asynchronously"""
        try:
            # Get correlation data
            self.get_correlation_data()
            
            # Update news sentiment (simplified for demo)
            for instrument_name in self.instruments:
                # Simulate news sentiment (in real implementation, would fetch from sources)
                self.instruments[instrument_name]['news_sentiment'] = 0  # Neutral for demo
            
        except Exception as e:
            logger.error(f"❌ Error updating external data: {e}")
    
    def analyze_instrument_intelligent(self, name):
        """Intelligent analysis of single instrument with multi-factor signals"""
        try:
            epic = self.instruments[name]['epic']
            price_data = self.get_current_price(name, epic)
            
            if not price_data:
                return
            
            self.instruments[name]['price_history'].append(price_data)
            
            # Enhanced trend analysis
            trend_data = self.analyze_enhanced_trend(name, price_data)
            
            # Trading decisions with multi-factor analysis
            if self.should_open_enhanced_trade(name, trend_data):
                if self.open_position(name, 'BUY'):
                    logger.info(f"🎯 {name}: INTELLIGENT TRADE OPENED | MF Score: {trend_data['multi_factor_score']:.2f} | "
                              f"Confidence: {trend_data['confidence']:.2f}")
            
            elif self.should_close_trade(name):
                if self.close_position(name):
                    logger.info(f"🏁 {name}: INTELLIGENT POSITION CLOSED")
            
        except Exception as e:
            logger.error(f"❌ {name}: Intelligent analysis error - {e}")
    
    def run_intelligent_trading(self):
        """Main intelligent trading loop with multi-source data integration"""
        logger.info("🧠 STARTING INTELLIGENT MULTI-SOURCE TRADING BOT")
        logger.info(f"📊 Monitoring {len(self.instruments)} volatile instruments with AI analysis")
        logger.info(f"🔗 Integrating: News, Economic Calendar, Correlations, Sentiment")
        logger.info(f"⚡ Enhanced analysis interval: {self.analysis_interval} seconds")
        logger.info(f"🎯 Multi-factor threshold: 0.6 (vs simple 0.2% price trend)")
        logger.info(f"📝 Press Ctrl+C to stop gracefully")
        
        if not self.authenticate():
            logger.error("❌ Authentication failed")
            return
        
        status_counter = 0
        external_data_counter = 0
        
        try:
            while self.running and not self.stop_signal_received:
                start_cycle = time.time()
                
                # Update external data every 10 cycles (15 seconds)
                if external_data_counter >= 10:
                    asyncio.run(self.update_external_data())
                    external_data_counter = 0
                else:
                    external_data_counter += 1
                
                # Analyze all instruments with intelligent multi-factor approach
                with ThreadPoolExecutor(max_workers=len(self.instruments)) as executor:
                    futures = [
                        executor.submit(self.analyze_instrument_intelligent, name)
                        for name in self.instruments.keys()
                    ]
                    
                    for future in as_completed(futures):
                        try:
                            future.result()
                        except Exception as e:
                            logger.error(f"❌ Intelligent analysis error: {e}")
                
                # Enhanced status every 30 seconds
                status_counter += 1
                if status_counter >= (30 / self.analysis_interval):
                    self.print_enhanced_status_summary()
                    status_counter = 0
                
                # Precise timing
                cycle_time = time.time() - start_cycle
                sleep_time = max(0, self.analysis_interval - cycle_time)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("\n🛑 KeyboardInterrupt received")
        
        finally:
            logger.info("🔄 Intelligent bot shutdown initiated...")
            
            # Close remaining positions
            for name, instrument in self.instruments.items():
                if instrument['active_position']:
                    logger.info(f"🔄 Closing remaining position: {name}")
                    self.close_position(name)
                    time.sleep(1)
            
            self.print_enhanced_status_summary()
            logger.info("\n🏁 INTELLIGENT TRADING BOT SHUTDOWN COMPLETE")
            logger.info(f"🧠 Multi-factor analysis results logged to intelligent_trades CSV")
            logger.info(f"💰 Final Session Profit: {self.total_session_profit:+.4f}%")

def main():
    bot = IntelligentTradingBot()
    bot.run_intelligent_trading()

if __name__ == "__main__":
    main()