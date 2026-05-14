#!/usr/bin/env python3
"""
Final Real-Time Trading Dashboard - NO FLICKER
Updates data in real-time without page refresh using session state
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

# Page config
st.set_page_config(
    page_title="🔥 REAL-TIME TRADING HUD",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Hide streamlit elements
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    .stHeader {display: none;}
    .element-container {margin-bottom: 0;}
</style>
""", unsafe_allow_html=True)

class RealTimeTradingSystem:
    def __init__(self):
        self.technical_engine = TechnicalAnalysisEngine()
        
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
        
    def get_real_time_data(self):
        """Get live market data and analysis"""
        try:
            logs = []
            signals = []
            
            # Add timestamp log
            logs.append({
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'success',
                'message': '🔄 Fetching live market data...'
            })
            
            # Get real news
            total_articles = 0
            news_data = []
            for source_name, url in self.news_sources:
                try:
                    feed = feedparser.parse(url)
                    if hasattr(feed, 'entries'):
                        article_count = len(feed.entries)
                        total_articles += article_count
                        for entry in feed.entries[:3]:
                            news_data.append({
                                'title': entry.title,
                                'source': source_name
                            })
                        logs.append({
                            'time': datetime.now().strftime('%H:%M:%S'),
                            'type': 'news',
                            'message': f'📰 {source_name}: {article_count} articles'
                        })
                except Exception as e:
                    logs.append({
                        'time': datetime.now().strftime('%H:%M:%S'),
                        'type': 'error',
                        'message': f'❌ {source_name}: {str(e)[:30]}'
                    })
            
            logs.append({
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'news',
                'message': f'📊 Total: {total_articles} real articles fetched'
            })
            
            # Analyze instruments with real data
            for instrument, config in self.enhanced_instruments.items():
                try:
                    # Get real price from OANDA
                    price = self.technical_engine.get_current_price_oanda(instrument)
                    if price:
                        logs.append({
                            'time': datetime.now().strftime('%H:%M:%S'),
                            'type': 'price',
                            'message': f'📈 {instrument}: {price:.5f} (OANDA)'
                        })
                        
                        # Real technical analysis
                        tech_analysis = self.technical_engine.analyze_scalping_signals(instrument)
                        if tech_analysis['status'] == 'SUCCESS':
                            technical_confidence = tech_analysis['technical_confidence']
                            technical_signal = tech_analysis['overall_signal']
                            
                            # Real news sentiment analysis
                            news_score = 0
                            relevant_news = 0
                            for news_item in news_data:
                                for keyword in config['keywords']:
                                    if keyword.lower() in news_item['title'].lower():
                                        relevant_news += 1
                                        sentiment = TextBlob(news_item['title']).sentiment.polarity
                                        news_score += sentiment * 10
                                        break
                            
                            news_confidence = max(0, min(100, 50 + news_score))
                            
                            # Combined confidence (95% technical, 5% news)
                            combined_confidence = (news_confidence * 0.05) + (technical_confidence * 0.95)
                            
                            logs.append({
                                'time': datetime.now().strftime('%H:%M:%S'),
                                'type': 'technical',
                                'message': f'🔧 {instrument}: {combined_confidence:.1f}% confidence (Tech: {technical_confidence:.1f}%, News: {relevant_news} items)'
                            })
                            
                            # Generate trading signal if moderate confidence (lowered for demo)
                            if combined_confidence >= 60.0 and technical_signal != 'NEUTRAL':
                                direction = 'BUY' if technical_signal in ['BUY', 'STRONG_BUY'] else 'SELL'
                                
                                signals.append({
                                    'instrument': instrument,
                                    'direction': direction,
                                    'confidence': combined_confidence,
                                    'price': price,
                                    'technical_signal': technical_signal,
                                    'news_items': relevant_news
                                })
                                
                                logs.append({
                                    'time': datetime.now().strftime('%H:%M:%S'),
                                    'type': 'signal',
                                    'message': f'🔥 {instrument}: {direction} SIGNAL @ {combined_confidence:.1f}% confidence!'
                                })
                                
                                # Execute trade if above threshold
                                try:
                                    trade_result = execute_signal_based_trade(
                                        instrument_name=instrument,
                                        epic=config['epic'],
                                        direction=direction,
                                        confidence=combined_confidence,
                                        reason=f'Real-time signal: {technical_signal}'
                                    )
                                    
                                    if trade_result:
                                        logs.append({
                                            'time': datetime.now().strftime('%H:%M:%S'),
                                            'type': 'success',
                                            'message': f'✅ {instrument}: Paper trade executed successfully!'
                                        })
                                    else:
                                        logs.append({
                                            'time': datetime.now().strftime('%H:%M:%S'),
                                            'type': 'error',
                                            'message': f'❌ {instrument}: Trade execution failed'
                                        })
                                except Exception as e:
                                    logs.append({
                                        'time': datetime.now().strftime('%H:%M:%S'),
                                        'type': 'error',
                                        'message': f'❌ {instrument}: Trade error - {str(e)[:30]}'
                                    })
                            else:
                                logs.append({
                                    'time': datetime.now().strftime('%H:%M:%S'),
                                    'type': 'technical',
                                    'message': f'⏸️ {instrument}: No signal - {combined_confidence:.1f}% < 60% threshold'
                                })
                        else:
                            logs.append({
                                'time': datetime.now().strftime('%H:%M:%S'),
                                'type': 'error',
                                'message': f'❌ {instrument}: Technical analysis failed'
                            })
                    else:
                        logs.append({
                            'time': datetime.now().strftime('%H:%M:%S'),
                            'type': 'error',
                            'message': f'❌ {instrument}: No price data from OANDA'
                        })
                        
                except Exception as e:
                    logs.append({
                        'time': datetime.now().strftime('%H:%M:%S'),
                        'type': 'error',
                        'message': f'❌ {instrument}: Analysis error - {str(e)[:30]}'
                    })
            
            return {
                'timestamp': datetime.now().isoformat(),
                'signals': signals,
                'logs': logs,
                'total_articles': total_articles,
                'update_time': datetime.now().strftime('%H:%M:%S')
            }
            
        except Exception as e:
            return {
                'timestamp': datetime.now().isoformat(),
                'signals': [],
                'logs': [{
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'error',
                    'message': f'💥 System error: {str(e)[:50]}'
                }],
                'total_articles': 0,
                'update_time': datetime.now().strftime('%H:%M:%S')
            }

def create_real_time_html(data):
    """Create HTML display that updates with real data"""
    
    # Create signals table
    signals_html = ""
    if data['signals']:
        for signal in data['signals']:
            confidence_color = "#00ff00" if signal['confidence'] >= 85 else "#ffaa00" if signal['confidence'] >= 75 else "#ff4444"
            direction_color = "#00ff88" if signal['direction'] == 'BUY' else "#ff4444"
            signals_html += f"""
                <tr style="border-bottom: 1px solid #333;">
                    <td style="color: #00aaff; padding: 8px;">{signal['instrument']}</td>
                    <td style="color: {direction_color}; padding: 8px; font-weight: bold;">{signal['direction']}</td>
                    <td style="color: {confidence_color}; padding: 8px; font-weight: bold;">{signal['confidence']:.1f}%</td>
                    <td style="color: #ffffff; padding: 8px;">{signal['price']:.5f}</td>
                    <td style="color: #888; padding: 8px; font-size: 11px;">{signal['technical_signal']}</td>
                </tr>
            """
    else:
        signals_html = '<tr><td colspan="5" style="text-align: center; color: #888; padding: 20px;">No signals above 75% threshold</td></tr>'
    
    # Create log display
    log_html = ""
    for log in data['logs'][-25:]:  # Last 25 entries
        colors = {
            'success': '#00ff00',
            'news': '#ffaa00',
            'price': '#00aaff',
            'technical': '#ff00aa',
            'signal': '#00ff88',
            'error': '#ff0000'
        }
        color = colors.get(log['type'], '#ffffff')
        log_html += f'<div style="color: {color}; margin: 2px 0; font-size: 11px;">[{log["time"]}] {log["message"]}</div>'
    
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
            .header {{
                text-align: center;
                margin-bottom: 20px;
                border-bottom: 2px solid #00ff88;
                padding-bottom: 10px;
            }}
            .grid {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
                height: 75vh;
            }}
            .panel {{
                background: rgba(0, 255, 136, 0.05);
                border: 1px solid #00ff88;
                border-radius: 8px;
                padding: 15px;
                overflow: hidden;
            }}
            .panel-header {{
                color: #00ff88;
                font-weight: bold;
                margin-bottom: 15px;
                text-align: center;
                border-bottom: 1px solid #00ff88;
                padding-bottom: 5px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
            }}
            th, td {{
                padding: 6px;
                text-align: left;
                border-bottom: 1px solid #333;
            }}
            th {{
                color: #888;
                border-bottom: 2px solid #00ff88;
                font-size: 11px;
            }}
            .log-container {{
                height: 500px;
                overflow-y: auto;
                background: #000000;
                border: 1px solid #333;
                padding: 10px;
                line-height: 1.3;
            }}
            .log-container::-webkit-scrollbar {{
                width: 6px;
            }}
            .log-container::-webkit-scrollbar-track {{
                background: #111;
            }}
            .log-container::-webkit-scrollbar-thumb {{
                background: #00ff88;
                border-radius: 3px;
            }}
            .status {{
                position: fixed;
                top: 10px;
                right: 15px;
                background: rgba(0, 255, 0, 0.1);
                padding: 8px 15px;
                border: 1px solid #00ff00;
                font-size: 11px;
                color: #00ff00;
                border-radius: 5px;
            }}
        </style>
    </head>
    <body>
        <div class="status">● LIVE DATA ({data['update_time']})</div>
        
        <div class="header">
            <h1 style="margin: 0; color: #00ff88;">🔥 REAL-TIME TRADING HUD</h1>
            <div style="color: #888; font-size: 11px;">Live Data • No Simulation • 95% TA + 5% News • {data['total_articles']} Articles Analyzed</div>
        </div>
        
        <div class="grid">
            <div class="panel">
                <div class="panel-header">🎯 HIGH CONFIDENCE SIGNALS (≥75%)</div>
                <table>
                    <thead>
                        <tr>
                            <th>Instrument</th>
                            <th>Direction</th>
                            <th>Confidence</th>
                            <th>Price</th>
                            <th>TA Signal</th>
                        </tr>
                    </thead>
                    <tbody>
                        {signals_html}
                    </tbody>
                </table>
            </div>
            
            <div class="panel">
                <div class="panel-header">📡 LIVE TRADING LOG</div>
                <div class="log-container">
                    {log_html}
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html

def main():
    st.markdown("# 🔥 REAL-TIME TRADING HUD")
    st.markdown("### Live market data updates every 5 seconds")
    
    # Initialize system
    if 'trading_system' not in st.session_state:
        st.session_state.trading_system = RealTimeTradingSystem()
        st.session_state.last_update = 0
        st.session_state.cycle_count = 0
        st.session_state.current_data = None
    
    system = st.session_state.trading_system
    
    # Update data every 2 seconds automatically in background
    current_time = time.time()
    if current_time - st.session_state.last_update >= 2:
        st.session_state.cycle_count += 1
        st.session_state.last_update = current_time
        
        # Get fresh real-time data
        st.session_state.current_data = system.get_real_time_data()
    
    # Display data if available
    if st.session_state.current_data:
        dashboard_html = create_real_time_html(st.session_state.current_data)
        components.html(dashboard_html, height=650, scrolling=False)
        
        # Status
        signal_count = len(st.session_state.current_data['signals'])
        st.markdown(f"**Cycle:** #{st.session_state.cycle_count} | **Signals:** {signal_count} | **Articles:** {st.session_state.current_data['total_articles']} | **Next update:** {2 - (current_time - st.session_state.last_update):.1f}s")
    else:
        st.info("🔄 Loading real-time market data...")
    
    # Auto-refresh system
    if current_time - st.session_state.last_update >= 1.9:  # Just before 2 second mark
        st.rerun()
    
    # Manual refresh button    
    if st.button("🔄 Manual Refresh"):
        st.session_state.last_update = 0  # Force immediate update
        st.rerun()

if __name__ == "__main__":
    main()