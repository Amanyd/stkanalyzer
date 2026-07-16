import json
import os

MEMORY_FILE = "portfolio_memory.json"

class PortfolioMemory:
    @staticmethod
    def get_holdings(user_id: str = "default") -> list:
        """
        Retrieve user's current holdings to contextualize advice.
        """
        if not os.path.exists(MEMORY_FILE):
            return []
        with open(MEMORY_FILE, "r") as f:
            data = json.load(f)
        return data.get(user_id, [])

    @staticmethod
    def add_holding(ticker: str, user_id: str = "default"):
        """
        Add a ticker to the user's portfolio memory.
        """
        if os.path.exists(MEMORY_FILE):
            with open(MEMORY_FILE, "r") as f:
                data = json.load(f)
        else:
            data = {}
            
        if user_id not in data:
            data[user_id] = []
            
        if ticker not in data[user_id]:
            data[user_id].append(ticker)
            
        with open(MEMORY_FILE, "w") as f:
            json.dump(data, f)
        
        return f"Added {ticker} to memory."
