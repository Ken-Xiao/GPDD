from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FileRecord:
    relative_path: str
    file_name: str
    extension: str
    file_bucket: str
    size_bytes: int
    parse_status: str = "待解析"
    matched_ppc_item: str | None = None


@dataclass(frozen=True)
class FundRecord:
    fund_name: str
    committed_capital: float | None = None
    paid_in_capital: float | None = None
    invested_amount: float | None = None
    distributed_amount: float | None = None
    nav: float | None = None


@dataclass(frozen=True)
class ProjectRecord:
    fund_name: str
    project_name: str
    investment_amount: float | None = None
    latest_value: float | None = None
    distributed_amount: float | None = None


@dataclass(frozen=True)
class FindingRecord:
    title: str
    risk_level: str
    basis: str
    recommendation: str
    related_section: str
    evidence: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReportSection:
    section_id: str
    title: str
    bullets: list[str]


@dataclass(frozen=True)
class BalanceSheetRecord:
    entity_name: str
    period: str  # e.g. "2024-12-31"
    total_assets: float | None = None
    total_liabilities: float | None = None
    owners_equity: float | None = None
    current_assets: float | None = None
    non_current_assets: float | None = None
    current_liabilities: float | None = None
    non_current_liabilities: float | None = None
    cash_and_equivalents: float | None = None
    receivables: float | None = None
    source_file: str = ""


@dataclass(frozen=True)
class IncomeStatementRecord:
    entity_name: str
    period: str
    revenue: float | None = None
    cost_of_revenue: float | None = None
    gross_profit: float | None = None
    operating_expenses: float | None = None
    operating_income: float | None = None
    net_income: float | None = None
    management_fee_income: float | None = None
    carried_interest: float | None = None
    source_file: str = ""


@dataclass(frozen=True)
class CashFlowRecord:
    entity_name: str
    period: str
    operating_cash_flow: float | None = None
    investing_cash_flow: float | None = None
    financing_cash_flow: float | None = None
    net_cash_flow: float | None = None
    beginning_cash: float | None = None
    ending_cash: float | None = None
    source_file: str = ""


@dataclass
class StepSummary:
    step: str
    total_items: int = 0
    succeeded: int = 0
    failed: int = 0
    skipped: int = 0
    errors: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0
