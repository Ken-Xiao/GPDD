from __future__ import annotations

import json
import time
import traceback
from dataclasses import asdict
from pathlib import Path
from typing import Any

from gpdd_os.project_store import (
    load_project,
    update_pipeline_status,
    get_project_path,
)
from gpdd_os.models import StepSummary


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def _read_json(path: Path) -> Any:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _track_error(summary: StepSummary, file_path: str, error: Exception) -> None:
    """Track an error in the step summary."""
    summary.failed += 1
    summary.errors.append({
        "file": file_path,
        "error": str(error),
        "type": type(error).__name__,
        "traceback": traceback.format_exc(),
    })


# --- Step implementations ---

def _step_scan(root: Path, project_id: str) -> None:
    from gpdd_os.file_layer import scan_data_room, match_ppc_items

    project = load_project(root, project_id)
    data_room = Path(project["data_room_path"])
    inv_dir = get_project_path(root, project_id, "inventory")

    summary = StepSummary(step="scan")
    summary.total_items = 0

    records = scan_data_room(data_room)
    _write_json(inv_dir / "file_inventory.json", [asdict(r) for r in records])

    # PPC matching (best effort)
    try:
        import openpyxl
        ppc_items: list[str] = []
        for record in records:
            summary.total_items += 1
            if record.file_bucket == "PPC与资料需求清单" and record.extension == ".xlsx":
                wb_path = data_room / record.relative_path
                if wb_path.exists():
                    try:
                        wb = openpyxl.load_workbook(str(wb_path), read_only=True, data_only=True)
                        sheet = wb.worksheets[0]
                        for row in sheet.iter_rows(values_only=True):
                            for val in row:
                                if isinstance(val, str) and 2 <= len(val.strip()) <= 80:
                                    ppc_items.append(val.strip())
                        wb.close()
                        summary.succeeded += 1
                    except Exception as e:
                        _track_error(summary, record.relative_path, e)
            else:
                summary.skipped += 1
        if ppc_items:
            _write_json(inv_dir / "ppc_match.json", match_ppc_items(ppc_items, records))
    except Exception as e:
        summary.warnings.append(f"PPC matching failed: {str(e)}")

    _write_json(inv_dir / "scan_summary.json", asdict(summary))


def _step_extract(root: Path, project_id: str) -> None:
    from gpdd_os.excel_extractors import extract_workbook_summary, extract_fund_and_project_records, extract_financial_statements
    from gpdd_os.ppt_extractors import extract_slide_texts, infer_sections_from_slide_texts
    from gpdd_os.models import FundRecord, ProjectRecord, BalanceSheetRecord, IncomeStatementRecord, CashFlowRecord

    project = load_project(root, project_id)
    data_room = Path(project["data_room_path"])
    ext_dir = get_project_path(root, project_id, "extracted")

    funds: list[FundRecord] = []
    projects: list[ProjectRecord] = []
    balance_sheets: list[BalanceSheetRecord] = []
    income_statements: list[IncomeStatementRecord] = []
    cash_flows: list[CashFlowRecord] = []
    summaries: list[dict] = []

    summary = StepSummary(step="extract")

    for path in sorted(data_room.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        rel = path.relative_to(data_room).as_posix()

        if suffix == ".xlsx":
            summary.total_items += 1

            # Extract workbook summary
            try:
                s = extract_workbook_summary(path)
                summaries.append({"relative_path": rel, **s})
            except Exception as e:
                _track_error(summary, rel, e)

            # Extract fund and project records
            try:
                f, p = extract_fund_and_project_records(path)
                funds.extend(f)
                projects.extend(p)
                summary.succeeded += 1
            except Exception as e:
                _track_error(summary, rel, e)

            # Extract financial statements
            try:
                bs, isr, cf = extract_financial_statements(path)
                balance_sheets.extend(bs)
                income_statements.extend(isr)
                cash_flows.extend(cf)
            except Exception as e:
                _track_error(summary, rel, e)

    _write_json(ext_dir / "fund_records.json", [asdict(f) for f in funds])
    _write_json(ext_dir / "project_records.json", [asdict(p) for p in projects])
    _write_json(ext_dir / "balance_sheets.json", [asdict(r) for r in balance_sheets])
    _write_json(ext_dir / "income_statements.json", [asdict(r) for r in income_statements])
    _write_json(ext_dir / "cash_flows.json", [asdict(r) for r in cash_flows])
    _write_json(ext_dir / "workbook_summaries.json", summaries)

    # Also write combined for backward compat
    _write_json(ext_dir / "fund_project_records.json", {
        "funds": [asdict(f) for f in funds],
        "projects": [asdict(p) for p in projects],
    })

    _write_json(ext_dir / "extract_summary.json", asdict(summary))


def _load_funds(root: Path, project_id: str) -> list:
    from gpdd_os.models import FundRecord
    data = _read_json(get_project_path(root, project_id, "extracted") / "fund_records.json")
    if not data:
        return []
    return [FundRecord(**item) for item in data if isinstance(item, dict) and item.get("fund_name")]


def _load_projects(root: Path, project_id: str) -> list:
    from gpdd_os.models import ProjectRecord
    data = _read_json(get_project_path(root, project_id, "extracted") / "project_records.json")
    if not data:
        return []
    return [ProjectRecord(**item) for item in data if isinstance(item, dict) and item.get("project_name")]


def _step_calculate(root: Path, project_id: str) -> None:
    from gpdd_os.calculations import calculate_dpi, calculate_tvpi, calculate_moc

    funds = _load_funds(root, project_id)
    calc_dir = get_project_path(root, project_id, "calculations")

    results = []
    for fund in funds:
        entry: dict[str, Any] = {"fund_name": fund.fund_name}
        if fund.paid_in_capital and fund.distributed_amount is not None:
            entry["dpi"] = calculate_dpi(fund.paid_in_capital, fund.distributed_amount)
        if fund.paid_in_capital and fund.distributed_amount is not None and fund.nav is not None:
            entry["tvpi"] = calculate_tvpi(fund.paid_in_capital, fund.distributed_amount, fund.nav)
        if fund.invested_amount and fund.distributed_amount is not None and fund.nav is not None:
            invested = abs(fund.invested_amount)
            if invested > 0:
                entry["moc"] = calculate_moc(invested, fund.distributed_amount, fund.nav)
        results.append(entry)

    _write_json(calc_dir / "fund_performance.json", results)


def _step_validate(root: Path, project_id: str) -> None:
    from gpdd_os.validators import run_all_validations

    funds = _load_funds(root, project_id)
    projects = _load_projects(root, project_id)
    calc_dir = get_project_path(root, project_id, "calculations")

    issues = run_all_validations(funds, projects)
    _write_json(calc_dir / "validation_report.json", [asdict(i) for i in issues])


def _step_findings(root: Path, project_id: str) -> None:
    from gpdd_os.report_builder import build_initial_findings

    funds = _load_funds(root, project_id)
    projects = _load_projects(root, project_id)
    findings_dir = get_project_path(root, project_id, "findings")

    findings = build_initial_findings(funds=funds, projects=projects)
    _write_json(findings_dir / "findings.json", [asdict(f) for f in findings])


def _step_middleware(root: Path, project_id: str) -> None:
    from gpdd_os.report_middleware import build_report_middleware
    from gpdd_os.models import FindingRecord

    funds = _load_funds(root, project_id)
    projects = _load_projects(root, project_id)

    # Load findings
    findings_data = _read_json(get_project_path(root, project_id, "findings") / "findings.json")
    findings = []
    if findings_data:
        findings = [FindingRecord(**f) for f in findings_data if isinstance(f, dict)]

    sections = build_report_middleware(funds=funds, projects=projects, findings=findings)

    report_dir = get_project_path(root, project_id, "report")
    _write_json(report_dir / "report_sections.json", [asdict(s) for s in sections])


def _step_plan_slides(root: Path, project_id: str) -> None:
    from gpdd_os.report_models import ReportSection, ReportModule, EvidenceRef
    from gpdd_os.html_slide_planner import plan_slides

    project = load_project(root, project_id)
    report_dir = get_project_path(root, project_id, "report")
    slides_dir = get_project_path(root, project_id, "slides")
    inv_dir = get_project_path(root, project_id, "inventory")
    ext_dir = get_project_path(root, project_id, "extracted")
    findings_dir = get_project_path(root, project_id, "findings")

    # Load report sections for section name lookup and backward compat
    sections_data = _read_json(report_dir / "report_sections.json") or []
    sections = []
    for sd in sections_data:
        modules = []
        for md in sd.get("modules", []):
            evidence_refs = [EvidenceRef(**e) for e in md.get("evidence_refs", [])]
            modules.append(ReportModule(
                module_id=md["module_id"],
                section_id=md["section_id"],
                module_type=md["module_type"],
                title=md["title"],
                claim=md["claim"],
                facts=md.get("facts", []),
                metrics=md.get("metrics", {}),
                findings=md.get("findings", []),
                evidence_refs=evidence_refs,
                source_files=md.get("source_files", []),
                confidence=md.get("confidence", 1.0),
                include_rule=md.get("include_rule", "review_required"),
            ))
        sections.append(ReportSection(
            section_id=sd["section_id"],
            section_name=sd["section_name"],
            section_order=sd["section_order"],
            modules=modules,
        ))

    # Collect ALL data sources for template-driven slide planning
    data_sources = {
        "funds": _read_json(ext_dir / "fund_records.json") or [],
        "projects": _read_json(ext_dir / "project_records.json") or [],
        "findings": _read_json(findings_dir / "findings.json") or [],
        "financials": {
            "balance_sheets": _read_json(ext_dir / "balance_sheets.json") or [],
            "income_statements": _read_json(ext_dir / "income_statements.json") or [],
            "cash_flows": _read_json(ext_dir / "cash_flows.json") or [],
        },
        "files": _read_json(inv_dir / "file_inventory.json") or [],
        "project_meta": {
            "project_name": project.get("project_name", ""),
            "client_name": project.get("client_name", ""),
            "target_manager": project.get("target_manager", ""),
            "report_date": (project.get("created_at") or "")[:10],
        },
    }

    slide_plans = plan_slides(
        project_id=project_id,
        sections=sections,
        data_sources=data_sources,
        project_name=project.get("project_name", ""),
    )
    _write_json(slides_dir / "slide_plans.json", slide_plans)

    # Render each slide to standalone HTML with layout-specific RSM templates
    try:
        from gpdd_os.rsm_html_renderer import render_slides
        render_slides(slide_plans, output_dir=slides_dir, project_name=project.get("project_name", ""))
    except Exception as e:
        import sys
        print(f"Warning: HTML slide rendering failed: {e}", file=sys.stderr)


def _step_templates(root: Path, project_id: str) -> None:
    from gpdd_os.ppt_extractors import extract_slide_texts
    from gpdd_os.content_template_extractor import extract_content_templates_from_slides

    project = load_project(root, project_id)
    tpl_dir = get_project_path(root, project_id, "templates")

    summary = StepSummary(step="templates")

    # Extract content templates from sample reports
    all_slides: list[dict] = []
    sample_reports = project.get("sample_report_paths", [])
    summary.total_items = len(sample_reports) + (1 if project.get("visual_ref_path") else 0)

    for report_path_str in sample_reports:
        report_path = Path(report_path_str)
        if report_path.exists():
            try:
                slides = extract_slide_texts(report_path)
                all_slides.extend(slides)
                summary.succeeded += 1
            except Exception as e:
                _track_error(summary, str(report_path), e)
        else:
            summary.skipped += 1

    if all_slides:
        templates = extract_content_templates_from_slides(all_slides)
        _write_json(tpl_dir / "content_templates.json", [asdict(t) for t in templates])

    # Extract visual theme from reference PPT
    visual_ref = project.get("visual_ref_path", "")
    if visual_ref and Path(visual_ref).exists():
        try:
            from gpdd_os.visual_theme_extractor import extract_visual_theme
            from gpdd_os.layout_extractor import extract_layout_templates
            theme = extract_visual_theme(Path(visual_ref))
            _write_json(tpl_dir / "visual_theme.json", asdict(theme))
            layouts = extract_layout_templates(Path(visual_ref))
            _write_json(tpl_dir / "layout_templates.json", [asdict(l) for l in layouts])
            summary.succeeded += 1
        except Exception as e:
            _track_error(summary, visual_ref, e)
    else:
        if visual_ref:
            summary.skipped += 1

    _write_json(tpl_dir / "templates_summary.json", asdict(summary))


def _step_slides(root: Path, project_id: str) -> None:
    from gpdd_os.slide_generator import generate_candidate_slides
    from gpdd_os.review_persistence import save_slide_drafts
    from gpdd_os.review_models import GPDDContentTemplate

    project = load_project(root, project_id)
    review_dir = get_project_path(root, project_id, "review")
    tpl_dir = get_project_path(root, project_id, "templates")

    funds = _load_funds(root, project_id)
    projects = _load_projects(root, project_id)

    # Load findings
    from gpdd_os.models import FindingRecord
    findings_data = _read_json(get_project_path(root, project_id, "findings") / "findings.json")
    findings = [FindingRecord(**f) for f in (findings_data or [])] if findings_data else []

    # Load content templates
    ct_data = _read_json(tpl_dir / "content_templates.json")
    content_templates = [GPDDContentTemplate(**t) for t in (ct_data or [])] if ct_data else []

    if not content_templates:
        # Use default templates
        from gpdd_os.content_template_extractor import GPDD_PAGE_TYPES
        content_templates = [
            GPDDContentTemplate(
                content_template_id=f"C-{i+1}",
                name=pt["name"],
                report_section=pt["section"],
                recommended_layout_types=[pt["layout"]],
                default_title_pattern=pt["name"].replace("页", ""),
            )
            for i, pt in enumerate(GPDD_PAGE_TYPES)
        ]

    drafts = generate_candidate_slides(
        project_id=project_id,
        project_name=project.get("project_name", ""),
        content_templates=content_templates,
        funds=funds,
        projects=projects,
        findings=findings,
    )
    save_slide_drafts(drafts, review_dir / "slide_drafts.json")


def _step_workbench(root: Path, project_id: str) -> None:
    from gpdd_os.review_models import VisualTheme
    from gpdd_os.review_persistence import load_slide_drafts
    from gpdd_os.review_workbench import generate_review_html

    project = load_project(root, project_id)
    review_dir = get_project_path(root, project_id, "review")
    tpl_dir = get_project_path(root, project_id, "templates")
    exports_dir = get_project_path(root, project_id, "exports")

    # Load visual theme
    theme_data = _read_json(tpl_dir / "visual_theme.json")
    if theme_data:
        theme = VisualTheme(**theme_data)
    else:
        theme = VisualTheme(
            theme_id="T-default", name="默认主题",
            source_ppt_path="", slide_width=12192000, slide_height=6858000,
            primary_font="Noto Sans SC",
            palette={"深蓝": "00153D", "亮蓝": "009CDE"},
        )

    # Load drafts
    drafts_path = review_dir / "slide_drafts.json"
    if drafts_path.exists():
        drafts = load_slide_drafts(drafts_path)
    else:
        drafts = []

    html = generate_review_html(
        project_name=project.get("project_name", ""),
        theme=theme,
        drafts=drafts,
    )
    (exports_dir / "review_workbench.html").write_text(html, encoding="utf-8")


def _step_export(root: Path, project_id: str) -> None:
    from gpdd_os.report_builder import build_report_outline

    exports_dir = get_project_path(root, project_id, "exports")
    funds = _load_funds(root, project_id)
    projects = _load_projects(root, project_id)

    from gpdd_os.report_builder import build_initial_findings
    sections = build_report_outline()
    findings = build_initial_findings(funds=funds, projects=projects)

    lines = ["# GP 尽调报告骨架", ""]
    for section in sections:
        lines.extend([f"## {section.title}", ""])
        if section.title == "报告摘要" and findings:
            lines.append("### 系统发现")
            lines.append("")
            for f in findings:
                lines.append(f"- {f.title}（{f.risk_level}）：{f.basis}")
            lines.append("")
        else:
            lines.append("- 待填充。")
            lines.append("")

    (exports_dir / "report_outline.md").write_text("\n".join(lines), encoding="utf-8")


# --- Dispatcher ---

STEP_FUNCS = {
    "scan": _step_scan,
    "extract": _step_extract,
    "calculate": _step_calculate,
    "validate": _step_validate,
    "findings": _step_findings,
    "middleware": _step_middleware,
    "templates": _step_templates,
    "slides": _step_slides,
    "plan_slides": _step_plan_slides,
    "workbench": _step_workbench,
    "export": _step_export,
}


def run_step(root: Path, project_id: str, step: str) -> None:
    if step not in STEP_FUNCS:
        raise ValueError(f"Unknown step: {step}")
    update_pipeline_status(root, project_id, step, "in_progress")
    start = time.time()
    try:
        STEP_FUNCS[step](root, project_id)
        update_pipeline_status(root, project_id, step, "completed")
    except Exception as exc:
        update_pipeline_status(root, project_id, step, f"failed: {exc}")
        raise
    finally:
        duration = time.time() - start
        # Log timing info if needed
        import sys
        print(f"Step {step} completed in {duration:.2f}s", file=sys.stderr)


def run_all(root: Path, project_id: str, skip_on_error: bool = True) -> None:
    from gpdd_os.project_store import PIPELINE_STEPS
    for step in PIPELINE_STEPS:
        try:
            run_step(root, project_id, step)
        except Exception:
            if not skip_on_error:
                raise
