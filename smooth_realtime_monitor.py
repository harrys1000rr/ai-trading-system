#!/usr/bin/env python3
"""
Smooth Real-time Monitor - No Flicker Version
Uses components.html for stable display
"""

import streamlit as st
import streamlit.components.v1 as components
import time
import json
import feedparser
from datetime import datetime, timedelta
import requests
from textblob import TextBlob
from technical_analysis_engine import TechnicalAnalysisEngine
import threading
import queue

# Page config
st.set_page_config(
    page_title="🔥 SMOOTH REAL-TIME MONITOR",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

class SmoothRealTimeMonitor:
    def __init__(self):
        self.technical_engine = TechnicalAnalysisEngine()
        self.news_sources = [
            ('CNBC', 'https://www.cnbc.com/id/100003114/device/rss/rss.html'),
            ('MarketWatch', 'https://feeds.marketwatch.com/marketwatch/realtimeheadlines/'),
            ('Yahoo Finance', 'https://feeds.finance.yahoo.com/rss/2.0/headline'),
            ('Benzinga', 'https://feeds.benzinga.com/benzinga'),
            ('Investing.com', 'https://www.investing.com/rss/news.rss')
        ]
        
        self.enhanced_instruments = {
            'EUR/USD': {'keywords': ['ecb', 'fed', 'euro', 'usd'], 'base_confidence': 70, 'news_multiplier': 1.5},
            'GBP/USD': {'keywords': ['boe', 'brexit', 'pound'], 'base_confidence': 70, 'news_multiplier': 1.4},
            'USD/JPY': {'keywords': ['boj', 'yen', 'japan'], 'base_confidence': 70, 'news_multiplier': 1.3},
            'Gold': {'keywords': ['gold', 'precious', 'xau'], 'base_confidence': 75, 'news_multiplier': 2.0},
            'Oil': {'keywords': ['oil', 'crude', 'opec'], 'base_confidence': 75, 'news_multiplier': 2.2},
            'NASDAQ': {'keywords': ['nasdaq', 'tech', 'apple'], 'base_confidence': 75, 'news_multiplier': 1.8},
            'Turkish Lira': {'keywords': ['turkey', 'lira', 'erdogan'], 'base_confidence': 80, 'news_multiplier': 2.5}
        }
        
        self.log_lines = []
        self.max_lines = 100
        
    def add_log(self, message, log_type="info"):
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        
        color_map = {
            "news": "#ffaa00",
            "price": "#00aaff", 
            "technical": "#ff00aa",
            "signal": "#00ff88",
            "trade_reason": "#ff4444",
            "success": "#00ff00",
            "error": "#ff0000"
        }
        
        color = color_map.get(log_type, "#ffffff")
        
        log_line = f'<span style="color: #888">[{timestamp}]</span> <span style="color: {color}; font-weight: bold">[{log_type.upper()}]</span> {message}'
        
        self.log_lines.append(log_line)
        
        if len(self.log_lines) > self.max_lines:
            self.log_lines = self.log_lines[-self.max_lines:]
    
    def run_monitoring_cycle(self):
        self.add_log("🚀 Starting monitoring cycle...", "success")
        
        # Quick news check
        total_news = 0
        for source_name, url in self.news_sources[:2]:  # Just check 2 sources for speed
            try:
                self.add_log(f"📰 Checking {source_name}...", "news")
                feed = feedparser.parse(url)
                if hasattr(feed, 'entries'):
                    fresh = len([e for e in feed.entries[:3] if hasattr(e, 'published_parsed')])
                    total_news += fresh
                    self.add_log(f"✅ {source_name}: {fresh} articles", "news")
                time.sleep(0.1)  # Small delay between sources
            except:
                self.add_log(f"❌ {source_name}: Failed", "error")
        
        self.add_log(f"📊 Total news scanned: {total_news}", "news")
        
        # Quick price check for a few instruments
        for instrument in ['EUR/USD', 'Gold', 'NASDAQ']:
            try:
                self.add_log(f"💰 Getting {instrument} price...", "price")
                price = self.technical_engine.get_current_price_oanda(instrument)
                if price:
                    self.add_log(f"📈 {instrument}: {price:.5f}", "price")
                    
                    # Real technical analysis using engine
                    try:
                        tech_analysis = self.technical_engine.analyze_scalping_signals(instrument)
                        if tech_analysis['status'] == 'SUCCESS':
                            confidence = tech_analysis['technical_confidence']
                            signal = tech_analysis['overall_signal']
                            self.add_log(f"🔧 {instrument}: {confidence:.1f}% confidence, {signal}", "technical")
                            
                            if confidence < 75:
                                self.add_log(f"❌ {instrument}: NO TRADE - confidence too low ({confidence:.1f}% < 75%)", "trade_reason")
                            else:
                                self.add_log(f"🔥 {instrument}: TRADE SIGNAL GENERATED - {signal}!", "success")
                        else:
                            self.add_log(f"⚠️ {instrument}: Technical analysis failed", "error")
                    except Exception as e:
                        self.add_log(f"❌ {instrument}: Technical error - {str(e)[:30]}", "error")
                else:
                    self.add_log(f"❌ {instrument}: No price data", "error")
                time.sleep(0.2)
            except Exception as e:
                self.add_log(f"❌ {instrument}: Error - {str(e)[:30]}", "error")
        
        self.add_log("🔄 Monitoring cycle complete", "success")
        self.add_log("=" * 60, "info")

def create_terminal_html(log_lines):
    """Create HTML for terminal display"""
    log_content = "<br>".join(log_lines)
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                margin: 0;
                padding: 20px;
                background: #000000;
                color: #00ff00;
                font-family: 'Courier New', monospace;
                font-size: 12px;
                line-height: 1.4;
                overflow: hidden;
            }}
            .terminal {{
                height: 90vh;
                overflow-y: auto;
                padding: 20px;
                border: 1px solid #00ff00;
                background: #000000;
                scroll-behavior: smooth;
            }}
            .terminal::-webkit-scrollbar {{
                width: 8px;
            }}
            .terminal::-webkit-scrollbar-track {{
                background: #111111;
            }}
            .terminal::-webkit-scrollbar-thumb {{
                background: #00ff00;
                border-radius: 4px;
            }}
        </style>
        <script>
            function scrollToBottom() {{
                const terminal = document.querySelector('.terminal');
                terminal.scrollTop = terminal.scrollHeight;
            }}
            
            // Auto-scroll when content updates
            setInterval(scrollToBottom, 100);
        </script>
    </head>
    <body>
        <div class="terminal" id="terminal">
            {log_content}
        </div>
        <script>
            scrollToBottom();
        </script>
    </body>
    </html>
    """
    return html

def main():
    st.markdown("# 📡 SMOOTH REAL-TIME MONITOR")
    st.markdown("### No flicker, smooth updates every 3 seconds")
    
    # Initialize monitor in session state
    if 'smooth_monitor' not in st.session_state:
        st.session_state.smooth_monitor = SmoothRealTimeMonitor()
        st.session_state.last_cycle = 0
        st.session_state.cycle_count = 0
    
    monitor = st.session_state.smooth_monitor
    
    # Run monitoring cycle every 3 seconds
    current_time = time.time()
    if current_time - st.session_state.last_cycle >= 3:
        st.session_state.cycle_count += 1
        st.session_state.last_cycle = current_time
        
        monitor.add_log(f"🔄 Starting cycle #{st.session_state.cycle_count}...", "success")
        monitor.run_monitoring_cycle()
    
    # Create and display terminal
    terminal_html = create_terminal_html(monitor.log_lines)
    
    # Use components.html for stable rendering
    components.html(terminal_html, height=600, scrolling=False)
    
    # Status info
    st.markdown(f"**Cycle:** #{st.session_state.cycle_count} | **Lines:** {len(monitor.log_lines)} | **Next update:** {3 - (current_time - st.session_state.last_cycle):.1f}s")
    
    # Auto refresh every 1 second for display updates
    time.sleep(1)
    st.rerun()

if __name__ == "__main__":
    main()