from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
import os
import json
import asyncio
import requests
import pandas as pd
import yfinance as yf

from agent import app as agent_workflow

app = FastAPI(
    title="Ultimate AI Financial Analyst API",
    description="Backend for the AI financial research platform.",
    version="1.0.0",
)

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class HealthResponse(BaseModel):
    status: str
    message: str

class ChatRequest(BaseModel):
    message: str

@app.get("/api/health", response_model=HealthResponse)
def health_check():
    return {"status": "ok", "message": "Backend is running"}

@app.post("/api/chat")
async def chat_with_agent(request: ChatRequest):
    if not os.environ.get("GOOGLE_API_KEY") and not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        raise HTTPException(status_code=500, detail="LLM API Key not set in environment.")

    async def event_stream():
        initial_state = {"messages": [HumanMessage(content=request.message)]}
        in_write_node = False

        try:
            # We use astream_events to get granular updates on what the agent is doing
            async for event in agent_workflow.astream_events(initial_state, version="v1"):
                kind = event["event"]
                name = event.get("name", "")
                
                # Report node transitions
                if kind == "on_chain_start":
                    if name == "classify":
                        print("🤖 [Agent] Analyzing intent and extracting parameters...")
                        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Analyzing intent and extracting parameters...'})}\n\n"
                    elif name == "plan":
                        print("🧠 [Planner] Deterministically planning required tools...")
                        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Deterministically planning required tools...'})}\n\n"
                    elif name == "execute":
                        print("⚡ [Executor] Executing research tools in parallel...")
                        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Gathering quantitative and qualitative evidence...'})}\n\n"
                    elif name == "bull_analyst":
                        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Bull Analyst is formulating thesis...'})}\n\n"
                    elif name == "bear_analyst":
                        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Bear Analyst is constructing rebuttal...'})}\n\n"
                    elif name == "risk_manager":
                        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Risk Manager is calculating confidence score...'})}\n\n"
                    elif name == "write":
                        print("📝 [Writer] Synthesizing evidence and writing institutional report...")
                        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Synthesizing final institutional report...'})}\n\n"
                        in_write_node = True
                    elif name in [
                        "get_company_info", "get_financial_statements", "get_stock_price_history", 
                        "calculate_indicators", "get_advanced_technicals", "get_quant_metrics", 
                        "analyze_news_sentiment", "search_sebi_filings", "run_backtest", 
                        "get_fii_dii_flow", "get_analyst_consensus", "get_options_volatility", 
                        "get_insider_roster", "compare_stocks", "screen_stocks"
                    ]:
                        pretty_name = name.replace("_", " ").title()
                        yield f"data: {json.dumps({'type': 'thinking', 'content': f'Tool Executing: {pretty_name}...'})}\n\n"
                        
                elif kind == "on_chain_end":
                    if name == "write":
                        in_write_node = False
                    elif name == "classify":
                        output = event["data"].get("output", {})
                        if isinstance(output, dict) and output.get("ticker"):
                            print(f"🎯 [Ticker Extracted] {output['ticker']}")
                            yield f"data: {json.dumps({'type': 'ticker', 'content': output['ticker']})}\n\n"
                            
                # Stream the final response chunks ONLY when in write node
                elif kind == "on_chat_model_stream":
                    if in_write_node:
                        chunk = event["data"]["chunk"].content
                        if isinstance(chunk, list):
                            chunk_str = "".join([c.get("text", "") for c in chunk if isinstance(c, dict)])
                            if chunk_str:
                                print(chunk_str, end="", flush=True)
                                yield f"data: {json.dumps({'type': 'message', 'content': chunk_str})}\n\n"
                        elif chunk:
                            print(chunk, end="", flush=True)
                            yield f"data: {json.dumps({'type': 'message', 'content': chunk})}\n\n"
            
            # Send completion signal
            print("\n✅ [Finished] Stream complete.")
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            print(f"\n❌ [Error] {str(e)}")
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.get("/api/search")
def search_ticker(q: str):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.get(f'https://query2.finance.yahoo.com/v1/finance/search?q={q}&quotesCount=5&newsCount=0', headers=headers)
        res.raise_for_status()
        data = res.json()
        results = []
        for quote in data.get('quotes', []):
            if quote.get('exchange') in ['NSE', 'BSE']:
                results.append({
                    "symbol": quote.get("symbol"),
                    "name": quote.get("longname") or quote.get("shortname", quote.get("symbol"))
                })
        # If no Indian matches, just fallback to whatever came up
        if not results:
             for quote in data.get('quotes', []):
                 if "symbol" in quote:
                     results.append({
                         "symbol": quote.get("symbol"),
                         "name": quote.get("longname") or quote.get("shortname", quote.get("symbol"))
                     })
        return {"results": results}
    except Exception as e:
        return {"error": str(e), "results": []}

@app.get("/api/quote")
def get_quote(ticker: str):
    try:
        t = yf.Ticker(ticker)
        info = t.info
        
        # Calculate daily change if possible
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        prev_close = info.get("previousClose")
        change_percent = 0
        change_abs = 0
        if current_price and prev_close:
            change_abs = current_price - prev_close
            change_percent = (change_abs / prev_close) * 100

        return {
            "currentPrice": current_price,
            "changePercent": change_percent,
            "changeAbs": change_abs,
            "marketCap": info.get("marketCap", "N/A"),
            "peRatio": info.get("trailingPE", "N/A"),
            "roe": info.get("returnOnEquity", "N/A"),
            "fiftyTwoWeekHigh": info.get("fiftyTwoWeekHigh", "N/A"),
            "fiftyTwoWeekLow": info.get("fiftyTwoWeekLow", "N/A"),
            "dayLow": info.get("dayLow", "N/A"),
            "dayHigh": info.get("dayHigh", "N/A"),
            "previousClose": prev_close,
            "open": info.get("open", "N/A"),
            "volume": info.get("volume", "N/A"),
            "dividendYield": info.get("dividendYield", "N/A"),
            "eps": info.get("trailingEps", "N/A"),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "fullTimeEmployees": info.get("fullTimeEmployees", "N/A"),
            "longBusinessSummary": info.get("longBusinessSummary", "N/A"),
            "ceo": info.get("companyOfficers", [{"name": "N/A"}])[0].get("name", "N/A") if info.get("companyOfficers") else "N/A",
            "country": info.get("country", "N/A"),
            "exchange": info.get("exchange", "N/A"),
            "ipoDate": "N/A" # Yahoo doesn't reliably give IPO date in .info
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/peers")
def get_peers(ticker: str):
    try:
        from tools.compare import CompareTool
        from tools.market_data import format_indian_ticker
        ticker = format_indian_ticker(ticker)
        peers = CompareTool.get_peers(ticker)
        
        # We only want the *other* peers, not the ticker itself unless it's alone
        other_peers = [p for p in peers if p != ticker]
        if not other_peers:
            other_peers = peers # fallback
            
        results = []
        for p in other_peers:
            info = yf.Ticker(p).info
            cp = info.get("currentPrice") or info.get("regularMarketPrice")
            prev = info.get("previousClose")
            pct = ((cp - prev) / prev * 100) if cp and prev else 0
            results.append({
                "symbol": p,
                "name": info.get("shortName") or info.get("longName", p),
                "price": cp,
                "changePercent": pct
            })
        return {"peers": results}
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/news")
def get_news(ticker: str):
    try:
        from tools.news import NewsTool
        from tools.market_data import format_indian_ticker
        ticker = format_indian_ticker(ticker)
        company_name = yf.Ticker(ticker).info.get("shortName", ticker)
        # Fetch news
        news_items = NewsTool.get_news(company_name, limit=5)
        # NewsTool returns BaseModel NewsItem, let's dump to dict
        return {"news": [item.model_dump() for item in news_items]}
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/analyst")
def get_analyst(ticker: str):
    try:
        from tools.market_data import MarketDataTool
        return MarketDataTool.get_analyst_consensus(ticker)
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/chart")
def get_chart(ticker: str, period: str = "1y"):
    try:
        t = yf.Ticker(ticker)
        interval = "1d"
        if period in ["1d", "5d"]:
            interval = "5m"
        elif period == "1mo":
            interval = "1d"
            
        hist = t.history(period=period, interval=interval)
        data = []
        for index, row in hist.iterrows():
            if pd.isna(row["Close"]): continue
            data.append({
                "time": int(index.timestamp()),
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
                "volume": float(row["Volume"])
            })
        return {"data": data}
    except Exception as e:
        return {"error": str(e)}

