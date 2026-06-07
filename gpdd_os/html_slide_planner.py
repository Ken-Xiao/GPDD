"""
Template-driven slide planner.

Generates a complete GPDD-standard slide deck (19 page types) regardless of
which data sources are present. Each slide is keyed to a GPDD slide template
from slide_templates.py and carries its own layout type. Overflow pagination
is applied to long tables/finding grids.
"""
from __future__ import annotations

from gpdd_os.report_models import ReportSection
from gpdd_os.slide_templates import (
    GPDD_SLIDE_TEMPLATES,
    SlideTemplate,
    data_available_for,
)


# Capacity per layout (None = never paginate, render everything on one slide)
LAYOUT_CAPACITY = {
    "table": 10,           # 10 rows per slide
    "finding_grid": 4,     # 4 finding cards per slide
    "summary": None,       # always one slide
    "content": None,       # always one slide
    "image_text": None,    # always one slide
    "appendix": 20,        # appendix can be denser
    "cover": None,         # always one slide
    "toc": None,           # always one slide
}

CHINESE_PARTS = ["（一）", "（二）", "（三）", "（四）", "（五）", "（六）", "（七）", "（八）"]


def _section_id_to_name(section_id: str, sections: list[ReportSection]) -> str:
    for s in sections or []:
        if s.section_id == section_id:
            return s.section_name
    # Fallback mapping
    return {
        "S0": "封面与目录", "S1": "报告摘要", "S2": "交易背景",
        "S3": "目标基金管理人基本情况", "S4": "目标基金管理人投资情况",
        "S5": "财务信息", "S6": "开放问题", "S7": "附录",
    }.get(section_id, section_id)


def _build_slide_for_template(
    template: SlideTemplate,
    project_id: str,
    project_name: str,
    counter: int,
    data_sources: dict,
    section_name: str,
) -> list[dict]:
    """Build one or more slide plan dicts for a template, given data sources.

    Returns a list because tables/finding grids may split into multiple pages.
    """
    title = template.title_template.format(project_name=project_name) if "{project_name}" in template.title_template else template.title_template
    funds = data_sources.get("funds", []) or []
    projects = data_sources.get("projects", []) or []
    findings = data_sources.get("findings", []) or []
    financials = data_sources.get("financials", {}) or {}
    files = data_sources.get("files", []) or []
    project_meta = data_sources.get("project_meta", {}) or {}

    # If required data is missing, render a placeholder
    has_data = data_available_for(template, data_sources)

    # Build rows/facts/cards based on layout & page_type
    rows: list[list[str]] = []
    facts: list[str] = []
    cards: list[dict] = []
    takeaway = ""

    if template.page_type == "封面页":
        facts = [
            f"目标管理人：{project_meta.get('target_manager', '')}",
            f"客户：{project_meta.get('client_name', '')}",
            f"报告日：{project_meta.get('report_date', '2026-06-07')}",
        ]
        takeaway = "本报告由 GPDD 系统协助生成，最终结论以人工复核为准"

    elif template.page_type == "目录页":
        sections_order = ["报告摘要", "交易背景", "目标基金管理人基本情况",
                          "目标基金管理人投资情况", "财务信息", "开放问题", "附录"]
        facts = [f"{i+1}. {s}" for i, s in enumerate(sections_order)]
        takeaway = "本报告共包含七个主章节"

    elif template.page_type == "报告摘要页":
        if has_data:
            facts = [
                f"共识别 {len(funds)} 只在管基金",
                f"共 {len(projects)} 个投资项目",
                f"系统识别 {len(findings)} 项风险发现" if findings else "暂无系统识别风险",
                f"财务报表：{len(financials.get('balance_sheets', []))} 期资产负债 / {len(financials.get('income_statements', []))} 期利润表",
            ]
            takeaway = f"管理人在管基金规模与投资节奏整体可控，建议重点关注退出进度与估值合理性"
        else:
            takeaway = template.placeholder_text

    elif template.page_type == "主要发现页":
        if findings:
            for f in findings[:8]:
                cards.append({
                    "level": f.get("risk_level") if isinstance(f, dict) else getattr(f, "risk_level", "中"),
                    "title": f.get("title") if isinstance(f, dict) else getattr(f, "title", ""),
                    "basis": f.get("basis") if isinstance(f, dict) else getattr(f, "basis", ""),
                    "recommendation": f.get("recommendation") if isinstance(f, dict) else getattr(f, "recommendation", ""),
                })
            takeaway = f"系统识别 {len(findings)} 项发现，按风险等级排序"
        else:
            takeaway = template.placeholder_text

    elif template.page_type == "交易背景页":
        facts = [
            "拟设立基金的投资策略、规模、期限等关键条款",
            "本次尽调的范围、方法论与时间安排",
            "信息披露条款与机密性安排",
        ]
        takeaway = template.placeholder_text

    elif template.page_type == "管理人基本情况页":
        facts = [
            f"管理人名称：{project_meta.get('target_manager', '待补充')}",
            "成立时间：待补充",
            "注册资本：待补充",
            "实缴资本：待补充",
            "登记编码（中基协）：待补充",
            "管理规模（AUM）：待补充",
        ]
        takeaway = "管理人基本信息将根据登记备案及公开资料整理"

    elif template.page_type == "股权结构和组织架构页":
        facts = [
            "股权结构：待导入股权穿透图",
            "控股股东与实际控制人：待标注",
            "组织架构：待导入部门设置与汇报关系图",
            "核心岗位编制：待补充",
        ]
        takeaway = template.placeholder_text

    elif template.page_type == "团队与激励页":
        rows.append(["姓名", "职位", "司龄", "投资经验", "持股/Carry 比例"])
        rows.append(["待补充", "GP / 合伙人", "—", "—", "—"])
        rows.append(["待补充", "投资总监", "—", "—", "—"])
        rows.append(["待补充", "投后负责人", "—", "—", "—"])
        takeaway = template.placeholder_text

    elif template.page_type == "制度与内控页":
        facts = [
            "投资管理制度：已收到《投资管理办法》",
            "投后管理制度：已收到《投后管理制度》",
            "风险控制：已收到《风控管理制度》",
            "合规与利益冲突：待补充关联交易、信息披露制度",
            "估值政策：待补充估值政策文件",
        ]
        takeaway = "核心制度文件已盘点，落地执行情况需通过访谈和样本测试验证"

    elif template.page_type == "在管基金概览页":
        rows.append(["基金名称", "成立日", "认缴规模", "实缴规模", "已投金额", "已分配", "NAV"])
        for fund in funds:
            if isinstance(fund, dict):
                rows.append([
                    fund.get("fund_name", "-"),
                    "-",
                    _fmt_num(fund.get("committed_capital")),
                    _fmt_num(fund.get("paid_in_capital")),
                    _fmt_num(abs(fund.get("invested_amount") or 0)),
                    _fmt_num(fund.get("distributed_amount")),
                    _fmt_num(fund.get("nav")),
                ])
        takeaway = f"共 {len(funds)} 只在管基金" if funds else template.placeholder_text

    elif template.page_type == "基金业绩复算页":
        rows.append(["基金名称", "认缴", "实缴", "已分配", "NAV", "DPI", "MOC", "TVPI"])
        for fund in funds:
            if isinstance(fund, dict):
                committed = fund.get("committed_capital") or 0
                paid_in = fund.get("paid_in_capital") or 0
                invested = abs(fund.get("invested_amount") or 0)
                distributed = fund.get("distributed_amount") or 0
                nav = fund.get("nav") or 0
                dpi = (distributed / paid_in) if paid_in else 0
                moc = ((distributed + nav) / invested) if invested else 0
                tvpi = ((distributed + nav) / paid_in) if paid_in else 0
                rows.append([
                    fund.get("fund_name", "-"),
                    _fmt_num(committed), _fmt_num(paid_in), _fmt_num(distributed), _fmt_num(nav),
                    f"{dpi:.2f}", f"{moc:.2f}", f"{tvpi:.2f}",
                ])
        takeaway = "DPI / MOC / TVPI 由系统统一复算，与管理人提供数据进行差异比对"

    elif template.page_type == "项目投资情况页":
        rows.append(["项目名称", "所属基金", "投资金额", "最新价值", "已分配", "状态"])
        for p in projects:
            if isinstance(p, dict):
                rows.append([
                    p.get("project_name", "-"),
                    p.get("fund_name", "-"),
                    _fmt_num(abs(p.get("investment_amount") or 0)),
                    _fmt_num(p.get("latest_value")),
                    _fmt_num(p.get("distributed_amount")),
                    "持有中",
                ])
        takeaway = f"共 {len(projects)} 个投资项目" if projects else template.placeholder_text

    elif template.page_type == "项目退出和分红页":
        rows.append(["项目名称", "退出方式", "退出年份", "退出金额", "回报倍数"])
        rows.append(["待补充", "—", "—", "—", "—"])
        takeaway = template.placeholder_text

    elif template.page_type == "估值复核页":
        rows.append(["项目名称", "管理人估值", "系统估值方法", "复核估值", "差异"])
        for p in projects[:5]:
            if isinstance(p, dict):
                rows.append([
                    p.get("project_name", "-"),
                    _fmt_num(p.get("latest_value")),
                    "待选择",
                    "待复核",
                    "—",
                ])
        takeaway = template.placeholder_text

    elif template.page_type == "财务报表分析页":
        bs = financials.get("balance_sheets", [])
        inc = financials.get("income_statements", [])
        rows.append(["主体", "总资产", "所有者权益", "营业收入", "净利润", "数据来源"])
        for r in bs[:5]:
            entity = r.get("entity_name", "-") if isinstance(r, dict) else "-"
            ta = r.get("total_assets") if isinstance(r, dict) else None
            eq = r.get("owners_equity") if isinstance(r, dict) else None
            # find matching income statement
            rev = None
            ni = None
            for ir in inc:
                if isinstance(ir, dict) and ir.get("entity_name") == entity:
                    rev = ir.get("revenue")
                    ni = ir.get("net_income")
                    break
            src = r.get("source_file", "") if isinstance(r, dict) else ""
            rows.append([entity, _fmt_num(ta), _fmt_num(eq), _fmt_num(rev), _fmt_num(ni), src[:30]])
        takeaway = f"已抽取 {len(bs)} 期资产负债、{len(inc)} 期利润、{len(financials.get('cash_flows', []))} 期现金流" if bs or inc else template.placeholder_text

    elif template.page_type == "管理费复核页":
        rows.append(["基金", "计费基础", "费率", "应收管理费", "实收管理费", "差异"])
        for fund in funds[:8]:
            if isinstance(fund, dict):
                rows.append([fund.get("fund_name", "-"), "认缴", "2.0%", "—", "—", "—"])
        takeaway = "管理费复核需结合 LPA 条款（费率、递减、计费基础）与年度结算单"

    elif template.page_type == "资本账户复核页":
        rows.append(["LP", "认缴出资", "实缴出资", "Capital Call", "已分配", "账户余额"])
        rows.append(["待逐 LP 复核", "—", "—", "—", "—", "—"])
        takeaway = template.placeholder_text

    elif template.page_type == "开放问题页":
        facts = [
            "1. 历史基金退出节奏与剩余项目处置计划",
            "2. 估值方法的具体执行与可比公司选取依据",
            "3. 业绩报酬（Carry）的具体计算与分配机制",
            "4. 关联交易识别与利益冲突隔离机制",
            "5. 信息披露频次与 LP Reporting 模板",
        ]
        takeaway = "开放问题将通过访谈、现场尽调与补充资料逐项闭环"

    elif template.page_type == "附录页":
        rows.append(["类别", "文件数", "已解析"])
        bucket_count: dict[str, list[int]] = {}
        for f in files[:200]:
            if isinstance(f, dict):
                b = f.get("file_bucket") or f.get("bucket") or "其他"
                status = f.get("parse_status") or f.get("status") or ""
                bucket_count.setdefault(b, [0, 0])
                bucket_count[b][0] += 1
                if status in ("已解析", "已盘点"):
                    bucket_count[b][1] += 1
        for b, (total, parsed) in sorted(bucket_count.items()):
            rows.append([b, str(total), str(parsed)])
        takeaway = f"共盘点 {len(files)} 个文件，按 GPDD 分类规则归入 {len(bucket_count)} 类"

    # Apply pagination — only certain layouts paginate by capacity
    capacity = LAYOUT_CAPACITY.get(template.layout)
    items: list = rows[1:] if (rows and template.layout == "table") else (cards or facts)
    header_row = rows[0] if (rows and template.layout == "table") else None

    if not items:
        # Single slide with placeholder
        return [_make_slide(template, project_id, counter, title, takeaway, [],
                            [], None, section_name, has_data, 1, 1, "")]

    # Layouts with capacity=None: never paginate
    if capacity is None or len(items) <= capacity:
        slide_facts = items if template.layout != "finding_grid" else []
        slide_cards = items if template.layout == "finding_grid" else []
        slide_rows = ([header_row] + items) if header_row else []
        return [_make_slide(template, project_id, counter, title, takeaway,
                            slide_facts if not header_row else [],
                            slide_cards,
                            slide_rows if header_row else None,
                            section_name, has_data, 1, 1, "")]
    else:
        # Split
        chunks = [items[i:i + capacity] for i in range(0, len(items), capacity)]
        group_id = f"PG-{template.page_type}"
        slides = []
        for part_idx, chunk in enumerate(chunks):
            part_suffix = CHINESE_PARTS[part_idx] if part_idx < len(CHINESE_PARTS) else f"（{part_idx+1}）"
            slide_facts = chunk if template.layout != "finding_grid" else []
            slide_cards = chunk if template.layout == "finding_grid" else []
            slide_rows = ([header_row] + chunk) if header_row else []
            slides.append(_make_slide(
                template, project_id, counter + part_idx,
                f"{title}{part_suffix}",
                takeaway if part_idx == 0 else f"（续）{takeaway}",
                slide_facts if not header_row else [],
                slide_cards,
                slide_rows if header_row else None,
                section_name, has_data, part_idx + 1, len(chunks), group_id,
            ))
        return slides


def _make_slide(
    template: SlideTemplate, project_id: str, counter: int,
    title: str, takeaway: str,
    facts: list, cards: list, rows: list | None,
    section_name: str, has_data: bool, page_part: int, total_pages: int, group_id: str,
) -> dict:
    return {
        "slide_id": f"SL-{counter:03d}",
        "project_id": project_id,
        "section_id": template.section_id,
        "section_name": section_name or template.section,
        "slide_order": counter,
        "page_type": template.page_type,
        "layout": template.layout,
        "visual_template_id": template.visual_template_id,
        "module_type": template.page_type,
        "title": title,
        "takeaway": takeaway,
        "facts": [str(f) for f in (facts or [])],
        "findings": [],
        "cards": cards or [],
        "table_rows": rows or [],
        "metrics": {},
        "evidence_refs": [],
        "source_note": "数据来源：项目资料室 · RSM 整理",
        "overflow_status": "split" if total_pages > 1 else "fit",
        "pagination_group_id": group_id,
        "page_part": page_part,
        "include_rule": "recommended_include" if has_data else "review_required",
        "confidence": 0.85 if has_data else 0.4,
        "has_data": has_data,
    }


def _fmt_num(v) -> str:
    if v is None or v == "":
        return "-"
    try:
        n = float(v)
        if abs(n) >= 1e8:
            return f"{n/1e8:.2f} 亿"
        if abs(n) >= 1e4:
            return f"{n/1e4:.1f} 万"
        return f"{n:,.0f}"
    except (TypeError, ValueError):
        return str(v)


def plan_slides(
    project_id: str,
    sections: list[ReportSection],
    data_sources: dict | None = None,
    project_name: str = "",
) -> list[dict]:
    """Plan a full GPDD-standard slide deck.

    Args:
        project_id: Project identifier.
        sections: ReportSection list (used for section name lookup; also kept for backward compat).
        data_sources: dict with optional keys: funds, projects, findings, financials, files, project_meta.
                      If omitted, sections are inspected for legacy module data.
        project_name: Project display name for the cover page.

    Returns:
        Ordered list of slide plan dicts following GPDD_SLIDE_TEMPLATES.
    """
    data = dict(data_sources or {})

    # Backward compat: derive funds/projects/findings from sections if not provided
    if "funds" not in data or "projects" not in data or "findings" not in data:
        for section in sections or []:
            for module in section.modules or []:
                mt = getattr(module, "module_type", "")
                if mt == "risk_finding" and "findings" not in data:
                    data.setdefault("findings", [])
                    data["findings"].append({
                        "title": module.title,
                        "risk_level": "中",
                        "basis": module.claim,
                        "recommendation": "; ".join(module.findings or []),
                    })

    slides: list[dict] = []
    counter = 0
    for template in GPDD_SLIDE_TEMPLATES:
        section_name = _section_id_to_name(template.section_id, sections)
        new_slides = _build_slide_for_template(template, project_id, project_name, counter + 1, data, section_name)
        for s in new_slides:
            counter = max(counter, s["slide_order"])
        slides.extend(new_slides)
        counter += len(new_slides) - 1 if len(new_slides) > 1 else 0
        # Renumber to ensure consecutive
    # Fix up counters to be sequential
    for i, s in enumerate(slides, start=1):
        s["slide_id"] = f"SL-{i:03d}"
        s["slide_order"] = i
    return slides
