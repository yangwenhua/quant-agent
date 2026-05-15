#!/usr/bin/env python3
"""智能量化投资分析助手 - 主入口

Multi-Agent Quantitative Investment Analysis Assistant.
Powered by DeepSeek API + CrewAI.

Usage:
    python main.py AAPL                  # Analyze Apple Inc.
    python main.py 600036.SS             # Analyze a Chinese A-share stock
    python main.py --list-reports        # List generated reports
    python main.py --show <report_file>  # View a report
"""

import argparse
import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotenv import load_dotenv
load_dotenv()

from loguru import logger

from config.settings import DEEPSEEK_MODEL
from core.orchestration import QuantAnalysisOrchestrator
from core.exceptions import QuantAgentError, DataCollectionError, AgentExecutionError
from storage.file_storage import list_reports, get_report


def setup_logging(level: str = "INFO"):
    """Configure logging for the CLI."""
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    )


def cmd_analyze(args):
    """Run the full analysis workflow for a stock."""
    stock_code = args.stock_code.strip().upper()

    logger.info("智能量化投资分析助手启动")
    logger.info(f"分析目标: {stock_code}")
    logger.info(f"AI 模型: DeepSeek ({DEEPSEEK_MODEL})")
    logger.info("-" * 50)

    try:
        orchestrator = QuantAnalysisOrchestrator()
        result = orchestrator.run_analysis(stock_code)

        logger.info("=" * 50)
        logger.info("分析完成!")
        logger.info(f"耗时: {result['elapsed_seconds']:.1f} 秒")
        logger.info(f"报告路径: {result['report_path']}")
        logger.info("=" * 50)

        # Print report to console
        print("\n")
        print(result["report_content"])
        print(f"\n--- 报告已保存至: {result['report_path']} ---")

    except DataCollectionError as e:
        logger.error(f"数据采集失败: {e}")
        logger.info("建议: 请检查股票代码是否正确，或网络连接是否正常。")
        sys.exit(1)

    except AgentExecutionError as e:
        logger.error(f"分析执行失败: {e}")
        logger.info("建议: 请检查 DeepSeek API Key 配置是否正确，或重试。")
        sys.exit(1)

    except QuantAgentError as e:
        logger.error(f"分析异常: {e}")
        sys.exit(1)

    except KeyboardInterrupt:
        logger.warning("用户中断分析")
        sys.exit(0)

    except Exception as e:
        logger.exception(f"未知错误: {e}")
        sys.exit(1)


def cmd_list_reports(_args):
    """List all generated analysis reports."""
    reports = list_reports()
    if not reports:
        print("暂无已生成的报告。")
        return

    print(f"共 {len(reports)} 份报告:\n")
    for i, r in enumerate(reports, 1):
        size_kb = r.stat().st_size / 1024
        mtime = r.stat().st_mtime
        from datetime import datetime
        dt = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        print(f"  {i}. {r.name}  ({size_kb:.1f} KB, {dt})")


def cmd_show(args):
    """Display a specific report."""
    content = get_report(args.report_file)
    if content:
        print(content)
    else:
        print(f"报告文件不存在: {args.report_file}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="智能量化投资分析助手 - Multi-Agent Quantitative Investment Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py AAPL                分析苹果公司
  python main.py 600036.SS           分析招商银行
  python main.py 0700.HK             分析腾讯控股
  python main.py --list-reports      列出所有已生成的报告
  python main.py --show AAPL_analysis_20250101_120000.md  查看报告
        """,
    )

    parser.add_argument(
        "stock_code",
        nargs="?",
        help="股票代码（如 AAPL, 600036.SS, 0700.HK）",
    )
    parser.add_argument(
        "--list-reports", "-l",
        action="store_true",
        help="列出所有已生成的报告",
    )
    parser.add_argument(
        "--show", "-s",
        dest="report_file",
        help="查看指定报告文件",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别（默认: INFO）",
    )

    args = parser.parse_args()
    setup_logging(args.log_level)

    if args.list_reports:
        cmd_list_reports(args)
    elif args.report_file:
        cmd_show(args)
    elif args.stock_code:
        cmd_analyze(args)
    else:
        parser.print_help()
        print("\n请提供股票代码，例如: python main.py AAPL")
        sys.exit(1)


if __name__ == "__main__":
    main()
