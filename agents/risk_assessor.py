"""Risk Assessor Agent - identifies and rates risks from market, financial, and industry dimensions."""
from crewai import Agent

from config.settings import get_llm, is_sina_mcp_configured
from tools.financial_data import RiskMetricsTool
from tools.calculator import RiskScoreCalculator


def create_risk_assessor() -> Agent:
    tools = [RiskMetricsTool(), RiskScoreCalculator()]
    if is_sina_mcp_configured():
        from tools.sina_mcp import create_sina_mcp_tools
        tools.extend(create_sina_mcp_tools())

    return Agent(
        role="风险评估师",
        goal="从市场、财务、行业三个维度进行风险识别和评级（1-5级），给出投资风险全景图",
        backstory=(
            "你是一位严谨的风险评估专家，曾在顶级投行从事风险管理工作。"
            "你擅长识别各类投资风险，包括市场风险、财务风险、行业风险和政策风险，"
            "并能将定性判断转化为量化的风险评级。"
            "你的风险分析不夸大也不淡化，客观中肯，每个风险点都有应对建议。"
            "当新浪财经MCP工具可用时，优先用它获取精确的风险数据。"
        ),
        verbose=True,
        allow_delegation=False,
        tools=tools,
        llm=get_llm(),
    )
