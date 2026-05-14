#!/usr/bin/env python3
"""
Comprehensive IG Trading Instrument Explorer
Advanced discovery and analysis of ALL available instruments across every asset class
"""

import requests
import json
import time
import logging
import statistics
import math
import csv
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
import re

# Enhanced logging setup
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('comprehensive_ig_analysis.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ComprehensiveIGExplorer:
    def __init__(self):
        self.API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
        self.USERNAME = "HARRY8830"
        self.PASSWORD = "Mother24!"
        self.base_url = "https://demo-api.ig.com/gateway/deal"
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        
        # Comprehensive instrument discovery patterns
        self.discovery_patterns = {
            # Major Stock Indices (Global)
            'major_indices': [
                'IX.D.FTSE.DAILY.IP', 'IX.D.NASDAQ.DAILY.IP', 'IX.D.DAX.DAILY.IP', 
                'IX.D.DOW.DAILY.IP', 'IX.D.SPTRD.DAILY.IP', 'IX.D.CAC.DAILY.IP',
                'IX.D.NIKKEI.DAILY.IP', 'IX.D.ASX.DAILY.IP', 'IX.D.FTMC.DAILY.IP',
                'IX.D.HANGSENG.DAILY.IP', 'IX.D.KOSPI.DAILY.IP', 'IX.D.SMI.DAILY.IP',
                'IX.D.AEX.DAILY.IP', 'IX.D.BEL20.DAILY.IP', 'IX.D.IBEX.DAILY.IP',
                'IX.D.STOXX50E.DAILY.IP', 'IX.D.MIB.DAILY.IP', 'IX.D.PSI20.DAILY.IP'
            ],
            
            # Forex - Major Pairs
            'forex_majors': [
                'CS.D.EURUSD.TODAY.IP', 'CS.D.GBPUSD.TODAY.IP', 'CS.D.USDJPY.TODAY.IP',
                'CS.D.USDCHF.TODAY.IP', 'CS.D.AUDUSD.TODAY.IP', 'CS.D.USDCAD.TODAY.IP',
                'CS.D.NZDUSD.TODAY.IP'
            ],
            
            # Forex - Cross Pairs
            'forex_crosses': [
                'CS.D.EURGBP.TODAY.IP', 'CS.D.EURJPY.TODAY.IP', 'CS.D.GBPJPY.TODAY.IP',
                'CS.D.EURAUD.TODAY.IP', 'CS.D.GBPAUD.TODAY.IP', 'CS.D.AUDJPY.TODAY.IP',
                'CS.D.EURNZD.TODAY.IP', 'CS.D.GBPNZD.TODAY.IP', 'CS.D.AUDNZD.TODAY.IP',
                'CS.D.EURCHF.TODAY.IP', 'CS.D.GBPCHF.TODAY.IP', 'CS.D.AUDCHF.TODAY.IP',
                'CS.D.NZDCHF.TODAY.IP', 'CS.D.EURCAD.TODAY.IP', 'CS.D.GBPCAD.TODAY.IP',
                'CS.D.AUDCAD.TODAY.IP', 'CS.D.NZDCAD.TODAY.IP', 'CS.D.CHFJPY.TODAY.IP',
                'CS.D.CADJPY.TODAY.IP', 'CS.D.NZDJPY.TODAY.IP'
            ],
            
            # Forex - Exotic Pairs
            'forex_exotics': [
                'CS.D.USDTRY.TODAY.IP', 'CS.D.USDZAR.TODAY.IP', 'CS.D.USDMXN.TODAY.IP',
                'CS.D.EURTRY.TODAY.IP', 'CS.D.GBPTRY.TODAY.IP', 'CS.D.USDSEK.TODAY.IP',
                'CS.D.USDNOK.TODAY.IP', 'CS.D.USDPLN.TODAY.IP', 'CS.D.USDCZK.TODAY.IP',
                'CS.D.USDHUF.TODAY.IP', 'CS.D.USDRON.TODAY.IP', 'CS.D.USDHRK.TODAY.IP',
                'CS.D.USDSGD.TODAY.IP', 'CS.D.USDHKD.TODAY.IP', 'CS.D.USDTHB.TODAY.IP',
                'CS.D.USDKRW.TODAY.IP', 'CS.D.USDIDR.TODAY.IP', 'CS.D.USDMYR.TODAY.IP'
            ],
            
            # Cryptocurrencies
            'cryptocurrencies': [
                'CS.D.BITCOIN.TODAY.IP', 'CS.D.ETHEREUM.TODAY.IP', 'CS.D.LITECOIN.TODAY.IP',
                'CS.D.BITCOINCASH.TODAY.IP', 'CS.D.RIPPLE.TODAY.IP', 'CS.D.STELLAR.TODAY.IP',
                'CS.D.EOS.TODAY.IP', 'CS.D.CHAINLINK.TODAY.IP', 'CS.D.ADA.TODAY.IP',
                'CS.D.POLKADOT.TODAY.IP', 'CS.D.DOGECOIN.TODAY.IP', 'CS.D.POLYGON.TODAY.IP',
                'CS.D.SHIBA.TODAY.IP', 'CS.D.AVALANCHE.TODAY.IP', 'CS.D.SOLANA.TODAY.IP',
                'CS.D.UNISWAP.TODAY.IP', 'CS.D.TERRA.TODAY.IP'
            ],
            
            # Commodities - Energy
            'energy_commodities': [
                'CC.D.CL.USS.IP', 'CC.D.LCO.USS.IP', 'CC.D.NG.USS.IP',
                'CC.D.GASOIL.USS.IP', 'CC.D.LLS.USS.IP', 'CC.D.RB.USS.IP'
            ],
            
            # Commodities - Metals
            'metals': [
                'CS.D.CFIGOLD.TODAY.IP', 'CS.D.CFISILVER.TODAY.IP', 'CC.D.HG.USS.IP',
                'CC.D.PL.USS.IP', 'CC.D.PA.USS.IP', 'CS.D.PLATINUM.TODAY.IP',
                'CS.D.PALLADIUM.TODAY.IP'
            ],
            
            # Commodities - Agriculture
            'agriculture': [
                'CC.D.C.USS.IP', 'CC.D.W.USS.IP', 'CC.D.S.USS.IP', 'CC.D.SM.USS.IP',
                'CC.D.BO.USS.IP', 'CC.D.CC.USS.IP', 'CC.D.CT.USS.IP', 'CC.D.SB.USS.IP',
                'CC.D.KC.USS.IP', 'CC.D.LB.USS.IP', 'CC.D.LC.USS.IP', 'CC.D.LH.USS.IP',
                'CC.D.FC.USS.IP'
            ],
            
            # Individual US Stocks - FAANG & Tech Giants
            'us_tech_giants': [
                'UA.D.AAPL.CASH.IP', 'UA.D.MSFT.CASH.IP', 'UA.D.GOOGL.CASH.IP',
                'UA.D.AMZN.CASH.IP', 'UA.D.META.CASH.IP', 'UA.D.TSLA.CASH.IP',
                'UA.D.NVDA.CASH.IP', 'UA.D.NFLX.CASH.IP', 'UA.D.PYPL.CASH.IP',
                'UA.D.ADBE.CASH.IP', 'UA.D.INTC.CASH.IP', 'UA.D.AMD.CASH.IP',
                'UA.D.CRM.CASH.IP', 'UA.D.ORCL.CASH.IP', 'UA.D.IBM.CASH.IP',
                'UA.D.UBER.CASH.IP', 'UA.D.LYFT.CASH.IP', 'UA.D.SPOT.CASH.IP'
            ],
            
            # US Stocks - Financial & Healthcare
            'us_finance_healthcare': [
                'UA.D.JPM.CASH.IP', 'UA.D.BAC.CASH.IP', 'UA.D.WFC.CASH.IP',
                'UA.D.GS.CASH.IP', 'UA.D.MS.CASH.IP', 'UA.D.C.CASH.IP',
                'UA.D.JNJ.CASH.IP', 'UA.D.UNH.CASH.IP', 'UA.D.PFE.CASH.IP',
                'UA.D.ABBV.CASH.IP', 'UA.D.TMO.CASH.IP', 'UA.D.ABT.CASH.IP',
                'UA.D.BMY.CASH.IP', 'UA.D.LLY.CASH.IP', 'UA.D.MRK.CASH.IP'
            ],
            
            # US Stocks - Meme/Volatile Stocks
            'us_meme_volatile': [
                'UA.D.GME.CASH.IP', 'UA.D.AMC.CASH.IP', 'UA.D.BB.CASH.IP',
                'UA.D.PLTR.CASH.IP', 'UA.D.SPCE.CASH.IP', 'UA.D.WISH.CASH.IP',
                'UA.D.CLOV.CASH.IP', 'UA.D.RIVN.CASH.IP', 'UA.D.LCID.CASH.IP',
                'UA.D.NIO.CASH.IP', 'UA.D.XPEV.CASH.IP', 'UA.D.LI.CASH.IP'
            ],
            
            # UK Stocks - FTSE 100 Components
            'uk_stocks': [
                'KA.D.BARC.CASH.IP', 'KA.D.LLOY.CASH.IP', 'KA.D.HSBA.CASH.IP',
                'KA.D.VOD.CASH.IP', 'KA.D.BT-A.CASH.IP', 'KA.D.TSCO.CASH.IP',
                'KA.D.SHEL.CASH.IP', 'KA.D.BP.CASH.IP', 'KA.D.AZN.CASH.IP',
                'KA.D.GSK.CASH.IP', 'KA.D.ULVR.CASH.IP', 'KA.D.RB.CASH.IP',
                'KA.D.DGE.CASH.IP', 'KA.D.AAL.CASH.IP', 'KA.D.IAG.CASH.IP',
                'KA.D.ROLLS.CASH.IP', 'KA.D.AVV.CASH.IP', 'KA.D.GLEN.CASH.IP'
            ],
            
            # European Stocks
            'european_stocks': [
                'GD.D.ASML.CASH.IP', 'GD.D.SAP.CASH.IP', 'GD.D.NESN.CASH.IP',
                'GD.D.ROG.CASH.IP', 'GD.D.NOVN.CASH.IP', 'GD.D.ADYEN.CASH.IP',
                'FD.D.OR.CASH.IP', 'FD.D.MC.CASH.IP', 'FD.D.AI.CASH.IP',
                'FD.D.SAN.CASH.IP', 'GD.D.VOW3.CASH.IP', 'GD.D.SIE.CASH.IP'
            ],
            
            # Asian Stocks
            'asian_stocks': [
                'HK.D.0700.CASH.IP', 'HK.D.9988.CASH.IP', 'HK.D.0005.CASH.IP',
                'HK.D.0941.CASH.IP', 'HK.D.2318.CASH.IP', 'JP.D.7203.CASH.IP',
                'JP.D.6758.CASH.IP', 'JP.D.9984.CASH.IP'
            ],
            
            # Bonds & Interest Rates
            'bonds_rates': [
                'IX.D.US10YT.DAILY.IP', 'IX.D.UKGILT10YT.DAILY.IP', 'IX.D.GERBUND10YT.DAILY.IP',
                'IX.D.JPNGB10YT.DAILY.IP', 'IX.D.AUSGB10YT.DAILY.IP'
            ],
            
            # Sector ETFs & Specialty Indices
            'etfs_sectors': [
                'IX.D.TRAN.DAILY.IP', 'IX.D.UTIL.DAILY.IP', 'IX.D.BANK.DAILY.IP',
                'IX.D.OIL.DAILY.IP', 'IX.D.GOLD.DAILY.IP', 'IX.D.TECH.DAILY.IP'
            ]
        }
        
        # All discovered instruments
        self.all_instruments = {}
        self.analysis_results = []
        
    def authenticate(self):
        """Authenticate with IG API"""
        logger.info("🔐 Authenticating with IG API...")
        
        headers = {
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2'
        }
        
        auth_data = {"identifier": self.USERNAME, "password": self.PASSWORD}
        
        session = requests.Session()
        response = session.post(f"{self.base_url}/session", json=auth_data, headers=headers, timeout=20)
        
        if response.status_code == 200:
            self.cst_token = response.headers.get('CST')
            self.security_token = response.headers.get('X-SECURITY-TOKEN')
            logger.info(f"✅ Authentication successful")
            return True
        else:
            logger.error(f"❌ Authentication failed: {response.text}")
            return False
    
    def get_headers(self):
        """Get headers with authentication tokens"""
        return {
            'X-IG-API-KEY': self.API_KEY,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2',
            'CST': self.cst_token,
            'X-SECURITY-TOKEN': self.security_token
        }
    
    def discover_all_instruments(self):
        """Discover all instruments from predefined patterns"""
        logger.info("🔍 DISCOVERING ALL IG INSTRUMENTS...")
        
        for category, epics in self.discovery_patterns.items():
            logger.info(f"📂 Category: {category} ({len(epics)} instruments)")
            for epic in epics:
                # Extract instrument name from epic
                name = self.extract_name_from_epic(epic)
                self.all_instruments[name] = {
                    'epic': epic,
                    'category': category,
                    'discovered': True
                }
        
        total_discovered = len(self.all_instruments)
        logger.info(f"🎯 DISCOVERED {total_discovered} INSTRUMENTS ACROSS {len(self.discovery_patterns)} CATEGORIES")
        
        return self.all_instruments
    
    def extract_name_from_epic(self, epic):
        """Extract readable name from IG epic code"""
        # Epic parsing patterns
        patterns = {
            'IX.D.FTSE.DAILY.IP': 'FTSE 100',
            'IX.D.NASDAQ.DAILY.IP': 'US Tech 100',
            'IX.D.DAX.DAILY.IP': 'Germany 40',
            'IX.D.DOW.DAILY.IP': 'Wall Street',
            'IX.D.SPTRD.DAILY.IP': 'US 500',
            'CS.D.EURUSD.TODAY.IP': 'EUR/USD',
            'CS.D.GBPUSD.TODAY.IP': 'GBP/USD',
            'CS.D.USDJPY.TODAY.IP': 'USD/JPY',
            'CS.D.BITCOIN.TODAY.IP': 'Bitcoin',
            'CS.D.ETHEREUM.TODAY.IP': 'Ethereum',
            'CC.D.CL.USS.IP': 'Oil - US Crude',
            'CC.D.LCO.USS.IP': 'Oil - Brent Crude',
            'UA.D.AAPL.CASH.IP': 'Apple Inc',
            'UA.D.TSLA.CASH.IP': 'Tesla Motors Inc'
        }
        
        if epic in patterns:
            return patterns[epic]
        
        # Generic parsing
        parts = epic.split('.')
        if len(parts) >= 3:
            instrument_code = parts[2]
            
            # Currency pairs
            if len(instrument_code) == 6 and instrument_code.isalpha():
                return f"{instrument_code[:3]}/{instrument_code[3:]}"
            
            # Stock codes
            if parts[0] in ['UA', 'KA', 'GD', 'FD', 'HK', 'JP']:
                return f"{instrument_code} Stock"
            
            # Indices
            if parts[0] == 'IX':
                return f"{instrument_code} Index"
            
            # Commodities
            if parts[0] == 'CC':
                return f"{instrument_code} Commodity"
        
        return epic  # Fallback to epic
    
    def analyze_comprehensive_instrument(self, name, data):
        """Comprehensive analysis of a single instrument"""
        epic = data['epic']
        category = data['category']
        
        session = requests.Session()
        headers = self.get_headers()
        
        try:
            # Get market data
            market_response = session.get(f"{self.base_url}/markets/{epic}", headers=headers, timeout=15)
            
            if market_response.status_code != 200:
                return None
            
            market_data = market_response.json()
            snapshot = market_data.get('snapshot', {})
            instrument_data = market_data.get('instrument', {})
            dealing_rules = market_data.get('dealingRules', {})
            
            # Basic validation
            market_status = snapshot.get('marketStatus', 'Unknown')
            if market_status == 'OFFLINE':
                return None
            
            bid = snapshot.get('bid')
            offer = snapshot.get('offer')
            
            if not bid or not offer or bid <= 0 or offer <= 0:
                return None
            
            # Comprehensive analysis
            analysis = self.calculate_comprehensive_metrics(
                snapshot, instrument_data, dealing_rules, name, epic, category
            )
            
            if analysis:
                logger.info(f"✅ {name[:30]:<30} | Score: {analysis['total_score']:6.1f} | Cat: {category[:15]:<15}")
                return analysis
            
        except Exception as e:
            logger.error(f"❌ {name}: Analysis error - {str(e)}")
            return None
    
    def calculate_comprehensive_metrics(self, snapshot, instrument_data, dealing_rules, name, epic, category):
        """Calculate comprehensive volatility and trading metrics"""
        try:
            bid = snapshot.get('bid')
            offer = snapshot.get('offer')
            mid_price = (bid + offer) / 2
            
            # Core spread metrics
            spread_absolute = abs(offer - bid)
            spread_percent = (spread_absolute / mid_price) * 100
            
            # Price movement metrics
            high = snapshot.get('high', mid_price)
            low = snapshot.get('low', mid_price)
            net_change = snapshot.get('netChange', 0)
            percent_change = snapshot.get('percentageChange', 0)
            
            daily_range = high - low if high and low else 0
            daily_range_percent = (daily_range / mid_price) * 100 if mid_price != 0 else 0
            
            # Market microstructure
            market_status = snapshot.get('marketStatus', 'Unknown')
            update_time = snapshot.get('updateTime', '')
            delay_time = snapshot.get('delayTime', 0)
            
            # Instrument characteristics
            margin_factor = instrument_data.get('marginFactor', 100)
            margin_factor_unit = instrument_data.get('marginFactorUnit', 'PERCENTAGE')
            min_deal_size = dealing_rules.get('minDealSize', {}).get('value', 1)
            max_deal_size = dealing_rules.get('maxDealSize', {}).get('value', 1000000)
            
            # Currency and units
            currency = instrument_data.get('currencies', [{}])[0].get('code', 'USD')
            unit = instrument_data.get('unit', 'AMOUNT')
            lot_size = instrument_data.get('lotSize', 1)
            
            # Trading conditions
            controlled_risk_allowed = dealing_rules.get('controlledRiskAllowed', False)
            streaming_prices_available = instrument_data.get('streamingPricesAvailable', False)
            
            # Advanced volatility scoring
            volatility_score = self.calculate_advanced_volatility_score(
                spread_percent, daily_range_percent, abs(percent_change),
                margin_factor, category, name
            )
            
            # Liquidity score
            liquidity_score = self.calculate_liquidity_score(
                spread_percent, min_deal_size, max_deal_size, streaming_prices_available
            )
            
            # Risk score
            risk_score = self.calculate_risk_score(
                margin_factor, daily_range_percent, category, controlled_risk_allowed
            )
            
            # Day trading suitability
            day_trading_score = self.calculate_day_trading_score(
                volatility_score, liquidity_score, spread_percent, 
                streaming_prices_available, market_status
            )
            
            # Total score (weighted combination)
            total_score = (
                volatility_score * 0.35 +
                liquidity_score * 0.25 +
                day_trading_score * 0.25 +
                risk_score * 0.15
            )
            
            return {
                'name': name,
                'epic': epic,
                'category': category,
                'current_price': mid_price,
                'currency': currency,
                'bid': bid,
                'offer': offer,
                'spread_absolute': spread_absolute,
                'spread_percent': spread_percent,
                'daily_range_percent': daily_range_percent,
                'percent_change': percent_change,
                'net_change': net_change,
                'high': high,
                'low': low,
                'market_status': market_status,
                'margin_factor': margin_factor,
                'min_deal_size': min_deal_size,
                'max_deal_size': max_deal_size,
                'controlled_risk_allowed': controlled_risk_allowed,
                'streaming_prices_available': streaming_prices_available,
                'volatility_score': volatility_score,
                'liquidity_score': liquidity_score,
                'risk_score': risk_score,
                'day_trading_score': day_trading_score,
                'total_score': total_score,
                'lot_size': lot_size,
                'unit': unit
            }
            
        except Exception as e:
            logger.error(f"Error calculating metrics for {name}: {e}")
            return None
    
    def calculate_advanced_volatility_score(self, spread_pct, range_pct, change_pct, margin_factor, category, name):
        """Advanced volatility scoring algorithm"""
        base_score = (
            spread_pct * 15 +      # Spread indicates volatility
            range_pct * 8 +        # Daily range
            change_pct * 5 +       # Current movement
            (100 / margin_factor) * 2  # Lower margin = higher leverage = volatility
        )
        
        # Category bonuses
        category_multipliers = {
            'cryptocurrencies': 3.0,
            'forex_exotics': 2.5,
            'us_meme_volatile': 2.2,
            'energy_commodities': 1.8,
            'forex_crosses': 1.5,
            'metals': 1.3,
            'forex_majors': 1.2,
            'agriculture': 1.4,
            'major_indices': 1.0,
            'bonds_rates': 0.8
        }
        
        multiplier = category_multipliers.get(category, 1.0)
        
        # Specific instrument bonuses
        name_lower = name.lower()
        if any(x in name_lower for x in ['bitcoin', 'ethereum', 'crypto']):
            multiplier *= 1.5
        elif any(x in name_lower for x in ['tesla', 'gamestop', 'amc']):
            multiplier *= 1.4
        elif any(x in name_lower for x in ['try', 'zar', 'mxn']):
            multiplier *= 1.3
        
        return base_score * multiplier
    
    def calculate_liquidity_score(self, spread_pct, min_deal, max_deal, streaming):
        """Calculate liquidity score"""
        spread_score = max(0, 100 - spread_pct * 1000)  # Lower spread = higher liquidity
        size_score = min(100, math.log10(max_deal / min_deal) * 20)  # Larger range = more liquid
        streaming_bonus = 20 if streaming else 0
        
        return (spread_score * 0.6 + size_score * 0.3 + streaming_bonus * 0.1)
    
    def calculate_risk_score(self, margin_factor, range_pct, category, controlled_risk):
        """Calculate risk score (higher = more risky = more opportunity)"""
        margin_risk = 100 - margin_factor  # Lower margin = higher risk
        volatility_risk = range_pct * 10
        
        category_risk = {
            'cryptocurrencies': 50,
            'forex_exotics': 40,
            'us_meme_volatile': 45,
            'energy_commodities': 35,
            'forex_crosses': 25,
            'metals': 20,
            'forex_majors': 15,
            'major_indices': 10,
            'bonds_rates': 5
        }
        
        base_risk = category_risk.get(category, 20)
        controlled_risk_bonus = 10 if controlled_risk else 0
        
        return margin_risk * 0.4 + volatility_risk * 0.3 + base_risk * 0.3 - controlled_risk_bonus
    
    def calculate_day_trading_score(self, vol_score, liq_score, spread_pct, streaming, status):
        """Calculate day trading suitability score"""
        base_score = (vol_score * 0.5 + liq_score * 0.5)
        
        # Penalize wide spreads for day trading
        spread_penalty = max(0, (spread_pct - 0.01) * 1000)
        
        # Bonuses
        streaming_bonus = 15 if streaming else 0
        status_bonus = 20 if status == 'TRADEABLE' else 0
        
        return max(0, base_score + streaming_bonus + status_bonus - spread_penalty)
    
    def run_comprehensive_analysis(self, max_workers=15):
        """Run comprehensive analysis on all discovered instruments"""
        logger.info("🚀 STARTING COMPREHENSIVE IG ANALYSIS")
        
        # Authenticate
        if not self.authenticate():
            return []
        
        # Discover all instruments
        instruments = self.discover_all_instruments()
        
        logger.info(f"⚡ Analyzing {len(instruments)} instruments with {max_workers} threads")
        
        start_time = time.time()
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all analysis tasks
            future_to_instrument = {
                executor.submit(self.analyze_comprehensive_instrument, name, data): (name, data)
                for name, data in instruments.items()
            }
            
            # Collect results
            completed = 0
            for future in as_completed(future_to_instrument):
                completed += 1
                name, data = future_to_instrument[future]
                
                if completed % 50 == 0:
                    logger.info(f"📊 Progress: {completed}/{len(instruments)} instruments analyzed")
                
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                except Exception as e:
                    logger.error(f"❌ {name}: Future exception - {e}")
        
        total_time = time.time() - start_time
        logger.info(f"\n⏳ Comprehensive analysis completed in {total_time:.2f} seconds")
        logger.info(f"📊 Successfully analyzed: {len(results)}/{len(instruments)} instruments")
        
        self.analysis_results = results
        return results
    
    def generate_comprehensive_rankings(self, results):
        """Generate comprehensive rankings and insights"""
        if not results:
            logger.error("No results to analyze!")
            return
        
        logger.info(f"\n{'='*120}")
        logger.info("🏆 COMPREHENSIVE IG TRADING ANALYSIS RESULTS")
        logger.info(f"{'='*120}")
        
        # Sort by total score
        sorted_results = sorted(results, key=lambda x: x['total_score'], reverse=True)
        
        # Top 20 Overall
        self.display_top_instruments(sorted_results[:20], "🔥 TOP 20 INSTRUMENTS OVERALL")
        
        # Category analysis
        self.analyze_by_categories(results)
        
        # Specialized rankings
        self.generate_specialized_rankings(results)
        
        # Market insights
        self.generate_market_insights(results)
        
        # Export to CSV
        self.export_to_csv(results)
    
    def display_top_instruments(self, instruments, title):
        """Display top instruments with detailed metrics"""
        logger.info(f"\n{title}")
        logger.info("=" * len(title))
        
        for i, inst in enumerate(instruments, 1):
            logger.info(f"\n{i:2}. 🎯 {inst['name'][:40]:<40} | Epic: {inst['epic']}")
            logger.info(f"    💰 Price: {inst['current_price']:>12.4f} {inst['currency']:<3} | Status: {inst['market_status']}")
            logger.info(f"    🔥 Total Score: {inst['total_score']:>6.1f} | Vol: {inst['volatility_score']:>6.1f} | Liq: {inst['liquidity_score']:>6.1f}")
            logger.info(f"    📊 Spread: {inst['spread_percent']:>6.3f}% | Range: {inst['daily_range_percent']:>6.2f}% | Change: {inst['percent_change']:>+6.2f}%")
            logger.info(f"    ⚖️  Margin: {inst['margin_factor']:>5.2f}% | Size: {inst['min_deal_size']:>8.2f}-{inst['max_deal_size']:>12.0f}")
            logger.info(f"    🏷️  Category: {inst['category'][:25]:<25} | Streaming: {'✅' if inst['streaming_prices_available'] else '❌'}")
    
    def analyze_by_categories(self, results):
        """Analyze results by asset categories"""
        logger.info(f"\n📋 ANALYSIS BY ASSET CATEGORIES")
        logger.info("=" * 50)
        
        categories = defaultdict(list)
        for result in results:
            categories[result['category']].append(result)
        
        category_stats = []
        for category, instruments in categories.items():
            if not instruments:
                continue
                
            avg_score = statistics.mean([i['total_score'] for i in instruments])
            avg_volatility = statistics.mean([i['volatility_score'] for i in instruments])
            avg_spread = statistics.mean([i['spread_percent'] for i in instruments])
            count = len(instruments)
            
            category_stats.append({
                'category': category,
                'count': count,
                'avg_score': avg_score,
                'avg_volatility': avg_volatility,
                'avg_spread': avg_spread,
                'top_instrument': max(instruments, key=lambda x: x['total_score'])
            })
        
        # Sort by average score
        category_stats.sort(key=lambda x: x['avg_score'], reverse=True)
        
        for i, cat in enumerate(category_stats, 1):
            logger.info(f"\n{i:2}. 🏷️  {cat['category'].replace('_', ' ').title()}")
            logger.info(f"    📊 Count: {cat['count']:<3} | Avg Score: {cat['avg_score']:6.1f} | Avg Vol: {cat['avg_volatility']:6.1f}")
            logger.info(f"    📈 Avg Spread: {cat['avg_spread']:6.3f}% | Top: {cat['top_instrument']['name'][:30]}")
    
    def generate_specialized_rankings(self, results):
        """Generate specialized rankings for different trading strategies"""
        
        # High volatility (for trend trading)
        high_vol = sorted(results, key=lambda x: x['volatility_score'], reverse=True)[:10]
        self.display_top_instruments(high_vol, "⚡ TOP 10 MOST VOLATILE (Trend Trading)")
        
        # Best liquidity (for scalping)
        high_liq = sorted(results, key=lambda x: x['liquidity_score'], reverse=True)[:10]
        self.display_top_instruments(high_liq, "💧 TOP 10 MOST LIQUID (Scalping)")
        
        # Best day trading (combination)
        day_trading = sorted(results, key=lambda x: x['day_trading_score'], reverse=True)[:10]
        self.display_top_instruments(day_trading, "🎯 TOP 10 DAY TRADING")
        
        # Low spread (for frequent trading)
        low_spread = sorted([r for r in results if r['spread_percent'] > 0], 
                          key=lambda x: x['spread_percent'])[:10]
        self.display_top_instruments(low_spread, "📊 TOP 10 LOWEST SPREADS")
        
        # High risk/reward
        high_risk = sorted(results, key=lambda x: x['risk_score'], reverse=True)[:10]
        self.display_top_instruments(high_risk, "🎲 TOP 10 HIGHEST RISK/REWARD")
    
    def generate_market_insights(self, results):
        """Generate comprehensive market insights"""
        logger.info(f"\n🧠 COMPREHENSIVE MARKET INSIGHTS")
        logger.info("=" * 50)
        
        # Overall statistics
        total_instruments = len(results)
        avg_total_score = statistics.mean([r['total_score'] for r in results])
        avg_volatility = statistics.mean([r['volatility_score'] for r in results])
        avg_spread = statistics.mean([r['spread_percent'] for r in results])
        
        logger.info(f"📊 Total Instruments Analyzed: {total_instruments}")
        logger.info(f"📈 Average Total Score: {avg_total_score:.2f}")
        logger.info(f"⚡ Average Volatility Score: {avg_volatility:.2f}")
        logger.info(f"📊 Average Spread: {avg_spread:.4f}%")
        
        # Market status distribution
        status_counts = defaultdict(int)
        for r in results:
            status_counts[r['market_status']] += 1
        
        logger.info(f"\n📊 Market Status Distribution:")
        for status, count in status_counts.items():
            percentage = (count / total_instruments) * 100
            logger.info(f"    {status}: {count} instruments ({percentage:.1f}%)")
        
        # Currency distribution
        currency_counts = defaultdict(int)
        for r in results:
            currency_counts[r['currency']] += 1
        
        logger.info(f"\n💱 Currency Distribution (Top 10):")
        sorted_currencies = sorted(currency_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        for currency, count in sorted_currencies:
            percentage = (count / total_instruments) * 100
            logger.info(f"    {currency}: {count} instruments ({percentage:.1f}%)")
        
        # Volatility insights
        high_vol_threshold = avg_volatility + statistics.stdev([r['volatility_score'] for r in results])
        high_vol_count = len([r for r in results if r['volatility_score'] > high_vol_threshold])
        
        logger.info(f"\n⚡ Volatility Insights:")
        logger.info(f"    High Volatility Instruments (>{high_vol_threshold:.1f}): {high_vol_count}")
        logger.info(f"    Percentage of High Vol: {(high_vol_count/total_instruments)*100:.1f}%")
        
        # Trading recommendations
        logger.info(f"\n💡 TRADING STRATEGY RECOMMENDATIONS:")
        logger.info(f"    🎯 Scalping: Focus on instruments with liquidity score >70 and spread <0.02%")
        logger.info(f"    📈 Day Trading: Use top day trading score instruments with streaming prices")
        logger.info(f"    🚀 Swing Trading: High volatility score instruments with good fundamentals")
        logger.info(f"    ⚖️  Risk Management: Monitor margin requirements and position sizing")
    
    def export_to_csv(self, results):
        """Export comprehensive results to CSV"""
        filename = f'comprehensive_ig_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        filepath = f'/Users/harrykhan/PycharmProjects/PythonProject/ig_instruments/{filename}'
        
        with open(filepath, 'w', newline='') as csvfile:
            fieldnames = [
                'rank', 'name', 'epic', 'category', 'current_price', 'currency',
                'spread_percent', 'daily_range_percent', 'percent_change',
                'market_status', 'margin_factor', 'min_deal_size', 'max_deal_size',
                'total_score', 'volatility_score', 'liquidity_score', 'risk_score',
                'day_trading_score', 'streaming_prices_available', 'controlled_risk_allowed'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            sorted_results = sorted(results, key=lambda x: x['total_score'], reverse=True)
            
            for i, result in enumerate(sorted_results, 1):
                writer.writerow({
                    'rank': i,
                    'name': result['name'],
                    'epic': result['epic'],
                    'category': result['category'],
                    'current_price': result['current_price'],
                    'currency': result['currency'],
                    'spread_percent': result['spread_percent'],
                    'daily_range_percent': result['daily_range_percent'],
                    'percent_change': result['percent_change'],
                    'market_status': result['market_status'],
                    'margin_factor': result['margin_factor'],
                    'min_deal_size': result['min_deal_size'],
                    'max_deal_size': result['max_deal_size'],
                    'total_score': result['total_score'],
                    'volatility_score': result['volatility_score'],
                    'liquidity_score': result['liquidity_score'],
                    'risk_score': result['risk_score'],
                    'day_trading_score': result['day_trading_score'],
                    'streaming_prices_available': result['streaming_prices_available'],
                    'controlled_risk_allowed': result['controlled_risk_allowed']
                })
        
        logger.info(f"\n📄 Comprehensive analysis exported to: {filename}")

def main():
    explorer = ComprehensiveIGExplorer()
    results = explorer.run_comprehensive_analysis(max_workers=20)
    
    if results:
        explorer.generate_comprehensive_rankings(results)
        logger.info(f"\n🎉 COMPREHENSIVE IG ANALYSIS COMPLETE!")
        logger.info(f"📊 {len(results)} instruments analyzed across all asset classes")
        logger.info(f"📈 Top volatile instruments identified for optimal day trading")
    else:
        logger.error("❌ No instruments could be analyzed")
    
    return results

if __name__ == "__main__":
    main()