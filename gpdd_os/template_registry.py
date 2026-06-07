from __future__ import annotations

from gpdd_os.report_models import ContentTemplate, DataBindingRule, VisualTemplate


def get_default_visual_templates() -> list[VisualTemplate]:
    return [
        VisualTemplate(
            template_id="VT-rsm-default",
            name="RSM默认财务尽调页",
            visual_profile="rsm-insurance-results",
            canvas_width=1920,
            canvas_height=1080,
            template_family="gpdd_chart_card",
            css_tokens={
                "results_blue": "#0099D8",
                "results_navy": "#061B3A",
                "results_gray": "#6A6F76",
                "takeaway_gray": "#F3F3F3",
            },
        )
    ]


def get_default_content_templates() -> list[ContentTemplate]:
    return [
        ContentTemplate("CT-executive-summary", "报告摘要页", "S1", ["title", "takeaway", "finding_cards", "source_note"]),
        ContentTemplate("CT-manager-profile", "管理人概览页", "S3", ["title", "takeaway", "profile_cards", "source_note"]),
        ContentTemplate("CT-fund-performance", "基金业绩页", "S4", ["title", "takeaway", "fund_table", "source_note"]),
        ContentTemplate("CT-project-portfolio", "项目投资页", "S4", ["title", "takeaway", "project_table", "source_note"]),
        ContentTemplate("CT-risk-finding", "风险发现页", "S1", ["title", "takeaway", "finding_cards", "source_note"]),
    ]


def get_default_binding_rules() -> list[DataBindingRule]:
    return [
        DataBindingRule(
            binding_id="BR-fund-performance",
            content_template_id="CT-fund-performance",
            required_inputs=["fund_name", "paid_in_capital", "distributed_amount"],
            optional_inputs=["committed_capital", "nav", "tvpi"],
            evidence_types=["fund_operation_report", "calculation"],
            blocked_if_missing=["fund_name", "paid_in_capital"],
        ),
        DataBindingRule(
            binding_id="BR-project-portfolio",
            content_template_id="CT-project-portfolio",
            required_inputs=["project_name", "investment_amount"],
            optional_inputs=["latest_value", "distributed_amount"],
            evidence_types=["project_detail", "calculation"],
            blocked_if_missing=["project_name"],
        ),
        DataBindingRule(
            binding_id="BR-risk-finding",
            content_template_id="CT-risk-finding",
            required_inputs=["finding_title", "basis"],
            optional_inputs=["recommendation", "risk_level"],
            evidence_types=["finding", "source_file"],
            blocked_if_missing=["finding_title"],
        ),
    ]
