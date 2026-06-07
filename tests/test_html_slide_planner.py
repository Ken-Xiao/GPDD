from gpdd_os.html_slide_planner import plan_slides
from gpdd_os.report_models import EvidenceRef, ReportModule, ReportSection


def _module(module_id: str, module_type: str, facts: list[str]) -> ReportModule:
    return ReportModule(
        module_id=module_id,
        section_id="S3",
        module_type=module_type,
        title=f"模块 {module_id}",
        claim="部分基金 DPI 仍处于较低水平，退出节奏仍需持续核验",
        facts=facts,
        evidence_refs=[EvidenceRef("E-001", "fund_project_records.json", "funds", "基金记录")],
        source_files=["fund_project_records.json"],
        include_rule="recommended_include",
    )


def test_plan_slides_single_module():
    section = ReportSection(
        section_id="S3",
        section_name="目标基金管理人投资情况",
        section_order=3,
        modules=[_module("M-001", "fund_performance", ["事实1", "事实2"])],
    )
    slides = plan_slides(project_id="P1", sections=[section])
    assert len(slides) == 1
    assert slides[0]["overflow_status"] == "fit"


def test_plan_slides_splits_overloaded_modules():
    section = ReportSection(
        section_id="S3",
        section_name="目标基金管理人投资情况",
        section_order=3,
        modules=[
            _module("M-001", "fund_performance", [f"基金事实 {i}" for i in range(14)]),
            _module("M-002", "risk_finding", ["低 DPI 风险", "退出进度需核验"]),
        ],
    )
    slides = plan_slides(project_id="P1", sections=[section])
    assert len(slides) >= 3  # M-001 splits into 2-3, M-002 is 1
    split_slides = [s for s in slides if s["overflow_status"] == "split"]
    assert len(split_slides) >= 2
    assert all(s["source_note"].startswith("数据来源：") for s in slides)
    assert all(s["visual_template_id"] for s in slides)
