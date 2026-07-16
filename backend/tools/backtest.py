import vectorbt as vbt
import yfinance as yf
import pandas as pd
import numpy as np

class BacktestTool:
    """
    Runs historical backtests using vectorbt to validate technical signals mathematically.
    """
    
    @staticmethod
    def run_backtests(ticker: str, period="2y") -> dict:
        """
        Runs both SMA Crossover and RSI Mean-Reversion backtests to provide a robust technical verdict.
        """
        try:
            clean_ticker = ticker
            data = yf.download(clean_ticker, period=period, progress=False)
            if data.empty:
                return {"error": f"No price data found for {ticker} to backtest."}
                
            close_prices = data['Close']
            if isinstance(close_prices, pd.DataFrame):
                close_prices = close_prices.squeeze()
                
            if len(close_prices) < 200:
                 return {"error": f"Not enough data points ({len(close_prices)}) for a robust backtest."}

            results = {}

            # --- 1. SMA 50/200 Crossover ---
            fast_ma = vbt.MA.run(close_prices, 50)
            slow_ma = vbt.MA.run(close_prices, 200)
            sma_entries = fast_ma.ma_crossed_above(slow_ma)
            sma_exits = fast_ma.ma_crossed_below(slow_ma)
            sma_pf = vbt.Portfolio.from_signals(close_prices, sma_entries, sma_exits, init_cash=10000, fees=0.001, freq='d')
            sma_stats = sma_pf.stats()
            
            results["SMA_Crossover"] = {
                "total_return_pct": round(sma_stats.get('Total Return [%]', 0.0), 2),
                "win_rate_pct": round(sma_stats.get('Win Rate [%]', 0.0), 2),
                "max_drawdown_pct": round(sma_stats.get('Max Drawdown [%]', 0.0), 2)
            }

            # --- 2. RSI Mean Reversion (Buy < 30, Sell > 70) ---
            rsi = vbt.RSI.run(close_prices, window=14)
            rsi_entries = rsi.rsi_crossed_below(30)
            rsi_exits = rsi.rsi_crossed_above(70)
            rsi_pf = vbt.Portfolio.from_signals(close_prices, rsi_entries, rsi_exits, init_cash=10000, fees=0.001, freq='d')
            rsi_stats = rsi_pf.stats()
            
            results["RSI_Mean_Reversion"] = {
                "total_return_pct": round(rsi_stats.get('Total Return [%]', 0.0), 2),
                "win_rate_pct": round(rsi_stats.get('Win Rate [%]', 0.0), 2),
                "max_drawdown_pct": round(rsi_stats.get('Max Drawdown [%]', 0.0), 2)
            }
            
            # --- Synthesis ---
            avg_win_rate = (results["SMA_Crossover"]["win_rate_pct"] + results["RSI_Mean_Reversion"]["win_rate_pct"]) / 2
            results["summary"] = f"Over {period}, SMA Crossover returned {results['SMA_Crossover']['total_return_pct']}%, while RSI Mean-Reversion returned {results['RSI_Mean_Reversion']['total_return_pct']}%. Average strategy win rate is {round(avg_win_rate, 2)}%."
            
            return results
            
        except Exception as e:
            return {"error": f"Backtest failed: {str(e)}"}
