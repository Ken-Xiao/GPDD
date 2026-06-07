"""
GPDD standard slide templates — 19 canonical page types.

Each template defines:
  - page_type: the canonical Chinese page type name
  - section: which report section it belongs to
  - section_id: GPDD section identifier (S1..S5)
  - layout: visual layout style (cover/toc/summary/table/image_text/content/finding_grid/appendix)
  - required_data: list of data sources required (funds/projects/findings/financials/etc)
  - placeholder_text: what to show if data is missing
  - title_template: title pattern
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SlideTemplate:
    page_type: str
    section: str
    section_id: str
    layout: str  # cover / toc / summary / table / image_text / content / finding_grid / appendix
    title_template: str
    required_data: list[str] = field(default_factory=list)
    optional_data: list[str] = field(default_factory=list)
    placeholder_text: str = ""
    visual_template_id: str = ""


# Standard 19-page-type GPDD slide deck definition.
# These match the GPDD_PAGE_TYPES in content_template_extractor.py.
GPDD_SLIDE_TEMPLATES: list[SlideTemplate] = [
    SlideTemplate(
        page_type="封面页",
        section="封面",
        section_id="S0",
        layout="cover",
        title_template="{project_name} 财务尽职调查报告",
        visual_template_id="gpdd_cover",
        placeholder_text="封面信息将由项目元数据自动生成",
    ),
    SlideTemplate(
        page_type="目录页",
        section="目录",
        section_id="S0",
        layout="toc",
        title_template="目录",
        visual_template_id="gpdd_toc",
        placeholder_text="目录将由章节结构自动生成",
    ),
    SlideTemplate(
        page_type="报告摘要页",
        section="报告摘要",
        section_id="S1",
        layout="summary",
        title_template="报告摘要",
        required_data=["funds", "projects"],
        optional_data=["findings"],
        visual_template_id="gpdd_summary",
        placeholder_text="抽取基金/项目数据后将自动汇总",
    ),
    SlideTemplate(
        page_type="主要发现页",
        section="报告摘要",
        section_id="S1",
        layout="finding_grid",
        title_template="主要发现",
        required_data=["findings"],
        visual_template_id="gpdd_finding_grid",
        placeholder_text="风险发现规则触发后将自动列出",
    ),
    SlideTemplate(
        page_type="交易背景页",
        section="交易背景",
        section_id="S2",
        layout="content",
        title_template="交易背景",
        visual_template_id="gpdd_content",
        placeholder_text="交易背景需人工填写或导入访谈纪要",
    ),
    SlideTemplate(
        page_type="管理人基本情况页",
        section="管理人基本情况",
        section_id="S3",
        layout="content",
        title_template="目标基金管理人基本情况",
        optional_data=["project_meta"],
        visual_template_id="gpdd_content",
        placeholder_text="管理人基本信息将由项目元数据填充",
    ),
    SlideTemplate(
        page_type="股权结构和组织架构页",
        section="管理人基本情况",
        section_id="S3",
        layout="image_text",
        title_template="股权结构与组织架构",
        visual_template_id="gpdd_image_text",
        placeholder_text="待导入股权结构图与组织架构图",
    ),
    SlideTemplate(
        page_type="团队与激励页",
        section="管理人基本情况",
        section_id="S3",
        layout="table",
        title_template="核心团队与激励机制",
        visual_template_id="gpdd_table",
        placeholder_text="核心成员简历与薪酬数据待补充",
    ),
    SlideTemplate(
        page_type="制度与内控页",
        section="管理人基本情况",
        section_id="S3",
        layout="content",
        title_template="管理制度与内控机制",
        visual_template_id="gpdd_content",
        placeholder_text="投资管理、投后管理、风控制度文档已盘点，等待人工解读",
    ),
    SlideTemplate(
        page_type="在管基金概览页",
        section="投资情况",
        section_id="S4",
        layout="table",
        title_template="在管基金概览",
        required_data=["funds"],
        visual_template_id="gpdd_fund_table",
        placeholder_text="基金概览待数据抽取",
    ),
    SlideTemplate(
        page_type="基金业绩复算页",
        section="投资情况",
        section_id="S4",
        layout="table",
        title_template="基金业绩复算（DPI/TVPI/MOC）",
        required_data=["funds"],
        visual_template_id="gpdd_calc_table",
        placeholder_text="复算结果待数据抽取",
    ),
    SlideTemplate(
        page_type="项目投资情况页",
        section="投资情况",
        section_id="S4",
        layout="table",
        title_template="投资项目情况",
        required_data=["projects"],
        visual_template_id="gpdd_project_table",
        placeholder_text="项目明细待数据抽取",
    ),
    SlideTemplate(
        page_type="项目退出和分红页",
        section="投资情况",
        section_id="S4",
        layout="table",
        title_template="项目退出与分红情况",
        required_data=["projects"],
        visual_template_id="gpdd_exit_table",
        placeholder_text="退出与分红数据待补充",
    ),
    SlideTemplate(
        page_type="估值复核页",
        section="投资情况",
        section_id="S4",
        layout="table",
        title_template="估值复核",
        required_data=["projects"],
        visual_template_id="gpdd_valuation_table",
        placeholder_text="估值复核需要补充可比公司/估值方法",
    ),
    SlideTemplate(
        page_type="财务报表分析页",
        section="财务信息",
        section_id="S5",
        layout="table",
        title_template="财务报表分析（资产负债 / 利润 / 现金流）",
        required_data=["financials"],
        visual_template_id="gpdd_financial_table",
        placeholder_text="财务报表待抽取",
    ),
    SlideTemplate(
        page_type="管理费复核页",
        section="财务信息",
        section_id="S5",
        layout="table",
        title_template="管理费复核",
        required_data=["funds"],
        visual_template_id="gpdd_mgmt_fee_table",
        placeholder_text="管理费复核需要 LPA 条款与年度费用",
    ),
    SlideTemplate(
        page_type="资本账户复核页",
        section="财务信息",
        section_id="S5",
        layout="table",
        title_template="资本账户复核",
        visual_template_id="gpdd_cap_account_table",
        placeholder_text="资本账户底稿已盘点，等待逐 LP 复核",
    ),
    SlideTemplate(
        page_type="开放问题页",
        section="开放问题",
        section_id="S6",
        layout="content",
        title_template="开放问题与待确认事项",
        visual_template_id="gpdd_content",
        placeholder_text="访谈与现场尽调中产生的开放问题清单",
    ),
    SlideTemplate(
        page_type="附录页",
        section="附录",
        section_id="S7",
        layout="appendix",
        title_template="附录：资料清单与数据来源",
        optional_data=["files"],
        visual_template_id="gpdd_appendix",
        placeholder_text="资料清单将由资料盘点结果自动生成",
    ),
]


def get_template(page_type: str) -> SlideTemplate | None:
    for t in GPDD_SLIDE_TEMPLATES:
        if t.page_type == page_type:
            return t
    return None


def data_available_for(template: SlideTemplate, data_sources: dict[str, Any]) -> bool:
    """Check if a slide template has the data it needs."""
    if not template.required_data:
        return True
    for source in template.required_data:
        v = data_sources.get(source)
        if not v:
            return False
    return True
