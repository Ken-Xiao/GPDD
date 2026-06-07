from gpdd_os.assessment_engine import assess_page_inputs, _detect_fund_inputs, _detect_project_inputs, _detect_generic
from gpdd_os.models import FundRecord, ProjectRecord
from gpdd_os.report_models import DataBindingRule
from gpdd_os.template_registry import get_default_binding_rules, get_default_content_templates


def test_assessment_ready_when_required_inputs_exist():
    template = next(t for t in get_default_content_templates() if t.template_id == "CT-fund-performance")
    binding = next(b for b in get_default_binding_rules() if b.content_template_id == template.template_id)
    funds = [FundRecord(fund_name="测试基金", paid_in_capital=100.0, distributed_amount=20.0)]

    assessment = assess_page_inputs(
        page_id="P-001",
        template=template,
        binding=binding,
        records={"funds": funds},
    )

    assert assessment.assessment_status == "ready"
    assert assessment.confidence >= 0.7
    assert assessment.module_assessments
    assert assessment.evidence_assessments
    assert assessment.missing_inputs == []


def test_assessment_blocked_when_required_inputs_missing():
    template = next(t for t in get_default_content_templates() if t.template_id == "CT-fund-performance")
    binding = next(b for b in get_default_binding_rules() if b.content_template_id == template.template_id)
    funds = [FundRecord(fund_name="", paid_in_capital=None, distributed_amount=None)]

    assessment = assess_page_inputs(
        page_id="P-002",
        template=template,
        binding=binding,
        records={"funds": funds},
    )

    assert assessment.assessment_status == "blocked"
    assert "fund_name" in assessment.missing_inputs
    assert "paid_in_capital" in assessment.missing_inputs


def test_fund_performance_detector():
    binding = DataBindingRule(
        binding_id="B1",
        content_template_id="CT-fund-performance",
        required_inputs=["fund_name", "committed_capital", "paid_in_capital"],
        optional_inputs=["nav"],
        blocked_if_missing=["fund_name"],
    )
    funds = [FundRecord(fund_name="测试", committed_capital=100)]
    records = {"funds": funds}

    available = _detect_fund_inputs(binding, records)
    assert "fund_name" in available
    assert "committed_capital" in available


def test_project_detector():
    binding = DataBindingRule(
        binding_id="B2",
        content_template_id="CT-project-portfolio",
        required_inputs=["project_name", "investment_amount"],
        optional_inputs=["latest_value"],
        blocked_if_missing=["project_name"],
    )
    projects = [ProjectRecord(fund_name="基金", project_name="项目A", investment_amount=50)]
    records = {"projects": projects}

    available = _detect_project_inputs(binding, records)
    assert "project_name" in available
    assert "investment_amount" in available


def test_generic_fallback():
    binding = DataBindingRule(
        binding_id="B3",
        content_template_id="CT-unknown",
        required_inputs=["field_a"],
        optional_inputs=[],
        blocked_if_missing=[],
    )
    records = {"custom": [{"field_a": "value"}]}

    available = _detect_generic(binding, records)
    assert "field_a" in available
