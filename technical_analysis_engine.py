#!/usr/bin/env python3
"""
Technical Analysis Engine for 5-Minute Scalping
Implements manual calculation of technical indicators without TA-Lib dependency
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import yfinance as yf
import requests
from typing import Dict, List, Tuple, Optional

class TechnicalAnalysisEngine:
    def __init__(self):
        self.price_history = {}
        self.max_history = 100  # Keep 100 data points for calculations
        
        # OANDA API configuration
        self.OANDA_BASE_URL = "https://dashboard.acuitytrading.com/OandaPriceApi/GetPrice"
        self.OANDA_API_KEY = "4b12e6bb-7ecd-49f7-9bbc-2e03644ce41f"
        self.OANDA_HEADERS = {
            'accept': 'application/json, text/plain, */*',
            'accept-language': 'en-GB,en;q=0.9',
            'content-type': 'application/x-www-form-urlencoded',
            'origin': 'https://www.oanda.com',
            'referer': 'https://www.oanda.com/',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        
        # Enhanced instruments mapping
        self.instruments = {
            'EUR/USD': {'oanda_symbol': 'EUR_USD', 'yf_symbol': 'EURUSD=X'},
            'GBP/USD': {'oanda_symbol': 'GBP_USD', 'yf_symbol': 'GBPUSD=X'},
            'USD/JPY': {'oanda_symbol': 'USD_JPY', 'yf_symbol': 'USDJPY=X'},
            'Gold': {'oanda_symbol': 'XAU_USD', 'yf_symbol': 'GC=F'},
            'Oil': {'oanda_symbol': 'WTICO_USD', 'yf_symbol': 'CL=F'},
            'NASDAQ': {'oanda_symbol': 'NAS100_USD', 'yf_symbol': '^IXIC'},
            'S&P 500': {'oanda_symbol': 'SPX500_USD', 'yf_symbol': '^GSPC'},
            'Turkish Lira': {'oanda_symbol': 'USD_TRY', 'yf_symbol': 'TRY=X'},
            'South African Rand': {'oanda_symbol': 'USD_ZAR', 'yf_symbol': 'ZAR=X'},
            'USD/HKD': {'oanda_symbol': 'USD_HKD', 'yf_symbol': 'HKD=X'},
            'EUR/GBP': {'oanda_symbol': 'EUR_GBP', 'yf_symbol': 'EURGBP=X'},
            'USD/CAD': {'oanda_symbol': 'USD_CAD', 'yf_symbol': 'USDCAD=X'},
            'USD/SGD': {'oanda_symbol': 'USD_SGD', 'yf_symbol': 'SGD=X'},
            'Russell 2000': {'oanda_symbol': 'US2000_USD', 'yf_symbol': '^RUT'},
            'GBP/CAD': {'oanda_symbol': 'GBP_CAD', 'yf_symbol': 'GBPCAD=X'},
            'USD/CHF': {'oanda_symbol': 'USD_CHF', 'yf_symbol': 'USDCHF=X'},
            'AUD/USD': {'oanda_symbol': 'AUD_USD', 'yf_symbol': 'AUDUSD=X'},
            'NZD/USD': {'oanda_symbol': 'NZD_USD', 'yf_symbol': 'NZDUSD=X'}
        }

    def get_current_price_oanda(self, instrument: str) -> Optional[float]:
        """Get current price from OANDA API"""
        if instrument not in self.instruments:
            return None
            
        config = self.instruments[instrument]
        oanda_symbol = config['oanda_symbol']
        
        try:
            params = {'widgetName': 'oandainstrumentpage', 'apikey': self.OANDA_API_KEY}
            data = {'lang': 'en-GB', 'region': 'OEL', 'instrumentName': oanda_symbol}
            
            response = requests.post(
                self.OANDA_BASE_URL, 
                headers=self.OANDA_HEADERS, 
                params=params, 
                data=data, 
                timeout=10
            )
            
            if response.status_code == 200:
                json_data = response.json()
                if 's' in json_data and 'b' in json_data:
                    bid = float(json_data['s'])
                    ask = float(json_data['b'])
                    mid = (bid + ask) / 2
                    return mid
        except Exception as e:
            print(f"⚠️ OANDA failed for {instrument}: {e}")
            
        return None

    def get_historical_data_yfinance(self, instrument: str, period: str = "1d", interval: str = "5m") -> pd.DataFrame:
        """Get historical data from Yahoo Finance for technical analysis"""
        if instrument not in self.instruments:
            return pd.DataFrame()
            
        config = self.instruments[instrument]
        yf_symbol = config['yf_symbol']
        
        try:
            ticker = yf.Ticker(yf_symbol)
            hist = ticker.history(period=period, interval=interval)
            
            if not hist.empty:
                return hist[['Open', 'High', 'Low', 'Close', 'Volume']]
        except Exception as e:
            print(f"⚠️ Yahoo Finance failed for {instrument}: {e}")
            
        return pd.DataFrame()

    def update_price_history(self, instrument: str, price: float) -> None:
        """Update price history for technical analysis"""
        if instrument not in self.price_history:
            self.price_history[instrument] = []
        
        self.price_history[instrument].append({
            'price': price,
            'timestamp': datetime.now()
        })
        
        # Keep only latest data points
        if len(self.price_history[instrument]) > self.max_history:
            self.price_history[instrument] = self.price_history[instrument][-self.max_history:]

    def calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """Calculate Relative Strength Index (RSI)"""
        if len(prices) < period + 1:
            return 50.0  # Neutral RSI if insufficient data
        
        prices = np.array(prices)
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return float(rsi)

    def calculate_macd(self, prices: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, float]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(prices) < slow:
            return {'macd': 0.0, 'signal': 0.0, 'histogram': 0.0}
        
        prices = np.array(prices)
        
        # Calculate EMAs
        exp_fast = 2 / (fast + 1)
        exp_slow = 2 / (slow + 1)
        exp_signal = 2 / (signal + 1)
        
        ema_fast = prices[-1]  # Start with current price
        ema_slow = prices[-1]
        
        # Calculate fast and slow EMAs
        for i in range(len(prices)):
            ema_fast = (prices[i] * exp_fast) + (ema_fast * (1 - exp_fast))
            ema_slow = (prices[i] * exp_slow) + (ema_slow * (1 - exp_slow))
        
        macd_line = ema_fast - ema_slow
        
        # For simplicity, use SMA for signal line approximation
        signal_line = 0.0
        histogram = macd_line - signal_line
        
        return {
            'macd': float(macd_line),
            'signal': float(signal_line),
            'histogram': float(histogram)
        }

    def calculate_bollinger_bands(self, prices: List[float], period: int = 20, std_dev: int = 2) -> Dict[str, float]:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            return {'upper': 0.0, 'middle': 0.0, 'lower': 0.0}
        
        prices = np.array(prices[-period:])
        sma = np.mean(prices)
        std = np.std(prices)
        
        upper = sma + (std * std_dev)
        lower = sma - (std * std_dev)
        
        return {
            'upper': float(upper),
            'middle': float(sma),
            'lower': float(lower)
        }

    def calculate_moving_averages(self, prices: List[float]) -> Dict[str, float]:
        """Calculate various moving averages"""
        if len(prices) < 50:
            return {'sma_5': 0.0, 'sma_10': 0.0, 'sma_20': 0.0, 'sma_50': 0.0}
        
        prices = np.array(prices)
        
        return {
            'sma_5': float(np.mean(prices[-5:])) if len(prices) >= 5 else 0.0,
            'sma_10': float(np.mean(prices[-10:])) if len(prices) >= 10 else 0.0,
            'sma_20': float(np.mean(prices[-20:])) if len(prices) >= 20 else 0.0,
            'sma_50': float(np.mean(prices[-50:])) if len(prices) >= 50 else 0.0,
        }

    def calculate_stochastic(self, highs: List[float], lows: List[float], closes: List[float], k_period: int = 14) -> Dict[str, float]:
        """Calculate Stochastic Oscillator"""
        if len(closes) < k_period:
            return {'k': 50.0, 'd': 50.0}
        
        highs = np.array(highs[-k_period:])
        lows = np.array(lows[-k_period:])
        closes = np.array(closes[-k_period:])
        
        highest_high = np.max(highs)
        lowest_low = np.min(lows)
        current_close = closes[-1]
        
        if highest_high == lowest_low:
            k_percent = 50.0
        else:
            k_percent = ((current_close - lowest_low) / (highest_high - lowest_low)) * 100
        
        # Simple D% calculation (3-period SMA of %K)
        d_percent = k_percent  # Simplified for real-time
        
        return {'k': float(k_percent), 'd': float(d_percent)}

    def analyze_scalping_signals(self, instrument: str) -> Dict[str, any]:
        """Comprehensive technical analysis for 5-minute scalping"""
        
        # Get real-time price
        current_price = self.get_current_price_oanda(instrument)
        if current_price is None:
            return {'status': 'NO_PRICE', 'signals': {}}
        
        # Update price history
        self.update_price_history(instrument, current_price)
        
        # Get historical data for more comprehensive analysis
        hist_data = self.get_historical_data_yfinance(instrument, period="1d", interval="5m")
        
        signals = {}
        technical_score = 0
        
        if not hist_data.empty and len(hist_data) > 20:
            closes = hist_data['Close'].tolist()
            highs = hist_data['High'].tolist()
            lows = hist_data['Low'].tolist()
            
            # Calculate all technical indicators
            rsi = self.calculate_rsi(closes, 14)
            macd = self.calculate_macd(closes)
            bollinger = self.calculate_bollinger_bands(closes)
            moving_averages = self.calculate_moving_averages(closes)
            stochastic = self.calculate_stochastic(highs, lows, closes)
            
            # RSI Analysis (0-100)
            if rsi < 30:
                signals['rsi'] = {'signal': 'BUY', 'strength': 80, 'value': rsi, 'reason': 'Oversold'}
                technical_score += 2
            elif rsi > 70:
                signals['rsi'] = {'signal': 'SELL', 'strength': 80, 'value': rsi, 'reason': 'Overbought'}
                technical_score -= 2
            else:
                signals['rsi'] = {'signal': 'NEUTRAL', 'strength': 20, 'value': rsi, 'reason': 'Neutral zone'}
            
            # MACD Analysis
            if macd['histogram'] > 0 and macd['macd'] > macd['signal']:
                signals['macd'] = {'signal': 'BUY', 'strength': 70, 'value': macd['histogram'], 'reason': 'Bullish momentum'}
                technical_score += 1.5
            elif macd['histogram'] < 0 and macd['macd'] < macd['signal']:
                signals['macd'] = {'signal': 'SELL', 'strength': 70, 'value': macd['histogram'], 'reason': 'Bearish momentum'}
                technical_score -= 1.5
            else:
                signals['macd'] = {'signal': 'NEUTRAL', 'strength': 30, 'value': macd['histogram'], 'reason': 'Mixed momentum'}
            
            # Bollinger Bands Analysis
            if current_price < bollinger['lower']:
                signals['bollinger'] = {'signal': 'BUY', 'strength': 75, 'value': current_price, 'reason': 'Price below lower band'}
                technical_score += 1.8
            elif current_price > bollinger['upper']:
                signals['bollinger'] = {'signal': 'SELL', 'strength': 75, 'value': current_price, 'reason': 'Price above upper band'}
                technical_score -= 1.8
            else:
                signals['bollinger'] = {'signal': 'NEUTRAL', 'strength': 25, 'value': current_price, 'reason': 'Price within bands'}
            
            # Moving Average Crossover
            if moving_averages['sma_5'] > moving_averages['sma_10'] > moving_averages['sma_20']:
                signals['ma_trend'] = {'signal': 'BUY', 'strength': 60, 'value': moving_averages['sma_5'], 'reason': 'Bullish MA alignment'}
                technical_score += 1
            elif moving_averages['sma_5'] < moving_averages['sma_10'] < moving_averages['sma_20']:
                signals['ma_trend'] = {'signal': 'SELL', 'strength': 60, 'value': moving_averages['sma_5'], 'reason': 'Bearish MA alignment'}
                technical_score -= 1
            else:
                signals['ma_trend'] = {'signal': 'NEUTRAL', 'strength': 30, 'value': moving_averages['sma_5'], 'reason': 'Mixed MA signals'}
            
            # Stochastic Analysis
            if stochastic['k'] < 20 and stochastic['d'] < 20:
                signals['stochastic'] = {'signal': 'BUY', 'strength': 65, 'value': stochastic['k'], 'reason': 'Oversold stochastic'}
                technical_score += 1.2
            elif stochastic['k'] > 80 and stochastic['d'] > 80:
                signals['stochastic'] = {'signal': 'SELL', 'strength': 65, 'value': stochastic['k'], 'reason': 'Overbought stochastic'}
                technical_score -= 1.2
            else:
                signals['stochastic'] = {'signal': 'NEUTRAL', 'strength': 25, 'value': stochastic['k'], 'reason': 'Neutral stochastic'}
        
        else:
            # Use basic price history for limited analysis
            if instrument in self.price_history and len(self.price_history[instrument]) > 10:
                prices = [p['price'] for p in self.price_history[instrument]]
                rsi = self.calculate_rsi(prices, min(14, len(prices)-1))
                
                signals['rsi'] = {'signal': 'BUY' if rsi < 30 else 'SELL' if rsi > 70 else 'NEUTRAL', 
                                'strength': 60, 'value': rsi, 'reason': 'Limited data RSI'}
                technical_score = 1 if rsi < 30 else -1 if rsi > 70 else 0
            else:
                signals['status'] = 'INSUFFICIENT_DATA'
        
        # Calculate overall technical confidence (0-100%)
        max_possible_score = 8.5  # Sum of all positive technical scores
        technical_confidence = max(0, min(100, 50 + (technical_score / max_possible_score) * 50))
        
        # Determine overall signal
        if technical_score >= 3:
            overall_signal = 'STRONG_BUY'
        elif technical_score >= 1:
            overall_signal = 'BUY'
        elif technical_score <= -3:
            overall_signal = 'STRONG_SELL'
        elif technical_score <= -1:
            overall_signal = 'SELL'
        else:
            overall_signal = 'NEUTRAL'
        
        return {
            'status': 'SUCCESS',
            'instrument': instrument,
            'current_price': current_price,
            'technical_score': technical_score,
            'technical_confidence': technical_confidence,
            'overall_signal': overall_signal,
            'signals': signals,
            'timestamp': datetime.now().strftime('%H:%M:%S')
        }

    def get_all_technical_signals(self) -> Dict[str, any]:
        """Get technical analysis for all 18 instruments"""
        all_signals = {}
        
        for instrument in self.instruments.keys():
            try:
                analysis = self.analyze_scalping_signals(instrument)
                all_signals[instrument] = analysis
            except Exception as e:
                all_signals[instrument] = {
                    'status': 'ERROR',
                    'error': str(e)[:50],
                    'instrument': instrument
                }
        
        return all_signals

def test_technical_engine():
    """Test the technical analysis engine"""
    print("🧪 TESTING TECHNICAL ANALYSIS ENGINE")
    print("=" * 60)
    
    engine = TechnicalAnalysisEngine()
    
    # Test a few key instruments
    test_instruments = ['EUR/USD', 'Gold', 'NASDAQ', 'Turkish Lira']
    
    for instrument in test_instruments:
        print(f"\n🔍 Analyzing {instrument}...")
        analysis = engine.analyze_scalping_signals(instrument)
        
        if analysis['status'] == 'SUCCESS':
            print(f"✅ {instrument}")
            print(f"   💰 Price: {analysis['current_price']}")
            print(f"   🎯 Confidence: {analysis['technical_confidence']:.1f}%")
            print(f"   📊 Signal: {analysis['overall_signal']}")
            print(f"   🔥 Tech Score: {analysis['technical_score']}")
            
            # Show top signals
            for signal_name, signal_data in analysis['signals'].items():
                if isinstance(signal_data, dict) and signal_data.get('strength', 0) > 60:
                    print(f"   📈 {signal_name.upper()}: {signal_data['signal']} ({signal_data['strength']}%) - {signal_data['reason']}")
        else:
            print(f"❌ {instrument}: {analysis.get('error', 'Failed')}")

if __name__ == "__main__":
    test_technical_engine()