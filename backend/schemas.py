from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class CompanyMetadata(BaseModel):
    symbol: str = Field(default="Unknown")
    sector: Optional[str] = Field(default="Unknown")
    industry: Optional[str] = Field(default="Unknown")
    longBusinessSummary: Optional[str] = Field(default="")
    marketCap: Optional[float] = Field(default=0.0)

class FinancialStatements(BaseModel):
    income_statement: List[Dict[str, Any]] = Field(default_factory=list)
    balance_sheet: List[Dict[str, Any]] = Field(default_factory=list)
    cash_flow: List[Dict[str, Any]] = Field(default_factory=list)

class TechnicalIndicators(BaseModel):
    current_price: Optional[float] = Field(default=None)
    rsi_14: Optional[float] = Field(default=None)
    macd: Optional[float] = Field(default=None)
    macd_signal: Optional[float] = Field(default=None)
    sma_50: Optional[float] = Field(default=None)
    sma_200: Optional[float] = Field(default=None)

class QuantMetrics(BaseModel):
    sharpe_ratio: Optional[float] = Field(default=None)
    sortino_ratio: Optional[float] = Field(default=None)
    max_drawdown: Optional[float] = Field(default=None)
    volatility: Optional[float] = Field(default=None)
    cagr: Optional[float] = Field(default=None)

class SentimentScore(BaseModel):
    polarity: float
    label: str

class SentimentAnalysis(BaseModel):
    polarity: float
    label: str

class NewsItem(BaseModel):
    title: str
    published: str
    source: str
    sentiment: Optional[SentimentAnalysis] = None

class EvidenceGraph(BaseModel):
    ticker: str
    metadata: Optional[CompanyMetadata] = None
    financials: Optional[FinancialStatements] = None
    technicals: Optional[TechnicalIndicators] = None
    quant: Optional[QuantMetrics] = None
    backtest: Optional[Dict[str, Any]] = None
    news: List[NewsItem] = Field(default_factory=list)
    institutional_flow: str = Field(default="")
    options_data: Optional[Dict[str, Any]] = None
    insider_data: Optional[Dict[str, Any]] = None
    analyst_estimates: Optional[Dict[str, Any]] = None
    filings: str = Field(default="")
    screener: str = Field(default="")
    compare: str = Field(default="")
