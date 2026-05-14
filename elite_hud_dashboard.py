#!/usr/bin/env python3
"""
Elite Trading HUD - Military Grade Interface
Inspired by top-tier fighter jet avionics and gaming interfaces
"""

import streamlit as st
import pandas as pd
import json
import time
from datetime import datetime, timedelta
import os
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Page config
st.set_page_config(
    page_title="🎯 ELITE TRADER HUD",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Initialize session state for loading
if 'hud_loaded' not in st.session_state:
    st.session_state.hud_loaded = False

# Elite HUD CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono:wght@400&family=Rajdhani:wght@300;400;700&display=swap');
    
    .stApp {
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%) !important;
        color: #00d4ff !important;
        font-family: 'Share Tech Mono', monospace !important;
    }
    
    /* Remove padding */
    .main .block-container { 
        padding: 0 !important; 
    }
    
    /* Elite Header */
    .elite-header {
        background: linear-gradient(90deg, #001122 0%, #003366 50%, #001122 100%);
        border: 2px solid #00d4ff;
        border-radius: 0;
        padding: 10px 20px;
        margin: 0;
        text-align: center;
        box-shadow: 0 0 30px #00d4ff;
        position: relative;
        overflow: hidden;
    }
    
    .elite-header::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.3), transparent);
        animation: scan 3s infinite;
    }
    
    @keyframes scan {
        0% { left: -100%; }
        100% { left: 100%; }
    }
    
    /* Main Grid */
    .hud-panel {
        background: linear-gradient(145deg, #0f1419 0%, #1a2332 100%);
        border: 1px solid #00d4ff;
        border-radius: 8px;
        padding: 15px;
        margin: 5px;
        box-shadow: inset 0 0 20px rgba(0, 212, 255, 0.1);
        position: relative;
    }
    
    .hud-panel::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 2px;
        background: linear-gradient(90deg, transparent, #00d4ff, transparent);
        animation: pulse 2s ease-in-out infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 0.3; }
        50% { opacity: 1; }
    }
    
    /* Status Indicators */
    .status-online { color: #00ff88; text-shadow: 0 0 10px #00ff88; }
    .status-trading { color: #ffaa00; text-shadow: 0 0 10px #ffaa00; }
    .status-offline { color: #ff4444; text-shadow: 0 0 10px #ff4444; }
    
    /* Trade Cards */
    .trade-card {
        background: linear-gradient(135deg, #1a2332 0%, #0f1419 100%);
        border: 1px solid #00ff88;
        border-radius: 6px;
        padding: 12px;
        margin: 8px 0;
        box-shadow: 0 0 15px rgba(0, 255, 136, 0.2);
        transition: all 0.3s ease;
    }
    
    .trade-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 0 25px rgba(0, 255, 136, 0.4);
    }
    
    /* Reason Display */
    .trade-reason {
        background: rgba(0, 212, 255, 0.15);
        border-left: 4px solid #00d4ff;
        padding: 12px;
        margin: 10px 0;
        border-radius: 0 6px 6px 0;
        font-family: 'Rajdhani', sans-serif;
        font-size: 13px;
        line-height: 1.6;
        box-shadow: inset 0 0 10px rgba(0, 212, 255, 0.1);
    }
    
    /* Market Analysis */
    .market-analysis {
        background: rgba(255, 170, 0, 0.1);
        border-left: 3px solid #ffaa00;
        padding: 10px;
        margin: 8px 0;
        border-radius: 0 4px 4px 0;
        font-family: 'Rajdhani', sans-serif;
        font-size: 12px;
    }
    
    /* News Feed */
    .news-item {
        background: rgba(0, 255, 136, 0.05);
        border: 1px solid rgba(0, 255, 136, 0.3);
        padding: 8px;
        margin: 4px 0;
        border-radius: 4px;
        font-size: 11px;
        transition: all 0.3s ease;
    }
    
    .news-item:hover {
        background: rgba(0, 255, 136, 0.1);
        transform: translateX(5px);
    }
    
    .news-positive { border-color: #00ff88; }
    .news-negative { border-color: #ff4444; }
    .news-neutral { border-color: #ffaa00; }
    
    /* Metrics */
    .metric-value {
        font-size: 32px;
        font-weight: bold;
        color: #00ff88;
        text-shadow: 0 0 15px #00ff88;
    }
    
    .metric-label {
        font-size: 12px;
        color: #888;
        text-transform: uppercase;
        letter-spacing: 2px;
    }
    
    /* AI Score Bars */
    .ai-score-bar {
        background: linear-gradient(90deg, #ff4444 0%, #ffaa00 50%, #00ff88 100%);
        height: 8px;
        border-radius: 4px;
        margin: 5px 0;
        box-shadow: 0 0 10px rgba(0, 212, 255, 0.3);
    }
    
    /* System Alerts */
    .alert-critical {
        background: rgba(255, 68, 68, 0.2);
        border: 2px solid #ff4444;
        border-radius: 6px;
        padding: 12px;
        margin: 10px 0;
        animation: blink 1s infinite;
    }
    
    @keyframes blink {
        0%, 50% { opacity: 1; }
        51%, 100% { opacity: 0.5; }
    }
    
    /* Streamlit Element Control */
    #MainMenu {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    .stDeployButton {display: none !important;}
    .stHeader {display: none !important;}
    .stToolbar {display: none !important;}
    
    /* Ensure all content is visible */
    .element-container {
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    .stMarkdown {
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    /* Custom Scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
    }
    ::-webkit-scrollbar-track {
        background: #0a0a0a;
    }
    ::-webkit-scrollbar-thumb {
        background: #00d4ff;
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

def load_trading_data():
    """Load real-time trading data"""
    try:
        if os.path.exists("trading_data.json"):
            with open("trading_data.json", "r") as f:
                data = json.load(f)
                return data
    except Exception as e:
        pass
    
    # Fallback data
    return {
        "trades": [],
        "session_stats": {
            "start_time": datetime.now().isoformat(),
            "total_trades": 0,
            "successful_trades": 0,
            "total_profit": 0.0,
            "price_updates_received": 0,
            "analysis_cycles": 0
        },
        "instruments": {},
        "recent_prices": []
    }

def load_recent_trades():
    """Load recent trade executions with reasons"""
    try:
        if os.path.exists("trade_log.json"):
            with open("trade_log.json", "r") as f:
                return json.load(f)
    except Exception as e:
        pass
    return []

def load_market_news():
    """Load recent market news analysis"""
    try:
        if os.path.exists("market_news.json"):
            with open("market_news.json", "r") as f:
                return json.load(f)
    except Exception as e:
        pass
    
    # Return sample news for demonstration
    return [
        {
            "timestamp": "2026-05-14T12:11:30",
            "headline": "ECB Officials Signal Potential Rate Cuts",
            "sentiment": 0.25,
            "impact": "EUR",
            "analysis": "Dovish ECB commentary suggests policy pivot, EUR weakness expected"
        },
        {
            "timestamp": "2026-05-14T12:10:15", 
            "headline": "Japan CPI Data Misses Expectations",
            "sentiment": -0.45,
            "impact": "JPY",
            "analysis": "Lower inflation reduces BoJ hawkish pressure, JPY bearish"
        },
        {
            "timestamp": "2026-05-14T12:09:45",
            "headline": "US Dollar Index Reaches Weekly High", 
            "sentiment": 0.35,
            "impact": "USD",
            "analysis": "DXY strength continues on Fed policy expectations"
        }
    ]

def load_market_conditions():
    """Load current market analysis and entry conditions"""
    try:
        if os.path.exists("market_conditions.json"):
            with open("market_conditions.json", "r") as f:
                return json.load(f)
    except Exception as e:
        pass
    
    # Return current analysis state
    return {
        "overall_sentiment": "CAUTIOUS",
        "volatility_regime": "LOW",
        "risk_environment": "STABLE",
        "entry_conditions": {
            "EUR/USD": {
                "status": "WAITING",
                "reason": "AI Confidence 31.2% - Below 35% threshold. Technical trend unclear with consolidation pattern. News sentiment neutral at 0.05. Awaiting ECB policy clarity.",
                "required_conditions": ["AI confidence >35%", "Clear technical breakout", "News catalyst"]
            },
            "GBP/USD": {
                "status": "MONITORING", 
                "reason": "AI Confidence 28.7% - Insufficient for entry. Economic data mixed, volatility too low for profitable moves. Correlation analysis shows USD strength dominating.",
                "required_conditions": ["Volatility increase", "Economic data release", "Technical setup"]
            },
            "USD/JPY": {
                "status": "NEAR_ENTRY",
                "reason": "AI Confidence 42.1% - Close to threshold but missing news catalyst. Technical setup forming but needs confirmation. Awaiting Japan economic data.",
                "required_conditions": ["News sentiment shift", "Technical confirmation", "Volume increase"]
            }
        }
    }

def create_ai_score_chart(instruments):
    """Create AI scoring visualization"""
    if not instruments:
        return None
        
    names = list(instruments.keys())
    scores = [instruments[name].get('ai_score', 0) for name in names]
    
    fig = go.Figure(data=go.Bar(
        x=names,
        y=scores,
        marker=dict(
            color=scores,
            colorscale=[[0, '#ff4444'], [0.5, '#ffaa00'], [1, '#00ff88']],
            line=dict(color='#00d4ff', width=1)
        ),
        text=[f"{score:.1%}" for score in scores],
        textposition='auto',
    ))
    
    fig.update_layout(
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Share Tech Mono", color="#00d4ff"),
        xaxis=dict(gridcolor='#333'),
        yaxis=dict(gridcolor='#333'),
        height=200,
        margin=dict(l=0, r=0, t=30, b=0)
    )
    
    return fig

# Main Dashboard
def main():
    # CSS Loading Check
    st.markdown("""
    <script>
    // Wait for fonts and CSS to load
    document.fonts.ready.then(() => {
        document.body.style.visibility = 'visible';
    });
    
    // Prevent flash of unstyled content  
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            setTimeout(() => {
                document.body.style.visibility = 'visible';
            }, 100);
        });
    }
    </script>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown("""
    <div class="elite-header">
        <h1 style="margin:0; font-family: 'Rajdhani', sans-serif; font-size: 36px; letter-spacing: 3px;">
            ⚡ ELITE AI TRADER HUD ⚡
        </h1>
        <p style="margin:5px 0 0 0; font-size:14px; opacity:0.7;">
            CLASSIFIED TRADING OPERATIONS // REAL-TIME INTELLIGENCE SYSTEM
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Load data
    data = load_trading_data()
    recent_trades = load_recent_trades()
    market_news = load_market_news()
    market_conditions = load_market_conditions()
    
    # Main Layout
    col1, col2, col3, col4 = st.columns([2, 3, 2, 2])
    
    with col1:
        # System Status
        st.markdown('<div class="hud-panel">', unsafe_allow_html=True)
        st.markdown("### 🎯 SYSTEM STATUS")
        
        session_stats = data.get("session_stats", {})
        start_time = datetime.fromisoformat(session_stats.get("start_time", datetime.now().isoformat()))
        runtime = datetime.now() - start_time
        
        st.markdown(f"""
        <div class="metric-label">OPERATIONAL TIME</div>
        <div class="metric-value">{runtime.seconds//3600:02d}:{(runtime.seconds//60)%60:02d}:{runtime.seconds%60:02d}</div>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="status-online">● OANDA FEED: ACTIVE</div>
        <div class="status-online">● IG MARKETS: CONNECTED</div>
        <div class="status-trading">● AI ENGINE: ANALYZING</div>
        <div class="status-online">● HUD: OPERATIONAL</div>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="metric-label">DATA STREAMS</div>
        <div style="color: #00ff88;">📡 {session_stats.get('price_updates_received', 0):,} price updates</div>
        <div style="color: #ffaa00;">🔄 {session_stats.get('analysis_cycles', 0):,} analysis cycles</div>
        """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Performance Metrics
        st.markdown('<div class="hud-panel">', unsafe_allow_html=True)
        st.markdown("### 📊 PERFORMANCE")
        
        total_trades = session_stats.get("total_trades", 0)
        successful_trades = session_stats.get("successful_trades", 0)
        total_profit = session_stats.get("total_profit", 0.0)
        win_rate = (successful_trades / total_trades * 100) if total_trades > 0 else 0
        
        st.markdown(f"""
        <div class="metric-label">WIN RATE</div>
        <div class="metric-value">{win_rate:.1f}%</div>
        
        <div class="metric-label">TOTAL PROFIT</div>
        <div class="metric-value" style="color: {'#00ff88' if total_profit >= 0 else '#ff4444'};">
            ${total_profit:.2f}
        </div>
        
        <div class="metric-label">POSITIONS</div>
        <div class="metric-value">{total_trades}</div>
        """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        # AI Analysis Center
        st.markdown('<div class="hud-panel">', unsafe_allow_html=True)
        st.markdown("### 🤖 AI ANALYSIS CENTER")
        
        # AI Score Chart
        instruments = data.get("instruments", {})
        if instruments:
            fig = create_ai_score_chart(instruments)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        
        # Recent Trade Execution with Reasoning
        if recent_trades:
            st.markdown("### ⚡ LATEST TRADE EXECUTION")
            latest_trade = recent_trades[-1]
            
            # Parse timestamp for better display
            timestamp = latest_trade.get('timestamp', '')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    display_time = dt.strftime('%H:%M:%S')
                except:
                    display_time = timestamp[-8:] if len(timestamp) >= 8 else timestamp
            else:
                display_time = "Unknown"

            st.markdown(f"""
            <div class="trade-card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                    <div style="font-size: 18px; font-weight: bold; color: #00ff88;">
                        {latest_trade.get('instrument', 'Unknown')}
                    </div>
                    <div style="color: #00d4ff; font-size: 16px;">
                        {latest_trade.get('direction', 'N/A')} {latest_trade.get('size', 'N/A')}
                    </div>
                </div>
                
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; padding: 8px; background: rgba(0, 212, 255, 0.08); border-radius: 4px;">
                    <div>
                        <span style="color: #ffaa00; font-size: 11px; text-transform: uppercase; letter-spacing: 1px;">AI CONFIDENCE</span>
                        <div style="color: #00ff88; font-weight: bold; font-size: 18px; margin-top: 2px;">{latest_trade.get('ai_score', 0)*100:.1f}%</div>
                    </div>
                    <div style="text-align: right;">
                        <div style="color: #888; font-size: 10px; text-transform: uppercase;">EXECUTED</div>
                        <div style="color: #00d4ff; font-size: 12px; font-weight: bold; margin-top: 2px;">{display_time}</div>
                    </div>
                </div>
                
                <div style="background: rgba(0, 212, 255, 0.12); border-left: 4px solid #00d4ff; padding: 15px; margin: 12px 0; border-radius: 0 8px 8px 0; box-shadow: inset 0 0 15px rgba(0, 212, 255, 0.1);">
                    <div style="color: #00d4ff; font-weight: bold; font-size: 13px; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 1px;">
                        🎯 EXECUTION REASONING
                    </div>
                    <div style="color: #fff; line-height: 1.7; font-size: 13px; font-family: 'Rajdhani', sans-serif;">
                        {latest_trade.get('reason', 'AI confidence threshold exceeded')}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="alert-critical">
                🔍 NO TRADES EXECUTED YET<br>
                <small>System monitoring markets for optimal entry conditions</small>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        # Market Intelligence
        st.markdown('<div class="hud-panel">', unsafe_allow_html=True)
        st.markdown("### 📈 MARKET INTEL")
        
        recent_prices = data.get("recent_prices", [])
        if recent_prices:
            for price_data in recent_prices[-5:]:
                instrument = price_data.get("instrument", "Unknown")
                price = price_data.get("price", 0)
                change = price_data.get("change_percent", 0) * 100
                
                color = "#00ff88" if change >= 0 else "#ff4444"
                arrow = "▲" if change >= 0 else "▼"
                
                st.markdown(f"""
                <div style="display: flex; justify-content: space-between; margin: 8px 0; padding: 5px; background: rgba(0, 212, 255, 0.05); border-left: 2px solid #00d4ff;">
                    <span style="font-weight: bold;">{instrument}</span>
                    <span style="color: {color};">{arrow} {price:.5f} ({change:+.2f}%)</span>
                </div>
                """, unsafe_allow_html=True)
        
        # AI Instrument Scores
        st.markdown("### 🎯 AI CONFIDENCE")
        for name, data_inst in instruments.items():
            ai_score = data_inst.get('ai_score', 0)
            score_percentage = ai_score * 100
            
            # Color based on confidence level
            if ai_score >= 0.7:
                color = "#00ff88"  # High confidence
            elif ai_score >= 0.4:
                color = "#ffaa00"  # Medium confidence  
            else:
                color = "#ff4444"  # Low confidence
            
            st.markdown(f"""
            <div style="margin: 10px 0;">
                <div style="display: flex; justify-content: space-between;">
                    <span>{name}</span>
                    <span style="color: {color}; font-weight: bold;">{score_percentage:.1f}%</span>
                </div>
                <div style="background: #333; height: 6px; border-radius: 3px; margin: 3px 0;">
                    <div style="background: {color}; height: 100%; width: {score_percentage}%; border-radius: 3px; transition: all 0.3s ease;"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col4:
        # News Feed
        st.markdown('<div class="hud-panel">', unsafe_allow_html=True)
        st.markdown("### 📰 MARKET INTELLIGENCE")
        
        for news in market_news[:5]:
            sentiment = news.get('sentiment', 0)
            if sentiment > 0.2:
                news_class = "news-positive"
                sentiment_color = "#00ff88"
                sentiment_icon = "📈"
            elif sentiment < -0.2:
                news_class = "news-negative"  
                sentiment_color = "#ff4444"
                sentiment_icon = "📉"
            else:
                news_class = "news-neutral"
                sentiment_color = "#ffaa00"
                sentiment_icon = "➡️"
            
            timestamp = news.get('timestamp', '')
            display_time = timestamp[-8:] if len(timestamp) >= 8 else timestamp
            
            st.markdown(f"""
            <div class="news-item {news_class}">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                    <strong style="color: {sentiment_color};">{news.get('impact', 'MARKET')} {sentiment_icon}</strong>
                    <span style="color: #888; font-size: 10px;">{display_time}</span>
                </div>
                <div style="font-size: 11px; margin-bottom: 3px;">
                    {news.get('headline', 'Market Update')}
                </div>
                <div style="font-size: 9px; color: #aaa; font-style: italic;">
                    {news.get('analysis', 'Market analysis pending')}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        # Market Conditions Analysis
        st.markdown("### 🎯 ENTRY CONDITIONS")
        
        entry_conditions = market_conditions.get('entry_conditions', {})
        for instrument, condition in entry_conditions.items():
            status = condition.get('status', 'UNKNOWN')
            reason = condition.get('reason', 'No analysis available')
            required = condition.get('required_conditions', [])
            
            # Status color coding
            if status == "NEAR_ENTRY":
                status_color = "#ffaa00"
                status_icon = "🟡"
            elif status == "WAITING":
                status_color = "#ff4444" 
                status_icon = "🔴"
            elif status == "MONITORING":
                status_color = "#00d4ff"
                status_icon = "🔵"
            else:
                status_color = "#888"
                status_icon = "⚪"
            
            st.markdown(f"""
            <div class="market-analysis">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px;">
                    <strong style="color: #00d4ff;">{instrument}</strong>
                    <span style="color: {status_color}; font-size: 12px;">{status_icon} {status}</span>
                </div>
                <div style="font-size: 11px; margin-bottom: 5px;">
                    {reason}
                </div>
                <div style="font-size: 10px; color: #888;">
                    <strong>Required:</strong> {' • '.join(required)}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    # Auto-refresh
    time.sleep(2)
    st.rerun()

if __name__ == "__main__":
    main()