"""File-based persistent storage for analysis results and configurations."""
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from config.settings import OUTPUT_DIR, DATA_DIR


def save_report(stock_code: str, content: str, fmt: str = "md") -> Path:
    """Save an analysis report to the output directory."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{stock_code}_analysis_{timestamp}.{fmt}"
    file_path = OUTPUT_DIR / filename
    file_path.write_text(content, encoding="utf-8")
    return file_path


def save_raw_data(stock_code: str, data: dict) -> Path:
    """Save raw collected data for audit trail."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = DATA_DIR / f"{stock_code}_raw_{timestamp}.json"
    file_path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return file_path


def load_raw_data(stock_code: str) -> Optional[dict]:
    """Load the most recent raw data for a stock."""
    files = sorted(DATA_DIR.glob(f"{stock_code}_raw_*.json"), reverse=True)
    if files:
        return json.loads(files[0].read_text(encoding="utf-8"))
    return None


def list_reports() -> list[Path]:
    """List all generated analysis reports."""
    return sorted(OUTPUT_DIR.glob("*.md"), reverse=True)


def get_report(filename: str) -> Optional[str]:
    """Read a specific report by filename."""
    file_path = OUTPUT_DIR / filename
    if file_path.exists():
        return file_path.read_text(encoding="utf-8")
    return None
