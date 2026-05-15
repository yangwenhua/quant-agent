"""Investment Advisor Agent - synthesizes all analysis and generates final report."""
from crewai import Agent

from config.settings import get_llm
from tools.report_generator import ReportGeneratorTool


def create_investment_advisor() -> Agent:
    return Agent(
        role="投资顾问（项目经理）",
        goal="整合各模块分析结果，生成标准化的投资分析报告，评估最终投资价值并给出明确建议",
        backstory=(
            "你是一位资深的投资顾问，拥有丰富的投资组合管理经验。"
            "你能够综合行业分析、公司调研、财务评估和风险评级的结论，"
            "形成完整的投资分析报告，给投资者提供清晰、可操作的建议。"
            "作为项目经理，你负责协调整个分析流程，确保每个环节的产出质量，"
            "并在最终报告中体现所有关键发现。"
            "你的投资建议明确（买入/持有/卖出/观望），逻辑清晰。"
        ),
        verbose=True,
        allow_delegation=True,
        tools=[ReportGeneratorTool()],
        llm=get_llm(),
    )
