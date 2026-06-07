from gpdd_os.models import FundRecord, ProjectRecord
from gpdd_os.report_builder import build_initial_findings


def test_finding_dpi_low_still_works():
    funds = [FundRecord(fund_name="低DPI", paid_in_capital=10000, distributed_amount=1000, nav=8000)]
    findings = build_initial_findings(funds=funds)
    assert any("DPI" in f.title for f in findings)


def test_finding_moc_too_high():
    funds = [FundRecord(fund_name="高MOC", invested_amount=100, distributed_amount=100, nav=500)]
    findings = build_initial_findings(funds=funds)
    assert any("MOC" in f.title for f in findings)


def test_finding_moc_too_low():
    funds = [FundRecord(fund_name="低MOC", invested_amount=10000, distributed_amount=100, nav=200)]
    findings = build_initial_findings(funds=funds)
    assert any("MOC" in f.title for f in findings)


def test_finding_concentration_risk():
    projects = [
        ProjectRecord(fund_name="基金A", project_name="大项目", investment_amount=-8000, latest_value=10000),
        ProjectRecord(fund_name="基金A", project_name="小项目1", investment_amount=-500, latest_value=600),
        ProjectRecord(fund_name="基金A", project_name="小项目2", investment_amount=-500, latest_value=400),
    ]
    findings = build_initial_findings(funds=[], projects=projects)
    assert any("集中" in f.title for f in findings)


def test_finding_paid_in_lag():
    funds = [FundRecord(fund_name="实缴滞后", committed_capital=10000, paid_in_capital=3000)]
    findings = build_initial_findings(funds=funds)
    assert any("实缴" in f.title for f in findings)


def test_no_moc_false_positive_for_normal():
    funds = [FundRecord(fund_name="正常", invested_amount=6000, distributed_amount=3000, nav=5000)]
    findings = build_initial_findings(funds=funds)
    # MOC = 8000/6000 = 1.33, normal range
    assert not any("MOC" in f.title for f in findings)
