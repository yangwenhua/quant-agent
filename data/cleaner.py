"""Data cleaner - handles missing values, outliers, and format standardization."""
import math
from typing import Any, Optional


def clean_numeric(value: Any, default: Any = None) -> Optional[float]:
    """Clean and validate a numeric value."""
    if value is None:
        return default
    try:
        v = float(value)
        if math.isnan(v) or math.isinf(v):
            return default
        return round(v, 4)
    except (ValueError, TypeError):
        return default


def clean_financial_data(raw: dict) -> dict:
    """Clean financial data, removing invalid entries."""
    cleaned = {"stock_code": raw.get("stock_code", ""), "anomalies": []}

    numeric_fields = [
        "pe_ratio", "pb_ratio", "ps_ratio", "roe", "roa",
        "gross_margin", "net_margin", "revenue_growth", "earnings_growth",
        "debt_to_equity", "current_ratio", "free_cashflow",
        "revenue", "net_income", "total_assets", "total_liabilities",
    ]

    for field in numeric_fields:
        original = raw.get(field)
        cleaned[field] = clean_numeric(original)
        if original is not None and cleaned[field] != clean_numeric(original):
            cleaned["anomalies"].append(f"{field}: 异常值已清除")

    cleaned["data_source"] = raw.get("data_source", "")
    cleaned["error"] = raw.get("error", "")

    pe = cleaned.get("pe_ratio")
    if pe is not None and pe < -500:
        cleaned["pe_ratio"] = None
        cleaned["anomalies"].append("PE比率极端异常，已剔除")

    roe = cleaned.get("roe")
    if roe is not None and abs(roe) > 1.0:
        cleaned["anomalies"].append(f"ROE异常值: {roe}")

    return cleaned


def clean_company_data(raw: dict) -> dict:
    """Clean company data, ensure format consistency."""
    cleaned = {
        "stock_code": raw.get("stock_code", ""),
        "company_name": raw.get("company_name", ""),
        "market_cap": clean_numeric(raw.get("market_cap")),
        "current_price": clean_numeric(raw.get("current_price")),
        "price_change_pct": clean_numeric(raw.get("price_change_pct")),
        "high_52w": clean_numeric(raw.get("high_52w")),
        "low_52w": clean_numeric(raw.get("low_52w")),
        "avg_volume": int(raw["avg_volume"]) if raw.get("avg_volume") and raw["avg_volume"] == raw["avg_volume"] else None,
        "business_summary": str(raw.get("business_summary", ""))[:500],
        "sector": raw.get("sector", ""),
        "industry": raw.get("industry", ""),
        "website": raw.get("website", ""),
        "employees": raw.get("employees"),
        "data_source": raw.get("data_source", ""),
    }
    return cleaned
