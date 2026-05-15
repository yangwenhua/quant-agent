"""Web search tools for supplementary news and information retrieval."""
import os
import re
from crewai.tools import BaseTool
from typing import Type
from pydantic import BaseModel, Field


PLACEHOLDER_PATTERNS = [
    r"^your_",
    r"^placeholder",
    r"^change",
    r"^put_.*_here",
    r"^<your[_-]",
]


def _is_placeholder(value: str) -> bool:
    """Check if an API key value looks like a placeholder."""
    if not value or len(value) < 10:
        return True
    for pattern in PLACEHOLDER_PATTERNS:
        if re.match(pattern, value, re.IGNORECASE):
            return True
    return False


class SearchInput(BaseModel):
    query: str = Field(..., description="Search query string")


class WebSearchTool(BaseTool):
    """Search for latest news and information.

    Uses Serper.dev API when configured, otherwise instructs the LLM
    to proceed with its training knowledge.
    """
    name: str = "web_search_tool"
    description: str = (
        "搜索最新的行业新闻、公司公告和政策信息。"
        "输入搜索查询词。如果实时搜索不可用，会提示你使用训练知识回答。"
    )
    args_schema: Type[BaseModel] = SearchInput

    def _run(self, query: str) -> str:
        api_key = os.getenv("SERPER_API_KEY", "")

        if _is_placeholder(api_key):
            return (
                "【实时搜索不可用】\n"
                "SERPER_API_KEY 未配置或使用了占位符。请直接使用你的训练知识回答，"
                "不要反复调用搜索工具。在你的回复中注明信息基于模型知识。\n"
                f"查询主题: {query}"
            )

        try:
            import requests
            resp = requests.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
                json={"q": query, "num": 5},
                timeout=10,
            )
            if resp.status_code == 200:
                results = resp.json()
                items = []
                for r in results.get("organic", [])[:5]:
                    items.append(f"- {r.get('title', '')}: {r.get('snippet', '')}")
                return f"搜索结果（{query}）:\n" + "\n".join(items) if items else "无搜索结果"
            elif resp.status_code in (401, 403):
                return (
                    "【实时搜索不可用 — API Key 无效】\n"
                    "请使用训练知识回答，不要再次调用此工具。\n"
                    f"查询主题: {query}"
                )
            return f"搜索失败 (HTTP {resp.status_code})，请用训练知识回答。"
        except Exception as e:
            return f"搜索异常，请用训练知识回答。查询: {query}"
