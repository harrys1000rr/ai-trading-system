#!/usr/bin/env python3
"""
Real-time Monitoring Display
Shows line-by-line real-time updates of all signals, data, news monitoring and trade decision reasoning
"""

import streamlit as st
import time
import json
import feedparser
from datetime import datetime, timedelta
import requests
from textblob import TextBlob
from technical_analysis_engine import TechnicalAnalysisEngine
import pandas as pd

# Page config
st.set_page_config(
    page_title="🔥 REAL-TIME MONITORING FEED",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS for terminal-like output
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Source+Code+Pro:wght@400;500;600&display=swap');
    
    .stApp {
        background: #000000;
        color: #00ff00;
        font-family: 'Source Code Pro', monospace;
    }
    
    .main .block-container { 
        padding: 0.5rem;
        max-width: 100%;
    }
    
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    .stHeader {display: none;}
    
    .terminal-output {
        background: #000000;
        color: #00ff00;
        font-family: 'Source Code Pro', monospace;
        font-size: 12px;
        line-height: 1.2;
        padding: 10px;
        border: 1px solid #00ff00;
        border-radius: 5px;
        white-space: pre-wrap;
        overflow-y: scroll;
        height: 80vh;
        scroll-behavior: smooth;
    }
    
    .log-timestamp {
        color: #888888;
    }
    
    .log-news {
        color: #ffaa00;
    }
    
    .log-price {
        color: #00aaff;
    }
    
    .log-technical {
        color: #ff00aa;
    }
    
    .log-signal {
        color: #00ff88;
    }
    
    .log-trade-reason {
        color: #ff4444;
    }
    
    .log-success {
        color: #00ff00;
    }
    
    .log-error {
        color: #ff0000;
    }
</style>
""", unsafe_allow_html=True)

class RealTimeMonitor:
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
            'EUR/USD': {'keywords': ['ecb', 'fed', 'euro', 'usd', 'inflation'], 'base_confidence': 70, 'news_multiplier': 1.5},
            'GBP/USD': {'keywords': ['boe', 'brexit', 'pound', 'sterling'], 'base_confidence': 70, 'news_multiplier': 1.4},
            'USD/JPY': {'keywords': ['boj', 'yen', 'japan'], 'base_confidence': 70, 'news_multiplier': 1.3},
            'Gold': {'keywords': ['gold', 'precious', 'xau', 'inflation'], 'base_confidence': 75, 'news_multiplier': 2.0},
            'Oil': {'keywords': ['oil', 'crude', 'opec', 'energy'], 'base_confidence': 75, 'news_multiplier': 2.2},
            'NASDAQ': {'keywords': ['nasdaq', 'tech', 'apple', 'tesla'], 'base_confidence': 75, 'news_multiplier': 1.8},
            'Turkish Lira': {'keywords': ['turkey', 'lira', 'erdogan'], 'base_confidence': 80, 'news_multiplier': 2.5}
        }
        
        self.log_buffer = []
        self.max_log_entries = 200
    
    def log(self, message, log_type="info"):
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        
        if log_type == "news":
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> <span class='log-news'>[NEWS]</span> {message}"
        elif log_type == "price":
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> <span class='log-price'>[PRICE]</span> {message}"
        elif log_type == "technical":
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> <span class='log-technical'>[TECH]</span> {message}"
        elif log_type == "signal":
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> <span class='log-signal'>[SIGNAL]</span> {message}"
        elif log_type == "trade_reason":
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> <span class='log-trade-reason'>[NO_TRADE]</span> {message}"
        elif log_type == "success":
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> <span class='log-success'>[SUCCESS]</span> {message}"
        elif log_type == "error":
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> <span class='log-error'>[ERROR]</span> {message}"
        else:
            formatted_msg = f"<span class='log-timestamp'>[{timestamp}]</span> [INFO] {message}"
        
        self.log_buffer.append(formatted_msg)
        
        # Keep only recent entries
        if len(self.log_buffer) > self.max_log_entries:
            self.log_buffer = self.log_buffer[-self.max_log_entries:]
    
    def fetch_live_news(self):
        """Fetch live news and log each step"""
        self.log("🔍 Starting news scan across 5 sources...")
        all_news = []
        
        for source_name, url in self.news_sources:
            try:
                self.log(f"📰 Fetching from {source_name}...", "news")
                feed = feedparser.parse(url)
                
                if hasattr(feed, 'entries') and feed.entries:
                    fresh_news = 0
                    for entry in feed.entries[:5]:
                        published = getattr(entry, 'published_parsed', None)
                        if published:
                            pub_date = datetime(*published[:6])
                            age_minutes = int((datetime.now() - pub_date).total_seconds() / 60)
                            
                            if age_minutes <= 180:  # Last 3 hours
                                all_news.append({
                                    'title': entry.title,
                                    'summary': getattr(entry, 'summary', '')[:200],
                                    'source': source_name,
                                    'published': pub_date,
                                    'age_minutes': age_minutes
                                })
                                fresh_news += 1
                    
                    self.log(f"✅ {source_name}: {fresh_news} fresh articles (< 3hrs old)", "news")
                else:
                    self.log(f"⚠️ {source_name}: No entries found", "news")
                    
            except Exception as e:
                self.log(f"❌ {source_name}: Failed - {str(e)[:50]}", "error")
        
        self.log(f"📊 Total fresh news articles: {len(all_news)}", "news")
        return all_news
    
    def analyze_news_for_instruments(self, news_data):
        """Analyze news for each instrument and log findings"""
        self.log("🧠 Analyzing news sentiment for each instrument...")
        
        for instrument, config in self.enhanced_instruments.items():
            relevant_news_count = 0
            sentiment_sum = 0
            breaking_news = 0
            
            for news_item in news_data:
                text = f"{news_item['title']} {news_item['summary']}".lower()
                
                # Check for instrument relevance
                relevance_score = 0
                for keyword in config['keywords']:
                    if keyword.lower() in text:
                        relevance_score += 1
                
                if relevance_score > 0:
                    relevant_news_count += 1
                    
                    # Sentiment analysis
                    blob = TextBlob(text)
                    sentiment = blob.sentiment.polarity
                    sentiment_sum += sentiment
                    
                    # Breaking news detection
                    if any(word in text for word in ['breaking', 'urgent', 'alert']):
                        breaking_news += 1
                    
                    self.log(f"📰 {instrument}: Found relevant news - '{news_item['title'][:60]}...' (sentiment: {sentiment:.2f})", "news")
            
            if relevant_news_count > 0:
                avg_sentiment = sentiment_sum / relevant_news_count
                news_boost = min(25, relevant_news_count * config['news_multiplier'])
                enhanced_confidence = config['base_confidence'] + news_boost + (abs(avg_sentiment) * 10)
                
                self.log(f"📊 {instrument}: {relevant_news_count} articles, avg sentiment: {avg_sentiment:.2f}, news confidence boost: +{news_boost:.1f}%", "news")
                
                if breaking_news > 0:
                    self.log(f"🚨 {instrument}: {breaking_news} BREAKING news items detected!", "news")
            else:
                self.log(f"⚪ {instrument}: No relevant news found", "news")
    
    def get_technical_analysis(self):
        """Get technical analysis for all instruments and log details"""
        self.log("🔧 Running technical analysis on all instruments...")
        
        technical_results = {}
        
        for instrument in self.enhanced_instruments.keys():
            try:
                self.log(f"📊 Analyzing {instrument} technicals...", "technical")
                
                # Get current price
                current_price = self.technical_engine.get_current_price_oanda(instrument)
                if current_price:
                    self.log(f"💰 {instrument}: Current price {current_price:.5f}", "price")
                    
                    # Get full technical analysis
                    analysis = self.technical_engine.analyze_scalping_signals(instrument)
                    
                    if analysis['status'] == 'SUCCESS':
                        technical_results[instrument] = analysis
                        
                        self.log(f"🎯 {instrument}: Technical confidence {analysis['technical_confidence']:.1f}%, signal: {analysis['overall_signal']}", "technical")
                        
                        # Log individual indicators
                        if 'signals' in analysis:
                            for indicator, data in analysis['signals'].items():
                                if isinstance(data, dict) and data.get('strength', 0) > 60:
                                    self.log(f"⚡ {instrument}: {indicator.upper()} = {data['signal']} ({data['strength']}%) - {data['reason']}", "technical")
                    else:
                        self.log(f"❌ {instrument}: Technical analysis failed - {analysis.get('error', 'Unknown')}", "error")
                else:
                    self.log(f"❌ {instrument}: No price data available", "error")
                    
            except Exception as e:
                self.log(f"❌ {instrument}: Technical analysis error - {str(e)[:50]}", "error")
        
        return technical_results
    
    def generate_combined_signals_with_reasoning(self, news_data, technical_results):
        """Generate signals and log detailed reasoning for each decision"""
        self.log("🎯 Generating combined trading signals...")
        
        trade_signals = []
        
        for instrument, config in self.enhanced_instruments.items():
            self.log(f"🔍 Evaluating {instrument} for trading opportunity...", "signal")
            
            # Calculate news confidence
            news_confidence = config['base_confidence']
            relevant_news = []
            
            for news_item in news_data:
                text = f"{news_item['title']} {news_item['summary']}".lower()
                relevance_score = sum(1 for keyword in config['keywords'] if keyword.lower() in text)
                
                if relevance_score > 0:
                    sentiment = TextBlob(text).sentiment.polarity
                    relevant_news.append({'news': news_item, 'sentiment': sentiment, 'relevance': relevance_score})
            
            if relevant_news:
                news_boost = min(25, len(relevant_news) * config['news_multiplier'])
                avg_sentiment = sum(n['sentiment'] for n in relevant_news) / len(relevant_news)
                news_confidence += news_boost + (abs(avg_sentiment) * 10)
                self.log(f"📈 {instrument}: News confidence = {news_confidence:.1f}% (base: {config['base_confidence']}% + boost: {news_boost:.1f}%)", "signal")
            else:
                self.log(f"📊 {instrument}: News confidence = {news_confidence:.1f}% (no relevant news)", "signal")
            
            # Get technical confidence
            technical_confidence = 50  # Default
            technical_signal = "NEUTRAL"
            
            if instrument in technical_results:
                tech_data = technical_results[instrument]
                technical_confidence = tech_data.get('technical_confidence', 50)
                technical_signal = tech_data.get('overall_signal', 'NEUTRAL')
                self.log(f"🔧 {instrument}: Technical confidence = {technical_confidence:.1f}%, signal = {technical_signal}", "signal")
            else:
                self.log(f"⚠️ {instrument}: No technical data available, using default 50%", "signal")
            
            # Combined confidence (40% news, 60% technical for scalping)
            combined_confidence = (news_confidence * 0.4) + (technical_confidence * 0.6)
            self.log(f"🎯 {instrument}: Combined confidence = {combined_confidence:.1f}% (News: {news_confidence:.1f}% × 40% + Tech: {technical_confidence:.1f}% × 60%)", "signal")
            
            # Determine direction
            news_sentiment = 0
            if relevant_news:
                strongest_news = max(relevant_news, key=lambda x: x['relevance'])
                news_sentiment = strongest_news['sentiment']
            
            # Technical signal scoring
            tech_score = 0
            if technical_signal == 'STRONG_BUY':
                tech_score = 2
            elif technical_signal == 'BUY':
                tech_score = 1
            elif technical_signal == 'STRONG_SELL':
                tech_score = -2
            elif technical_signal == 'SELL':
                tech_score = -1
            
            combined_score = tech_score + (news_sentiment * 3)
            
            if combined_score >= 1.5:
                direction = 'BUY'
                self.log(f"📈 {instrument}: Direction = BUY (combined score: {combined_score:.1f})", "signal")
            elif combined_score <= -1.5:
                direction = 'SELL'
                self.log(f"📉 {instrument}: Direction = SELL (combined score: {combined_score:.1f})", "signal")
            else:
                direction = 'HOLD'
                self.log(f"⏸️ {instrument}: Direction = HOLD (combined score: {combined_score:.1f})", "signal")
            
            # Trading decision logic
            if combined_confidence >= 75 and direction != 'HOLD':
                # This would be a trade signal
                trade_signals.append({
                    'instrument': instrument,
                    'direction': direction,
                    'confidence': combined_confidence,
                    'combined_score': combined_score
                })
                self.log(f"🔥 {instrument}: TRADE SIGNAL GENERATED - {direction} at {combined_confidence:.1f}% confidence!", "success")
            else:
                # Explain why no trade
                reasons = []
                if combined_confidence < 75:
                    reasons.append(f"confidence too low ({combined_confidence:.1f}% < 75%)")
                if direction == 'HOLD':
                    reasons.append(f"neutral signal (score: {combined_score:.1f})")
                
                reason_text = ", ".join(reasons)
                self.log(f"❌ {instrument}: NO TRADE - {reason_text}", "trade_reason")
        
        self.log(f"🎯 SUMMARY: Generated {len(trade_signals)} trading signals out of {len(self.enhanced_instruments)} instruments", "success")
        
        return trade_signals

def main():
    st.markdown("# 📡 REAL-TIME TRADING MONITOR")
    st.markdown("### Live feed of all signals, data, news monitoring and trade decision reasoning")
    
    # Initialize session state
    if 'monitor' not in st.session_state:
        st.session_state.monitor = RealTimeMonitor()
        st.session_state.cycle_count = 0
        st.session_state.last_update = 0
    
    monitor = st.session_state.monitor
    
    # Create permanent containers
    log_container = st.container()
    
    # Only run full cycle every 3 seconds to reduce flicker
    current_time = time.time()
    if current_time - st.session_state.last_update >= 3:
        st.session_state.cycle_count += 1
        st.session_state.last_update = current_time
        
        # Run monitoring cycle
        monitor.log("🚀 Starting new monitoring cycle...", "success")
        
        # Step 1: Fetch news
        news_data = monitor.fetch_live_news()
        
        # Step 2: Analyze news for instruments  
        monitor.analyze_news_for_instruments(news_data)
        
        # Step 3: Get technical analysis
        technical_results = monitor.get_technical_analysis()
        
        # Step 4: Generate signals with detailed reasoning
        trade_signals = monitor.generate_combined_signals_with_reasoning(news_data, technical_results)
        
        monitor.log("=" * 80)
        monitor.log(f"🔄 Cycle #{st.session_state.cycle_count} complete. Next update in 3 seconds...", "success")
        monitor.log("")
    
    # Always display current log state without recreating elements
    with log_container:
        log_html = "<br>".join(monitor.log_buffer)
        
        # Use a stable container that doesn't recreate
        st.markdown(f'''
        <div class="terminal-output" style="position: fixed; top: 120px; bottom: 20px; left: 20px; right: 20px;">
            {log_html}
            <script>
                var element = document.querySelector('.terminal-output');
                if (element) {{
                    element.scrollTop = element.scrollHeight;
                }}
            </script>
        </div>
        ''', unsafe_allow_html=True)
    
    # Auto-refresh every 1 second but only update display, not full cycle
    time.sleep(1)
    st.rerun()

if __name__ == "__main__":
    main()