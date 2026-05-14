#!/usr/bin/env python3
"""
Comprehensive AI Trading Dashboard - Single View
Shows how AI considers Reuters news, economic events, correlations, central bank sentiment
Everything visible without scrolling - professional trader's command center
"""

import streamlit as st
import pandas as pd
import json
import time
from datetime import datetime, timedelta
import os
import requests

# Page config for maximum screen usage
st.set_page_config(
    page_title="🧠 AI Trading Command Center",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Compact CSS for single-view dashboard
st.markdown("""
<style>
    .main-header {
        font-size: 1.8rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin: 5px 0;
    }
    .section-header {
        font-size: 1.1rem;
        font-weight: bold;
        margin: 5px 0;
        padding: 5px;
        background: #f0f2f6;
        border-radius: 5px;
    }
    .profit-positive { color: #00ff88; font-weight: bold; }
    .profit-negative { color: #ff4444; font-weight: bold; }
    .status-active { color: #00ff88; font-weight: bold; }
    .status-warning { color: #ffaa00; font-weight: bold; }
    .compact-metric {
        background: #f8f9fa;
        padding: 8px;
        border-radius: 5px;
        text-align: center;
        margin: 2px;
        font-size: 0.9rem;
    }
    .news-positive { background: #d4edda; color: #155724; }
    .news-negative { background: #f8d7da; color: #721c24; }
    .news-neutral { background: #e2e3e5; color: #383d41; }
    .risk-high { background: #f8d7da; color: #721c24; font-weight: bold; }
    .risk-medium { background: #fff3cd; color: #856404; font-weight: bold; }
    .risk-low { background: #d4edda; color: #155724; }
    .correlation-strong { background: #cfe2ff; color: #084298; }
    .ai-decision-trade { background: #d1e7dd; color: #0f5132; font-weight: bold; }
    .ai-decision-skip { background: #f8d7da; color: #842029; }
    
    /* Compact table styling */
    .dataframe { font-size: 0.8rem; }
    div[data-testid="metric-container"] { margin: 1px; padding: 0.5rem; }
    .stDataFrame { height: 200px; }
    
    /* Remove default margins */
    .block-container { padding-top: 1rem; padding-bottom: 0rem; }
    .stMarkdown { margin-bottom: 0.5rem; }
</style>
""", unsafe_allow_html=True)

class AITradingDashboard:
    def __init__(self):
        self.data_file = "trading_data.json"
        self.log_file = "hybrid_oanda_ig_trader.log"
        self.positions_file = "open_positions.json"
        
        # IG API credentials
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        self.ig_session = None
        self.ig_tokens = {'CST': None, 'X-SECURITY-TOKEN': None}
        
    def load_trading_data(self):
        """Load trading data from JSON file"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r') as f:
                    return json.load(f)
            else:
                return {
                    "trades": [], "open_positions": [],
                    "session_stats": {
                        "total_trades": 0, "successful_trades": 0, "total_profit": 0.0,
                        "realized_pnl": 0.0, "unrealized_pnl": 0.0
                    },
                    "instruments": {
                        "EUR/USD": {"total_trades": 0, "win_rate": 50.0, "total_profit": 0.0},
                        "GBP/USD": {"total_trades": 0, "win_rate": 50.0, "total_profit": 0.0},
                        "EUR/JPY": {"total_trades": 0, "win_rate": 50.0, "total_profit": 0.0},
                        "GBP/JPY": {"total_trades": 0, "win_rate": 50.0, "total_profit": 0.0},
                        "USD/JPY": {"total_trades": 0, "win_rate": 50.0, "total_profit": 0.0}
                    }
                }
        except Exception as e:
            return {}
    
    def authenticate_ig(self):
        """Authenticate with IG API"""
        try:
            if self.ig_session and self.ig_tokens['CST'] and self.ig_tokens['X-SECURITY-TOKEN']:
                return True  # Already authenticated
                
            self.ig_session = requests.Session()
            headers = {
                'X-IG-API-KEY': self.API_KEY,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Version': '2'
            }
            
            auth_data = {"identifier": self.USERNAME, "password": self.PASSWORD}
            
            auth_response = self.ig_session.post(f"{self.base_url}/session", 
                                               json=auth_data, headers=headers, timeout=10)
            
            if auth_response.status_code == 200:
                # Get tokens
                cst = auth_response.headers.get('CST')
                security_token = auth_response.headers.get('X-SECURITY-TOKEN')
                
                if cst and security_token:
                    self.ig_tokens['CST'] = cst
                    self.ig_tokens['X-SECURITY-TOKEN'] = security_token
                    
                    self.ig_session.headers.update({
                        'CST': cst,
                        'X-SECURITY-TOKEN': security_token,
                        **headers
                    })
                    return True
            return False
        except:
            return False
    
    def load_open_positions(self):
        """Load current open positions from IG API"""
        try:
            # Try to authenticate with IG
            if not self.authenticate_ig():
                # Fallback to file if IG API fails
                if os.path.exists(self.positions_file):
                    with open(self.positions_file, 'r') as f:
                        return json.load(f)
                return []
            
            # Get positions from IG API
            positions_response = self.ig_session.get(f"{self.base_url}/positions", timeout=10)
            
            if positions_response.status_code == 200:
                data = positions_response.json()
                ig_positions = data.get('positions', [])
                
                # Convert IG positions to dashboard format
                dashboard_positions = []
                for pos in ig_positions:
                    market = pos.get('market', {})
                    contract = pos.get('position', {})
                    
                    # Get current prices
                    bid = market.get('bid', 0)
                    offer = market.get('offer', 0)
                    current_price = (bid + offer) / 2 if bid and offer else 0
                    
                    # Convert to dashboard format
                    dashboard_pos = {
                        'instrument': market.get('instrumentName', 'Unknown'),
                        'epic': market.get('epic', 'N/A'),
                        'direction': contract.get('direction', 'N/A'),
                        'size': contract.get('size', 0),
                        'entry_price': contract.get('level', 0),
                        'current_price': current_price,
                        'deal_id': contract.get('dealId', 'N/A'),
                        'unrealised_pnl': contract.get('unrealisedPL', 0),
                        'created_date': contract.get('createdDate', ''),
                        'ai_score': 0.75,  # Default AI score for display
                        'market_status': market.get('marketStatus', 'UNKNOWN')
                    }
                    dashboard_positions.append(dashboard_pos)
                
                return dashboard_positions
            else:
                # Fallback to file if API call fails
                if os.path.exists(self.positions_file):
                    with open(self.positions_file, 'r') as f:
                        return json.load(f)
                return []
        except Exception as e:
            # Fallback to file on any error
            try:
                if os.path.exists(self.positions_file):
                    with open(self.positions_file, 'r') as f:
                        return json.load(f)
            except:
                pass
            return []
    
    def parse_comprehensive_ai_analysis(self):
        """Parse log file for comprehensive AI decision factors"""
        try:
            if not os.path.exists(self.log_file):
                return None
                
            with open(self.log_file, 'r') as f:
                lines = f.readlines()
            
            recent_logs = lines[-200:] if len(lines) > 200 else lines
            
            analysis_data = {
                "ai_decisions": {},
                "news_sentiment": {},
                "economic_impact": {},
                "correlation_analysis": {},
                "comprehensive_scores": {},
                "reuters_headlines": {},
                "central_bank_signals": {},
                "market_correlations": {},
                "system_status": {
                    "price_updates": 0,
                    "analysis_cycles": 0,
                    "trades_executed": 0
                }
            }
            
            current_instrument = None
            
            for line in recent_logs:
                # Track current instrument being analyzed
                if "🤖" in line and "COMPREHENSIVE AI DECISION:" in line:
                    try:
                        current_instrument = line.split("🤖 ")[1].split(" COMPREHENSIVE")[0].replace("_", "/")
                        decision = "TRADE" if "TRADE" in line else "SKIP"
                        analysis_data["ai_decisions"][current_instrument] = decision
                    except:
                        pass
                
                # Conditions met tracking
                if "✅ Conditions:" in line and current_instrument:
                    try:
                        conditions_part = line.split("✅ Conditions: ")[1].split()[0]
                        met, total = conditions_part.split("/")
                        analysis_data["ai_decisions"][f"{current_instrument}_conditions"] = f"{met}/{total}"
                    except:
                        pass
                
                # Technical analysis
                if "📈 Technical:" in line and current_instrument:
                    try:
                        tech_part = line.split("📈 Technical: ")[1]
                        # Extract trend, confidence, AI score
                        if "Trend=" in tech_part:
                            trend = tech_part.split("Trend=")[1].split(",")[0]
                            analysis_data["ai_decisions"][f"{current_instrument}_trend"] = trend
                        if "Conf=" in tech_part:
                            conf = tech_part.split("Conf=")[1].split("%")[0]
                            analysis_data["ai_decisions"][f"{current_instrument}_confidence"] = f"{conf}%"
                        if "AI=" in tech_part:
                            ai_score = tech_part.split("AI=")[1].split()[0]
                            analysis_data["comprehensive_scores"][current_instrument] = float(ai_score)
                    except:
                        pass
                
                # News sentiment analysis
                if "📰 News:" in line and current_instrument:
                    try:
                        news_part = line.split("📰 News: ")[1]
                        if "Sentiment=" in news_part:
                            sentiment = float(news_part.split("Sentiment=")[1].split(",")[0])
                            analysis_data["news_sentiment"][current_instrument] = sentiment
                        if "Articles=" in news_part:
                            articles = int(news_part.split("Articles=")[1].split()[0])
                            analysis_data["news_sentiment"][f"{current_instrument}_count"] = articles
                    except:
                        pass
                
                # Economic impact analysis
                if "📊 Economic:" in line and current_instrument:
                    try:
                        econ_part = line.split("📊 Economic: ")[1]
                        if "Risk=" in econ_part:
                            risk = econ_part.split("Risk=")[1].split(",")[0]
                            analysis_data["economic_impact"][current_instrument] = risk
                        if "Volatility=" in econ_part:
                            volatility = float(econ_part.split("Volatility=")[1].split()[0])
                            analysis_data["economic_impact"][f"{current_instrument}_volatility"] = volatility
                    except:
                        pass
                
                # Correlation analysis
                if "🔗 Correlations:" in line and current_instrument:
                    try:
                        corr_part = line.split("🔗 Correlations: ")[1]
                        if "Strength=" in corr_part:
                            strength = float(corr_part.split("Strength=")[1].split(",")[0])
                            analysis_data["correlation_analysis"][current_instrument] = strength
                        if "Moves=" in corr_part:
                            moves = int(corr_part.split("Moves=")[1].split()[0])
                            analysis_data["correlation_analysis"][f"{current_instrument}_moves"] = moves
                    except:
                        pass
                
                # Comprehensive score
                if "🎯 Comprehensive Score:" in line and current_instrument:
                    try:
                        score_part = line.split("🎯 Comprehensive Score: ")[1]
                        comp_score = float(score_part.split()[0])
                        confidence = float(score_part.split("Confidence: ")[1].split(")")[0])
                        analysis_data["comprehensive_scores"][f"{current_instrument}_comprehensive"] = comp_score
                        analysis_data["comprehensive_scores"][f"{current_instrument}_confidence"] = confidence
                    except:
                        pass
                
                # System status
                if "Price updates received:" in line:
                    try:
                        analysis_data["system_status"]["price_updates"] = int(line.split("Price updates received: ")[1].split()[0])
                    except:
                        pass
                
                if "Analysis Cycle #" in line:
                    try:
                        analysis_data["system_status"]["analysis_cycles"] = int(line.split("Analysis Cycle #")[1].split()[0])
                    except:
                        pass
            
            return analysis_data
            
        except Exception as e:
            return None

def main():
    dashboard = AITradingDashboard()
    
    # Compact header
    st.markdown('<h1 class="main-header">🧠 AI Trading Command Center - Comprehensive Analysis View</h1>', unsafe_allow_html=True)
    
    # Auto-refresh container
    placeholder = st.empty()
    
    with placeholder.container():
        # Load all data
        trading_data = dashboard.load_trading_data()
        open_positions = dashboard.load_open_positions()
        ai_analysis = dashboard.parse_comprehensive_ai_analysis()
        
        # TOP ROW: Key Metrics (Compact)
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        
        with col1:
            total_profit = trading_data.get("session_stats", {}).get("total_profit", 0.0)
            st.metric("💰 P&L", f"${total_profit:.2f}", delta=f"${total_profit:.2f}" if total_profit != 0 else None)
        
        with col2:
            open_count = len(open_positions)
            st.metric("🔴 Open", open_count, delta="Active")
        
        with col3:
            total_trades = trading_data.get("session_stats", {}).get("total_trades", 0)
            st.metric("📊 Trades", total_trades)
        
        with col4:
            successful_trades = trading_data.get("session_stats", {}).get("successful_trades", 0)
            win_rate = (successful_trades / total_trades * 100) if total_trades > 0 else 0
            st.metric("🎯 Win Rate", f"{win_rate:.1f}%")
        
        with col5:
            if ai_analysis:
                cycles = ai_analysis["system_status"]["analysis_cycles"]
                st.metric("🔄 AI Cycles", cycles)
            else:
                st.metric("🔄 AI Cycles", 0)
        
        with col6:
            if ai_analysis:
                updates = ai_analysis["system_status"]["price_updates"]
                st.metric("📡 Updates", updates)
            else:
                st.metric("📡 Updates", 0)
        
        # MAIN CONTENT: 3-Column Layout (No scrolling)
        col_left, col_middle, col_right = st.columns([1.2, 1, 0.8])
        
        # LEFT COLUMN: AI Decision Breakdown
        with col_left:
            st.markdown('<div class="section-header">🧠 AI COMPREHENSIVE DECISION ANALYSIS</div>', unsafe_allow_html=True)
            
            if ai_analysis:
                # Create comprehensive analysis table
                instruments = ['EUR/USD', 'GBP/USD', 'USD/JPY', 'EUR/JPY', 'GBP/JPY']
                ai_breakdown = []
                
                for instrument in instruments:
                    decision = ai_analysis["ai_decisions"].get(instrument, "ANALYZING")
                    conditions = ai_analysis["ai_decisions"].get(f"{instrument}_conditions", "0/8")
                    trend = ai_analysis["ai_decisions"].get(f"{instrument}_trend", "UNKNOWN")
                    confidence = ai_analysis["ai_decisions"].get(f"{instrument}_confidence", "0%")
                    
                    # News sentiment
                    news_sentiment = ai_analysis["news_sentiment"].get(instrument, 0)
                    news_count = ai_analysis["news_sentiment"].get(f"{instrument}_count", 0)
                    
                    # Economic impact  
                    econ_risk = ai_analysis["economic_impact"].get(instrument, "LOW")
                    econ_volatility = ai_analysis["economic_impact"].get(f"{instrument}_volatility", 0)
                    
                    # Correlations
                    corr_strength = ai_analysis["correlation_analysis"].get(instrument, 0)
                    corr_moves = ai_analysis["correlation_analysis"].get(f"{instrument}_moves", 0)
                    
                    # Comprehensive score
                    comp_score = ai_analysis["comprehensive_scores"].get(f"{instrument}_comprehensive", 0)
                    
                    ai_breakdown.append({
                        'Pair': instrument,
                        'Decision': decision,
                        'Conditions': conditions,
                        'Trend': trend,
                        'Confidence': confidence,
                        'News Sentiment': f"{news_sentiment:.3f}",
                        'News Count': news_count,
                        'Economic Risk': econ_risk,
                        'Econ Volatility': f"{econ_volatility:.1f}",
                        'Corr Strength': f"{corr_strength:.2f}",
                        'Corr Moves': corr_moves,
                        'Final Score': f"{comp_score:.3f}"
                    })
                
                ai_df = pd.DataFrame(ai_breakdown)
                st.dataframe(ai_df, use_container_width=True, height=220)
                
                # AI Decision Summary
                trade_signals = len([d for d in ai_breakdown if d['Decision'] == 'TRADE'])
                skip_signals = len([d for d in ai_breakdown if d['Decision'] == 'SKIP'])
                analyzing = len([d for d in ai_breakdown if d['Decision'] == 'ANALYZING'])
                
                st.markdown(f"**AI Signals: 🟢 {trade_signals} TRADE | 🔴 {skip_signals} SKIP | ⏳ {analyzing} ANALYZING**")
            else:
                st.info("⏳ Waiting for AI analysis data...")
            
            # NEWS & ECONOMIC ANALYSIS
            st.markdown('<div class="section-header">📰 REUTERS NEWS & ECONOMIC IMPACT</div>', unsafe_allow_html=True)
            
            if ai_analysis and ai_analysis["news_sentiment"]:
                news_summary = []
                for instrument in ['EUR/USD', 'GBP/USD', 'USD/JPY', 'EUR/JPY', 'GBP/JPY']:
                    sentiment = ai_analysis["news_sentiment"].get(instrument, 0)
                    count = ai_analysis["news_sentiment"].get(f"{instrument}_count", 0)
                    risk = ai_analysis["economic_impact"].get(instrument, "LOW")
                    volatility = ai_analysis["economic_impact"].get(f"{instrument}_volatility", 0)
                    
                    sentiment_class = "news-positive" if sentiment > 0.1 else "news-negative" if sentiment < -0.1 else "news-neutral"
                    risk_class = f"risk-{risk.lower()}"
                    
                    news_summary.append({
                        'Pair': instrument,
                        'Reuters Sentiment': f'<span class="{sentiment_class}">{sentiment:.3f}</span>',
                        'Articles': count,
                        'Economic Risk': f'<span class="{risk_class}">{risk}</span>',
                        'Volatility Expected': f"{volatility:.1f}",
                        'Central Bank Impact': 'HIGH' if 'USD' in instrument or 'EUR' in instrument else 'MEDIUM'
                    })
                
                news_df = pd.DataFrame(news_summary)
                st.markdown(news_df.to_html(escape=False, index=False, classes="compact-table"), unsafe_allow_html=True)
                
                # Market session analysis
                current_hour = datetime.now().hour
                if 8 <= current_hour <= 10:
                    session_info = "🇬🇧 London Open - High Volatility Expected"
                elif 13 <= current_hour <= 16:
                    session_info = "🇺🇸 NY/London Overlap - Maximum Volatility"
                elif 2 <= current_hour <= 4:
                    session_info = "🇯🇵 Asian Session - Low Volatility"
                else:
                    session_info = "🌙 Off-Peak Hours - Medium Volatility"
                
                st.markdown(f"**Market Session: {session_info}**")
            else:
                st.info("📡 Fetching Reuters news and economic data...")
        
        # MIDDLE COLUMN: Positions & Trades
        with col_middle:
            st.markdown('<div class="section-header">🔴 LIVE POSITIONS & P&L</div>', unsafe_allow_html=True)
            
            if open_positions:
                positions_summary = []
                total_unrealized = 0
                
                for pos in open_positions[:8]:  # Show top 8
                    # Use unrealised_pnl directly from IG API if available
                    unrealized_pnl = pos.get('unrealised_pnl', 0)
                    total_unrealized += unrealized_pnl
                    
                    # Extract pair name from instrument name
                    instrument_name = pos.get('instrument', 'Unknown')
                    # Convert IG format like "EUR/USD" or "Spot EUR/USD" to just "EUR/USD"
                    if 'EUR/USD' in instrument_name:
                        pair = 'EUR/USD'
                    elif 'GBP/USD' in instrument_name:
                        pair = 'GBP/USD'
                    elif 'USD/JPY' in instrument_name:
                        pair = 'USD/JPY'
                    elif 'EUR/JPY' in instrument_name:
                        pair = 'EUR/JPY'
                    elif 'GBP/JPY' in instrument_name:
                        pair = 'GBP/JPY'
                    elif 'Wall Street' in instrument_name:
                        pair = 'US30'
                    elif 'Lumber' in instrument_name:
                        pair = 'LUMBER'
                    else:
                        pair = instrument_name[:10] + "..." if len(instrument_name) > 10 else instrument_name
                    
                    positions_summary.append({
                        'Pair': pair,
                        'Dir': pos.get('direction', 'N/A'),
                        'Size': pos.get('size', 0),
                        'Entry': f"{pos.get('entry_price', 0):.5f}",
                        'Current': f"{pos.get('current_price', 0):.5f}",
                        'P&L': f"${unrealized_pnl:.2f}",
                        'AI': f"{pos.get('ai_score', 0):.3f}"
                    })
                
                positions_df = pd.DataFrame(positions_summary)
                st.dataframe(positions_df, use_container_width=True, height=200)
                st.markdown(f"**Total Unrealized: ${total_unrealized:.2f}**")
            else:
                st.info("📭 No open positions")
            
            st.markdown('<div class="section-header">📝 RECENT TRADES</div>', unsafe_allow_html=True)
            
            recent_trades = trading_data.get("trades", [])[-8:]  # Last 8 trades
            if recent_trades:
                trades_summary = []
                for trade in recent_trades:
                    trades_summary.append({
                        'Time': pd.to_datetime(trade['timestamp']).strftime('%H:%M'),
                        'Pair': trade.get('instrument', 'N/A'),
                        'Dir': trade.get('direction', 'N/A'),
                        'P&L': f"${trade.get('profit', 0):.2f}",
                        'AI': f"{trade.get('ai_score', 0):.3f}",
                        'Hold': f"{trade.get('hold_time', 0):.0f}s"
                    })
                
                trades_df = pd.DataFrame(trades_summary)
                st.dataframe(trades_df, use_container_width=True, height=180)
                
                # Quick stats
                wins = len([t for t in recent_trades if t.get('profit', 0) > 0])
                total_profit = sum([t.get('profit', 0) for t in recent_trades])
                st.markdown(f"**Recent: {wins}/{len(recent_trades)} wins | ${total_profit:.2f}**")
            else:
                st.info("📋 No trades yet")
        
        # RIGHT COLUMN: Correlations & System Status
        with col_right:
            st.markdown('<div class="section-header">🔗 MARKET CORRELATIONS</div>', unsafe_allow_html=True)
            
            if ai_analysis and ai_analysis["correlation_analysis"]:
                corr_data = []
                for instrument in ['EUR/USD', 'GBP/USD', 'USD/JPY']:
                    strength = ai_analysis["correlation_analysis"].get(instrument, 0)
                    moves = ai_analysis["correlation_analysis"].get(f"{instrument}_moves", 0)
                    
                    # Determine correlated assets
                    if instrument == 'EUR/USD':
                        assets = 'DXY, SPY, ^TNX'
                    elif instrument == 'GBP/USD':
                        assets = 'DXY, FTSE, ^TNX'
                    else:
                        assets = 'DXY, NKY, ^TNX'
                    
                    corr_class = "correlation-strong" if abs(strength) > 0.3 else ""
                    
                    corr_data.append({
                        'Pair': instrument,
                        'Strength': f'<span class="{corr_class}">{strength:.2f}</span>',
                        'Moves': moves,
                        'Watching': assets
                    })
                
                corr_df = pd.DataFrame(corr_data)
                st.markdown(corr_df.to_html(escape=False, index=False, classes="compact-table"), unsafe_allow_html=True)
                
                # Market correlation insights
                st.markdown("**🔍 Watching:**")
                st.markdown("• **DXY** - Dollar strength")
                st.markdown("• **SPY/FTSE** - Risk sentiment")  
                st.markdown("• **^TNX** - Bond yields")
                st.markdown("• **Central Bank** comms")
            else:
                st.info("📊 Loading correlations...")
            
            st.markdown('<div class="section-header">⚡ SYSTEM STATUS</div>', unsafe_allow_html=True)
            
            status_data = []
            
            # OANDA Feed
            if ai_analysis and ai_analysis["system_status"]["price_updates"] > 0:
                status_data.append({'System': '📡 OANDA', 'Status': '🟢 ACTIVE', 'Info': f'{ai_analysis["system_status"]["price_updates"]} updates'})
            else:
                status_data.append({'System': '📡 OANDA', 'Status': '🔴 WAITING', 'Info': 'No updates'})
            
            # IG Connection
            if os.path.exists("hybrid_oanda_ig_trader.log"):
                file_age = time.time() - os.path.getmtime("hybrid_oanda_ig_trader.log")
                if file_age < 60:
                    status_data.append({'System': '🏦 IG Markets', 'Status': '🟢 ACTIVE', 'Info': f'{file_age:.0f}s ago'})
                else:
                    status_data.append({'System': '🏦 IG Markets', 'Status': '🟡 STALE', 'Info': f'{file_age:.0f}s ago'})
            else:
                status_data.append({'System': '🏦 IG Markets', 'Status': '🔴 OFFLINE', 'Info': 'No log'})
            
            # AI Engine
            if ai_analysis and ai_analysis["system_status"]["analysis_cycles"] > 0:
                status_data.append({'System': '🤖 AI Engine', 'Status': '🟢 RUNNING', 'Info': f'{ai_analysis["system_status"]["analysis_cycles"]} cycles'})
            else:
                status_data.append({'System': '🤖 AI Engine', 'Status': '🔴 STANDBY', 'Info': 'No cycles'})
            
            status_df = pd.DataFrame(status_data)
            st.dataframe(status_df, use_container_width=True, height=150)
            
            # Performance summary
            st.markdown('<div class="section-header">📈 PERFORMANCE</div>', unsafe_allow_html=True)
            
            instruments_data = trading_data.get("instruments", {})
            if instruments_data:
                perf_summary = []
                for instrument, data in list(instruments_data.items())[:3]:  # Top 3
                    perf_summary.append({
                        'Pair': instrument,
                        'Trades': data.get('total_trades', 0),
                        'Win%': f"{data.get('win_rate', 0):.0f}%",
                        'P&L': f"${data.get('total_profit', 0):.1f}"
                    })
                
                perf_df = pd.DataFrame(perf_summary)
                st.dataframe(perf_df, use_container_width=True, height=120)
        
        # Bottom status bar
        st.markdown("---")
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.markdown("**🧠 Comprehensive AI Analysis:** Reuters News + Economic Events + Market Correlations + Central Bank Sentiment")
        with col2:
            st.markdown(f"**🕐 {datetime.now().strftime('%H:%M:%S')}**")
        with col3:
            st.markdown("**🔄 Auto-refresh: 1s**")
    
    # Ultra-fast refresh for real-time updates
    time.sleep(1)
    st.rerun()

if __name__ == "__main__":
    main()