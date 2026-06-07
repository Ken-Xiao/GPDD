from __future__ import annotations

from gpdd_os.models import FindingRecord, FundRecord, ProjectRecord
from gpdd_os.review_models import GPDDContentTemplate, SlideDraft


# Data objects available in Phase 1
AVAILABLE_DATA_OBJECTS = {"FundRecord", "ProjectRecord", "FindingRecord", "FileRecord"}


def _build_fund_table(funds: list[FundRecord]) -> list[list[str]]:
    header = ["基金名称", "认缴规模", "实缴金额", "已分配", "NAV"]
    rows = [header]
    for f in funds:
        rows.append([
            f.fund_name,
            str(f.committed_capital or "-"),
            str(f.paid_in_capital or "-"),
            str(f.distributed_amount or "-"),
            str(f.nav or "-"),
        ])
    return rows


def _build_project_table(projects: list[ProjectRecord]) -> list[list[str]]:
    header = ["所属基金", "项目名称", "投资金额", "最新账面价值"]
    rows = [header]
    for p in projects:
        rows.append([
            p.fund_name,
            p.project_name,
            str(p.investment_amount or "-"),
            str(p.latest_value or "-"),
        ])
    return rows


def generate_candidate_slides(
    project_id: str,
    project_name: str,
    content_templates: list[GPDDContentTemplate],
    funds: list[FundRecord],
    projects: list[ProjectRecord],
    findings: list[FindingRecord],
) -> list[SlideDraft]:
    drafts: list[SlideDraft] = []
    counter = 0

    for template in content_templates:
        counter += 1
        slide_id = f"SD-{counter:03d}"

        # Check for missing data
        missing = [
            obj for obj in template.required_data_objects
            if obj not in AVAILABLE_DATA_OBJECTS
        ]
        # Check for empty available data
        data_available = True
        for obj in template.required_data_objects:
            if obj == "FundRecord" and not funds:
                missing.append("FundRecord(空)")
                data_available = False
            elif obj == "ProjectRecord" and not projects:
                missing.append("ProjectRecord(空)")
                data_available = False

        # Build content based on template type
        title = template.default_title_pattern or template.name.replace("页", "")
        body_blocks: list[str] = []
        tables: list[list[list[str]]] = []
        slide_findings: list[str] = []
        evidence_refs: list[str] = []

        if template.name == "封面页":
            title = f"{project_name} 财务尽职调查报告"
            body_blocks = ["[系统生成封面]"]

        elif template.name == "报告摘要页":
            related = [f for f in findings if f.related_section in ("报告摘要", template.report_section)]
            if not related:
                related = findings  # All findings go to summary
            slide_findings = [f.title for f in related]
            body_blocks = [f"共发现 {len(related)} 项系统识别风险" if related else "暂无系统风险发现"]
            evidence_refs = ["fund_project_records.json"]

        elif template.name == "在管基金概览页" and funds:
            tables = [_build_fund_table(funds)]
            body_blocks = [f"共 {len(funds)} 只在管基金"]
            evidence_refs = ["fund_project_records.json"]

        elif template.name == "项目投资情况页" and projects:
            tables = [_build_project_table(projects)]
            body_blocks = [f"共 {len(projects)} 个投资项目"]
            evidence_refs = ["fund_project_records.json"]

        elif template.name in ("基金业绩复算页",) and funds:
            body_blocks = [f"基金业绩复算，共 {len(funds)} 只基金"]
            evidence_refs = ["fund_project_records.json", "calculations"]

        else:
            if not data_available or missing:
                body_blocks = ["[待补充数据后生成]"]
            else:
                body_blocks = [f"[{template.name}内容待生成]"]

        # Determine suggested decision
        if missing:
            suggested_decision = "建议补资料"
        elif not body_blocks or body_blocks == ["[待补充数据后生成]"]:
            suggested_decision = "建议人工判断"
        elif template.name in ("封面页", "目录页"):
            suggested_decision = "建议加入"
        else:
            suggested_decision = "建议加入"

        layout_type = template.recommended_layout_types[0] if template.recommended_layout_types else "content"

        drafts.append(
            SlideDraft(
                slide_id=slide_id,
                project_id=project_id,
                section_id=template.report_section,
                content_template_id=template.content_template_id,
                layout_id=f"L-{layout_type}",
                title=title,
                body_blocks=body_blocks,
                tables=tables,
                findings=slide_findings,
                evidence_refs=evidence_refs,
                missing_inputs=missing,
                generation_reason=f"系统根据内容模板 {template.name} 自动生成",
                suggested_decision=suggested_decision,
                review_status="待审核",
            )
        )

    return drafts
