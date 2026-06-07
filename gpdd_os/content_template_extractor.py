from __future__ import annotations

from typing import Any

from gpdd_os.review_models import GPDDContentTemplate

GPDD_PAGE_TYPES: list[dict[str, Any]] = [
    {"name": "封面页", "keywords": ["尽职调查报告", "尽调报告", "财务尽职调查"], "section": "封面", "layout": "cover"},
    {"name": "目录页", "keywords": ["目录"], "section": "目录", "layout": "content"},
    {"name": "报告摘要页", "keywords": ["报告摘要", "摘要"], "section": "报告摘要", "layout": "content"},
    {"name": "主要发现页", "keywords": ["主要发现", "关键发现", "重要发现"], "section": "报告摘要", "layout": "content"},
    {"name": "交易背景页", "keywords": ["交易背景", "项目背景"], "section": "交易背景", "layout": "content"},
    {"name": "管理人基本情况页", "keywords": ["管理人基本情况", "基金管理人基本情况", "目标基金管理人基本情况"], "section": "管理人基本情况", "layout": "content"},
    {"name": "股权结构和组织架构页", "keywords": ["股权结构", "组织架构"], "section": "管理人基本情况", "layout": "image_text"},
    {"name": "团队与激励页", "keywords": ["团队", "核心成员", "激励", "薪酬"], "section": "管理人基本情况", "layout": "table"},
    {"name": "制度与内控页", "keywords": ["制度", "内控", "治理", "管理制度"], "section": "管理人基本情况", "layout": "content"},
    {"name": "在管基金概览页", "keywords": ["在管基金概览", "在管基金", "基金概览"], "section": "投资情况", "layout": "table"},
    {"name": "基金业绩复算页", "keywords": ["业绩复算", "基金业绩", "DPI", "TVPI", "IRR"], "section": "投资情况", "layout": "table"},
    {"name": "项目投资情况页", "keywords": ["投资项目", "项目投资", "投资情况"], "section": "投资情况", "layout": "table"},
    {"name": "项目退出和分红页", "keywords": ["退出", "分红", "回款"], "section": "投资情况", "layout": "table"},
    {"name": "估值复核页", "keywords": ["估值", "公允价值", "估值复核"], "section": "投资情况", "layout": "table"},
    {"name": "财务报表分析页", "keywords": ["财务报表", "资产负债", "利润表", "财务分析"], "section": "财务信息", "layout": "table"},
    {"name": "管理费复核页", "keywords": ["管理费", "费用"], "section": "财务信息", "layout": "table"},
    {"name": "资本账户复核页", "keywords": ["资本账户", "LP账户"], "section": "财务信息", "layout": "table"},
    {"name": "开放问题页", "keywords": ["开放问题", "待确认", "待核实"], "section": "开放问题", "layout": "content"},
    {"name": "附录页", "keywords": ["附录"], "section": "附录", "layout": "content"},
]


def match_slide_to_content_type(title_text: str) -> str | None:
    """Given a slide's title text, return the matching GPDD page type name, or None."""
    normalized = title_text.strip()
    for page_type in GPDD_PAGE_TYPES:
        for keyword in page_type["keywords"]:
            if keyword in normalized:
                return page_type["name"]
    return None


def extract_content_templates_from_slides(
    slides: list[dict[str, Any]],
) -> list[GPDDContentTemplate]:
    """Given extracted slide texts (from ppt_extractors), build GPDDContentTemplate list."""
    seen: set[str] = set()
    templates: list[GPDDContentTemplate] = []

    for slide in slides:
        texts: list[str] = slide.get("文本", [])

        # Try to match each text fragment
        matched_type: str | None = None
        for text in texts:
            matched_type = match_slide_to_content_type(text)
            if matched_type:
                break

        # Fallback: try joined text
        if not matched_type:
            joined = " ".join(texts)
            matched_type = match_slide_to_content_type(joined)

        if matched_type and matched_type not in seen:
            seen.add(matched_type)
            page_def = next(pt for pt in GPDD_PAGE_TYPES if pt["name"] == matched_type)
            templates.append(
                GPDDContentTemplate(
                    content_template_id=f"C-{len(templates) + 1}",
                    name=matched_type,
                    report_section=page_def["section"],
                    recommended_layout_types=[page_def["layout"]],
                    default_title_pattern=matched_type.replace("页", ""),
                )
            )

    return templates
