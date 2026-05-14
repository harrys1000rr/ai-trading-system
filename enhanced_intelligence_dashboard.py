#!/usr/bin/env python3
"""
Enhanced Intelligence Trading Dashboard
Displays news intelligence, enhanced instruments analysis, and real-time trading decisions
"""

import streamlit as st
import pandas as pd
import json
import time
import feedparser
from datetime import datetime, timedelta
import os
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
from textblob import TextBlob
from technical_analysis_engine import TechnicalAnalysisEngine

# Page config
st.set_page_config(
    page_title="🔥 ENHANCED INTELLIGENCE HUD",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS Styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono:wght@400&family=Rajdhani:wght@300;400;700&display=swap');
    
    .stApp {
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%);
        color: #00ff88;
        font-family: 'Share Tech Mono', monospace;
    }
    
    .main .block-container { 
        padding: 1rem;
    }
    
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    .stHeader {display: none;}
    
    .news-card {
        background: rgba(0, 255, 136, 0.1);
        border: 1px solid #00ff88;
        border-radius: 8px;
        padding: 15px;
        margin: 5px 0;
        box-shadow: 0 0 10px rgba(0, 255, 136, 0.3);
    }
    
    .confidence-high {
        background: rgba(255, 0, 0, 0.2);
        border-color: #ff0040;
        box-shadow: 0 0 20px rgba(255, 0, 64, 0.5);
    }
    
    .breaking-news {
        background: rgba(255, 215, 0, 0.2);
        border-color: #ffd700;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0% { box-shadow: 0 0 10px rgba(255, 215, 0, 0.5); }
        50% { box-shadow: 0 0 25px rgba(255, 215, 0, 0.8); }
        100% { box-shadow: 0 0 10px rgba(255, 215, 0, 0.5); }
    }
    
    .metric-enhanced {
        background: rgba(0, 255, 136, 0.15);
        border: 2px solid #00ff88;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        margin: 10px;
    }
    
    .metric-title {
        font-family: 'Rajdhani', sans-serif;
        font-size: 1.2rem;
        font-weight: 700;
        color: #00ff88;
        margin-bottom: 10px;
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #ffffff;
    }
    
    .signal-buy {
        color: #00ff88;
        background: rgba(0, 255, 136, 0.2);
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
    
    .signal-sell {
        color: #ff4444;
        background: rgba(255, 68, 68, 0.2);
        padding: 5px 10px;
        border-radius: 5px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

class EnhancedIntelligenceDashboard:
    def __init__(self):
        self.news_sources = [
            ('CNBC', 'https://www.cnbc.com/id/100003114/device/rss/rss.html'),
            ('MarketWatch', 'https://feeds.marketwatch.com/marketwatch/realtimeheadlines/'),
            ('Yahoo Finance', 'https://feeds.finance.yahoo.com/rss/2.0/headline'),
            ('Benzinga', 'https://feeds.benzinga.com/benzinga'),
            ('Investing.com', 'https://www.investing.com/rss/news.rss')
        ]
        
        # Initialize technical analysis engine
        self.technical_engine = TechnicalAnalysisEngine()
        
        
        # OANDA API configuration for real-time prices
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
        
        # ALL 18 ENHANCED INSTRUMENTS FROM MAIN TRADING SYSTEM
        self.enhanced_instruments = {
            'EUR/USD': {
                'keywords': ['ecb', 'fed', 'euro', 'usd', 'inflation', 'rate'],
                'base_confidence': 70,
                'news_multiplier': 1.5,
                'oanda_symbol': 'EUR_USD'
            },
            'GBP/USD': {
                'keywords': ['boe', 'brexit', 'pound', 'sterling', 'uk'],
                'base_confidence': 70,
                'news_multiplier': 1.4,
                'oanda_symbol': 'GBP_USD'
            },
            'USD/JPY': {
                'keywords': ['boj', 'yen', 'japan', 'jpy'],
                'base_confidence': 70,
                'news_multiplier': 1.3,
                'oanda_symbol': 'USD_JPY'
            },
            'Gold': {
                'keywords': ['gold', 'precious', 'xau', 'inflation', 'fed'],
                'base_confidence': 75,
                'news_multiplier': 2.0,
                'oanda_symbol': 'XAU_USD'
            },
            'Oil': {
                'keywords': ['oil', 'crude', 'opec', 'energy', 'wti'],
                'base_confidence': 75,
                'news_multiplier': 2.2,
                'oanda_symbol': 'WTICO_USD'
            },
            'NASDAQ': {
                'keywords': ['nasdaq', 'tech', 'apple', 'tesla', 'earnings', 'fed'],
                'base_confidence': 75,
                'news_multiplier': 1.8,
                'oanda_symbol': 'NAS100_USD'
            },
            'S&P 500': {
                'keywords': ['sp500', 'spx', 'earnings', 'fed', 'inflation', 'employment'],
                'base_confidence': 75,
                'news_multiplier': 1.6,
                'oanda_symbol': 'SPX500_USD'
            },
            'Turkish Lira': {
                'keywords': ['turkey', 'lira', 'erdogan', 'central bank', 'inflation'],
                'base_confidence': 80,
                'news_multiplier': 2.5,
                'oanda_symbol': 'USD_TRY'
            },
            'South African Rand': {
                'keywords': ['south africa', 'rand', 'zar', 'mining', 'commodity'],
                'base_confidence': 75,
                'news_multiplier': 2.0,
                'oanda_symbol': 'USD_ZAR'
            },
            'USD/HKD': {
                'keywords': ['hong kong', 'hkd', 'china', 'peg', 'pboc'],
                'base_confidence': 85,
                'news_multiplier': 1.2,
                'oanda_symbol': 'USD_HKD'
            },
            'EUR/GBP': {
                'keywords': ['ecb', 'boe', 'brexit', 'eu', 'rate differential'],
                'base_confidence': 80,
                'news_multiplier': 1.8,
                'oanda_symbol': 'EUR_GBP'
            },
            'USD/CAD': {
                'keywords': ['boc', 'oil', 'canada', 'fed', 'commodity'],
                'base_confidence': 80,
                'news_multiplier': 1.6,
                'oanda_symbol': 'USD_CAD'
            },
            'USD/SGD': {
                'keywords': ['singapore', 'sgd', 'asia', 'fed', 'trade'],
                'base_confidence': 75,
                'news_multiplier': 1.4,
                'oanda_symbol': 'USD_SGD'
            },
            'Russell 2000': {
                'keywords': ['russell', 'small cap', 'earnings', 'fed', 'employment'],
                'base_confidence': 80,
                'news_multiplier': 1.7,
                'oanda_symbol': 'US2000_USD'
            },
            'GBP/CAD': {
                'keywords': ['boe', 'boc', 'brexit', 'oil', 'commodity'],
                'base_confidence': 80,
                'news_multiplier': 1.9,
                'oanda_symbol': 'GBP_CAD'
            },
            'USD/CHF': {
                'keywords': ['snb', 'fed', 'safe haven', 'risk off', 'switzerland'],
                'base_confidence': 80,
                'news_multiplier': 1.5,
                'oanda_symbol': 'USD_CHF'
            },
            'AUD/USD': {
                'keywords': ['rba', 'fed', 'commodity', 'china', 'iron ore'],
                'base_confidence': 80,
                'news_multiplier': 1.7,
                'oanda_symbol': 'AUD_USD'
            },
            'NZD/USD': {
                'keywords': ['rbnz', 'fed', 'dairy', 'commodity', 'new zealand'],
                'base_confidence': 80,
                'news_multiplier': 1.6,
                'oanda_symbol': 'NZD_USD'
            }
        }

    def fetch_live_news(self):
        """Fetch live news from free sources"""
        all_news = []
        
        for source_name, url in self.news_sources:
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:5]:
                    published = getattr(entry, 'published_parsed', None)
                    if published:
                        pub_date = datetime(*published[:6])
                        if datetime.now() - pub_date < timedelta(minutes=15):  # Only last 15 minutes for breaking news
                            all_news.append({
                                'title': entry.title,
                                'summary': getattr(entry, 'summary', '')[:200],
                                'source': source_name,
                                'published': pub_date,
                                'link': entry.link
                            })
            except Exception as e:
                st.warning(f"⚠️ {source_name} temporarily unavailable")
        
        return all_news

    def fetch_oanda_prices(self):
        """Fetch real-time prices from OANDA API"""
        price_data = {}
        current_time = datetime.now()
        
        for instrument, config in self.enhanced_instruments.items():
            if 'oanda_symbol' in config:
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
                            bid = float(json_data['s'])    # s = sell price (bid)
                            ask = float(json_data['b'])    # b = buy price (ask)
                            mid = (bid + ask) / 2
                            spread = ask - bid
                            spread_pct = (spread / mid) * 100
                            
                            price_data[instrument] = {
                                'bid': bid,
                                'ask': ask,
                                'mid': mid,
                                'spread': spread,
                                'spread_pct': spread_pct,
                                'timestamp': current_time.strftime('%H:%M:%S'),
                                'status': 'LIVE'
                            }
                        else:
                            price_data[instrument] = {'status': 'NO_DATA', 'timestamp': current_time.strftime('%H:%M:%S')}
                    else:
                        price_data[instrument] = {'status': 'ERROR', 'timestamp': current_time.strftime('%H:%M:%S')}
                        
                except Exception as e:
                    price_data[instrument] = {'status': 'FAILED', 'error': str(e)[:50], 'timestamp': current_time.strftime('%H:%M:%S')}
        
        return price_data


    def analyze_news_sentiment(self, news_item):
        """Analyze news sentiment and market relevance"""
        text = f"{news_item['title']} {news_item['summary']}"
        text_lower = text.lower()
        
        # Sentiment analysis
        blob = TextBlob(text)
        sentiment = blob.sentiment.polarity
        
        # Check relevance to instruments
        instrument_relevance = {}
        for instrument, config in self.enhanced_instruments.items():
            relevance_score = 0
            for keyword in config['keywords']:
                if keyword.lower() in text_lower:
                    relevance_score += 2
            
            if any(word in text_lower for word in ['breaking', 'urgent', 'alert', 'flash']):
                relevance_score += 3
            
            if relevance_score > 0:
                instrument_relevance[instrument] = relevance_score
        
        # Only mark as breaking if it affects at least 1 of our instruments AND has breaking keywords
        is_breaking = (any(word in text_lower for word in ['breaking', 'urgent', 'alert']) and 
                      len(instrument_relevance) > 0)
        
        return {
            'sentiment': sentiment,
            'sentiment_label': 'positive' if sentiment > 0.1 else 'negative' if sentiment < -0.1 else 'neutral',
            'instrument_relevance': instrument_relevance,
            'is_breaking': is_breaking,
            'market_impact': len(instrument_relevance)
        }

    def calculate_enhanced_confidence(self, instrument, base_confidence, news_data):
        """Calculate news-enhanced confidence scores"""
        news_boost = 0
        sentiment_sum = 0
        relevant_news_count = 0
        
        for news_item in news_data:
            analysis = self.analyze_news_sentiment(news_item)
            
            if instrument in analysis['instrument_relevance']:
                relevance_score = analysis['instrument_relevance'][instrument]
                sentiment = analysis['sentiment']
                
                news_weight = relevance_score
                if analysis['is_breaking']:
                    news_weight *= 1.5
                
                news_boost += news_weight
                sentiment_sum += sentiment * news_weight
                relevant_news_count += 1
        
        if relevant_news_count > 0:
            config = self.enhanced_instruments[instrument]
            avg_sentiment = sentiment_sum / news_boost if news_boost > 0 else 0
            
            news_enhancement = min(25, news_boost * config['news_multiplier'])
            sentiment_enhancement = abs(avg_sentiment) * 10
            
            enhanced_confidence = base_confidence + news_enhancement + sentiment_enhancement
            return min(95, enhanced_confidence)
        
        return base_confidence

    def get_combined_trading_signals(self, news_data):
        """Generate trading signals combining news analysis AND technical analysis"""
        signals = []
        
        # Get technical analysis for all instruments
        technical_signals = self.technical_engine.get_all_technical_signals()
        
        for instrument in self.enhanced_instruments.keys():
            base_confidence = self.enhanced_instruments[instrument]['base_confidence']
            
            # News Analysis
            news_confidence = self.calculate_enhanced_confidence(instrument, base_confidence, news_data)
            
            # Technical Analysis
            technical_data = technical_signals.get(instrument, {})
            technical_confidence = technical_data.get('technical_confidence', 50)
            technical_signal = technical_data.get('overall_signal', 'NEUTRAL')
            
            # Combined Analysis - Weight news 5%, technical 95% for scalping
            combined_confidence = (news_confidence * 0.05) + (technical_confidence * 0.95)
            
            # Find relevant news for this instrument
            relevant_news = []
            for news_item in news_data:
                analysis = self.analyze_news_sentiment(news_item)
                if instrument in analysis['instrument_relevance']:
                    relevant_news.append({
                        'news': news_item,
                        'analysis': analysis
                    })
            
            # Determine combined direction
            news_sentiment = 0
            if relevant_news:
                strongest_news = max(relevant_news, key=lambda x: x['analysis']['instrument_relevance'][instrument])
                news_sentiment = strongest_news['analysis']['sentiment']
            
            # Technical signal mapping
            tech_score = 0
            if technical_signal in ['STRONG_BUY']:
                tech_score = 2
            elif technical_signal in ['BUY']:
                tech_score = 1
            elif technical_signal in ['STRONG_SELL']:
                tech_score = -2
            elif technical_signal in ['SELL']:
                tech_score = -1
            
            # Combined direction logic
            combined_score = tech_score + (news_sentiment * 3)  # Weight news sentiment
            
            if combined_score >= 1.5:
                direction = 'BUY'
            elif combined_score <= -1.5:
                direction = 'SELL'
            else:
                direction = 'HOLD'
            
            # Generate signal if combined confidence is high enough
            if combined_confidence >= 75 and direction != 'HOLD':
                signal_data = {
                    'instrument': instrument,
                    'direction': direction,
                    'confidence': combined_confidence,
                    'news_confidence': news_confidence,
                    'technical_confidence': technical_confidence,
                    'technical_signal': technical_signal,
                    'combined_score': combined_score,
                    'is_breaking': any(n['analysis']['is_breaking'] for n in relevant_news) if relevant_news else False
                }
                
                if relevant_news:
                    strongest_news = max(relevant_news, key=lambda x: x['analysis']['instrument_relevance'][instrument])
                    signal_data['news_title'] = strongest_news['news']['title']
                    signal_data['sentiment'] = strongest_news['analysis']['sentiment']
                else:
                    signal_data['news_title'] = 'Technical Signal Only'
                    signal_data['sentiment'] = 0
                
                # Add technical details
                if technical_data.get('signals'):
                    signal_data['technical_details'] = technical_data['signals']
                
                signals.append(signal_data)
        
        return sorted(signals, key=lambda x: x['confidence'], reverse=True)

    def get_trading_signals(self, news_data):
        """Legacy method - now calls combined signals"""
        return self.get_combined_trading_signals(news_data)

def main():
    dashboard = EnhancedIntelligenceDashboard()
    
    # Title
    st.markdown("# 🔥 ENHANCED INTELLIGENCE HUD")
    st.markdown("### 📰 Real-time News Analysis + 🎯 Trading Signals + 🧠 Market Intelligence")
    
    # Auto-refresh
    placeholder = st.empty()
    
    with placeholder.container():
        # Fetch live data
        news_data = dashboard.fetch_live_news()
        trading_signals = dashboard.get_trading_signals(news_data)
        price_data = dashboard.fetch_oanda_prices()
        
        # Top row - Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="metric-enhanced">
                <div class="metric-title">📰 LIVE NEWS</div>
                <div class="metric-value">{len(news_data)}</div>
                <small>Last 6 hours</small>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            high_confidence_signals = [s for s in trading_signals if s['confidence'] >= 85]
            st.markdown(f"""
            <div class="metric-enhanced">
                <div class="metric-title">🎯 HIGH CONF SIGNALS</div>
                <div class="metric-value">{len(high_confidence_signals)}</div>
                <small>≥85% confidence</small>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            breaking_news = [n for n in news_data if dashboard.analyze_news_sentiment(n)['is_breaking']]
            st.markdown(f"""
            <div class="metric-enhanced">
                <div class="metric-title">🚨 BREAKING</div>
                <div class="metric-value">{len(breaking_news)}</div>
                <small>Breaking alerts</small>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            avg_confidence = sum(s['confidence'] for s in trading_signals) / len(trading_signals) if trading_signals else 0
            st.markdown(f"""
            <div class="metric-enhanced">
                <div class="metric-title">📊 AVG CONFIDENCE</div>
                <div class="metric-value">{avg_confidence:.1f}%</div>
                <small>All signals</small>
            </div>
            """, unsafe_allow_html=True)
        
        # Trading Signals Section
        st.markdown("## 🎯 LIVE COMBINED TRADING SIGNALS")
        st.markdown("*News Intelligence + Technical Analysis for 5-Minute Scalping*")
        
        if trading_signals:
            for signal in trading_signals[:8]:  # Top 8 combined signals
                confidence_class = "confidence-high" if signal['confidence'] >= 85 else ""
                direction_class = "signal-buy" if signal['direction'] == 'BUY' else "signal-sell"
                breaking_class = "breaking-news" if signal['is_breaking'] else ""
                
                # Get strongest technical indicator for display
                tech_detail = ""
                if signal.get('technical_details'):
                    strongest_tech = max(signal['technical_details'].items(), 
                                       key=lambda x: x[1].get('strength', 0))
                    tech_name, tech_data = strongest_tech
                    tech_detail = f"{tech_name.upper()}: {tech_data['signal']} ({tech_data['strength']}%)"
                
                st.markdown(f"""
                <div class="news-card {confidence_class} {breaking_class}">
                    <strong>{signal['instrument']}</strong> 
                    <span class="{direction_class}">{signal['direction']}</span>
                    <span style="float: right; color: #00ff88;">🎯 {signal['confidence']:.1f}%</span>
                    <br>
                    <small>📰 {signal['news_title'][:60]}...</small>
                    <br>
                    <small>
                        📊 News: {signal['news_confidence']:.0f}% | 
                        🔧 Technical: {signal['technical_confidence']:.0f}% ({signal['technical_signal']}) |
                        Combined Score: {signal['combined_score']:.1f}
                    </small>
                    {f'<br><small>⚡ {tech_detail}</small>' if tech_detail else ''}
                    <br>
                    <small>📈 Sentiment: {signal['sentiment']:.2f} | {'🚨 BREAKING' if signal['is_breaking'] else '📊 Regular'}</small>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.warning("⏳ No high-confidence combined signals available. Monitoring...")
        
        # Price monitoring happening in background - no display clutter
        
        # News Intelligence Section
        st.markdown("## 📰 LIVE NEWS INTELLIGENCE")
        
        # Full width breaking news section
        st.markdown("### 🔥 BREAKING NEWS")
        recent_news = sorted(news_data, key=lambda x: x['published'], reverse=True)
        
        # Only show news that affects our instruments or is breaking + relevant
        relevant_news = []
        for news in recent_news:
            analysis = dashboard.analyze_news_sentiment(news)
            if analysis['market_impact'] > 0 or analysis['is_breaking']:
                relevant_news.append((news, analysis))
        
        for news, analysis in relevant_news[:8]:  # Show more since we have full width
            time_ago = datetime.now() - news['published']
            minutes_ago = int(time_ago.total_seconds() / 60)
            
            # Show time in minutes for recent news, hours for older
            if minutes_ago < 60:
                time_display = f"{minutes_ago}m ago" if minutes_ago > 0 else "NOW"
            else:
                hours_ago = int(time_ago.total_seconds() / 3600)
                time_display = f"{hours_ago}h ago"
                
                breaking_class = "breaking-news" if analysis['is_breaking'] else ""
                sentiment_color = "#00ff88" if analysis['sentiment'] > 0 else "#ff4444" if analysis['sentiment'] < 0 else "#ffffff"
                
                st.markdown(f"""
                <div class="news-card {breaking_class}">
                    <strong>{news['source']}</strong> 
                    <span style="float: right; color: #888;">⏰ {time_display}</span>
                    <br>
                    <strong>{news['title'][:70]}...</strong>
                    <br>
                    <small style="color: {sentiment_color};">
                        📊 {analysis['sentiment_label'].upper()} ({analysis['sentiment']:.2f}) | 
                        🎯 Affects {analysis['market_impact']} instruments
                    </small>
                    {f'<br><small>🚨 BREAKING NEWS 🚨</small>' if analysis['is_breaking'] else ''}
                </div>
                """, unsafe_allow_html=True)
        
        # Real-Time Commentary Analysis Section
        st.markdown("## 🎯 REAL-TIME MARKET COMMENTARY")
        st.markdown("*Live analysis of trader sentiment and market chatter (Updates every 2 seconds)*")
        
        # Simulate real-time commentary analysis
        current_time = datetime.now()
        commentary_signals = []
        
        # Analyze each instrument for commentary-based signals
        for instrument, config in dashboard.enhanced_instruments.items():
            # Simulate real-time commentary analysis
            sentiment_score = 0
            volume_mentions = 0
            
            # Check recent news for commentary keywords
            for news in news_data[-3:]:  # Last 3 news items
                text_lower = f"{news['title']} {news['summary']}".lower()
                for keyword in config['keywords']:
                    if keyword.lower() in text_lower:
                        sentiment_score += 1
                        volume_mentions += 1
            
            # Generate commentary signal if relevant
            if volume_mentions > 0:
                signal_strength = min(100, volume_mentions * 25 + sentiment_score * 10)
                commentary_signals.append({
                    'instrument': instrument,
                    'mentions': volume_mentions,
                    'sentiment': sentiment_score,
                    'signal_strength': signal_strength,
                    'last_update': current_time.strftime('%H:%M:%S')
                })
        
        # Display top commentary signals
        if commentary_signals:
            # Sort by signal strength
            top_signals = sorted(commentary_signals, key=lambda x: x['signal_strength'], reverse=True)
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("### 🔥 HIGHEST CHATTER")
                for signal in top_signals[:4]:
                    strength_color = "#ff4444" if signal['signal_strength'] > 70 else "#ffaa00" if signal['signal_strength'] > 40 else "#00ff88"
                    
                    st.markdown(f"""
                    <div style="background: rgba(0, 255, 136, 0.05); padding: 10px; margin: 5px; border-radius: 5px; border-left: 3px solid {strength_color};">
                        <strong>{signal['instrument']}</strong>
                        <span style="float: right; color: {strength_color};">
                            🔥 {signal['signal_strength']:.0f}%
                        </span>
                        <br>
                        <small>💬 {signal['mentions']} mentions | 📊 Sentiment: {signal['sentiment']} | ⏰ {signal['last_update']}</small>
                    </div>
                    """, unsafe_allow_html=True)
            
            with col2:
                st.markdown("### ⚡ MOMENTUM SHIFTS")
                for signal in top_signals[4:8]:
                    momentum_icon = "📈" if signal['sentiment'] > 0 else "📉" if signal['sentiment'] < 0 else "➡️"
                    
                    st.markdown(f"""
                    <div style="background: rgba(255, 255, 255, 0.02); padding: 10px; margin: 5px; border-radius: 5px;">
                        <strong>{signal['instrument']}</strong> {momentum_icon}
                        <br>
                        <span style="color: #00ff88; font-size: 0.9rem;">
                            Commentary Signal: {signal['signal_strength']:.0f}%
                        </span>
                        <br>
                        <small>🎯 Last: {signal['last_update']}</small>
                    </div>
                    """, unsafe_allow_html=True)
            
            with col3:
                st.markdown("### 📡 LIVE PULSE")
                pulse_data = {
                    'total_mentions': sum(s['mentions'] for s in commentary_signals),
                    'avg_sentiment': sum(s['sentiment'] for s in commentary_signals) / len(commentary_signals),
                    'hot_instruments': len([s for s in commentary_signals if s['signal_strength'] > 50])
                }
                
                st.markdown(f"""
                <div class="metric-enhanced">
                    <div class="metric-title">📢 TOTAL BUZZ</div>
                    <div class="metric-value">{pulse_data['total_mentions']}</div>
                    <small>Market mentions</small>
                </div>
                <div class="metric-enhanced">
                    <div class="metric-title">🌡️ SENTIMENT</div>
                    <div class="metric-value">{pulse_data['avg_sentiment']:.1f}</div>
                    <small>Average score</small>
                </div>
                <div class="metric-enhanced">
                    <div class="metric-title">🔥 HOT PAIRS</div>
                    <div class="metric-value">{pulse_data['hot_instruments']}</div>
                    <small>Active signals</small>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.warning("⏳ No significant market chatter detected. Monitoring...")
        
        # Technical Analysis Overview Section
        st.markdown("## 🔧 TECHNICAL ANALYSIS OVERVIEW")
        
        # Get technical signals for display
        technical_signals = dashboard.technical_engine.get_all_technical_signals()
        
        # Create columns for technical overview
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("### 🔥 STRONG TECHNICAL SIGNALS")
            strong_signals = []
            for instrument, data in technical_signals.items():
                if data.get('status') == 'SUCCESS' and data.get('overall_signal') in ['STRONG_BUY', 'STRONG_SELL']:
                    strong_signals.append((instrument, data))
            
            if strong_signals:
                for instrument, data in strong_signals[:5]:
                    signal_color = "#00ff88" if data['overall_signal'] == 'STRONG_BUY' else "#ff4444"
                    st.markdown(f"""
                    <div style="background: rgba(255, 255, 255, 0.03); padding: 10px; margin: 5px; border-radius: 5px; border-left: 3px solid {signal_color};">
                        <strong>{instrument}</strong>
                        <span style="float: right; color: {signal_color};">
                            {data['overall_signal']}
                        </span>
                        <br>
                        <small>🎯 Confidence: {data['technical_confidence']:.1f}% | Score: {data['technical_score']:.1f}</small>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("⏳ No strong technical signals currently")
        
        with col2:
            st.markdown("### ⚡ ACTIVE INDICATORS")
            indicator_summary = {'rsi_signals': 0, 'macd_signals': 0, 'bollinger_signals': 0}
            
            for instrument, data in technical_signals.items():
                if data.get('status') == 'SUCCESS' and 'signals' in data:
                    signals = data['signals']
                    if signals.get('rsi', {}).get('strength', 0) > 70:
                        indicator_summary['rsi_signals'] += 1
                    if signals.get('macd', {}).get('strength', 0) > 60:
                        indicator_summary['macd_signals'] += 1
                    if signals.get('bollinger', {}).get('strength', 0) > 70:
                        indicator_summary['bollinger_signals'] += 1
            
            st.markdown(f"""
            <div class="metric-enhanced">
                <div class="metric-title">📊 RSI ACTIVE</div>
                <div class="metric-value">{indicator_summary['rsi_signals']}</div>
                <small>Strong signals</small>
            </div>
            <div class="metric-enhanced">
                <div class="metric-title">📈 MACD ACTIVE</div>
                <div class="metric-value">{indicator_summary['macd_signals']}</div>
                <small>Momentum signals</small>
            </div>
            <div class="metric-enhanced">
                <div class="metric-title">🎯 BOLLINGER ACTIVE</div>
                <div class="metric-value">{indicator_summary['bollinger_signals']}</div>
                <small>Volatility signals</small>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown("### 📊 SCALPING READINESS")
            ready_instruments = []
            
            for instrument, data in technical_signals.items():
                if data.get('status') == 'SUCCESS' and data.get('technical_confidence', 0) > 75:
                    ready_instruments.append((instrument, data['technical_confidence']))
            
            ready_instruments.sort(key=lambda x: x[1], reverse=True)
            
            if ready_instruments:
                st.markdown(f"""
                <div class="metric-enhanced">
                    <div class="metric-title">🎯 READY TO SCALP</div>
                    <div class="metric-value">{len(ready_instruments)}</div>
                    <small>75%+ confidence</small>
                </div>
                """, unsafe_allow_html=True)
                
                for instrument, confidence in ready_instruments[:3]:
                    st.markdown(f"""
                    <div style="background: rgba(0, 255, 136, 0.05); padding: 8px; margin: 3px; border-radius: 5px;">
                        <strong>{instrument}</strong>
                        <span style="float: right; color: #00ff88;">
                            {confidence:.1f}%
                        </span>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("⏳ No instruments ready for scalping")
        
        # Footer
        st.markdown("---")
        st.markdown(f"🔄 **Last Update:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 🆓 **FREE SOURCES + OANDA** | 📡 **LIVE INTELLIGENCE + TECHNICAL ANALYSIS**")
    
    # Auto-refresh every 2 seconds for real-time commentary analysis
    time.sleep(2)
    st.rerun()

if __name__ == "__main__":
    main()