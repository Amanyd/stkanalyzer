import os
import duckdb
import pandas as pd
import yfinance as yf
from typing import List, Dict, Any

db_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'cache.duckdb')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
conn = duckdb.connect(db_path)
conn.execute("""
CREATE TABLE IF NOT EXISTS fundamentals (
    ticker VARCHAR PRIMARY KEY, 
    roce DOUBLE, 
    pe DOUBLE, 
    debt_to_equity DOUBLE, 
    market_cap DOUBLE,
    revenue_growth DOUBLE,
    price_change_52w DOUBLE
)
""")

class ScreenerTool:
    @staticmethod
    def run_screen(criteria: str) -> str:
        """
        Runs a Multi-Factor model on cached stocks to generate Quality, Value, Momentum, and Risk scores.
        Returns a ranked list of stocks. 
        """
        try:
            # Fetch all cached fundamentals
            df = conn.execute("SELECT * FROM fundamentals").fetchdf()
            if df.empty:
                return "No fundamental data available for screening. Run ingestion first."
                
            # Impute missing values
            df = df.fillna(0)
            
            # 1. Quality Score (High ROCE, Low Debt)
            df['quality_score'] = (df['roce'] / df['roce'].max()) * 50 - (df['debt_to_equity'] / df['debt_to_equity'].replace(0, 1).max()) * 50
            
            # 2. Value Score (Low P/E)
            df['value_score'] = 100 - (df['pe'] / df['pe'].max() * 100)
            
            # 3. Momentum Score (52w price change)
            df['momentum_score'] = (df['price_change_52w'] / df['price_change_52w'].replace(0, 1).max()) * 100
            
            # 4. Risk Score (High Debt = High Risk)
            df['risk_score'] = (df['debt_to_equity'] / df['debt_to_equity'].replace(0, 1).max()) * 100
            
            # Overall AI Score
            df['ai_score'] = (df['quality_score'] * 0.4) + (df['value_score'] * 0.3) + (df['momentum_score'] * 0.3)
            
            # Sort by AI Score descending
            ranked_df = df.sort_values(by='ai_score', ascending=False)
            
            # Select top 10
            top_stocks = ranked_df[['ticker', 'ai_score', 'quality_score', 'value_score', 'momentum_score', 'risk_score']].head(10)
            return top_stocks.to_json(orient="records")
            
        except Exception as e:
            return f"Screener Error: {str(e)}"
