from dataclasses import asdict

from gpdd_os.report_models import (
    AppliedRevision,
    Comment,
    ContentTemplate,
    DataBindingRule,
    EvidenceAssessment,
    ModuleAssessment,
    PageAssessment,
    PageRenderSnapshot,
    RevisionProposal,
    SlideModule,
    SlidePage,
    VisualTemplate,
)


def test_online_ppt_workflow_models_are_jsonable():
    visual = VisualTemplate(
        template_id="VT-rsm-default",
        name="RSM默认财务尽调页",
        visual_profile="rsm-insurance-results",
        canvas_width=1920,
        canvas_height=1080,
        template_family="gpdd_chart_card",
    )
    content = ContentTemplate(
        template_id="CT-fund-performance",
        name="基金业绩页",
        section_id="S4",
        module_types=["title", "takeaway", "fund_table", "source_note"],
    )
    binding = DataBindingRule(
        binding_id="BR-fund-performance",
        content_template_id="CT-fund-performance",
        required_inputs=["fund_name", "paid_in_capital", "distributed_amount"],
        optional_inputs=["nav", "tvpi"],
        evidence_types=["fund_operation_report", "calculation"],
    )
    evidence = EvidenceAssessment(
        evidence_id="EA-001",
        claim_id="C-001",
        claim_text="部分基金 DPI 处于较低水平",
        source_file="fund_project_records.json",
        source_pointer="funds[0]",
        source_type="calculation",
        evidence_strength="medium",
        language_guidance="使用审慎表达",
    )
    module_assessment = ModuleAssessment(
        module_id="M-title",
        module_type="title",
        required_fields=["claim_text"],
        available_fields=["claim_text"],
        assessment_status="ready",
        evidence_status="supported",
        language_risk="low",
    )
    page_assessment = PageAssessment(
        page_id="P-001",
        template_id="CT-fund-performance",
        section_id="S4",
        required_inputs=["fund_name", "paid_in_capital"],
        available_inputs=["fund_name", "paid_in_capital"],
        missing_inputs=[],
        assessment_status="ready",
        module_assessments=[module_assessment],
        evidence_assessments=[evidence],
    )
    slide_page = SlidePage(
        page_id="P-001",
        project_id="project-001",
        section_id="S4",
        title="基于现有资料，部分基金 DPI 处于较低水平，退出节奏仍需持续核验",
        visual_template_id="VT-rsm-default",
        content_template_id="CT-fund-performance",
        modules=[SlideModule("M-title", "title", "标题", ["基于现有资料，部分基金 DPI 处于较低水平"])],
        assessment=page_assessment,
        html_path="slides/P-001/index.html",
    )
    comment = Comment(
        comment_id="CM-001",
        page_id="P-001",
        target_type="title",
        target_id="M-title",
        comment_text="标题太武断，改得审慎一点",
        commenter="项目经理",
    )
    proposal = RevisionProposal(
        proposal_id="RP-001",
        comment_id="CM-001",
        page_id="P-001",
        target_type="title",
        target_id="M-title",
        original_text="部分基金 DPI 处于较低水平",
        proposed_text="基于现有资料，部分基金 DPI 处于较低水平",
        revision_reason="降低判断强度",
        evidence_impact="不改变事实，仅调整语气",
        language_impact="审慎表达",
    )
    applied = AppliedRevision(
        revision_id="AR-001",
        proposal_id="RP-001",
        applied_by="项目经理",
        affected_page_id="P-001",
        before_snapshot={"title": proposal.original_text},
        after_snapshot={"title": proposal.proposed_text},
    )
    snapshot = PageRenderSnapshot(page_id="P-001", html_path="slides/P-001/index.html", render_status="rendered")

    assert asdict(visual)["canvas_width"] == 1920
    assert asdict(content)["module_types"][0] == "title"
    assert asdict(binding)["required_inputs"][0] == "fund_name"
    assert asdict(slide_page)["assessment"]["assessment_status"] == "ready"
    assert asdict(comment)["status"] == "pending"
    assert asdict(proposal)["status"] == "proposed"
    assert asdict(applied)["affected_page_id"] == "P-001"
    assert asdict(snapshot)["render_status"] == "rendered"
