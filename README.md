# 智能量化投资分析助手

Multi-Agent Quantitative Investment Analysis Assistant

基于 **CrewAI** 多智能体协同框架 + **DeepSeek API** 的量化投资分析系统，实现行业分析、公司调研、财务评估、风险评级和投资报告生成的自动化全流程。

## 架构

```
接入层 (CLI) → 核心协作层 (CrewAI) → 业务模块层 (5个Agent) → 工具层 → 数据层 → 存储层
```

### 5个专业智能体

| 智能体 | 职责 | 工具 |
|--------|------|------|
| 行业分析师 | 行业趋势、政策影响、竞争格局、量化评分 | Yahoo Finance, Web Search |
| 公司研究员 | 基本面数据、股价信息、竞品对比 | Stock Data, Web Search |
| 财务分析师 | PE/PB/ROE等指标、财务健康度评分 | Financial Metrics, Calculator |
| 风险评估师 | 市场/财务/行业三维风险识别与评级 | Risk Metrics, Risk Calculator |
| 投资顾问 | 整合报告、投资建议、流程协调 | Report Generator |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 DeepSeek API Key

```bash
cp .env.example .env
# 编辑 .env 文件，填入 DEEPSEEK_API_KEY
```

获取 API Key: https://platform.deepseek.com/

### 3. 运行分析

```bash
# 分析美股
python main.py AAPL

# 分析A股（需后缀）
python main.py 600036.SS

# 分析港股
python main.py 0700.HK

# 查看历史报告
python main.py --list-reports
python main.py --show <report_file>
```

## 模型选择

在 `.env` 中配置 `DEEPSEEK_MODEL`：

| 模型 | 用途 |
|------|------|
| `deepseek-chat` | DeepSeek-V3，通用对话（默认） |
| `deepseek-reasoner` | DeepSeek-R1，推理增强 |

## 项目结构

```
quant-agent/
├── main.py                 # CLI入口
├── config/                 # 配置管理
│   ├── settings.py         # 全局配置 + LLM工厂
│   ├── agents.yaml         # 智能体角色定义
│   └── tasks.yaml          # 任务流定义
├── core/                   # 核心协作层
│   ├── orchestration.py    # CrewAI调度器
│   └── exceptions.py       # 异常定义
├── agents/                 # 业务模块层（5个智能体）
│   ├── industry_analyst.py
│   ├── company_researcher.py
│   ├── financial_analyst.py
│   ├── risk_assessor.py
│   └── investment_advisor.py
├── tools/                  # 工具层
│   ├── financial_data.py   # 财经数据工具
│   ├── search_tool.py      # 搜索工具
│   ├── calculator.py       # 计算工具
│   └── report_generator.py # 报告生成工具
├── data/                   # 数据层
│   ├── models.py           # 数据模型
│   ├── collector.py        # 数据采集
│   ├── cleaner.py          # 数据清洗
│   └── validator.py        # 数据校验
├── storage/                # 存储层
│   ├── cache.py            # 内存缓存
│   └── file_storage.py     # 文件存储
├── tests/                  # 测试
│   └── test_integration.py
└── output/                  # 生成报告
```

## 免责声明

本系统仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。
