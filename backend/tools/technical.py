import pandas as pd
from ta.trend import SMAIndicator, MACD
from ta.momentum import RSIIndicator

class TechnicalAnalysisTool:
    @staticmethod
    def calculate_indicators(price_data_json: str) -> str:
        """
        Takes JSON string of OHLCV data and calculates basic technical indicators using the 'ta' library:
        - SMA (50, 200)
        - RSI (14)
        - MACD
        Returns JSON string of the latest data points with indicators.
        """
        try:
            df = pd.read_json(price_data_json)
            if df.empty or len(df) < 200:
                return "Not enough price history for technical analysis (need 200+ periods)."
            
            # Handle OpenBB lowercase 'close' vs Yahoo 'Close'
            close_col = 'close' if 'close' in df.columns else 'Close'
            
            # Simple Moving Averages
            df['SMA_50'] = SMAIndicator(close=df[close_col], window=50).sma_indicator()
            df['SMA_200'] = SMAIndicator(close=df[close_col], window=200).sma_indicator()
            
            # RSI
            df['RSI_14'] = RSIIndicator(close=df[close_col], window=14).rsi()
            
            # MACD
            macd = MACD(close=df[close_col])
            df['MACD'] = macd.macd()
            df['MACD_Signal'] = macd.macd_signal()
            
            # Drop rows with NaN (from rolling windows) and return the last 10 days to save context
            df_latest = df.dropna().tail(10)
            
            # Convert Date back to string if needed
            date_col = 'date' if 'date' in df_latest.columns else 'Date'
            if date_col in df_latest.columns and pd.api.types.is_datetime64_any_dtype(df_latest[date_col]):
                df_latest[date_col] = df_latest[date_col].dt.strftime('%Y-%m-%d')
                
            return df_latest.to_json(orient="records")
        except Exception as e:
            return f"Error calculating technical indicators: {str(e)}"
