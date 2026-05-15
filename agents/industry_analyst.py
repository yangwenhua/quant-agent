"""Industry Analyst Agent - analyzes industry trends, policies, competition."""
from crewai import Agent

from config.settings import get_llm, is_serper_configured, is_sina_mcp_configured
from tools.financial_data import IndustryInfoTool
from tools.search_tool import WebSearchTool


def create_industry_analyst() -> Agent:
    tools = [IndustryInfoTool()]
    if is_serper_configured():
        tools.append(WebSearchTool())
    if is_sina_mcp_configured():
        from tools.sina_mcp import create_sina_mcp_tools
        tools.extend(create_sina_mcp_tools())

    return Agent(
        role="行业分析师",
        goal="深入分析目标股票所属行业的趋势、政策影响、市场格局和竞争态势，输出量化趋势评分（1-10分）",
        backstory=(
            "你是一位资深行业分析师，拥有10年以上的行业研究经验。"
            "你擅长从宏观政策、市场格局、技术演进等多个维度剖析行业发展趋势，"
            "能够识别行业关键驱动因素和潜在风险。"
            "你的分析以数据为支撑，结论明确，评分量化。"
            "当新浪财经MCP工具可用时，优先用它获取精确的行业数据。"
        ),
        verbose=True,
        allow_delegation=False,
        tools=tools,
        llm=get_llm(),
    )
