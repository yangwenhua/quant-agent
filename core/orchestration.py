"""Core orchestration layer — CrewAI multi-agent coordination with progress events."""
import json
import time
from datetime import datetime
from pathlib import Path

from crewai import Crew, Process, Task
from loguru import logger

from config.settings import (
    DEEPSEEK_MODEL,
    TASK_TIMEOUT_SECONDS,
    MAX_RETRIES,
    OUTPUT_DIR,
    REPORT_FORMAT,
)
from agents.industry_analyst import create_industry_analyst
from agents.company_researcher import create_company_researcher
from agents.financial_analyst import create_financial_analyst
from agents.risk_assessor import create_risk_assessor
from agents.investment_advisor import create_investment_advisor
from data.collector import collect_all_data, resolve_stock_code
from data.cleaner import clean_financial_data, clean_company_data
from data.validator import validate_pipeline
from storage.file_storage import save_report, save_raw_data
from core.exceptions import AgentExecutionError, DataCollectionError


PROGRESS_PHASES = [
    {"phase": "data_collection", "agent_name": "数据引擎", "agent_role": "采集市场数据"},
    {"phase": "industry_analysis", "agent_name": "行业分析师", "agent_role": "行业趋势与政策分析"},
    {"phase": "company_research", "agent_name": "公司研究员", "agent_role": "基本面与竞品调研"},
    {"phase": "financial_analysis", "agent_name": "财务分析师", "agent_role": "财务指标与健康度评估"},
    {"phase": "risk_assessment", "agent_name": "风险评估师", "agent_role": "多维风险识别与评级"},
    {"phase": "report_generation", "agent_name": "投资顾问", "agent_role": "整合报告与投资建议"},
]


class QuantAnalysisOrchestrator:
    """Orchestrates the full multi-agent quantitative investment analysis workflow."""

    def __init__(self):
        self._setup_logging()

    @staticmethod
    def _setup_logging():
        logger.add(
            OUTPUT_DIR / "analysis_{time}.log",
            rotation="10 MB",
            retention="7 days",
            level="INFO",
        )

    def _create_agents(self):
        return {
            "industry_analyst": create_industry_analyst(),
            "company_researcher": create_company_researcher(),
            "financial_analyst": create_financial_analyst(),
            "risk_assessor": create_risk_assessor(),
            "investment_advisor": create_investment_advisor(),
        }

    def _emit(self, callback, phase: str, status: str, summary: str = "", error: str = ""):
        if not callback:
            return
        info = next((p for p in PROGRESS_PHASES if p["phase"] == phase), {})
        callback({
            "phase": phase,
            "status": status,
            "agent_name": info.get("agent_name", phase),
            "agent_role": info.get("agent_role", ""),
            "summary": summary,
            "error": error,
        })

    def run_analysis(self, stock_code: str, progress_callback=None) -> dict:
        start_time = time.time()

        # Phase 0: Resolve stock name to code if needed
        resolved_code = resolve_stock_code(stock_code)
        if resolved_code != stock_code:
            logger.info(f"股票代码解析: {stock_code} → {resolved_code}")
            stock_code = resolved_code

        logger.info(f"开始分析股票: {stock_code}")

        # Phase 1: Data Collection
        self._emit(progress_callback, "data_collection", "running")
        try:
            raw_data = collect_all_data(stock_code)
            validation = validate_pipeline(raw_data)
            save_raw_data(stock_code, raw_data)
            if validation.get("is_healthy") is not True:
                logger.warning(f"数据验证发现问题: {validation}")
        except Exception as e:
            logger.error(f"数据采集失败: {e}")
            self._emit(progress_callback, "data_collection", "error", error=str(e))
            raise DataCollectionError(f"数据采集失败: {e}")
        self._emit(progress_callback, "data_collection", "completed",
                   summary=f"数据采集完成，来源: {raw_data.get('data_source', 'auto')}")

        # Phase 2: Prepare data
        cleaned_financial = clean_financial_data(raw_data.get("financial", {}))
        cleaned_company = clean_company_data(raw_data.get("company", {}))

        prepared_data = {
            "stock_code": stock_code,
            "company": cleaned_company,
            "financial": cleaned_financial,
            "risk": raw_data.get("risk", {}),
            "industry": raw_data.get("industry", {}),
        }
        data_summary = json.dumps(prepared_data, ensure_ascii=False, indent=2, default=str)

        agents = self._create_agents()

        # Phase 3: Run analysis tasks one by one (each as its own Crew for progress tracking)
        analysis_phases = [
            ("industry_analysis", agents["industry_analyst"], self._build_industry_task(stock_code, data_summary)),
            ("company_research", agents["company_researcher"], self._build_company_task(stock_code, data_summary)),
            ("financial_analysis", agents["financial_analyst"], self._build_financial_task(stock_code, data_summary)),
            ("risk_assessment", agents["risk_assessor"], self._build_risk_task(stock_code, data_summary)),
        ]

        analysis_outputs = {}
        for phase_name, agent, task in analysis_phases:
            self._emit(progress_callback, phase_name, "running")
            try:
                task.agent = agent
                crew = Crew(
                    agents=[agent],
                    tasks=[task],
                    process=Process.sequential,
                    verbose=True,
                )
                result = crew.kickoff()
                output = str(result)
                analysis_outputs[phase_name] = output
                summary = output[:150].replace("\n", " ").replace("#", "").strip()
                self._emit(progress_callback, phase_name, "completed", summary=summary)
            except Exception as e:
                logger.error(f"{phase_name} 执行失败: {e}")
                self._emit(progress_callback, phase_name, "error", error=str(e))
                analysis_outputs[phase_name] = f"分析失败: {e}"

        # Phase 4: Final report generation
        self._emit(progress_callback, "report_generation", "running")
        try:
            report_task = self._build_report_task(stock_code, analysis_outputs)
            report_task.agent = agents["investment_advisor"]
            report_crew = Crew(
                agents=[agents["investment_advisor"]],
                tasks=[report_task],
                process=Process.sequential,
                verbose=True,
            )
            final_result = report_crew.kickoff()
            report_content = str(final_result)
        except Exception as e:
            logger.error(f"报告生成失败: {e}")
            self._emit(progress_callback, "report_generation", "error", error=str(e))
            raise AgentExecutionError(f"报告生成失败: {e}")

        self._emit(progress_callback, "report_generation", "completed",
                   summary=f"分析完成，耗时 {time.time() - start_time:.0f} 秒")

        # Save report
        report_path = save_report(stock_code, report_content, REPORT_FORMAT)
        elapsed = time.time() - start_time

        return {
            "stock_code": stock_code,
            "report_content": report_content,
            "report_path": str(report_path),
            "elapsed_seconds": round(elapsed, 1),
            "validation": validation,
            "completed_at": datetime.now().isoformat(),
        }

    def _build_industry_task(self, stock_code: str, data_summary: str) -> Task:
        return Task(
            description=f"""
对股票 {stock_code} 所属行业进行深入分析。

请完成以下工作：
1. 确定该股票所属行业分类（使用行业信息工具）
2. 分析行业当前发展趋势和增长前景（使用搜索工具获取最新信息）
3. 评估政策环境对行业的影响（利好/利空）
4. 分析行业竞争格局和主要参与者
5. 给出行业趋势量化评分（1-10分，10为最看好）

参考数据：
{data_summary}
""",
            expected_output=f"""
## 行业分析报告 - {stock_code}

### 行业分类
（明确行业归属和板块）

### 行业趋势分析
（发展趋势、增长前景、关键驱动因素）

### 政策环境评估
（相关政策及影响评估，利好/利空判断）

### 竞争格局
（主要参与者及市场地位分析）

### 行业趋势评分
- **评分**: X/10
- **评分依据**: （详细说明）
""",
            agent=None,  # Will be set when creating the Crew
        )

    def _build_company_task(self, stock_code: str, data_summary: str) -> Task:
        return Task(
            description=f"""
对股票 {stock_code} 进行全面的公司调研。

请完成以下工作：
1. 整理公司基本信息（主营业务、市场定位）
2. 汇总最新的股价和市值数据
3. 分析公司竞争优势和业务亮点
4. 梳理近期重大公告和事件（使用搜索工具）
5. 提供竞品对比分析

参考数据：
{data_summary}
""",
            expected_output=f"""
## 公司调研报告 - {stock_code}

### 基本信息
（公司概况、主营业务、市场定位）

### 股价与市值
（最新股价、市值、52周区间、成交量）

### 竞争优势分析
（核心竞争力、业务亮点、护城河分析）

### 近期重大事件
（最近公告、关键动态、潜在影响）

### 竞品对比
""",
            agent=None,
        )

    def _build_financial_task(self, stock_code: str, data_summary: str) -> Task:
        return Task(
            description=f"""
对股票 {stock_code} 进行财务分析。

请完成以下工作：
1. 计算核心估值指标（PE、PB、PS）并进行行业对比
2. 计算盈利能力指标（ROE、ROA、毛利率、净利率）
3. 计算成长性指标（营收增长率、利润增长率）
4. 分析偿债能力（资产负债率、流动比率）
5. 给出财务健康度综合评分（1-10分）

参考数据：
{data_summary}
""",
            expected_output=f"""
## 财务分析报告 - {stock_code}

### 估值分析
（PE、PB、PS及行业对比）

### 盈利能力
（ROE、ROA、毛利率、净利率及分析）

### 成长性评估
（营收/利润增长率、成长趋势）

### 偿债能力
（资产负债率、流动比率分析）

### 财务健康度评分
- **评分**: X/10
- **评分依据**: （详细说明）
""",
            agent=None,
        )

    def _build_risk_task(self, stock_code: str, data_summary: str) -> Task:
        return Task(
            description=f"""
对股票 {stock_code} 进行全面的风险评估。

请完成以下工作：
1. 识别市场风险（波动率、Beta、最大回撤分析）
2. 评估财务风险（杠杆水平、现金流风险）
3. 分析行业风险（政策变动、技术替代、竞争加剧）
4. 给出综合风险评级（1-5级，5为最高风险）
5. 列出主要风险点和应对建议

参考数据：
{data_summary}
""",
            expected_output=f"""
## 风险评估报告 - {stock_code}

### 市场风险
（波动率、Beta系数、最大回撤分析）

### 财务风险
（杠杆风险、现金流风险评估）

### 行业风险
（政策/技术/竞争风险分析）

### 综合风险评级
- **评级**: X/5级
- **评级理由**: （详细说明）

### 关键风险点与应对建议
1. ...
2. ...
""",
            agent=None,
        )

    def _build_report_task(self, stock_code: str, analysis_outputs: dict[str, str]) -> Task:
        industry_out = analysis_outputs.get("industry_analysis", "")
        company_out = analysis_outputs.get("company_research", "")
        financial_out = analysis_outputs.get("financial_analysis", "")
        risk_out = analysis_outputs.get("risk_assessment", "")

        return Task(
            description=f"""
作为投资顾问和项目经理，请整合以下各模块的分析结果，生成最终的投资分析报告。

请完成：
1. 仔细审阅各模块的分析结论
2. 进行综合投资价值评估
3. 给出明确的投资建议（买入/持有/卖出/观望）
4. 列出关键投资逻辑和风险提示
5. 输出标准化的投资分析报告

分析对象: {stock_code}

===== 行业分析报告 =====
{industry_out}

===== 公司调研报告 =====
{company_out}

===== 财务分析报告 =====
{financial_out}

===== 风险评估报告 =====
{risk_out}
""",
            expected_output=f"""
# 智能量化投资分析报告

**股票代码**: {stock_code}
**分析日期**: {datetime.now().strftime('%Y-%m-%d')}
**分析框架**: 多智能体协同量化分析系统

---

## 一、投资概要

### 综合评级
（综合投资价值评估）

### 投资建议
**（买入 / 持有 / 卖出 / 观望）**

---

## 二、行业分析
（整合行业分析师的核心结论）

---

## 三、公司调研
（整合公司研究员的核心发现）

---

## 四、财务分析
（整合财务分析师的核心指标和评估）

---

## 五、风险评估
（整合风险评估师的风险评级和关键风险）

---

## 六、投资建议与逻辑

### 核心投资逻辑
1. ...
2. ...
3. ...

### 主要风险提示
1. ...
2. ...

### 仓位建议
（如有）

---

## 七、免责声明
> 本报告由AI智能量化投资分析助手自动生成，仅供参考学习之用，不构成任何投资建议。
> 投资有风险，入市需谨慎。投资者应根据自身风险承受能力独立做出投资决策。
""",
            agent=None,
        )
