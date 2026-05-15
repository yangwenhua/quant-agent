"""Company Researcher Agent - collects fundamentals, stock data, competitor analysis."""
from crewai import Agent

from config.settings import get_llm, is_serper_configured, is_sina_mcp_configured
from tools.financial_data import StockDataTool
from tools.search_tool import WebSearchTool


def create_company_researcher() -> Agent:
    tools = [StockDataTool()]
    if is_serper_configured():
        tools.append(WebSearchTool())
    if is_sina_mcp_configured():
        from tools.sina_mcp import create_sina_mcp_tools
        tools.extend(create_sina_mcp_tools())

    return Agent(
        role="公司研究员",
        goal="全面采集公司基本面数据、股价信息、竞品对比和最新公告，提供翔实的公司信息包",
        backstory=(
            "你是一位严谨的公司研究员，专注于公司的基本面研究。"
            "你善于从多个数据源交叉验证信息，确保每一条数据的准确性。"
            "你关注公司的业务模式、竞争优势、管理层质量和最新的重大事件。"
            "你会用数据说话，每个结论都有来源支撑。"
            "当新浪财经MCP工具可用时，优先用它获取精确的公司数据。"
        ),
        verbose=True,
        allow_delegation=False,
        tools=tools,
        llm=get_llm(),
    )
