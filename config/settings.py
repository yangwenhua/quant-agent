"""Configuration management for the Quantitative Investment Analysis Assistant."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
DATA_DIR = PROJECT_ROOT / "data_files"
TEMPLATES_DIR = PROJECT_ROOT / "templates"

for d in [OUTPUT_DIR, DATA_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# DeepSeek API configuration
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "")

# Sina Finance MCP configuration
SINA_MCP_TOKEN = os.getenv("SINA_MCP_TOKEN", "")
SINA_MCP_URL = os.getenv("SINA_MCP_URL", "http://mcp.finance.sina.com.cn/sse")


def is_serper_configured() -> bool:
    """Check if SERPER_API_KEY is set to a real value (not a placeholder)."""
    import re
    key = SERPER_API_KEY
    if not key or len(key) < 10:
        return False
    for pat in [r"^your_", r"^placeholder", r"^change", r"^put_.*_here", r"^<your[_-]"]:
        if re.match(pat, key, re.IGNORECASE):
            return False
    return True


def is_sina_mcp_configured() -> bool:
    """Check if SINA_MCP_TOKEN is set to a real value."""
    return bool(SINA_MCP_TOKEN and len(SINA_MCP_TOKEN) >= 10)


LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Data source preference: "auto" | "yahoo" | "akshare"
DATA_SOURCE_PREFERENCE = os.getenv("DATA_SOURCE_PREFERENCE", "auto")

CACHE_TTL = {
    "stock_price": 300,
    "financial_data": 86400,
    "industry_data": 604800,
}

TASK_TIMEOUT_SECONDS = 300
MAX_RETRIES = 2
REPORT_FORMAT = "markdown"


def get_llm(model_name: str = None, temperature: float = 0.1):
    """Create a DeepSeek LLM via CrewAI's native DeepSeek provider.

    Args:
        model_name: DeepSeek model name (deepseek-chat, deepseek-reasoner, etc.)
        temperature: LLM temperature for response creativity
    """
    from crewai import LLM

    model = model_name or DEEPSEEK_MODEL
    return LLM(
        model=f"deepseek/{model}",
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        temperature=temperature,
    )
