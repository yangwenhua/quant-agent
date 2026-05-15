"""Financial data tools - Yahoo Finance integration for CrewAI agents."""
import json
from crewai.tools import BaseTool
from typing import Type
from pydantic import BaseModel, Field

from data.collector import (
    fetch_company_data,
    fetch_financial_data,
    fetch_risk_data,
    fetch_industry_data,
    collect_all_data,
)
from data.cleaner import clean_financial_data, clean_company_data
from data.validator import validate_pipeline


class StockDataInput(BaseModel):
    stock_code: str = Field(..., description="Stock ticker code, e.g. 'AAPL', '600036.SS'")


class StockDataTool(BaseTool):
    name: str = "stock_data_tool"
    description: str = "获取股票的综合数据，包括公司信息、财务指标、风险数据和行业分类。输入股票代码，返回JSON格式的完整数据。"
    args_schema: Type[BaseModel] = StockDataInput

    def _run(self, stock_code: str) -> str:
        data = collect_all_data(stock_code)
        validation = validate_pipeline(data)

        cleaned_financial = clean_financial_data(data.get("financial", {}))
        cleaned_company = clean_company_data(data.get("company", {}))

        output = {
            "stock_code": stock_code,
            "company": cleaned_company,
            "financial": cleaned_financial,
            "risk": data.get("risk", {}),
            "industry": data.get("industry", {}),
            "validation": validation,
        }
        return json.dumps(output, ensure_ascii=False, indent=2, default=str)


class FinancialMetricsTool(BaseTool):
    name: str = "financial_metrics_tool"
    description: str = "获取股票的核心财务指标，包括PE、PB、ROE、毛利率、营收增长率等。输入股票代码，返回JSON格式的财务指标。"
    args_schema: Type[BaseModel] = StockDataInput

    def _run(self, stock_code: str) -> str:
        raw = fetch_financial_data(stock_code)
        cleaned = clean_financial_data(raw)
        return json.dumps(cleaned, ensure_ascii=False, indent=2, default=str)


class RiskMetricsTool(BaseTool):
    name: str = "risk_metrics_tool"
    description: str = "计算股票的风险指标，包括年化波动率、最大回撤、夏普比率和Beta。输入股票代码，返回JSON格式的风险指标。"
    args_schema: Type[BaseModel] = StockDataInput

    def _run(self, stock_code: str) -> str:
        data = fetch_risk_data(stock_code)
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)


class IndustryInfoTool(BaseTool):
    name: str = "industry_info_tool"
    description: str = "获取股票所属行业和板块信息。输入股票代码，返回行业分类数据。"
    args_schema: Type[BaseModel] = StockDataInput

    def _run(self, stock_code: str) -> str:
        data = fetch_industry_data(stock_code)
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)
