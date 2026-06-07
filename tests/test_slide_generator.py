from gpdd_os.models import FundRecord, ProjectRecord, FindingRecord
from gpdd_os.review_models import GPDDContentTemplate
from gpdd_os.slide_generator import generate_candidate_slides


def test_generate_candidate_slides_creates_cover_and_summary():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-1",
            name="封面页",
            report_section="封面",
            recommended_layout_types=["cover"],
        ),
        GPDDContentTemplate(
            content_template_id="C-3",
            name="报告摘要页",
            report_section="报告摘要",
            recommended_layout_types=["content"],
        ),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试项目GPDD",
        content_templates=templates,
        funds=[],
        projects=[],
        findings=[],
    )

    assert len(drafts) >= 2
    titles = [d.title for d in drafts]
    assert any("封面" in t or "测试项目" in t for t in titles)
    assert any("摘要" in t for t in titles)


def test_generate_candidate_slides_includes_fund_data():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-10",
            name="在管基金概览页",
            report_section="投资情况",
            required_data_objects=["FundRecord"],
            recommended_layout_types=["table"],
        ),
    ]
    funds = [
        FundRecord(fund_name="测试基金A", committed_capital=10000, paid_in_capital=8000, distributed_amount=1200, nav=7000),
        FundRecord(fund_name="测试基金B", committed_capital=5000, paid_in_capital=4000, distributed_amount=500, nav=3500),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试",
        content_templates=templates,
        funds=funds,
        projects=[],
        findings=[],
    )

    assert len(drafts) == 1
    draft = drafts[0]
    assert draft.content_template_id == "C-10"
    assert len(draft.tables) > 0
    assert draft.evidence_refs


def test_generate_candidate_slides_attaches_findings():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-3",
            name="报告摘要页",
            report_section="报告摘要",
            recommended_layout_types=["content"],
        ),
    ]
    findings = [
        FindingRecord(
            title="DPI偏低",
            risk_level="中",
            basis="测试基金 DPI 0.15",
            recommendation="关注退出进度",
            related_section="报告摘要",
        ),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试",
        content_templates=templates,
        funds=[],
        projects=[],
        findings=findings,
    )

    summary_draft = [d for d in drafts if "摘要" in d.title][0]
    assert "DPI偏低" in summary_draft.findings


def test_generate_candidate_slides_marks_missing_data():
    templates = [
        GPDDContentTemplate(
            content_template_id="C-14",
            name="估值复核页",
            report_section="投资情况",
            required_data_objects=["ValuationRecord"],
            recommended_layout_types=["table"],
        ),
    ]
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name="测试",
        content_templates=templates,
        funds=[],
        projects=[],
        findings=[],
    )

    assert len(drafts) == 1
    assert "ValuationRecord" in drafts[0].missing_inputs
    assert drafts[0].suggested_decision == "建议补资料"
