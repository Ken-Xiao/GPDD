from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import openpyxl

from gpdd_os.excel_extractors import extract_fund_and_project_records, extract_workbook_summary
from gpdd_os.file_layer import match_ppc_items, scan_data_room
from gpdd_os.models import FundRecord
from gpdd_os.ppt_extractors import extract_slide_texts, infer_sections_from_slide_texts
from gpdd_os.report_builder import build_initial_findings, build_report_outline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GPDD Phase 1 prototype")
    subparsers = parser.add_subparsers(dest="command")

    scan_parser = subparsers.add_parser("scan", help="盘点资料包并输出文件清单")
    scan_parser.add_argument("data_room", type=Path)
    scan_parser.add_argument("--output", type=Path, required=True)

    extract_parser = subparsers.add_parser("extract", help="抽取 Excel/PPT 结构化信息")
    extract_parser.add_argument("data_room", type=Path)
    extract_parser.add_argument("--output", type=Path, required=True)

    report_parser = subparsers.add_parser("build-report", help="生成报告骨架")
    report_parser.add_argument("--output", type=Path, required=True)

    online_parser = subparsers.add_parser("online-report", help="生成在线PPT审校工作流")
    online_parser.add_argument("--project-id", type=str, required=True)
    online_parser.add_argument("--project-name", type=str, required=True)
    online_parser.add_argument("--output", type=Path, required=True)

    review_parser = subparsers.add_parser("review-bench", help="生成 PPT 审核工作台")
    review_parser.add_argument("--project-name", type=str, required=True, help="项目名称")
    review_parser.add_argument("--visual-ref", type=Path, required=True, help="视觉参考 PPT 路径")
    review_parser.add_argument("--sample-reports", type=Path, nargs="+", required=True, help="GPDD 样本报告 PPT 路径")
    review_parser.add_argument("--output", type=Path, required=True, help="输出目录")

    # --- v2 commands ---
    init_parser = subparsers.add_parser("init", help="创建新项目")
    init_parser.add_argument("--project-id", type=str, required=True)
    init_parser.add_argument("--project-name", type=str, required=True)
    init_parser.add_argument("--target-manager", type=str, required=True)
    init_parser.add_argument("--data-room", type=Path, required=True)
    init_parser.add_argument("--projects-dir", type=Path, required=True)
    init_parser.add_argument("--visual-ref", type=Path, default=None)
    init_parser.add_argument("--sample-reports", type=Path, nargs="*", default=[])

    run_parser = subparsers.add_parser("run", help="执行项目工作流管线")
    run_parser.add_argument("--project", type=str, required=True)
    run_parser.add_argument("--projects-dir", type=Path, required=True)
    run_parser.add_argument("--step", type=str, default=None, help="执行单步（不指定则全流程）")

    status_parser = subparsers.add_parser("status", help="查看项目状态")
    status_parser.add_argument("--project", type=str, required=True)
    status_parser.add_argument("--projects-dir", type=Path, required=True)

    wb_parser = subparsers.add_parser("workbench", help="生成统一 HTML 工作台")
    wb_parser.add_argument("--project", type=str, required=True)
    wb_parser.add_argument("--projects-dir", type=Path, required=True)

    return parser


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_to_jsonable(payload), ensure_ascii=False, indent=2), encoding="utf-8")


def _to_jsonable(value: object) -> object:
    if is_dataclass(value) and not isinstance(value, type):
        return _to_jsonable(asdict(value))
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    return value


def _is_request_item(value: str) -> bool:
    text = value.strip()
    if not (2 <= len(text) <= 80):
        return False
    title_words = {
        "序号",
        "编号",
        "资料需求",
        "资料清单",
        "资料名称",
        "文件名称",
        "备注",
        "状态",
        "类别",
        "PPC",
    }
    if text in title_words:
        return False
    return any("\u4e00" <= char <= "\u9fff" for char in text)


def _extract_ppc_request_items(path: Path) -> list[str]:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["资料需求"] if "资料需求" in workbook.sheetnames else workbook.worksheets[0]
        items: list[str] = []
        seen: set[str] = set()
        for row in sheet.iter_rows(values_only=True):
            for value in row:
                if not isinstance(value, str):
                    continue
                text = value.strip()
                if _is_request_item(text) and text not in seen:
                    seen.add(text)
                    items.append(text)
        return items
    finally:
        workbook.close()


def _run_scan(data_room: Path, output: Path) -> int:
    records = scan_data_room(data_room)
    _write_json(output / "file_inventory.json", records)
    ppc_items: list[str] = []
    for record in records:
        if record.file_bucket != "PPC与资料需求清单" or record.extension != ".xlsx":
            continue
        try:
            ppc_items.extend(_extract_ppc_request_items(data_room / record.relative_path))
        except Exception:
            continue

    if ppc_items:
        _write_json(
            output / "ppc_match.json",
            {
                "状态": "已解析PPC清单",
                "资料需求项": ppc_items,
                "匹配结果": match_ppc_items(ppc_items, records),
            },
        )
    else:
        _write_json(output / "ppc_match.json", {"状态": "未找到可解析PPC清单", "匹配结果": {}})
    return 0


def _run_extract(data_room: Path, output: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    workbook_summaries: list[dict[str, object]] = []
    funds: list[FundRecord] = []
    projects: list[object] = []
    ppt_sections: list[dict[str, object]] = []
    unsupported_legacy_excels: list[dict[str, object]] = []

    for path in sorted(data_room.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        relative_path = path.relative_to(data_room).as_posix()
        if suffix == ".xlsx":
            try:
                summary = extract_workbook_summary(path)
                workbook_summaries.append({"relative_path": relative_path, **summary})
            except Exception as exc:
                workbook_summaries.append({"relative_path": relative_path, "解析状态": "失败", "错误": str(exc)})
            try:
                file_funds, file_projects = extract_fund_and_project_records(path)
                funds.extend(file_funds)
                projects.extend(file_projects)
            except Exception:
                continue
        elif suffix == ".pptx":
            try:
                slides = extract_slide_texts(path)
                sections = infer_sections_from_slide_texts(slides)
                ppt_sections.append(
                    {
                        "relative_path": relative_path,
                        "slides": slides,
                        "inferred_sections": sections,
                    }
                )
            except Exception as exc:
                ppt_sections.append({"relative_path": relative_path, "解析状态": "失败", "错误": str(exc)})
        elif suffix == ".xls":
            unsupported_legacy_excels.append(
                {
                    "relative_path": relative_path,
                    "说明": "第一期仅登记旧版 .xls 文件，暂不解析内容。",
                }
            )

    _write_json(output / "workbook_summaries.json", workbook_summaries)
    _write_json(output / "fund_project_records.json", {"funds": funds, "projects": projects})
    _write_json(output / "ppt_sections.json", ppt_sections)
    _write_json(output / "unsupported_legacy_excels.json", unsupported_legacy_excels)
    return 0


def _load_project_records(output: Path) -> list[Any]:
    from gpdd_os.models import ProjectRecord
    records_path = output / "fund_project_records.json"
    if not records_path.exists():
        return []
    payload = json.loads(records_path.read_text(encoding="utf-8"))
    projects_payload = payload.get("projects", []) if isinstance(payload, dict) else []
    projects: list[ProjectRecord] = []
    for item in projects_payload:
        if not isinstance(item, dict) or not item.get("project_name"):
            continue
        projects.append(ProjectRecord(
            fund_name=item.get("fund_name", ""),
            project_name=item["project_name"],
            investment_amount=item.get("investment_amount"),
            latest_value=item.get("latest_value"),
            distributed_amount=item.get("distributed_amount"),
        ))
    return projects


def _load_fund_records(output: Path) -> list[FundRecord]:
    records_path = output / "fund_project_records.json"
    if not records_path.exists():
        return []
    payload = json.loads(records_path.read_text(encoding="utf-8"))
    funds_payload = payload.get("funds", []) if isinstance(payload, dict) else []
    funds: list[FundRecord] = []
    for item in funds_payload:
        if not isinstance(item, dict) or not item.get("fund_name"):
            continue
        fields: dict[str, Any] = {
            key: item.get(key)
            for key in (
                "fund_name",
                "committed_capital",
                "paid_in_capital",
                "invested_amount",
                "distributed_amount",
                "nav",
            )
        }
        funds.append(FundRecord(**fields))
    return funds


def _run_build_report(output: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    sections = build_report_outline()
    findings = build_initial_findings(_load_fund_records(output))
    lines = ["# GP 尽调报告骨架", ""]
    for section in sections:
        lines.extend([f"## {section.title}", "", "- 待填充系统抽取事实、复算结果和人工确认发现。", ""])
        if section.title == "报告摘要":
            lines.extend(["### 初版系统发现", ""])
            if findings:
                for finding in findings:
                    lines.extend(
                        [
                            f"- {finding.title}（风险等级：{finding.risk_level}）",
                            f"  - 依据：{finding.basis}",
                            f"  - 建议：{finding.recommendation}",
                        ]
                    )
            else:
                lines.append("- 暂无系统发现")
            lines.append("")
    (output / "report_outline.md").write_text("\n".join(lines), encoding="utf-8")
    return 0


def _run_review_bench(project_name: str, visual_ref: Path, sample_reports: list[Path], output: Path) -> int:
    from gpdd_os.visual_theme_extractor import extract_visual_theme
    from gpdd_os.layout_extractor import extract_layout_templates
    from gpdd_os.content_template_extractor import extract_content_templates_from_slides
    from gpdd_os.slide_generator import generate_candidate_slides
    from gpdd_os.review_workbench import generate_review_html
    from gpdd_os.review_persistence import save_slide_drafts

    output.mkdir(parents=True, exist_ok=True)

    # Step 1: Extract visual theme
    theme = extract_visual_theme(visual_ref)
    _write_json(output / "visual_theme.json", theme)

    # Step 2: Extract layout templates
    layouts = extract_layout_templates(visual_ref)
    _write_json(output / "layout_templates.json", layouts)

    # Step 3: Extract content templates from sample reports
    all_slides: list[dict] = []
    for report_path in sample_reports:
        try:
            slides = extract_slide_texts(report_path)
            all_slides.extend(slides)
        except Exception:
            continue

    content_templates = extract_content_templates_from_slides(all_slides)
    _write_json(output / "content_templates.json", content_templates)

    # Step 4: Load project data if available
    funds = _load_fund_records(output)
    projects_data = _load_project_records(output)
    findings = build_initial_findings(funds)

    # Step 5: Generate candidate slides
    drafts = generate_candidate_slides(
        project_id="P1",
        project_name=project_name,
        content_templates=content_templates,
        funds=funds,
        projects=projects_data,
        findings=findings,
    )
    save_slide_drafts(drafts, output / "slide_drafts.json")

    # Step 6: Generate HTML workbench
    html = generate_review_html(
        project_name=project_name,
        theme=theme,
        drafts=drafts,
    )
    (output / "review_workbench.html").write_text(html, encoding="utf-8")

    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code == 0:
            return 0
        raise
    if args.command == "scan":
        return _run_scan(args.data_room, args.output)
    if args.command == "extract":
        return _run_extract(args.data_room, args.output)
    if args.command == "build-report":
        return _run_build_report(args.output)
    if args.command == "online-report":
        from gpdd_os.online_report_pipeline import run_online_report_workflow
        run_online_report_workflow(
            project_id=args.project_id,
            project_name=args.project_name,
            output_dir=args.output,
            records={"funds": _load_fund_records(args.output)},
        )
        print(f"在线PPT审校工作流已生成: {args.output / 'online_workbench.html'}")
        return 0
    if args.command == "review-bench":
        sample_reports = args.sample_reports if isinstance(args.sample_reports, list) else [args.sample_reports]
        return _run_review_bench(args.project_name, args.visual_ref, sample_reports, args.output)

    # --- v2 commands ---
    if args.command == "init":
        from gpdd_os.project_store import create_project
        sample_rpts = [str(p) for p in (args.sample_reports or [])]
        create_project(
            root=args.projects_dir,
            project_id=args.project_id,
            project_name=args.project_name,
            target_manager=args.target_manager,
            data_room_path=str(args.data_room),
            visual_ref_path=str(args.visual_ref) if args.visual_ref else "",
            sample_report_paths=sample_rpts,
        )
        print(f"项目 {args.project_id} 已创建")
        return 0

    if args.command == "run":
        from gpdd_os.pipeline import run_step, run_all
        if args.step:
            run_step(args.projects_dir, args.project, args.step)
        else:
            run_all(args.projects_dir, args.project)
        print(f"项目 {args.project} 管线执行完成")
        return 0

    if args.command == "status":
        from gpdd_os.project_store import load_project
        project = load_project(args.projects_dir, args.project)
        print(f"项目: {project['project_name']}  状态: {project['status']}")
        for step, status in project["pipeline_status"].items():
            marker = "✓" if status == "completed" else ("…" if status == "in_progress" else "○")
            print(f"  {marker} {step}: {status}")
        return 0

    if args.command == "workbench":
        from gpdd_os.unified_workbench import generate_unified_workbench
        from gpdd_os.project_store import get_project_path
        project_dir = args.projects_dir / args.project
        exports_dir = get_project_path(args.projects_dir, args.project, "exports")
        exports_dir.mkdir(parents=True, exist_ok=True)
        html = generate_unified_workbench(project_dir)
        out_path = exports_dir / "unified_workbench.html"
        out_path.write_text(html, encoding="utf-8")
        print(f"统一工作台已生成: {out_path}")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
