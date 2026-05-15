"""Financial Analyst Agent - computes core financial metrics and scores financial health."""
from crewai import Agent

from config.settings import get_llm, is_sina_mcp_configured
from tools.financial_data import FinancialMetricsTool
from tools.calculator import FinancialCalculatorTool


def create_financial_analyst() -> Agent:
    tools = [FinancialMetricsTool(), FinancialCalculatorTool()]
    if is_sina_mcp_configured():
        from tools.sina_mcp import create_sina_mcp_tools
        tools.extend(create_sina_mcp_tools())

    return Agent(
        role="财务分析师",
        goal="计算核心财务指标（PE、PB、ROE、毛利率等），评估公司财务健康度并给出量化评分（1-10分）",
        backstory=(
            "你是一位专业的财务分析师，持有CFA证书，精通财务建模和指标分析。"
            "你能够从财务报表中提取关键信息，计算核心指标，识别财务异常，"
            "并从盈利能力、成长性、偿债能力、运营效率四个维度评估公司财务健康度。"
            "你的每一个指标都有计算依据，所有异常都会特别标注。"
            "当新浪财经MCP工具可用时，优先用它获取精确的财务数据。"
        ),
        verbose=True,
        allow_delegation=False,
        tools=tools,
        llm=get_llm(),
    )
