import yfinance as yf
import pandas as pd
from typing import List
from .market_data import MarketDataTool

# Major Indian Sector Peers for robust fallback comparison
INDIAN_SECTOR_PEERS = {
    "Technology": ["TCS.NS", "INFY.NS", "HCLTECH.NS", "WIPRO.NS"],
    "Financial Services": ["HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "AXISBANK.NS"],
    "Energy": ["RELIANCE.NS", "ONGC.NS", "POWERGRID.NS", "NTPC.NS"],
    "Consumer Defensive": ["HUL.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS"],
    "Consumer Cyclical": ["MARUTI.NS", "M&M.NS", "TATAMOTORS.NS", "TITAN.NS"],
    "Healthcare": ["SUNPHARMA.NS", "DRREDDY.NS", "CIPLA.NS", "DIVISLAB.NS"],
    "Basic Materials": ["TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "ULTRACEMCO.NS"],
    "Industrials": ["LT.NS", "HAL.NS", "BEL.NS", "SIEMENS.NS"],
    "Utilities": ["TATAPOWER.NS", "ADANIGREEN.NS", "ADANIPOWER.NS"]
}

class CompareTool:
    @staticmethod
    def get_peers(ticker: str) -> List[str]:
        try:
            ticker = ticker.upper()
            if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
                ticker += ".NS"
                
            info = yf.Ticker(ticker).info
            sector = info.get("sector")
            
            peers = [ticker]
            if sector and sector in INDIAN_SECTOR_PEERS:
                # Add up to 3 peers, excluding the target ticker itself
                sector_peers = [p for p in INDIAN_SECTOR_PEERS[sector] if p != ticker]
                peers.extend(sector_peers[:3])
            
            return peers
        except Exception:
            return [ticker]

    @staticmethod
    def compare_companies(tickers: List[str]) -> str:
        """
        Compare multiple companies across key financial metrics.
        Returns a markdown table string for easy LLM formatting.
        """
        # If only 1 ticker is provided, automatically find peers!
        if len(tickers) == 1:
            tickers = CompareTool.get_peers(tickers[0])
            
        data = []
        for ticker in tickers:
            info = MarketDataTool.get_company_info(ticker)
            if "error" in info:
                continue
                
            data.append({
                "Ticker": ticker,
                "Name": info.get("name", "N/A"),
                "Sector": info.get("sector", "N/A"),
                "Mkt Cap": info.get("marketCap", "N/A"),
                "PE (Fwd)": info.get("forwardPE", "N/A"),
                "PE (Trail)": info.get("trailingPE", "N/A"),
                "Div Yield": info.get("dividendYield", "N/A"),
                "Beta": info.get("beta", "N/A")
            })
            
        if not data:
            return "Could not retrieve data for the requested tickers."
            
        df = pd.DataFrame(data)
        return df.to_markdown(index=False)
