import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

DB_HOST = "localhost"
DB_PORT = "5432"
DB_USER = "ultimatedb_user"
import os
DB_PASS = os.getenv("DB_PASS", "mysecretpassword") # fallback for local dev if missing, but should be passed via env
DB_NAME = "ultimatedb"

def init_db():
    print("Connecting to database...")
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASS,
            database=DB_NAME
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        # 1. Enable pgvector extension
        print("Enabling pgvector extension...")
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

        # 2. Create tables
        print("Creating tables...")

        # Table for caching stock prices/fundamentals to avoid API rate limits
        cur.execute("""
            CREATE TABLE IF NOT EXISTS market_data_cache (
                id SERIAL PRIMARY KEY,
                ticker VARCHAR(50) NOT NULL,
                data_type VARCHAR(50) NOT NULL, -- e.g., 'price', 'income_statement', 'dcf'
                data JSONB NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (ticker, data_type)
            );
        """)

        # Note: We use ChromaDB (backend/memory/chroma_store.py) for the actual RAG vector store.
        # This postgres database is used only for strictly structured financial data caches.

        print("Database initialization complete.")
        cur.close()
        conn.close()

    except Exception as e:
        print(f"Error initializing database: {e}")

if __name__ == "__main__":
    init_db()
