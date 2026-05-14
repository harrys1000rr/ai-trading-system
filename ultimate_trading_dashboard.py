#!/usr/bin/env python3
"""
Ultimate Trading Dashboard - No Flicker, Auto Trading
Real data with 95% TA confidence + automatic IG paper trading
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import json
import time
import feedparser
from datetime import datetime, timedelta
import os
import requests
from textblob import TextBlob
from technical_analysis_engine import TechnicalAnalysisEngine
from enhanced_trading import execute_signal_based_trade

# Page config
st.set_page_config(
    page_title="🔥 ULTIMATE TRADING HUD",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for zero flicker
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%);
        color: #00ff88;
        font-family: 'Courier New', monospace;
    }
    .main .block-container { 
        padding: 0.5rem;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    .stHeader {display: none;}
    .element-container {margin-bottom: 0.5rem;}
    .stButton > button {
        background: rgba(0, 255, 136, 0.2);
        color: #00ff88;
        border: 1px solid #00ff88;
        border-radius: 4px;
        font-family: 'Courier New', monospace;
    }
</style>
""", unsafe_allow_html=True)

class UltimateTradingDashboard:
    def __init__(self):
        self.technical_engine = TechnicalAnalysisEngine()
        self.news_sources = [
            ('CNBC', 'https://www.cnbc.com/id/100003114/device/rss/rss.html'),
            ('MarketWatch', 'https://feeds.marketwatch.com/marketwatch/realtimeheadlines/'),
            ('Yahoo Finance', 'https://feeds.finance.yahoo.com/rss/2.0/headline')
        ]
        
        self.enhanced_instruments = {
            'EUR/USD': {'epic': 'CS.D.EURUSD.TODAY.IP', 'keywords': ['ecb', 'fed', 'euro', 'usd'], 'base_confidence': 90, 'news_multiplier': 1.5},
            'GBP/USD': {'epic': 'CS.D.GBPUSD.TODAY.IP', 'keywords': ['boe', 'brexit', 'pound'], 'base_confidence': 90, 'news_multiplier': 1.4},
            'USD/JPY': {'epic': 'CS.D.USDJPY.TODAY.IP', 'keywords': ['boj', 'yen', 'japan'], 'base_confidence': 90, 'news_multiplier': 1.3},
            'Gold': {'epic': 'CS.D.CFEGOLD.CFE.IP', 'keywords': ['gold', 'precious', 'xau'], 'base_confidence': 95, 'news_multiplier': 2.0},
            'Oil': {'epic': 'CC.D.CL.USS.IP', 'keywords': ['oil', 'crude', 'opec'], 'base_confidence': 95, 'news_multiplier': 2.2},
            'NASDAQ': {'epic': 'IX.D.NASDAQ.DAILY.IP', 'keywords': ['nasdaq', 'tech', 'apple'], 'base_confidence': 95, 'news_multiplier': 1.8}
        }
        
        if 'trading_log' not in st.session_state:
            st.session_state.trading_log = []
        if 'executed_trades' not in st.session_state:
            st.session_state.executed_trades = []
        
    def log_message(self, message, msg_type="info"):
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        color_map = {
            "news": "#ffaa00",
            "price": "#00aaff", 
            "technical": "#ff00aa",
            "signal": "#00ff88",
            "trade": "#ff4444",
            "success": "#00ff00",
            "error": "#ff0000"
        }
        
        color = color_map.get(msg_type, "#ffffff")
        log_entry = f'<span style="color: #888">[{timestamp}]</span> <span style="color: {color}; font-weight: bold">[{msg_type.upper()}]</span> {message}'
        
        st.session_state.trading_log.append(log_entry)
        if len(st.session_state.trading_log) > 50:
            st.session_state.trading_log = st.session_state.trading_log[-50:]
    
    def analyze_instruments(self):
        """Analyze all instruments and execute trades if confidence >= 75%"""
        signals = []
        
        # Get news data
        news_data = []
        for source_name, url in self.news_sources:
            try:
                self.log_message(f"📰 Fetching {source_name}...", "news")
                feed = feedparser.parse(url)
                if hasattr(feed, 'entries'):
                    for entry in feed.entries[:3]:
                        news_data.append({
                            'title': entry.title,
                            'published': getattr(entry, 'published', ''),
                            'source': source_name
                        })
            except:
                self.log_message(f"❌ {source_name} failed", "error")
        
        self.log_message(f"📊 Fetched {len(news_data)} news articles", "news")
        
        # Analyze each instrument
        for instrument, config in self.enhanced_instruments.items():
            try:
                self.log_message(f"💰 Analyzing {instrument}...", "price")
                
                # Get live price
                price = self.technical_engine.get_current_price_oanda(instrument)
                if not price:
                    self.log_message(f"❌ {instrument}: No price data", "error")
                    continue
                
                self.log_message(f"📈 {instrument}: {price:.5f}", "price")
                
                # Technical analysis (95% weight)
                tech_analysis = self.technical_engine.analyze_scalping_signals(instrument)
                if tech_analysis['status'] == 'SUCCESS':
                    technical_confidence = tech_analysis['technical_confidence']
                    technical_signal = tech_analysis['overall_signal']
                    
                    # News analysis (5% weight)
                    news_score = 0
                    relevant_count = 0
                    for news_item in news_data:
                        for keyword in config['keywords']:
                            if keyword.lower() in news_item['title'].lower():
                                relevant_count += 1
                                sentiment = TextBlob(news_item['title']).sentiment.polarity
                                news_score += sentiment * 10
                                break
                    
                    news_confidence = max(0, min(100, 50 + news_score))
                    
                    # Combined confidence (5% news + 95% technical)
                    combined_confidence = (news_confidence * 0.05) + (technical_confidence * 0.95)
                    
                    self.log_message(f"🔧 {instrument}: Tech: {technical_confidence:.1f}% | News: {news_confidence:.1f}% | Combined: {combined_confidence:.1f}%", "technical")
                    
                    # Execute trade if confidence >= 75%
                    if combined_confidence >= 75.0 and technical_signal != 'NEUTRAL':
                        direction = 'BUY' if technical_signal in ['BUY', 'STRONG_BUY'] else 'SELL'
                        reason = f"95% TA confidence: {technical_confidence:.1f}% + 5% news boost"
                        
                        # Check if we already traded this instrument recently
                        recent_trades = [t for t in st.session_state.executed_trades 
                                       if t['instrument'] == instrument 
                                       and (datetime.now() - t['timestamp']).seconds < 300]  # 5 minutes
                        
                        if not recent_trades:
                            self.log_message(f"🚀 EXECUTING TRADE: {instrument} {direction} @ {combined_confidence:.1f}%", "trade")
                            
                            try:
                                result = execute_signal_based_trade(
                                    instrument_name=instrument,
                                    epic=config['epic'],
                                    direction=direction,
                                    confidence=combined_confidence,
                                    reason=reason
                                )
                                
                                trade_record = {
                                    'instrument': instrument,
                                    'direction': direction,
                                    'confidence': combined_confidence,
                                    'price': price,
                                    'timestamp': datetime.now(),
                                    'result': result
                                }
                                st.session_state.executed_trades.append(trade_record)
                                
                                if 'success' in str(result).lower():
                                    self.log_message(f"✅ {instrument} trade executed successfully", "success")
                                else:
                                    self.log_message(f"⚠️ {instrument} trade result: {result}", "trade")
                                    
                            except Exception as e:
                                self.log_message(f"❌ Trade execution failed: {str(e)[:50]}", "error")
                        else:
                            self.log_message(f"⏱️ {instrument}: Recent trade exists, skipping", "signal")
                        
                        signals.append({
                            'instrument': instrument,
                            'direction': direction,
                            'confidence': combined_confidence,
                            'price': price,
                            'technical_signal': technical_signal,
                            'news_count': relevant_count
                        })
                    else:
                        self.log_message(f"❌ {instrument}: No trade - {combined_confidence:.1f}% < 75% threshold", "signal")
                        
                else:
                    self.log_message(f"⚠️ {instrument}: Technical analysis failed", "error")
                    
            except Exception as e:
                self.log_message(f"❌ {instrument}: Error - {str(e)[:30]}", "error")
        
        return signals
    
    def create_dashboard_html(self, signals):
        """Create non-flickering HTML dashboard"""
        
        # Create signals table
        signals_html = ""
        if signals:
            for signal in signals[:5]:  # Top 5 signals
                confidence_color = "#00ff00" if signal['confidence'] >= 85 else "#ffaa00" if signal['confidence'] >= 75 else "#ff4444"
                signals_html += f"""
                <tr style="border-bottom: 1px solid #333;">
                    <td style="color: #00aaff; padding: 8px;">{signal['instrument']}</td>
                    <td style="color: {'#00ff88' if signal['direction'] == 'BUY' else '#ff4444'}; padding: 8px;">{signal['direction']}</td>
                    <td style="color: {confidence_color}; padding: 8px; font-weight: bold;">{signal['confidence']:.1f}%</td>
                    <td style="color: #ffffff; padding: 8px;">{signal['price']:.5f}</td>
                    <td style="color: #888; padding: 8px; font-size: 11px;">{signal['technical_signal']}</td>
                </tr>
                """
        
        # Create log display
        log_html = "<br>".join(st.session_state.trading_log[-20:])  # Last 20 entries
        
        # Recent trades
        trades_html = ""
        if st.session_state.executed_trades:
            for trade in st.session_state.executed_trades[-5:]:  # Last 5 trades
                time_str = trade['timestamp'].strftime('%H:%M:%S')
                trades_html += f"""
                <tr style="border-bottom: 1px solid #333;">
                    <td style="color: #00aaff; padding: 6px; font-size: 11px;">{time_str}</td>
                    <td style="color: #ffffff; padding: 6px; font-size: 11px;">{trade['instrument']}</td>
                    <td style="color: {'#00ff88' if trade['direction'] == 'BUY' else '#ff4444'}; padding: 6px; font-size: 11px;">{trade['direction']}</td>
                    <td style="color: #00ff00; padding: 6px; font-size: 11px;">{trade['confidence']:.1f}%</td>
                    <td style="color: #888; padding: 6px; font-size: 11px;">{trade['price']:.5f}</td>
                </tr>
                """
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    margin: 0;
                    padding: 15px;
                    background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%);
                    color: #00ff88;
                    font-family: 'Courier New', monospace;
                    font-size: 12px;
                }}
                .grid {{
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 20px;
                    height: 90vh;
                }}
                .panel {{
                    background: rgba(0, 255, 136, 0.05);
                    border: 1px solid #00ff88;
                    border-radius: 5px;
                    padding: 15px;
                    overflow: hidden;
                }}
                .header {{
                    color: #00ff88;
                    font-weight: bold;
                    margin-bottom: 10px;
                    text-align: center;
                    border-bottom: 1px solid #00ff88;
                    padding-bottom: 5px;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                }}
                .log-container {{
                    height: 400px;
                    overflow-y: auto;
                    background: #000000;
                    padding: 10px;
                    border: 1px solid #333;
                    margin-top: 10px;
                    font-size: 11px;
                    line-height: 1.3;
                }}
                .trades-container {{
                    height: 200px;
                    overflow-y: auto;
                }}
                .status {{
                    position: fixed;
                    top: 10px;
                    right: 15px;
                    background: rgba(0, 255, 0, 0.1);
                    padding: 5px 10px;
                    border: 1px solid #00ff00;
                    font-size: 11px;
                    color: #00ff00;
                }}
            </style>
            <script>
                function scrollToBottom() {{
                    const logs = document.querySelector('.log-container');
                    if (logs) logs.scrollTop = logs.scrollHeight;
                    
                    const trades = document.querySelector('.trades-container');
                    if (trades) trades.scrollTop = trades.scrollHeight;
                }}
                setInterval(scrollToBottom, 100);
            </script>
        </head>
        <body>
            <div class="status">● LIVE AUTO-TRADING (95% TA + 5% News)</div>
            
            <div style="text-align: center; margin-bottom: 20px;">
                <h1 style="color: #00ff88; margin: 0;">🚀 ULTIMATE TRADING HUD</h1>
                <div style="color: #888; font-size: 11px;">Real Data • Auto Execution • 75%+ Confidence Threshold</div>
            </div>
            
            <div class="grid">
                <div class="panel">
                    <div class="header">🔥 HIGH CONFIDENCE SIGNALS (≥75%)</div>
                    <table>
                        <thead>
                            <tr style="color: #888; border-bottom: 2px solid #00ff88;">
                                <th style="padding: 8px; text-align: left;">Instrument</th>
                                <th style="padding: 8px; text-align: left;">Direction</th>
                                <th style="padding: 8px; text-align: left;">Confidence</th>
                                <th style="padding: 8px; text-align: left;">Price</th>
                                <th style="padding: 8px; text-align: left;">TA Signal</th>
                            </tr>
                        </thead>
                        <tbody>
                            {signals_html}
                        </tbody>
                    </table>
                    
                    <div class="header" style="margin-top: 20px;">⚡ EXECUTED TRADES</div>
                    <div class="trades-container">
                        <table>
                            <thead>
                                <tr style="color: #888; border-bottom: 1px solid #00ff88;">
                                    <th style="padding: 4px; text-align: left; font-size: 10px;">Time</th>
                                    <th style="padding: 4px; text-align: left; font-size: 10px;">Instrument</th>
                                    <th style="padding: 4px; text-align: left; font-size: 10px;">Dir</th>
                                    <th style="padding: 4px; text-align: left; font-size: 10px;">Conf</th>
                                    <th style="padding: 4px; text-align: left; font-size: 10px;">Price</th>
                                </tr>
                            </thead>
                            <tbody>
                                {trades_html}
                            </tbody>
                        </table>
                    </div>
                </div>
                
                <div class="panel">
                    <div class="header">📡 LIVE TRADING LOG</div>
                    <div class="log-container">
                        {log_html}
                    </div>
                </div>
            </div>
            
            <script>
                scrollToBottom();
            </script>
        </body>
        </html>
        """
        
        return html

def main():
    st.markdown("# 🚀 Ultimate Trading Dashboard")
    st.markdown("### No Flicker • Auto Trading • 95% TA Confidence")
    
    # Initialize dashboard
    if 'dashboard' not in st.session_state:
        st.session_state.dashboard = UltimateTradingDashboard()
        st.session_state.last_update = 0
        st.session_state.cycle_count = 0
    
    dashboard = st.session_state.dashboard
    
    # Auto-update every 5 seconds
    current_time = time.time()
    if current_time - st.session_state.last_update >= 5:
        st.session_state.cycle_count += 1
        st.session_state.last_update = current_time
        
        dashboard.log_message(f"🔄 Cycle #{st.session_state.cycle_count}: Analyzing all instruments...", "success")
        signals = dashboard.analyze_instruments()
        dashboard.log_message(f"📊 Generated {len(signals)} high-confidence signals", "success")
        
        # Store signals
        st.session_state.current_signals = signals
    
    # Display dashboard
    signals = getattr(st.session_state, 'current_signals', [])
    dashboard_html = dashboard.create_dashboard_html(signals)
    components.html(dashboard_html, height=700, scrolling=False)
    
    # Control buttons
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🔄 Force Refresh"):
            st.session_state.last_update = 0
            st.rerun()
    
    with col2:
        if st.button("📊 Current Status"):
            st.info(f"**Cycle:** #{st.session_state.cycle_count} | **Signals:** {len(signals)} | **Trades:** {len(st.session_state.executed_trades)}")
    
    with col3:
        if st.button("🧹 Clear Logs"):
            st.session_state.trading_log = []
            st.session_state.executed_trades = []
            st.success("Logs cleared!")
    
    # No auto-refresh to prevent flickering
    pass

if __name__ == "__main__":
    main()