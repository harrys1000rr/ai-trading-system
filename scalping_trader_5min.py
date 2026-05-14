#!/usr/bin/env python3
"""
5-Minute Scalping Trading System
Ultra-fast trading with 5-minute maximum hold time
Focus: Quick profits with immediate exit strategy
"""

import requests
import json
import time
import threading
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from collections import deque
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ScalpingTrader5Min:
    def __init__(self):
        # IG Markets API credentials
        self.api_key = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.username = "HARRY8830"
        self.password = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Trading session
        self.session = None
        self.running = False
        
        # 5-minute scalping parameters
        self.trade_size = 0.5  # Smaller size for quick scalping
        self.max_hold_time = 300  # 5 minutes in seconds
        self.profit_target_pips = 3  # Very tight profit target
        self.stop_loss_pips = 2  # Tight stop loss
        self.min_confidence = 0.80  # Only trade if confidence is above 80%
        
        # Price data storage (last 10 minutes for momentum)
        self.price_history = {
            'EUR/USD': deque(maxlen=600),  # 10 minutes of 1-second data
            'GBP/USD': deque(maxlen=600),
            'USD/JPY': deque(maxlen=600),
            'EUR/JPY': deque(maxlen=600),
            'GBP/JPY': deque(maxlen=600)
        }
        
        # Active positions with timestamp tracking
        self.active_positions = {}
        self.position_lock = threading.Lock()
        
        # OANDA API for historical data
        self.oanda_api_key = "4b12e6bb-7ecd-49f7-9bbc-2e03644ce41f"
        self.oanda_base_url = "https://api-fxtrade.oanda.com"
        
        # Trading statistics
        self.stats = {
            'total_trades': 0,
            'successful_trades': 0,
            'total_profit': 0.0,
            'avg_hold_time': 0.0,
            'start_time': datetime.now()
        }

    def authenticate(self):
        """Authenticate with IG Markets API"""
        try:
            auth_data = {
                'identifier': self.username,
                'password': self.password
            }
            
            self.session = requests.Session()
            self.session.headers.update({
                'X-IG-API-KEY': self.api_key,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Version': '2'
            })
            
            response = self.session.post(f'{self.base_url}/session', json=auth_data, timeout=10)
            
            if response.status_code == 200:
                # Update session headers with tokens
                self.session.headers.update({
                    'CST': response.headers.get('CST'),
                    'X-SECURITY-TOKEN': response.headers.get('X-SECURITY-TOKEN')
                })
                logger.info("✅ IG Markets authentication successful")
                return True
            else:
                logger.error(f"❌ Authentication failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Authentication error: {e}")
            return False

    def fetch_yfinance_history(self, instrument, count=50):
        """Fetch historical price data from yfinance to populate price history immediately"""
        try:
            import yfinance as yf
            
            # Convert instrument format for yfinance (EUR/USD -> EURUSD=X)
            yf_symbol = instrument.replace('/', '') + '=X'
            
            # Fetch recent 1-minute data
            ticker = yf.Ticker(yf_symbol)
            hist = ticker.history(period="1d", interval="1m")
            
            if len(hist) > 0:
                # Take last 50 data points
                recent_data = hist.tail(count)
                
                # Populate price history with historical data
                for index, row in recent_data.iterrows():
                    mid_price = float(row['Close'])
                    timestamp = index.isoformat()
                    
                    # Add to price history
                    self.price_history[instrument].append({
                        'timestamp': timestamp,
                        'price': mid_price
                    })
                
                logger.info(f"📊 Loaded {len(recent_data)} historical data points for {instrument}")
                return True
            else:
                logger.warning(f"⚠️  No yfinance data available for {instrument}")
                return False
                
        except Exception as e:
            logger.error(f"❌ yfinance history fetch error for {instrument}: {e}")
            return False

    def preload_historical_data(self):
        """Preload historical data for all instruments from yfinance"""
        logger.info("🔄 Preloading historical price data from yfinance...")
        
        for instrument in self.price_history.keys():
            self.fetch_yfinance_history(instrument)
            time.sleep(0.1)  # Small delay between requests
        
        logger.info("✅ Historical data preloading complete")

    def get_current_price(self, instrument):
        """Get current market price for instrument using OANDA API"""
        try:
            import requests
            
            base_url = "https://dashboard.acuitytrading.com/OandaPriceApi/GetPrice"
            api_key = "4b12e6bb-7ecd-49f7-9bbc-2e03644ce41f"
            
            headers = {
                'accept': 'application/json, text/plain, */*',
                'accept-language': 'en-GB,en;q=0.9',
                'content-type': 'application/x-www-form-urlencoded',
                'origin': 'https://www.oanda.com',
                'referer': 'https://www.oanda.com/',
                'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            }
            
            params = {
                'widgetName': 'oandainstrumentpage',
                'apikey': api_key
            }
            
            # Convert instrument format (EUR/USD -> EUR_USD)
            oanda_instrument = instrument.replace('/', '_')
            
            data = {
                'lang': 'en-GB',
                'region': 'OEL',
                'instrumentName': oanda_instrument
            }
            
            response = requests.post(
                base_url,
                headers=headers,
                params=params,
                data=data,
                timeout=5
            )
            
            if response.status_code == 200:
                price_data = response.json()
                if price_data and 'b' in price_data and 's' in price_data:
                    bid = float(price_data['b'])  # OANDA uses 'b' for bid
                    ask = float(price_data['s'])  # OANDA uses 's' for sell/ask
                    mid_price = (bid + ask) / 2
                    return mid_price, bid, ask
                    
        except Exception as e:
            logger.error(f"Error getting OANDA price for {instrument}: {e}")
        return None, None, None

    def calculate_momentum_score(self, instrument):
        """Calculate momentum score for 5-minute scalping"""
        history = self.price_history[instrument]
        if len(history) < 60:  # Need at least 1 minute of data
            return 0.0
            
        prices = np.array([p['price'] for p in history])
        
        # Short-term momentum (last 30 seconds)
        if len(prices) >= 30:
            short_momentum = (prices[-1] - prices[-30]) / prices[-30] * 10000  # In pips
        else:
            short_momentum = 0
            
        # Medium-term momentum (last 2 minutes)
        if len(prices) >= 120:
            medium_momentum = (prices[-1] - prices[-120]) / prices[-120] * 10000
        else:
            medium_momentum = 0
            
        # Volatility check (need movement for scalping)
        recent_volatility = np.std(prices[-60:]) * 10000 if len(prices) >= 60 else 0
        
        # Momentum acceleration
        if len(prices) >= 60:
            momentum_change = short_momentum - ((prices[-30] - prices[-60]) / prices[-60] * 10000)
        else:
            momentum_change = 0
            
        # Combine factors for scalping score
        momentum_score = (
            short_momentum * 0.4 +  # Recent momentum (most important)
            medium_momentum * 0.3 +  # Trend direction
            momentum_change * 0.2 +  # Acceleration
            min(recent_volatility, 5) * 0.1  # Volatility boost (capped)
        )
        
        return momentum_score / 10  # Normalize

    def analyze_scalping_opportunity(self, instrument, current_price):
        """Analyze if there's a 5-minute scalping opportunity"""
        try:
            momentum = self.calculate_momentum_score(instrument)
            
            # Price action analysis
            history = self.price_history[instrument]
            if len(history) < 5:
                analysis = {'confidence': 0, 'direction': None, 'reason': 'Insufficient data - need 5+ price points', 'momentum': 0, 'volatility': 0, 'trend_pips': 0}
                self.log_analysis(instrument, current_price, analysis)
                return analysis
            
            recent_prices = [p['price'] for p in list(history)[-30:]]
            price_trend = (recent_prices[-1] - recent_prices[0]) / recent_prices[0] * 10000
            
            # Volatility check - need movement for scalping
            volatility = np.std(recent_prices) * 10000
            if volatility < 0.5:  # Less than 0.5 pips volatility
                analysis = {'confidence': 0, 'direction': None, 'reason': f'Low volatility ({volatility:.2f} pips) - need >0.5 pips', 'momentum': momentum, 'volatility': volatility, 'trend_pips': price_trend}
                self.log_analysis(instrument, current_price, analysis)
                return analysis
            
            # Support/resistance levels (simple)
            recent_high = max(recent_prices)
            recent_low = min(recent_prices)
            price_position = (current_price - recent_low) / (recent_high - recent_low) if recent_high != recent_low else 0.5
            
            # Determine direction and confidence
            direction = None
            confidence = 0
            reason = ""
            
            # Strong upward momentum
            if momentum > 0.3 and price_trend > 1 and price_position < 0.8:
                direction = 'BUY'
                confidence = min(0.9, 0.6 + momentum * 0.5)
                reason = f"🚀 Strong upward momentum: {momentum:.3f}, trend: {price_trend:.1f} pips"
                
            # Strong downward momentum  
            elif momentum < -0.3 and price_trend < -1 and price_position > 0.2:
                direction = 'SELL'
                confidence = min(0.9, 0.6 + abs(momentum) * 0.5)
                reason = f"🔻 Strong downward momentum: {momentum:.3f}, trend: {price_trend:.1f} pips"
                
            # Breakout opportunity
            elif volatility > 2 and abs(momentum) > 0.2:
                if momentum > 0 and current_price > recent_high * 0.999:
                    direction = 'BUY'
                    confidence = 0.7
                    reason = f"📈 Breakout above resistance, momentum: {momentum:.3f}"
                elif momentum < 0 and current_price < recent_low * 1.001:
                    direction = 'SELL'
                    confidence = 0.7
                    reason = f"📉 Breakdown below support, momentum: {momentum:.3f}"
            
            # If no trade conditions met, explain why
            if not direction:
                conditions = []
                if abs(momentum) <= 0.3:
                    conditions.append(f"momentum too weak ({momentum:.3f}, need >0.3)")
                if abs(price_trend) <= 1:
                    conditions.append(f"trend too small ({price_trend:.1f} pips, need >1)")
                if confidence < self.min_confidence:
                    conditions.append(f"confidence too low ({confidence:.1%}, need >{self.min_confidence:.1%})")
                
                reason = f"❌ No entry: " + "; ".join(conditions) if conditions else f"❌ Conditions not met - momentum: {momentum:.3f}, trend: {price_trend:.1f}p, vol: {volatility:.2f}p"
            
            analysis = {
                'confidence': confidence,
                'direction': direction,
                'reason': reason,
                'momentum': momentum,
                'volatility': volatility,
                'trend_pips': price_trend,
                'price_position': price_position,
                'recent_high': recent_high,
                'recent_low': recent_low
            }
            
            # Log analysis for dashboard
            self.log_analysis(instrument, current_price, analysis)
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing {instrument}: {e}")
            analysis = {'confidence': 0, 'direction': None, 'reason': f'Analysis error: {e}', 'momentum': 0, 'volatility': 0, 'trend_pips': 0}
            self.log_analysis(instrument, current_price, analysis)
            return analysis
            
    def log_analysis(self, instrument, price, analysis):
        """Log real-time analysis for dashboard display"""
        try:
            analysis_log = {
                "timestamp": datetime.now().isoformat(),
                "instrument": instrument,
                "price": price,
                "analysis": analysis
            }
            
            # Read existing analysis log
            try:
                with open("realtime_analysis.json", "r") as f:
                    analyses = json.load(f)
            except:
                analyses = []
            
            # Add new analysis
            analyses.append(analysis_log)
            
            # Keep only last 50 analyses (last ~1 minute with 5 instruments)
            if len(analyses) > 50:
                analyses = analyses[-50:]
            
            # Write back to file
            with open("realtime_analysis.json", "w") as f:
                json.dump(analyses, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error logging analysis: {e}")

    def place_scalping_trade(self, instrument, direction, analysis):
        """Place a 5-minute scalping trade with tight stops"""
        try:
            # Get current prices
            mid_price, bid, ask = self.get_current_price(instrument)
            if not mid_price:
                return False
            
            # Calculate pip value based on instrument
            if 'JPY' in instrument:
                pip_value = 0.01
            else:
                pip_value = 0.0001
            
            # Set entry price and stops
            if direction == 'BUY':
                entry_price = ask
                stop_loss = entry_price - (self.stop_loss_pips * pip_value)
                take_profit = entry_price + (self.profit_target_pips * pip_value)
            else:
                entry_price = bid
                stop_loss = entry_price + (self.stop_loss_pips * pip_value)
                take_profit = entry_price - (self.profit_target_pips * pip_value)
            
            # Trade payload
            trade_data = {
                "epic": instrument,
                "orderType": "MARKET",
                "size": self.trade_size,
                "direction": direction,
                "currencyCode": "GBP",
                "guaranteedStop": False,
                "stopLevel": stop_loss,
                "limitLevel": take_profit,
                "forceOpen": True
            }
            
            # Place trade
            response = self.session.post(f'{self.base_url}/positions/otc', json=trade_data, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                deal_reference = result.get('dealReference')
                
                # Store position for 5-minute monitoring
                position_info = {
                    'instrument': instrument,
                    'direction': direction,
                    'size': self.trade_size,
                    'entry_price': entry_price,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'entry_time': datetime.now(),
                    'deal_reference': deal_reference,
                    'analysis': analysis
                }
                
                with self.position_lock:
                    self.active_positions[deal_reference] = position_info
                
                logger.info(f"✅ Scalping trade placed: {instrument} {direction} {self.trade_size} @ {entry_price:.5f}")
                logger.info(f"   Stop: {stop_loss:.5f}, Target: {take_profit:.5f}")
                logger.info(f"   Reason: {analysis['reason']}")
                
                # Log trade
                self.log_trade(position_info)
                return True
            else:
                logger.error(f"❌ Trade failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error placing trade: {e}")
            return False

    def monitor_positions(self):
        """Monitor active positions for 5-minute exits"""
        while self.running:
            try:
                current_time = datetime.now()
                positions_to_close = []
                
                with self.position_lock:
                    for deal_ref, position in self.active_positions.items():
                        hold_time = (current_time - position['entry_time']).total_seconds()
                        
                        # Force close after 5 minutes
                        if hold_time >= self.max_hold_time:
                            positions_to_close.append((deal_ref, position, "5-minute limit reached"))
                            
                        # Check for manual profit/loss conditions
                        elif hold_time >= 30:  # After 30 seconds, check conditions
                            current_price, bid, ask = self.get_current_price(position['instrument'])
                            if current_price:
                                # Calculate current P&L
                                if position['direction'] == 'BUY':
                                    pnl = (bid - position['entry_price']) * 10000  # In pips
                                else:
                                    pnl = (position['entry_price'] - ask) * 10000
                                
                                # Close if target reached or stop hit
                                if pnl >= self.profit_target_pips:
                                    positions_to_close.append((deal_ref, position, f"Profit target hit: {pnl:.1f} pips"))
                                elif pnl <= -self.stop_loss_pips:
                                    positions_to_close.append((deal_ref, position, f"Stop loss hit: {pnl:.1f} pips"))
                
                # Close positions
                for deal_ref, position, reason in positions_to_close:
                    self.close_position(deal_ref, position, reason)
                
                time.sleep(2)  # Check every 2 seconds
                
            except Exception as e:
                logger.error(f"Error monitoring positions: {e}")
                time.sleep(5)

    def close_position(self, deal_ref, position, reason):
        """Close a specific position"""
        try:
            # Close trade
            close_data = {
                "_method": "DELETE",
                "orderType": "MARKET",
                "size": position['size']
            }
            
            response = self.session.post(f"{self.base_url}/positions/{deal_ref}", json=close_data, timeout=10)
            
            if response.status_code == 200:
                hold_time = (datetime.now() - position['entry_time']).total_seconds()
                
                # Update statistics
                self.stats['total_trades'] += 1
                self.stats['avg_hold_time'] = (
                    (self.stats['avg_hold_time'] * (self.stats['total_trades'] - 1) + hold_time) 
                    / self.stats['total_trades']
                )
                
                with self.position_lock:
                    del self.active_positions[deal_ref]
                
                logger.info(f"✅ Position closed: {position['instrument']} after {hold_time:.1f}s")
                logger.info(f"   Reason: {reason}")
                
            else:
                logger.error(f"❌ Failed to close position: {response.text}")
                
        except Exception as e:
            logger.error(f"❌ Error closing position: {e}")

    def log_trade(self, position):
        """Log trade to file"""
        try:
            trade_log = {
                "timestamp": position['entry_time'].isoformat(),
                "instrument": position['instrument'],
                "direction": position['direction'],
                "size": position['size'],
                "entry_price": position['entry_price'],
                "reason": position['analysis']['reason'],
                "confidence": position['analysis']['confidence'],
                "momentum": position['analysis']['momentum'],
                "max_hold_time": "5 minutes"
            }
            
            # Append to trade log
            try:
                with open("trade_log.json", "r") as f:
                    trades = json.load(f)
            except:
                trades = []
            
            trades.append(trade_log)
            
            # Keep only last 100 trades
            if len(trades) > 100:
                trades = trades[-100:]
            
            with open("trade_log.json", "w") as f:
                json.dump(trades, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error logging trade: {e}")

    def update_price_data(self, instrument, price):
        """Update price history for momentum calculation"""
        price_point = {
            'timestamp': datetime.now().isoformat(),
            'price': price
        }
        self.price_history[instrument].append(price_point)

    def run_scalping_system(self):
        """Main scalping trading loop"""
        if not self.authenticate():
            return
        
        # Preload historical data from OANDA
        self.preload_historical_data()
        
        self.running = True
        
        # Start position monitoring thread
        monitor_thread = threading.Thread(target=self.monitor_positions)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        logger.info("🚀 5-Minute Scalping System Started")
        logger.info(f"   Trade size: {self.trade_size}")
        logger.info(f"   Max hold time: {self.max_hold_time} seconds")
        logger.info(f"   Profit target: {self.profit_target_pips} pips")
        logger.info(f"   Stop loss: {self.stop_loss_pips} pips")
        
        instruments = ['EUR/USD', 'GBP/USD', 'USD/JPY', 'EUR/JPY', 'GBP/JPY']
        
        try:
            while self.running:
                for instrument in instruments:
                    try:
                        # Get current price
                        mid_price, bid, ask = self.get_current_price(instrument)
                        if not mid_price:
                            continue
                        
                        # Update price history
                        self.update_price_data(instrument, mid_price)
                        
                        # Skip if already have position in this instrument
                        has_position = any(pos['instrument'] == instrument 
                                         for pos in self.active_positions.values())
                        if has_position:
                            continue
                        
                        # Analyze scalping opportunity
                        analysis = self.analyze_scalping_opportunity(instrument, mid_price)
                        
                        # Place trade if confidence is high enough
                        if analysis['confidence'] >= self.min_confidence and analysis['direction']:
                            self.place_scalping_trade(instrument, analysis['direction'], analysis)
                            time.sleep(2)  # Brief pause after trade
                    
                    except Exception as e:
                        logger.error(f"Error processing {instrument}: {e}")
                
                # Print status
                if len(self.active_positions) > 0:
                    logger.info(f"📊 Active positions: {len(self.active_positions)}")
                    for deal_ref, pos in self.active_positions.items():
                        hold_time = (datetime.now() - pos['entry_time']).total_seconds()
                        logger.info(f"   {pos['instrument']} {pos['direction']} - {hold_time:.1f}s")
                
                time.sleep(1)  # 1-second analysis cycle
                
        except KeyboardInterrupt:
            logger.info("🛑 Scalping system stopping...")
            self.running = False
            
            # Close all positions
            logger.info("Closing all active positions...")
            for deal_ref, position in list(self.active_positions.items()):
                self.close_position(deal_ref, position, "System shutdown")
            
            # Print final statistics
            runtime = (datetime.now() - self.stats['start_time']).total_seconds()
            logger.info("📈 SCALPING SESSION COMPLETE")
            logger.info(f"   Runtime: {runtime:.1f} seconds")
            logger.info(f"   Total trades: {self.stats['total_trades']}")
            logger.info(f"   Success rate: {(self.stats['successful_trades']/max(self.stats['total_trades'],1)*100):.1f}%")
            logger.info(f"   Average hold time: {self.stats['avg_hold_time']:.1f} seconds")

if __name__ == "__main__":
    trader = ScalpingTrader5Min()
    trader.run_scalping_system()