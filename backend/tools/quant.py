import numpy as np
import pandas as pd
from openbb import obb
import quantstats as qs
from typing import Dict, Any

class QuantTool:
    @staticmethod
    def _get_returns(ticker: str) -> pd.Series:
        ticker = ticker.upper()
        if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
            ticker += ".NS"
        try:
            res = obb.equity.price.historical(symbol=ticker, provider='yfinance')
            df = res.to_df()
            if df.empty:
                return pd.Series(dtype=float)
            
            close_col = 'close' if 'close' in df.columns else 'Close'
            prices = df[close_col]
            return prices.pct_change().dropna()
        except Exception:
            return pd.Series(dtype=float)

    @staticmethod
    def get_quant_metrics(ticker: str) -> Dict[str, Any]:
        """
        Uses QuantStats to compute institutional grade risk metrics (Sharpe, Sortino, Max Drawdown, VaR).
        """
        returns = QuantTool._get_returns(ticker)
        if returns.empty:
            return {"error": "Insufficient data"}
            
        try:
            return {
                "sharpe_ratio": round(qs.stats.sharpe(returns), 2),
                "sortino_ratio": round(qs.stats.sortino(returns), 2),
                "max_drawdown": f"{round(qs.stats.max_drawdown(returns) * 100, 2)}%",
                "volatility": f"{round(qs.stats.volatility(returns) * 100, 2)}%",
                "cagr": f"{round(qs.stats.cagr(returns) * 100, 2)}%",
                "value_at_risk_95": f"{round(qs.stats.value_at_risk(returns) * 100, 2)}%"
            }
        except Exception as e:
            return {"error": f"QuantStats failed: {str(e)}"}

    @staticmethod
    def get_advanced_technicals(ticker: str) -> Dict[str, Any]:
        """
        Calculates advanced technicals: Bollinger Bands, MACD, Fibonacci Retracements, and Candlestick Patterns.
        """
        ticker = ticker.upper()
        if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
            ticker += ".NS"
        try:
            res = obb.equity.price.historical(symbol=ticker, provider='yfinance')
            df = res.to_df()
            if df.empty or len(df) < 50:
                return {"error": "Insufficient price data for technicals."}

            close = df['close' if 'close' in df.columns else 'Close']
            open_p = df['open' if 'open' in df.columns else 'Open']
            high = df['high' if 'high' in df.columns else 'High']
            low = df['low' if 'low' in df.columns else 'Low']

            # 1. Bollinger Bands (20-day)
            sma_20 = close.rolling(window=20).mean()
            std_20 = close.rolling(window=20).std()
            upper_band = sma_20 + (std_20 * 2)
            lower_band = sma_20 - (std_20 * 2)

            # 2. MACD (12, 26, 9)
            ema_12 = close.ewm(span=12, adjust=False).mean()
            ema_26 = close.ewm(span=26, adjust=False).mean()
            macd_line = ema_12 - ema_26
            signal_line = macd_line.ewm(span=9, adjust=False).mean()

            # 3. Fibonacci Retracement Levels (1-year high/low)
            recent_year = df.tail(252)
            max_price = recent_year['high' if 'high' in df.columns else 'High'].max()
            min_price = recent_year['low' if 'low' in df.columns else 'Low'].min()
            diff = max_price - min_price
            fib_levels = {
                "0.0% (High)": round(max_price, 2),
                "23.6%": round(max_price - 0.236 * diff, 2),
                "38.2%": round(max_price - 0.382 * diff, 2),
                "50.0%": round(max_price - 0.5 * diff, 2),
                "61.8%": round(max_price - 0.618 * diff, 2),
                "100.0% (Low)": round(min_price, 2)
            }

            # 4. Candlestick Pattern Recognition (Last 5 days)
            recent = df.tail(5)
            patterns_found = []
            for idx, row in recent.iterrows():
                o, c, h, l = row.get('open', row.get('Open')), row.get('close', row.get('Close')), row.get('high', row.get('High')), row.get('low', row.get('Low'))
                body = abs(c - o)
                upper_shadow = h - max(o, c)
                lower_shadow = min(o, c) - l
                
                # Doji
                if body <= (h - l) * 0.1:
                    patterns_found.append("Doji")
                # Hammer
                if lower_shadow > 2 * body and upper_shadow < 0.2 * body:
                    patterns_found.append("Hammer")
                # Shooting Star
                if upper_shadow > 2 * body and lower_shadow < 0.2 * body:
                    patterns_found.append("Shooting Star")

            # Check for Engulfing in last 2 days
            if len(recent) >= 2:
                prev, curr = recent.iloc[-2], recent.iloc[-1]
                prev_o, prev_c = prev.get('open', prev.get('Open')), prev.get('close', prev.get('Close'))
                curr_o, curr_c = curr.get('open', curr.get('Open')), curr.get('close', curr.get('Close'))
                if prev_c < prev_o and curr_c > curr_o and curr_o < prev_c and curr_c > prev_o:
                    patterns_found.append("Bullish Engulfing")
                elif prev_c > prev_o and curr_c < curr_o and curr_o > prev_c and curr_c < prev_o:
                    patterns_found.append("Bearish Engulfing")

            return {
                "current_price": round(close.iloc[-1], 2),
                "bollinger_upper": round(upper_band.iloc[-1], 2),
                "bollinger_lower": round(lower_band.iloc[-1], 2),
                "macd_line": round(macd_line.iloc[-1], 2),
                "macd_signal": round(signal_line.iloc[-1], 2),
                "fibonacci_levels": fib_levels,
                "recent_candlestick_patterns": list(set(patterns_found)) if patterns_found else ["None"]
            }
        except Exception as e:
            return {"error": f"Failed to compute advanced technicals: {str(e)}"}
