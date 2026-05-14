#!/usr/bin/env python3
"""
Real-time Volatile Instrument Trading Bot
Analyzes top volatile instruments, detects trends, opens profitable trades, closes immediately on profit
"""

import requests
import json
import time
import logging
import threading
import csv
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import deque
import statistics
import signal
import sys

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('realtime_trading_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RealtimeVolatileTrader:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        
        # TOP 5 MOST VOLATILE INSTRUMENTS (from comprehensive analysis)
        self.instruments = {
            'EUR/JPY': {
                'epic': 'CS.D.EURJPY.TODAY.IP',
                'score': 93.2,
                'volatility': 96.5,
                'price_history': deque(maxlen=20),  # Last 20 price points
                'trend_data': deque(maxlen=10),     # Last 10 trend calculations
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0
            },
            'EUR/GBP': {
                'epic': 'CS.D.EURGBP.TODAY.IP',
                'score': 91.9,
                'volatility': 92.9,
                'price_history': deque(maxlen=20),
                'trend_data': deque(maxlen=10),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0
            },
            'EUR/USD': {
                'epic': 'CS.D.EURUSD.TODAY.IP',
                'score': 84.9,
                'volatility': 76.1,
                'price_history': deque(maxlen=20),
                'trend_data': deque(maxlen=10),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0
            },
            'GBP/USD': {
                'epic': 'CS.D.GBPUSD.TODAY.IP',
                'score': 84.8,
                'volatility': 76.6,
                'price_history': deque(maxlen=20),
                'trend_data': deque(maxlen=10),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0
            },
            'USD/JPY': {
                'epic': 'CS.D.USDJPY.TODAY.IP',
                'score': 84.4,
                'volatility': 75.7,
                'price_history': deque(maxlen=20),
                'trend_data': deque(maxlen=10),
                'active_position': None,
                'profit_history': [],
                'total_profit': 0,
                'trades_count': 0,
                'win_rate': 0
            }
        }
        
        # Trading settings
        self.trend_threshold = 0.002  # 0.2% minimum trend to trade
        self.profit_threshold = 0.001  # 0.1% minimum profit to close
        self.max_hold_time = 30  # Maximum seconds to hold position
        self.analysis_interval = 2  # Seconds between price analysis
        
        # Profit tracking
        self.total_session_profit = 0
        self.total_trades = 0
        self.profitable_trades = 0
        self.session_start_time = datetime.now()
        
        # Control flags
        self.running = True
        self.stop_signal_received = False
        
        # Setup signal handler for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully"""
        logger.info("\n🛑 STOP SIGNAL RECEIVED - Initiating graceful shutdown...")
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
    
    def analyze_trend(self, name, price_data):
        """Analyze trend over last 10 seconds of price data"""
        instrument = self.instruments[name]
        
        if len(instrument['price_history']) < 5:  # Need minimum data points
            return {'trend': 'INSUFFICIENT_DATA', 'strength': 0, 'direction': 'NONE'}
        
        # Get recent prices (last 10 seconds worth)
        recent_prices = list(instrument['price_history'])[-10:]
        
        if len(recent_prices) < 3:
            return {'trend': 'INSUFFICIENT_DATA', 'strength': 0, 'direction': 'NONE'}
        
        # Calculate trend using linear regression approach
        prices = [p['mid'] for p in recent_prices]
        timestamps = [(p['timestamp'] - recent_prices[0]['timestamp']).total_seconds() for p in recent_prices]
        
        # Simple trend calculation
        first_price = prices[0]
        last_price = prices[-1]
        price_change = (last_price - first_price) / first_price
        
        # Calculate volatility
        if len(prices) > 1:
            volatility = statistics.stdev(prices) / statistics.mean(prices)
        else:
            volatility = 0
        
        # Trend strength based on consistent direction
        positive_moves = 0
        negative_moves = 0
        
        for i in range(1, len(prices)):
            if prices[i] > prices[i-1]:
                positive_moves += 1
            elif prices[i] < prices[i-1]:
                negative_moves += 1
        
        # Determine trend
        trend_strength = abs(price_change)
        
        if price_change > self.trend_threshold and positive_moves >= len(prices) * 0.6:
            trend_direction = 'UP'
            confidence = (positive_moves / (len(prices) - 1)) * (trend_strength / self.trend_threshold)
        elif price_change < -self.trend_threshold and negative_moves >= len(prices) * 0.6:
            trend_direction = 'DOWN'
            confidence = (negative_moves / (len(prices) - 1)) * (trend_strength / self.trend_threshold)
        else:
            trend_direction = 'SIDEWAYS'
            confidence = 0
        
        trend_data = {
            'trend': trend_direction,
            'strength': trend_strength,
            'confidence': confidence,
            'price_change': price_change,
            'volatility': volatility,
            'data_points': len(prices)
        }
        
        # Store trend data
        instrument['trend_data'].append(trend_data)
        
        return trend_data
    
    def open_position(self, name, direction='BUY'):
        """Open a position on an instrument"""
        instrument = self.instruments[name]
        epic = instrument['epic']
        
        if instrument['active_position'] is not None:
            return False  # Already have position
        
        try:
            session = requests.Session()
            headers = self.get_headers()
            
            trade_data = {
                "epic": epic,
                "expiry": "DFB",
                "direction": direction,
                "size": "0.5",  # Smaller size for testing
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
                    # Get current price for entry tracking
                    current_price_data = self.get_current_price(name, epic)
                    
                    position_info = {
                        'deal_reference': deal_ref,
                        'direction': direction,
                        'size': 0.5,
                        'entry_time': datetime.now(),
                        'entry_price': current_price_data['mid'] if current_price_data else 0,
                        'epic': epic
                    }
                    
                    instrument['active_position'] = position_info
                    
                    logger.info(f"✅ {name}: {direction} position opened - Deal: {deal_ref}")
                    return True
            
            logger.warning(f"⚠️ {name}: Failed to open position - Status: {response.status_code}")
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
            
            # Get current price to calculate profit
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
            else:  # SELL
                price_diff = entry_price - current_price
                profit_percent = (price_diff / entry_price) * 100
            
            # Close position using multiple approaches
            close_direction = "SELL" if direction == "BUY" else "BUY"
            
            # Try standard close first
            close_data = {
                "dealId": position['deal_reference'],
                "direction": close_direction,
                "size": str(size),
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL"
            }
            
            response = session.delete(f"{self.base_url}/positions/otc", json=close_data, headers=headers, timeout=15)
            
            if response.status_code not in [200, 201]:
                # Try alternative close method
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
                
                # Log trade result
                trade_result = {
                    'timestamp': datetime.now(),
                    'instrument': name,
                    'direction': direction,
                    'entry_price': entry_price,
                    'exit_price': current_price,
                    'profit_percent': profit_percent,
                    'hold_time': hold_time,
                    'size': size,
                    'deal_reference': position['deal_reference']
                }
                
                # Update instrument stats
                instrument['active_position'] = None
                instrument['profit_history'].append(trade_result)
                instrument['total_profit'] += profit_percent
                instrument['trades_count'] += 1
                
                # Update session stats
                self.total_trades += 1
                self.total_session_profit += profit_percent
                
                if profit_percent > 0:
                    self.profitable_trades += 1
                
                # Calculate win rate
                instrument['win_rate'] = (len([p for p in instrument['profit_history'] if p['profit_percent'] > 0]) / 
                                        len(instrument['profit_history'])) * 100
                
                # Log trade
                profit_status = "PROFIT" if profit_percent > 0 else "LOSS"
                logger.info(f"💰 {name}: {profit_status} {profit_percent:+.4f}% in {hold_time:.1f}s")
                
                # Export to CSV
                self.log_trade_to_csv(trade_result)
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ {name}: Error closing position - {e}")
            return False
    
    def log_trade_to_csv(self, trade_result):
        """Log trade result to CSV file"""
        try:
            filename = f"realtime_trades_{datetime.now().strftime('%Y%m%d')}.csv"
            filepath = f"/Users/harrykhan/PycharmProjects/PythonProject/ig_instruments/{filename}"
            
            fieldnames = [
                'timestamp', 'instrument', 'direction', 'entry_price', 'exit_price',
                'profit_percent', 'hold_time', 'size', 'deal_reference'
            ]
            
            # Check if file exists
            try:
                with open(filepath, 'r'):
                    file_exists = True
            except FileNotFoundError:
                file_exists = False
            
            # Write trade data
            with open(filepath, 'a', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                if not file_exists:
                    writer.writeheader()
                
                writer.writerow(trade_result)
                
        except Exception as e:
            logger.error(f"❌ Error logging to CSV: {e}")
    
    def should_open_trade(self, name, trend_data):
        """Determine if we should open a trade based on trend analysis"""
        instrument = self.instruments[name]
        
        # Don't trade if already have position
        if instrument['active_position'] is not None:
            return False
        
        # Need strong upward trend
        if (trend_data['trend'] == 'UP' and 
            trend_data['strength'] >= self.trend_threshold and
            trend_data['confidence'] > 0.7 and
            trend_data['data_points'] >= 5):
            return True
        
        return False
    
    def should_close_trade(self, name):
        """Determine if we should close existing position"""
        instrument = self.instruments[name]
        position = instrument['active_position']
        
        if position is None:
            return False
        
        # Get current price to check profit
        current_price_data = self.get_current_price(name, instrument['epic'])
        if not current_price_data:
            return False
        
        current_price = current_price_data['mid']
        entry_price = position['entry_price']
        direction = position['direction']
        
        # Calculate current profit
        if direction == 'BUY':
            profit_percent = ((current_price - entry_price) / entry_price) * 100
        else:
            profit_percent = ((entry_price - current_price) / entry_price) * 100
        
        # Close conditions
        hold_time = (datetime.now() - position['entry_time']).total_seconds()
        
        # Close if profitable or held too long
        if profit_percent >= (self.profit_threshold * 100) or hold_time >= self.max_hold_time:
            return True
        
        # Close on significant loss (stop loss)
        if profit_percent <= -0.5:  # 0.5% stop loss
            return True
        
        return False
    
    def print_status_summary(self):
        """Print current trading status summary"""
        runtime = (datetime.now() - self.session_start_time).total_seconds()
        win_rate = (self.profitable_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        
        logger.info(f"\n{'='*80}")
        logger.info(f"🚀 REALTIME TRADING BOT STATUS - Runtime: {runtime:.0f}s")
        logger.info(f"{'='*80}")
        logger.info(f"💰 Session Profit: {self.total_session_profit:+.4f}%")
        logger.info(f"📊 Total Trades: {self.total_trades} | Win Rate: {win_rate:.1f}%")
        logger.info(f"✅ Profitable: {self.profitable_trades} | ❌ Losses: {self.total_trades - self.profitable_trades}")
        
        logger.info(f"\n📈 INSTRUMENT PERFORMANCE:")
        for name, instrument in self.instruments.items():
            position_status = "📍 ACTIVE" if instrument['active_position'] else "⭕ NONE"
            logger.info(f"  {name:10} | Profit: {instrument['total_profit']:+.4f}% | "
                       f"Trades: {instrument['trades_count']} | Win: {instrument['win_rate']:.1f}% | {position_status}")
    
    def analyze_instrument_concurrent(self, name):
        """Analyze single instrument - designed for concurrent execution"""
        try:
            # Get current price
            epic = self.instruments[name]['epic']
            price_data = self.get_current_price(name, epic)
            
            if not price_data:
                return
            
            # Store price data
            self.instruments[name]['price_history'].append(price_data)
            
            # Analyze trend
            trend_data = self.analyze_trend(name, price_data)
            
            # Check if we should open trade
            if self.should_open_trade(name, trend_data):
                if self.open_position(name, 'BUY'):
                    logger.info(f"🎯 {name}: NEW TRADE OPENED on {trend_data['trend']} trend (confidence: {trend_data['confidence']:.2f})")
            
            # Check if we should close existing trade
            elif self.should_close_trade(name):
                if self.close_position(name):
                    logger.info(f"🏁 {name}: POSITION CLOSED")
            
        except Exception as e:
            logger.error(f"❌ {name}: Analysis error - {e}")
    
    def run_realtime_trading(self):
        """Main trading loop - runs indefinitely until stopped"""
        logger.info("🚀 STARTING REALTIME VOLATILE INSTRUMENT TRADING BOT")
        logger.info(f"📊 Monitoring {len(self.instruments)} top volatile instruments")
        logger.info(f"⚡ Analysis interval: {self.analysis_interval} seconds")
        logger.info(f"🎯 Trend threshold: {self.trend_threshold*100:.2f}%")
        logger.info(f"💰 Profit threshold: {self.profit_threshold*100:.2f}%")
        logger.info(f"📝 Press Ctrl+C to stop gracefully")
        
        # Authenticate
        if not self.authenticate():
            logger.error("❌ Authentication failed - cannot start trading")
            return
        
        status_counter = 0
        
        try:
            while self.running and not self.stop_signal_received:
                start_cycle = time.time()
                
                # Analyze all instruments concurrently
                with ThreadPoolExecutor(max_workers=len(self.instruments)) as executor:
                    futures = [
                        executor.submit(self.analyze_instrument_concurrent, name)
                        for name in self.instruments.keys()
                    ]
                    
                    # Wait for all analyses to complete
                    for future in as_completed(futures):
                        try:
                            future.result()
                        except Exception as e:
                            logger.error(f"❌ Concurrent analysis error: {e}")
                
                # Print status every 30 seconds
                status_counter += 1
                if status_counter >= (30 / self.analysis_interval):
                    self.print_status_summary()
                    status_counter = 0
                
                # Wait for next analysis cycle
                cycle_time = time.time() - start_cycle
                sleep_time = max(0, self.analysis_interval - cycle_time)
                
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("\n🛑 KeyboardInterrupt received")
        
        finally:
            # Graceful shutdown
            logger.info("🔄 Initiating graceful shutdown...")
            
            # Close any open positions
            for name, instrument in self.instruments.items():
                if instrument['active_position']:
                    logger.info(f"🔄 Closing remaining position: {name}")
                    self.close_position(name)
                    time.sleep(1)  # Brief pause between closures
            
            # Final status report
            self.print_status_summary()
            
            logger.info("\n🏁 REALTIME TRADING BOT SHUTDOWN COMPLETE")
            logger.info(f"📄 All trades logged to CSV files")
            logger.info(f"💰 Final Session Profit: {self.total_session_profit:+.4f}%")

def main():
    trader = RealtimeVolatileTrader()
    trader.run_realtime_trading()

if __name__ == "__main__":
    main()