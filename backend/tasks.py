from celery_app import celery_app
from memory.chroma_store import vector_store
import time
import logging

logger = logging.getLogger(__name__)

@celery_app.task(name="tasks.crawl_historical_filings")
def crawl_historical_filings(ticker: str):
    """
    Background task to crawl and index 10 years of historical filings 
    for a given ticker symbol into ChromaDB.
    """
    logger.info(f"Starting historical data crawl for {ticker}...")
    
    # In a real implementation, this would use BeautifulSoup, Scrapy, 
    # or the NSE/BSE API to download PDFs, OCR them, and index them.
    # For now, we simulate the long-running data engineering process.
    
    time.sleep(5)  # Simulate network request
    
    # Dummy mock data to simulate an ingested 10-year annual report
    documents = [
        f"Annual Report 2023: {ticker} reported strong revenue growth of 15%.",
        f"Annual Report 2022: {ticker} faced supply chain issues but maintained margins.",
        f"Annual Report 2021: {ticker} launched new digital initiatives during the pandemic."
    ]
    ids = [f"{ticker}_ar_2023", f"{ticker}_ar_2022", f"{ticker}_ar_2021"]
    metadatas = [
        {"ticker": ticker, "year": 2023, "type": "annual_report"},
        {"ticker": ticker, "year": 2022, "type": "annual_report"},
        {"ticker": ticker, "year": 2021, "type": "annual_report"}
    ]
    
    # Store into ChromaDB
    collection = vector_store.get_filings_collection()
    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    
    from langchain_google_genai import ChatGoogleGenerativeAI
    from pydantic import BaseModel, Field
    
    # 2. Entity Extraction for True Knowledge Graph (Phase 2)
    logger.info(f"Extracting Knowledge Graph relationships for {ticker}...")
    
    class GraphRelationship(BaseModel):
        owns: list[str] = Field(description="List of companies or subsidiaries owned by this entity", default_factory=list)
        partner: list[str] = Field(description="List of companies this entity partners with", default_factory=list)
        supplier: list[str] = Field(description="List of key suppliers", default_factory=list)
        affected_by: list[str] = Field(description="List of macro factors affecting this stock (e.g. Oil prices, Interest Rates)", default_factory=list)
        
    llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", temperature=0)
    structured_llm = llm.with_structured_output(GraphRelationship)
    
    # In a real app, this prompt is based on the massive scraped text.
    extraction_prompt = f"Based on recent data, extract the entities that {ticker} owns, partners with, is a supplier to, or is affected by (macro factors)."
    try:
        graph_data = structured_llm.invoke(extraction_prompt)
        
        # Store graph relationships as a document in ChromaDB
        graph_doc = f"Knowledge Graph for {ticker}:\n"
        if graph_data.owns: graph_doc += f"- owns -> {', '.join(graph_data.owns)}\n"
        if graph_data.partner: graph_doc += f"- partner -> {', '.join(graph_data.partner)}\n"
        if graph_data.supplier: graph_doc += f"- supplier -> {', '.join(graph_data.supplier)}\n"
        if graph_data.affected_by: graph_doc += f"- affected by -> {', '.join(graph_data.affected_by)}\n"
        
        reports_col = vector_store.get_reports_collection()
        reports_col.add(
            documents=[graph_doc],
            metadatas=[{"ticker": ticker, "type": "knowledge_graph"}],
            ids=[f"{ticker}_kg_latest"]
        )
        logger.info(f"Successfully mapped graph relationships for {ticker}.")
    except Exception as e:
        logger.error(f"Failed to extract graph for {ticker}: {e}")
    
    return f"Indexed documents and graph for {ticker}"
@celery_app.task(name="tasks.nightly_database_update")
def nightly_database_update():
    """
    Scheduled task that runs every night to update all Nifty50 stocks.
    """
    nifty_50 = ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS", "SBI.NS", "BHARTIARTL.NS", "ITC.NS", "LT.NS", "BAJFINANCE.NS"]
    logger.info(f"Starting nightly database update for {len(nifty_50)} stocks...")
    
    # 1. Update RAG Filings
    for ticker in nifty_50:
        crawl_historical_filings.delay(ticker)
        
    # 2. Update DuckDB Fundamentals for Screener
    update_duckdb_fundamentals.delay(nifty_50)
    
@celery_app.task(name="tasks.update_duckdb_fundamentals")
def update_duckdb_fundamentals(tickers: list):
    """Fetches key fundamentals and populates DuckDB for the screener."""
    import duckdb
    import os
    import yfinance as yf
    
    db_path = os.path.join(os.path.dirname(__file__), 'data', 'cache.duckdb')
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
    
    for t in tickers:
        try:
            info = yf.Ticker(t).info
            roce = info.get('returnOnEquity', 0)
            pe = info.get('trailingPE', 0)
            debt_to_equity = info.get('debtToEquity', 0)
            market_cap = info.get('marketCap', 0)
            revenue_growth = info.get('revenueGrowth', 0)
            price_change = info.get('52WeekChange', 0)
            
            # Upsert into DuckDB using DELETE then INSERT to avoid constraint errors
            conn.execute("DELETE FROM fundamentals WHERE ticker = ?", (t,))
            conn.execute("""
                INSERT INTO fundamentals VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (t, roce, pe, debt_to_equity, market_cap, revenue_growth, price_change))
            logger.info(f"Updated DuckDB fundamentals for {t}")
        except Exception as e:
            logger.error(f"Failed to update DuckDB for {t}: {e}")
        
@celery_app.task(name="tasks.monitor_watchlist")
def monitor_watchlist():
    """
    Periodic task to monitor the user's watchlist for significant changes.
    """
    from memory.watchlist import get_watchlist, update_last_price
    import yfinance as yf
    
    watchlist = get_watchlist()
    logger.info(f"Running Watch Mode monitor for {len(watchlist)} stocks...")
    
    for ticker, last_price in watchlist:
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1d")
            if hist.empty:
                continue
                
            current_price = hist['Close'].iloc[-1]
            
            # If price drops by more than 5%, trigger AI re-analysis!
            if last_price > 0 and current_price < (last_price * 0.95):
                logger.warning(f"[WATCH MODE] Alert! {ticker} dropped >5%. Triggering AI re-evaluation.")
                # Here we would normally dispatch an email/SMS or push notification
                # and trigger a full `agent.py` run to recalculate the Bull/Bear thesis.
            
            update_last_price(ticker, current_price)
            logger.info(f"[WATCH MODE] {ticker} checked. Current price: {current_price}")
            
        except Exception as e:
            logger.error(f"[WATCH MODE] Failed to check {ticker}: {e}")
            
    return "Watchlist checked."
