from gpdd_os.models import FindingRecord, FundRecord, ProjectRecord
from gpdd_os.report_middleware import build_report_middleware


def test_build_report_middleware_maps_records_to_sections():
    funds = [FundRecord(fund_name="测试基金", committed_capital=100.0, paid_in_capital=80.0, distributed_amount=10.0, nav=60.0)]
    projects = [ProjectRecord(fund_name="测试基金", project_name="测试项目", investment_amount=20.0, latest_value=25.0)]
    findings = [
        FindingRecord(
            title="测试基金 DPI 低于关注阈值",
            risk_level="中",
            basis="DPI 低于 0.5",
            recommendation="持续核验退出计划",
            related_section="目标基金管理人投资情况",
            evidence=["fund_project_records.json"],
        )
    ]

    sections = build_report_middleware(funds=funds, projects=projects, findings=findings)

    assert [s.section_name for s in sections] == [
        "报告摘要",
        "目标基金管理人基本情况",
        "目标基金管理人投资情况",
        "财务信息",
        "附录",
    ]
    investment_section = sections[2]
    module_types = [m.module_type for m in investment_section.modules]
    assert "fund_performance" in module_types
    assert "project_portfolio" in module_types
    assert "risk_finding" in module_types
    fund_module = next(m for m in investment_section.modules if m.module_type == "fund_performance")
    assert fund_module.include_rule == "recommended_include"
    assert fund_module.evidence_refs[0].source_file == "fund_project_records.json"


def test_empty_inputs_still_produce_sections():
    sections = build_report_middleware(funds=[], projects=[], findings=[])
    assert len(sections) == 5
    assert all(len(s.modules) == 0 or all(m.include_rule == "review_required" for m in s.modules) for s in sections)
