"""Financial calculation tools - core metric computations."""
from crewai.tools import BaseTool
from typing import Type
from pydantic import BaseModel, Field


class CalculatorInput(BaseModel):
    expression: str = Field(..., description="A detailed description of what to calculate with all required parameters")


class FinancialCalculatorTool(BaseTool):
    """General-purpose financial calculator for metrics not directly available from APIs."""
    name: str = "financial_calculator"
    description: str = (
        "通用财务计算工具。可以计算各类财务指标，如估值倍数、增长率、健康度评分等。"
        "输入需要计算的内容描述和参数，返回计算结果。"
    )
    args_schema: Type[BaseModel] = CalculatorInput

    def _run(self, expression: str) -> str:
        return (
            f"计算请求: {expression}\n"
            "请基于以下规则进行财务计算:\n"
            "- PE合理区间: 行业平均PE ± 20%\n"
            "- ROE优秀标准: > 15%\n"
            "- 毛利率优秀标准: > 40%\n"
            "- 资产负债率安全线: < 60%\n"
            "- 流动比率安全线: > 1.5\n"
            "- 波动率风险阈值: > 40%为高风险\n"
            f"\n请根据上述规则和提供的参数完成计算，并给出结果。"
        )


class RiskScoreCalculator(BaseTool):
    """Compute composite risk scores from multiple dimensions."""
    name: str = "risk_score_calculator"
    description: str = (
        "风险评分计算器。基于市场风险、财务风险、行业风险的量化指标，"
        "计算综合风险评分（1-5级）。输入各维度风险参数，返回综合风险评级。"
    )
    args_schema: Type[BaseModel] = CalculatorInput

    def _run(self, expression: str) -> str:
        return (
            f"风险评分请求: {expression}\n"
            "请按以下规则进行风险评级:\n"
            "### 市场风险 (权重 30%)\n"
            "- 波动率 > 50%: 5分\n"
            "- 波动率 30-50%: 4分\n"
            "- 波动率 20-30%: 3分\n"
            "- 波动率 10-20%: 2分\n"
            "- 波动率 < 10%: 1分\n"
            "### 财务风险 (权重 40%)\n"
            "- 资产负债率 > 80% 或 流动比率 < 1: 5分\n"
            "- 资产负债率 60-80%: 4分\n"
            "- 资产负债率 40-60%: 3分\n"
            "- 资产负债率 20-40%: 2分\n"
            "- 资产负债率 < 20%: 1分\n"
            "### 行业风险 (权重 30%)\n"
            "（由行业分析师评定）\n"
            "### 综合评级\n"
            "加权平均后四舍五入: 1=低风险, 2=中低风险, 3=中等风险, 4=中高风险, 5=高风险\n"
            "\n请根据上述规则完成风险评分计算。"
        )
