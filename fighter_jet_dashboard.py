#!/usr/bin/env python3
"""
Fighter Jet Style Trading HUD
Minimal, clean interface inspired by F-35 cockpit displays
"""

import streamlit as st
import pandas as pd
import json
import time
from datetime import datetime, timedelta
import os

# Page config for maximum screen usage
st.set_page_config(
    page_title="🛩️ AI TRADER HUD",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Fighter Jet HUD CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&display=swap');
    
    .main { padding: 0; margin: 0; }
    .stApp { background: #0a0a0a; color: #00ff00; }
    
    /* HUD Main Frame */
    .hud-frame {
        border: 2px solid #00ff00;
        border-radius: 10px;
        background: rgba(0, 20, 0, 0.9);
        padding: 15px;
        margin: 5px;
        box-shadow: 0 0 20px #00ff00;
        font-family: 'Orbitron', monospace;
    }
    
    /* System Status */
    .system-status {
        position: fixed;
        top: 10px;
        right: 10px;
        background: rgba(0, 20, 0, 0.9);
        border: 1px solid #00ff00;
        padding: 10px;
        border-radius: 5px;
        font-family: 'Orbitron', monospace;
        font-size: 0.8rem;
        z-index: 1000;
    }
    
    /* Primary Display */
    .primary-display {
        text-align: center;
        font-size: 3rem;
        font-weight: 900;
        color: #00ff00;
        text-shadow: 0 0 10px #00ff00;
        font-family: 'Orbitron', monospace;
        margin: 20px 0;
    }
    
    /* Instrument Panel */
    .instrument {
        background: rgba(0, 40, 0, 0.8);
        border: 1px solid #00aa00;
        border-radius: 8px;
        padding: 10px;
        margin: 5px;
        text-align: center;
        font-family: 'Orbitron', monospace;
    }
    
    .instrument-name {
        font-size: 0.9rem;
        color: #00aa00;
        margin-bottom: 5px;
    }
    
    .instrument-price {
        font-size: 1.8rem;
        font-weight: bold;
        color: #00ff00;
        text-shadow: 0 0 5px #00ff00;
    }
    
    .instrument-change {
        font-size: 0.8rem;
        margin-top: 3px;
    }
    
    .change-positive { color: #00ff00; }
    .change-negative { color: #ff0000; }
    .change-neutral { color: #ffaa00; }
    
    /* Alert System */
    .alert-panel {
        background: rgba(40, 0, 0, 0.9);
        border: 2px solid #ff0000;
        border-radius: 8px;
        padding: 10px;
        margin: 5px;
        color: #ff0000;
        font-family: 'Orbitron', monospace;
        text-align: center;
        animation: pulse 1s infinite;
    }
    
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }
    
    /* Target Lock */
    .target-lock {
        border: 2px solid #ff0000;
        background: rgba(40, 0, 0, 0.8);
        color: #ff0000;
        animation: blink 0.5s infinite;
    }
    
    @keyframes blink {
        0%, 50% { opacity: 1; }
        51%, 100% { opacity: 0.3; }
    }
    
    /* Navigation */
    .nav-panel {
        background: rgba(0, 0, 40, 0.9);
        border: 1px solid #0088ff;
        padding: 10px;
        margin: 5px;
        border-radius: 8px;
        color: #0088ff;
        font-family: 'Orbitron', monospace;
        text-align: center;
    }
    
    /* Remove Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Full screen optimization */
    .block-container { padding: 0.5rem 1rem; max-width: 100%; }
    
</style>
""", unsafe_allow_html=True)

class FighterJetHUD:
    def __init__(self):
        self.data_file = "trading_data.json"
        
    def load_data(self):
        """Load trading data"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return self.get_default_data()
    
    def get_default_data(self):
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
    
    def render_system_status(self, data):
        """Top-right system status panel"""
        session_stats = data.get('session_stats', {})
        uptime = self.calculate_uptime(session_stats.get('start_time'))
        
        st.markdown(f"""
        <div class="system-status">
            🛩️ AI TRADER HUD v2.0<br>
            STATUS: <span style="color: #00ff00;">ONLINE</span><br>
            UPTIME: {uptime}<br>
            CYCLES: {session_stats.get('analysis_cycles', 0):,}
        </div>
        """, unsafe_allow_html=True)
    
    def calculate_uptime(self, start_time_str):
        """Calculate system uptime"""
        try:
            start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
            uptime = datetime.now() - start_time.replace(tzinfo=None)
            
            hours = int(uptime.total_seconds() // 3600)
            minutes = int((uptime.total_seconds() % 3600) // 60)
            return f"{hours:02d}:{minutes:02d}"
        except:
            return "00:00"
    
    def render_primary_display(self, data):
        """Main central display"""
        session_stats = data.get('session_stats', {})
        total_profit = session_stats.get('total_profit', 0.0)
        trades = session_stats.get('total_trades', 0)
        
        profit_color = "#00ff00" if total_profit >= 0 else "#ff0000"
        
        st.markdown(f"""
        <div class="hud-frame">
            <div class="primary-display" style="color: {profit_color};">
                P&L: {total_profit:+.2f} GBP
            </div>
            <div style="text-align: center; font-size: 1.2rem; font-family: 'Orbitron', monospace;">
                TRADES: {trades} | SUCCESS: {session_stats.get('successful_trades', 0)}
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    def render_instruments(self, data):
        """Instrument price display"""
        recent_prices = data.get('recent_prices', [])
        
        if not recent_prices:
            st.markdown('<div class="alert-panel">⚠️ NO PRICE DATA</div>', unsafe_allow_html=True)
            return
        
        # Create 3 columns for instruments
        col1, col2, col3 = st.columns(3)
        
        for i, price_data in enumerate(recent_prices[:6]):  # Show max 6 instruments
            instrument = price_data.get('instrument', 'UNKNOWN')
            price = price_data.get('price', 0.0)
            change = price_data.get('change_percent', 0.0)
            
            change_class = "change-positive" if change > 0 else "change-negative" if change < 0 else "change-neutral"
            change_symbol = "↗" if change > 0 else "↘" if change < 0 else "→"
            
            instrument_html = f"""
            <div class="instrument">
                <div class="instrument-name">{instrument}</div>
                <div class="instrument-price">{price:.4f}</div>
                <div class="instrument-change {change_class}">{change_symbol} {change:+.3f}%</div>
            </div>
            """
            
            if i % 3 == 0:
                with col1:
                    st.markdown(instrument_html, unsafe_allow_html=True)
            elif i % 3 == 1:
                with col2:
                    st.markdown(instrument_html, unsafe_allow_html=True)
            else:
                with col3:
                    st.markdown(instrument_html, unsafe_allow_html=True)
    
    def render_alerts(self, data):
        """Alert and status panel"""
        session_stats = data.get('session_stats', {})
        
        # Check for alerts
        alerts = []
        
        if session_stats.get('total_trades', 0) == 0:
            alerts.append("🎯 SCANNING FOR TARGETS")
        
        if len(data.get('recent_prices', [])) == 0:
            alerts.append("⚠️ DATA FEED OFFLINE")
        
        if not alerts:
            alerts.append("✅ ALL SYSTEMS NOMINAL")
        
        for alert in alerts:
            alert_class = "alert-panel" if "⚠️" in alert else "nav-panel"
            st.markdown(f'<div class="{alert_class}">{alert}</div>', unsafe_allow_html=True)
    
    def render_mission_status(self, data):
        """Bottom mission status bar"""
        session_stats = data.get('session_stats', {})
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="nav-panel">
                📡 FEEDS<br>
                {session_stats.get('price_updates_received', 0):,}
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="nav-panel">
                🔄 CYCLES<br>
                {session_stats.get('analysis_cycles', 0):,}
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            win_rate = 50.0  # Default
            if session_stats.get('total_trades', 0) > 0:
                win_rate = (session_stats.get('successful_trades', 0) / session_stats.get('total_trades', 1)) * 100
            
            st.markdown(f"""
            <div class="nav-panel">
                🎯 ACCURACY<br>
                {win_rate:.1f}%
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            current_time = datetime.now().strftime("%H:%M:%S")
            st.markdown(f"""
            <div class="nav-panel">
                ⏰ TIME<br>
                {current_time}
            </div>
            """, unsafe_allow_html=True)

def main():
    hud = FighterJetHUD()
    
    # Auto-refresh every 2 seconds
    placeholder = st.empty()
    
    while True:
        with placeholder.container():
            data = hud.load_data()
            
            # Render HUD components
            hud.render_system_status(data)
            hud.render_primary_display(data)
            
            st.markdown("---")
            
            hud.render_instruments(data)
            
            st.markdown("---")
            
            hud.render_alerts(data)
            hud.render_mission_status(data)
        
        # Refresh every 2 seconds
        time.sleep(2)

if __name__ == "__main__":
    main()