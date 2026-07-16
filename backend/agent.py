import json
import operator
from typing import Annotated, TypedDict, List, Sequence, Literal
import os
import asyncio
from dotenv import load_dotenv

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END, START, add_messages
from langchain_core.runnables import RunnableConfig

# Load environment variables
load_dotenv()

# Import tools
from tools.market_data import MarketDataTool
from tools.technical import TechnicalAnalysisTool
from tools.news import NewsTool
from tools.portfolio import PortfolioTool
from tools.document_intelligence import DocumentIntelligenceTool
from tools.quant import QuantTool
from tools.macro import MacroTool
from tools.sentiment import SentimentTool
from tools.screener import ScreenerTool
from tools.compare import CompareTool
from tools.knowledge_graph import KnowledgeGraphTool
from tools.event_engine import EventEngineTool
from memory import PortfolioMemory

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0)

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    intent: str
    ticker: str
    plan: list[str]
    evidence: list[str]
    bull_thesis: str
    bear_thesis: str
    debate_round: int
    debate_history: list[str]
    verdict: dict

class IntentSchema(BaseModel):
    intent: Literal["stock_analysis", "screener", "comparison", "general"] = Field(description="The intent of the user's query.")
    ticker: str = Field(description="The main ticker symbol if applicable (e.g. RELIANCE.NS), else empty string.", default="")

import requests

def intent_classifier(state: AgentState):
    """Classifies the user query and extracts exact ticker."""
    last_user_message = next((m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)), None)
    if not last_user_message:
        return {"intent": "general", "ticker": ""}
        
    # If this is a follow-up question (i.e., we already have a history), route directly to conversational response
    if len(state["messages"]) > 2:
        return {"intent": "follow_up", "ticker": state.get("ticker", "")}
        
    prompt = f"""Classify the following user query: '{last_user_message.content}'. 
    Extract the main company name or ticker if they are asking about a specific stock.
    Return the raw company name exactly as they typed it."""
    
    # Use LLM structured output to get intent and raw name
    structured_llm = llm.with_structured_output(IntentSchema)
    res = structured_llm.invoke(prompt)
    
    final_ticker = res.ticker
    
    # If a ticker/name was found, strictly resolve it via Yahoo Search
    if final_ticker and res.intent in ["stock_analysis", "comparison"]:
        try:
            headers = {'User-Agent': 'Mozilla/5.0'}
            search_res = requests.get(f'https://query2.finance.yahoo.com/v1/finance/search?q={final_ticker}&quotesCount=3&newsCount=0', headers=headers)
            if search_res.status_code == 200:
                data = search_res.json()
                for quote in data.get('quotes', []):
                    if quote.get('exchange') in ['NSE', 'BSE'] and "symbol" in quote:
                        final_ticker = quote["symbol"]
                        break
        except Exception as e:
            print(f"Ticker resolution error: {e}")
            
    return {"intent": res.intent, "ticker": final_ticker}

def research_planner(state: AgentState):
    """Deterministically plans the tools to run based on intent."""
    intent = state.get("intent", "general")
    
    if intent == "stock_analysis":
        plan = [
            "get_company_info",
            "get_financial_statements",
            "get_stock_price_history",
            "get_advanced_technicals",
            "get_quant_metrics",
            "analyze_news_sentiment",
            "search_sebi_filings",
            "run_backtest",
            "get_fii_dii_flow",
            "get_analyst_consensus",
            "get_options_volatility",
            "get_insider_roster",
            "compare_stocks"
        ]
    elif intent == "screener":
        plan = ["screen_stocks"]
    elif intent == "comparison":
        plan = ["compare_stocks"]
    else:
        plan = []
        
    return {"plan": plan}

def tool_execution_wrapper(tool_name: str, ticker: str):
    """Helper to execute the mapped Python function directly based on string name."""
    try:
        if tool_name == "get_company_info":
            from schemas import CompanyMetadata
            data = MarketDataTool.get_company_info(ticker)
            return {"type": "metadata", "data": CompanyMetadata(**data).model_dump() if "error" not in data else data}
        elif tool_name == "get_financial_statements":
            from schemas import FinancialStatements
            data = MarketDataTool.get_financial_statements(ticker)
            return {"type": "financials", "data": FinancialStatements(**data).model_dump() if "error" not in data else data}
        elif tool_name == "get_stock_price_history":
            # Just pass the JSON string for now, but tag it
            return {"type": "price", "data": MarketDataTool.get_stock_price_history(ticker)}
        elif tool_name == "calculate_indicators":
            from schemas import TechnicalIndicators
            price_json = MarketDataTool.get_stock_price_history(ticker, period="2y")
            data = TechnicalAnalysisTool.calculate_indicators(price_json)
            if isinstance(data, str) and "Error" in data:
                return {"type": "technicals", "data": data}
            # The tool currently returns a JSON string, let's parse it
            if isinstance(data, str):
                data = json.loads(data)
            return {"type": "technicals", "data": TechnicalIndicators(**data).model_dump()}
        elif tool_name == "get_advanced_technicals":
            from tools.quant import QuantTool
            data = QuantTool.get_advanced_technicals(ticker)
            return {"type": "technicals", "data": data}
        elif tool_name == "get_quant_metrics":
            from schemas import QuantMetrics
            data = QuantTool.get_quant_metrics(ticker)
            return {"type": "quant", "data": QuantMetrics(**data).model_dump() if "error" not in data else data}
        elif tool_name == "analyze_news_sentiment":
            from schemas import NewsItem
            news = NewsTool.get_latest_news(ticker, limit=3)
            texts_to_analyze = [n.get("content", n.get("summary", "")) for n in news]
            texts_to_analyze = [t if t.strip() else n.get("title", "") for t, n in zip(texts_to_analyze, news)]
            sentiment_list = SentimentTool.analyze_sentiment(texts_to_analyze)
            
            pydantic_news = []
            for n, s in zip(news, sentiment_list):
                if "error" not in s:
                    n["sentiment"] = s
                try:
                    pydantic_news.append(NewsItem(**n).model_dump())
                except:
                    pass
            return {"type": "news", "data": pydantic_news}
        elif tool_name == "search_sebi_filings":
            try:
                from crawler import FilingCrawler
                FilingCrawler.crawl_latest_news(ticker)
            except Exception:
                pass
            return {"type": "filings", "data": DocumentIntelligenceTool.search_filings(ticker, ticker)}
        elif tool_name == "screen_stocks":
            return {"type": "screener", "data": ScreenerTool.run_screen(ticker)}
        elif tool_name == "compare_stocks":
            return {"type": "compare", "data": CompareTool.compare_companies([ticker])}
        elif tool_name == "run_backtest":
            from tools.backtest import BacktestTool
            return {"type": "backtest", "data": BacktestTool.run_backtests(ticker)}
        elif tool_name == "get_fii_dii_flow":
            from tools.institutional import InstitutionalTool
            return {"type": "institutional_flow", "data": InstitutionalTool.get_fii_dii_flow()}
        elif tool_name == "get_analyst_consensus":
            return {"type": "analyst_estimates", "data": MarketDataTool.get_analyst_consensus(ticker)}
        elif tool_name == "get_options_volatility":
            return {"type": "options_data", "data": MarketDataTool.get_options_volatility(ticker)}
        elif tool_name == "get_insider_roster":
            return {"type": "insider_data", "data": MarketDataTool.get_insider_roster(ticker)}
        else:
            return {"type": "unknown", "data": f"Unsupported tool {tool_name}"}
    except Exception as e:
        return {"type": "error", "data": f"[{tool_name}] Error: {str(e)}"}

async def parallel_executor(state: AgentState, config: RunnableConfig):
    """Executes planned tools in parallel asynchronously."""
    plan = state.get("plan", [])
    ticker = state.get("ticker", "")
    
    if not plan or not ticker:
        return {"evidence": []}
        
    from langchain_core.runnables import RunnableLambda, RunnableParallel
    
    # Use RunnableParallel to ensure Langchain correctly propagates callbacks and events
    runnable_dict = {}
    for tool in plan:
        # Create a named lambda for each tool
        runnable_dict[tool] = RunnableLambda(lambda x, t=tool: tool_execution_wrapper(t, ticker)).with_config({"run_name": tool})
        
    parallel_chain = RunnableParallel(**runnable_dict)
    results_dict = await parallel_chain.ainvoke(None, config=config)
    
    # Extract results in original order
    results = [results_dict[tool] for tool in plan]
    
    from schemas import EvidenceGraph
    evidence_data = {"ticker": ticker}
    
    for res in results:
        t = res["type"]
        d = res["data"]
        if t == "metadata" and isinstance(d, dict):
            evidence_data["metadata"] = d
        elif t == "financials" and isinstance(d, dict):
            evidence_data["financials"] = d
        elif t == "technicals" and isinstance(d, dict):
            evidence_data["technicals"] = d
        elif t == "quant" and isinstance(d, dict):
            evidence_data["quant"] = d
        elif t == "news" and isinstance(d, list):
            evidence_data["news"] = d
        elif t == "filings":
            evidence_data["filings"] = str(d)
        elif t == "screener":
            evidence_data["screener"] = str(d)
        elif t == "compare":
            evidence_data["compare"] = str(d)
        elif t == "backtest" and isinstance(d, dict):
            evidence_data["backtest"] = d
        elif t == "institutional_flow":
            evidence_data["institutional_flow"] = str(d)
        elif t == "analyst_estimates" and isinstance(d, dict):
            evidence_data["analyst_estimates"] = d
        elif t == "options_data" and isinstance(d, dict):
            evidence_data["options_data"] = d
        elif t == "insider_data" and isinstance(d, dict):
            evidence_data["insider_data"] = d
            
    # Validate entire graph through Pydantic
    try:
        graph = EvidenceGraph(**evidence_data)
        evidence_str = graph.model_dump_json(indent=2)
    except Exception as e:
        # Fallback if strict validation fails
        evidence_str = json.dumps(evidence_data, indent=2)
        
    return {"evidence": [evidence_str]}

def debate_moderator_init(state: AgentState):
    """Initializes the multi-round debate."""
    return {"debate_round": 1, "debate_history": []}

async def bull_analyst(state: AgentState):
    """Bull Analyst generates or rebuts thesis based on debate history."""
    evidence = state.get("evidence", [])
    history = state.get("debate_history", [])
    round_num = state.get("debate_round", 1)
    
    if not evidence:
        return {"bull_thesis": ""}
        
    evidence_text = "\n\n".join(evidence)
    history_text = "\n".join(history)
    
    prompt = f"You are a Bull Market Analyst. Based on this Evidence Graph:\n{evidence_text}\n\n"
    if history:
        prompt += f"Here is the debate history so far:\n{history_text}\n\nYour job is to REBUT the Bear's last points and strengthen your BULL thesis."
    else:
        prompt += "Write a strict BULL thesis (focus on strengths, growth, undervaluation)."
        
    res = await llm.ainvoke([HumanMessage(content=prompt)])
    new_history = history + [f"Round {round_num} - Bull: {res.content}"]
    return {"bull_thesis": res.content, "debate_history": new_history}

async def bear_analyst(state: AgentState):
    """Bear Analyst generates or rebuts thesis based on Bull's previous thesis."""
    evidence = state.get("evidence", [])
    history = state.get("debate_history", [])
    round_num = state.get("debate_round", 1)
    
    if not evidence:
        return {"bear_thesis": ""}
        
    evidence_text = "\n\n".join(evidence)
    history_text = "\n".join(history)
    
    prompt = f"You are a Bear Market Analyst. Based on this Evidence Graph:\n{evidence_text}\n\n"
    prompt += f"Here is the debate history so far (read the Bull's latest thesis):\n{history_text}\n\nYour job is to REBUT the Bull's points and strengthen your BEAR thesis."
        
    res = await llm.ainvoke([HumanMessage(content=prompt)])
    new_history = history + [f"Round {round_num} - Bear: {res.content}"]
    return {"bear_thesis": res.content, "debate_history": new_history}

def debate_moderator_eval(state: AgentState):
    """Evaluates if the debate should continue for another round."""
    round_num = state.get("debate_round", 1)
    return {"debate_round": round_num + 1}

class VerdictSchema(BaseModel):
    action: Literal["BUY", "SELL", "HOLD"] = Field(description="The final action to take.")
    confidence: int = Field(description="Confidence score from 0 to 100.")
    target_price: str = Field(description="The target price estimate (e.g. '₹1200' or 'N/A').")
    rationale: str = Field(description="A brief 2-sentence rationale for the verdict.")

def risk_manager(state: AgentState):
    """The Risk Manager synthesizes the debate into a hard quantitative verdict."""
    evidence = state.get("evidence", [])
    if not evidence:
        return {"verdict": {}}
        
    bull = state.get("bull_thesis", "")
    bear = state.get("bear_thesis", "")
    
    prompt = f"""You are the Chief Risk Officer and Portfolio Manager.
    Review the Bull and Bear theses and the evidence provided.
    
    BULL THESIS: {bull}
    BEAR THESIS: {bear}
    
    Provide a final, definitive verdict on this stock. Calculate a confidence score based on the strength of the evidence.
    """
    structured_llm = llm.with_structured_output(VerdictSchema)
    res = structured_llm.invoke(prompt)
    
    return {"verdict": res.model_dump()}

def report_writer(state: AgentState, config: RunnableConfig):
    """Synthesizes the evidence graph into a final Institutional Report with citations."""
    messages = state["messages"]
    evidence = state.get("evidence", [])
    bull_thesis = state.get("bull_thesis", "")
    bear_thesis = state.get("bear_thesis", "")
    verdict = state.get("verdict", {})
    
    if not evidence:
        # Fallback to direct conversational response
        response = llm.invoke(messages, config=config)
        return {"messages": [response]}
        
    evidence_text = "\\n\\n".join(evidence)
    
    verdict_text = f"Action: {verdict.get('action')}\\nConfidence: {verdict.get('confidence')}%\\nTarget Price: {verdict.get('target_price')}\\nRationale: {verdict.get('rationale')}"
    
    sys_prompt = f"""You are an Institutional Research Analyst. 
You have been provided with the following Evidence Graph (executed deterministic tools):

<EVIDENCE_GRAPH>
{evidence_text}
</EVIDENCE_GRAPH>

<BULL_ANALYST_THESIS>
{bull_thesis}
</BULL_ANALYST_THESIS>

<BEAR_ANALYST_THESIS>
{bear_thesis}
</BEAR_ANALYST_THESIS>

<RISK_MANAGER_VERDICT>
{verdict_text}
</RISK_MANAGER_VERDICT>

You MUST produce a final report formatted EXACTLY like an institutional note:
- Bull Case (Synthesize the Bull Analyst Thesis)
- Bear Case (Synthesize the Bear Analyst Thesis)
- Risks & Catalysts
- Moat & Management 
- Valuation
- Technical & Quant (Include Backtesting metrics if available)
- Macro Environment
- Final Verdict (Use the exact Risk Manager Verdict and Confidence)
- Investment Durations (Provide short-term, medium-term, and long-term outlooks)

CRITICAL RULE: EVERY single claim you make MUST include an inline citation to the exact source document provided in the Evidence Graph. 
Format citations realistically, such as: [Annual Report 2025-26 p.14], [Q4 FY26 Earnings Call], [NSE Corporate Announcement 14 Jul 2026], [OpenBB Financials].
DO NOT use generic tags like [Technicals] or [Metadata]. If a piece of information is not in the Evidence Graph, DO NOT mention it.
"""
    
    # Add system message to the front
    new_messages = [SystemMessage(content=sys_prompt)] + messages
    
    response = llm.invoke(new_messages, config=config)
    return {"messages": [response]}

# --- Define the graph ---
workflow = StateGraph(AgentState)

workflow.add_node("classify", intent_classifier)
workflow.add_node("plan", research_planner)
workflow.add_node("execute", parallel_executor)
workflow.add_node("debate_moderator_init", debate_moderator_init)
workflow.add_node("bull_analyst", bull_analyst)
workflow.add_node("bear_analyst", bear_analyst)
workflow.add_node("debate_moderator_eval", debate_moderator_eval)
workflow.add_node("risk_manager", risk_manager)
workflow.add_node("write", report_writer)

def route_after_classify(state: AgentState):
    if state.get("intent") == "follow_up":
        return "write"
    return "plan"

def route_debate(state: AgentState):
    if state.get("debate_round", 1) <= 2:
        return "bull_analyst"
    return "risk_manager"

workflow.add_edge(START, "classify")
workflow.add_conditional_edges("classify", route_after_classify)
workflow.add_edge("plan", "execute")
workflow.add_edge("execute", "debate_moderator_init")
workflow.add_edge("debate_moderator_init", "bull_analyst")
workflow.add_edge("bull_analyst", "bear_analyst")
workflow.add_edge("bear_analyst", "debate_moderator_eval")
workflow.add_conditional_edges("debate_moderator_eval", route_debate)
workflow.add_edge("risk_manager", "write")
workflow.add_edge("write", END)

app = workflow.compile()
