from __future__ import annotations

import json
from pathlib import Path

from gpdd_os.calculations import calculate_dpi, calculate_moc
from gpdd_os.models import FindingRecord, FundRecord, ProjectRecord, ReportSection


STANDARD_OUTLINE = [
    "报告摘要",
    "交易背景",
    "目标基金管理人基本情况",
    "目标基金管理人投资情况",
    "拟设立基金情况",
    "财务信息",
    "附录",
]


def build_report_outline() -> list[ReportSection]:
    return [
        ReportSection(section_id=f"S{index}", title=title, bullets=[])
        for index, title in enumerate(STANDARD_OUTLINE, start=1)
    ]


def _load_finding_rules() -> list[dict]:
    """Load finding rules from JSON config file."""
    config_path = Path(__file__).parent / "finding_rules.json"
    if config_path.exists():
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return [r for r in data.get("rules", []) if r.get("enabled", True)]
    return []


def _get_threshold(rule: dict, fund_type: str = "") -> float:
    """Get threshold with optional fund-type override."""
    if fund_type and fund_type in rule.get("overrides", {}):
        return rule["overrides"][fund_type]
    return rule["default_threshold"]


def build_initial_findings(
    funds: list[FundRecord],
    projects: list[ProjectRecord] | None = None,
    fund_type: str = "",
) -> list[FindingRecord]:
    rules = _load_finding_rules()
    findings: list[FindingRecord] = []

    # Build a rule lookup
    rule_map = {r["rule_id"]: r for r in rules}

    for fund in funds:
        # Rule: low_dpi
        if "low_dpi" in rule_map:
            rule = rule_map["low_dpi"]
            threshold = _get_threshold(rule, fund_type)
            if fund.paid_in_capital and fund.distributed_amount is not None:
                dpi = calculate_dpi(fund.paid_in_capital, fund.distributed_amount)
                if dpi is not None and dpi < threshold:
                    findings.append(FindingRecord(
                        title=rule["title_template"],
                        risk_level=rule["risk_level"],
                        basis=rule["basis_template"].format(fund_name=fund.fund_name, value=dpi, threshold=threshold),
                        recommendation=rule["recommendation"],
                        related_section=rule["related_section"],
                    ))

        # Rule: high_moc
        if "high_moc" in rule_map:
            rule = rule_map["high_moc"]
            threshold = _get_threshold(rule, fund_type)
            if fund.invested_amount and fund.distributed_amount is not None and fund.nav is not None:
                invested = abs(fund.invested_amount)
                if invested > 0:
                    moc = calculate_moc(invested, fund.distributed_amount, fund.nav)
                    if moc is not None and moc > threshold:
                        findings.append(FindingRecord(
                            title=rule["title_template"],
                            risk_level=rule["risk_level"],
                            basis=rule["basis_template"].format(fund_name=fund.fund_name, value=moc, threshold=threshold),
                            recommendation=rule["recommendation"],
                            related_section=rule["related_section"],
                        ))

        # Rule: low_moc
        if "low_moc" in rule_map:
            rule = rule_map["low_moc"]
            threshold = _get_threshold(rule, fund_type)
            if fund.invested_amount and fund.distributed_amount is not None and fund.nav is not None:
                invested = abs(fund.invested_amount)
                if invested > 0:
                    moc = calculate_moc(invested, fund.distributed_amount, fund.nav)
                    if moc is not None and moc < threshold:
                        findings.append(FindingRecord(
                            title=rule["title_template"],
                            risk_level=rule["risk_level"],
                            basis=rule["basis_template"].format(fund_name=fund.fund_name, value=moc, threshold=threshold),
                            recommendation=rule["recommendation"],
                            related_section=rule["related_section"],
                        ))

        # Rule: slow_paid_in
        if "slow_paid_in" in rule_map:
            rule = rule_map["slow_paid_in"]
            threshold = _get_threshold(rule, fund_type)
            if fund.committed_capital and fund.paid_in_capital:
                if fund.committed_capital > 0:
                    ratio = fund.paid_in_capital / fund.committed_capital
                    if ratio < threshold:
                        findings.append(FindingRecord(
                            title=rule["title_template"],
                            risk_level=rule["risk_level"],
                            basis=rule["basis_template"].format(fund_name=fund.fund_name, value=ratio, threshold=threshold),
                            recommendation=rule["recommendation"],
                            related_section=rule["related_section"],
                        ))

    # Rule: high_concentration
    if projects and "high_concentration" in rule_map:
        rule = rule_map["high_concentration"]
        threshold = _get_threshold(rule, fund_type)
        fund_groups: dict[str, list[ProjectRecord]] = {}
        for p in projects:
            fund_groups.setdefault(p.fund_name, []).append(p)

        for fund_name, fund_projects in fund_groups.items():
            amounts = [abs(p.investment_amount or 0) for p in fund_projects]
            total = sum(amounts)
            if total > 0 and len(fund_projects) > 2:
                max_amount = max(amounts)
                max_ratio = max_amount / total
                if max_ratio > threshold:
                    top_project = max(fund_projects, key=lambda p: abs(p.investment_amount or 0))
                    findings.append(FindingRecord(
                        title=rule["title_template"],
                        risk_level=rule["risk_level"],
                        basis=rule["basis_template"].format(
                            fund_name=fund_name, project_name=top_project.project_name,
                            value=max_ratio, threshold=threshold
                        ),
                        recommendation=rule["recommendation"],
                        related_section=rule["related_section"],
                    ))

    return findings
