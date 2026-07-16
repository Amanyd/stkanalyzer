import os
import duckdb
from typing import Dict, Any, List
from openbb import obb

def format_indian_ticker(ticker: str) -> str:
    """Ensure the ticker has the correct suffix for Indian markets if not provided."""
    ticker = ticker.upper()
    if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
        return f"{ticker}.NS"
    return ticker

# Initialize DuckDB for time-series caching persistently
db_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'cache.duckdb')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
ts_db = duckdb.connect(db_path)
ts_db.execute("CREATE TABLE IF NOT EXISTS price_cache (ticker VARCHAR, period VARCHAR, interval VARCHAR, data JSON)")

class MarketDataTool:
    @staticmethod
    def get_stock_price_history(ticker: str, period: str = "1y", interval: str = "1d") -> str:
        """
        Fetch historical price data (OHLCV) for a given stock using OpenBB, with DuckDB caching.
        """
        ticker = format_indian_ticker(ticker)
        
        # Check cache
        cache_query = f"SELECT data FROM price_cache WHERE ticker='{ticker}' AND period='{period}' AND interval='{interval}'"
        try:
            cached = ts_db.execute(cache_query).fetchone()
            if cached:
                return cached[0]
        except Exception:
            pass
            
        try:
            res = obb.equity.price.historical(symbol=ticker, provider='yfinance')
            if res.to_df().empty:
                return f"No price data found for {ticker}."
            df = res.to_df().reset_index()
            # OpenBB returns 'date' as index, which reset_index makes a column
            df['date'] = df['date'].dt.strftime('%Y-%m-%d')
            json_data = df.to_json(orient="records")
            
            # Save to cache
            ts_db.execute("INSERT INTO price_cache VALUES (?, ?, ?, ?)", [ticker, period, interval, json_data])
            
            return json_data
        except Exception as e:
            return f"Error fetching price data for {ticker}: {str(e)}"

    @staticmethod
    def get_financial_statements(ticker: str) -> Dict[str, Any]:
        """
        Fetch comprehensive financial statements using OpenBB: Income Statement, Balance Sheet, Cash Flow.
        """
        ticker = format_indian_ticker(ticker)
        try:
            inc_res = obb.equity.fundamental.income(symbol=ticker, provider='yfinance')
            bal_res = obb.equity.fundamental.balance(symbol=ticker, provider='yfinance')
            cash_res = obb.equity.fundamental.cash(symbol=ticker, provider='yfinance')
            
            return {
                "income_statement": inc_res.to_df().to_dict(orient="records") if inc_res else {},
                "balance_sheet": bal_res.to_df().to_dict(orient="records") if bal_res else {},
                "cash_flow": cash_res.to_df().to_dict(orient="records") if cash_res else {}
            }
        except Exception as e:
            return {"error": f"Error fetching financials for {ticker}: {str(e)}"}

    @staticmethod
    def get_company_info(ticker: str) -> Dict[str, Any]:
        """
        Fetch company metadata, basic valuation ratios, and description using OpenBB.
        """
        ticker = format_indian_ticker(ticker)
        try:
            res = obb.equity.profile(symbol=ticker, provider='yfinance')
            df = res.to_df()
            if not df.empty:
                return df.to_dict(orient="records")[0]
            return {"error": "No profile found."}
        except Exception as e:
            return {"error": f"Error fetching company info for {ticker}: {str(e)}"}

    @staticmethod
    def get_analyst_consensus(ticker: str) -> Dict[str, Any]:
        """Fetch analyst recommendations and targets using yfinance."""
        import yfinance as yf
        ticker = format_indian_ticker(ticker)
        try:
            t = yf.Ticker(ticker)
            rec = t.recommendations
            if rec is not None and not rec.empty:
                latest = rec.iloc[-1].to_dict() if len(rec) > 0 else {}
                return {
                    "recommendation": t.info.get("recommendationKey", "N/A"),
                    "target_mean": t.info.get("targetMeanPrice", "N/A"),
                    "target_high": t.info.get("targetHighPrice", "N/A"),
                    "target_low": t.info.get("targetLowPrice", "N/A"),
                    "breakdown": latest
                }
            return {"error": "No analyst consensus available."}
        except Exception as e:
            return {"error": f"Error fetching consensus: {str(e)}"}

    @staticmethod
    def get_insider_roster(ticker: str) -> Dict[str, Any]:
        """Fetch major holders and insider transactions proxy."""
        import yfinance as yf
        ticker = format_indian_ticker(ticker)
        try:
            t = yf.Ticker(ticker)
            holders = t.major_holders
            if holders is not None and not holders.empty:
                return holders.to_dict()
            return {"error": "No insider/holder data available."}
        except Exception as e:
            return {"error": f"Error fetching insiders: {str(e)}"}

    @staticmethod
    def get_options_volatility(ticker: str) -> Dict[str, Any]:
        """Fetch nearest options chain implied volatility."""
        import yfinance as yf
        ticker = format_indian_ticker(ticker)
        try:
            t = yf.Ticker(ticker)
            expiries = t.options
            if not expiries:
                return {"error": "No options chain available."}
                
            nearest = expiries[0]
            opt = t.option_chain(nearest)
            calls = opt.calls
            puts = opt.puts
            
            # Get median IV of near-the-money options
            call_iv = calls['impliedVolatility'].median() if not calls.empty else 0
            put_iv = puts['impliedVolatility'].median() if not puts.empty else 0
            
            return {
                "expiry": nearest,
                "call_implied_volatility_median": round(call_iv, 4),
                "put_implied_volatility_median": round(put_iv, 4)
            }
        except Exception as e:
            return {"error": f"Error fetching options: {str(e)}"}
