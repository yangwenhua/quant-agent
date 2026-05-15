"""Data collector - fetches data from Yahoo Finance and AKShare (domestic)."""
import json
import time
import random
from datetime import datetime, timedelta

import yfinance as yf

from config.settings import DATA_DIR, CACHE_TTL, DATA_SOURCE_PREFERENCE
from storage.cache import MemoryCache

cache = MemoryCache()


def _load_cached(key: str, ttl: int):
    cached = cache.get(key)
    if cached:
        return cached
    file_path = DATA_DIR / f"{key}.json"
    if file_path.exists():
        age = datetime.now().timestamp() - file_path.stat().st_mtime
        if age < ttl:
            return json.loads(file_path.read_text(encoding="utf-8"))
    return None


def _save_cache(key: str, data):
    cache.set(key, data, 3600)
    file_path = DATA_DIR / f"{key}.json"
    file_path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def _retry_with_backoff(fn, max_retries=3):
    """Retry a function with exponential backoff and jitter."""
    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            result = fn()
            if isinstance(result, dict) and result.get("error"):
                err_msg = str(result["error"]).lower()
                if "rate limit" in err_msg or "too many" in err_msg:
                    raise RuntimeError(result["error"])
            return result
        except Exception as e:
            last_error = e
            if attempt < max_retries:
                delay = (2 ** attempt) + random.uniform(0, 1)
                time.sleep(delay)
    return {"error": str(last_error), "data_source": "failed"}


# Cache for stock name → code mapping (lazy loaded)
_stock_name_cache: dict[str, str] | None = None


def _load_stock_name_map() -> dict[str, str]:
    """Build a name→code mapping for A-share stocks via AKShare, cached to disk."""
    global _stock_name_cache
    if _stock_name_cache is not None:
        return _stock_name_cache

    cache_file = DATA_DIR / "a_stock_names.json"

    # Try disk cache first
    if cache_file.exists():
        age_hours = (datetime.now().timestamp() - cache_file.stat().st_mtime) / 3600
        if age_hours < 168:  # 7 days
            try:
                _stock_name_cache = json.loads(cache_file.read_text(encoding="utf-8"))
                return _stock_name_cache
            except Exception:
                pass

    # Fetch from AKShare
    try:
        import akshare as ak
        df = ak.stock_info_a_code_name()
        if df is not None and not df.empty:
            _stock_name_cache = {}
            for _, row in df.iterrows():
                code = str(row.get("code", "")).strip()
                name = str(row.get("name", "")).strip()
                if code and name:
                    _stock_name_cache[name] = code
            # Save to disk
            try:
                cache_file.write_text(json.dumps(_stock_name_cache, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass
    except Exception:
        _stock_name_cache = {}
    return _stock_name_cache


def resolve_stock_code(user_input: str) -> str:
    """Resolve user input to a proper stock code.

    If the input is a Chinese company name, look up its stock code.
    If it's already a stock code, add .SS/.SZ suffix for A-share if missing.
    """
    code = user_input.strip()

    # Already a standard code with suffix
    if "." in code:
        return code.upper()

    # Check if input is pure digits (stock code without suffix)
    if code.isdigit():
        if len(code) == 6:
            if code.startswith(("6", "9")):
                return code + ".SS"
            elif code.startswith(("0", "3")):
                return code + ".SZ"
            elif code.startswith("8"):
                return code  # BJ exchange, no suffix needed
        return code

    # Check if input contains Chinese characters (likely a company name)
    has_chinese = any("一" <= c <= "鿿" for c in code)
    if has_chinese:
        name_map = _load_stock_name_map()
        if name_map:
            # Exact match
            if code in name_map:
                raw_code = name_map[code]
                return _add_suffix(raw_code)
            # Fuzzy match
            for name, raw_code in name_map.items():
                if code in name or name in code:
                    return _add_suffix(raw_code)
        return code  # Can't resolve, return as-is

    # Western name (like AAPL) — return as-is
    return code.upper()


def _add_suffix(raw_code: str) -> str:
    """Add exchange suffix to a raw 6-digit A-share code."""
    if raw_code.startswith(("6", "9")):
        return raw_code + ".SS"
    elif raw_code.startswith(("0", "3")):
        return raw_code + ".SZ"
    return raw_code


def _detect_source(stock_code: str) -> str:
    """Determine which data source to use based on stock code suffix and config."""
    if DATA_SOURCE_PREFERENCE != "auto":
        return DATA_SOURCE_PREFERENCE

    code = stock_code.upper().strip()
    if code.endswith(".SS") or code.endswith(".SZ"):
        return "akshare"
    if code.endswith(".HK"):
        return "akshare"  # AKShare also supports HK stocks
    return "yahoo"


def _normalize_code(stock_code: str, source: str) -> str:
    """Convert stock code to the format expected by the data source."""
    code = stock_code.upper().strip()
    if source == "akshare":
        return code.replace(".SS", "").replace(".SZ", "").replace(".HK", "")
    return code


# ═══════════════════════════════════════════════════════════════
# Yahoo Finance data fetchers
# ═══════════════════════════════════════════════════════════════

def _get_ticker_info(ticker, stock_code: str) -> dict:
    """Safely extract info from a ticker."""
    try:
        info = ticker.info
        if info is None:
            return {"error": "No info returned", "data_source": "failed"}
        return info
    except Exception as e:
        return {"error": str(e), "data_source": "failed"}


def _fetch_company_yahoo(stock_code: str) -> dict:
    def _fetch():
        ticker = yf.Ticker(stock_code)
        info = _get_ticker_info(ticker, stock_code)
        if isinstance(info, dict) and info.get("error"):
            return {"stock_code": stock_code, **info}
        return {
            "stock_code": stock_code,
            "company_name": info.get("longName") or info.get("shortName", ""),
            "market_cap": info.get("marketCap"),
            "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "price_change_pct": info.get("regularMarketChangePercent"),
            "high_52w": info.get("fiftyTwoWeekHigh"),
            "low_52w": info.get("fiftyTwoWeekLow"),
            "avg_volume": info.get("averageVolume"),
            "business_summary": (info.get("longBusinessSummary") or "")[:800],
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "website": info.get("website", ""),
            "employees": info.get("fullTimeEmployees"),
            "data_source": "Yahoo Finance",
        }
    return _retry_with_backoff(_fetch)


def _fetch_financial_yahoo(stock_code: str) -> dict:
    def _fetch():
        ticker = yf.Ticker(stock_code)
        info = _get_ticker_info(ticker, stock_code)
        if isinstance(info, dict) and info.get("error"):
            return {"stock_code": stock_code, **info}
        return {
            "stock_code": stock_code,
            "pe_ratio": info.get("trailingPE") or info.get("forwardPE"),
            "pb_ratio": info.get("priceToBook"),
            "ps_ratio": info.get("priceToSalesTrailing12Months"),
            "roe": info.get("returnOnEquity"),
            "roa": info.get("returnOnAssets"),
            "gross_margin": info.get("grossMargins"),
            "net_margin": info.get("profitMargins"),
            "revenue_growth": info.get("revenueGrowth"),
            "earnings_growth": info.get("earningsGrowth"),
            "debt_to_equity": info.get("debtToEquity"),
            "current_ratio": info.get("currentRatio"),
            "free_cashflow": info.get("freeCashflow"),
            "revenue": info.get("totalRevenue"),
            "net_income": info.get("netIncomeToCommon"),
            "total_assets": info.get("totalAssets"),
            "total_liabilities": info.get("totalLiab"),
            "data_source": "Yahoo Finance",
        }
    return _retry_with_backoff(_fetch)


def _fetch_risk_yahoo(stock_code: str) -> dict:
    def _fetch():
        ticker = yf.Ticker(stock_code)
        hist = ticker.history(period="1y")
        if hist.empty:
            return {"stock_code": stock_code, "error": "No historical data", "data_source": "failed"}
        returns = hist["Close"].pct_change().dropna()
        max_drawdown = 0.0
        peak = hist["Close"].iloc[0]
        for price in hist["Close"]:
            if price > peak:
                peak = price
            dd = (peak - price) / peak
            if dd > max_drawdown:
                max_drawdown = dd
        volatility = float(returns.std() * (252 ** 0.5))
        avg_return = float(returns.mean() * 252)
        sharpe = avg_return / volatility if volatility > 0 else 0.0
        info = ticker.info if ticker.info else {}
        return {
            "stock_code": stock_code,
            "volatility": round(volatility, 4),
            "sharpe_ratio": round(sharpe, 4),
            "max_drawdown": round(max_drawdown, 4),
            "beta": info.get("beta"),
            "data_source": "Yahoo Finance (computed)",
        }
    return _retry_with_backoff(_fetch)


def _fetch_industry_yahoo(stock_code: str) -> dict:
    def _fetch():
        ticker = yf.Ticker(stock_code)
        info = _get_ticker_info(ticker, stock_code)
        if isinstance(info, dict) and info.get("error"):
            return {"stock_code": stock_code, **info}
        return {
            "stock_code": stock_code,
            "industry_name": info.get("industry", "Unknown"),
            "sector": info.get("sector", "Unknown"),
            "full_name": info.get("longName", ""),
            "data_source": "Yahoo Finance",
        }
    return _retry_with_backoff(_fetch)


# ═══════════════════════════════════════════════════════════════
# AKShare data fetchers (domestic China stocks)
# ═══════════════════════════════════════════════════════════════

def _ak_info_to_dict(df, stock_code: str) -> dict:
    """Convert AKShare stock_individual_info_em DataFrame to dict."""
    mapping = {}
    try:
        for _, row in df.iterrows():
            key = str(row.iloc[0]).strip()
            val = row.iloc[1] if len(row) > 1 else None
            mapping[key] = val
    except Exception:
        pass
    return mapping


def _fetch_company_akshare(stock_code: str) -> dict:
    raw_code = _normalize_code(stock_code, "akshare")

    def _fetch():
        import akshare as ak
        try:
            df = ak.stock_individual_info_em(symbol=raw_code)
        except Exception:
            # Fallback: try with leading market code
            try:
                df = ak.stock_individual_info_em(symbol="sh" + raw_code if stock_code.endswith(".SS") else "sz" + raw_code)
            except Exception:
                df = ak.stock_individual_info_em(symbol=raw_code)

        info = _ak_info_to_dict(df, stock_code)

        market_cap_raw = info.get("总市值") or info.get("总市值(元)")
        current_price_raw = info.get("最新") or info.get("最新价") or info.get("最新价格")

        return {
            "stock_code": stock_code,
            "company_name": info.get("股票简称", ""),
            "market_cap": _safe_float(market_cap_raw),
            "current_price": _safe_float(current_price_raw),
            "price_change_pct": _safe_float(info.get("涨跌幅") or info.get("涨跌额")),
            "high_52w": None,
            "low_52w": None,
            "avg_volume": _safe_float(info.get("成交量") or info.get("总股本")),
            "business_summary": info.get("主营业务", "") or info.get("行业", ""),
            "sector": info.get("行业", ""),
            "industry": info.get("行业", ""),
            "website": "",
            "employees": _safe_int(info.get("员工人数")),
            "data_source": "AKShare",
        }

    return _retry_with_backoff(_fetch)


def _fetch_financial_akshare(stock_code: str) -> dict:
    raw_code = _normalize_code(stock_code, "akshare")

    def _fetch():
        import akshare as ak
        info = {}

        # Try to get financial indicators
        try:
            df = ak.stock_financial_analysis_indicator(symbol=raw_code, start_year="2024")
            if df is not None and not df.empty:
                latest = df.iloc[-1] if len(df) > 0 else df.iloc[0]
                info["pe_ratio"] = _safe_float(latest.get("市盈率"))
                info["pb_ratio"] = _safe_float(latest.get("市净率"))
                info["roe"] = _safe_float(latest.get("净资产收益率"))
                info["gross_margin"] = _safe_float(latest.get("销售毛利率"))
                info["net_margin"] = _safe_float(latest.get("销售净利率"))
                info["revenue_growth"] = _safe_float(latest.get("营业收入增长率"))
                info["earnings_growth"] = _safe_float(latest.get("净利润增长率"))
                info["debt_to_equity"] = _safe_float(latest.get("资产负债率"))
                info["current_ratio"] = _safe_float(latest.get("流动比率"))
                info["roa"] = _safe_float(latest.get("总资产净利率"))
        except Exception:
            pass

        # Try basic info for additional fields
        try:
            df2 = ak.stock_individual_info_em(symbol=raw_code)
            info2 = _ak_info_to_dict(df2, stock_code)
            if not info.get("revenue"):
                info["revenue"] = _safe_float(info2.get("营业收入"))
            if not info.get("net_income"):
                info["net_income"] = _safe_float(info2.get("净利润"))
        except Exception:
            pass

        return {
            "stock_code": stock_code,
            "pe_ratio": info.get("pe_ratio"),
            "pb_ratio": info.get("pb_ratio"),
            "ps_ratio": info.get("ps_ratio"),
            "roe": info.get("roe"),
            "roa": info.get("roa"),
            "gross_margin": info.get("gross_margin"),
            "net_margin": info.get("net_margin"),
            "revenue_growth": info.get("revenue_growth"),
            "earnings_growth": info.get("earnings_growth"),
            "debt_to_equity": info.get("debt_to_equity"),
            "current_ratio": info.get("current_ratio"),
            "free_cashflow": None,
            "revenue": info.get("revenue"),
            "net_income": info.get("net_income"),
            "total_assets": info.get("total_assets"),
            "total_liabilities": info.get("total_liabilities"),
            "data_source": "AKShare",
        }

    return _retry_with_backoff(_fetch)


def _fetch_risk_akshare(stock_code: str) -> dict:
    raw_code = _normalize_code(stock_code, "akshare")

    def _fetch():
        import akshare as ak
        end_date = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

        try:
            hist = ak.stock_zh_a_hist(symbol=raw_code, period="daily",
                                      start_date=start_date, end_date=end_date)
        except Exception:
            return {"stock_code": stock_code, "error": "AKShare history fetch failed", "data_source": "failed"}

        if hist is None or hist.empty:
            return {"stock_code": stock_code, "error": "No historical data", "data_source": "failed"}

        close_col = "收盘" if "收盘" in hist.columns else "close"
        prices = hist[close_col].astype(float)
        returns = prices.pct_change().dropna()

        max_drawdown = 0.0
        peak = prices.iloc[0]
        for p in prices:
            if p > peak:
                peak = p
            dd = (peak - p) / peak
            if dd > max_drawdown:
                max_drawdown = dd

        volatility = float(returns.std() * (252 ** 0.5))
        avg_return = float(returns.mean() * 252)
        sharpe = avg_return / volatility if volatility > 0 else 0.0

        return {
            "stock_code": stock_code,
            "volatility": round(volatility, 4),
            "sharpe_ratio": round(sharpe, 4),
            "max_drawdown": round(max_drawdown, 4),
            "beta": None,
            "data_source": "AKShare (computed)",
        }

    return _retry_with_backoff(_fetch)


def _fetch_industry_akshare(stock_code: str) -> dict:
    raw_code = _normalize_code(stock_code, "akshare")

    def _fetch():
        import akshare as ak
        info = {}
        # Get industry from stock individual info
        try:
            df = ak.stock_individual_info_em(symbol=raw_code)
            info = _ak_info_to_dict(df, stock_code)
        except Exception:
            pass

        return {
            "stock_code": stock_code,
            "industry_name": info.get("行业", "Unknown"),
            "sector": info.get("板块", info.get("行业", "Unknown")),
            "full_name": info.get("股票简称", ""),
            "data_source": "AKShare",
        }

    return _retry_with_backoff(_fetch)


# ═══════════════════════════════════════════════════════════════
# Helper utilities
# ═══════════════════════════════════════════════════════════════

def _safe_float(val) -> float | None:
    """Safely convert a value to float, returning None on failure."""
    if val is None:
        return None
    try:
        v = float(val)
        if v != v or v == float('inf') or v == float('-inf'):
            return None
        return round(v, 4)
    except (ValueError, TypeError):
        return None


def _safe_int(val) -> int | None:
    """Safely convert a value to int, returning None on failure."""
    if val is None:
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None


# ═══════════════════════════════════════════════════════════════
# Public API — auto-dispatching fetch functions
# ═══════════════════════════════════════════════════════════════

def fetch_company_data(stock_code: str) -> dict:
    source = _detect_source(stock_code)
    cache_key = f"company_{stock_code}_{source}"
    cached = _load_cached(cache_key, CACHE_TTL["stock_price"])
    if cached and not cached.get("error"):
        return cached

    if source == "akshare":
        result = _fetch_company_akshare(stock_code)
    else:
        result = _fetch_company_yahoo(stock_code)

    if not result.get("error"):
        _save_cache(cache_key, result)
    result.setdefault("stock_code", stock_code)
    result.setdefault("data_source", "failed")
    return result


def fetch_financial_data(stock_code: str) -> dict:
    source = _detect_source(stock_code)
    cache_key = f"financial_{stock_code}_{source}"
    cached = _load_cached(cache_key, CACHE_TTL["financial_data"])
    if cached and not cached.get("error"):
        return cached

    if source == "akshare":
        result = _fetch_financial_akshare(stock_code)
    else:
        result = _fetch_financial_yahoo(stock_code)

    if not result.get("error"):
        _save_cache(cache_key, result)
    result.setdefault("stock_code", stock_code)
    result.setdefault("data_source", "failed")
    return result


def fetch_risk_data(stock_code: str) -> dict:
    source = _detect_source(stock_code)
    cache_key = f"risk_{stock_code}_{source}"
    cached = _load_cached(cache_key, CACHE_TTL["stock_price"])
    if cached and not cached.get("error"):
        return cached

    if source == "akshare":
        result = _fetch_risk_akshare(stock_code)
    else:
        result = _fetch_risk_yahoo(stock_code)

    if not result.get("error"):
        _save_cache(cache_key, result)
    result.setdefault("stock_code", stock_code)
    result.setdefault("data_source", "failed")
    return result


def fetch_industry_data(stock_code: str) -> dict:
    source = _detect_source(stock_code)
    cache_key = f"industry_{stock_code}_{source}"
    cached = _load_cached(cache_key, CACHE_TTL["industry_data"])
    if cached and not cached.get("error"):
        return cached

    if source == "akshare":
        result = _fetch_industry_akshare(stock_code)
    else:
        result = _fetch_industry_yahoo(stock_code)

    if not result.get("error"):
        _save_cache(cache_key, result)
    result.setdefault("stock_code", stock_code)
    result.setdefault("data_source", "failed")
    return result


def collect_all_data(stock_code: str) -> dict:
    """Collect all data for a stock with delays to avoid rate limiting."""
    source = _detect_source(stock_code)

    results = {
        "stock_code": stock_code,
        "fetched_at": datetime.now().isoformat(),
        "data_source": source,
    }

    results["company"] = fetch_company_data(stock_code)
    time.sleep(1.5)

    results["financial"] = fetch_financial_data(stock_code)
    time.sleep(1.5)

    results["risk"] = fetch_risk_data(stock_code)
    time.sleep(1.5)

    results["industry"] = fetch_industry_data(stock_code)

    return results
