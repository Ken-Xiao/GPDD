from dataclasses import asdict

from gpdd_os.report_models import (
    EvidenceRef,
    ModuleReview,
    ReportModule,
    ReportSection,
    ReportSlideDraft,
    ReportSlideReview,
    ReportManifest,
    SlideModule,
)


def test_report_models_are_jsonable():
    evidence = EvidenceRef(
        evidence_id="E-001",
        source_file="fund_project_records.json",
        source_pointer="funds[0]",
        description="基金业绩抽取结果",
        confidence=0.92,
    )
    module = ReportModule(
        module_id="M-001",
        section_id="S4",
        module_type="fund_performance",
        title="在管基金业绩概览",
        claim="部分基金 DPI 仍处于较低水平",
        facts=["共识别 2 只基金"],
        metrics={"fund_count": 2},
        findings=["低 DPI 需关注"],
        evidence_refs=[evidence],
        source_files=["fund_project_records.json"],
        confidence=0.9,
        include_rule="recommended_include",
        review_status="module_pending",
    )
    section = ReportSection(
        section_id="S4",
        section_name="目标基金管理人投资情况",
        section_order=4,
        required_modules=["fund_performance"],
        optional_modules=["project_portfolio"],
        modules=[module],
    )
    slide_module = SlideModule(
        module_id="M-001",
        module_type="fund_performance",
        title="在管基金业绩概览",
        content=["共识别 2 只基金"],
        evidence_refs=["E-001"],
        review_status="module_pending",
        include_in_final=False,
    )
    slide = ReportSlideDraft(
        slide_id="SL-001",
        project_id="P1",
        section_id="S4",
        slide_order=1,
        visual_template_id="gpdd_table_page",
        title="部分基金 DPI 仍处于较低水平，退出节奏仍需持续核验",
        takeaway="基于现有资料，基金退出和估值兑现仍是后续核验重点。",
        modules=[slide_module],
        evidence_refs=["E-001"],
        source_note="数据来源：项目资料室 · RSM 测算",
    )
    slide_review = ReportSlideReview(slide_id="SL-001", reviewer="reviewer", decision="approved_for_final", include_in_final=True)
    module_review = ModuleReview(slide_id="SL-001", module_id="M-001", reviewer="reviewer", decision="module_approved", include_in_final=True)
    manifest = ReportManifest(project_id="P1", report_version="v1", slides=["SL-001"])

    payload = asdict(section)
    assert payload["modules"][0]["evidence_refs"][0]["evidence_id"] == "E-001"
    assert asdict(slide)["modules"][0]["module_id"] == "M-001"
    assert asdict(slide_review)["decision"] == "approved_for_final"
    assert asdict(module_review)["decision"] == "module_approved"
    assert asdict(manifest)["slides"] == ["SL-001"]
