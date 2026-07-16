import yfinance as yf
import requests
import feedparser
import urllib.parse
from bs4 import BeautifulSoup
from tools.document_intelligence import DocumentIntelligenceTool

class FilingCrawler:
    @staticmethod
    def crawl_latest_news(ticker: str):
        """
        Crawls recent primary sources (Announcements, Transcripts) via Google News RSS,
        extracts the full text, and ingests it into LlamaIndex.
        """
        ticker_sym = ticker.upper()
        if ticker_sym.endswith(".NS") or ticker_sym.endswith(".BO"):
            company_name = ticker_sym.split('.')[0]
        else:
            company_name = ticker_sym
            ticker_sym += ".NS"
            
        try:
            # Query for primary sources rather than generic news
            query = f'"{company_name}" AND ("Earnings Call Transcript" OR "Annual Report" OR "Press Release" OR "NSE Announcement")'
            encoded_query = urllib.parse.quote(query)
            rss_url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
            
            feed = feedparser.parse(rss_url)
            
            if not feed.entries:
                return "No primary sources found."
                
            ingested_count = 0
            for item in feed.entries[:3]: # Limit to top 3 recent sources
                link = item.link
                title = item.title
                
                try:
                    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
                    response = requests.get(link, headers=headers, timeout=10)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        paragraphs = soup.find_all('p')
                        text_content = "\n".join([p.get_text() for p in paragraphs])
                        
                        # Only ingest if we found substantial text
                        if text_content.strip() and len(text_content) > 500:
                            DocumentIntelligenceTool.ingest_document(text_content, ticker_sym, title)
                            ingested_count += 1
                except Exception as e:
                    pass
            return f"Successfully crawled and ingested {ingested_count} primary sources."
        except Exception as e:
            return f"Error crawling sources: {str(e)}"

if __name__ == "__main__":
    FilingCrawler.crawl_latest_news("RELIANCE.NS")
