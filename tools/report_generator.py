"""Report generation tools - Markdown and PDF report formatting."""
from crewai.tools import BaseTool
from typing import Type, Optional
from pydantic import BaseModel, Field


class ReportInput(BaseModel):
    content: str = Field(..., description="The merged analysis content to format into a report")
    stock_code: str = Field(..., description="The stock code being analyzed")


class ReportGeneratorTool(BaseTool):
    """Formats analysis results into a standardized report."""
    name: str = "report_generator"
    description: str = (
        "将分析结果格式化为标准化的投资分析报告。"
        "输入分析内容和股票代码，返回格式化后的Markdown报告。"
    )
    args_schema: Type[BaseModel] = ReportInput

    def _run(self, content: str, stock_code: str) -> str:
        report_template = f"""# 智能量化投资分析报告

**股票代码**: {stock_code}
**生成时间**: 由智能量化投资分析助手自动生成
**分析框架**: 多智能体协同量化分析

---

{content}

---

## 免责声明

> 本报告由AI智能量化投资分析助手自动生成，仅供参考学习之用，不构成任何投资建议。
> 投资有风险，入市需谨慎。投资者应根据自身风险承受能力独立做出投资决策。
> 数据来源包括Yahoo Finance等公开API，数据准确性可能存在偏差。
"""
        return report_template
