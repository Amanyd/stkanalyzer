from typing import List, Dict, Any
import requests
import feedparser
import urllib.parse
from bs4 import BeautifulSoup
import datetime

class NewsTool:
    """
    Primary Source Ingestion Tool.
    Crawls official sources and recent news via Google News RSS.
    """
    
    @staticmethod
    def get_latest_news(ticker: str, limit: int = 5) -> List[Dict[str, str]]:
        """
        Fetches the latest news and corporate announcements for a specific ticker.
        """
        ticker_sym = ticker.upper()
        if ticker_sym.endswith(".NS") or ticker_sym.endswith(".BO"):
            company_name = ticker_sym.split('.')[0]
        else:
            company_name = ticker_sym
            
        news_items = []
        try:
            query = f'"{company_name}" AND ("Earnings" OR "Annual Report" OR "Stock" OR "NSE" OR "BSE")'
            encoded_query = urllib.parse.quote(query)
            rss_url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
            
            feed = feedparser.parse(rss_url)
            
            for item in feed.entries[:limit]:
                link = item.link
                title = item.title
                published = item.get('published', datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"))
                source = item.get('source', {}).get('title', 'Google News')
                
                content = ""
                # Attempt to fetch full content, but gracefully fallback to title if blocked
                try:
                    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
                    response = requests.get(link, headers=headers, timeout=5)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        paragraphs = soup.find_all('p')
                        content = "\n".join([p.get_text() for p in paragraphs])
                except Exception:
                    pass
                
                if not content.strip():
                    content = title
                    
                news_items.append({
                    "title": title,
                    "link": link,
                    "published": published,
                    "summary": title, # Simplified summary
                    "content": content[:1500], # Limit content length
                    "source": source
                })
                
            return news_items
        except Exception as e:
            return [{"title": "Error fetching news", "published": "", "source": "System", "content": str(e), "link": ""}]
