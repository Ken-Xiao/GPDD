from gpdd_os.models import FundRecord
from gpdd_os.report_builder import (
    build_initial_findings,
    build_report_outline,
    _load_finding_rules,
)


def test_build_initial_findings_flags_low_dpi():
    funds = [
        FundRecord(
            fund_name="低DPI基金",
            paid_in_capital=10000,
            distributed_amount=1000,
            nav=8000,
        )
    ]

    findings = build_initial_findings(funds=funds)

    assert findings[0].title == "历史基金 DPI 偏低"
    assert findings[0].risk_level == "中"
    assert "低DPI基金" in findings[0].basis


def test_build_report_outline_contains_standard_sections():
    outline = build_report_outline()

    titles = [section.title for section in outline]
    assert titles == [
        "报告摘要",
        "交易背景",
        "目标基金管理人基本情况",
        "目标基金管理人投资情况",
        "拟设立基金情况",
        "财务信息",
        "附录",
    ]


def test_rules_config_loads():
    """Test that finding rules configuration loads correctly."""
    rules = _load_finding_rules()
    assert len(rules) >= 5
    rule_ids = [r["rule_id"] for r in rules]
    assert "low_dpi" in rule_ids
    assert "high_concentration" in rule_ids


def test_configurable_findings():
    """Test that findings use configurable thresholds from JSON."""
    # Test with default thresholds
    funds = [
        FundRecord(
            fund_name="测试基金",
            committed_capital=100.0,
            paid_in_capital=80.0,
            invested_amount=60.0,
            distributed_amount=10.0,
            nav=60.0,
        )
    ]
    findings = build_initial_findings(funds=funds)
    dpi_findings = [f for f in findings if "DPI" in f.title]
    assert len(dpi_findings) > 0, "Should detect low DPI"

    # Test with early_stage_vc override (lower threshold)
    findings_vc = build_initial_findings(funds=funds, fund_type="early_stage_vc")
    dpi_vc = [f for f in findings_vc if "DPI" in f.title]
    # DPI = 10/80 = 0.125, which is below both 0.5 and 0.3
    assert len(dpi_vc) > 0
