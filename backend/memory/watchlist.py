import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "watchlist.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS watchlist (
            ticker TEXT PRIMARY KEY,
            last_price REAL,
            last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_to_watchlist(ticker: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO watchlist (ticker, last_price) VALUES (?, 0.0)", (ticker,))
    conn.commit()
    conn.close()

def get_watchlist():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT ticker, last_price FROM watchlist")
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_last_price(ticker: str, price: float):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE watchlist SET last_price = ?, last_checked = CURRENT_TIMESTAMP WHERE ticker = ?", (price, ticker))
    conn.commit()
    conn.close()

# Initialize on import
init_db()
