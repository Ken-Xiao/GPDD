from gpdd_os.models import FundRecord, ProjectRecord
from gpdd_os.validators import (
    validate_fund_record,
    validate_project_record,
    cross_validate_funds_projects,
    ValidationIssue,
)


def test_validate_fund_record_flags_negative_capital():
    fund = FundRecord(fund_name="异常基金", committed_capital=-1000)
    issues = validate_fund_record(fund)
    assert any("负值" in i.message or "异常" in i.message for i in issues)


def test_validate_fund_record_flags_dpi_too_high():
    fund = FundRecord(fund_name="高DPI", paid_in_capital=100, distributed_amount=800)
    issues = validate_fund_record(fund)
    assert any("DPI" in i.message for i in issues)


def test_validate_fund_record_flags_paid_exceeds_committed():
    fund = FundRecord(fund_name="超缴", committed_capital=1000, paid_in_capital=2000)
    issues = validate_fund_record(fund)
    assert any("超过" in i.message or "实缴" in i.message for i in issues)


def test_validate_fund_record_passes_normal():
    fund = FundRecord(fund_name="正常基金", committed_capital=10000, paid_in_capital=8000,
                      distributed_amount=2000, nav=6000)
    issues = validate_fund_record(fund)
    assert len(issues) == 0


def test_validate_project_record_flags_negative_value():
    project = ProjectRecord(fund_name="基金", project_name="项目", latest_value=-500)
    issues = validate_project_record(project)
    assert any("负值" in i.message or "异常" in i.message for i in issues)


def test_cross_validate_flags_mismatch():
    funds = [FundRecord(fund_name="基金A", invested_amount=10000)]
    projects = [
        ProjectRecord(fund_name="基金A", project_name="项目1", investment_amount=-3000),
        ProjectRecord(fund_name="基金A", project_name="项目2", investment_amount=-2000),
    ]
    issues = cross_validate_funds_projects(funds, projects)
    assert any("勾稽" in i.message or "不一致" in i.message for i in issues)


def test_cross_validate_passes_matching():
    funds = [FundRecord(fund_name="基金A", invested_amount=5000)]
    projects = [
        ProjectRecord(fund_name="基金A", project_name="项目1", investment_amount=-3000),
        ProjectRecord(fund_name="基金A", project_name="项目2", investment_amount=-2000),
    ]
    issues = cross_validate_funds_projects(funds, projects)
    assert len(issues) == 0


def test_validation_issue_has_fields():
    issue = ValidationIssue(
        level="警告",
        entity_type="FundRecord",
        entity_name="测试基金",
        field="committed_capital",
        message="认缴规模为负值",
        value=-1000,
    )
    assert issue.level == "警告"
    assert issue.entity_name == "测试基金"
