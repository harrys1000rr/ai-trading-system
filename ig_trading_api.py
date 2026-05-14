#!/usr/bin/env python3
"""
IG Markets Trading API Script
Uses the IG REST API to place test trades on specified instruments
"""

import requests
import json
import time
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class IGTradingAPI:
    """IG Markets Trading API client for placing trades"""
    
    def __init__(self, api_key: str, is_demo: bool = True):
        """Initialize the IG Trading API client
        
        Args:
            api_key: IG Markets API key
            is_demo: Whether to use demo account (True) or live account (False)
        """
        self.api_key = api_key
        self.is_demo = is_demo
        
        # Use demo endpoint for testing - try different regional endpoints
        if is_demo:
            # Try different demo endpoints for different regions
            self.base_url = "https://demo-api.ig.com/gateway/deal"  # UK/EU
            # Alternative: https://demo-api.ig.com/gateway/deal (US might be different)
        else:
            self.base_url = "https://api.ig.com/gateway/deal"
        
        self.session = requests.Session()
        self.session.headers.update({
            'X-IG-API-KEY': self.api_key,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Version': '2'
        })
        
        # Authentication tokens
        self.cst_token = None
        self.security_token = None
        self.account_id = None
        
        # Target instruments for trading
        self.instruments = {
            # Indices
            'FTSE 100': 'IX.D.FTSE.DAILY.IP',
            'US Tech 100': 'IX.D.NASDAQ.DAILY.IP', 
            'Germany 40': 'IX.D.DAX.DAILY.IP',
            'Wall Street': 'IX.D.DOW.DAILY.IP',
            
            # Forex
            'EUR/GBP': 'CS.D.EURGBP.TODAY.IP',
            'EUR/USD': 'CS.D.EURUSD.TODAY.IP',
            'GBP/USD': 'CS.D.GBPUSD.TODAY.IP',
            'USD/JPY': 'CS.D.USDJPY.TODAY.IP',
            
            # Crypto
            'Bitcoin': 'CS.D.BITCOIN.TODAY.IP',
            'Ether': 'CS.D.ETHEREUM.TODAY.IP',
            
            # Commodities
            'Spot Gold': 'CS.D.CFIGOLD.TODAY.IP',
            'Oil - US Crude': 'CC.D.CL.USS.IP',
            'Oil - Brent Crude': 'CC.D.LCO.USS.IP',
            
            # Stocks
            'Barclays PLC': 'KA.D.BARC.CASH.IP',
            'Lloyds Banking Group PLC': 'KA.D.LLOY.CASH.IP',
            'Tesco PLC': 'KA.D.TSCO.CASH.IP',
            'Amazon.com Inc (24 Hours)': 'UA.D.AMZN.CASH.IP',
            'Apple Inc (24 Hours)': 'UA.D.AAPL.CASH.IP',
            'Tesla Motors Inc (24 Hours)': 'UA.D.TSLA.CASH.IP'
        }
    
    def authenticate(self, username: str, password: str) -> bool:
        """Authenticate with IG Markets API
        
        Args:
            username: IG Markets username
            password: IG Markets password
            
        Returns:
            bool: True if authentication successful
        """
        try:
            auth_data = {
                "identifier": username,
                "password": password
            }
            
            response = self.session.post(
                f"{self.base_url}/session",
                json=auth_data,
                timeout=30
            )
            
            logger.info(f"Authentication response status: {response.status_code}")
            logger.info(f"Authentication response headers: {dict(response.headers)}")
            logger.info(f"Authentication response body: {response.text}")
            
            if response.status_code == 200:
                # Extract authentication tokens
                self.cst_token = response.headers.get('CST')
                self.security_token = response.headers.get('X-SECURITY-TOKEN')
                
                if self.cst_token and self.security_token:
                    # Update session headers with auth tokens
                    self.session.headers.update({
                        'CST': self.cst_token,
                        'X-SECURITY-TOKEN': self.security_token
                    })
                    
                    # Get account info
                    account_data = response.json()
                    if 'accounts' in account_data and account_data['accounts']:
                        self.account_id = account_data['accounts'][0]['accountId']
                    
                    logger.info("Authentication successful")
                    logger.info(f"Account ID: {self.account_id}")
                    return True
                else:
                    logger.error("Authentication tokens not received")
                    return False
            else:
                logger.error(f"Authentication failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return False
    
    def get_account_info(self) -> Optional[Dict]:
        """Get account information"""
        try:
            response = self.session.get(f"{self.base_url}/accounts", timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get account info: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return None
    
    def get_market_info(self, epic: str) -> Optional[Dict]:
        """Get market information for a specific instrument
        
        Args:
            epic: IG Markets epic code
            
        Returns:
            Dict: Market information or None
        """
        try:
            response = self.session.get(
                f"{self.base_url}/markets/{epic}",
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"Failed to get market info for {epic}: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting market info for {epic}: {e}")
            return None
    
    def get_prices(self, epic: str) -> Optional[Dict]:
        """Get current prices for an instrument
        
        Args:
            epic: IG Markets epic code
            
        Returns:
            Dict: Price information or None
        """
        try:
            response = self.session.get(
                f"{self.base_url}/markets/{epic}",
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'snapshot' in data:
                    return data['snapshot']
                return data
            else:
                logger.warning(f"Failed to get prices for {epic}: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting prices for {epic}: {e}")
            return None
    
    def place_trade(self, epic: str, direction: str, size: float, 
                   order_type: str = "MARKET", currency_code: str = "GBP",
                   time_in_force: str = "FILL_OR_KILL") -> Optional[Dict]:
        """Place a trade on IG Markets
        
        Args:
            epic: IG Markets epic code
            direction: 'BUY' or 'SELL'
            size: Trade size
            order_type: Order type (MARKET, LIMIT, etc.)
            currency_code: Currency for the trade
            time_in_force: Time in force setting
            
        Returns:
            Dict: Trade result or None
        """
        try:
            trade_data = {
                "epic": epic,
                "expiry": "-",
                "direction": direction,
                "size": size,
                "orderType": order_type,
                "timeInForce": time_in_force,
                "level": None,
                "stopLevel": None,
                "stopDistance": None,
                "trailingStop": None,
                "trailingStopIncrement": None,
                "forceOpen": True,
                "guaranteedStop": False,
                "currencyCode": currency_code
            }
            
            logger.info(f"Placing {direction} trade for {epic}, size: {size}")
            
            response = self.session.post(
                f"{self.base_url}/positions/otc",
                json=trade_data,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                deal_reference = result.get('dealReference')
                
                if deal_reference:
                    # Check deal status
                    time.sleep(1)  # Brief pause to allow deal to process
                    deal_status = self.get_deal_confirmation(deal_reference)
                    
                    logger.info(f"Trade placed successfully. Deal reference: {deal_reference}")
                    return {
                        'dealReference': deal_reference,
                        'status': deal_status,
                        'epic': epic,
                        'direction': direction,
                        'size': size
                    }
                else:
                    logger.error(f"No deal reference received: {result}")
                    return result
            else:
                logger.error(f"Failed to place trade: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error placing trade: {e}")
            return None
    
    def get_deal_confirmation(self, deal_reference: str) -> Optional[Dict]:
        """Get confirmation details for a deal
        
        Args:
            deal_reference: Deal reference from trade placement
            
        Returns:
            Dict: Deal confirmation details
        """
        try:
            response = self.session.get(
                f"{self.base_url}/confirms/{deal_reference}",
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"Failed to get deal confirmation: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting deal confirmation: {e}")
            return None
    
    def get_positions(self) -> Optional[List[Dict]]:
        """Get all open positions
        
        Returns:
            List: Open positions or None
        """
        try:
            response = self.session.get(f"{self.base_url}/positions", timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('positions', [])
            else:
                logger.error(f"Failed to get positions: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return None
    
    def close_position(self, deal_id: str, direction: str, size: float) -> Optional[Dict]:
        """Close an open position
        
        Args:
            deal_id: Deal ID of the position to close
            direction: Direction to close ('BUY' to close SELL position, 'SELL' to close BUY position)
            size: Size to close
            
        Returns:
            Dict: Close result or None
        """
        try:
            close_data = {
                "dealId": deal_id,
                "direction": direction,
                "size": size,
                "orderType": "MARKET",
                "timeInForce": "FILL_OR_KILL"
            }
            
            logger.info(f"Closing position {deal_id}, direction: {direction}, size: {size}")
            
            response = self.session.delete(
                f"{self.base_url}/positions/otc",
                json=close_data,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                deal_reference = result.get('dealReference')
                
                if deal_reference:
                    time.sleep(1)
                    deal_status = self.get_deal_confirmation(deal_reference)
                    
                    logger.info(f"Position closed successfully. Deal reference: {deal_reference}")
                    return {
                        'dealReference': deal_reference,
                        'status': deal_status,
                        'dealId': deal_id
                    }
                else:
                    return result
            else:
                logger.error(f"Failed to close position: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return None
    
    def run_test_trades(self, trade_size: float = 0.1) -> None:
        """Run test trades on all configured instruments
        
        Args:
            trade_size: Size for each test trade
        """
        logger.info("Starting test trades on configured instruments...")
        logger.info(f"Trade size: {trade_size}")
        
        successful_trades = []
        failed_trades = []
        
        for instrument_name, epic in self.instruments.items():
            try:
                logger.info(f"\n--- Testing {instrument_name} ({epic}) ---")
                
                # Get market info and current prices
                market_info = self.get_market_info(epic)
                if not market_info:
                    logger.warning(f"Could not get market info for {instrument_name}")
                    failed_trades.append(f"{instrument_name}: Market info unavailable")
                    continue
                
                # Check if market is open
                market_status = market_info.get('snapshot', {}).get('marketStatus')
                if market_status != 'TRADEABLE':
                    logger.warning(f"Market {instrument_name} is not tradeable (Status: {market_status})")
                    failed_trades.append(f"{instrument_name}: Not tradeable ({market_status})")
                    continue
                
                # Get current prices
                prices = market_info.get('snapshot', {})
                bid = prices.get('bid')
                offer = prices.get('offer')
                
                if bid and offer:
                    logger.info(f"Current prices - Bid: {bid}, Offer: {offer}")
                else:
                    logger.warning(f"No valid prices for {instrument_name}")
                    failed_trades.append(f"{instrument_name}: No valid prices")
                    continue
                
                # Place a small BUY trade
                trade_result = self.place_trade(
                    epic=epic,
                    direction="BUY", 
                    size=trade_size,
                    order_type="MARKET"
                )
                
                if trade_result and trade_result.get('dealReference'):
                    logger.info(f"✅ Successfully placed BUY trade for {instrument_name}")
                    successful_trades.append({
                        'instrument': instrument_name,
                        'epic': epic,
                        'direction': 'BUY',
                        'size': trade_size,
                        'dealReference': trade_result['dealReference'],
                        'prices': {'bid': bid, 'offer': offer}
                    })
                    
                    # Wait a moment before next trade
                    time.sleep(2)
                    
                else:
                    logger.error(f"❌ Failed to place trade for {instrument_name}")
                    failed_trades.append(f"{instrument_name}: Trade placement failed")
                
            except Exception as e:
                logger.error(f"Error testing {instrument_name}: {e}")
                failed_trades.append(f"{instrument_name}: {str(e)}")
                continue
        
        # Summary
        logger.info(f"\n{'='*60}")
        logger.info("TEST TRADE SUMMARY")
        logger.info(f"{'='*60}")
        logger.info(f"Successful trades: {len(successful_trades)}")
        logger.info(f"Failed trades: {len(failed_trades)}")
        
        if successful_trades:
            logger.info("\n✅ Successful Trades:")
            for trade in successful_trades:
                logger.info(f"  {trade['instrument']}: {trade['direction']} {trade['size']} @ {trade['prices']}")
        
        if failed_trades:
            logger.info("\n❌ Failed Trades:")
            for failure in failed_trades:
                logger.info(f"  {failure}")
        
        return successful_trades, failed_trades


def main():
    """Main function to run the IG Trading API"""
    print("IG Markets Trading API - Test Trade Script")
    print("=" * 50)
    
    # Demo API configuration
    API_KEY = "1621d93bf4af31f95d848ac9243f54f2cd4acb14"
    
    # Initialize the trading API
    trading_api = IGTradingAPI(api_key=API_KEY, is_demo=True)
    
    # Get login credentials
    print("\nDemo Account Login Required")
    print("Please enter your IG Markets demo account credentials:")
    username = input("Username: ").strip()
    password = input("Password: ").strip()
    
    if not username or not password:
        print("Username and password are required!")
        return
    
    # Authenticate
    print("\nAuthenticating...")
    if not trading_api.authenticate(username, password):
        print("Authentication failed! Please check your credentials.")
        return
    
    # Get account info
    print("\nGetting account information...")
    account_info = trading_api.get_account_info()
    if account_info:
        print(f"Account ID: {trading_api.account_id}")
        if 'accounts' in account_info:
            for account in account_info['accounts']:
                balance = account.get('balance', {})
                print(f"Balance: {balance.get('balance', 'N/A')} {balance.get('currency', '')}")
    
    # Confirm before running trades
    print(f"\nReady to run test trades on {len(trading_api.instruments)} instruments:")
    for name in trading_api.instruments.keys():
        print(f"  • {name}")
    
    confirm = input(f"\nProceed with test trades? (y/N): ").strip().lower()
    if confirm != 'y':
        print("Test trades cancelled.")
        return
    
    # Run test trades
    print("\nStarting test trades...")
    successful_trades, failed_trades = trading_api.run_test_trades(trade_size=0.1)
    
    # Show final positions
    print("\nChecking current positions...")
    positions = trading_api.get_positions()
    if positions:
        print(f"Open positions: {len(positions)}")
        for position in positions:
            market = position.get('market', {})
            print(f"  {market.get('instrumentName', 'Unknown')}: {position.get('direction')} {position.get('size')}")
    else:
        print("No open positions or failed to retrieve positions")
    
    print(f"\nScript completed!")
    print(f"Successful trades: {len(successful_trades)}")
    print(f"Failed trades: {len(failed_trades)}")


if __name__ == "__main__":
    main()