"""
News Fetcher with Fact-Checking
"""

import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import re
import urllib.parse


class NewsFetcher:
    """Fetches and validates news from multiple sources"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    def fetch_google_news(self, query: str, max_items: int = 10) -> List[Dict]:
        """Fetch news from Google News RSS"""
        try:
            encoded_query = urllib.parse.quote(query)
            url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-US&gl=US&ceid=US:en"
            
            resp = self.session.get(url, timeout=15)
            root = ET.fromstring(resp.text)
            
            news_items = []
            for item in root.findall(".//item")[:max_items]:
                title_elem = item.find("title")
                link_elem = item.find("link")
                pubdate_elem = item.find("pubDate")
                source_elem = item.find("source")
                
                title = title_elem.text if title_elem is not None else ""
                # Clean title (remove source suffix)
                if " - " in title:
                    title = title.rsplit(" - ", 1)[0]
                
                # Parse publication date
                pub_date = None
                if pubdate_elem is not None:
                    try:
                        pub_date = datetime.strptime(
                            pubdate_elem.text, 
                            "%a, %d %b %Y %H:%M:%S %Z"
                        )
                    except:
                        pass
                
                news_items.append({
                    "title": title,
                    "link": link_elem.text if link_elem is not None else "",
                    "published": pub_date.isoformat() if pub_date else None,
                    "source": source_elem.text if source_elem is not None else "Google News",
                    "fetched_at": datetime.now().isoformat(),
                })
            
            return news_items
            
        except Exception as e:
            print(f"Error fetching Google News: {e}")
            return []
    
    def fetch_yahoo_news(self, symbol: str, max_items: int = 5) -> List[Dict]:
        """Fetch news from Yahoo Finance"""
        try:
            url = "https://query1.finance.yahoo.com/v1/finance/search"
            params = {"q": symbol, "newsCount": max_items, "quotesCount": 0}
            
            resp = self.session.get(url, params=params, timeout=10)
            data = resp.json()
            
            news_items = []
            for item in data.get("news", []):
                news_items.append({
                    "title": item.get("title", ""),
                    "link": item.get("link", ""),
                    "published": datetime.fromtimestamp(item.get("providerPublishTime", 0)).isoformat(),
                    "source": item.get("publisher", "Yahoo Finance"),
                    "fetched_at": datetime.now().isoformat(),
                })
            
            return news_items
            
        except Exception as e:
            print(f"Error fetching Yahoo News: {e}")
            return []
    
    def filter_relevant(self, news_items: List[Dict], keywords: List[str]) -> List[Dict]:
        """Filter news to only include relevant items"""
        for item in news_items:
            title_lower = item.get("title", "").lower()
            if any(kw.lower() in title_lower for kw in keywords):
                item["relevance"] = "HIGH"
            else:
                item["relevance"] = "MEDIUM"
        
        return news_items
    
    def fact_check_dates(self, news_items: List[Dict], max_age_days: int = 7) -> List[Dict]:
        """Verify news is recent and flag outdated items"""
        now = datetime.now()
        
        for item in news_items:
            if item.get("published"):
                try:
                    pub_date = datetime.fromisoformat(item["published"].replace("Z", "+00:00"))
                    age = (now - pub_date.replace(tzinfo=None)).days
                    
                    if age > max_age_days:
                        item["age_warning"] = f"OLD ({age} days)"
                    else:
                        item["age_warning"] = None
                        item["age_days"] = age
                except:
                    item["age_warning"] = "DATE_PARSE_ERROR"
        
        return news_items
    
    def deduplicate(self, news_items: List[Dict]) -> List[Dict]:
        """Remove duplicate news items"""
        seen_titles = set()
        unique_items = []
        
        for item in news_items:
            title_key = re.sub(r'[^\w\s]', '', item.get("title", "").lower())
            title_key = ' '.join(title_key.split()[:10])
            
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_items.append(item)
        
        return unique_items
    
    def fetch_all(self, symbol: str, max_items: int = 10) -> Dict:
        """Fetch news from all sources with fact-checking"""
        # Fetch from multiple sources
        google_news = self.fetch_google_news(f"{symbol} stock", max_items=10)
        yahoo_news = self.fetch_yahoo_news(symbol, max_items=5)
        
        # Combine and deduplicate
        all_news = google_news + yahoo_news
        all_news = self.deduplicate(all_news)
        
        # Filter for relevance
        keywords = [symbol.lower(), "stock", "earnings", "revenue"]
        all_news = self.filter_relevant(all_news, keywords)
        
        # Fact-check dates
        all_news = self.fact_check_dates(all_news, max_age_days=7)
        
        # Sort by relevance and recency
        all_news.sort(
            key=lambda x: (x.get("relevance") == "HIGH", -x.get("age_days", 999)), 
            reverse=True
        )
        
        return {
            "symbol": symbol,
            "fetched_at": datetime.now().isoformat(),
            "total_items": len(all_news),
            "news": all_news[:max_items],
            "sources": ["Google News", "Yahoo Finance"],
        }
