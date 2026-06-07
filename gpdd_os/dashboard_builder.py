"""Dashboard builder — inject pipeline output JSON into gpdd-dashboard.html.

Reads the JSON outputs produced by gpdd_os.pipeline for a given project, then
emits a customized copy of gpdd-dashboard.html with a `window.GPDD_DATA` block
injected before the existing `<script>` tag. The HTML page detects this global
and uses it instead of the built-in mock data.

Usage:
    python -m gpdd_os.dashboard_builder \\
        --projects-dir outputs/v2 \\
        --project-id smoke \\
        --output dashboards/smoke-dashboard.html
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


# Bucket-to-PPC mapping (heuristic — derived from file_layer.BUCKET_RULES)
PPC_BUCKET_HINTS = {
    "制度与治理文件": "制度文件",
    "基金法律文件": "基金法律文件",
    "基金运营资料": "基金运营报告",
    "财务资料": "财务资料",
    "项目交易证据": "交易证据",
    "管理人基础资料": "管理人资料",
    "PPC与资料需求清单": "PPC清单",
}


def _read_json(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _format_size(b: int) -> int:
    return int(b) if b else 0


def _funds_to_view(funds: list[dict]) -> list[dict]:
    """Convert raw FundRecord dicts into the shape the dashboard JS expects."""
    out = []
    for f in funds or []:
        committed = f.get("committed_capital") or 0
        paid_in = f.get("paid_in_capital") or 0
        invested = abs(f.get("invested_amount") or 0)
        distributed = f.get("distributed_amount") or 0
        nav = f.get("nav") or 0

        dpi = (distributed / paid_in) if paid_in else 0
        moc = ((distributed + nav) / invested) if invested else 0
        tvpi = ((distributed + nav) / paid_in) if paid_in else 0

        out.append({
            "name": f.get("fund_name") or "",
            "committed": float(committed),
            "paidIn": float(paid_in),
            "invested": float(invested),
            "distributed": float(distributed),
            "nav": float(nav),
            "dpi": round(dpi, 2),
            "moc": round(moc, 2),
            "tvpi": round(tvpi, 2),
        })
    return out


def _projects_to_view(projects: list[dict]) -> list[dict]:
    out = []
    for p in projects or []:
        invested = p.get("investment_amount") or 0
        latest = p.get("latest_value") or 0
        distributed = p.get("distributed_amount") or 0
        # Convention used by the dashboard: invested is shown as negative cashflow
        invested_signed = -abs(invested) if invested else 0
        status = "持有中"
        if distributed and latest is not None and latest < abs(invested or 1):
            status = "部分退出"
        out.append({
            "name": p.get("project_name") or "",
            "fund": p.get("fund_name") or "",
            "invested": invested_signed,
            "latest": float(latest) if latest else 0,
            "distributed": float(distributed) if distributed else 0,
            "status": status,
        })
    return out


def _findings_to_view(findings: list[dict]) -> list[dict]:
    out = []
    for i, f in enumerate(findings or [], 1):
        out.append({
            "id": i,
            "title": f.get("title") or "",
            "level": f.get("risk_level") or "中",
            "basis": f.get("basis") or "",
            "recommendation": f.get("recommendation") or "",
            "section": f.get("related_section") or "",
            "status": "待审阅",
            "evidence": f.get("evidence") or [],
        })
    return out


def _files_to_view(files: list[dict], parsed_source_files: set[str]) -> list[dict]:
    """Build file view, computing parse_status from which files actually produced records."""
    out = []
    for f in files or []:
        file_name = f.get("file_name") or ""
        original_status = f.get("parse_status") or "待解析"
        # If pipeline successfully extracted records from this file, mark as 已解析
        if file_name in parsed_source_files:
            status = "已解析"
        elif original_status != "待解析":
            status = original_status
        else:
            ext = (f.get("extension") or "").lower()
            if ext in {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".ppt", ".pptx", ".txt", ".md", ".zip", ".rar", ".7z"}:
                # Non-extractable but inventoried
                status = "已盘点"
            elif ext == ".xls":
                # Legacy Excel format — openpyxl only supports .xlsx
                status = "格式不支持"
            else:
                status = original_status
        out.append({
            "name": file_name,
            "bucket": f.get("file_bucket") or "其他资料",
            "size": _format_size(f.get("size_bytes") or 0),
            "status": status,
            "ppc": f.get("matched_ppc_item") or "",
        })
    return out


def _collect_parsed_source_files(project_dir: Path) -> set[str]:
    """Find all source_file names referenced by extracted records."""
    parsed = set()
    for rel in [
        "extracted/balance_sheets.json",
        "extracted/income_statements.json",
        "extracted/cash_flows.json",
        "extracted/workbook_summaries.json",
    ]:
        data = _read_json(project_dir / rel)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    src = item.get("source_file") or item.get("relative_path") or ""
                    if src:
                        # extract just the file name (basename)
                        parsed.add(src.split("/")[-1].split("\\")[-1])
    # Also: any file in workbook_summaries.json that was successfully summarized
    summaries = _read_json(project_dir / "extracted" / "workbook_summaries.json")
    if isinstance(summaries, list):
        for item in summaries:
            if isinstance(item, dict):
                rel_path = item.get("relative_path") or item.get("文件名") or ""
                if rel_path:
                    parsed.add(rel_path.split("/")[-1].split("\\")[-1])
    return parsed


def _build_ppc_view(files: list[dict], ppc_match: dict | None) -> list[dict]:
    """Build PPC item list. If ppc_match.json is missing, derive a simple summary from buckets."""
    if ppc_match and isinstance(ppc_match, list):
        return [
            {"item": item.get("ppc_item") or item.get("name") or "",
             "status": "已收到" if item.get("matched_files") else "缺失",
             "files": item.get("matched_files") or []}
            for item in ppc_match
        ]
    # Fallback: synthesize from buckets present
    buckets_seen = {f.get("file_bucket") for f in (files or [])}
    result = []
    for bucket, ppc_name in PPC_BUCKET_HINTS.items():
        present = bucket in buckets_seen
        result.append({
            "item": ppc_name,
            "status": "已收到" if present else "缺失",
            "files": [f.get("file_name") for f in (files or []) if f.get("file_bucket") == bucket][:3],
        })
    return result


def _slides_to_view(slide_plans: list[dict], project_id: str, projects_dir: Path) -> list[dict]:
    """Inline the rendered slide HTML content so the dashboard iframe can use srcdoc.

    Browsers block iframes loading file:// URLs from a different file:// document
    for security reasons. By embedding the HTML directly as a string, we avoid
    the issue and the dashboard works offline without a web server.
    """
    slides_dir = projects_dir / project_id / "slides"
    out = []
    for s in slide_plans or []:
        slide_id = s.get("slide_id") or ""
        html_file = slides_dir / f"{slide_id}.html"
        view = dict(s)
        if html_file.exists():
            try:
                view["html_content"] = html_file.read_text(encoding="utf-8")
            except OSError:
                pass
        out.append(view)
    return out


def _report_sections_to_view(sections: list[dict]) -> list[dict]:
    """Convert ReportSection list into the {id, title, status, progress} shape."""
    out = []
    for s in sections or []:
        modules = s.get("modules") or []
        progress = min(100, len(modules) * 25)
        status = "已完成" if progress >= 75 else ("部分填充" if progress > 0 else "骨架")
        out.append({
            "id": s.get("section_id") or "",
            "title": s.get("section_name") or "",
            "status": status,
            "progress": progress,
        })
    return out


def _collect_step_summaries(project_dir: Path) -> dict[str, dict]:
    """Find step_summary JSON files written by pipeline.py."""
    summaries = {}
    candidates = [
        ("scan", "inventory/scan_summary.json"),
        ("extract", "extracted/extract_summary.json"),
        ("templates", "templates/templates_summary.json"),
    ]
    for step, rel in candidates:
        data = _read_json(project_dir / rel)
        if data:
            summaries[step] = data
    return summaries


def _read_finding_rules() -> list[dict]:
    rules_path = Path(__file__).parent / "finding_rules.json"
    data = _read_json(rules_path)
    if isinstance(data, dict):
        return data.get("rules", [])
    return []


def _read_audit_log(project_dir: Path) -> list[dict]:
    audit_path = project_dir / "audit.jsonl"
    if not audit_path.exists():
        return []
    entries = []
    try:
        for line in audit_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    except OSError:
        pass
    return entries


def _role_permissions_view() -> dict:
    try:
        from gpdd_os.security import ROLE_PERMISSIONS
        return {role.value: sorted(actions) for role, actions in ROLE_PERMISSIONS.items()}
    except Exception:
        return {}


def build_dashboard_data(projects_dir: Path, project_id: str) -> dict[str, Any]:
    """Read all relevant JSON outputs for a project and assemble GPDD_DATA payload."""
    project_dir = projects_dir / project_id

    project_meta = _read_json(project_dir / "project.json") or {}
    files = _read_json(project_dir / "inventory" / "file_inventory.json") or []
    ppc_match = _read_json(project_dir / "inventory" / "ppc_match.json")
    funds = _read_json(project_dir / "extracted" / "fund_records.json") or []
    projects = _read_json(project_dir / "extracted" / "project_records.json") or []
    balance_sheets = _read_json(project_dir / "extracted" / "balance_sheets.json") or []
    income_statements = _read_json(project_dir / "extracted" / "income_statements.json") or []
    cash_flows = _read_json(project_dir / "extracted" / "cash_flows.json") or []
    findings = _read_json(project_dir / "findings" / "findings.json") or []
    report_sections = _read_json(project_dir / "report" / "report_sections.json") or []
    slide_plans = _read_json(project_dir / "slides" / "slide_plans.json") or []

    parsed_files = _collect_parsed_source_files(project_dir)

    return {
        "project_meta": {
            "project_id": project_meta.get("project_id") or project_id,
            "project_name": project_meta.get("project_name") or project_id,
            "client_name": project_meta.get("client_name") or "",
            "target_manager": project_meta.get("target_manager") or "",
        },
        "pipeline_status": project_meta.get("pipeline_status") or {},
        "files": _files_to_view(files, parsed_files),
        "ppc": _build_ppc_view(files, ppc_match),
        "funds": _funds_to_view(funds),
        "projects": _projects_to_view(projects),
        "findings": _findings_to_view(findings),
        "financials": {
            "balance_sheets": balance_sheets,
            "income_statements": income_statements,
            "cash_flows": cash_flows,
        },
        "report_sections": _report_sections_to_view(report_sections),
        "slides": _slides_to_view(slide_plans, project_id, projects_dir),
        "step_summaries": _collect_step_summaries(project_dir),
        "finding_rules": _read_finding_rules(),
        "audit_entries": _read_audit_log(project_dir),
        "role_permissions": _role_permissions_view(),
    }


def render_dashboard(template_path: Path, data: dict[str, Any], output_path: Path) -> None:
    """Inject `window.GPDD_DATA = {...};` before the existing <script> tag."""
    html = template_path.read_text(encoding="utf-8")

    payload = json.dumps(data, ensure_ascii=False, default=str)
    injection = f'<script>window.GPDD_DATA = {payload};</script>\n  '

    marker = "<script>\n    // ============ DATA SOURCE ============"
    if marker not in html:
        raise RuntimeError("Dashboard template missing DATA SOURCE marker — has the HTML been refactored away from the expected layout?")

    new_html = html.replace(marker, injection + marker, 1)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(new_html, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a dashboard from GPDD pipeline outputs")
    parser.add_argument("--projects-dir", type=Path, required=True, help="Root projects directory")
    parser.add_argument("--project-id", type=str, required=True, help="Project ID")
    parser.add_argument("--template", type=Path, default=Path(__file__).parent.parent / "gpdd-dashboard.html",
                        help="Path to gpdd-dashboard.html template")
    parser.add_argument("--output", type=Path, required=True, help="Output dashboard HTML path")
    args = parser.parse_args(argv)

    if not args.template.exists():
        print(f"Template not found: {args.template}", file=sys.stderr)
        return 1

    data = build_dashboard_data(args.projects_dir, args.project_id)
    render_dashboard(args.template, data, args.output)

    print(f"Built dashboard: {args.output}")
    print(f"  Project: {data['project_meta']['project_name']}")
    print(f"  Files: {len(data['files'])}")
    print(f"  Funds: {len(data['funds'])}, Projects: {len(data['projects'])}")
    print(f"  Findings: {len(data['findings'])}, Slides: {len(data['slides'])}")
    print(f"  Financial records: BS={len(data['financials']['balance_sheets'])}, IS={len(data['financials']['income_statements'])}, CF={len(data['financials']['cash_flows'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
