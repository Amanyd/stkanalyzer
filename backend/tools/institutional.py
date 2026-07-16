import requests
import json
import traceback

class InstitutionalTool:
    """
    Tracks Foreign Institutional Investors (FII) and Domestic Institutional Investors (DII)
    daily activity on the Indian market.
    """
    
    @staticmethod
    def get_fii_dii_flow() -> str:
        """
        Fetches the latest FII/DII net buy/sell cash market activity.
        """
        try:
            # NSE requires a valid session cookie from the homepage first
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
            }
            s = requests.Session()
            s.get("https://www.nseindia.com", headers=headers, timeout=10)
            
            api_url = "https://www.nseindia.com/api/fiidiiTradeReact"
            response = s.get(api_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return json.dumps(data)
            else:
                return f"Failed to fetch FII/DII data from NSE. Status Code: {response.status_code}"
        except Exception as e:
            return f"Error fetching FII/DII flow: {str(e)}"
