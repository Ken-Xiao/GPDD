from __future__ import annotations

from dataclasses import asdict, is_dataclass
import json
from pathlib import Path
from typing import Any

from gpdd_os.assessment_engine import assess_page_inputs
from gpdd_os.online_workbench import render_online_workbench
from gpdd_os.ppt_page_renderer import write_slide_page
from gpdd_os.report_models import FinalReportManifest, SlideModule, SlidePage
from gpdd_os.template_registry import get_default_binding_rules, get_default_content_templates


def run_online_report_workflow(
    project_id: str,
    project_name: str,
    output_dir: Path,
    records: dict[str, object],
) -> dict[str, object]:
    """Run assessment, page rendering, workbench generation, and JSON persistence."""
    output_dir.mkdir(parents=True, exist_ok=True)
    slides_dir = output_dir / "slides"

    templates = get_default_content_templates()
    binding_rules = get_default_binding_rules()
    bindings_by_template = {rule.content_template_id: rule for rule in binding_rules}

    pages: list[SlidePage] = []
    assessments = []
    for index, template in enumerate(templates, start=1):
        binding = bindings_by_template.get(template.template_id)
        if binding is None:
            continue

        page_id = f"P-{index:03d}"
        assessment = assess_page_inputs(page_id=page_id, template=template, binding=binding, records=records)
        assessments.append(assessment)
        if assessment.assessment_status == "blocked":
            continue

        page = SlidePage(
            page_id=page_id,
            project_id=project_id,
            section_id=template.section_id,
            title=_title_for_template(template.template_id, records),
            visual_template_id="VT-rsm-default",
            content_template_id=template.template_id,
            modules=_modules_for_template(template.template_id, records),
            assessment=assessment,
            html_path=f"slides/{page_id}/index.html",
        )
        write_slide_page(page, slides_dir, project_name)
        pages.append(page)

    comments: list[object] = []
    proposals: list[object] = []
    manifest = FinalReportManifest(
        project_id=project_id,
        report_version="online-preview-v1",
        slides=[page.page_id for page in pages],
    )

    _write_json(output_dir / "pages.json", pages)
    _write_json(output_dir / "assessments.json", assessments)
    _write_json(output_dir / "comments.json", comments)
    _write_json(output_dir / "revision_proposals.json", proposals)
    _write_json(output_dir / "final_report_manifest.json", manifest)
    (output_dir / "online_workbench.html").write_text(
        render_online_workbench(project_name, pages, comments, proposals),
        encoding="utf-8",
    )

    return {
        "pages": [_to_jsonable(page) for page in pages],
        "assessments": [_to_jsonable(assessment) for assessment in assessments],
        "comments": comments,
        "revision_proposals": proposals,
        "manifest": _to_jsonable(manifest),
    }


def _modules_for_template(template_id: str, records: dict[str, object]) -> list[SlideModule]:
    if template_id == "CT-fund-performance":
        funds = records.get("funds") if isinstance(records, dict) else []
        fund_lines = [
            f"{fund.fund_name}：实缴 {fund.paid_in_capital or 0:.2f}，分配 {fund.distributed_amount or 0:.2f}"
            for fund in funds
            if getattr(fund, "fund_name", "")
        ]
        return [
            SlideModule("M-title", "title", "标题", [_title_for_template(template_id, records)]),
            SlideModule("M-fund-table", "fund_table", "基金业绩表", fund_lines or ["暂无可用基金业绩数据"]),
        ]
    return [SlideModule("M-placeholder", "takeaway", "资料评估", ["该页需补充结构化资料后生成"])]


def _title_for_template(template_id: str, records: dict[str, object]) -> str:
    if template_id == "CT-fund-performance":
        funds = records.get("funds") if isinstance(records, dict) else []
        fund_count = len(funds) if isinstance(funds, list) else 0
        return f"基于现有资料，已识别 {fund_count} 只基金的实缴与分配信息"
    if template_id == "CT-project-portfolio":
        return "基于现有资料，项目投资组合情况需结合底层明细持续核验"
    if template_id == "CT-risk-finding":
        return "基于现有资料，风险发现需保持证据链可追溯"
    return "基于现有资料，形成候选报告页"


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(_to_jsonable(payload), ensure_ascii=False, indent=2), encoding="utf-8")


def _to_jsonable(value: object) -> object:
    if is_dataclass(value) and not isinstance(value, type):
        return _to_jsonable(asdict(value))
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, dict):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    return value
