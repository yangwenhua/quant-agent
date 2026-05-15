"""Core data models for the quantitative investment analysis system."""
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class IndustryData:
    stock_code: str
    industry_name: str
    sector: str
    trend_score: Optional[float] = None
    policy_impact: Optional[str] = None
    competition_level: Optional[str] = None
    key_players: list = field(default_factory=list)
    data_source: str = ""
    fetched_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class CompanyData:
    stock_code: str
    company_name: str
    market_cap: Optional[float] = None
    current_price: Optional[float] = None
    price_change_pct: Optional[float] = None
    high_52w: Optional[float] = None
    low_52w: Optional[float] = None
    avg_volume: Optional[int] = None
    business_summary: str = ""
    sector: str = ""
    industry: str = ""
    website: str = ""
    employees: Optional[int] = None
    competitors: list = field(default_factory=list)
    recent_news: list = field(default_factory=list)
    data_source: str = ""
    fetched_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class FinancialData:
    stock_code: str
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    ps_ratio: Optional[float] = None
    roe: Optional[float] = None
    roa: Optional[float] = None
    gross_margin: Optional[float] = None
    net_margin: Optional[float] = None
    revenue_growth: Optional[float] = None
    earnings_growth: Optional[float] = None
    debt_to_equity: Optional[float] = None
    current_ratio: Optional[float] = None
    free_cashflow: Optional[float] = None
    revenue: Optional[float] = None
    net_income: Optional[float] = None
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    data_source: str = ""
    fetched_at: str = field(default_factory=lambda: datetime.now().isoformat())
    anomalies: list = field(default_factory=list)


@dataclass
class RiskData:
    stock_code: str
    beta: Optional[float] = None
    volatility: Optional[float] = None
    max_drawdown: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    market_risk_score: Optional[float] = None
    financial_risk_score: Optional[float] = None
    industry_risk_score: Optional[float] = None
    overall_risk_rating: Optional[int] = None
    risk_factors: list = field(default_factory=list)
    data_source: str = ""
    fetched_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class AnalysisResult:
    stock_code: str
    analysis_type: str
    content: str
    score: Optional[float] = None
    rating: Optional[int] = None
    recommendations: list = field(default_factory=list)
    data_sources: list = field(default_factory=list)
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
