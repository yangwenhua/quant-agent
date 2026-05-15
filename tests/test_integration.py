"""Integration smoke tests for the quantitative investment analysis assistant.

Run with: pytest tests/test_integration.py -v
Or: python tests/test_integration.py
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def test_imports():
    """Verify all modules can be imported without errors."""
    from core.exceptions import QuantAgentError, DataCollectionError
    from data.models import CompanyData, FinancialData, RiskData, IndustryData
    from data.cleaner import clean_financial_data, clean_company_data, clean_numeric
    from data.validator import validate_source_data, cross_validate, ValidationResult
    from storage.cache import MemoryCache
    print("  [OK] All core modules imported")


def test_cache():
    """Test in-memory cache operations."""
    from storage.cache import MemoryCache
    cache = MemoryCache()

    cache.set("key1", "value1", 10)
    assert cache.get("key1") == "value1"
    assert cache.get("nonexistent") is None

    cache.delete("key1")
    assert cache.get("key1") is None

    cache.set("key2", "value2", -1)  # Already expired
    assert cache.get("key2") is None

    cache.set("key3", "value3", 3600)
    assert cache.get("key3") == "value3"

    print("  [OK] MemoryCache works correctly")


def test_clean_numeric():
    """Test numeric data cleaning."""
    from data.cleaner import clean_numeric

    assert clean_numeric(123.456) == 123.456
    assert clean_numeric(None) is None
    assert clean_numeric(float('nan')) is None
    assert clean_numeric(float('inf')) is None
    assert clean_numeric("123.45") == 123.45
    assert clean_numeric("invalid") is None

    print("  [OK] clean_numeric works correctly")


def test_clean_financial_data():
    """Test financial data cleaning with anomaly detection."""
    from data.cleaner import clean_financial_data

    raw = {
        "pe_ratio": 25.5,
        "pb_ratio": 3.2,
        "roe": 0.15,
        "gross_margin": 0.45,
    }
    cleaned = clean_financial_data(raw)
    assert cleaned["pe_ratio"] == 25.5
    assert cleaned["roe"] == 0.15

    # Test extreme PE removal
    raw_bad = {"pe_ratio": -999, "pb_ratio": 1.0}
    cleaned_bad = clean_financial_data(raw_bad)
    assert cleaned_bad["pe_ratio"] is None  # Removed as extreme
    assert len(cleaned_bad["anomalies"]) > 0

    print("  [OK] clean_financial_data works correctly")


def test_validation():
    """Test data validation pipeline."""
    from data.validator import validate_source_data, cross_validate

    # Valid data
    good = {"company_name": "TestCo", "current_price": 100.0, "market_cap": 1e9}
    result = validate_source_data(good, "company")
    assert result.is_valid

    # Error data
    bad = {"error": "API failed"}
    result = validate_source_data(bad, "company")
    assert not result.is_valid

    # Cross validation
    company = {"current_price": 100.0, "market_cap": 1e9}
    financial = {"revenue": 5e8}
    cross = cross_validate(company, financial)
    assert cross.is_valid

    print("  [OK] Validation pipeline works correctly")


def test_data_models():
    """Test data model creation and serialization."""
    from data.models import CompanyData, FinancialData, AnalysisResult

    company = CompanyData(
        stock_code="AAPL",
        company_name="Apple Inc.",
        current_price=180.0,
        market_cap=2800000000000,
    )
    assert company.stock_code == "AAPL"
    assert company.current_price == 180.0

    financial = FinancialData(
        stock_code="AAPL",
        pe_ratio=30.5,
        roe=0.45,
        anomalies=["test anomaly"],
    )
    assert financial.pe_ratio == 30.5
    assert "test anomaly" in financial.anomalies

    result = AnalysisResult(
        stock_code="AAPL",
        analysis_type="full",
        content="Test report",
        score=8.5,
    )
    d = result.to_dict()
    assert d["stock_code"] == "AAPL"
    assert d["score"] == 8.5

    json_str = result.to_json()
    assert "AAPL" in json_str

    print("  [OK] Data models work correctly")


def test_orchestrator_creation():
    """Test orchestrator instantiation without running analysis."""
    from core.orchestration import QuantAnalysisOrchestrator

    orch = QuantAnalysisOrchestrator()

    agents = orch._create_agents()
    assert len(agents) == 5
    assert "industry_analyst" in agents
    assert "company_researcher" in agents
    assert "financial_analyst" in agents
    assert "risk_assessor" in agents
    assert "investment_advisor" in agents

    print("  [OK] Orchestrator creates all 5 agents")


def test_agent_creation():
    """Test individual agent creation."""
    from agents.industry_analyst import create_industry_analyst
    from agents.company_researcher import create_company_researcher
    from agents.financial_analyst import create_financial_analyst
    from agents.risk_assessor import create_risk_assessor
    from agents.investment_advisor import create_investment_advisor

    a1 = create_industry_analyst()
    assert a1.role == "行业分析师"

    a2 = create_company_researcher()
    assert a2.role == "公司研究员"

    a3 = create_financial_analyst()
    assert a3.role == "财务分析师"

    a4 = create_risk_assessor()
    assert a4.role == "风险评估师"

    a5 = create_investment_advisor()
    assert a5.role == "投资顾问（项目经理）"

    print("  [OK] All 5 agents created with correct roles")


if __name__ == "__main__":
    print("Running integration smoke tests...\n")
    tests = [
        test_imports,
        test_cache,
        test_clean_numeric,
        test_clean_financial_data,
        test_validation,
        test_data_models,
        test_orchestrator_creation,
        test_agent_creation,
    ]
    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"  [FAIL] {test.__name__}: {e}")

    print(f"\n{'='*50}")
    print(f"Results: {passed} passed, {failed} failed, {len(tests)} total")
    print(f"{'='*50}")

    if failed > 0:
        sys.exit(1)
