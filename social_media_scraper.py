#!/usr/bin/env python3
"""
Social Media Financial News Scraper
Free access to Twitter/X, Reddit, and other social platforms for breaking financial news
"""

import requests
import json
import re
from datetime import datetime, timedelta
import time
from typing import List, Dict
import asyncio
import aiohttp
from bs4 import BeautifulSoup
import urllib.parse

class SocialMediaNewsScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        # Free financial news aggregators and sources
        self.free_sources = {
            'finviz_news': 'https://finviz.com/news.ashx',
            'investing_news': 'https://www.investing.com/news/latest-news',
            'marketwatch_breaking': 'https://www.marketwatch.com/newsviewer',
            'yahoo_finance': 'https://finance.yahoo.com/news/',
            'seeking_alpha': 'https://seekingalpha.com/market-news',
            'benzinga': 'https://www.benzinga.com/news',
            'zerohedge': 'https://www.zerohedge.com/'
        }
        
        # Keywords for high-impact financial news
        self.breaking_keywords = [
            'breaking', 'urgent', 'alert', 'flash', 'just in', 'developing',
            'fed decision', 'rate cut', 'rate hike', 'earnings beat', 'earnings miss',
            'merger', 'acquisition', 'bankruptcy', 'ipo', 'guidance',
            'central bank', 'inflation', 'gdp', 'employment', 'trade war'
        ]
        
        # Social media patterns to avoid rate limits
        self.social_patterns = {
            'reddit_finance': [
                'https://www.reddit.com/r/investing.json',
                'https://www.reddit.com/r/SecurityAnalysis.json',
                'https://www.reddit.com/r/stocks.json',
                'https://www.reddit.com/r/forex.json',
                'https://www.reddit.com/r/CryptoCurrency.json'
            ],
            'nitter_feeds': [
                # Free Twitter alternative frontends (no API keys needed)
                'https://nitter.net/search?f=tweets&q=%23forex%20%23breakingnews',
                'https://nitter.net/search?f=tweets&q=%23bitcoin%20%23news',
                'https://nitter.net/search?f=tweets&q=%23markets%20%23alert'
            ]
        }

    async def scrape_finviz_news(self, session) -> List[Dict]:
        """Scrape Finviz news (free financial news)"""
        try:
            async with session.get(self.free_sources['finviz_news'], headers=self.headers) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    news_items = []
                    news_rows = soup.find_all('tr', class_='cursor-pointer')
                    
                    for row in news_rows[:20]:  # Latest 20 items
                        try:
                            time_cell = row.find('td', class_='news_date-time-td')
                            title_cell = row.find('td', class_='news_title-news-td')
                            
                            if time_cell and title_cell:
                                time_text = time_cell.get_text(strip=True)
                                title = title_cell.get_text(strip=True)
                                link_elem = title_cell.find('a')
                                link = link_elem.get('href', '') if link_elem else ''
                                
                                # Parse time
                                pub_time = self.parse_finviz_time(time_text)
                                
                                if pub_time and datetime.now() - pub_time < timedelta(hours=6):
                                    news_items.append({
                                        'title': title,
                                        'summary': title,  # Finviz doesn't have summaries
                                        'link': link,
                                        'published': pub_time.isoformat(),
                                        'source': 'Finviz',
                                        'type': 'scrape'
                                    })
                        except Exception as e:
                            continue
                    
                    return news_items
        except Exception as e:
            print(f"❌ Finviz scrape failed: {e}")
            return []

    def parse_finviz_time(self, time_str: str) -> datetime:
        """Parse Finviz time format"""
        try:
            # Handle formats like "Dec-31 10:30AM" or "10:30AM" (today)
            if len(time_str.split()) == 1:  # Just time, assume today
                time_part = time_str
                date_part = datetime.now().strftime('%m-%d')
            else:
                date_part, time_part = time_str.split()
                
            # Convert to datetime
            current_year = datetime.now().year
            if '-' in date_part:
                month_day = date_part
                datetime_str = f"{current_year}-{month_day} {time_part}"
                return datetime.strptime(datetime_str, '%Y-%b-%d %I:%M%p')
            else:
                # Today's news
                today = datetime.now().strftime('%Y-%m-%d')
                datetime_str = f"{today} {time_part}"
                return datetime.strptime(datetime_str, '%Y-%m-%d %I:%M%p')
        except:
            return datetime.now()

    async def scrape_reddit_finance(self, session) -> List[Dict]:
        """Scrape Reddit financial subreddits using JSON API"""
        news_items = []
        
        for reddit_url in self.social_patterns['reddit_finance']:
            try:
                async with session.get(reddit_url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        posts = data.get('data', {}).get('children', [])
                        
                        for post in posts[:10]:  # Top 10 posts
                            post_data = post.get('data', {})
                            created_utc = post_data.get('created_utc', 0)
                            created_time = datetime.fromtimestamp(created_utc)
                            
                            # Only recent posts (last 12 hours)
                            if datetime.now() - created_time < timedelta(hours=12):
                                title = post_data.get('title', '')
                                if any(keyword.lower() in title.lower() for keyword in self.breaking_keywords):
                                    news_items.append({
                                        'title': title,
                                        'summary': post_data.get('selftext', '')[:500],
                                        'link': f"https://reddit.com{post_data.get('permalink', '')}",
                                        'published': created_time.isoformat(),
                                        'source': f"Reddit - {reddit_url.split('/')[-1].replace('.json', '')}",
                                        'type': 'social',
                                        'score': post_data.get('score', 0),
                                        'comments': post_data.get('num_comments', 0)
                                    })
            except Exception as e:
                print(f"⚠️ Reddit scrape failed for {reddit_url}: {e}")
                continue
        
        return news_items

    async def scrape_yahoo_finance_news(self, session) -> List[Dict]:
        """Scrape Yahoo Finance news section"""
        try:
            async with session.get(self.free_sources['yahoo_finance'], headers=self.headers) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    news_items = []
                    # Look for news articles
                    articles = soup.find_all('h3') + soup.find_all('h2')
                    
                    for article in articles[:15]:
                        try:
                            link_elem = article.find('a')
                            if link_elem:
                                title = link_elem.get_text(strip=True)
                                link = link_elem.get('href', '')
                                
                                # Make relative URLs absolute
                                if link.startswith('/'):
                                    link = f"https://finance.yahoo.com{link}"
                                
                                if title and len(title) > 10:  # Filter out empty/short titles
                                    news_items.append({
                                        'title': title,
                                        'summary': title,  # Yahoo doesn't always have summaries on main page
                                        'link': link,
                                        'published': datetime.now().isoformat(),
                                        'source': 'Yahoo Finance',
                                        'type': 'scrape'
                                    })
                        except Exception as e:
                            continue
                    
                    return news_items
        except Exception as e:
            print(f"❌ Yahoo Finance scrape failed: {e}")
            return []

    def analyze_social_sentiment(self, news_item: Dict) -> Dict:
        """Analyze social media specific metrics"""
        title = news_item.get('title', '').lower()
        
        # Social media specific scoring
        urgency_score = 0
        viral_potential = 0
        
        # Check for urgent keywords
        urgent_keywords = ['breaking', 'urgent', 'alert', 'crash', 'pump', 'dump', 'moon', 'rekt']
        urgency_score = sum(2 for keyword in urgent_keywords if keyword in title)
        
        # Check engagement metrics (Reddit specific)
        if news_item.get('type') == 'social':
            score = news_item.get('score', 0)
            comments = news_item.get('comments', 0)
            viral_potential = min(10, score/100 + comments/50)
        
        # Market impact keywords
        impact_keywords = ['fed', 'bitcoin', 'crash', 'pump', 'earnings', 'merger', 'ipo']
        market_impact = sum(3 for keyword in impact_keywords if keyword in title)
        
        total_score = urgency_score + viral_potential + market_impact
        confidence = min(100, total_score * 10)  # Scale to 0-100%
        
        return {
            'urgency_score': urgency_score,
            'viral_potential': viral_potential,
            'market_impact': market_impact,
            'social_confidence': confidence,
            'is_viral': confidence > 70
        }

    async def run_social_scraping(self) -> List[Dict]:
        """Main scraping function"""
        print("🔥 SOCIAL MEDIA SCRAPER - Scanning free sources...")
        
        all_news = []
        connector = aiohttp.TCPConnector(limit=20, limit_per_host=5)
        
        async with aiohttp.ClientSession(connector=connector) as session:
            # Run all scrapers concurrently
            tasks = [
                self.scrape_finviz_news(session),
                self.scrape_reddit_finance(session),
                self.scrape_yahoo_finance_news(session)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, list):
                    all_news.extend(result)
        
        # Analyze each item
        analyzed_news = []
        for news_item in all_news:
            analysis = self.analyze_social_sentiment(news_item)
            if analysis['social_confidence'] > 30:  # Filter low-quality content
                enhanced_news = {**news_item, **analysis}
                analyzed_news.append(enhanced_news)
        
        # Sort by confidence and recency
        analyzed_news.sort(key=lambda x: x['social_confidence'], reverse=True)
        
        print(f"📱 Social Media Analysis Complete:")
        print(f"   📊 {len(all_news)} total items found")
        print(f"   🎯 {len(analyzed_news)} relevant items after filtering")
        print(f"   🔥 {len([n for n in analyzed_news if n['is_viral']])} viral potential items")
        
        # Save results
        result = {
            'timestamp': datetime.now().isoformat(),
            'total_items': len(all_news),
            'filtered_items': len(analyzed_news),
            'viral_items': [n for n in analyzed_news if n['is_viral']],
            'all_news': analyzed_news[:30]  # Top 30 items
        }
        
        with open('/Users/harrykhan/PycharmProjects/PythonProject/ai_trading/social_media_news.json', 'w') as f:
            json.dump(result, f, indent=2)
        
        return analyzed_news

def main():
    scraper = SocialMediaNewsScraper()
    
    print("📱 Social Media Financial News Scraper")
    print("Sources: Finviz, Reddit Finance Subs, Yahoo Finance")
    print("🚫 NO PAYWALLS, NO API KEYS REQUIRED")
    print()
    
    # Run scraping
    news_items = asyncio.run(scraper.run_social_scraping())
    
    if news_items:
        print("\n🔥 TOP VIRAL FINANCIAL NEWS:")
        for item in news_items[:5]:
            print(f"   📈 {item['title'][:80]}... (Confidence: {item['social_confidence']:.1f}%)")
    
if __name__ == "__main__":
    main()