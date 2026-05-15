"""Data validator - two-layer validation: source + cross-validation."""
from typing import Optional


class ValidationResult:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def add_error(self, msg: str):
        self.errors.append(msg)

    def add_warning(self, msg: str):
        self.warnings.append(msg)

    def __repr__(self) -> str:
        return f"ValidationResult(errors={len(self.errors)}, warnings={len(self.warnings)})"


def validate_source_data(data: dict, data_type: str) -> ValidationResult:
    """Layer 1: Validate data from a single source."""
    result = ValidationResult()

    if not data:
        result.add_error(f"{data_type}: 数据为空")
        return result

    if data.get("error"):
        result.add_error(f"{data_type}: 数据采集失败 - {data['error']}")
        return result

    if data_type == "company":
        if not data.get("company_name"):
            result.add_warning("公司名称为空")
        if data.get("current_price") is None:
            result.add_warning("股价数据缺失")
        if data.get("market_cap") is None:
            result.add_warning("市值数据缺失")

    elif data_type == "financial":
        for field in ["pe_ratio", "pb_ratio", "roe"]:
            if data.get(field) is None:
                result.add_warning(f"财务指标 {field} 缺失")

    elif data_type == "risk":
        if data.get("volatility") is None:
            result.add_warning("波动率数据缺失")

    elif data_type == "industry":
        if not data.get("industry_name") or data.get("industry_name") == "Unknown":
            result.add_warning("行业分类数据缺失")

    return result


def cross_validate(company_data: dict, financial_data: dict) -> ValidationResult:
    """Layer 2: Cross-validation between different data sources."""
    result = ValidationResult()

    if not company_data or not financial_data:
        result.add_error("缺少交叉验证所需数据")
        return result

    price_from_company = company_data.get("current_price")
    market_cap = company_data.get("market_cap")
    revenue = financial_data.get("revenue")

    if market_cap and revenue:
        if market_cap < 0 or revenue < 0:
            result.add_error("市值或营收数据异常（负值）")

    if market_cap and market_cap < 1e6:
        result.add_warning(f"市值极小 ({market_cap})，可能为仙股或数据异常")

    return result


def validate_pipeline(raw_data: dict) -> dict:
    """Run the full validation pipeline on collected data."""
    report = {
        "company": str(validate_source_data(raw_data.get("company", {}), "company")),
        "financial": str(validate_source_data(raw_data.get("financial", {}), "financial")),
        "risk": str(validate_source_data(raw_data.get("risk", {}), "risk")),
        "industry": str(validate_source_data(raw_data.get("industry", {}), "industry")),
        "cross": str(cross_validate(
            raw_data.get("company", {}),
            raw_data.get("financial", {}),
        )),
        "is_healthy": True,
    }
    return report
