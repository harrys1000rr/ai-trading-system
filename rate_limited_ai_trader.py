#!/usr/bin/env python3
"""
Rate-Limited Adaptive AI Trading System
Intelligent trading with proper rate limiting to avoid API restrictions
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
import random

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('rate_limited_ai_trader.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RateLimitedAITrader:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        self.auth_lock = threading.Lock()
        
        # Rate limiting controls
        self.last_api_call = 0
        self.min_api_interval = 2.0  # Minimum 2 seconds between API calls
        self.api_call_lock = threading.Lock()
        self.rate_limit_backoff = 1.0  # Current backoff multiplier
        self.max_backoff = 60.0  # Max 60 seconds backoff
        
        # TOP 5 MOST VOLATILE INSTRUMENTS (from comprehensive analysis)
        self.instruments = {
            'EUR/JPY': {
                'epic': 'CS.D.EURJPY.TODAY.IP',
                'score': 93.2,
                'volatility': 85.4,
                'category': 'Forex Major Cross',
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
            'EUR/GBP': {
                'epic': 'CS.D.EURGBP.TODAY.IP',
                'score': 91.9,
                'volatility': 82.7,
                'category': 'Forex Major Cross',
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
            'EUR/USD': {
                'epic': 'CS.D.EURUSD.TODAY.IP',
                'score': 84.9,
                'volatility': 75.3,
                'category': 'Forex Major',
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
            'GBP/USD': {
                'epic': 'CS.D.GBPUSD.TODAY.IP',
                'score': 84.8,
                'volatility': 79.1,
                'category': 'Forex Major',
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
            'USD/JPY': {
                'epic': 'CS.D.USDJPY.TODAY.IP',
                'score': 84.4,
                'volatility': 77.8,
                'category': 'Forex Major',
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
        
        # AI Learning system
        self.global_patterns = {
            'successful_entry_conditions': [],
            'failed_entry_conditions': [],
            'optimal_hold_times': [],
            'market_correlation_patterns': []
        }
        
        # Multi-source data cache
        self.external_data_cache = {
            'news_sentiment': {},
            'correlation_data': {},
            'economic_events': [],
            'last_updated': datetime.now() - timedelta(hours=1)
        }
        
        # Trading session data
        self.session_data = {
            'start_time': datetime.now(),
            'total_trades': 0,
            'successful_trades': 0,
            'total_profit': 0.0,
            'active_positions': {},
            'analysis_cycles': 0
        }
    
    def rate_limited_api_call(self, func, *args, **kwargs):
        """Execute API call with intelligent rate limiting"""
        with self.api_call_lock:
            # Calculate time since last API call
            current_time = time.time()
            time_since_last = current_time - self.last_api_call
            
            # Apply rate limiting with current backoff
            required_wait = self.min_api_interval * self.rate_limit_backoff
            
            if time_since_last < required_wait:
                wait_time = required_wait - time_since_last
                logger.info(f"⏳ Rate limiting: waiting {wait_time:.1f}s (backoff: {self.rate_limit_backoff:.1f}x)")
                time.sleep(wait_time)
            
            # Update last call time
            self.last_api_call = time.time()
            
            try:
                # Execute the API call
                result = func(*args, **kwargs)
                
                # If successful, gradually reduce backoff
                if hasattr(result, 'status_code') and result.status_code == 200:
                    self.rate_limit_backoff = max(1.0, self.rate_limit_backoff * 0.9)
                elif hasattr(result, 'status_code') and result.status_code == 429:
                    # Rate limited - increase backoff exponentially
                    self.rate_limit_backoff = min(self.max_backoff, self.rate_limit_backoff * 2.0)
                    logger.warning(f"🚫 Rate limited! Increasing backoff to {self.rate_limit_backoff:.1f}x")
                
                return result
                
            except requests.exceptions.RequestException as e:
                if "429" in str(e) or "rate" in str(e).lower():
                    self.rate_limit_backoff = min(self.max_backoff, self.rate_limit_backoff * 2.0)
                    logger.warning(f"🚫 Rate limit exception! Backoff: {self.rate_limit_backoff:.1f}x")
                raise e
    
    def authenticate(self):
        """Authenticate with rate limiting"""
        logger.info("🔐 Authenticating with rate limiting...")
        
        headers = {
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2'
        }
        
        auth_data = {"identifier": self.USERNAME, "password": self.PASSWORD}
        
        try:
            session = requests.Session()
            response = self.rate_limited_api_call(
                session.post, 
                f"{self.base_url}/session", 
                json=auth_data, 
                headers=headers, 
                timeout=20
            )
            
            if response.status_code == 200:
                self.cst_token = response.headers.get('CST')
                self.security_token = response.headers.get('X-SECURITY-TOKEN')
                logger.info(f"✅ Authentication successful (backoff: {self.rate_limit_backoff:.1f}x)")
                return True
            else:
                logger.error(f"❌ Authentication failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Authentication exception: {e}")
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
    
    def get_price_data(self, name: str, epic: str) -> Optional[Dict]:
        """Get current price data with rate limiting"""
        try:
            session = requests.Session()
            headers = self.get_headers()
            
            response = self.rate_limited_api_call(
                session.get,
                f"{self.base_url}/markets/{epic}",
                headers=headers,
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                snapshot = data.get('snapshot', {})
                
                # Handle different price data formats
                bid = snapshot.get('bid')
                offer = snapshot.get('offer')
                mid = snapshot.get('mid')
                
                if bid is not None and offer is not None:
                    current_price = (bid + offer) / 2
                elif mid is not None:
                    current_price = mid
                else:
                    logger.warning(f"⚠️  {name}: No valid price data")
                    return None
                
                return {
                    'current_price': current_price,
                    'bid': bid,
                    'offer': offer,
                    'spread': abs(offer - bid) if bid and offer else 0,
                    'market_status': snapshot.get('marketStatus', 'Unknown'),
                    'change': snapshot.get('netChange', 0),
                    'change_pct': snapshot.get('percentageChange', 0)
                }
            else:
                logger.warning(f"⚠️  {name}: Price data unavailable ({response.status_code})")
                return None
                
        except Exception as e:
            logger.error(f"❌ {name}: Price data error - {e}")
            return None
    
    def analyze_trend(self, name: str, epic: str, window_seconds: int = 10) -> Dict:
        """Analyze price trend over time window with rate limiting"""
        logger.info(f"📊 {name}: Analyzing {window_seconds}s trend...")
        
        prices = []
        timestamps = []
        start_time = time.time()
        
        # Collect price data over time window with intelligent intervals
        sample_interval = max(2.0, window_seconds / 5)  # At most 5 samples, min 2s apart
        
        while (time.time() - start_time) < window_seconds:
            price_data = self.get_price_data(name, epic)
            if price_data and price_data['current_price']:
                prices.append(price_data['current_price'])
                timestamps.append(time.time())
                logger.info(f"📈 {name}: {price_data['current_price']:.5f} ({price_data['change_pct']:+.2f}%)")
            
            if (time.time() - start_time) < window_seconds:
                time.sleep(sample_interval)
        
        if len(prices) < 2:
            logger.warning(f"⚠️  {name}: Insufficient data points for analysis")
            return {'trend': 'UNKNOWN', 'confidence': 0, 'ai_score': 0}
        
        # Calculate trend metrics
        price_change = (prices[-1] - prices[0]) / prices[0] * 100
        price_momentum = np.mean(np.diff(prices))
        price_volatility = np.std(prices) if len(prices) > 1 else 0
        
        # Determine trend direction
        upward_moves = sum(1 for i in range(1, len(prices)) if prices[i] > prices[i-1])
        confidence = (upward_moves / (len(prices) - 1)) * 100
        
        if confidence >= 70:
            trend = 'UP'
        elif confidence <= 30:
            trend = 'DOWN'
        else:
            trend = 'SIDEWAYS'
        
        # Enhanced AI scoring with multi-factor analysis
        volatility_score = min(price_volatility * 1000, 100)  # Normalize volatility
        momentum_score = abs(price_momentum) * 10000  # Amplify momentum
        change_score = abs(price_change) * 10  # Price change contribution
        
        ai_score = (confidence + volatility_score + momentum_score + change_score) / 4
        ai_score = max(0, min(100, ai_score)) / 100  # Normalize to 0-1
        
        logger.info(f"🎯 {name}: {trend} trend, {confidence:.1f}% confidence, AI score: {ai_score:.3f}")
        
        return {
            'trend': trend,
            'confidence': confidence,
            'price_change': price_change,
            'ai_score': ai_score,
            'volatility': volatility_score,
            'momentum': momentum_score,
            'sample_count': len(prices),
            'latest_price': prices[-1] if prices else 0
        }
    
    def adaptive_trade_decision(self, name: str, trend_data: Dict) -> bool:
        """Make intelligent trading decision with adaptive learning"""
        instrument = self.instruments[name]
        
        # Get performance-based adjustments
        performance_multiplier = 1.0 + (instrument['performance_metrics']['win_rate'] - 50) / 200
        confidence_multiplier = instrument['performance_metrics']['confidence_score']
        
        # Adaptive thresholds based on performance
        base_ai_threshold = 0.6
        base_confidence_threshold = 70
        
        adjusted_ai_threshold = base_ai_threshold * performance_multiplier * confidence_multiplier
        adjusted_confidence_threshold = base_confidence_threshold * confidence_multiplier
        
        # Multi-factor decision criteria
        conditions = [
            trend_data['trend'] == 'UP',
            trend_data['confidence'] >= adjusted_confidence_threshold,
            trend_data['ai_score'] > adjusted_ai_threshold,
            trend_data['volatility'] > 10,  # Minimum volatility requirement
            instrument['performance_metrics']['win_rate'] >= 30  # Don't trade if performing very poorly
        ]
        
        decision = all(conditions)
        
        logger.info(f"🤖 {name} AI Decision: {'TRADE' if decision else 'SKIP'}")
        logger.info(f"   Conditions: {sum(conditions)}/{len(conditions)} met")
        logger.info(f"   Adjusted thresholds: AI={adjusted_ai_threshold:.3f}, Conf={adjusted_confidence_threshold:.1f}")
        
        return decision
    
    def execute_trade(self, name: str, epic: str) -> Optional[Dict]:
        """Execute trade with rate limiting"""
        logger.info(f"🎯 {name}: Executing trade...")
        
        try:
            session = requests.Session()
            headers = self.get_headers()
            
            # Use proven trade format
            trade_data = {
                "epic": epic,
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
            
            response = self.rate_limited_api_call(
                session.post,
                f"{self.base_url}/positions/otc",
                json=trade_data,
                headers=headers,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                deal_ref = result.get('dealReference')
                
                if deal_ref:
                    logger.info(f"✅ {name}: Trade executed! Deal: {deal_ref}")
                    return {
                        'name': name,
                        'epic': epic,
                        'deal_reference': deal_ref,
                        'timestamp': datetime.now(),
                        'success': True
                    }
            
            logger.error(f"❌ {name}: Trade failed - {response.status_code}")
            return None
            
        except Exception as e:
            logger.error(f"❌ {name}: Trade exception - {e}")
            return None
    
    def monitor_position_for_profit(self, position_data: Dict, target_profit_pct: float = 0.1):
        """Monitor position and close when profitable"""
        name = position_data['name']
        epic = position_data['epic']
        deal_ref = position_data['deal_reference']
        entry_time = position_data['timestamp']
        
        logger.info(f"👁  {name}: Monitoring for {target_profit_pct}% profit...")
        
        max_monitor_time = 300  # 5 minutes max
        start_time = time.time()
        
        while (time.time() - start_time) < max_monitor_time:
            try:
                # Get current position status
                session = requests.Session()
                headers = self.get_headers()
                
                positions_response = self.rate_limited_api_call(
                    session.get,
                    f"{self.base_url}/positions",
                    headers=headers,
                    timeout=15
                )
                
                if positions_response.status_code == 200:
                    positions = positions_response.json().get('positions', [])
                    
                    # Find our position
                    current_position = None
                    for pos in positions:
                        if pos.get('position', {}).get('dealReference') == deal_ref:
                            current_position = pos
                            break
                    
                    if current_position:
                        profit_loss = current_position.get('position', {}).get('unrealisedPL', 0)
                        
                        if profit_loss > 0:  # Position is profitable
                            logger.info(f"💰 {name}: Position profitable! P&L: ${profit_loss:.2f}")
                            
                            # Close the position
                            close_success = self.close_position(current_position, name)
                            if close_success:
                                hold_time = (datetime.now() - entry_time).total_seconds()
                                self.update_performance_metrics(name, True, profit_loss, hold_time)
                                self.session_data['successful_trades'] += 1
                                self.session_data['total_profit'] += profit_loss
                                logger.info(f"🎉 {name}: Position closed with ${profit_loss:.2f} profit in {hold_time:.1f}s")
                                return True
                    else:
                        logger.warning(f"⚠️  {name}: Position not found, may have been closed")
                        return False
                
                time.sleep(3)  # Check every 3 seconds with rate limiting
                
            except Exception as e:
                logger.error(f"❌ {name}: Monitor error - {e}")
                time.sleep(5)
        
        logger.info(f"⏰ {name}: Monitor timeout, position may still be open")
        return False
    
    def close_position(self, position_data: Dict, name: str) -> bool:
        """Close specific position"""
        try:
            position_info = position_data.get('position', {})
            deal_id = position_info.get('dealId')
            
            if not deal_id:
                logger.error(f"❌ {name}: No deal ID for position closure")
                return False
            
            session = requests.Session()
            headers = self.get_headers()
            
            response = self.rate_limited_api_call(
                session.delete,
                f"{self.base_url}/positions/otc/{deal_id}",
                headers=headers,
                timeout=20
            )
            
            if response.status_code in [200, 204]:
                logger.info(f"✅ {name}: Position closed successfully")
                return True
            else:
                logger.error(f"❌ {name}: Position closure failed - {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ {name}: Position closure exception - {e}")
            return False
    
    def update_performance_metrics(self, name: str, success: bool, profit: float, hold_time: float):
        """Update performance metrics for adaptive learning"""
        instrument = self.instruments[name]['performance_metrics']
        
        instrument['total_trades'] += 1
        if success:
            instrument['successful_trades'] += 1
            instrument['total_profit'] += profit
        
        # Update win rate
        instrument['win_rate'] = (instrument['successful_trades'] / instrument['total_trades']) * 100
        
        # Update average hold time
        instrument['avg_hold_time'] = (instrument['avg_hold_time'] + hold_time) / 2
        
        # Update confidence score based on recent performance
        recent_success_weight = 0.7
        historical_weight = 0.3
        new_confidence = (recent_success_weight * (1.0 if success else 0.5) + 
                         historical_weight * (instrument['win_rate'] / 100))
        instrument['confidence_score'] = max(0.3, min(1.5, new_confidence))
        
        logger.info(f"📊 {name} Performance: {instrument['win_rate']:.1f}% win rate, "
                   f"${instrument['total_profit']:.2f} total profit, "
                   f"{instrument['confidence_score']:.2f} confidence")
    
    def save_session_data(self):
        """Save session performance data"""
        filename = f"ai_trading_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Instrument', 'Total_Trades', 'Win_Rate', 'Total_Profit', 'Confidence_Score'])
            
            for name, data in self.instruments.items():
                metrics = data['performance_metrics']
                writer.writerow([
                    name,
                    metrics['total_trades'],
                    f"{metrics['win_rate']:.1f}%",
                    f"${metrics['total_profit']:.2f}",
                    f"{metrics['confidence_score']:.3f}"
                ])
        
        logger.info(f"💾 Session data saved to {filename}")
    
    def run_intelligent_trading_session(self):
        """Run the main intelligent trading session with rate limiting"""
        logger.info("🚀 RATE-LIMITED ADAPTIVE AI TRADING SYSTEM")
        logger.info("=" * 70)
        logger.info("🤖 Self-improving AI focused on volatile instruments")
        logger.info("⏱  Intelligent rate limiting to prevent API restrictions")
        logger.info("📊 Real-time multi-factor analysis with adaptive thresholds")
        logger.info("=" * 70)
        
        # Authenticate
        if not self.authenticate():
            logger.error("❌ Authentication failed, cannot proceed")
            return
        
        logger.info(f"🎯 Trading instruments: {list(self.instruments.keys())}")
        logger.info(f"⚡ Analysis interval: 15 seconds (rate-limited)")
        logger.info(f"🎪 Starting continuous intelligent trading...")
        
        try:
            while True:
                self.session_data['analysis_cycles'] += 1
                cycle_start = time.time()
                
                logger.info(f"\n🔄 Analysis Cycle #{self.session_data['analysis_cycles']}")
                logger.info(f"📈 Session: {self.session_data['successful_trades']}/{self.session_data['total_trades']} successful, "
                           f"${self.session_data['total_profit']:.2f} profit")
                
                # Analyze each instrument
                for name, data in self.instruments.items():
                    try:
                        logger.info(f"\n🔍 Analyzing {name}...")
                        
                        # Get trend analysis
                        trend_data = self.analyze_trend(name, data['epic'], window_seconds=10)
                        
                        if trend_data['trend'] != 'UNKNOWN':
                            # Make AI trading decision
                            should_trade = self.adaptive_trade_decision(name, trend_data)
                            
                            if should_trade:
                                logger.info(f"🤖 {name}: AI recommends TRADE")
                                
                                # Execute trade
                                position = self.execute_trade(name, data['epic'])
                                
                                if position:
                                    self.session_data['total_trades'] += 1
                                    self.session_data['active_positions'][name] = position
                                    
                                    # Monitor position in background thread
                                    monitor_thread = threading.Thread(
                                        target=self.monitor_position_for_profit,
                                        args=(position,),
                                        daemon=True
                                    )
                                    monitor_thread.start()
                            else:
                                logger.info(f"🤖 {name}: AI recommends SKIP")
                        
                        # Small delay between instruments
                        time.sleep(1)
                        
                    except Exception as e:
                        logger.error(f"❌ {name}: Analysis error - {e}")
                        continue
                
                # Calculate cycle time and wait
                cycle_time = time.time() - cycle_start
                min_cycle_time = 15  # Minimum 15 seconds between cycles
                
                if cycle_time < min_cycle_time:
                    wait_time = min_cycle_time - cycle_time
                    logger.info(f"⏳ Cycle completed in {cycle_time:.1f}s, waiting {wait_time:.1f}s...")
                    time.sleep(wait_time)
                
                # Save session data periodically
                if self.session_data['analysis_cycles'] % 10 == 0:
                    self.save_session_data()
                    logger.info(f"📊 Performance summary after {self.session_data['analysis_cycles']} cycles")
                    
                    for name, data in self.instruments.items():
                        metrics = data['performance_metrics']
                        logger.info(f"  {name}: {metrics['win_rate']:.1f}% win rate, "
                                   f"${metrics['total_profit']:.2f} profit, "
                                   f"{metrics['confidence_score']:.2f} confidence")
        
        except KeyboardInterrupt:
            logger.info("\n🛑 Trading session stopped by user")
            self.save_session_data()
            logger.info("💾 Final session data saved")
        
        except Exception as e:
            logger.error(f"❌ Trading session error: {e}")
            self.save_session_data()

def main():
    trader = RateLimitedAITrader()
    trader.run_intelligent_trading_session()

if __name__ == "__main__":
    main()