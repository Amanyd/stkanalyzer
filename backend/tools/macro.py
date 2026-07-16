import yfinance as yf
import datetime
from typing import Dict, Any
import pandas as pd
import pandas_datareader.data as web

class MacroTool:
    # India Economic Macro Series (FRED)
    # INDCPIALLMINMEI = India Consumer Price Index (CPI)
    # INTDSRINM193N = India Interest Rate (Repo Rate equivalent proxy)
    
    # Market Indices (Yahoo)
    # ^NSEI = Nifty 50
    # ^INDIAVIX = India VIX
    
    @staticmethod
    def get_macro_indicator(series_id: str = "^NSEI", days_back: int = 365) -> str:
        """
        Fetches macroeconomic context for the Indian market.
        Supports Yahoo Finance tickers (e.g. ^NSEI) or FRED Series IDs (e.g. INDCPIALLMINMEI).
        """
        try:
            if series_id in ["INDCPIALLMINMEI", "INTDSRINM193N"]:
                # Fetch Economic Data from FRED
                end = datetime.datetime.now()
                start = end - datetime.timedelta(days=days_back)
                data = web.DataReader(series_id, 'fred', start, end)
                if data.empty:
                    return f"No data found for FRED series: {series_id}"
                latest = data.tail(5).reset_index()
                latest['DATE'] = latest['DATE'].dt.strftime('%Y-%m-%d')
                return latest.to_json(orient="records")
            else:
                # Fetch Market Data from Yahoo
                data = yf.download(series_id, period=f"{days_back}d", progress=False)
                if data.empty:
                    return f"No data found for macro series: {series_id}"
                latest = data.tail(5).reset_index()
                if 'Date' in latest.columns:
                    latest['Date'] = latest['Date'].dt.strftime('%Y-%m-%d')
                if isinstance(latest.columns, pd.MultiIndex):
                    latest.columns = [col[0] for col in latest.columns]
                return latest.to_json(orient="records")
        except Exception as e:
            return f"Error fetching macro data for {series_id}: {str(e)}"
