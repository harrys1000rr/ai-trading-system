#!/usr/bin/env python3
"""
Enhanced News Analyzer - Multi-source free financial news aggregator
Pulls breaking news from RSS feeds, APIs, and social media without paywalls
"""

import requests
import feedparser
import json
import asyncio
import aiohttp
from datetime import datetime, timedelta
import re
from textblob import TextBlob
import yfinance as yf
import time
from typing import List, Dict, Optional
import threading

class EnhancedNewsAnalyzer:
    def __init__(self):
        self.news_sources = {
            'rss_feeds': [
                'https://feeds.reuters.com/reuters/businessNews',
                'https://feeds.reuters.com/news/wealth',
                'https://www.cnbc.com/id/100003114/device/rss/rss.html',  # Markets
                'https://www.cnbc.com/id/10001147/device/rss/rss.html',    # Business
                'https://feeds.marketwatch.com/marketwatch/realtimeheadlines/',
                'https://feeds.marketwatch.com/marketwatch/marketpulse/',
                'https://www.investing.com/rss/news.rss',
                'https://www.investing.com/rss/news_25.rss',  # Forex
                'https://www.investing.com/rss/news_1.rss',   # Commodities
                'https://feeds.finance.yahoo.com/rss/2.0/headline',
                'https://feeds.bloomberg.com/markets/news.rss',  # May have limits
                'https://feeds.ft.com/rss/1/world/us',  # FT Business
                'https://rss.cnn.com/rss/money_latest.rss',
                'https://feeds.a.dj.com/rss/RSSMarketsMain.xml',  # WSJ Markets
                'https://seekingalpha.com/market_currents.xml',
                'https://www.zerohedge.com/fullrss2.xml',
                'https://feeds.benzinga.com/benzinga'
            ],
            'free_apis': {
                'alpha_vantage': {
                    'base_url': 'https://www.alphavantage.co/query',
                    'api_key': 'demo',  # Free tier available
                    'function': 'NEWS_SENTIMENT'
                },
                'finnhub': {
                    'base_url': 'https://finnhub.io/api/v1/news',
                    'api_key': 'demo',  # Free tier available  
                    'category': 'general'
                },
                'newsapi': {
                    'base_url': 'https://newsapi.org/v2/everything',
                    'api_key': 'demo',  # Free tier available
                    'sources': 'financial-post,the-wall-street-journal'
                }
            }
        }
        
        # Keyword weights for relevance scoring
        self.high_impact_keywords = {
            'forex': ['fed', 'central bank', 'interest rate', 'inflation', 'gdp', 'employment', 'trade war', 'brexit'],
            'crypto': ['bitcoin', 'ethereum', 'crypto', 'blockchain', 'regulation', 'sec', 'etf', 'institutional'],
            'commodities': ['oil', 'gold', 'silver', 'copper', 'gas', 'opec', 'supply', 'demand', 'inventory'],
            'general': ['earnings', 'merger', 'acquisition', 'bankruptcy', 'ipo', 'guidance', 'beats', 'misses']
        }
        
        self.market_instruments = {
            'EUR/USD': ['euro', 'eur', 'usd', 'ecb', 'fed'],
            'GBP/USD': ['pound', 'gbp', 'sterling', 'brexit', 'boe'],
            'USD/JPY': ['yen', 'jpy', 'boj', 'japan'],
            'Gold': ['gold', 'precious metals', 'xau'],
            'Oil': ['oil', 'crude', 'wti', 'brent', 'opec'],
            'Bitcoin': ['bitcoin', 'btc', 'crypto']
        }

    async def fetch_rss_news(self, session, url: str) -> List[Dict]:
        """Fetch news from RSS feed"""
        try:
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    rss_content = await response.text()
                    feed = feedparser.parse(rss_content)
                    
                    news_items = []
                    for entry in feed.entries[:10]:  # Latest 10 items
                        published = getattr(entry, 'published_parsed', None)
                        if published:
                            pub_date = datetime(*published[:6])
                            # Only include news from last 4 hours
                            if datetime.now() - pub_date < timedelta(hours=4):
                                news_items.append({
                                    'title': entry.title,
                                    'summary': getattr(entry, 'summary', '')[:500],
                                    'link': entry.link,
                                    'published': pub_date.isoformat(),
                                    'source': feed.feed.get('title', url),
                                    'type': 'rss'
                                })
                    return news_items
        except Exception as e:
            print(f"❌ RSS feed {url} failed: {e}")
            return []

    async def fetch_all_rss_feeds(self) -> List[Dict]:
        """Fetch from all RSS feeds concurrently"""
        all_news = []
        connector = aiohttp.TCPConnector(limit=50, limit_per_host=10)
        
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [self.fetch_rss_news(session, url) for url in self.news_sources['rss_feeds']]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, list):
                    all_news.extend(result)
        
        return all_news

    def fetch_finnhub_news(self) -> List[Dict]:
        """Fetch from Finnhub free API"""
        try:
            url = "https://finnhub.io/api/v1/news"
            params = {
                'category': 'general',
                'token': 'demo'  # Free tier token
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                news_data = response.json()
                
                news_items = []
                for item in news_data[:15]:  # Latest 15 items
                    published = datetime.fromtimestamp(item.get('datetime', 0))
                    if datetime.now() - published < timedelta(hours=6):
                        news_items.append({
                            'title': item.get('headline', ''),
                            'summary': item.get('summary', '')[:500],
                            'link': item.get('url', ''),
                            'published': published.isoformat(),
                            'source': f"Finnhub - {item.get('source', '')}",
                            'type': 'api'
                        })
                return news_items
        except Exception as e:
            print(f"⚠️ Finnhub API failed: {e}")
            return []

    def analyze_sentiment_and_relevance(self, news_item: Dict) -> Dict:
        """Analyze sentiment and market relevance"""
        text = f"{news_item['title']} {news_item['summary']}"
        text_lower = text.lower()
        
        # Sentiment analysis
        blob = TextBlob(text)
        sentiment = blob.sentiment.polarity  # -1 to 1
        
        # Relevance scoring
        relevance_score = 0
        affected_instruments = []
        
        # Check for instrument-specific keywords
        for instrument, keywords in self.market_instruments.items():
            keyword_count = sum(1 for kw in keywords if kw.lower() in text_lower)
            if keyword_count > 0:
                relevance_score += keyword_count * 2
                affected_instruments.append(instrument)
        
        # Check for general high-impact keywords
        for category, keywords in self.high_impact_keywords.items():
            keyword_count = sum(1 for kw in keywords if kw.lower() in text_lower)
            relevance_score += keyword_count
        
        # Boost score for breaking news indicators
        breaking_indicators = ['breaking', 'urgent', 'alert', 'flash', 'just in']
        if any(indicator in text_lower for indicator in breaking_indicators):
            relevance_score += 5
        
        # Confidence calculation (0-100%)
        max_possible_score = 20  # Adjust based on your scoring system
        confidence = min(100, (relevance_score / max_possible_score) * 100)
        
        return {
            'sentiment': sentiment,
            'sentiment_label': 'positive' if sentiment > 0.1 else 'negative' if sentiment < -0.1 else 'neutral',
            'relevance_score': relevance_score,
            'confidence': confidence,
            'affected_instruments': affected_instruments,
            'is_breaking': any(indicator in text_lower for indicator in ['breaking', 'urgent', 'alert'])
        }

    def get_trading_signal(self, analysis: Dict, instrument: str) -> Optional[Dict]:
        """Generate trading signals based on news analysis"""
        if analysis['confidence'] < 75:  # Below 75% confidence threshold
            return None
        
        if instrument not in analysis['affected_instruments']:
            return None
        
        # Determine trade direction based on sentiment and instrument
        direction = None
        if analysis['sentiment'] > 0.3:
            if instrument in ['EUR/USD', 'GBP/USD', 'Gold', 'Bitcoin']:
                direction = 'BUY'
            elif instrument == 'USD/JPY':
                direction = 'BUY'  # Strong USD typically pushes USD/JPY higher
        elif analysis['sentiment'] < -0.3:
            if instrument in ['EUR/USD', 'GBP/USD', 'Gold', 'Bitcoin']:
                direction = 'SELL'
            elif instrument == 'USD/JPY':
                direction = 'SELL'
        
        if direction:
            return {
                'instrument': instrument,
                'direction': direction,
                'confidence': analysis['confidence'],
                'reasoning': f"News sentiment: {analysis['sentiment_label']}, Relevance: {analysis['relevance_score']}",
                'is_breaking': analysis['is_breaking'],
                'timestamp': datetime.now().isoformat()
            }
        
        return None

    def run_news_analysis(self) -> Dict:
        """Main analysis function"""
        print("🔥 ENHANCED NEWS ANALYZER - Scanning free sources...")
        
        # Fetch RSS news asynchronously
        print("📡 Fetching RSS feeds...")
        rss_news = asyncio.run(self.fetch_all_rss_feeds())
        
        # Fetch API news
        print("🔌 Fetching API feeds...")
        api_news = self.fetch_finnhub_news()
        
        # Handle None return values
        if api_news is None:
            api_news = []
        
        all_news = rss_news + api_news
        print(f"📰 Collected {len(all_news)} news items")
        
        # Analyze each news item
        analyzed_news = []
        trading_signals = []
        
        for news_item in all_news:
            analysis = self.analyze_sentiment_and_relevance(news_item)
            
            if analysis['confidence'] > 60:  # Only keep relevant news
                enhanced_news = {**news_item, **analysis}
                analyzed_news.append(enhanced_news)
                
                # Generate trading signals
                for instrument in self.market_instruments.keys():
                    signal = self.get_trading_signal(analysis, instrument)
                    if signal:
                        trading_signals.append(signal)
        
        # Sort by confidence and recency
        analyzed_news.sort(key=lambda x: (x['confidence'], x['published']), reverse=True)
        trading_signals.sort(key=lambda x: x['confidence'], reverse=True)
        
        result = {
            'timestamp': datetime.now().isoformat(),
            'total_news_items': len(all_news),
            'relevant_news_count': len(analyzed_news),
            'high_confidence_news': [n for n in analyzed_news if n['confidence'] > 80],
            'trading_signals': trading_signals,
            'top_news': analyzed_news[:10],
            'breaking_news': [n for n in analyzed_news if n['is_breaking']]
        }
        
        # Save results
        with open('/Users/harrykhan/PycharmProjects/PythonProject/ai_trading/enhanced_news_analysis.json', 'w') as f:
            json.dump(result, f, indent=2)
        
        # Print summary
        print(f"🎯 Analysis Complete:")
        print(f"   📊 {len(analyzed_news)} relevant news items")
        print(f"   🚨 {len([n for n in analyzed_news if n['confidence'] > 80])} high-confidence items")
        print(f"   📈 {len(trading_signals)} trading signals generated")
        print(f"   ⚡ {len([n for n in analyzed_news if n['is_breaking']])} breaking news items")
        
        if trading_signals:
            print("🔥 TOP TRADING SIGNALS:")
            for signal in trading_signals[:5]:
                print(f"   {signal['instrument']} - {signal['direction']} ({signal['confidence']:.1f}% confidence)")
        
        return result

    def run_continuous_monitoring(self, interval_minutes: int = 5):
        """Run continuous news monitoring"""
        print(f"🔄 Starting continuous monitoring every {interval_minutes} minutes...")
        
        while True:
            try:
                self.run_news_analysis()
                print(f"😴 Sleeping for {interval_minutes} minutes...")
                time.sleep(interval_minutes * 60)
            except KeyboardInterrupt:
                print("🛑 Monitoring stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in monitoring loop: {e}")
                time.sleep(30)  # Wait 30 seconds before retrying

def main():
    analyzer = EnhancedNewsAnalyzer()
    
    print("🚀 Enhanced News Analyzer - FREE SOURCES ONLY")
    print("Sources: RSS feeds from CNBC, Reuters, MarketWatch, Investing.com, etc.")
    print("APIs: Finnhub, Alpha Vantage (free tiers)")
    print()
    
    # Run single analysis
    result = analyzer.run_news_analysis()
    
    # Ask if user wants continuous monitoring
    response = input("\n🔄 Start continuous monitoring? (y/n): ")
    if response.lower() == 'y':
        analyzer.run_continuous_monitoring()

if __name__ == "__main__":
    main()