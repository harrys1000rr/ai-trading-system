# AI Trading System Documentation

## System Overview

This is a comprehensive AI-driven trading system that combines multiple data sources, machine learning, and risk management for automated forex trading on demo accounts.

## Architecture

### Core Components

#### 1. Main Trading Scripts
- **`ig_trading_api.py`** (536 lines) - Basic IG Markets REST API client
- **`hybrid_oanda_ig_trader.py`** (1,135 lines) - Advanced hybrid system (OANDA price feeds + IG execution)
- **`adaptive_ai_trader.py`** (1,107 lines) - Self-improving AI trader with machine learning

#### 2. Supporting Scripts
- **`trading_dashboard.py`** (669 lines) - Streamlit dashboard for monitoring
- **`enhanced_intelligent_trader.py`** (864 lines) - Multi-source data integration
- **`volatility_analyzer.py`** - Identifies most volatile instruments
- **`comprehensive_ig_explorer.py`** (768 lines) - Market analysis tool

## Configuration

### API Credentials
- **API Key**: `1621d93bf4af31f95d848ac9243f54f2cd4acb14`
- **Username**: `HARRY8830`
- **Password**: `Mother24!`
- **Environment**: Demo account only (safety first)
- **Base URL**: `https://demo-api.ig.com/gateway/deal`

### Trading Instruments
Primary focus on volatile forex pairs:
- EUR/USD, GBP/USD, EUR/JPY, GBP/JPY, USD/JPY
- Also supports 50+ instruments including indices, crypto, commodities

## Key Features

### 1. Data Sources Integration
- **Price Feeds**: OANDA API (unlimited rate) + IG Markets
- **News Sentiment**: Reuters, FXStreet, TradingView feeds
- **Economic Calendar**: Forex Factory, Investing.com
- **Market Correlations**: Cross-asset analysis with bonds, indices
- **Central Bank Sentiment**: Rate expectations and policy analysis

### 2. AI Decision Making
- **Adaptive Learning**: System learns from past trades and adjusts
- **Multi-factor Analysis**: Price action + news + economic + correlations
- **Real-time Processing**: Millisecond-level market monitoring
- **Confidence Scoring**: AI assigns confidence levels to trade decisions

### 3. Risk Management
- **Position Sizing**: Small lots (0.1 typically)
- **Stop Loss/Take Profit**: Automatic risk controls
- **Rate Limiting**: API usage protection
- **Demo Only**: No live trading risk

## Current Status

### System Metrics (as of last update)
- **Price Updates Received**: 482,041+
- **Analysis Cycles**: 21,765+
- **Total Trades**: 0 (monitoring mode)
- **Active Positions**: None
- **Win Rate**: 50% baseline across all instruments

### Real-time Data Flow
The system continuously updates `trading_data.json` with:
- Recent price movements
- Session statistics
- Per-instrument performance metrics
- AI scoring and decision data

## File Structure

```
ai_trading/
├── Core Trading Systems
│   ├── ig_trading_api.py              # Basic IG API client
│   ├── hybrid_oanda_ig_trader.py      # Advanced hybrid system
│   ├── adaptive_ai_trader.py          # Self-learning AI trader
│   └── enhanced_intelligent_trader.py # Multi-source integration
├── Analysis & Monitoring
│   ├── trading_dashboard.py           # Streamlit dashboard
│   ├── volatility_analyzer.py         # Market volatility analysis
│   └── comprehensive_ig_explorer.py   # Market exploration
├── Position Management
│   ├── close_all_trades.py           # Emergency close all
│   ├── close_positions_api.py        # Position closing API
│   └── check_all_positions.py        # Position monitoring
├── Data & Logs
│   ├── trading_data.json             # Live trading data
│   ├── *.log files                   # System logs
│   └── ai_trading_session_*.csv      # Historical sessions
└── Configuration
    ├── README.md                     # Basic setup guide
    └── TRADING_SYSTEM_OVERVIEW.md    # This documentation
```

## Usage

### Running the Main System
```bash
# Basic IG API trading
python3 ig_trading_api.py

# Advanced hybrid system (recommended)
python3 hybrid_oanda_ig_trader.py

# Self-learning AI trader
python3 adaptive_ai_trader.py
```

### Monitoring Dashboard
```bash
streamlit run trading_dashboard.py --server.port 8501
```

### Position Management
```bash
# Check current positions
python3 check_all_positions.py

# Close all positions (emergency)
python3 close_all_trades.py
```

## Safety Features

1. **Demo Account Only**: All trading on IG demo environment
2. **Small Position Sizes**: Limited risk per trade
3. **Rate Limiting**: Prevents API overuse
4. **Comprehensive Logging**: Full audit trail
5. **Emergency Stops**: Quick position closing capabilities

## AI Learning System

### Adaptive Thresholds
- **Trend Threshold**: 0.0015 (adjustable)
- **Profit Threshold**: 0.0008 (adjustable)
- **Confidence Threshold**: 0.65 (adjustable)
- **Max Hold Time**: 45 seconds (adjustable)

### Learning Components
- **Successful Patterns**: Tracks winning trade conditions
- **Failed Patterns**: Learns from losses
- **Market Conditions**: Historical context analysis
- **Correlation Strengths**: Cross-asset relationship tracking

## Updates and Changes

### Change Log
- **Initial Setup**: Basic IG API integration
- **Hybrid System**: Added OANDA price feeds for better data
- **AI Integration**: Machine learning and adaptive algorithms
- **Dashboard**: Real-time monitoring capabilities
- **Fighter Jet HUD**: Clean military-style interface
- **Position Closing Fix**: Resolved API endpoint issues with correct format
- **Documentation**: This comprehensive overview

### Position Closing API Fix
**Issue**: Previous position closing attempts failed due to incorrect API format
**Solution**: Implemented correct IG API v1 format with required fields:
```json
{
    "_method": "DELETE",
    "dealId": "<position_deal_id>",
    "epic": "<instrument_epic>",
    "expiry": "<position_expiry>",
    "direction": "SELL/BUY",
    "size": "<position_size>",
    "level": null,
    "orderType": "MARKET",
    "timeInForce": "FILL_OR_KILL",
    "quoteId": null,
    "forceOpen": false,
    "guaranteedStop": false,
    "currencyCode": "<position_currency>"
}
```
**Headers**: Version 1, Content-Type: application/json; charset=UTF-8
**Method**: POST to `/positions/otc` (not DELETE)

### Future Enhancements
- [ ] Additional data sources integration
- [ ] Enhanced ML algorithms
- [ ] Better risk management features
- [ ] Performance optimization
- [ ] Extended instrument coverage

## Maintenance

### Regular Checks
1. Monitor log files for errors
2. Check API rate limits
3. Review trading performance
4. Update credentials if needed
5. System resource monitoring

### Troubleshooting
- **Authentication Issues**: Check credentials in scripts
- **Rate Limiting**: Monitor API usage in logs
- **Data Feed Problems**: Check OANDA/IG API status
- **Performance Issues**: Review system resources

---

*Last Updated: 2026-05-14*
*System Status: Active Monitoring Mode*