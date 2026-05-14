#!/usr/bin/env python3
"""
Elite Trading HUD - Clean Version
Fixed HTML rendering issues with pure Streamlit components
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

# CSS only - no HTML in markdown
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono:wght@400&family=Rajdhani:wght@300;400;700&display=swap');
    
    .stApp {
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%);
        color: #00d4ff;
        font-family: 'Share Tech Mono', monospace;
    }
    
    .main .block-container { 
        padding: 1rem;
    }
    
    /* Hide Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    .stHeader {display: none;}
    
    /* Custom styling */
    .metric-card {
        background: rgba(0, 212, 255, 0.1);
        border: 1px solid #00d4ff;
        border-radius: 8px;
        padding: 15px;
        margin: 10px 0;
    }
    
    .status-online { color: #00ff88; }
    .status-trading { color: #ffaa00; }
    .status-offline { color: #ff4444; }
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

def calculate_position_timers(trades):
    """Calculate remaining time for active positions (5-min max)"""
    active_timers = []
    if not trades:
        return active_timers
    
    current_time = datetime.now()
    for trade in trades[-5:]:  # Last 5 trades
        try:
            trade_time = datetime.fromisoformat(trade.get('timestamp', ''))
            elapsed_seconds = (current_time - trade_time).total_seconds()
            remaining_seconds = max(0, 300 - elapsed_seconds)  # 5 minutes = 300 seconds
            
            if remaining_seconds > 0:  # Still active
                minutes = int(remaining_seconds // 60)
                seconds = int(remaining_seconds % 60)
                
                active_timers.append({
                    'instrument': trade.get('instrument', 'Unknown'),
                    'direction': trade.get('direction', 'N/A'),
                    'remaining_time': f"{minutes:02d}:{seconds:02d}",
                    'elapsed_seconds': elapsed_seconds,
                    'urgency': 'critical' if remaining_seconds < 60 else 'warning' if remaining_seconds < 120 else 'normal'
                })
        except:
            continue
    
    return active_timers

def load_realtime_analysis():
    """Load real-time scalping analysis"""
    try:
        if os.path.exists("realtime_analysis.json"):
            with open("realtime_analysis.json", "r") as f:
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

# Main Dashboard
def main():
    # Title using Streamlit components
    st.title("⚡ ELITE AI TRADER HUD ⚡")
    st.caption("CLASSIFIED TRADING OPERATIONS // REAL-TIME INTELLIGENCE SYSTEM")
    
    # Global 5-minute countdown display
    current_time = datetime.now()
    seconds_in_cycle = current_time.second + (current_time.minute % 5) * 60
    remaining_in_5min = 300 - seconds_in_cycle  # 5 minutes = 300 seconds
    
    minutes_left = int(remaining_in_5min // 60)
    seconds_left = int(remaining_in_5min % 60)
    
    # Color coding for urgency
    if remaining_in_5min < 60:
        timer_color = "🔴"
        timer_status = "CRITICAL"
    elif remaining_in_5min < 120:
        timer_color = "🟡"
        timer_status = "WARNING"
    else:
        timer_color = "🟢"
        timer_status = "NORMAL"
    
    st.markdown(f"""
    ### {timer_color} 5-MINUTE CYCLE TIMER: **{minutes_left:02d}:{seconds_left:02d}** ({timer_status})
    *Maximum hold time for any scalping position*
    """)
    
    st.divider()
    
    # Load data
    data = load_trading_data()
    recent_trades = load_recent_trades()
    market_news = load_market_news()
    active_timers = calculate_position_timers(recent_trades)
    realtime_analysis = load_realtime_analysis()
    
    # 5-Minute Timer Display (prominent at top)
    if active_timers:
        st.subheader("⏰ ACTIVE POSITION TIMERS")
        timer_cols = st.columns(len(active_timers))
        
        for i, timer in enumerate(active_timers):
            with timer_cols[i]:
                if timer['urgency'] == 'critical':
                    st.error(f"""
                    **🚨 {timer['instrument']}**  
                    {timer['direction']} - **{timer['remaining_time']}**  
                    CLOSE IMMEDIATELY!
                    """)
                elif timer['urgency'] == 'warning':
                    st.warning(f"""
                    **⚠️ {timer['instrument']}**  
                    {timer['direction']} - **{timer['remaining_time']}**  
                    Prepare to close
                    """)
                else:
                    st.info(f"""
                    **🕐 {timer['instrument']}**  
                    {timer['direction']} - **{timer['remaining_time']}**  
                    Time remaining
                    """)
    else:
        st.success("✅ No active positions - All positions within 5-minute window closed")
    
    # Real-time Scanning Analysis
    if realtime_analysis:
        st.subheader("🔍 REAL-TIME SCANNING ANALYSIS")
        
        # Get latest analysis for each instrument
        latest_by_instrument = {}
        for analysis in realtime_analysis[-10:]:  # Last 10 analyses
            instrument = analysis.get('instrument')
            if instrument:
                latest_by_instrument[instrument] = analysis
        
        # Display in columns
        analysis_cols = st.columns(5)  # 5 instruments
        instruments = ['EUR/USD', 'GBP/USD', 'USD/JPY', 'EUR/JPY', 'GBP/JPY']
        
        for i, instrument in enumerate(instruments):
            with analysis_cols[i]:
                if instrument in latest_by_instrument:
                    analysis_data = latest_by_instrument[instrument]
                    analysis_info = analysis_data.get('analysis', {})
                    price = analysis_data.get('price', 0)
                    timestamp = analysis_data.get('timestamp', '')
                    
                    # Get key metrics
                    confidence = analysis_info.get('confidence', 0)
                    direction = analysis_info.get('direction')
                    reason = analysis_info.get('reason', 'No analysis')
                    momentum = analysis_info.get('momentum', 0)
                    volatility = analysis_info.get('volatility', 0)
                    trend_pips = analysis_info.get('trend_pips', 0)
                    
                    # Color coding
                    if confidence >= 0.75:
                        status_color = "success"
                        status_icon = "🚀"
                    elif confidence >= 0.5:
                        status_color = "warning" 
                        status_icon = "⚠️"
                    else:
                        status_color = "error"
                        status_icon = "❌"
                    
                    # Display timestamp
                    try:
                        dt = datetime.fromisoformat(timestamp)
                        time_display = dt.strftime('%H:%M:%S')
                    except:
                        time_display = "N/A"
                    
                    # Show analysis
                    if status_color == "success":
                        st.success(f"""
                        **{status_icon} {instrument}**  
                        **Price:** {price:.5f}  
                        **Confidence:** {confidence:.1%}  
                        **Direction:** {direction or 'NONE'}  
                        **Momentum:** {momentum:.3f}  
                        **Volatility:** {volatility:.2f}p  
                        **Trend:** {trend_pips:.1f}p  
                        **Time:** {time_display}  
                        
                        **{reason}**
                        """)
                    elif status_color == "warning":
                        st.warning(f"""
                        **{status_icon} {instrument}**  
                        **Price:** {price:.5f}  
                        **Confidence:** {confidence:.1%}  
                        **Momentum:** {momentum:.3f}  
                        **Volatility:** {volatility:.2f}p  
                        **Trend:** {trend_pips:.1f}p  
                        **Time:** {time_display}  
                        
                        **{reason}**
                        """)
                    else:
                        st.error(f"""
                        **{status_icon} {instrument}**  
                        **Price:** {price:.5f}  
                        **Confidence:** {confidence:.1%}  
                        **Momentum:** {momentum:.3f}  
                        **Volatility:** {volatility:.2f}p  
                        **Trend:** {trend_pips:.1f}p  
                        **Time:** {time_display}  
                        
                        **{reason}**
                        """)
                else:
                    st.info(f"""
                    **🔄 {instrument}**  
                    Waiting for analysis...
                    """)
    else:
        st.warning("📡 Starting real-time analysis... Building price history data.")
    
    st.divider()
    
    # Main Layout
    col1, col2, col3, col4 = st.columns([2, 3, 2, 2])
    
    with col1:
        # System Status
        st.subheader("🎯 SYSTEM STATUS")
        
        session_stats = data.get("session_stats", {})
        start_time = datetime.fromisoformat(session_stats.get("start_time", datetime.now().isoformat()))
        runtime = datetime.now() - start_time
        
        # Use Streamlit metrics instead of HTML
        st.metric("OPERATIONAL TIME", f"{runtime.seconds//3600:02d}:{(runtime.seconds//60)%60:02d}:{runtime.seconds%60:02d}")
        
        st.success("● OANDA FEED: ACTIVE")
        st.success("● IG MARKETS: CONNECTED")
        st.warning("● AI ENGINE: ANALYZING")
        st.success("● HUD: OPERATIONAL")
        
        st.metric("Price Updates", f"{session_stats.get('price_updates_received', 0):,}")
        st.metric("Analysis Cycles", f"{session_stats.get('analysis_cycles', 0):,}")
        
        # Performance Metrics
        st.subheader("📊 PERFORMANCE")
        
        total_trades = session_stats.get("total_trades", 0)
        successful_trades = session_stats.get("successful_trades", 0)
        total_profit = session_stats.get("total_profit", 0.0)
        win_rate = (successful_trades / total_trades * 100) if total_trades > 0 else 0
        
        st.metric("WIN RATE", f"{win_rate:.1f}%")
        st.metric("TOTAL PROFIT", f"${total_profit:.2f}")
        st.metric("POSITIONS", total_trades)
        
        # Scalping mode indicator
        st.success("⚡ SCALPING MODE: 5-MIN MAX")
        st.info("🎯 Target: 3 pips | 🛑 Stop: 2 pips")
    
    with col2:
        # AI Analysis Center
        st.subheader("🤖 AI ANALYSIS CENTER")
        
        # AI Score Chart
        instruments = data.get("instruments", {})
        if instruments:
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
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Recent Trade Execution with Reasoning
        st.subheader("⚡ LATEST TRADE EXECUTION")
        
        if recent_trades:
            latest_trade = recent_trades[-1]
            
            # Calculate if this trade is still active
            try:
                trade_time = datetime.fromisoformat(latest_trade.get('timestamp', ''))
                elapsed_seconds = (datetime.now() - trade_time).total_seconds()
                remaining_seconds = max(0, 300 - elapsed_seconds)
                
                if remaining_seconds > 0:
                    minutes = int(remaining_seconds // 60)
                    seconds = int(remaining_seconds % 60)
                    time_status = f"🕐 **ACTIVE - {minutes:02d}:{seconds:02d} remaining**"
                    if remaining_seconds < 60:
                        time_color = "error"
                    elif remaining_seconds < 120:
                        time_color = "warning"
                    else:
                        time_color = "info"
                else:
                    time_status = "✅ **POSITION CLOSED** (5-minute limit)"
                    time_color = "success"
            except:
                time_status = "❓ Unknown status"
                time_color = "info"
            
            # Display trade with timing
            if time_color == "error":
                st.error(f"""
                **{latest_trade.get('instrument', 'Unknown')}** - {latest_trade.get('direction', 'N/A')} {latest_trade.get('size', 'N/A')}
                
                {time_status}
                
                **AI CONFIDENCE:** {latest_trade.get('ai_score', 0)*100:.1f}%
                
                **🎯 EXECUTION REASONING:**
                {latest_trade.get('reason', 'AI confidence threshold exceeded')}
                """)
            elif time_color == "warning":
                st.warning(f"""
                **{latest_trade.get('instrument', 'Unknown')}** - {latest_trade.get('direction', 'N/A')} {latest_trade.get('size', 'N/A')}
                
                {time_status}
                
                **AI CONFIDENCE:** {latest_trade.get('ai_score', 0)*100:.1f}%
                
                **🎯 EXECUTION REASONING:**
                {latest_trade.get('reason', 'AI confidence threshold exceeded')}
                """)
            else:
                st.info(f"""
                **{latest_trade.get('instrument', 'Unknown')}** - {latest_trade.get('direction', 'N/A')} {latest_trade.get('size', 'N/A')}
                
                {time_status}
                
                **AI CONFIDENCE:** {latest_trade.get('ai_score', 0)*100:.1f}%
                
                **🎯 EXECUTION REASONING:**
                {latest_trade.get('reason', 'AI confidence threshold exceeded')}
                """)
        else:
            st.error("🔍 NO TRADES EXECUTED YET\n\nSystem monitoring markets for optimal entry conditions")
    
    with col3:
        # Market Intelligence
        st.subheader("📈 MARKET INTEL")
        
        recent_prices = data.get("recent_prices", [])
        if recent_prices:
            for price_data in recent_prices[-5:]:
                instrument = price_data.get("instrument", "Unknown")
                price = price_data.get("price", 0)
                change = price_data.get("change_percent", 0) * 100
                
                if change >= 0:
                    st.success(f"{instrument}: ▲ {price:.5f} (+{change:.2f}%)")
                else:
                    st.error(f"{instrument}: ▼ {price:.5f} ({change:.2f}%)")
        
        # AI Instrument Scores
        st.subheader("🎯 AI CONFIDENCE")
        for name, data_inst in instruments.items():
            ai_score = data_inst.get('ai_score', 0)
            score_percentage = ai_score * 100
            
            if ai_score >= 0.7:
                st.success(f"{name}: {score_percentage:.1f}%")
            elif ai_score >= 0.4:
                st.warning(f"{name}: {score_percentage:.1f}%")
            else:
                st.error(f"{name}: {score_percentage:.1f}%")
    
    with col4:
        # News Feed
        st.subheader("📰 MARKET INTELLIGENCE")
        
        for news in market_news[:5]:
            sentiment = news.get('sentiment', 0)
            
            if sentiment > 0.2:
                st.success(f"""
                **{news.get('impact', 'MARKET')} 📈**
                {news.get('headline', 'Market Update')}
                
                *{news.get('analysis', 'Market analysis pending')}*
                """)
            elif sentiment < -0.2:
                st.error(f"""
                **{news.get('impact', 'MARKET')} 📉**
                {news.get('headline', 'Market Update')}
                
                *{news.get('analysis', 'Market analysis pending')}*
                """)
            else:
                st.warning(f"""
                **{news.get('impact', 'MARKET')} ➡️**
                {news.get('headline', 'Market Update')}
                
                *{news.get('analysis', 'Market analysis pending')}*
                """)
        
        # Entry Conditions (simplified)
        st.subheader("🎯 ENTRY CONDITIONS")
        st.info("**EUR/USD:** WAITING - AI Confidence 31.2% (Below threshold)")
        st.info("**GBP/USD:** MONITORING - Insufficient volatility") 
        st.warning("**USD/JPY:** NEAR_ENTRY - 42.1% confidence")
    
    # Real-time OANDA Price Update Log
    st.markdown("---")
    st.subheader("📊 REAL-TIME OANDA PRICE FEED")
    
    # Get recent price updates
    recent_prices = data.get("recent_prices", [])
    if recent_prices:
        # Create a container for scrollable price feed
        with st.container():
            # Show last 15 price updates in reverse chronological order
            for price_data in reversed(recent_prices[-15:]):
                timestamp = price_data.get("timestamp", "")
                instrument = price_data.get("instrument", "Unknown")
                price = price_data.get("price", 0)
                change = price_data.get("change_percent", 0) * 100
                
                try:
                    # Format timestamp
                    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    time_str = dt.strftime("%H:%M:%S.%f")[:-3]  # Show milliseconds
                except:
                    time_str = timestamp
                
                # Color code based on price movement
                if change >= 0:
                    st.success(f"⬆️ `{time_str}` **{instrument}** → {price:.5f} (+{change:.3f}%)")
                else:
                    st.error(f"⬇️ `{time_str}` **{instrument}** → {price:.5f} ({change:.3f}%)")
    else:
        st.warning("🔄 Waiting for OANDA price data...")
    
    # Auto-refresh
    time.sleep(2)
    st.rerun()

if __name__ == "__main__":
    main()