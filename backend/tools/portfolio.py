import pandas as pd
from pypfopt.efficient_frontier import EfficientFrontier
from pypfopt import risk_models
from pypfopt import expected_returns
from typing import List, Dict, Any
import yfinance as yf

class PortfolioTool:
    @staticmethod
    def optimize_portfolio(tickers: List[str], period: str = "5y") -> Dict[str, Any]:
        """
        Calculates the optimal portfolio weights for maximum Sharpe ratio using PyPortfolioOpt.
        """
        try:
            # Ensure Indian ticker formatting
            formatted_tickers = []
            for t in tickers:
                t = t.upper()
                if not t.endswith(".NS") and not t.endswith(".BO"):
                    formatted_tickers.append(f"{t}.NS")
                else:
                    formatted_tickers.append(t)
                    
            if len(formatted_tickers) < 2:
                return {"error": "Need at least 2 tickers for portfolio optimization."}

            # Download historical prices
            df = yf.download(formatted_tickers, period=period)['Close']
            
            # Handle potential multi-index issues from yfinance or missing data
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.droplevel(0)
                
            df = df.dropna()

            if df.empty:
                return {"error": "Could not fetch enough historical data for these tickers."}

            # Calculate expected returns and sample covariance
            mu = expected_returns.mean_historical_return(df)
            S = risk_models.sample_cov(df)

            # Optimize for maximal Sharpe ratio
            ef = EfficientFrontier(mu, S)
            raw_weights = ef.max_sharpe()
            cleaned_weights = ef.clean_weights()

            # Get performance metrics
            expected_annual_return, annual_volatility, sharpe_ratio = ef.portfolio_performance()

            return {
                "optimized_weights": dict(cleaned_weights),
                "expected_annual_return": f"{expected_annual_return*100:.2f}%",
                "annual_volatility": f"{annual_volatility*100:.2f}%",
                "sharpe_ratio": f"{sharpe_ratio:.2f}"
            }
        except Exception as e:
            return {"error": f"Portfolio optimization failed: {str(e)}"}
