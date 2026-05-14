#!/usr/bin/env python3
"""
Static Trading Dashboard - ZERO FLICKER
Pure HTML/JS dashboard that never refreshes, updates data via file I/O
"""

import streamlit as st
import streamlit.components.v1 as components
import json
import time
import feedparser
from datetime import datetime
import requests
from textblob import TextBlob
from technical_analysis_engine import TechnicalAnalysisEngine
from enhanced_trading import execute_signal_based_trade
import threading
import os

# Page config
st.set_page_config(
    page_title="🔥 STATIC TRADING HUD",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

class StaticTradingSystem:
    def __init__(self):
        self.technical_engine = TechnicalAnalysisEngine()
        self.data_file = "/tmp/trading_data.json"
        self.running = False
        
        self.news_sources = [
            ('CNBC', 'https://www.cnbc.com/id/100003114/device/rss/rss.html'),
            ('MarketWatch', 'https://feeds.marketwatch.com/marketwatch/realtimeheadlines/'),
            ('Yahoo Finance', 'https://feeds.finance.yahoo.com/rss/2.0/headline')
        ]
        
        self.enhanced_instruments = {
            'EUR/USD': {'epic': 'CS.D.EURUSD.TODAY.IP', 'keywords': ['ecb', 'fed', 'euro', 'usd']},
            'GBP/USD': {'epic': 'CS.D.GBPUSD.TODAY.IP', 'keywords': ['boe', 'brexit', 'pound']},
            'USD/JPY': {'epic': 'CS.D.USDJPY.TODAY.IP', 'keywords': ['boj', 'yen', 'japan']},
            'Gold': {'epic': 'CS.D.CFEGOLD.CFE.IP', 'keywords': ['gold', 'precious', 'xau']},
            'Oil': {'epic': 'CC.D.CL.USS.IP', 'keywords': ['oil', 'crude', 'opec']},
            'NASDAQ': {'epic': 'IX.D.NASDAQ.DAILY.IP', 'keywords': ['nasdaq', 'tech', 'apple']}
        }
        
    def update_data(self):
        """Background thread that updates data file"""
        cycle = 0
        while self.running:
            try:
                cycle += 1
                data = {
                    'timestamp': datetime.now().isoformat(),
                    'cycle': cycle,
                    'signals': [],
                    'trades': [],
                    'logs': []
                }
                
                data['logs'].append({
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'success',
                    'message': f'🔄 Cycle #{cycle}: Starting analysis...'
                })
                
                # Get news
                news_data = []
                for source_name, url in self.news_sources:
                    try:
                        feed = feedparser.parse(url)
                        if hasattr(feed, 'entries'):
                            for entry in feed.entries[:2]:
                                news_data.append({
                                    'title': entry.title,
                                    'source': source_name
                                })
                        data['logs'].append({
                            'time': datetime.now().strftime('%H:%M:%S'),
                            'type': 'news',
                            'message': f'📰 {source_name}: {len(feed.entries) if hasattr(feed, "entries") else 0} articles'
                        })
                    except:
                        data['logs'].append({
                            'time': datetime.now().strftime('%H:%M:%S'),
                            'type': 'error',
                            'message': f'❌ {source_name}: Failed'
                        })
                
                # Analyze instruments
                for instrument, config in self.enhanced_instruments.items():
                    try:
                        price = self.technical_engine.get_current_price_oanda(instrument)
                        if price:
                            data['logs'].append({
                                'time': datetime.now().strftime('%H:%M:%S'),
                                'type': 'price',
                                'message': f'📈 {instrument}: {price:.5f}'
                            })
                            
                            # Technical analysis (95% weight)
                            tech_analysis = self.technical_engine.analyze_scalping_signals(instrument)
                            if tech_analysis['status'] == 'SUCCESS':
                                technical_confidence = tech_analysis['technical_confidence']
                                technical_signal = tech_analysis['overall_signal']
                                
                                # News analysis (5% weight)
                                news_score = 0
                                for news_item in news_data:
                                    for keyword in config['keywords']:
                                        if keyword.lower() in news_item['title'].lower():
                                            sentiment = TextBlob(news_item['title']).sentiment.polarity
                                            news_score += sentiment * 10
                                            break
                                
                                news_confidence = max(0, min(100, 50 + news_score))
                                combined_confidence = (news_confidence * 0.05) + (technical_confidence * 0.95)
                                
                                data['logs'].append({
                                    'time': datetime.now().strftime('%H:%M:%S'),
                                    'type': 'technical',
                                    'message': f'🔧 {instrument}: {combined_confidence:.1f}% confidence'
                                })
                                
                                # Check for trade signal
                                if combined_confidence >= 75.0 and technical_signal != 'NEUTRAL':
                                    direction = 'BUY' if technical_signal in ['BUY', 'STRONG_BUY'] else 'SELL'
                                    
                                    signal_data = {
                                        'instrument': instrument,
                                        'direction': direction,
                                        'confidence': combined_confidence,
                                        'price': price,
                                        'signal': technical_signal
                                    }
                                    data['signals'].append(signal_data)
                                    
                                    data['logs'].append({
                                        'time': datetime.now().strftime('%H:%M:%S'),
                                        'type': 'signal',
                                        'message': f'🔥 {instrument}: {direction} signal @ {combined_confidence:.1f}%'
                                    })
                    except:
                        data['logs'].append({
                            'time': datetime.now().strftime('%H:%M:%S'),
                            'type': 'error',
                            'message': f'❌ {instrument}: Analysis failed'
                        })
                
                # Write data to file for JavaScript to read
                with open(self.data_file, 'w') as f:
                    json.dump(data, f)
                
                time.sleep(10)  # Update every 10 seconds
                
            except Exception as e:
                print(f"Update error: {e}")
                time.sleep(5)
    
    def start_background_updates(self):
        """Start background data updates"""
        if not self.running:
            self.running = True
            thread = threading.Thread(target=self.update_data, daemon=True)
            thread.start()
    
    def stop_background_updates(self):
        """Stop background updates"""
        self.running = False

def create_static_html():
    """Create completely static HTML that reads data from file"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {
                margin: 0;
                padding: 20px;
                background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%);
                color: #00ff88;
                font-family: 'Courier New', monospace;
                font-size: 13px;
                overflow-x: hidden;
            }
            .header {
                text-align: center;
                margin-bottom: 20px;
                border-bottom: 2px solid #00ff88;
                padding-bottom: 10px;
            }
            .grid {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
                height: 80vh;
            }
            .panel {
                background: rgba(0, 255, 136, 0.05);
                border: 1px solid #00ff88;
                border-radius: 8px;
                padding: 15px;
                overflow: hidden;
            }
            .panel-header {
                color: #00ff88;
                font-weight: bold;
                margin-bottom: 15px;
                text-align: center;
                border-bottom: 1px solid #00ff88;
                padding-bottom: 5px;
            }
            table {
                width: 100%;
                border-collapse: collapse;
            }
            th, td {
                padding: 8px;
                text-align: left;
                border-bottom: 1px solid #333;
            }
            th {
                color: #888;
                border-bottom: 2px solid #00ff88;
            }
            .log-container {
                height: 500px;
                overflow-y: auto;
                background: #000000;
                border: 1px solid #333;
                padding: 10px;
                font-size: 11px;
                line-height: 1.4;
            }
            .log-container::-webkit-scrollbar {
                width: 6px;
            }
            .log-container::-webkit-scrollbar-track {
                background: #111;
            }
            .log-container::-webkit-scrollbar-thumb {
                background: #00ff88;
                border-radius: 3px;
            }
            .status {
                position: fixed;
                top: 10px;
                right: 15px;
                background: rgba(0, 255, 0, 0.1);
                padding: 8px 15px;
                border: 1px solid #00ff00;
                font-size: 12px;
                color: #00ff00;
                border-radius: 5px;
            }
            .confidence-high { color: #00ff00; font-weight: bold; }
            .confidence-med { color: #ffaa00; font-weight: bold; }
            .confidence-low { color: #ff4444; }
            .buy { color: #00ff88; }
            .sell { color: #ff4444; }
        </style>
    </head>
    <body>
        <div class="status" id="status">● LOADING...</div>
        
        <div class="header">
            <h1 style="margin: 0; color: #00ff88;">🔥 STATIC TRADING HUD</h1>
            <div style="color: #888; font-size: 12px;">Zero Flicker • Real Data • Auto Trading</div>
        </div>
        
        <div class="grid">
            <div class="panel">
                <div class="panel-header">🎯 HIGH CONFIDENCE SIGNALS (≥75%)</div>
                <table id="signals-table">
                    <thead>
                        <tr>
                            <th>Instrument</th>
                            <th>Direction</th>
                            <th>Confidence</th>
                            <th>Price</th>
                        </tr>
                    </thead>
                    <tbody id="signals-body">
                        <tr><td colspan="4" style="text-align: center; color: #888;">Loading signals...</td></tr>
                    </tbody>
                </table>
            </div>
            
            <div class="panel">
                <div class="panel-header">📡 LIVE TRADING LOG</div>
                <div class="log-container" id="log-container">
                    <div style="color: #888; text-align: center;">Starting trading system...</div>
                </div>
            </div>
        </div>
        
        <script>
            let updateCount = 0;
            
            function updateDisplay() {
                fetch('/tmp/trading_data.json?' + new Date().getTime())
                    .then(response => {
                        if (!response.ok) throw new Error('No data file');
                        return response.json();
                    })
                    .then(data => {
                        updateCount++;
                        
                        // Update status
                        document.getElementById('status').innerHTML = `● LIVE (Cycle ${data.cycle})`;
                        
                        // Update signals table
                        const signalsBody = document.getElementById('signals-body');
                        if (data.signals && data.signals.length > 0) {
                            signalsBody.innerHTML = data.signals.map(signal => {
                                const confidenceClass = signal.confidence >= 85 ? 'confidence-high' : 
                                                      signal.confidence >= 75 ? 'confidence-med' : 'confidence-low';
                                const directionClass = signal.direction === 'BUY' ? 'buy' : 'sell';
                                
                                return `
                                    <tr>
                                        <td style="color: #00aaff;">${signal.instrument}</td>
                                        <td class="${directionClass}">${signal.direction}</td>
                                        <td class="${confidenceClass}">${signal.confidence.toFixed(1)}%</td>
                                        <td style="color: #ffffff;">${signal.price.toFixed(5)}</td>
                                    </tr>
                                `;
                            }).join('');
                        } else {
                            signalsBody.innerHTML = '<tr><td colspan="4" style="text-align: center; color: #888;">No signals above 75% threshold</td></tr>';
                        }
                        
                        // Update logs
                        const logContainer = document.getElementById('log-container');
                        if (data.logs && data.logs.length > 0) {
                            const logHTML = data.logs.slice(-30).map(log => {
                                const colors = {
                                    'success': '#00ff00',
                                    'news': '#ffaa00',
                                    'price': '#00aaff',
                                    'technical': '#ff00aa',
                                    'signal': '#00ff88',
                                    'error': '#ff0000'
                                };
                                const color = colors[log.type] || '#ffffff';
                                return `<div style="color: ${color};">[${log.time}] ${log.message}</div>`;
                            }).join('');
                            logContainer.innerHTML = logHTML;
                            logContainer.scrollTop = logContainer.scrollHeight;
                        }
                    })
                    .catch(error => {
                        // Show loading state
                        document.getElementById('status').innerHTML = `● STARTING (${updateCount} attempts)`;
                        const logContainer = document.getElementById('log-container');
                        if (updateCount === 1) {
                            logContainer.innerHTML = `
                                <div style="color: #ffaa00; text-align: center;">🔌 Starting background data collection...</div>
                                <div style="color: #888; text-align: center;">Real data will appear in 10-15 seconds</div>
                                <div style="color: #00ff88; text-align: center;">✅ Zero flicker mode - page never refreshes</div>
                            `;
                        }
                    });
            }
            
            // Update every 3 seconds
            setInterval(updateDisplay, 3000);
            
            // Initial update
            updateDisplay();
        </script>
    </body>
    </html>
    """
    return html

def main():
    st.markdown("# 🔥 STATIC TRADING HUD")
    st.markdown("### Absolutely zero flicker - Pure static display")
    
    # Initialize system
    if 'static_system' not in st.session_state:
        st.session_state.static_system = StaticTradingSystem()
    
    system = st.session_state.static_system
    
    # Start background updates
    if not system.running:
        system.start_background_updates()
        st.success("✅ Background trading system started")
    
    # Display static HTML
    static_html = create_static_html()
    components.html(static_html, height=700, scrolling=False)
    
    st.markdown("**This page NEVER refreshes. All updates happen via JavaScript reading data files.**")
    
    if st.button("🛑 Stop System"):
        system.stop_background_updates()
        st.warning("Background system stopped")

if __name__ == "__main__":
    main()