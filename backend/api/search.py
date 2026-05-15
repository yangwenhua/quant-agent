"""Stock search API — fuzzy search across A-share, HK, and US markets."""
from fastapi import APIRouter, Query

from data.collector import _load_stock_name_map

router = APIRouter()

# Popular US stocks for quick search
_US_STOCKS = [
    {"code": "AAPL", "name": "Apple Inc.", "market": "US", "type": "美股"},
    {"code": "MSFT", "name": "Microsoft Corp.", "market": "US", "type": "美股"},
    {"code": "GOOGL", "name": "Alphabet Inc.", "market": "US", "type": "美股"},
    {"code": "AMZN", "name": "Amazon.com Inc.", "market": "US", "type": "美股"},
    {"code": "NVDA", "name": "NVIDIA Corp.", "market": "US", "type": "美股"},
    {"code": "META", "name": "Meta Platforms Inc.", "market": "US", "type": "美股"},
    {"code": "TSLA", "name": "Tesla Inc.", "market": "US", "type": "美股"},
    {"code": "BRK.B", "name": "Berkshire Hathaway", "market": "US", "type": "美股"},
    {"code": "JPM", "name": "JPMorgan Chase & Co.", "market": "US", "type": "美股"},
    {"code": "V", "name": "Visa Inc.", "market": "US", "type": "美股"},
    {"code": "JNJ", "name": "Johnson & Johnson", "market": "US", "type": "美股"},
    {"code": "WMT", "name": "Walmart Inc.", "market": "US", "type": "美股"},
    {"code": "PG", "name": "Procter & Gamble", "market": "US", "type": "美股"},
    {"code": "MA", "name": "Mastercard Inc.", "market": "US", "type": "美股"},
    {"code": "UNH", "name": "UnitedHealth Group", "market": "US", "type": "美股"},
    {"code": "HD", "name": "Home Depot", "market": "US", "type": "美股"},
    {"code": "BAC", "name": "Bank of America", "market": "US", "type": "美股"},
    {"code": "DIS", "name": "Walt Disney Co.", "market": "US", "type": "美股"},
    {"code": "NFLX", "name": "Netflix Inc.", "market": "US", "type": "美股"},
    {"code": "ADBE", "name": "Adobe Inc.", "market": "US", "type": "美股"},
    {"code": "CRM", "name": "Salesforce Inc.", "market": "US", "type": "美股"},
    {"code": "AMD", "name": "Advanced Micro Devices", "market": "US", "type": "美股"},
    {"code": "INTC", "name": "Intel Corp.", "market": "US", "type": "美股"},
    {"code": "BABA", "name": "Alibaba Group", "market": "US", "type": "中概股"},
    {"code": "JD", "name": "JD.com Inc.", "market": "US", "type": "中概股"},
    {"code": "PDD", "name": "PDD Holdings", "market": "US", "type": "中概股"},
    {"code": "NIO", "name": "NIO Inc.", "market": "US", "type": "中概股"},
    {"code": "BIDU", "name": "Baidu Inc.", "market": "US", "type": "中概股"},
    {"code": "XPEV", "name": "XPeng Inc.", "market": "US", "type": "中概股"},
    {"code": "LI", "name": "Li Auto Inc.", "market": "US", "type": "中概股"},
]

# Popular HK stocks
_HK_STOCKS = [
    {"code": "0700.HK", "name": "腾讯控股", "market": "HK", "type": "港股"},
    {"code": "9988.HK", "name": "阿里巴巴-SW", "market": "HK", "type": "港股"},
    {"code": "0941.HK", "name": "中国移动", "market": "HK", "type": "港股"},
    {"code": "3690.HK", "name": "美团-W", "market": "HK", "type": "港股"},
    {"code": "9618.HK", "name": "京东集团-SW", "market": "HK", "type": "港股"},
    {"code": "9999.HK", "name": "网易-S", "market": "HK", "type": "港股"},
    {"code": "1810.HK", "name": "小米集团-W", "market": "HK", "type": "港股"},
    {"code": "1024.HK", "name": "快手-W", "market": "HK", "type": "港股"},
    {"code": "2015.HK", "name": "理想汽车-W", "market": "HK", "type": "港股"},
    {"code": "9868.HK", "name": "小鹏汽车-W", "market": "HK", "type": "港股"},
    {"code": "2318.HK", "name": "中国平安", "market": "HK", "type": "港股"},
    {"code": "3968.HK", "name": "招商银行", "market": "HK", "type": "港股"},
    {"code": "1398.HK", "name": "工商银行", "market": "HK", "type": "港股"},
    {"code": "3988.HK", "name": "中国银行", "market": "HK", "type": "港股"},
    {"code": "0005.HK", "name": "汇丰控股", "market": "HK", "type": "港股"},
    {"code": "0388.HK", "name": "香港交易所", "market": "HK", "type": "港股"},
    {"code": "2269.HK", "name": "药明生物", "market": "HK", "type": "港股"},
    {"code": "1211.HK", "name": "比亚迪股份", "market": "HK", "type": "港股"},
    {"code": "2331.HK", "name": "李宁", "market": "HK", "type": "港股"},
    {"code": "2020.HK", "name": "安踏体育", "market": "HK", "type": "港股"},
    {"code": "0883.HK", "name": "中国海洋石油", "market": "HK", "type": "港股"},
    {"code": "0857.HK", "name": "中国石油股份", "market": "HK", "type": "港股"},
    {"code": "0011.HK", "name": "恒生银行", "market": "HK", "type": "港股"},
    {"code": "0016.HK", "name": "新鸿基地产", "market": "HK", "type": "港股"},
]

_STOCK_CACHE: list[dict] | None = None


def _build_stock_index() -> list[dict]:
    """Build a combined search index of A-share + US + HK stocks."""
    global _STOCK_CACHE
    if _STOCK_CACHE is not None:
        return _STOCK_CACHE

    results = []

    # A-share stocks from AKShare cache
    try:
        name_map = _load_stock_name_map()
        for name, code in name_map.items():
            if code.startswith("6") or code.startswith("9"):
                market = "SSE"
                mtype = "A股"
            elif code.startswith("0") or code.startswith("3"):
                market = "SZSE"
                mtype = "A股"
            else:
                market = "CN"
                mtype = "A股"
            results.append({"code": code, "name": name, "market": market, "type": mtype})
    except Exception:
        pass

    results.extend(_US_STOCKS)
    results.extend(_HK_STOCKS)
    _STOCK_CACHE = results
    return results


@router.get("/search")
async def search_stocks(q: str = Query("", min_length=1, description="搜索关键词")):
    """Fuzzy search stocks by name or code."""
    stocks = _build_stock_index()
    query = q.strip().upper()
    query_lower = q.strip().lower()

    matches = []
    query_cn = any("一" <= c <= "鿿" for c in q)

    for s in stocks:
        score = 0
        code_upper = s["code"].upper()
        name = s["name"]
        name_lower = name.lower()

        # Exact code match
        if query == code_upper:
            score = 100
        # Code starts with query
        elif code_upper.startswith(query):
            score = 80
        # Code contains query
        elif query in code_upper:
            score = 60
        # Exact name match
        elif q == name:
            score = 90
        # Name starts with query
        elif name_lower.startswith(query_lower):
            score = 70
        # Name contains query
        elif query_lower in name_lower:
            score = 50
        # Chinese name contains any char from query
        elif query_cn and any(c in name for c in q):
            score = 40

        if score > 0:
            matches.append({**s, "score": score})

    matches.sort(key=lambda x: x["score"], reverse=True)
    return {"results": matches[:15], "total": len(matches)}
