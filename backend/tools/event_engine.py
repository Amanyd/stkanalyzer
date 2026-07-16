import json
import yfinance as yf
import pandas as pd
from typing import Dict, Any

class EventEngineTool:
    @staticmethod
    def get_corporate_actions(ticker: str) -> str:
        """
        Track real dividends, splits, and earnings events using Yahoo Finance.
        """
        if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
            ticker = f"{ticker}.NS"
            
        try:
            stock = yf.Ticker(ticker)
            actions = stock.actions
            events = []
            
            # Get historical dividends and splits (last 5)
            if not actions.empty:
                actions = actions.tail(5).reset_index()
                for _, row in actions.iterrows():
                    date = row['Date'].strftime('%Y-%m-%d')
                    if row['Dividends'] > 0:
                        events.append({"date": date, "type": "Dividend", "details": f"Rs {row['Dividends']} per share"})
                    if row['Stock Splits'] > 0:
                        events.append({"date": date, "type": "Stock Split", "details": f"Ratio {row['Stock Splits']}"})
                        
            # Get upcoming earnings calendar
            calendar = stock.calendar
            if isinstance(calendar, dict) and 'Earnings Date' in calendar:
                dates = calendar['Earnings Date']
                for d in dates:
                    events.append({"date": d.strftime('%Y-%m-%d'), "type": "Earnings", "details": "Expected Earnings Report"})
                    
            if not events:
                return json.dumps({"ticker": ticker, "events": [], "message": "No recent corporate actions found."})
                
            # Sort by date descending
            events = sorted(events, key=lambda x: x['date'], reverse=True)
            return json.dumps({"ticker": ticker, "events": events})
            
        except Exception as e:
            return json.dumps({"error": f"Failed to fetch corporate actions for {ticker}: {str(e)}"})
