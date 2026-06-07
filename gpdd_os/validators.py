from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from gpdd_os.calculations import calculate_dpi
from gpdd_os.models import FundRecord, ProjectRecord


@dataclass
class ValidationIssue:
    level: str          # "错误", "警告", "提示"
    entity_type: str    # "FundRecord", "ProjectRecord", "跨文件勾稽"
    entity_name: str
    field: str
    message: str
    value: Any = None


def validate_fund_record(fund: FundRecord) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    # 认缴规模应为正
    if fund.committed_capital is not None and fund.committed_capital < 0:
        issues.append(ValidationIssue(
            "警告", "FundRecord", fund.fund_name, "committed_capital",
            f"认缴规模为负值 ({fund.committed_capital})，数据异常", fund.committed_capital,
        ))

    # 实缴不应超过认缴 (5% 容差)
    if (fund.committed_capital is not None and fund.paid_in_capital is not None
            and fund.committed_capital > 0
            and fund.paid_in_capital > fund.committed_capital * 1.05):
        issues.append(ValidationIssue(
            "警告", "FundRecord", fund.fund_name, "paid_in_capital",
            f"实缴金额 ({fund.paid_in_capital}) 超过认缴 ({fund.committed_capital})", fund.paid_in_capital,
        ))

    # DPI 合理范围 0-5
    if fund.paid_in_capital and fund.distributed_amount:
        dpi = calculate_dpi(fund.paid_in_capital, fund.distributed_amount)
        if dpi is not None and dpi > 5:
            issues.append(ValidationIssue(
                "警告", "FundRecord", fund.fund_name, "DPI",
                f"DPI 为 {dpi:.2f}，超出合理范围 (0-5)，请核实", dpi,
            ))

    # NAV 不应为负
    if fund.nav is not None and fund.nav < 0:
        issues.append(ValidationIssue(
            "警告", "FundRecord", fund.fund_name, "nav",
            f"NAV 为负值 ({fund.nav})，数据异常", fund.nav,
        ))

    return issues


def validate_project_record(project: ProjectRecord) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    if project.latest_value is not None and project.latest_value < 0:
        issues.append(ValidationIssue(
            "警告", "ProjectRecord", project.project_name, "latest_value",
            f"最新账面价值为负值 ({project.latest_value})，数据异常", project.latest_value,
        ))

    return issues


def cross_validate_funds_projects(
    funds: list[FundRecord],
    projects: list[ProjectRecord],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    # 按基金分组项目投资总额，与基金层面已投金额对比
    project_totals: dict[str, float] = {}
    for p in projects:
        if p.investment_amount is not None:
            project_totals.setdefault(p.fund_name, 0.0)
            project_totals[p.fund_name] += abs(p.investment_amount)

    for fund in funds:
        if fund.invested_amount is not None and fund.fund_name in project_totals:
            fund_invested = abs(fund.invested_amount)
            project_sum = project_totals[fund.fund_name]
            diff = abs(fund_invested - project_sum)
            threshold = max(fund_invested, project_sum) * 0.1  # 10% 容差
            if diff > threshold and diff > 100:
                issues.append(ValidationIssue(
                    "警告", "跨文件勾稽", fund.fund_name, "invested_amount",
                    f"基金层已投金额 ({fund_invested:.0f}) 与项目明细加总 ({project_sum:.0f}) 不一致，差异 {diff:.0f}",
                    {"fund_invested": fund_invested, "project_sum": project_sum, "diff": diff},
                ))

    return issues


def validate_data_completeness(funds: list[FundRecord], projects: list[ProjectRecord]) -> list[ValidationIssue]:
    """Flag entities missing critical fields needed for analysis."""
    issues: list[ValidationIssue] = []

    for fund in funds:
        missing = []
        if fund.paid_in_capital is None:
            missing.append("实缴金额")
        if fund.distributed_amount is None:
            missing.append("已分配金额")
        if fund.nav is None:
            missing.append("NAV")
        if missing:
            issues.append(ValidationIssue(
                "提示", "FundRecord", fund.fund_name, "数据完整性",
                f"缺少关键字段: {', '.join(missing)}，无法进行 DPI/TVPI/MOC 复算",
            ))

    return issues


def run_all_validations(
    funds: list[FundRecord],
    projects: list[ProjectRecord],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for fund in funds:
        issues.extend(validate_fund_record(fund))
    for project in projects:
        issues.extend(validate_project_record(project))
    issues.extend(cross_validate_funds_projects(funds, projects))
    issues.extend(validate_data_completeness(funds, projects))
    return issues
